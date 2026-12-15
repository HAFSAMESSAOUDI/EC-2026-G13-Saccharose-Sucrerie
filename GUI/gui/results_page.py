"""
gui/results_page.py
============================================================
BRIXIA - Page Résultats (outil d'ingénierie)
============================================================

Présentation uniquement : tous les calculs sont réalisés par le
moteur scientifique ; cette page ne fait que lire et présenter.

Internationalisation :
    - Français
    - English
    Tous les textes passent par utils.i18n.t().

Les rapports sont proposés au téléchargement en PDF uniquement.
============================================================
"""

from __future__ import annotations

import math
import unicodedata
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.simulator_connector import (
    get_figures_directory,
    get_reports_directory,
    get_tables_directory,
)
from gui.components import (
    notify,
    render_dataframe,
    render_download_button,
)
from gui.theme_manager import get_current_theme_colors
from utils.helpers import to_plain_dict
from utils.i18n import current_language_code, t
from utils.pdf_export import file_to_pdf


# ============================================================
# 1. CONFIGURATION
# ============================================================

TITLE_COLUMNS = [0.25, 6.15, 1.6]
TOPBAR_COLUMNS = [7.4, 1.6]

PAGE_GAP_REM = 1.3
CHART_HEIGHT_PX = 340

FONT_FAMILY = '"IBM Plex Sans", "Inter", "Segoe UI", system-ui, sans-serif'

# Valeurs internes conservées pour ne pas modifier le filtrage
# des fichiers ni les valeurs déjà enregistrées en session.
CATEGORY_OPTIONS = [
    "Tous les résultats",
    "Cas de base",
    "Sensibilité",
    "Optimisation",
    "Autres",
]

CATEGORY_LABEL_KEYS = {
    "Tous les résultats": "results.category.all",
    "Cas de base": "results.category.base_case",
    "Sensibilité": "results.category.sensitivity",
    "Optimisation": "results.category.optimization",
    "Autres": "results.category.other",
}

FILE_TYPE_LABEL_KEYS = {
    "Rapport": "results.file_type.report",
    "Figure": "results.file_type.figure",
    "Tableau": "results.file_type.table",
}

FILE_EXTENSIONS = {
    "Rapport": (".txt", ".pdf", ".json"),
    "Figure": (".png", ".jpg", ".jpeg", ".webp"),
    "Tableau": (".csv", ".xlsx"),
}

# Formats de rapports acceptés en entrée : tous sont présentés en PDF.
REPORT_SOURCE_EXTENSIONS = (".pdf", ".txt", ".md", ".json")

# Valeur interne du choix « sans référence » (ne peut pas être un nom de cas).
NO_REFERENCE = "__no_reference__"

MAX_PREVIEW_CHARACTERS = 15000
MAX_PREVIEW_ROWS = 100
MAX_COMPARED_CASES = 4

METRIC_KEYS = {
    "steam": ["steam_consumption_kg_h"],
    "evaporated": [
        "evaporated_water_kg_h",
        "evaporation_rate_kg_h",
    ],
    "syrup_brix": [
        "syrup_brix",
        "brix",
        "target_syrup_brix_percent",
    ],
    "efficiency": ["thermal_efficiency", "efficiency"],
    "heat_duty": ["heat_duty_kw", "heat_duty"],
    # Valeur fournie par le moteur, si elle existe.
    "steam_economy": ["steam_economy", "steam_economy_ratio"],
}

EFFECT_LIST_KEYS = [
    "effects",
    "effect_results",
    "evaporator_effects",
]

EFFECT_COLUMNS = {
    "effect": [
        "effect",
        "effect_number",
        "effect_index",
        "name",
    ],
    "vapor": [
        "vapor_flow_kg_h",
        "vapour_flow_kg_h",
        "evaporation_kg_h",
        "evaporated_water_kg_h",
    ],
    "temperature": [
        "vapor_temperature_c",
        "temperature_c",
        "temperature",
    ],
}

# Les clés techniques restent inchangées.
# Seuls les libellés présentés à l'utilisateur sont traduits.
FIELD_LABEL_KEYS = {
    "feed_flow_kg_h": "results.fields.feed_flow",
    "feed_temperature_c": "results.fields.feed_temperature",
    "feed_brix_percent": "results.fields.feed_brix",
    "target_syrup_brix_percent": "results.fields.target_syrup_brix",
    "juice_purity_percent": "results.fields.juice_purity",
    "number_of_effects": "results.fields.number_of_effects",
    "live_steam_pressure_bar": "results.fields.live_steam_pressure",
    "steam_pressure_bar": "results.fields.steam_pressure",
    "steam_consumption_kg_h": "results.fields.steam_consumption",
    "evaporated_water_kg_h": "results.fields.evaporated_water",
    "evaporation_rate_kg_h": "results.fields.evaporation_rate",
    "syrup_flow_kg_h": "results.fields.syrup_flow",
    "syrup_flow": "results.fields.syrup_flow",
    "feed_flow": "results.fields.feed_flow",
    "feed_temperature": "results.fields.feed_temperature",
    "syrup_brix": "results.fields.syrup_brix",
    "brix": "results.fields.brix",
    "temperature_c": "results.fields.temperature",
    "temperature": "results.fields.temperature",
    "pressure_bar": "results.fields.pressure",
    "heat_duty_kw": "results.fields.heat_duty",
    "heat_duty": "results.fields.heat_duty",
    "energy_consumption_kwh": "results.fields.energy_consumption",
    "energy_consumption": "results.fields.energy_consumption",
    "thermal_efficiency": "results.fields.thermal_efficiency",
    "efficiency": "results.fields.efficiency",
    "total_simulations": "results.fields.total_simulations",
    "successful_simulations": "results.fields.successful_simulations",
    "failed_simulations": "results.fields.failed_simulations",
    "feasible_candidates": "results.fields.feasible_candidates",
    "best_objective_value": "results.fields.best_objective_value",
    "objective_value": "results.fields.objective_value",
    "success_rate": "results.fields.success_rate",
    "total_checks": "results.fields.total_checks",
    "passed_checks": "results.fields.passed_checks",
    "failed_checks": "results.fields.failed_checks",
    "is_valid": "results.fields.is_valid",
}

FIELD_UNITS = {
    "feed_flow_kg_h": "kg/h",
    "feed_flow": "kg/h",
    "syrup_flow_kg_h": "kg/h",
    "syrup_flow": "kg/h",
    "evaporated_water_kg_h": "kg/h",
    "evaporation_rate_kg_h": "kg/h",
    "steam_consumption_kg_h": "kg/h",
    "feed_temperature_c": "°C",
    "feed_temperature": "°C",
    "temperature_c": "°C",
    "temperature": "°C",
    "target_syrup_brix_percent": "%",
    "feed_brix_percent": "%",
    "juice_purity_percent": "%",
    "syrup_brix": "°Bx",
    "brix": "°Bx",
    "live_steam_pressure_bar": "bar",
    "steam_pressure_bar": "bar",
    "pressure_bar": "bar",
    "heat_duty_kw": "kW",
    "heat_duty": "kW",
    "energy_consumption_kwh": "kWh",
    "energy_consumption": "kWh",
    "thermal_efficiency": "%",
    "efficiency": "%",
    "success_rate": "%",
}

# st.fragment n'existe que dans les versions récentes de Streamlit.
_fragment = getattr(st, "fragment", None) or (lambda func: func)


# ============================================================
# 2. OUTILS DE PRÉSENTATION (langue, couleurs, tableaux)
# ============================================================

def _colors() -> dict[str, Any]:
    """Couleurs du thème actif."""
    return get_current_theme_colors()


def _series_colors() -> list[str]:
    """Couleurs des séries de graphiques, issues du thème."""
    c = _colors()
    return [
        c["chart_primary"],
        c["chart_secondary"],
        c["success"],
        c["warning"],
        c["accent"],
        c["error"],
    ]


def _format_number(number: float, decimals: int = 2) -> str:
    """Formate un nombre selon la langue (fr : 1 234,50 ; en : 1,234.50)."""
    text = f"{number:,.{decimals}f}"

    if current_language_code() == "fr":
        return text.replace(",", " ").replace(".", ",")

    return text


def _format_datetime(timestamp: float) -> str:
    """Date et heure selon la langue active."""
    pattern = "%d/%m/%Y %H:%M" if current_language_code() == "fr" else "%Y-%m-%d %H:%M"
    return datetime.fromtimestamp(timestamp).strftime(pattern)


def _col(name: str) -> str:
    """Titre traduit d'une colonne de tableau de la page."""
    return t(f"results.table.{name}")


def _category_label(category: str) -> str:
    """Traduit une catégorie sans modifier sa valeur interne."""
    key = CATEGORY_LABEL_KEYS.get(category)
    return t(key) if key else category


def _file_type_label(file_type: str) -> str:
    """Traduit le type de fichier affiché."""
    key = FILE_TYPE_LABEL_KEYS.get(file_type)
    return t(key) if key else file_type


# ============================================================
# 3. MISE EN PAGE
# ============================================================

def _render_html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _section_title(text: str) -> None:
    """Titre de section en petites capitales."""
    c = _colors()
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{c["muted_text"]};margin:4px 0 0;">'
        f"{escape(text)}</div>"
    )


def _subsection_title(text: str) -> None:
    """Sous-titre à l'intérieur d'un onglet."""
    c = _colors()
    _render_html(
        f'<div style="font-size:16px;font-weight:700;color:{c["secondary"]};margin:2px 0 0;">'
        f"{escape(text)}</div>"
    )


def _apply_page_layout() -> None:
    """Espacements, onglets et cartes alignés sur l'accueil."""
    c = _colors()
    _render_html(
        f"""
        <style>
          .st-key-res_root [data-testid="stVerticalBlock"] {{
              gap:{PAGE_GAP_REM}rem;
          }}
          .st-key-res_root [data-testid="stVerticalBlockBorderWrapper"] {{
              padding:0;
          }}
          .st-key-res_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1rem 1.2rem;
          }}
          .st-key-res_root [data-baseweb="tab-list"] {{
              gap:.4rem;
          }}
          .st-key-res_root button[role="tab"] {{
              font-weight:600;
              padding:.55rem 1rem;
          }}
          .st-key-res_root button[role="tab"][aria-selected="true"] {{
              color:{c['secondary']};
          }}
          .st-key-res_root [data-baseweb="tab-highlight"] {{
              background:{c['accent']};
          }}
          .st-key-res_root [data-testid="stExpander"] summary {{
              font-weight:600;
              padding:.7rem 1rem;
          }}
        </style>
        """
    )


def _render_title() -> None:
    """Titre centré, même présentation que l'accueil."""
    c = _colors()

    _, col_title, _ = st.columns(TITLE_COLUMNS, vertical_alignment="center", gap="small")

    with col_title:
        _render_html(
            f"""
            <div style="text-align:center;padding:4px 0 2px;">
                <h1 style="margin:0;font-size:36px;font-weight:700;line-height:1.15;
                           color:{c['secondary']};letter-spacing:-.015em;">
                    {escape(t("results.title"))}
                </h1>
                <div style="font-size:16px;color:{c['muted_text']};margin-top:9px;">
                    {escape(t("results.scope"))}
                </div>
            </div>
            """
        )


# ============================================================
# 4. INITIALISATION
# ============================================================

def initialize_results_state() -> None:
    """Initialise les variables de session de la page."""
    defaults = {
        "results_selected_category": "Tous les résultats",
        "results_selected_file": None,
        "results_history": [],
        "results_reference": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ============================================================
# 5. OUTILS INTERNES
# ============================================================

def _get_field(result: Any, field_name: str, default: Any = None) -> Any:
    """Récupère une valeur depuis un dictionnaire ou un objet."""
    if result is None:
        return default
    if isinstance(result, dict):
        return result.get(field_name, default)
    return getattr(result, field_name, default)


def _convert_result_to_dict(result: Any) -> dict | list | None:
    """Convertit un résultat scientifique en structure Python."""
    try:
        converted = to_plain_dict(result)
        return converted if isinstance(converted, (dict, list)) else None
    except Exception:
        return None


def _to_float(value: Any) -> float | None:
    """Convertit en nombre fini, sinon None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _format_metric(value: Any, decimals: int = 2) -> str:
    """Formate une valeur numérique."""
    if value is None:
        return t("results.not_available")
    if isinstance(value, bool):
        return t("results.yes") if value else t("results.no")
    number = _to_float(value)
    if number is None:
        return str(value) if isinstance(value, str) else t("results.not_available")
    return _format_number(number, decimals)


def _normalize_text(value: str) -> str:
    """Normalise un texte pour faciliter sa classification."""
    normalized = unicodedata.normalize("NFKD", str(value))
    return "".join(c for c in normalized if not unicodedata.combining(c)).lower()


def _humanize_field(field_name: str) -> str:
    """Transforme un nom de variable en libellé lisible."""
    if field_name in FIELD_LABEL_KEYS:
        return t(FIELD_LABEL_KEYS[field_name])

    text = str(field_name).replace("_", " ").strip()
    return text[:1].upper() + text[1:]


def _format_scientific_value(field_name: str, value: Any) -> str:
    """Formate une donnée scientifique avec son unité."""
    if value is None:
        return t("results.not_available")
    if isinstance(value, bool):
        return t("results.yes") if value else t("results.no")
    if isinstance(value, (int, float)):
        formatted = _format_metric(value)
        unit = FIELD_UNITS.get(field_name, "")
        return f"{formatted} {unit}".strip()
    if isinstance(value, str):
        return value
    return t("results.data_available")


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def _flatten_scalar_fields(
    data: Any,
    depth: int = 0,
    max_depth: int = 4,
) -> list[dict[str, str]]:
    """Extrait les valeurs simples d'un résultat, sans afficher de JSON."""
    rows: list[dict[str, str]] = []
    if depth > max_depth or not isinstance(data, dict):
        return rows

    technical = {
        "checks",
        "warnings",
        "errors",
        "metadata",
        "debug",
        "traceback",
    }

    parameter_col = _col("parameter")
    value_col = _col("value")

    for key, value in data.items():
        key = str(key)
        if key.startswith("_"):
            continue

        if _is_scalar(value):
            if _normalize_text(key) in technical:
                continue

            rows.append({
                parameter_col: _humanize_field(key),
                value_col: _format_scientific_value(key, value),
            })

        elif isinstance(value, dict):
            rows.extend(_flatten_scalar_fields(value, depth + 1, max_depth))

    return rows


def _find_first(
    data: Any,
    keys: list[str],
    depth: int = 0,
    max_depth: int = 4,
) -> float | None:
    """Cherche récursivement la première valeur numérique parmi des clés candidates."""
    if depth > max_depth or not isinstance(data, dict):
        return None

    for key in keys:
        number = _to_float(data.get(key))
        if number is not None:
            return number

    for value in data.values():
        if isinstance(value, dict):
            found = _find_first(value, keys, depth + 1, max_depth)
            if found is not None:
                return found

    return None


def _safe_existing_file(path_value: Any) -> Path | None:
    """Retourne un chemin uniquement si le fichier existe."""
    if path_value is None:
        return None
    try:
        path = Path(path_value).expanduser().resolve()
        return path if path.is_file() else None
    except (TypeError, ValueError, OSError):
        return None


# ============================================================
# 6. INDICATEURS CLÉS ET PROFILS
# ============================================================

def _extract_key_metrics(result_dict: dict | None) -> dict[str, float | None]:
    """Extrait les indicateurs clés du cas de base."""
    if not isinstance(result_dict, dict):
        return {}

    metrics = {
        name: _find_first(result_dict, keys)
        for name, keys in METRIC_KEYS.items()
    }

    # Valeur du moteur en priorité ; rapport de secours si elle est absente.
    if metrics.get("steam_economy") is None:
        steam = metrics.get("steam")
        evaporated = metrics.get("evaporated")

        metrics["steam_economy"] = (
            evaporated / steam
            if steam and evaporated and steam > 0
            else None
        )

    return metrics


def _pick_column(columns: list[str], candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in columns:
            return candidate
    return None


def _extract_effects_dataframe(result_dict: dict | None) -> pd.DataFrame | None:
    """
    Construit un tableau par effet si le simulateur le fournit.

    Colonnes internes : "effect", "vapor", "temperature"
    (traduites seulement à l'affichage).
    """
    if not isinstance(result_dict, dict):
        return None

    def search(data: Any, depth: int = 0) -> list | None:
        if depth > 3 or not isinstance(data, dict):
            return None

        for key in EFFECT_LIST_KEYS:
            value = data.get(key)
            if (
                isinstance(value, list)
                and len(value) >= 2
                and all(isinstance(item, dict) for item in value)
            ):
                return value

        for value in data.values():
            found = search(value, depth + 1)
            if found:
                return found

        return None

    effects = search(result_dict)
    if not effects:
        return None

    try:
        frame = pd.DataFrame(effects)
    except Exception:
        return None

    columns = [str(column) for column in frame.columns]

    effect_col = _pick_column(columns, EFFECT_COLUMNS["effect"])
    vapor_col = _pick_column(columns, EFFECT_COLUMNS["vapor"])
    temp_col = _pick_column(columns, EFFECT_COLUMNS["temperature"])

    if vapor_col is None and temp_col is None:
        return None

    result = pd.DataFrame({
        "effect": (
            frame[effect_col].astype(str)
            if effect_col
            else [f"E{i + 1}" for i in range(len(frame))]
        ),
    })

    if vapor_col:
        result["vapor"] = pd.to_numeric(frame[vapor_col], errors="coerce")

    if temp_col:
        result["temperature"] = pd.to_numeric(frame[temp_col], errors="coerce")

    return result


def _style_figure(figure: go.Figure, title: str, y_label: str) -> go.Figure:
    """Applique le style BRIXIA à un graphique Plotly."""
    c = _colors()

    figure.update_layout(
        title={
            "text": title,
            "font": {"size": 15, "color": c["text"], "family": FONT_FAMILY},
        },
        paper_bgcolor=c["surface"],
        plot_bgcolor=c["surface"],
        font={"color": c["muted_text"], "size": 12, "family": FONT_FAMILY},
        margin={"l": 40, "r": 20, "t": 50, "b": 40},
        legend={"orientation": "h", "y": 1.12, "x": 1, "xanchor": "right"},
        yaxis={"title": y_label, "gridcolor": c["border"], "zeroline": False},
        xaxis={"gridcolor": c["border"]},
        height=CHART_HEIGHT_PX,
    )

    return figure


# ============================================================
# 7. CARTES DE MÉTRIQUES
# ============================================================

def _delta_text(
    current: float | None,
    reference: float | None,
    unit: str = "",
) -> str | None:
    """Écart relatif en pourcentage par rapport à la référence."""
    if current is None or reference is None or reference == 0:
        return None

    percent = (current - reference) / abs(reference) * 100
    text = f"{percent:+.1f}"

    if current_language_code() == "fr":
        return f"{text.replace('.', ',')} %{unit}"

    return f"{text}%{unit}"


def _metric_card(
    label: str,
    value: str,
    delta: str | None = None,
    inverse: bool = False,
    help_text: str | None = None,
) -> None:
    """
    Carte de métrique. L'écart par rapport à la référence est vert quand
    il est favorable (négatif si inverse), rouge sinon.
    """
    c = _colors()
    delta_html = ""

    if delta:
        is_negative = delta.strip().startswith(("-", "−"))
        favorable = is_negative if inverse else not is_negative
        color = c["success"] if favorable else c["error"]
        arrow = "▼" if is_negative else "▲"

        delta_html = (
            f'<div style="font-size:13px;font-weight:600;color:{color};margin-top:6px;">'
            f"{arrow} {escape(delta.lstrip('+-−'))}</div>"
        )

    title_attr = f' title="{escape(help_text, quote=True)}"' if help_text else ""

    with st.container(border=True):
        _render_html(
            f"""
            <div{title_attr}>
                <div style="font-size:11.5px;font-weight:700;letter-spacing:.08em;
                            text-transform:uppercase;color:{c['muted_text']};">
                    {escape(label)}
                </div>
                <div style="font-size:24px;font-weight:700;color:{c['text']};
                            line-height:1.25;margin-top:8px;">
                    {escape(value)}
                </div>
                {delta_html}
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


def _get_reference_metrics() -> dict | None:
    """Retourne les indicateurs du cas de référence mémorisé."""
    reference_name = st.session_state.get("results_reference")
    if not reference_name:
        return None

    for case in st.session_state.get("results_history", []):
        if case["name"] == reference_name:
            return case["metrics"]

    return None


# ============================================================
# 8. ONGLET SYNTHÈSE
# ============================================================

def _scientific_or_na(field: str, value: float | None) -> str:
    """Valeur formatée avec unité, ou « non applicable »."""
    if value is None:
        return t("results.not_applicable")
    return _format_scientific_value(field, value)


def render_summary_tab() -> None:
    """Indicateurs clés et état des calculs."""
    base_result = st.session_state.get("base_case_result")
    sensitivity_result = st.session_state.get("sensitivity_result")
    optimization_result = st.session_state.get("optimization_result")

    result_dict = _convert_result_to_dict(base_result)
    metrics = _extract_key_metrics(result_dict if isinstance(result_dict, dict) else None)
    reference = _get_reference_metrics() or {}

    if base_result is None:
        st.info(t("results.no_simulation"))
    else:
        columns = st.columns(4, gap="small")

        with columns[0]:
            _metric_card(
                t("results.metrics.steam_consumption"),
                _scientific_or_na("steam_consumption_kg_h", metrics.get("steam")),
                _delta_text(metrics.get("steam"), reference.get("steam")),
                inverse=True,
                help_text=t("results.help.steam_consumption"),
            )

        with columns[1]:
            economy = metrics.get("steam_economy")
            _metric_card(
                t("results.metrics.steam_economy"),
                _format_metric(economy) if economy is not None else t("results.not_applicable"),
                _delta_text(economy, reference.get("steam_economy")),
                help_text=t("results.help.steam_economy"),
            )

        with columns[2]:
            _metric_card(
                t("results.metrics.evaporated_water"),
                _scientific_or_na("evaporated_water_kg_h", metrics.get("evaporated")),
                _delta_text(metrics.get("evaporated"), reference.get("evaporated")),
            )

        with columns[3]:
            _metric_card(
                t("results.metrics.syrup_brix"),
                _scientific_or_na("syrup_brix", metrics.get("syrup_brix")),
                _delta_text(metrics.get("syrup_brix"), reference.get("syrup_brix")),
            )

    _section_title(t("results.calculation_status"))

    _kpi_row([
        {
            "label": t("results.base_case"),
            "value": t("results.available") if base_result is not None else t("results.not_performed"),
        },
        {
            "label": t("results.sensitivity"),
            "value": t("results.available") if sensitivity_result is not None else t("results.not_performed"),
        },
        {
            "label": t("results.optimization"),
            "value": t("results.available") if optimization_result is not None else t("results.not_performed"),
        },
    ])

    if base_result is not None:
        _section_title(t("results.remember_case"))

        form_columns = st.columns([3, 1], gap="small")

        with form_columns[0]:
            case_name = st.text_input(
                t("results.case_name"),
                key="results_case_name",
                placeholder=t("results.case_name_placeholder"),
                label_visibility="collapsed",
            )

        with form_columns[1]:
            if st.button(
                t("results.remember"),
                icon=":material/bookmark_add:",
                use_container_width=True,
                key="results_save_case",
            ):
                _save_case(case_name.strip(), metrics)


def _save_case(name: str, metrics: dict) -> None:
    """Enregistre le cas courant pour la comparaison."""
    if not name:
        st.warning(t("results.enter_case_name"))
        return

    history = st.session_state["results_history"]

    if any(case["name"] == name for case in history):
        st.warning(t("results.duplicate_case"))
        return

    history.append({
        "name": name,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "metrics": dict(metrics),
    })

    notify("notif.results.case_saved", "success", name=name)
    st.success(t("results.case_saved", name=name))


# ============================================================
# 9. ONGLET PROFILS PAR EFFET
# ============================================================

def render_profiles_tab() -> None:
    """Graphiques vapeur et température par effet."""
    result_dict = _convert_result_to_dict(st.session_state.get("base_case_result"))

    effects = _extract_effects_dataframe(
        result_dict if isinstance(result_dict, dict) else None
    )

    if effects is None:
        st.info(t("results.profiles_unavailable"))
        return

    series = _series_colors()
    columns = st.columns(2, gap="small")

    with columns[0]:
        with st.container(border=True):
            if "vapor" in effects:
                figure = go.Figure(go.Bar(
                    x=effects["effect"],
                    y=effects["vapor"],
                    marker_color=series[0],
                    name=t("results.chart.vapor"),
                ))

                st.plotly_chart(
                    _style_figure(figure, t("results.chart.steam_by_effect"), "kg/h"),
                    use_container_width=True,
                )
            else:
                st.info(t("results.vapor_unavailable"))

    with columns[1]:
        with st.container(border=True):
            if "temperature" in effects:
                figure = go.Figure(go.Scatter(
                    x=effects["effect"],
                    y=effects["temperature"],
                    mode="lines+markers",
                    line={"color": series[0], "width": 3},
                    marker={"size": 8},
                    name=t("results.chart.temperature"),
                ))

                st.plotly_chart(
                    _style_figure(figure, t("results.chart.temperature_by_effect"), "°C"),
                    use_container_width=True,
                )
            else:
                st.info(t("results.temperature_unavailable"))

    with st.expander(t("results.effect_table"), expanded=False):
        render_dataframe(effects.rename(columns={
            "effect": _col("effect"),
            "vapor": _col("vapor"),
            "temperature": _col("temperature"),
        }))


# ============================================================
# 10. ONGLET BILANS
# ============================================================

def _render_scalar_results(
    result: Any,
    excluded_fields: set[str] | None = None,
) -> None:
    """Présente les champs simples d'un résultat sous forme de tableau."""
    data = _convert_result_to_dict(result)

    if data is None:
        st.info(t("results.no_detailed_data"))
        return

    if isinstance(data, list):
        rows = []

        for index, item in enumerate(data):
            if isinstance(item, dict):
                for row in _flatten_scalar_fields(item):
                    rows.append({
                        _col("element"): f"{_col('result')} {index + 1}",
                        **row,
                    })

        if rows:
            render_dataframe(rows)
        else:
            st.info(t("results.no_tabular_data"))

        return

    excluded = excluded_fields or set()
    parameter_col = _col("parameter")

    rows = [
        row
        for row in _flatten_scalar_fields(data)
        if row[parameter_col] not in excluded
    ]

    if not rows:
        st.info(t("results.no_additional_indicators"))
        return

    render_dataframe(rows)


def render_base_case_results() -> None:
    """Résultats du cas de base."""
    result = st.session_state.get("base_case_result")

    if result is None:
        st.info(t("results.no_simulation_short"))
        return

    result_dict = _convert_result_to_dict(result)

    if not isinstance(result_dict, dict):
        st.warning(t("results.invalid_result_structure"))
        return

    displayed = False

    sections = [
        ("results.section.feed", "feed"),
        ("results.section.evaporation", "evaporator"),
        ("results.section.crystallization", "crystallizer"),
    ]

    for title_key, key in sections:
        section = result_dict.get(key)

        if isinstance(section, dict) and section:
            displayed = True

            with st.expander(t(title_key), expanded=True):
                _render_scalar_results(section)

    if not displayed:
        _render_scalar_results(result_dict)

    validation = result_dict.get("validation")

    if isinstance(validation, dict):
        with st.expander(t("results.validation_status"), expanded=False):
            _kpi_row([
                {
                    "label": t("results.checks_total"),
                    "value": _format_metric(validation.get("total_checks", 0), 0),
                },
                {
                    "label": t("results.checks_passed"),
                    "value": _format_metric(validation.get("passed_checks", 0), 0),
                },
                {
                    "label": t("results.checks_failed"),
                    "value": _format_metric(validation.get("failed_checks", 0), 0),
                },
            ])

            is_valid = validation.get("is_valid")

            if is_valid is True:
                st.success(t("results.validation_success"))
            elif is_valid is False:
                st.error(t("results.validation_failure"))
            else:
                st.info(t("results.validation_unknown"))

            warnings = validation.get("warnings", [])

            if isinstance(warnings, list) and warnings:
                _subsection_title(t("results.scientific_warnings"))

                for warning in warnings:
                    st.warning(str(warning))


def render_sensitivity_results() -> None:
    """Résultats de l'analyse de sensibilité."""
    result = st.session_state.get("sensitivity_result")

    if result is None:
        st.info(t("results.no_sensitivity"))
        return

    _kpi_row([
        {
            "label": t("results.fields.total_simulations"),
            "value": _format_metric(_get_field(result, "total_simulations"), 0),
        },
        {
            "label": t("results.fields.successful_simulations"),
            "value": _format_metric(_get_field(result, "successful_simulations"), 0),
        },
        {
            "label": t("results.fields.failed_simulations"),
            "value": _format_metric(_get_field(result, "failed_simulations"), 0),
        },
    ])

    result_dict = _convert_result_to_dict(result)

    if result_dict is None:
        st.info(t("results.details_unavailable"))
        return

    displayed_table = False

    if isinstance(result_dict, dict):
        for field in [
            "results",
            "data",
            "sensitivity_results",
            "simulation_results",
            "table",
        ]:
            values = result_dict.get(field)

            if (
                isinstance(values, list)
                and values
                and all(isinstance(item, dict) for item in values)
            ):
                try:
                    frame = pd.DataFrame(values)

                    frame = frame.drop(
                        columns=[
                            column
                            for column in frame.columns
                            if str(column).startswith("_")
                        ],
                        errors="ignore",
                    )

                    # Les colonnes viennent du moteur : elles ne sont pas renommées.
                    _subsection_title(t("results.sensitivity_table_title"))
                    render_dataframe(frame)
                    displayed_table = True

                except Exception:
                    st.info(t("results.sensitivity_table_error"))

                break

    with st.expander(t("results.additional_indicators"), expanded=False):
        _render_scalar_results(
            result_dict,
            {
                t("results.fields.total_simulations"),
                t("results.fields.successful_simulations"),
                t("results.fields.failed_simulations"),
            },
        )

    if not displayed_table:
        st.caption(t("results.no_sensitivity_table"))


def render_optimization_results() -> None:
    """Résultats de l'optimisation."""
    result = st.session_state.get("optimization_result")

    if result is None:
        st.info(t("results.no_optimization"))
        return

    _kpi_row([
        {
            "label": t("results.fields.total_simulations"),
            "value": _format_metric(_get_field(result, "total_simulations"), 0),
        },
        {
            "label": t("results.fields.feasible_candidates"),
            "value": _format_metric(_get_field(result, "feasible_candidates"), 0),
        },
        {
            "label": t("results.fields.failed_simulations"),
            "value": _format_metric(_get_field(result, "failed_simulations"), 0),
        },
    ])

    best = _get_field(result, "best_candidate")

    if best is None:
        st.warning(t("results.no_optimal_solution"))
    else:
        st.success(t("results.better_solution_found"))

        with st.expander(t("results.best_solution"), expanded=True):
            best_dict = _convert_result_to_dict(best)

            rows = (
                _flatten_scalar_fields(best_dict)
                if isinstance(best_dict, dict)
                else []
            )

            if rows:
                render_dataframe(rows)
            else:
                st.info(t("results.solution_parameters_unavailable"))

    with st.expander(t("results.optimization_indicators"), expanded=False):
        result_dict = _convert_result_to_dict(result)

        if isinstance(result_dict, dict):
            _render_scalar_results(
                result_dict,
                {
                    t("results.fields.total_simulations"),
                    t("results.fields.feasible_candidates"),
                    t("results.fields.failed_simulations"),
                },
            )
        else:
            st.info(t("results.no_additional_data"))


def render_balances_tab() -> None:
    """Bilans détaillés par type de calcul."""
    sub_tabs = st.tabs([
        t("results.base_case"),
        t("results.sensitivity"),
        t("results.optimization"),
    ])

    with sub_tabs[0]:
        render_base_case_results()

    with sub_tabs[1]:
        render_sensitivity_results()

    with sub_tabs[2]:
        render_optimization_results()


# ============================================================
# 11. ONGLET COMPARER
# ============================================================

def render_compare_tab() -> None:
    """Compare plusieurs cas mémorisés."""
    history = st.session_state.get("results_history", [])

    if len(history) < 2:
        st.info(t("results.compare_need_two_cases"))
        return

    names = [case["name"] for case in history]

    selected = st.multiselect(
        t("results.compare_select_cases"),
        options=names,
        default=names[:2],
        max_selections=MAX_COMPARED_CASES,
        key="results_compare_selection",
    )

    if len(selected) < 2:
        st.info(t("results.compare_select_at_least_two"))
        return

    reference = st.selectbox(
        t("results.compare_reference"),
        options=[NO_REFERENCE] + selected,
        format_func=lambda value: (
            t("results.no_reference") if value == NO_REFERENCE else value
        ),
        key="results_reference_select",
    )

    st.session_state["results_reference"] = (
        None if reference == NO_REFERENCE else reference
    )

    labels = {
        "steam": t("results.compare.steam"),
        "steam_economy": t("results.compare.steam_economy"),
        "evaporated": t("results.compare.evaporated"),
        "syrup_brix": t("results.compare.syrup_brix"),
        "efficiency": t("results.compare.efficiency"),
        "heat_duty": t("results.compare.heat_duty"),
    }

    cases = [case for case in history if case["name"] in selected]

    indicator_col = _col("indicator")
    table = []

    for key, label in labels.items():
        row = {indicator_col: label}

        for case in cases:
            value = case["metrics"].get(key)
            row[case["name"]] = (
                _format_metric(value)
                if value is not None
                else t("results.not_applicable")
            )

        table.append(row)

    render_dataframe(table)

    steam_values = [case["metrics"].get("steam") for case in cases]

    if all(value is not None for value in steam_values):
        with st.container(border=True):
            figure = go.Figure(go.Bar(
                x=[case["name"] for case in cases],
                y=steam_values,
                marker_color=_series_colors()[:len(cases)],
            ))

            st.plotly_chart(
                _style_figure(figure, t("results.chart.steam_comparison"), "kg/h"),
                use_container_width=True,
            )

    if st.button(
        t("results.clear_history"),
        icon=":material/delete:",
        key="results_clear_history",
    ):
        st.session_state["results_history"] = []
        st.session_state["results_reference"] = None
        st.rerun()


# ============================================================
# 12. FICHIERS GÉNÉRÉS (ONGLET EXPORT)
# ============================================================

def _get_file_category(filename: str) -> str:
    """Détermine la catégorie interne d'un fichier à partir de son nom."""
    name = _normalize_text(filename)

    if "sensitivity" in name or "sensibilite" in name:
        return "Sensibilité"

    if "optimization" in name or "optimisation" in name:
        return "Optimisation"

    if (
        "base_case" in name
        or "base-case" in name
        or "baseline" in name
        or "cas_de_base" in name
    ):
        return "Cas de base"

    return "Autres"


def _modification_time(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _list_files(directory: Path, extensions: tuple[str, ...]) -> list[Path]:
    """Liste les fichiers d'un dossier, du plus récent au plus ancien."""
    try:
        directory = Path(directory)

        if not directory.exists() or not directory.is_dir():
            return []

        files = []

        for path in directory.iterdir():
            try:
                if path.is_file() and path.suffix.lower() in extensions:
                    files.append(path.resolve())
            except OSError:
                continue

        return sorted(files, key=_modification_time, reverse=True)

    except (OSError, TypeError, ValueError):
        return []


def _list_report_pdfs(directory: Path) -> list[Path]:
    """Rapports disponibles, tous au format PDF (conversion si nécessaire)."""
    sources = _list_files(directory, REPORT_SOURCE_EXTENSIONS)

    pdfs = [path for path in sources if path.suffix.lower() == ".pdf"]
    known_stems = {path.stem for path in pdfs}

    for path in sources:
        if path.suffix.lower() == ".pdf" or path.stem in known_stems:
            continue

        pdf = file_to_pdf(path)

        if pdf is not None:
            pdfs.append(pdf)
            known_stems.add(path.stem)

    return sorted(pdfs, key=_modification_time, reverse=True)


def _get_file_size_kb(path: Path) -> float | None:
    try:
        return round(path.stat().st_size / 1024, 2)
    except OSError:
        return None


def _get_file_date(path: Path) -> str:
    try:
        return _format_datetime(path.stat().st_mtime)
    except (OSError, ValueError, OverflowError):
        return t("results.unavailable")


@st.cache_data(show_spinner=False)
def _read_table(path_str: str, modified: float) -> pd.DataFrame:
    """Lit un tableau CSV ou Excel."""
    path = Path(path_str)

    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)

    return pd.read_excel(path)


def _preview_selected_file(file_type: str, path: Path) -> None:
    """Prévisualise le fichier sélectionné selon son format."""
    suffix = path.suffix.lower()

    if file_type == "Figure":
        try:
            with st.container(border=True):
                st.image(
                    str(path),
                    caption=path.stem.replace("_", " ").title(),
                    use_container_width=True,
                )
        except Exception:
            st.warning(t("results.preview_figure_error"))

    elif suffix == ".txt":
        try:
            content = path.read_text(encoding="utf-8", errors="replace")

            with st.expander(t("results.preview_report"), expanded=False):
                st.text(content[:MAX_PREVIEW_CHARACTERS])

                if len(content) > MAX_PREVIEW_CHARACTERS:
                    st.caption(
                        t(
                            "results.preview_character_limit",
                            count=_format_number(MAX_PREVIEW_CHARACTERS, 0),
                        )
                    )

        except Exception:
            st.warning(t("results.preview_report_error"))

    elif suffix == ".json":
        st.info(t("results.json_information"))

    elif suffix == ".pdf":
        st.info(t("results.pdf_information"))

    elif suffix in {".csv", ".xlsx"}:
        try:
            dataframe = _read_table(str(path), _modification_time(path))

            with st.expander(t("results.preview_table"), expanded=False):
                st.dataframe(
                    dataframe.head(MAX_PREVIEW_ROWS),
                    use_container_width=True,
                    hide_index=True,
                )

                if len(dataframe) > MAX_PREVIEW_ROWS:
                    st.caption(t("results.preview_row_limit"))

        except Exception:
            st.warning(t("results.preview_table_error"))


@_fragment
def render_generated_files() -> None:
    """Rapports (PDF), tableaux et figures générés."""
    try:
        reports = _list_report_pdfs(get_reports_directory())
        figures = _list_files(get_figures_directory(), FILE_EXTENSIONS["Figure"])
        tables = _list_files(get_tables_directory(), FILE_EXTENSIONS["Tableau"])

    except Exception:
        st.error(t("results.files_directory_error"))
        return

    _kpi_row([
        {"label": t("results.file_count.reports"), "value": _format_metric(len(reports), 0)},
        {"label": t("results.file_count.figures"), "value": _format_metric(len(figures), 0)},
        {"label": t("results.file_count.tables"), "value": _format_metric(len(tables), 0)},
    ])

    all_files = (
        [("Rapport", path) for path in reports]
        + [("Figure", path) for path in figures]
        + [("Tableau", path) for path in tables]
    )

    all_files.sort(key=lambda item: _modification_time(item[1]), reverse=True)

    if st.session_state.get("results_selected_category") not in CATEGORY_OPTIONS:
        st.session_state["results_selected_category"] = "Tous les résultats"

    category = st.selectbox(
        t("results.file_category"),
        options=CATEGORY_OPTIONS,
        format_func=_category_label,
        key="results_selected_category",
    )

    if category != "Tous les résultats":
        all_files = [
            item
            for item in all_files
            if _get_file_category(item[1].name) == category
        ]

    if not all_files:
        st.info(t("results.no_files"))
        st.session_state["results_selected_file"] = None
        return

    rows = []

    for file_type, path in all_files:
        size = _get_file_size_kb(path)

        rows.append({
            _col("type"): _file_type_label(file_type),
            _col("name"): path.name,
            _col("format"): path.suffix.upper(),
            _col("size"): size if size is not None else t("results.unavailable"),
            _col("modified"): _get_file_date(path),
        })

    render_dataframe(rows)

    _section_title(t("results.download_preview"))

    options = [str(path) for _, path in all_files]
    lookup = {str(path): (file_type, path) for file_type, path in all_files}

    if st.session_state.get("results_selected_file") not in options:
        st.session_state["results_selected_file"] = options[0]

    selected = st.selectbox(
        t("results.select_file"),
        options=options,
        format_func=lambda value: (
            f"{_file_type_label(lookup[value][0])} — {lookup[value][1].name}"
        ),
        key="results_selected_file",
    )

    entry = lookup.get(selected)

    if entry is None:
        st.warning(t("results.selected_file_unavailable"))
        return

    file_type, path = entry

    path = _safe_existing_file(path)

    if path is None:
        st.warning(t("results.selected_file_inaccessible"))
        return

    size = _get_file_size_kb(path)

    _kpi_row([
        {
            "label": t("results.file_type_label"),
            "value": _file_type_label(file_type),
        },
        {
            "label": t("results.file_format"),
            "value": path.suffix.upper().replace(".", ""),
        },
        {
            "label": t("results.file_size"),
            "value": (
                f"{_format_number(size)} {t('results.unit.kb')}"
                if size is not None
                else t("results.not_applicable")
            ),
        },
    ])

    render_download_button(
        path,
        label=t("results.download", name=path.name),
        key=f"download_result_{path.name}",
    )

    _preview_selected_file(file_type, path)


# ============================================================
# 13. PAGE PRINCIPALE
# ============================================================

def render_results_page() -> None:
    """Construit la page centrale des résultats."""
    initialize_results_state()
    _apply_page_layout()

    with st.container(key="res_root"):
        _, col_refresh = st.columns(
            TOPBAR_COLUMNS,
            vertical_alignment="center",
            gap="small",
        )

        with col_refresh:
            if st.button(
                t("results.refresh"),
                icon=":material/refresh:",
                use_container_width=True,
                key="refresh_results_page",
            ):
                st.rerun()

        _render_title()

        tabs = st.tabs([
            t("results.tab.summary"),
            t("results.tab.profiles"),
            t("results.tab.balances"),
            t("results.tab.compare"),
            t("results.tab.export"),
        ])

        with tabs[0]:
            render_summary_tab()

        with tabs[1]:
            render_profiles_tab()

        with tabs[2]:
            render_balances_tab()

        with tabs[3]:
            render_compare_tab()

        with tabs[4]:
            render_generated_files()


def main() -> None:
    """Point d'entrée de la page Résultats."""
    render_results_page()


if __name__ == "__main__":
    main()