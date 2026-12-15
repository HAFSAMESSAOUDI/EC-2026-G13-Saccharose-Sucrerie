"""
gui/analysis_page.py
============================================================
BRIXIA - Analyse du procédé (outil d'ingénierie)
============================================================
  1. Titre + contexte (même style que l'accueil).
  2. Deux cartes de présentation : Sensibilité et Optimisation.
  3. Deux onglets qui chargent les modules spécialisés
     (gui.sensitivity_page et gui.optimization_page).

Tous les textes passent par utils.i18n.t().
Les calculs sont délégués aux modules spécialisés et au moteur
scientifique : cette page ne fait que les organiser.
============================================================
"""

from __future__ import annotations

import importlib
import inspect
from html import escape
from typing import Any

import streamlit as st

from gui.components import render_error, render_info
from gui.theme_manager import get_current_theme_colors
from utils.i18n import t


# ============================================================
# 1. CONFIGURATION
# ============================================================

TITLE_COLUMNS = [0.25, 6.15, 1.6]   # [marge gauche, titre, réserve]

PAGE_GAP_REM = 1.5                  # espacement entre les grands blocs
INTRO_CARD_HEIGHT_PX = 170          # hauteur identique des deux cartes de présentation


# ============================================================
# 2. MODULES D'ANALYSE
# ============================================================

ANALYSIS_MODULES = {
    "sensitivity": {
        "module": "gui.sensitivity_page",
        "functions": (
            "render_sensitivity_page",
            "render_sensitivity_analysis",
            "render_page",
            "main",
        ),
        "name_key": "analysis.sensitivity.name",
    },
    "optimization": {
        "module": "gui.optimization_page",
        "functions": (
            "render_optimization_page",
            "render_optimization",
            "render_page",
            "main",
        ),
        "name_key": "analysis.optimization.name",
    },
}


# ============================================================
# 3. MISE EN PAGE (même langage visuel que l'accueil)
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
    """Titre de section en petites capitales, comme sur l'accueil."""
    c = _colors()
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{c["muted_text"]};margin:4px 0 0;">'
        f"{escape(text)}</div>"
    )


def _apply_page_layout() -> None:
    """Espacements, cartes et onglets alignés sur l'accueil."""
    c = _colors()
    _render_html(
        f"""
        <style>
          .st-key-analysis_root [data-testid="stVerticalBlock"] {{ gap:{PAGE_GAP_REM}rem; }}
          .st-key-analysis_root [data-testid="stVerticalBlockBorderWrapper"] {{ padding:0; }}
          .st-key-analysis_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1.1rem 1.3rem;
          }}

          .st-key-analysis_root [data-baseweb="tab-list"] {{ gap:.4rem; }}
          .st-key-analysis_root button[role="tab"] {{
              font-weight:600;
              padding:.55rem 1rem;
          }}
          .st-key-analysis_root button[role="tab"][aria-selected="true"] {{
              color:{c['secondary']};
          }}
          .st-key-analysis_root [data-baseweb="tab-highlight"] {{
              background:{c['accent']};
          }}

          .st-key-analysis_root [data-testid="stExpander"] summary {{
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
                    {escape(t("analysis.title"))}
                </h1>
                <div style="font-size:16px;color:{c['muted_text']};margin-top:9px;">
                    {escape(t("analysis.scope"))}
                </div>
            </div>
            """
        )


# ============================================================
# 4. CHARGEMENT DES MODULES
# ============================================================

def _load_analysis_module(module_name: str) -> tuple[Any | None, str | None]:
    """
    Charge un module d'analyse.

    Retourne (module, état) avec état = None si le chargement a réussi,
    "not_found" si le module n'existe pas, "import_failed" sinon.
    """
    try:
        return importlib.import_module(module_name), None

    except ModuleNotFoundError as exc:
        # Module absent, et non dépendance manquante à l'intérieur du module.
        if exc.name == module_name:
            return None, "not_found"

        st.session_state["_brixia_analysis_last_error"] = (
            f"{type(exc).__name__}: {exc}"
        )
        return None, "import_failed"

    except Exception as exc:
        st.session_state["_brixia_analysis_last_error"] = (
            f"{type(exc).__name__}: {exc}"
        )
        return None, "import_failed"


def _find_render_function(module: Any, function_names: tuple[str, ...]) -> Any | None:
    """Recherche la fonction publique de rendu."""
    for function_name in function_names:
        function = getattr(module, function_name, None)

        if callable(function):
            return function

    return None


def _render_analysis_module(module_key: str) -> None:
    """Charge et affiche un module d'analyse."""
    settings = ANALYSIS_MODULES[module_key]
    module_name = settings["module"]

    module, state = _load_analysis_module(module_name)

    if state == "not_found":
        render_error(t("analysis.error.module_not_found", module=module_name))
        st.caption(t("analysis.error.check_file"))
        return

    if state == "import_failed" or module is None:
        render_error(t("analysis.error.import_failed", module=module_name))
        return

    render_function = _find_render_function(module, settings["functions"])

    if render_function is None:
        render_error(t("analysis.error.no_render_function", module=module_name))
        render_info(t("analysis.error.render_function_hint"))
        return

    try:
        accepts_title = "show_title" in inspect.signature(render_function).parameters

        if accepts_title:
            render_function(show_title=False)
        else:
            render_function()

    except Exception as exc:
        render_error(t("analysis.error.runtime", name=t(settings["name_key"])))

        st.session_state["_brixia_analysis_last_error"] = (
            f"{type(exc).__name__}: {exc}"
        )


# ============================================================
# 5. CARTES DE PRÉSENTATION
# ============================================================

def _intro_card(title: str, text: str, tags: str) -> None:
    """Carte de présentation, même style que les cartes du périmètre de l'accueil."""
    c = _colors()

    with st.container(border=True, height=INTRO_CARD_HEIGHT_PX):
        _render_html(
            f"""
            <div>
                <h2 style="margin:0;font-size:19px;font-weight:700;color:{c['secondary']};">
                    {escape(title)}
                </h2>
                <div style="font-size:15px;color:{c['text']};line-height:1.6;margin-top:9px;">
                    {escape(text)}
                </div>
                <div style="font-size:13px;color:{c['muted_text']};margin-top:14px;">
                    {escape(tags)}
                </div>
            </div>
            """
        )


def _render_analysis_introduction() -> None:
    _section_title(t("analysis.section.tools"))

    col_left, col_right = st.columns(2, gap="small")

    with col_left:
        _intro_card(
            t("analysis.sensitivity.title"),
            t("analysis.sensitivity.description"),
            t("analysis.sensitivity.tags"),
        )

    with col_right:
        _intro_card(
            t("analysis.optimization.title"),
            t("analysis.optimization.description"),
            t("analysis.optimization.tags"),
        )


# ============================================================
# 6. PAGE PRINCIPALE
# ============================================================

def render_analysis_page() -> None:
    _apply_page_layout()

    with st.container(key="analysis_root"):
        _render_title()

        _render_analysis_introduction()

        _section_title(t("analysis.section.analyses"))

        sensitivity_tab, optimization_tab = st.tabs([
            t("analysis.sensitivity.tab"),
            t("analysis.optimization.tab"),
        ])

        with sensitivity_tab:
            _render_analysis_module("sensitivity")

        with optimization_tab:
            _render_analysis_module("optimization")


def main() -> None:
    render_analysis_page()


if __name__ == "__main__":
    main()