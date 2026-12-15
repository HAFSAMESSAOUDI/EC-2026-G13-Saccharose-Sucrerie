"""
gui/optimization_page.py
============================================================
BRIXIA - Page d'optimisation du procédé (outil d'ingénierie)
============================================================
Organisation :
  1. Objectif de l'optimisation.
  2. Domaine de recherche et lancement.
  3. Résultats : bilan, meilleure solution, classement,
     visualisation, rapport.

Les calculs sont réalisés exclusivement par le simulateur
scientifique SUGAR PROCESS SIMULATOR.
Aucun calcul de procédé n'est effectué dans ce module.
============================================================
"""

from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.simulator_connector import (
    create_optimization_report,
    get_optimization_config,
    run_optimization,
)
from gui.components import (
    render_dataframe,
    render_download_button,
    render_error,
    render_success,
    render_warning,
)
from utils.helpers import (
    format_number,
    format_percentage,
    optimization_to_dataframe,
)


# st.fragment n'existe que dans les versions récentes de Streamlit.
_fragment = getattr(st, "fragment", None) or (lambda func: func)


SIMULATION_PAGE_PATH = "gui/simulation_page.py"

# Seuil indicatif au-delà duquel on prévient d'un calcul long.
LARGE_SEARCH_THRESHOLD = 5000


# ============================================================
# STYLE (palette commune avec l'accueil, thème clair)
# ============================================================

TEXT = "#14202E"
MUTED = "#5B6B7D"
AZURE = "#1E6FD9"
BORDER = "#D3DAE4"

PAGE_TITLE = "Optimisation du procédé"
PAGE_SCOPE = (
    "Recherche des conditions opératoires optimales "
    "pour améliorer les performances de la sucrerie."
)

TITLE_COLUMNS = [0.25, 6.15, 1.6]   # [marge gauche, titre, réserve]
PAGE_GAP_REM = 1.3                  # espacement entre les blocs
BUTTON_MIN_HEIGHT_PX = 54           # hauteur du bouton de lancement
CHART_HEIGHT_PX = 480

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


def _subsection_title(text: str) -> None:
    """Sous-titre à l'intérieur d'une carte."""
    _render_html(
        f'<div style="font-size:16px;font-weight:700;color:{TEXT};margin:2px 0 0;">'
        f"{escape(text)}</div>"
    )


def _apply_page_layout() -> None:
    """Espacements, cartes et boutons alignés sur l'accueil."""
    _render_html(
        f"""
        <style>
          .st-key-opt_root [data-testid="stVerticalBlock"] {{ gap:{PAGE_GAP_REM}rem; }}
          .st-key-opt_root [data-testid="stVerticalBlockBorderWrapper"] {{ padding:0; }}
          .st-key-opt_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1rem 1.2rem;
          }}
          .st-key-opt_run button {{ min-height:{BUTTON_MIN_HEIGHT_PX}px !important; }}
          .st-key-opt_report button {{ min-height:{BUTTON_MIN_HEIGHT_PX}px !important; }}
          .st-key-opt_root [data-testid="stExpander"] summary {{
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
        "margin": {"l": 50, "r": 20, "t": 60, "b": 50},
        "xaxis": {"gridcolor": colors["grid"], "zeroline": False},
        "yaxis": {"gridcolor": colors["grid"], "zeroline": False},
        "legend": {"orientation": "h", "y": 1.12, "x": 1, "xanchor": "right"},
    }


# ============================================================
# OBJECTIFS D'OPTIMISATION
# ============================================================

OBJECTIVES = {
    "maximize_sucrose_recovery": {
        "label": "Maximiser la récupération du saccharose",
        "description": (
            "Rechercher les conditions opératoires permettant de récupérer "
            "la plus grande quantité possible de saccharose sous forme cristallisée."
        ),
        "metric": "sucrose_recovery",
        "metric_label": "Récupération du saccharose",
        "direction": "max",
    },
    "minimize_thermal_duty": {
        "label": "Minimiser la puissance thermique",
        "description": (
            "Rechercher les conditions opératoires permettant de réduire "
            "la puissance thermique estimée."
        ),
        "metric": "thermal_duty_kW",
        "metric_label": "Puissance thermique estimée",
        "direction": "min",
    },
}


# ============================================================
# INITIALISATION
# ============================================================

def initialize_optimization_state() -> None:
    """Initialise les variables de session."""
    defaults = {
        "optimization_result": None,
        "optimization_report": None,
        "optimization_error": None,
        "optimization_objective": "minimize_thermal_duty",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _store_exception(key: str, exc: Exception) -> None:
    """Conserve le détail technique sans l'afficher à l'utilisateur."""
    st.session_state[key] = f"{type(exc).__name__}: {exc}"


def _text(value) -> str:
    """Convertit en texte (évite les colonnes de types mélangés)."""
    return "Non disponible" if value is None else str(value)


# ============================================================
# 1. SÉLECTION DE L'OBJECTIF
# ============================================================

def render_objective_selector() -> str:
    """Affiche le choix de l'objectif d'optimisation."""
    _section_title("1 · Objectif de l'optimisation")

    current = st.session_state.get("optimization_objective", "minimize_thermal_duty")
    if current not in OBJECTIVES:
        current = "minimize_thermal_duty"

    with st.container(border=True):
        objective = st.radio(
            "Sélectionnez l'objectif recherché",
            options=list(OBJECTIVES.keys()),
            format_func=lambda key: OBJECTIVES[key]["label"],
            index=list(OBJECTIVES.keys()).index(current),
            key="optimization_objective_selector",
        )

        st.session_state["optimization_objective"] = objective
        st.caption(OBJECTIVES[objective]["description"])

    return objective


# ============================================================
# 2. CONFIGURATION
# ============================================================

def _describe_search_domain(config) -> tuple[list[dict], int]:
    """Construit le tableau du domaine de recherche et le nombre de combinaisons."""
    configuration = {
        "Nombre d'effets": config.number_of_effects_values,
        "Concentration cible": config.target_concentration_values,
        "Température de cristallisation": config.crystallization_temperature_values,
        "Eau évaporée au cristalliseur": config.crystallizer_evaporation_values,
        "Débit de semences": config.seed_crystals_values,
    }

    rows = []
    total = 1

    for parameter, values in configuration.items():
        values = list(values) if values else []
        total *= len(values)
        rows.append({
            "Paramètre": parameter,
            "Nombre de valeurs": len(values),
            "Minimum": _text(min(values)) if values else "—",
            "Maximum": _text(max(values)) if values else "—",
        })

    return rows, total


def render_optimization_configuration(objective: str):
    """Charge et présente la configuration d'optimisation."""
    _section_title("2 · Domaine de recherche")

    try:
        config = get_optimization_config(objective=objective)
    except Exception as exc:
        _store_exception("_brixia_last_optimization_exception", exc)
        render_error("Impossible de charger la configuration d'optimisation.")
        return None, 0

    has_result = st.session_state.get("optimization_result") is not None

    rows, total = _describe_search_domain(config)

    with st.expander("Paramètres explorés", expanded=not has_result):
        render_dataframe(pd.DataFrame(rows))
        st.caption(
            "Le nombre de combinaisons est le produit du nombre de valeurs "
            "testées pour chaque paramètre."
        )

    _metric_card("Nombre théorique de combinaisons", format_number(total, 0))

    if total == 0:
        st.error("Le domaine de recherche est vide : au moins un paramètre n'a aucune valeur.")
    elif total > LARGE_SEARCH_THRESHOLD:
        threshold = f"{LARGE_SEARCH_THRESHOLD:,}".replace(",", " ")
        st.warning(f"Plus de {threshold} combinaisons : le calcul peut être long.")

    return config, total


# ============================================================
# EXÉCUTION
# ============================================================

def execute_optimization(config) -> bool:
    """Exécute l'optimisation scientifique."""
    base_inputs = st.session_state.get("base_case_inputs")

    if base_inputs is None:
        render_warning("Exécutez d'abord une simulation du cas de base.")
        return False

    if config is None:
        render_error("La configuration d'optimisation est indisponible.")
        return False

    # Un échec ne doit pas laisser d'anciens résultats à l'écran.
    st.session_state["optimization_result"] = None
    st.session_state["optimization_report"] = None

    try:
        with st.spinner("Recherche des solutions optimales en cours..."):
            result = run_optimization(inputs=base_inputs, optimization_config=config)

        if result is None:
            raise RuntimeError("Le simulateur n'a retourné aucun résultat.")

        st.session_state["optimization_result"] = result
        st.session_state["optimization_error"] = None
        return True

    except Exception as exc:
        _store_exception("_brixia_last_optimization_exception", exc)
        st.session_state["optimization_error"] = (
            "L'optimisation a échoué. Vérifiez la configuration "
            "et la disponibilité du moteur scientifique."
        )
        return False


# ============================================================
# INDICATEURS GLOBAUX
# ============================================================

def render_optimization_kpis(result) -> None:
    """Présente les indicateurs globaux de l'optimisation."""
    _kpi_row([
        {"label": "Simulations totales", "value": format_number(result.total_simulations, 0)},
        {"label": "Solutions admissibles", "value": format_number(result.feasible_candidates, 0)},
        {"label": "Simulations échouées", "value": format_number(result.failed_simulations, 0)},
        {"label": "Solutions rejetées", "value": format_number(result.rejected_candidates, 0)},
    ])


# ============================================================
# MEILLEURE SOLUTION
# ============================================================

def _objective_display(candidate, objective: str) -> tuple[str, str]:
    """Libellé et valeur de l'objectif pour la meilleure solution."""
    if objective == "maximize_sucrose_recovery":
        return "Récupération du saccharose", format_percentage(candidate.sucrose_recovery)

    if objective == "minimize_thermal_duty":
        value = (
            f"{format_number(candidate.thermal_duty_kW)} kW"
            if candidate.thermal_duty_kW is not None
            else "Non disponible"
        )
        return "Puissance thermique estimée", value

    return "Valeur de la fonction objectif", format_number(candidate.objective_value)


def render_best_candidate(result) -> None:
    """Affiche la meilleure solution trouvée."""
    _section_title("Meilleure solution")

    try:
        candidate = result.best_candidate
    except Exception as exc:
        # Le simulateur peut lever une erreur lorsqu'aucune solution admissible n'existe.
        _store_exception("_brixia_last_optimization_exception", exc)
        render_warning("Aucune meilleure solution n'est disponible pour ce résultat.")
        return

    if candidate is None:
        render_warning("Aucune solution admissible n'a été trouvée dans le domaine de recherche.")
        return

    objective = result.config.objective
    label, value = _objective_display(candidate, objective)
    _metric_card(label, value)

    inputs = candidate.inputs
    parameters = [
        {"Paramètre": "Nombre d'effets", "Valeur": _text(inputs.number_of_effects)},
        {"Paramètre": "Concentration cible", "Valeur": format_percentage(inputs.target_soluble_solids_fraction)},
        {"Paramètre": "Température de cristallisation", "Valeur": f"{inputs.crystallization_temperature_C:.2f} °C"},
        {"Paramètre": "Eau évaporée au cristalliseur", "Valeur": f"{inputs.crystallizer_evaporated_water_kg_h:.2f} kg/h"},
        {"Paramètre": "Débit de semences", "Valeur": f"{inputs.seed_crystals_kg_h:.2f} kg/h"},
    ]

    thermal = (
        f"{format_number(candidate.thermal_duty_kW)} kW"
        if candidate.thermal_duty_kW is not None
        else "Non disponible"
    )
    performances = [
        {"Indicateur": "Masse de cristaux", "Valeur": f"{format_number(candidate.crystal_mass_kg_h)} kg/h"},
        {"Indicateur": "Croissance nette des cristaux", "Valeur": f"{format_number(candidate.net_crystal_growth_kg_h)} kg/h"},
        {"Indicateur": "Débit de sirop", "Valeur": f"{format_number(candidate.syrup_flow_kg_h)} kg/h"},
        {"Indicateur": "Eau évaporée", "Valeur": f"{format_number(candidate.evaporated_water_kg_h)} kg/h"},
        {"Indicateur": "Concentration obtenue", "Valeur": format_percentage(candidate.achieved_concentration)},
        {"Indicateur": "Liqueur mère", "Valeur": f"{format_number(candidate.mother_liquor_mass_kg_h)} kg/h"},
        {"Indicateur": "Puissance thermique estimée", "Valeur": thermal},
        {"Indicateur": "Valeur de la fonction objectif", "Valeur": format_number(candidate.objective_value)},
    ]

    left, right = st.columns(2, gap="small")

    with left:
        with st.container(border=True):
            _subsection_title("Paramètres opératoires optimaux")
            render_dataframe(pd.DataFrame(parameters))

    with right:
        with st.container(border=True):
            _subsection_title("Performances obtenues")
            render_dataframe(pd.DataFrame(performances))

    _subsection_title("Contrôle des bilans")

    col1, col2 = st.columns(2, gap="small")
    with col1:
        if candidate.evaporator_mass_balance_closed:
            render_success("Bilan massique de l'évaporateur fermé.")
        else:
            render_warning("Bilan massique de l'évaporateur non fermé.")

    with col2:
        if candidate.crystallizer_mass_balance_closed:
            render_success("Bilan massique du cristalliseur fermé.")
        else:
            render_warning("Bilan massique du cristalliseur non fermé.")

    st.info(
        "Le bilan énergétique n'est pas contrôlé pour les solutions d'optimisation : "
        "la puissance thermique affichée est une estimation du modèle et ne doit pas "
        "être considérée comme validée."
    )


# ============================================================
# CLASSEMENT DES SOLUTIONS
# ============================================================

def render_top_candidates(result) -> None:
    """Affiche les meilleures solutions admissibles."""
    _section_title("Classement des meilleures solutions")

    candidates = result.top_candidates
    if not candidates:
        st.info("Aucune solution admissible à classer.")
        return

    rows = []
    for rank, candidate in enumerate(candidates, start=1):
        rows.append({
            "Rang": rank,
            "Nombre d'effets": candidate.inputs.number_of_effects,
            "Concentration cible (%)": candidate.inputs.target_soluble_solids_fraction * 100,
            "Température (°C)": candidate.inputs.crystallization_temperature_C,
            "Eau cristalliseur (kg/h)": candidate.inputs.crystallizer_evaporated_water_kg_h,
            "Semences (kg/h)": candidate.inputs.seed_crystals_kg_h,
            "Cristaux (kg/h)": candidate.crystal_mass_kg_h,
            "Récupération (%)": candidate.sucrose_recovery * 100,
            "Puissance thermique (kW)": candidate.thermal_duty_kW,
            "Valeur objectif": candidate.objective_value,
        })

    render_dataframe(pd.DataFrame(rows).round(2))


# ============================================================
# GRAPHIQUE
# ============================================================

def render_optimization_chart(result) -> None:
    """Graphique des solutions admissibles (thème clair BRIXIA)."""
    _section_title("Visualisation des solutions")

    try:
        dataframe = optimization_to_dataframe(result)
    except Exception as exc:
        _store_exception("_brixia_last_optimization_exception", exc)
        st.warning("Impossible de préparer les données du graphique.")
        return

    if dataframe is None or dataframe.empty:
        st.info("Aucune donnée disponible pour le graphique.")
        return

    required = {"thermal_duty_kW", "sucrose_recovery", "number_of_effects"}
    if not required.issubset(dataframe.columns):
        st.warning("Les indicateurs nécessaires au graphique sont absents des résultats.")
        return

    dataframe = dataframe.dropna(subset=["thermal_duty_kW", "sucrose_recovery"]).copy()
    if dataframe.empty:
        st.info("Aucun point exploitable pour la visualisation.")
        return

    dataframe["recovery_pct"] = dataframe["sucrose_recovery"] * 100
    dataframe["effects_label"] = dataframe["number_of_effects"].astype(str)

    layout = _plotly_layout()
    colors = PLOT_COLORS

    figure = px.scatter(
        dataframe,
        x="thermal_duty_kW",
        y="recovery_pct",
        color="effects_label",
        color_discrete_sequence=layout["colorway"],
        hover_data=[
            column
            for column in ("crystal_mass_kg_h", "achieved_concentration", "objective_value")
            if column in dataframe.columns
        ],
        labels={
            "thermal_duty_kW": "Puissance thermique estimée (kW)",
            "recovery_pct": "Récupération du saccharose (%)",
            "effects_label": "Nombre d'effets",
        },
    )

    # Étoile sur la meilleure solution, si elle existe.
    try:
        best = result.best_candidate
    except Exception:
        best = None

    if best is not None and best.thermal_duty_kW is not None:
        figure.add_trace(go.Scatter(
            x=[best.thermal_duty_kW],
            y=[best.sucrose_recovery * 100],
            mode="markers",
            name="Meilleure solution",
            marker={
                "symbol": "star",
                "size": 16,
                "color": colors["accent"],
                "line": {"width": 2, "color": colors["text"]},
            },
        ))

    figure.update_layout(**layout)
    figure.update_layout(
        title={
            "text": "Compromis entre énergie et récupération du saccharose",
            "font": {"size": 15, "color": colors["text"], "family": FONT_FAMILY},
        },
        height=CHART_HEIGHT_PX,
    )

    with st.container(border=True):
        st.plotly_chart(figure, use_container_width=True)

    st.caption(
        "Chaque point représente une solution admissible. Le graphique montre le "
        "compromis entre performance énergétique estimée et récupération du saccharose."
    )


# ============================================================
# RAPPORT
# ============================================================

@_fragment
def render_optimization_report(result) -> None:
    """Génère et télécharge le rapport d'optimisation (fragment isolé)."""
    _section_title("Rapport d'optimisation")

    with st.container(key="opt_report"):
        if st.button(
            "Générer le rapport d'optimisation",
            icon=":material/description:",
            key="generate_optimization_report",
            use_container_width=True,
        ):
            try:
                path = create_optimization_report(result)
                if path is None:
                    raise RuntimeError("Le générateur n'a retourné aucun chemin.")
                st.session_state["optimization_report"] = str(path)
                render_success("Rapport généré avec succès.")
            except Exception as exc:
                _store_exception("_brixia_last_report_exception", exc)
                render_error("Impossible de générer le rapport d'optimisation.")

    report_path = st.session_state.get("optimization_report")
    if not report_path:
        return

    report_file = Path(report_path)

    if not report_file.is_file():
        st.warning("Le fichier du rapport n'est plus disponible.")
        return

    render_download_button(
        report_file,
        label="Télécharger le rapport TXT",
        key="download_optimization_report",
    )

    json_path = report_file.with_suffix(".json")
    if json_path.is_file():
        render_download_button(
            json_path,
            label="Télécharger les données JSON",
            key="download_optimization_json",
        )


# ============================================================
# RÉSULTATS
# ============================================================

def render_optimization_results() -> None:
    """Affiche tous les résultats d'optimisation."""
    result = st.session_state.get("optimization_result")

    if result is None:
        st.info("Aucune optimisation n'a encore été réalisée.")
        return

    _section_title("3 · Bilan de l'optimisation")

    result_objective = getattr(getattr(result, "config", None), "objective", None)
    if result_objective in OBJECTIVES:
        st.caption(f"Objectif des résultats affichés : {OBJECTIVES[result_objective]['label']}.")

    render_optimization_kpis(result)
    render_best_candidate(result)
    render_top_candidates(result)
    render_optimization_chart(result)
    render_optimization_report(result)


# ============================================================
# PAGE PRINCIPALE
# ============================================================

def render_optimization_page(show_title: bool = True) -> None:
    """
    Construit la page complète d'optimisation.

    show_title=False permet de l'intégrer comme onglet
    de la page Analyse sans doubler le titre.
    """
    initialize_optimization_state()
    _apply_page_layout()

    with st.container(key="opt_root"):

        if show_title:
            _render_title()

        if st.session_state.get("base_case_inputs") is None:
            st.warning("Exécutez d'abord une simulation de référence dans la page Simulation.")
            if st.button(
                "Ouvrir la simulation",
                icon=":material/science:",
                key="optimization_open_simulation",
            ):
                try:
                    st.switch_page(SIMULATION_PAGE_PATH)
                except Exception:
                    st.warning("La navigation automatique n'est pas disponible. Utilisez le menu latéral.")
            return

        objective = render_objective_selector()

        config, total = render_optimization_configuration(objective)
        if config is None:
            return

        with st.container(key="opt_run"):
            if st.button(
                "Lancer l'optimisation",
                icon=":material/play_arrow:",
                type="primary",
                use_container_width=True,
                key="run_optimization",
                disabled=total == 0,
            ):
                if execute_optimization(config):
                    render_success("Optimisation terminée avec succès.")
                else:
                    render_error(
                        st.session_state.get(
                            "optimization_error",
                            "Une erreur est survenue pendant l'optimisation.",
                        )
                    )

        render_optimization_results()


def main() -> None:
    """Point d'entrée compatible avec st.Page."""
    render_optimization_page()


if __name__ == "__main__":
    main()