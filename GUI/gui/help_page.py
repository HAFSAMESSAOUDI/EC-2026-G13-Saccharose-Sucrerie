"""
gui/help_page.py
============================================================
BRIXIA - Centre d'aide et documentation
============================================================

Sections :
- Guide de démarrage.
- Foire aux questions (avec recherche).
- Glossaire scientifique (avec recherche).
- Hypothèses générales.
- Contacts développeurs.
- Signalement des problèmes (téléchargement en PDF).

Tous les textes passent par utils.i18n.t().
Le texte du signalement envoyé aux développeurs reste en français.
============================================================
"""

from __future__ import annotations

import platform
import re
import unicodedata
from datetime import datetime
from html import escape
from typing import Any
from urllib.parse import quote

import streamlit as st

from gui.components import notify, render_info, render_warning
from gui.navigation import go_to
from gui.theme_manager import get_current_theme, get_current_theme_colors, gui_config
from utils.i18n import current_language_code, t
from utils.pdf_export import text_to_pdf_bytes


# ============================================================
# CONFIGURATION
# ============================================================

TITLE_COLUMNS = [0.25, 6.15, 1.6]
PAGE_GAP_REM = 1.3

MAX_MAILTO_BODY = 1200
MAX_DESCRIPTION_CHARS = 2000

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PLACEHOLDERS = {
    "à compléter", "a completer", "non défini", "non defini",
    "none", "null", "email@example.com", "https://linkedin.com",
}

# Valeurs internes (françaises) conservées dans le signalement ;
# seule leur présentation à l'écran est traduite.
PROBLEM_CATEGORIES = {
    "Erreur de simulation": "help.report.category.simulation",
    "Problème d'affichage": "help.report.category.display",
    "Problème de paramètres": "help.report.category.parameters",
    "Problème d'export": "help.report.category.export",
    "Autre": "help.report.category.other",
}

PROBLEM_PAGES = {
    "Accueil": "nav.home",
    "Simulation": "nav.simulation",
    "Résultats": "nav.results",
    "Analyse": "nav.analysis",
    "Paramètres": "nav.settings",
    "Aide": "nav.help",
    "Autre": "help.report.page_other",
}

EXCEPTION_KEYS = {
    "Simulation": "_brixia_last_simulation_exception",
    "Rapport": "_brixia_last_report_exception",
    "Figures": "_brixia_last_figures_exception",
    "Analyse": "_brixia_analysis_last_error",
}

GUIDE_STEPS = range(1, 8)

FAQ_IDS = [
    "purpose",
    "calculations",
    "brix",
    "failure",
    "results_vs_analysis",
    "persistence",
    "settings",
    "effects",
]

GLOSSARY_IDS = [
    "energy_balance",
    "mass_balance",
    "brix",
    "heat_duty",
    "convergence",
    "crystallization",
    "steam_economy",
    "bpe",
    "multiple_effects",
    "mother_liquor",
    "purity",
    "supersaturation",
]

DOC_SECTIONS = ["evaporation", "crystallization", "limits"]


def _config_value(name: str, default: Any = None) -> Any:
    return getattr(gui_config, name, default)


# ============================================================
# OUTILS
# ============================================================

def _colors() -> dict[str, Any]:
    """Couleurs du thème actif."""
    return get_current_theme_colors()


def _render_html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _normalize(text: str) -> str:
    """Minuscules sans accents, pour une recherche tolérante."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def _matches(query: str, *texts: str) -> bool:
    if not query.strip():
        return True
    needle = _normalize(query)
    return any(needle in _normalize(text) for text in texts)


def _is_real_contact(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    value = value.strip()
    return bool(value) and value.lower() not in PLACEHOLDERS


def _is_valid_email(value: Any) -> bool:
    return _is_real_contact(value) and bool(EMAIL_PATTERN.match(value.strip()))


def _is_valid_linkedin(value: Any) -> bool:
    return _is_real_contact(value) and value.strip().startswith("https://")


# ============================================================
# MISE EN PAGE (même langage visuel que les autres pages)
# ============================================================

def _apply_page_layout() -> None:
    c = _colors()
    _render_html(
        f"""
        <style>
          .st-key-help_root [data-testid="stVerticalBlock"] {{
              gap:{PAGE_GAP_REM}rem;
          }}
          .st-key-help_root [data-testid="stVerticalBlockBorderWrapper"] {{
              padding:0;
          }}
          .st-key-help_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1rem 1.2rem;
          }}
          .st-key-help_root [data-baseweb="tab-list"] {{
              gap:.4rem;
          }}
          .st-key-help_root button[role="tab"] {{
              font-weight:600;
              padding:.55rem 1rem;
          }}
          .st-key-help_root button[role="tab"][aria-selected="true"] {{
              color:{c['secondary']};
          }}
          .st-key-help_root [data-baseweb="tab-highlight"] {{
              background:{c['accent']};
          }}
          .st-key-help_root [data-testid="stExpander"] summary {{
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
                    {escape(t("help.title"))}
                </h1>
                <div style="font-size:16px;color:{c['muted_text']};margin-top:9px;">
                    {escape(t("help.scope"))}
                </div>
            </div>
            """
        )


def _section_title(text: str) -> None:
    """Titre de section en petites capitales."""
    c = _colors()
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{c["muted_text"]};margin:4px 0 0;">'
        f"{escape(text)}</div>"
    )


def _card_title(text: str) -> None:
    """Titre à l'intérieur d'une carte."""
    c = _colors()
    _render_html(
        f'<h2 style="margin:0;font-size:17px;font-weight:700;color:{c["secondary"]};">'
        f"{escape(text)}</h2>"
    )


# ============================================================
# GUIDE DE DÉMARRAGE
# ============================================================

def _guide_placeholders() -> dict[str, str]:
    """Noms des pages et onglets cités dans le guide (traduits)."""
    return {
        "simulation": t("nav.simulation"),
        "results": t("nav.results"),
        "summary": t("simulation.tabs.summary"),
        "flowsheet": t("simulation.tabs.flowsheet"),
        "validation": t("simulation.tabs.validation"),
        "documents": t("simulation.tabs.documents"),
    }


def _render_start_guide() -> None:
    _section_title(t("help.guide.title"))
    st.write(t("help.guide.intro"))

    names = _guide_placeholders()

    lines = [
        f"{number}. **{t(f'help.guide.step{number}.title')}** "
        f"{t(f'help.guide.step{number}.text', **names)}"
        for number in GUIDE_STEPS
    ]

    with st.container(border=True):
        st.markdown("\n".join(lines))

    if st.button(t("help.guide.open_simulation"), type="primary", key="help_open_simulation"):
        try:
            go_to("Simulation")
        except Exception:
            render_warning(t("help.guide.navigation_unavailable"))


# ============================================================
# FOIRE AUX QUESTIONS
# ============================================================

def _render_faq() -> None:
    _section_title(t("help.faq.title"))

    query = st.text_input(
        t("help.faq.search_label"),
        key="help_faq_search",
        placeholder=t("help.faq.search_placeholder"),
    )

    items = [(t(f"help.faq.{item}.q"), t(f"help.faq.{item}.a")) for item in FAQ_IDS]
    shown = [(q, a) for q, a in items if _matches(query, q, a)]

    if not shown:
        render_info(t("help.faq.none"))
        return

    for question, answer in shown:
        with st.expander(question):
            st.write(answer)


# ============================================================
# GLOSSAIRE SCIENTIFIQUE
# ============================================================

def _render_glossary() -> None:
    _section_title(t("help.glossary.title"))

    query = st.text_input(
        t("help.glossary.search_label"),
        key="help_glossary_search",
        placeholder=t("help.glossary.search_placeholder"),
    )

    terms = sorted(
        (
            (t(f"help.glossary.{item}.term"), t(f"help.glossary.{item}.definition"))
            for item in GLOSSARY_IDS
        ),
        key=lambda pair: _normalize(pair[0]),
    )

    shown = [(term, definition) for term, definition in terms if _matches(query, term, definition)]

    if not shown:
        render_info(t("help.glossary.none"))
        return

    for term, definition in shown:
        with st.container(border=True):
            _card_title(term)
            st.write(definition)


# ============================================================
# HYPOTHÈSES ET LIMITES
# ============================================================

def _render_model_documentation() -> None:
    _section_title(t("help.docs.title"))

    for section in DOC_SECTIONS:
        with st.container(border=True):
            _card_title(t(f"help.docs.{section}.title"))
            st.write(t(f"help.docs.{section}.text"))

    references = _config_value("MODEL_REFERENCES", None)
    if not references:
        return

    _section_title(t("help.docs.references"))

    # Les références viennent de config.py : elles ne sont pas traduites.
    with st.container(border=True):
        if isinstance(references, (list, tuple)):
            for reference in references:
                st.markdown(f"- {reference}")
        elif isinstance(references, dict):
            for title, reference in references.items():
                st.markdown(f"**{title} :** {reference}")
        else:
            st.write(str(references))


# ============================================================
# CONTACTS DÉVELOPPEURS
# ============================================================

def _get_developers() -> list[dict[str, Any]]:
    """Récupère les coordonnées depuis config.py."""
    developers = _config_value("DEVELOPERS", [])

    if isinstance(developers, (list, tuple)) and developers:
        return [d for d in developers if isinstance(d, dict)]

    return [
        {
            "name": _config_value(f"DEV{n}_NAME", ""),
            "role": _config_value(f"DEV{n}_ROLE", ""),
            "linkedin": _config_value(f"DEV{n}_LINKEDIN", ""),
            "email": _config_value(f"DEV{n}_EMAIL", ""),
        }
        for n in (1, 2)
    ]


def _render_developer_contacts() -> None:
    _section_title(t("help.developers.title"))

    developers = _get_developers()
    if not developers:
        render_info(t("help.developers.none"))
        return

    columns = st.columns(min(2, len(developers)))

    for index, developer in enumerate(developers):
        email = developer.get("email", "")
        linkedin = developer.get("linkedin", "")

        name = developer.get("name") or t("help.developers.default_name", number=index + 1)
        role = developer.get("role") or t("help.developers.default_role")

        with columns[index % len(columns)]:
            with st.container(border=True):
                _card_title(str(name))
                st.caption(str(role))

                if _is_valid_email(email):
                    st.markdown(f"**{t('help.developers.email')} :** {email.strip()}")
                    st.link_button(
                        t("help.developers.send_email"),
                        f"mailto:{email.strip()}",
                        use_container_width=True,
                    )
                else:
                    st.caption(t("help.developers.email_missing"))

                if _is_valid_linkedin(linkedin):
                    st.link_button(
                        t("help.developers.linkedin"),
                        linkedin.strip(),
                        use_container_width=True,
                    )
                else:
                    st.caption(t("help.developers.linkedin_missing"))


# ============================================================
# SIGNALER UN PROBLÈME
# ============================================================

def _get_version() -> str:
    return str(_config_value("APP_VERSION", _config_value("VERSION", "1.0.0")))


def _collect_diagnostics() -> list[str]:
    """Informations techniques utiles au diagnostic (texte en français)."""
    lines = [
        f"Version BRIXIA : {_get_version()}",
        f"Streamlit : {st.__version__}",
        f"Python : {platform.python_version()}",
        f"Langue de l'interface : {current_language_code()}",
        f"Système d'unités : {st.session_state.get('selected_unit_system', 'SI')}",
    ]

    try:
        lines.append(f"Thème actif : {get_current_theme()}")
    except Exception:
        pass

    lines.append(f"État de la simulation : {st.session_state.get('base_case_status', 'NOT_RUN')}")

    for label, key in EXCEPTION_KEYS.items():
        value = st.session_state.get(key)
        if value:
            lines.append(f"Dernière erreur ({label}) : {value}")

    return lines


def _build_report(category: str, page: str, description: str, include_diagnostics: bool) -> str:
    """Texte du signalement : toujours en français, pour les développeurs."""
    parts = [
        "SIGNALEMENT BRIXIA",
        "========================",
        f"Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"Catégorie : {category}",
        f"Page concernée : {page}",
        "",
        "Description :",
        description.strip(),
    ]

    if include_diagnostics:
        parts += ["", "Informations techniques :"] + [f"- {line}" for line in _collect_diagnostics()]

    return "\n".join(parts) + "\n"


def _first_developer_email() -> str:
    for developer in _get_developers():
        candidate = developer.get("email", "")
        if _is_valid_email(candidate):
            return candidate.strip()
    return ""


def _render_problem_report() -> None:
    _section_title(t("help.report.title"))
    st.write(t("help.report.intro"))

    with st.form("brixia_problem_report_form"):
        category = st.selectbox(
            t("help.report.category"),
            options=list(PROBLEM_CATEGORIES),
            format_func=lambda value: t(PROBLEM_CATEGORIES[value]),
        )
        page = st.selectbox(
            t("help.report.page"),
            options=list(PROBLEM_PAGES),
            format_func=lambda value: t(PROBLEM_PAGES[value]),
        )
        description = st.text_area(
            t("help.report.description"),
            placeholder=t("help.report.description_placeholder"),
            height=150,
            max_chars=MAX_DESCRIPTION_CHARS,
        )
        include_diagnostics = st.checkbox(
            t("help.report.include_diagnostics"),
            value=True,
        )
        submitted = st.form_submit_button(t("help.report.submit"), use_container_width=True)

    if submitted:
        if not description.strip():
            render_warning(t("help.report.empty"))
        else:
            st.session_state["_brixia_problem_report"] = _build_report(
                category, page, description, include_diagnostics
            )
            notify("notif.help.report_prepared", "success")
            st.success(t("help.report.prepared"))

    report = st.session_state.get("_brixia_problem_report")
    if not report:
        return

    st.markdown(f"**{t('help.report.content')}**")
    st.code(report, language=None)

    st.download_button(
        t("help.report.download"),
        data=text_to_pdf_bytes(report, "Signalement", datetime.now().strftime("%Y-%m-%d %H:%M")),
        file_name="signalement_brixia.pdf",
        mime="application/pdf",
        use_container_width=True,
        key="help_download_report",
    )

    recipient = _first_developer_email()

    if not recipient:
        render_info(t("help.report.no_recipient"))
        return

    body = report if len(report) <= MAX_MAILTO_BODY else report[:MAX_MAILTO_BODY] + "\n[...]"
    subject = quote(f"Signalement BRIXIA - Version {_get_version()}")

    st.link_button(
        t("help.report.open_mail"),
        f"mailto:{recipient}?subject={subject}&body={quote(body)}",
        use_container_width=True,
    )

    if len(report) > MAX_MAILTO_BODY:
        st.caption(t("help.report.truncated"))


# ============================================================
# PAGE PRINCIPALE
# ============================================================

def render_help_page() -> None:
    _apply_page_layout()

    with st.container(key="help_root"):
        _render_title()

        tabs = st.tabs([
            t("help.tab.start"),
            t("help.tab.faq"),
            t("help.tab.glossary"),
            t("help.tab.docs"),
            t("help.tab.developers"),
            t("help.tab.report"),
        ])

        with tabs[0]:
            _render_start_guide()
        with tabs[1]:
            _render_faq()
        with tabs[2]:
            _render_glossary()
        with tabs[3]:
            _render_model_documentation()
        with tabs[4]:
            _render_developer_contacts()
        with tabs[5]:
            _render_problem_report()


def main() -> None:
    render_help_page()


if __name__ == "__main__":
    main()