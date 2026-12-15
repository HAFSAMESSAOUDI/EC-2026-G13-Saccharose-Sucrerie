"""
gui/simulation_page.py
============================================================
BRIXIA - Page Simulation (outil d'ingénierie)
============================================================
Tous les textes de présentation passent par utils.i18n.t().

Les calculs scientifiques sont exclusivement délégués
au moteur core.simulator_connector.
Les rapports sont proposés au téléchargement en PDF uniquement.
============================================================
"""

from __future__ import annotations

import math
from html import escape
from pathlib import Path
from typing import Any

import streamlit as st

from core.simulator_connector import (
    create_all_plots,
    create_base_case_report,
    get_connector_status,
    run_base_simulation,
)
from gui.components import (
    notify,
    render_download_button,
    render_error,
    render_status,
    render_success,
    render_warning,
)
from gui.input_forms import render_input_form
from gui.theme_manager import get_current_theme_colors
from utils.helpers import to_plain_dict
from utils.i18n import current_language_code, t
from utils.pdf_export import file_to_pdf


# ============================================================
# 1. CONSTANTES
# ============================================================

TITLE_COLUMNS = [0.25, 6.15, 1.6]
TOPBAR_COLUMNS = [7.4, 1.6]

PAGE_GAP_REM = 1.4
BUTTON_MIN_HEIGHT_PX = 54

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

SIMULATION_DEFAULTS = {
    "base_case_result": None,
    "base_case_inputs": None,
    "base_case_report": None,
    "base_case_figures": [],
    "base_case_status": "NOT_RUN",
    "base_case_error": None,
}

FEED_METRICS = [
    ("total_mass_flow_kg_h", "simulation.metrics.feed_flow", "kg/h"),
    ("sucrose_flow_kg_h", "simulation.metrics.sucrose_flow", "kg/h"),
    ("water_flow_kg_h", "simulation.metrics.water_flow", "kg/h"),
]

EVAPORATOR_METRICS = [
    ("evaporated_water_kg_h", "simulation.metrics.evaporated_water", "kg/h"),
    ("syrup_flow_kg_h", "simulation.metrics.syrup_flow", "kg/h"),
    ("thermal_duty_kW", "simulation.metrics.thermal_duty", "kW"),
]

CRYSTALLIZER_METRICS = [
    ("crystal_mass_kg_h", "simulation.metrics.crystal_mass", "kg/h"),
    ("net_crystal_growth_kg_h", "simulation.metrics.crystal_growth", "kg/h"),
    ("mother_liquor_mass_kg_h", "simulation.metrics.mother_liquor", "kg/h"),
]

_fragment = getattr(st, "fragment", None) or (lambda func: func)


# ============================================================
# 2. MISE EN PAGE
# ============================================================

def _colors() -> dict[str, Any]:
    """Couleurs du thème actif."""
    return get_current_theme_colors()


def _render_html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _section_title(text: str) -> None:
    c = _colors()
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{c["muted_text"]};margin:4px 0 0;">'
        f"{escape(text)}</div>"
    )


def _subsection_title(text: str) -> None:
    c = _colors()
    _render_html(
        f'<div style="font-size:16px;font-weight:700;color:{c["secondary"]};margin:2px 0 0;">'
        f"{escape(text)}</div>"
    )


def _apply_page_layout() -> None:
    c = _colors()
    _render_html(
        f"""
        <style>
          .st-key-sim_root [data-testid="stVerticalBlock"] {{
              gap:{PAGE_GAP_REM}rem;
          }}
          .st-key-sim_root [data-testid="stVerticalBlockBorderWrapper"] {{
              padding:0;
          }}
          .st-key-sim_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1rem 1.2rem;
          }}
          .st-key-sim_root [data-testid="stFormSubmitButton"] button,
          .st-key-sim_docs button {{
              min-height:{BUTTON_MIN_HEIGHT_PX}px !important;
          }}
          .st-key-sim_root [data-baseweb="tab-list"] {{
              gap:.4rem;
          }}
          .st-key-sim_root button[role="tab"] {{
              font-weight:600;
              padding:.55rem 1rem;
          }}
          .st-key-sim_root button[role="tab"][aria-selected="true"] {{
              color:{c['secondary']};
          }}
          .st-key-sim_root [data-baseweb="tab-highlight"] {{
              background:{c['accent']};
          }}
          .st-key-sim_root [data-testid="stExpander"] summary {{
              font-weight:600;
              padding:.7rem 1rem;
          }}
        </style>
        """
    )


def _render_title() -> None:
    c = _colors()

    _, col_title, _ = st.columns(TITLE_COLUMNS, vertical_alignment="center", gap="small")

    with col_title:
        _render_html(
            f"""
            <div style="text-align:center;padding:4px 0 2px;">
                <h1 style="margin:0;font-size:36px;font-weight:700;line-height:1.15;
                           color:{c['secondary']};letter-spacing:-.015em;">
                    {escape(t("simulation.title"))}
                </h1>
                <div style="font-size:16px;color:{c['muted_text']};margin-top:9px;">
                    {escape(t("simulation.scope"))}
                </div>
            </div>
            """
        )


# ============================================================
# 3. INITIALISATION DE LA SESSION
# ============================================================

def initialize_simulation_state() -> None:
    """Initialise les variables de session de simulation."""
    for key, value in SIMULATION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value.copy() if isinstance(value, list) else value


def clear_simulation_results() -> None:
    """Invalide les anciens résultats de simulation."""
    st.session_state["base_case_result"] = None
    st.session_state["base_case_inputs"] = None
    st.session_state["base_case_report"] = None
    st.session_state["base_case_figures"] = []


# ============================================================
# 4. OUTILS INTERNES
# ============================================================

def _safe_path(value: Any) -> Path | None:
    if value is None:
        return None

    try:
        return Path(value).expanduser().resolve()
    except (TypeError, ValueError, OSError, RuntimeError):
        return None


def _get_existing_file(value: Any) -> Path | None:
    path = _safe_path(value)

    if path is None:
        return None

    try:
        return path if path.is_file() else None
    except OSError:
        return None


def _get_result_as_dict(result: Any) -> dict[str, Any] | None:
    if result is None:
        return None

    try:
        data = to_plain_dict(result)
    except Exception:
        return None

    return data if isinstance(data, dict) else None


def _format_number(number: float, decimals: int = 2) -> str:
    """Formate un nombre selon la langue active (fr : 1 234,50 ; en : 1,234.50)."""
    text = f"{number:,.{decimals}f}"

    if current_language_code() == "fr":
        return text.replace(",", " ").replace(".", ",")

    return text


def _format_value(value: Any, unit: str = "") -> str:
    """Formate une valeur numérique pour l'affichage."""
    if value is None:
        return "—"

    if isinstance(value, bool):
        return t("common.yes") if value else t("common.no")

    if isinstance(value, (int, float)):
        try:
            number = float(value)

            if not math.isfinite(number):
                return "—"

            return f"{_format_number(number)} {unit}".strip()

        except (ValueError, TypeError, OverflowError):
            return "—"

    return str(value)


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if isinstance(value, bool):
            return default

        number = float(value)

        return max(0, int(number)) if math.isfinite(number) else default

    except (TypeError, ValueError, OverflowError):
        return default


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if isinstance(value, bool):
            return default

        number = float(value)

        return number if math.isfinite(number) else default

    except (TypeError, ValueError, OverflowError):
        return default


def _get_validation_category(check_name: str) -> str:
    """
    Identifie la catégorie d'un contrôle à partir de son nom.

    Les noms de contrôles viennent du moteur scientifique (en français) :
    ils servent ici uniquement à regrouper les contrôles.
    """
    name = str(check_name).lower()

    if "alimentation" in name or "entrée" in name or "entree" in name:
        return "validation.category.feed"

    if "évaporateur" in name or "evaporateur" in name or "effet " in name:
        return "validation.category.evaporation"

    if "connexion" in name:
        return "validation.category.connections"

    if "cristalliseur" in name:
        return "validation.category.crystallization"

    if "procédé" in name or "procede" in name:
        return "validation.category.overall"

    if "énergie" in name or "energie" in name:
        return "validation.category.energy"

    return "validation.category.other"


def _metric_card(label: str, value: str, help_text: str | None = None) -> None:
    c = _colors()

    title_attr = f' title="{escape(help_text, quote=True)}"' if help_text else ""

    with st.container(border=True):
        _render_html(
            f"""
            <div{title_attr}>
                <div style="font-size:11.5px;font-weight:700;
                            letter-spacing:.08em;text-transform:uppercase;
                            color:{c['muted_text']};">
                    {escape(label)}
                </div>
                <div style="font-size:24px;font-weight:700;color:{c['text']};
                            line-height:1.25;margin-top:8px;">
                    {escape(value)}
                </div>
            </div>
            """
        )


def _metric_row(section: dict[str, Any], metrics: list[tuple[str, str, str]]) -> None:
    available = [
        (key, label_key, unit)
        for key, label_key, unit in metrics
        if key in section
    ]

    if not available:
        return

    columns = st.columns(len(available), gap="small")

    for column, (key, label_key, unit) in zip(columns, available):
        with column:
            _metric_card(t(label_key), _format_value(section[key], unit))


# ============================================================
# 5. ÉTAT DU MOTEUR
# ============================================================

@st.cache_data(ttl=60, show_spinner=False)
def _cached_connector_status() -> dict | None:
    """Interroge le moteur au maximum une fois par minute."""
    try:
        raw_status = get_connector_status()

        if raw_status is None:
            return None

        try:
            status = to_plain_dict(raw_status)
        except Exception:
            status = raw_status

        return status if isinstance(status, dict) else None

    except Exception:
        return None


def _engine_state() -> tuple[bool, str, str]:
    """Retourne la disponibilité et les informations du moteur."""
    status = _cached_connector_status()

    if status is None:
        return False, t("simulation.engine.unknown"), t("simulation.engine.check_error")

    if status.get("simulator_available") is not True:
        return (
            False,
            t("simulation.engine.unavailable"),
            t("simulation.engine.unavailable_message"),
        )

    return True, t("simulation.engine.connected"), ""


def render_topbar() -> bool:
    """Affiche l'état du moteur en haut à droite."""
    c = _colors()
    available, label, error_message = _engine_state()
    color = c["success"] if available else c["error"]

    _, col_status = st.columns(TOPBAR_COLUMNS, vertical_alignment="center", gap="small")

    with col_status:
        _render_html(
            f"""
            <div style="display:flex;align-items:center;
                        justify-content:flex-end;gap:8px;
                        font-size:13.5px;font-weight:600;color:{c['text']};">
                <span aria-hidden="true" style="width:10px;height:10px;border-radius:50%;
                             background:{color};display:inline-block;">
                </span>
                {escape(label)}
            </div>
            """
        )

    if not available:
        render_error(error_message)

    return available


# ============================================================
# 6. EXÉCUTION DE LA SIMULATION
# ============================================================

def execute_base_simulation(inputs: Any) -> bool:
    """
    Exécute le cas de base avec le moteur scientifique.

    Aucun calcul de procédé n'est réalisé ici.
    """
    clear_simulation_results()

    st.session_state["base_case_status"] = "RUNNING"
    st.session_state["base_case_error"] = None

    if inputs is None:
        st.session_state["base_case_status"] = "FAILED"
        st.session_state["base_case_error"] = t("simulation.error.missing_inputs")
        notify("notif.simulation.failed", "error")
        return False

    try:
        with st.spinner(t("simulation.running")):
            result = run_base_simulation(inputs)

        if result is None:
            raise RuntimeError("The simulator returned no result.")

        st.session_state["base_case_result"] = result
        st.session_state["base_case_inputs"] = inputs
        st.session_state["base_case_report"] = None
        st.session_state["base_case_figures"] = []
        st.session_state["base_case_status"] = "SUCCESS"
        st.session_state["base_case_error"] = None

        notify("notif.simulation.success", "success")

        return True

    except Exception as exc:
        clear_simulation_results()

        st.session_state["base_case_status"] = "FAILED"
        st.session_state["base_case_error"] = t("simulation.error.execution")

        st.session_state["_brixia_last_simulation_exception"] = (
            f"{type(exc).__name__}: {exc}"
        )

        notify("notif.simulation.failed", "error")

        return False


# ============================================================
# 7. RAPPORT ET GRAPHIQUES
# ============================================================

def generate_simulation_report() -> None:
    """Génère le rapport scientifique du cas de base (au format PDF)."""
    result = st.session_state.get("base_case_result")

    if result is None:
        render_warning(t("simulation.report.no_result"))
        return

    try:
        with st.spinner(t("simulation.report.generating")):
            report_path = create_base_case_report(result)

        report_file = _get_existing_file(report_path)

        if report_file is None:
            raise FileNotFoundError("Report file was not created.")

        # Le rapport est toujours proposé en PDF.
        pdf_file = file_to_pdf(report_file, title=t("simulation.report.pdf_title"))

        if pdf_file is None:
            raise RuntimeError("PDF conversion failed.")

        st.session_state["base_case_report"] = str(pdf_file)

        notify("notif.report.generated", "success")
        render_success(t("simulation.report.generated"))

    except Exception as exc:
        st.session_state["base_case_report"] = None

        st.session_state["_brixia_last_report_exception"] = (
            f"{type(exc).__name__}: {exc}"
        )

        render_error(t("simulation.report.error"))


def generate_simulation_figures() -> None:
    """Génère les figures scientifiques du cas de base."""
    result = st.session_state.get("base_case_result")

    if result is None:
        render_warning(t("simulation.figures.no_result"))
        return

    try:
        with st.spinner(t("simulation.figures.generating")):
            paths = create_all_plots(base_case_result=result)

        if paths is None:
            paths = []

        if isinstance(paths, (str, Path)):
            paths = [paths]

        if not isinstance(paths, (list, tuple, set)):
            raise TypeError("Unexpected figure generator output.")

        valid_paths: list[str] = []

        for path in paths:
            figure_file = _get_existing_file(path)

            if figure_file is None or figure_file.suffix.lower() not in IMAGE_EXTENSIONS:
                continue

            valid_paths.append(str(figure_file))

        valid_paths = list(dict.fromkeys(valid_paths))

        st.session_state["base_case_figures"] = valid_paths

        if valid_paths:
            notify("notif.figures.generated", "success", count=len(valid_paths))
            render_success(t("simulation.figures.generated", count=len(valid_paths)))
        else:
            render_warning(t("simulation.figures.empty"))

    except Exception as exc:
        st.session_state["base_case_figures"] = []

        st.session_state["_brixia_last_figures_exception"] = (
            f"{type(exc).__name__}: {exc}"
        )

        render_error(t("simulation.figures.error"))


# ============================================================
# 8. ONGLET SYNTHÈSE
# ============================================================

def _render_process_summary(data: dict[str, Any]) -> None:
    """Présente les principaux résultats du procédé."""
    feed = data.get("feed", {})
    evaporator = data.get("evaporator", {})
    crystallizer = data.get("crystallizer", {})

    if isinstance(feed, dict):
        _subsection_title(t("simulation.summary.feed"))
        _metric_row(feed, FEED_METRICS)

    if isinstance(evaporator, dict):
        _subsection_title(t("simulation.summary.evaporation"))
        _metric_row(evaporator, EVAPORATOR_METRICS)

        evaporated = _safe_float(evaporator.get("evaporated_water_kg_h"), math.nan)

        feed_flow = _safe_float(
            feed.get("total_mass_flow_kg_h") if isinstance(feed, dict) else None,
            math.nan,
        )

        if math.isfinite(evaporated) and math.isfinite(feed_flow) and feed_flow > 0:
            percent = _format_number(evaporated / feed_flow * 100, decimals=1)
            st.caption(t("simulation.summary.evaporated_percentage", percent=percent))

    if isinstance(crystallizer, dict):
        _subsection_title(t("simulation.summary.crystallization"))
        _metric_row(crystallizer, CRYSTALLIZER_METRICS)


def render_summary_tab(data: dict[str, Any]) -> None:
    _render_process_summary(data)


# ============================================================
# 9. ONGLET FLOWSHEET
# ============================================================

def _dot_text(value: str) -> str:
    """Échappe un texte pour un libellé Graphviz entre guillemets."""
    return str(value).replace("\\", "\\\\").replace('"', '\\"')


def _build_flowsheet_dot(data: dict[str, Any]) -> str | None:
    """Construit le schéma à partir des résultats du moteur."""
    feed = data.get("feed") if isinstance(data.get("feed"), dict) else {}
    evaporator = data.get("evaporator") if isinstance(data.get("evaporator"), dict) else {}
    crystallizer = data.get("crystallizer") if isinstance(data.get("crystallizer"), dict) else {}

    if not (feed or evaporator or crystallizer):
        return None

    c = _colors()
    node_fill = c["surface"]
    node_border = c["accent"]
    text_color = c["text"]
    edge_color = c["muted_text"]
    vapor_color = c["warning"]

    def flow(section: dict, key: str, unit: str = "kg/h") -> str:
        return _dot_text(_format_value(section.get(key), unit)) if key in section else "—"

    labels = {
        "feed": _dot_text(t("simulation.flowsheet.feed")),
        "evaporation": _dot_text(t("simulation.flowsheet.evaporation")),
        "crystallization": _dot_text(t("simulation.flowsheet.crystallization")),
        "evaporated_water": _dot_text(t("simulation.flowsheet.evaporated_water")),
        "crystals": _dot_text(t("simulation.flowsheet.crystals")),
        "mother_liquor": _dot_text(t("simulation.flowsheet.mother_liquor")),
        "syrup": _dot_text(t("simulation.flowsheet.syrup")),
    }

    return f"""
    digraph brixia {{
        rankdir=LR;
        bgcolor="transparent";
        pad=0.2;
        nodesep=0.6;
        ranksep=0.9;

        node [
            shape=box,
            style="rounded,filled",
            fillcolor="{node_fill}",
            color="{node_border}",
            fontcolor="{text_color}",
            fontname="Helvetica",
            fontsize=12,
            margin="0.25,0.15",
            penwidth=1.6
        ];

        edge [
            color="{edge_color}",
            fontcolor="{edge_color}",
            fontname="Helvetica",
            fontsize=10,
            penwidth=1.4
        ];

        feed [
            label="{labels['feed']}\\n{flow(feed, 'total_mass_flow_kg_h')}"
        ];

        evap [
            label="{labels['evaporation']}\\n{flow(evaporator, 'thermal_duty_kW', 'kW')}"
        ];

        crys [
            label="{labels['crystallization']}"
        ];

        water [
            shape=ellipse,
            label="{labels['evaporated_water']}\\n{flow(evaporator, 'evaporated_water_kg_h')}",
            color="{vapor_color}"
        ];

        sugar [
            shape=ellipse,
            label="{labels['crystals']}\\n{flow(crystallizer, 'crystal_mass_kg_h')}"
        ];

        liquor [
            shape=ellipse,
            label="{labels['mother_liquor']}\\n{flow(crystallizer, 'mother_liquor_mass_kg_h')}"
        ];

        feed -> evap;
        evap -> water [
            color="{vapor_color}",
            fontcolor="{vapor_color}"
        ];
        evap -> crys [
            label="{labels['syrup']}\\n{flow(evaporator, 'syrup_flow_kg_h')}"
        ];
        crys -> sugar;
        crys -> liquor;
    }}
    """


def render_flowsheet_tab(data: dict[str, Any]) -> None:
    """Affiche le schéma du procédé."""
    dot = _build_flowsheet_dot(data)

    if dot is None:
        st.info(t("simulation.flowsheet.insufficient_data"))
        return

    with st.container(border=True):
        try:
            st.graphviz_chart(dot, use_container_width=True)
        except Exception:
            st.warning(t("simulation.flowsheet.display_error"))


# ============================================================
# 10. ONGLET VALIDATION
# ============================================================

def _render_validation_checks(checks: list[Any]) -> None:
    """Affiche les contrôles regroupés par domaine."""
    if not checks:
        st.info(t("simulation.validation.no_checks"))
        return

    grouped: dict[str, list[dict[str, Any]]] = {}

    for check in checks:
        if not isinstance(check, dict):
            continue

        name = str(check.get("name", t("simulation.validation.unnamed_check")))
        category_key = _get_validation_category(name)

        grouped.setdefault(category_key, []).append(check)

    if not grouped:
        st.info(t("simulation.validation.no_usable_checks"))
        return

    for category_key, category_checks in grouped.items():
        passed_count = sum(1 for check in category_checks if check.get("passed") is True)
        total_count = len(category_checks)
        has_failure = passed_count < total_count

        with st.expander(
            t(
                "simulation.validation.category_summary",
                category=t(category_key),
                passed=passed_count,
                total=total_count,
            ),
            expanded=has_failure,
        ):
            for check in category_checks:
                name = str(check.get("name", t("simulation.validation.check")))
                message = str(check.get("message", ""))
                passed = check.get("passed") is True

                icon_col, text_col = st.columns([0.07, 0.93], vertical_alignment="center")

                with icon_col:
                    st.markdown("**✓**" if passed else "**✕**")

                with text_col:
                    st.markdown(f"**{name}**")

                    if message:
                        st.caption(message)

                if not passed:
                    st.warning(t("simulation.validation.check_warning"))


def render_validation_tab(validation: Any) -> None:
    """Présente le rapport de validation."""
    if not isinstance(validation, dict):
        if validation:
            st.info(t("simulation.validation.unsupported_format"))
        else:
            st.info(t("simulation.validation.no_report"))
        return

    total = _safe_int(validation.get("total_checks", 0))
    passed = _safe_int(validation.get("passed_checks", 0))
    failed = _safe_int(validation.get("failed_checks", 0))

    is_valid = validation.get("is_valid", False) is True

    checks = validation.get("checks", [])
    warnings = validation.get("warnings", [])

    if not isinstance(checks, list):
        checks = []

    if not isinstance(warnings, (list, tuple)):
        warnings = []

    if total == 0 and checks:
        valid_checks = [check for check in checks if isinstance(check, dict)]

        if valid_checks:
            total = len(valid_checks)
            passed = sum(1 for check in valid_checks if check.get("passed") is True)
            failed = total - passed

    success_rate = _safe_float(validation.get("success_rate", 0))

    if total > 0 and success_rate == 0 and passed > 0:
        success_rate = passed / total * 100

    success_rate = max(0.0, min(success_rate, 100.0))

    if is_valid and failed == 0:
        st.success(t("simulation.validation.success"))
    else:
        st.error(t("simulation.validation.attention"))

    col1, col2, col3 = st.columns(3, gap="small")

    with col1:
        _metric_card(t("simulation.validation.total"), str(total))

    with col2:
        _metric_card(t("simulation.validation.passed"), str(passed))

    with col3:
        _metric_card(t("simulation.validation.failed"), str(failed))

    st.progress(
        int(round(success_rate)),
        text=t("simulation.validation.success_rate", rate=_format_number(success_rate, 1)),
    )

    _render_validation_checks(checks)

    if warnings:
        _subsection_title(t("simulation.validation.warnings_title"))

        for warning in warnings:
            st.warning(str(warning))


# ============================================================
# 11. ONGLET DOCUMENTS
# ============================================================

def render_report_download() -> None:
    """Téléchargement du rapport scientifique (PDF uniquement)."""
    report_path = st.session_state.get("base_case_report")

    if not report_path:
        return

    report_file = _get_existing_file(report_path)

    if report_file is None:
        st.warning(t("simulation.documents.report_missing"))
        st.session_state["base_case_report"] = None
        return

    # Un rapport mémorisé dans un autre format est converti en PDF.
    report_file = file_to_pdf(report_file, title=t("simulation.report.pdf_title"))

    if report_file is None:
        st.warning(t("simulation.documents.report_missing"))
        st.session_state["base_case_report"] = None
        return

    render_download_button(
        report_file,
        label=t("simulation.documents.download_report"),
        mime="application/pdf",
        key="download_base_report",
    )


def render_generated_figures() -> None:
    """Affiche les graphiques scientifiques générés."""
    figures = st.session_state.get("base_case_figures", [])

    if not figures:
        return

    valid_figures: list[Path] = []

    for figure_path in figures:
        figure_file = _get_existing_file(figure_path)

        if figure_file is not None and figure_file.suffix.lower() in IMAGE_EXTENSIONS:
            valid_figures.append(figure_file)

    st.session_state["base_case_figures"] = [str(path) for path in valid_figures]

    if not valid_figures:
        st.warning(t("simulation.documents.figures_missing"))
        return

    _subsection_title(t("simulation.documents.figures_title"))

    for figure_path in valid_figures:
        caption = figure_path.stem.replace("_", " ").replace("-", " ").title()

        try:
            with st.container(border=True):
                st.image(str(figure_path), caption=caption, width="stretch")
        except Exception:
            st.warning(t("simulation.documents.figure_display_error", name=caption))


@_fragment
def render_documents_tab() -> None:
    """Actions de génération des documents."""
    with st.container(key="sim_docs"):
        col1, col2 = st.columns(2, gap="small")

        with col1:
            if st.button(
                t("simulation.documents.generate_report"),
                icon=":material/description:",
                use_container_width=True,
                key="generate_base_report",
            ):
                generate_simulation_report()

        with col2:
            if st.button(
                t("simulation.documents.generate_figures"),
                icon=":material/bar_chart:",
                use_container_width=True,
                key="generate_base_figures",
            ):
                generate_simulation_figures()

    render_report_download()
    render_generated_figures()


# ============================================================
# 12. RÉSULTATS EN ONGLETS
# ============================================================

def render_simulation_results() -> None:
    """Affiche les résultats de la dernière simulation."""
    result = st.session_state.get("base_case_result")

    if result is None:
        st.info(t("simulation.results.no_result"))
        return

    data = _get_result_as_dict(result)

    if data is None:
        render_warning(t("simulation.results.invalid_format"))
        return

    tabs = st.tabs([
        t("simulation.tabs.summary"),
        t("simulation.tabs.flowsheet"),
        t("simulation.tabs.validation"),
        t("simulation.tabs.documents"),
    ])

    with tabs[0]:
        render_summary_tab(data)

    with tabs[1]:
        render_flowsheet_tab(data)

    with tabs[2]:
        render_validation_tab(data.get("validation"))

    with tabs[3]:
        render_documents_tab()


# ============================================================
# 13. STATUT
# ============================================================

def render_simulation_status() -> None:
    """Affiche le statut de la dernière tentative."""
    status = st.session_state.get("base_case_status", "NOT_RUN")

    if status == "SUCCESS":
        render_status("SUCCESS", t("simulation.status.success"))

    elif status == "FAILED":
        render_status(
            "FAILED",
            st.session_state.get("base_case_error") or t("simulation.status.unknown_error"),
        )

    elif status == "RUNNING":
        render_status("RUNNING", t("simulation.status.running"))

    else:
        st.caption(t("simulation.status.not_run"))


# ============================================================
# 14. PAGE PRINCIPALE
# ============================================================

def render_simulation_page() -> None:
    """Construit et affiche la page complète de simulation."""
    initialize_simulation_state()
    _apply_page_layout()

    with st.container(key="sim_root"):
        engine_ok = render_topbar()
        _render_title()

        if not engine_ok:
            return

        # ----------------------------------------------------
        # 1. PARAMÈTRES OPÉRATOIRES
        # ----------------------------------------------------

        _section_title(t("simulation.section.operating_parameters"))

        has_result = st.session_state.get("base_case_result") is not None

        with st.expander(
            t("simulation.operating_parameters.title"),
            expanded=not has_result,
        ):
            inputs, errors, submitted = render_input_form()

        if submitted:
            clear_simulation_results()
            st.session_state["base_case_error"] = None

            if errors:
                st.session_state["base_case_status"] = "NOT_RUN"

                render_warning(t("simulation.input.correct_parameters"))

                for error in errors:
                    render_error(str(error))

            elif inputs is not None:
                if execute_base_simulation(inputs):
                    st.toast(t("simulation.toast.success"), icon="✅")

            else:
                st.session_state["base_case_status"] = "FAILED"
                st.session_state["base_case_error"] = t("simulation.error.invalid_inputs")

        render_simulation_status()

        # ----------------------------------------------------
        # 2. RÉSULTATS
        # ----------------------------------------------------

        _section_title(t("simulation.section.results"))

        render_simulation_results()


# ============================================================
# 15. POINT D'ENTRÉE
# ============================================================

def main() -> None:
    """Point d'entrée compatible avec st.Page."""
    render_simulation_page()


if __name__ == "__main__":
    main()