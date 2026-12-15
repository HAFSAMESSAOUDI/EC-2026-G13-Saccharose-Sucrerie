"""
gui/sensitivity_page.py
============================================================
BRIXIA - Analyse de sensibilité du procédé sucrier
============================================================
Organisation :
  1. Configuration des études (paramètres et valeurs testées).
  2. Validation et lancement de l'analyse.
  3. Résultats : indicateurs, tableau, visualisation, export.

Les calculs sont réalisés par le simulateur scientifique.
Aucun calcul de procédé n'est effectué dans ce module.
============================================================
"""

from __future__ import annotations

import math
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from core.simulator_connector import (
    create_sensitivity_report,
    export_sensitivity_results,
    get_sensitivity_config,
    run_sensitivity,
)
from gui.components import (
    render_dataframe,
    render_download_button,
    render_error,
    render_success,
)
from utils.helpers import (
    calculate_success_rate,
    format_number,
    sensitivity_to_dataframe,
)


# st.fragment n'existe que dans les versions récentes de Streamlit.
_fragment = getattr(st, "fragment", None) or (lambda func: func)


# ============================================================
# 0. STYLE (palette commune avec l'accueil, thème clair)
# ============================================================

TEXT = "#14202E"
MUTED = "#5B6B7D"
AZURE = "#1E6FD9"

PAGE_TITLE = "Analyse de sensibilité"
PAGE_SCOPE = (
    "Étude de l'influence des conditions opératoires "
    "sur les performances énergétiques et la cristallisation."
)

TITLE_COLUMNS = [0.25, 6.15, 1.6]   # [marge gauche, titre, réserve]
PAGE_GAP_REM = 1.3                  # espacement entre les blocs
BUTTON_MIN_HEIGHT_PX = 54           # hauteur des boutons d'action
CHART_HEIGHT_PX = 430

PLOT_COLORS = {
    "panel": "#FFFFFF",
    "grid": "#E3E8EF",
    "text": TEXT,
    "text_secondary": MUTED,
    "accent": AZURE,
    "series": ["#1E6FD9", "#1E8E5A", "#B7791F", "#2F4FBF", "#C0392B", "#5B6B7D"],
}

FONT_FAMILY = '"IBM Plex Sans", "Inter", "Segoe UI", system-ui, sans-serif'


def _render_html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _section_title(text: str) -> None:
    """Titre de section en petites capitales, comme sur l'accueil."""
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{MUTED};margin:4px 0 0;">{escape(text)}</div>'
    )


def _apply_page_layout() -> None:
    """Espacements, cartes et boutons alignés sur l'accueil."""
    _render_html(
        f"""
        <style>
          .st-key-sens_root [data-testid="stVerticalBlock"] {{ gap:{PAGE_GAP_REM}rem; }}
          .st-key-sens_root [data-testid="stVerticalBlockBorderWrapper"] {{ padding:0; }}
          .st-key-sens_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1rem 1.2rem;
          }}
          .st-key-sens_root [data-testid="stForm"] {{
              border:none !important;
              padding:0 !important;
              background:transparent !important;
          }}
          .st-key-sens_root [data-testid="stFormSubmitButton"] button,
          .st-key-sens_run button,
          .st-key-sens_export button {{ min-height:{BUTTON_MIN_HEIGHT_PX}px !important; }}
          .st-key-sens_root [data-testid="stExpander"] summary {{
              font-weight:600;
              padding:.7rem 1rem;
          }}
        </style>
        """
    )


def _render_title() -> None:
    """Titre centré, même présentation que l'accueil."""
    _, col_title, _ = st.columns(TITLE_COLUMNS, vertical_alignment="center", gap="small")
    with col_title:
        _render_html(
            f"""
            <div style="text-align:center;padding:4px 0 2px;">
                <div style="font-size:36px;font-weight:700;line-height:1.15;color:{TEXT};
                            letter-spacing:-.015em;">{escape(PAGE_TITLE)}</div>
                <div style="font-size:16px;color:{MUTED};margin-top:9px;">{escape(PAGE_SCOPE)}</div>
            </div>
            """
        )


def _metric_card(label: str, value: str) -> None:
    """Carte de métrique, même style que les tuiles de l'accueil."""
    with st.container(border=True):
        _render_html(
            f"""
            <div>
                <div style="font-size:11.5px;font-weight:700;letter-spacing:.08em;
                            text-transform:uppercase;color:{MUTED};">{escape(label)}</div>
                <div style="font-size:24px;font-weight:700;color:{TEXT};
                            line-height:1.25;margin-top:8px;">{escape(value)}</div>
            </div>
            """
        )


def _kpi_row(items: list[dict[str, str]]) -> None:
    """Rangée de cartes à partir d'une liste {label, value}."""
    if not items:
        return
    for column, item in zip(st.columns(len(items), gap="small"), items):
        with column:
            _metric_card(str(item.get("label", "")), str(item.get("value", "")))


def _plotly_layout() -> dict:
    """Mise en forme Plotly en thème clair, commune aux pages BRIXIA."""
    colors = PLOT_COLORS
    return {
        "paper_bgcolor": colors["panel"],
        "plot_bgcolor": colors["panel"],
        "font": {"color": colors["text_secondary"], "size": 12, "family": FONT_FAMILY},
        "colorway": colors["series"],
        "xaxis": {"gridcolor": colors["grid"], "zeroline": False},
        "yaxis": {"gridcolor": colors["grid"], "zeroline": False},
        "legend": {"orientation": "h", "y": 1.12, "x": 1, "xanchor": "right"},
    }


# ============================================================
# 1. CONSTANTES ET INITIALISATION
# ============================================================

STUDIES = {
    "number_of_effects": {
        "label": "Nombre d'effets",
        "column": "number_of_effects",
        "x_label": "Nombre d'effets",
    },
    "target_concentration": {
        "label": "Concentration cible",
        "column": "target_concentration",
        "x_label": "Concentration cible",
    },
    "crystallization_temperature": {
        "label": "Température de cristallisation",
        "column": "crystallization_temperature_C",
        "x_label": "Température (°C)",
    },
    "crystallizer_evaporation": {
        "label": "Eau évaporée dans le cristalliseur",
        "column": "crystallizer_evaporation_kg_h",
        "x_label": "Eau évaporée (kg/h)",
    },
    "seed_crystals": {
        "label": "Débit de semences cristallines",
        "column": "seed_crystals_kg_h",
        "x_label": "Semences (kg/h)",
    },
}

METRICS = {
    "thermal_duty_kW": "Puissance thermique (kW)",
    "sucrose_recovery": "Récupération du saccharose",
    "crystal_mass_kg_h": "Masse de cristaux (kg/h)",
    "net_crystal_growth_kg_h": "Croissance nette des cristaux (kg/h)",
    "evaporated_water_kg_h": "Eau évaporée (kg/h)",
    "syrup_flow_kg_h": "Débit de sirop (kg/h)",
    "achieved_concentration": "Concentration obtenue",
    "mother_liquor_mass_kg_h": "Liqueur mère (kg/h)",
}

TABLE_COLUMNS = {
    "study_name": "Étude",
    "parameter_name": "Paramètre",
    "parameter_value": "Valeur testée",
    "thermal_duty_kW": "Puissance thermique (kW)",
    "sucrose_recovery": "Récupération du saccharose",
    "crystal_mass_kg_h": "Cristaux (kg/h)",
    "evaporated_water_kg_h": "Eau évaporée (kg/h)",
    "status": "Statut",
}

SIMULATION_PAGE_PATH = "gui/simulation_page.py"


def initialize_sensitivity_state() -> None:
    """Initialise les variables de session de l'analyse."""
    defaults = {
        "sensitivity_result": None,
        "sensitivity_report": None,
        "sensitivity_csv": None,
        "sensitivity_selected_study": list(STUDIES.keys()),
        "sensitivity_validated_studies": list(STUDIES.keys()),
        "sensitivity_error": None,
        "sensitivity_validated_values": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = list(value) if isinstance(value, list) else value


def _store_exception(key: str, exc: Exception) -> None:
    """Conserve le détail technique sans l'afficher à l'utilisateur."""
    st.session_state[key] = f"{type(exc).__name__}: {exc}"


# ============================================================
# 2. CONFIGURATION DES VARIATIONS
# ============================================================

def _get_configuration_values(config) -> dict[str, list]:
    """Récupère les valeurs de variation depuis SensitivityConfig."""
    return {
        "number_of_effects": list(config.number_of_effects_values),
        "target_concentration": list(config.target_concentration_values),
        "crystallization_temperature": list(config.crystallization_temperature_values_C),
        "crystallizer_evaporation": list(config.crystallizer_evaporation_values_kg_h),
        "seed_crystals": list(config.seed_crystals_values_kg_h),
    }


def _parse_values(text: str) -> list[float]:
    """
    Lit une liste de nombres.

    Séparateur ',' (point décimal) ou ';' (virgule décimale acceptée).
    """
    text = text.strip()
    separator = ";" if ";" in text else ","
    tokens = [token.strip() for token in text.split(separator) if token.strip()]

    if separator == ";":
        tokens = [token.replace(",", ".") for token in tokens]

    values = []
    for token in tokens:
        try:
            values.append(float(token))
        except ValueError:
            raise ValueError(f"« {token} » n'est pas un nombre valide.") from None
    return values


def _validate_study_values(study_key: str, values: list[float]) -> None:
    """Valide les valeurs d'une étude de sensibilité."""
    if not values:
        raise ValueError("La liste des valeurs est vide.")

    if not all(math.isfinite(value) for value in values):
        raise ValueError("Toutes les valeurs doivent être finies.")

    if len(set(values)) != len(values):
        raise ValueError("Les valeurs doivent être distinctes.")

    if study_key == "number_of_effects":
        if any(not value.is_integer() or value < 1 or value > 20 for value in values):
            raise ValueError("Le nombre d'effets doit être un entier compris entre 1 et 20.")

    elif study_key == "target_concentration":
        if any(not 0 < value <= 1 for value in values):
            raise ValueError("La concentration doit être comprise entre 0 et 1 (fraction massique).")

    elif study_key == "crystallization_temperature":
        if any(value <= -273.15 for value in values):
            raise ValueError("La température doit être supérieure au zéro absolu.")

    elif study_key in {"crystallizer_evaporation", "seed_crystals"}:
        if any(value < 0 for value in values):
            raise ValueError("Les débits ne peuvent pas être négatifs.")


def _render_validated_summary(values: dict[str, list]) -> None:
    """Récapitule les valeurs qui seront réellement lancées."""
    rows = [
        {
            "Étude": STUDIES[key]["label"],
            "Valeurs validées": ", ".join(f"{v:g}" for v in series),
        }
        for key, series in values.items()
        if key in STUDIES
    ]
    if rows:
        render_dataframe(rows)


def render_study_configuration(config) -> dict[str, list] | None:
    """
    Affiche et valide les séries de valeurs à étudier.

    Les valeurs validées sont conservées dans session_state
    afin de survivre aux actualisations de Streamlit.
    """
    original_values = _get_configuration_values(config)

    selected_studies = st.multiselect(
        "Paramètres à étudier",
        options=list(STUDIES.keys()),
        default=st.session_state["sensitivity_selected_study"],
        format_func=lambda key: STUDIES[key]["label"],
        key="sensitivity_study_selector",
    )

    # Une sélection modifiée invalide la configuration précédente.
    if list(selected_studies) != list(st.session_state.get("sensitivity_validated_studies", [])):
        st.session_state["sensitivity_validated_values"] = None
        st.session_state["sensitivity_validated_studies"] = list(selected_studies)

    st.session_state["sensitivity_selected_study"] = list(selected_studies)

    if not selected_studies:
        st.warning("Sélectionnez au moins un paramètre.")
        st.session_state["sensitivity_validated_values"] = None
        return None

    edited_values: dict[str, list] = {}
    validation_errors: list[str] = []

    with st.form("sensitivity_configuration_form"):
        st.caption(
            "Séparez les valeurs par des virgules (0.5, 0.6, 0.7) ou par des "
            "points-virgules si vous utilisez la virgule décimale (0,5 ; 0,6 ; 0,7)."
        )

        for study_key in selected_studies:
            study = STUDIES[study_key]
            default_text = ", ".join(str(value) for value in original_values[study_key])

            help_text = None
            if study_key == "target_concentration":
                help_text = "Fraction massique entre 0 et 1 (0,65 correspond à 65 °Bx)."

            edited_text = st.text_input(
                f"Valeurs à tester : {study['label']}",
                value=default_text,
                key=f"sensitivity_values_{study_key}",
                help=help_text,
            )

            try:
                parsed = _parse_values(edited_text)
                _validate_study_values(study_key, parsed)
                edited_values[study_key] = parsed
            except ValueError as exc:
                validation_errors.append(f"{study['label']} : {exc}")
                edited_values[study_key] = []

        submitted = st.form_submit_button(
            "Valider la configuration",
            icon=":material/check_circle:",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return None

    # Une nouvelle validation invalide l'ancienne configuration
    # tant que les contrôles ne sont pas réussis.
    st.session_state["sensitivity_validated_values"] = None

    if validation_errors:
        for error in validation_errors:
            st.error(error)
        return None

    st.session_state["sensitivity_validated_values"] = edited_values
    st.session_state["sensitivity_validated_studies"] = list(selected_studies)
    st.session_state["sensitivity_error"] = None

    return edited_values


# ============================================================
# 3. CONSTRUCTION DE LA CONFIGURATION
# ============================================================

def build_sensitivity_config(original_config, values: dict[str, list]):
    """
    Construit une nouvelle configuration scientifique.

    Les nombres d'effets sont convertis explicitement en entiers.
    Les autres paramètres sont convertis en flottants.
    """
    config_class = type(original_config)

    effects_values = values.get("number_of_effects", original_config.number_of_effects_values)

    validated_effects = []
    for value in effects_values:
        if isinstance(value, bool):
            raise ValueError("Un nombre d'effets ne peut pas être booléen.")

        numeric_value = float(value)

        if (
            not math.isfinite(numeric_value)
            or not numeric_value.is_integer()
            or numeric_value < 1
            or numeric_value > 20
        ):
            raise ValueError(f"Nombre d'effets invalide : {value}.")

        validated_effects.append(int(numeric_value))

    def floats(name: str, original: tuple) -> tuple:
        return tuple(float(value) for value in values.get(name, original))

    return config_class(
        number_of_effects_values=tuple(validated_effects),
        target_concentration_values=floats(
            "target_concentration", original_config.target_concentration_values
        ),
        crystallization_temperature_values_C=floats(
            "crystallization_temperature", original_config.crystallization_temperature_values_C
        ),
        crystallizer_evaporation_values_kg_h=floats(
            "crystallizer_evaporation", original_config.crystallizer_evaporation_values_kg_h
        ),
        seed_crystals_values_kg_h=floats(
            "seed_crystals", original_config.seed_crystals_values_kg_h
        ),
    )


# ============================================================
# 4. EXÉCUTION
# ============================================================

def execute_sensitivity_analysis(config) -> bool:
    """Exécute l'analyse de sensibilité."""
    base_inputs = st.session_state.get("base_case_inputs")

    if base_inputs is None:
        st.session_state["sensitivity_error"] = (
            "Aucune donnée de référence disponible. "
            "Exécutez d'abord une simulation du cas de base."
        )
        return False

    # Éviter d'afficher d'anciens résultats si la nouvelle analyse échoue.
    st.session_state["sensitivity_result"] = None
    st.session_state["sensitivity_report"] = None
    st.session_state["sensitivity_csv"] = None

    try:
        with st.spinner("Analyse de sensibilité en cours..."):
            result = run_sensitivity(inputs=base_inputs, sensitivity_config=config)

        if result is None:
            raise RuntimeError("Le simulateur n'a retourné aucun résultat.")

        st.session_state["sensitivity_result"] = result
        st.session_state["sensitivity_error"] = None
        return True

    except Exception as exc:
        _store_exception("_brixia_last_sensitivity_exception", exc)
        st.session_state["sensitivity_error"] = (
            "L'analyse de sensibilité a échoué. Vérifiez les valeurs saisies "
            "et la disponibilité du moteur scientifique."
        )
        return False


# ============================================================
# 5. INDICATEURS
# ============================================================

def render_sensitivity_kpis(result) -> None:
    """Affiche les principaux indicateurs de l'analyse."""
    total = result.total_simulations
    successful = result.successful_simulations
    failed = result.failed_simulations

    success_rate = calculate_success_rate(successful, total)

    _kpi_row([
        {"label": "Simulations totales", "value": format_number(total, 0)},
        {"label": "Simulations réussies", "value": format_number(successful, 0)},
        {"label": "Simulations échouées", "value": format_number(failed, 0)},
        {"label": "Taux de réussite", "value": f"{success_rate:.2f} %".replace(".", ",")},
    ])


# ============================================================
# 6. TABLEAU
# ============================================================

def render_sensitivity_table(dataframe: pd.DataFrame) -> None:
    """Affiche les résultats détaillés avec des en-têtes lisibles."""
    if dataframe.empty:
        st.warning("Aucun résultat à afficher.")
        return

    available = [column for column in TABLE_COLUMNS if column in dataframe.columns]
    table = dataframe[available].copy()

    if "study_name" in table.columns:
        table["study_name"] = table["study_name"].map(
            lambda key: STUDIES.get(key, {}).get("label", key)
        )

    render_dataframe(table.rename(columns=TABLE_COLUMNS))


# ============================================================
# 7. GRAPHIQUE INTERACTIF
# ============================================================

def render_sensitivity_chart(dataframe: pd.DataFrame, study_key: str, metric_key: str) -> None:
    """Affiche un graphique interactif Plotly en thème clair BRIXIA."""
    if dataframe.empty:
        st.info("Aucune donnée disponible pour le graphique.")
        return

    study = STUDIES[study_key]
    x_column = study["column"]

    if x_column not in dataframe.columns:
        st.warning(f"La variable {x_column} est absente des résultats.")
        return

    if metric_key not in dataframe.columns:
        st.warning(f"La grandeur {metric_key} est absente des résultats.")
        return

    filtered = dataframe.copy()

    if "study_name" in filtered.columns:
        filtered = filtered[filtered["study_name"] == study_key]

    if "status" in filtered.columns:
        filtered = filtered[filtered["status"] != "FAILED"]

    filtered = filtered.dropna(subset=[x_column, metric_key])

    if filtered.empty:
        st.info("Aucun point exploitable pour cette étude.")
        return

    filtered = filtered.sort_values(x_column)

    figure = px.line(
        filtered,
        x=x_column,
        y=metric_key,
        markers=True,
        labels={x_column: study["x_label"], metric_key: METRICS[metric_key]},
    )

    colors = PLOT_COLORS

    figure.update_layout(**_plotly_layout())
    figure.update_layout(
        title={
            "text": f"{METRICS[metric_key]} en fonction de {study['label']}",
            "font": {"size": 15, "color": colors["text"], "family": FONT_FAMILY},
        },
        height=CHART_HEIGHT_PX,
        margin={"l": 50, "r": 20, "t": 60, "b": 40},
    )

    figure.update_traces(
        line={"color": colors["accent"], "width": 3},
        marker={"color": colors["accent"], "size": 8},
    )

    with st.container(border=True):
        st.plotly_chart(figure, use_container_width=True)


# ============================================================
# 8. RAPPORT ET EXPORT
# ============================================================

@_fragment
def render_sensitivity_exports(result) -> None:
    """Génère et propose les fichiers d'export (fragment isolé)."""
    with st.container(key="sens_export"):
        col1, col2 = st.columns(2, gap="small")

        with col1:
            if st.button(
                "Générer le rapport",
                icon=":material/description:",
                key="generate_sensitivity_report",
                use_container_width=True,
            ):
                try:
                    path = create_sensitivity_report(result)
                    st.session_state["sensitivity_report"] = str(path)
                    render_success("Rapport de sensibilité généré.")
                except Exception as exc:
                    _store_exception("_brixia_last_report_exception", exc)
                    render_error("Impossible de générer le rapport de sensibilité.")

        with col2:
            if st.button(
                "Exporter les résultats CSV",
                icon=":material/download:",
                key="export_sensitivity_csv",
                use_container_width=True,
            ):
                try:
                    path = export_sensitivity_results(result)
                    st.session_state["sensitivity_csv"] = str(path)
                    render_success("Fichier CSV généré.")
                except Exception as exc:
                    _store_exception("_brixia_last_report_exception", exc)
                    render_error("Impossible d'exporter les résultats en CSV.")

    report_path = st.session_state.get("sensitivity_report")

    if report_path:
        render_download_button(
            report_path,
            label="Télécharger le rapport",
            key="download_sensitivity_report",
        )

        json_path = Path(report_path).with_suffix(".json")
        if json_path.is_file():
            render_download_button(
                json_path,
                label="Télécharger les données JSON",
                key="download_sensitivity_json",
            )

    csv_path = st.session_state.get("sensitivity_csv")

    if csv_path:
        render_download_button(
            csv_path,
            label="Télécharger les résultats CSV",
            key="download_sensitivity_csv",
        )


# ============================================================
# 9. RÉSULTATS
# ============================================================

def render_sensitivity_results() -> None:
    """Affiche les résultats de l'analyse."""
    result = st.session_state.get("sensitivity_result")

    if result is None:
        st.info("Aucune analyse de sensibilité n'a encore été réalisée.")
        return

    _section_title("3 · Indicateurs de l'analyse")
    render_sensitivity_kpis(result)

    dataframe = sensitivity_to_dataframe(result)

    _section_title("Résultats détaillés")
    render_sensitivity_table(dataframe)

    _section_title("Visualisation interactive")

    # Seules les études et grandeurs réellement présentes sont proposées.
    if "study_name" in dataframe.columns:
        present_studies = [key for key in STUDIES if key in set(dataframe["study_name"])]
    else:
        present_studies = []
    study_options = present_studies or list(STUDIES.keys())

    metric_options = [key for key in METRICS if key in dataframe.columns] or list(METRICS.keys())

    chart_cols = st.columns(2, gap="small")
    with chart_cols[0]:
        study_key = st.selectbox(
            "Paramètre étudié",
            options=study_options,
            format_func=lambda key: STUDIES[key]["label"],
            key="sensitivity_chart_study",
        )
    with chart_cols[1]:
        metric_key = st.selectbox(
            "Grandeur à analyser",
            options=metric_options,
            format_func=lambda key: METRICS[key],
            key="sensitivity_chart_metric",
        )

    render_sensitivity_chart(dataframe, study_key, metric_key)

    _section_title("Export des résultats")
    render_sensitivity_exports(result)


# ============================================================
# 10. PAGE PRINCIPALE
# ============================================================

def render_sensitivity_page(show_title: bool = True) -> None:
    """
    Construit la page complète d'analyse de sensibilité.

    show_title=False permet de l'intégrer comme onglet
    de la page Analyse sans doubler le titre.
    """
    initialize_sensitivity_state()
    _apply_page_layout()

    with st.container(key="sens_root"):

        if show_title:
            _render_title()

        if st.session_state.get("base_case_inputs") is None:
            st.warning(
                "Commencez par exécuter une simulation dans la page Simulation. "
                "Ses paramètres serviront de référence."
            )
            if st.button(
                "Ouvrir la simulation",
                icon=":material/science:",
                key="sensitivity_open_simulation",
            ):
                try:
                    st.switch_page(SIMULATION_PAGE_PATH)
                except Exception:
                    st.warning("La navigation automatique n'est pas disponible. Utilisez le menu latéral.")
            return

        try:
            default_config = get_sensitivity_config()
        except Exception as exc:
            _store_exception("_brixia_last_sensitivity_exception", exc)
            render_error("Impossible de charger la configuration de sensibilité.")
            return

        has_result = st.session_state.get("sensitivity_result") is not None

        # --- 1. Configuration ---
        _section_title("1 · Configuration des études")

        with st.expander("Paramètres et valeurs testées", expanded=not has_result):
            render_study_configuration(default_config)

        # Les valeurs sont relues depuis session_state, pas depuis le retour
        # temporaire du formulaire : elles survivent aux actualisations.
        validated_values = st.session_state.get("sensitivity_validated_values")

        # --- 2. Validation et lancement ---
        if validated_values is not None:
            _section_title("2 · Lancement de l'analyse")

            try:
                config = build_sensitivity_config(default_config, validated_values)

                st.success("Configuration validée. Vous pouvez lancer l'analyse.")
                _render_validated_summary(validated_values)

                with st.container(key="sens_run"):
                    if st.button(
                        "Lancer l'analyse de sensibilité",
                        icon=":material/play_arrow:",
                        type="primary",
                        use_container_width=True,
                        key="run_sensitivity_analysis",
                    ):
                        if execute_sensitivity_analysis(config):
                            render_success("Analyse de sensibilité terminée.")
                        else:
                            render_error(
                                st.session_state.get(
                                    "sensitivity_error",
                                    "Erreur inconnue pendant l'analyse.",
                                )
                            )

            except Exception as exc:
                _store_exception("_brixia_last_sensitivity_exception", exc)
                st.session_state["sensitivity_validated_values"] = None
                render_error("La configuration de sensibilité est invalide. Validez-la à nouveau.")

        # Erreur mémorisée (hors tentative de lancement en cours).
        sensitivity_error = st.session_state.get("sensitivity_error")
        if sensitivity_error and validated_values is None:
            render_error(sensitivity_error)

        # --- 3. Résultats ---
        render_sensitivity_results()


def main() -> None:
    """Point d'entrée compatible avec st.Page."""
    render_sensitivity_page()


if __name__ == "__main__":
    main()