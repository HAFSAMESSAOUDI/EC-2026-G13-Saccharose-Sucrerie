"""
gui/settings_page.py
============================================================
BRIXIA - Paramètres de l'application (outil d'ingénierie)
============================================================
  1. Langue de l'application.
  2. Système d'unités (préférence mémorisée).
  3. Notifications (affichage et effacement).
  4. Réinitialisation de la session de travail.

Tous les textes passent par utils.i18n.t().
============================================================
"""

from __future__ import annotations

from html import escape

import streamlit as st

from utils.i18n import LANGUAGE_CODES, t


# ============================================================
# 1. CONFIGURATION
# ============================================================

TEXT = "#14202E"
MUTED = "#5B6B7D"

TITLE_COLUMNS = [0.25, 6.15, 1.6]   # [marge gauche, titre, réserve]
PAGE_GAP_REM = 1.3                  # espacement entre les blocs
BUTTON_MIN_HEIGHT_PX = 46           # hauteur des boutons d'action

LANGUAGES = list(LANGUAGE_CODES.keys())

# Clés mémorisées dans st.session_state["selected_unit_system"].
UNIT_SYSTEMS = ("SI", "INDUSTRIAL")
DEFAULT_UNIT_SYSTEM = "SI"

# Données de travail effacées par la réinitialisation de session.
RESET_KEY_PREFIXES = (
    "base_case_",
    "simulation_",
    "sensitivity_",
    "optimization_",
    "_brixia_last_",
)
RESET_LIST_KEYS = ("notifications",)


# ============================================================
# 2. MISE EN PAGE
# ============================================================

def _render_html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _section_title(text: str) -> None:
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{MUTED};margin:4px 0 0;">{escape(text)}</div>'
    )


def _apply_page_layout() -> None:
    _render_html(
        f"""
        <style>
          .st-key-settings_root [data-testid="stVerticalBlock"] {{ gap:{PAGE_GAP_REM}rem; }}
          .st-key-settings_root [data-testid="stVerticalBlockBorderWrapper"] {{ padding:0; }}
          .st-key-settings_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1.1rem 1.3rem;
          }}
          .st-key-settings_root button {{ min-height:{BUTTON_MIN_HEIGHT_PX}px; }}
        </style>
        """
    )


def _render_title() -> None:
    _, col_title, _ = st.columns(TITLE_COLUMNS, vertical_alignment="center", gap="small")
    with col_title:
        _render_html(
            f"""
            <div style="text-align:center;padding:4px 0 2px;">
                <div style="font-size:36px;font-weight:700;line-height:1.15;color:{TEXT};
                            letter-spacing:-.015em;">{escape(t("settings.title"))}</div>
                <div style="font-size:16px;color:{MUTED};margin-top:9px;">
                    {escape(t("settings.scope"))}</div>
            </div>
            """
        )


def _card_header(title: str, description: str) -> None:
    _render_html(
        f"""
        <div>
            <div style="font-size:19px;font-weight:700;color:{TEXT};">{escape(title)}</div>
            <div style="font-size:14px;color:{MUTED};margin-top:5px;">{escape(description)}</div>
        </div>
        """
    )


# ============================================================
# 3. INITIALISATION
# ============================================================

def _initialize_settings() -> None:
    """Valeurs par défaut et restauration des clés de widgets."""
    state = st.session_state

    if state.get("selected_language") not in LANGUAGES:
        state["selected_language"] = "Français"

    if state.get("selected_unit_system") not in UNIT_SYSTEMS:
        state["selected_unit_system"] = DEFAULT_UNIT_SYSTEM

    if not isinstance(state.get("show_notifications"), bool):
        state["show_notifications"] = True

    # Les clés de widgets sont effacées quand la page n'est pas affichée.
    if "settings_language_selection" not in state:
        state["settings_language_selection"] = state["selected_language"]
    if "settings_unit_selection" not in state:
        state["settings_unit_selection"] = state["selected_unit_system"]
    if "settings_show_notifications" not in state:
        state["settings_show_notifications"] = state["show_notifications"]


# ============================================================
# 4. LANGUE
# ============================================================

def _on_language_change() -> None:
    # Exécuté avant le rechargement : toute la page s'affiche dans la nouvelle langue.
    st.session_state["selected_language"] = st.session_state["settings_language_selection"]


def _render_language_card() -> None:
    with st.container(border=True):
        _card_header(t("settings.language.title"), t("settings.language.description"))

        st.selectbox(
            t("settings.language.label"),
            options=LANGUAGES,
            key="settings_language_selection",
            on_change=_on_language_change,
        )

        st.caption(t("settings.language.note"))


# ============================================================
# 5. SYSTÈME D'UNITÉS
# ============================================================

def _on_unit_change() -> None:
    st.session_state["selected_unit_system"] = st.session_state["settings_unit_selection"]


def _render_units_card() -> None:
    with st.container(border=True):
        _card_header(t("settings.units.title"), t("settings.units.description"))

        st.selectbox(
            t("settings.units.label"),
            options=list(UNIT_SYSTEMS),
            format_func=lambda key: t(f"settings.units.{key}"),
            key="settings_unit_selection",
            on_change=_on_unit_change,
        )

        st.caption(t("settings.units.note"))


# ============================================================
# 6. NOTIFICATIONS
# ============================================================

def _on_notifications_toggle() -> None:
    st.session_state["show_notifications"] = st.session_state["settings_show_notifications"]


def _clear_notifications() -> None:
    st.session_state["notifications"] = []
    st.toast(t("settings.notifications.cleared"), icon=":material/check_circle:")


def _render_notifications_card() -> None:
    with st.container(border=True):
        _card_header(
            t("settings.notifications.title"),
            t("settings.notifications.description"),
        )

        st.toggle(
            t("settings.notifications.toggle"),
            key="settings_show_notifications",
            on_change=_on_notifications_toggle,
        )

        count = len(st.session_state.get("notifications") or [])

        if count:
            st.caption(t("settings.notifications.count", count=count))
        else:
            st.caption(t("settings.notifications.none"))

        st.button(
            t("settings.notifications.clear"),
            icon=":material/notifications_off:",
            key="settings_clear_notifications",
            on_click=_clear_notifications,
            disabled=count == 0,
            use_container_width=True,
        )


# ============================================================
# 7. RÉINITIALISATION DE LA SESSION
# ============================================================

def _work_keys() -> list[str]:
    """Clés de la session qui contiennent des données de travail."""
    return [
        key
        for key in st.session_state.keys()
        if isinstance(key, str) and key.startswith(RESET_KEY_PREFIXES)
    ]


def _request_reset() -> None:
    st.session_state["settings_confirm_reset"] = True


def _cancel_reset() -> None:
    st.session_state["settings_confirm_reset"] = False


def _confirm_reset() -> None:
    for key in _work_keys():
        del st.session_state[key]

    for key in RESET_LIST_KEYS:
        st.session_state[key] = []

    st.session_state["settings_confirm_reset"] = False
    st.toast(t("settings.reset.done"), icon=":material/restart_alt:")


def _render_reset_card() -> None:
    with st.container(border=True):
        _card_header(t("settings.reset.title"), t("settings.reset.description"))

        st.caption(t("settings.reset.note"))

        if not st.session_state.get("settings_confirm_reset", False):
            st.button(
                t("settings.reset.button"),
                icon=":material/restart_alt:",
                key="settings_reset_request",
                on_click=_request_reset,
                use_container_width=True,
            )
            return

        st.warning(t("settings.reset.warning"))

        col_confirm, col_cancel = st.columns(2, gap="small")
        with col_confirm:
            st.button(
                t("settings.reset.confirm"),
                type="primary",
                icon=":material/check:",
                key="settings_reset_confirm",
                on_click=_confirm_reset,
                use_container_width=True,
            )
        with col_cancel:
            st.button(
                t("settings.reset.cancel"),
                key="settings_reset_cancel",
                on_click=_cancel_reset,
                use_container_width=True,
            )


# ============================================================
# 8. PAGE PRINCIPALE
# ============================================================

def render_settings_page() -> None:
    _initialize_settings()
    _apply_page_layout()

    with st.container(key="settings_root"):
        _render_title()

        _section_title(t("settings.section.general"))
        col_left, col_right = st.columns(2, gap="small")
        with col_left:
            _render_language_card()
        with col_right:
            _render_units_card()

        _section_title(t("settings.section.session"))
        col_left, col_right = st.columns(2, gap="small")
        with col_left:
            _render_notifications_card()
        with col_right:
            _render_reset_card()


def main() -> None:
    render_settings_page()


if __name__ == "__main__":
    main()