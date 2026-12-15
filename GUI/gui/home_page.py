"""
gui/home_page.py
============================================================
BRIXIA - Page d'accueil (outil d'ingénierie)
============================================================
  1. Ligne du haut : bouton « Notifications » à droite.
  2. Titre + contexte du modèle.
  3. Actions principales.
  4. Périmètre : évaporation multi-effets / cristallisation sous vide.

Tous les textes passent par utils.i18n.t().
Aucun calcul scientifique dans ce module.
============================================================
"""

from __future__ import annotations

import base64
import io
from html import escape
from pathlib import Path
from typing import Any

import streamlit as st

from gui.components import render_notifications
from gui.navigation import go_to
from gui.theme_manager import get_current_theme_colors
from utils.i18n import t


# ============================================================
# CONFIGURATION
# ============================================================

TITLE_COLUMNS = [0.25, 6.15, 1.6]
NOTIF_COLUMNS = [7.4, 1.6]

HOME_GAP_REM = 1.6
TITLE_ACTIONS_GAP_REM = 0.55
HOME_TOP_PAD_REM = 0.2

BUTTON_MIN_HEIGHT_PX = 64
SCOPE_CARD_HEIGHT_PX = 215

BELL_FILE_STEM = "cloche"
BELL_SIZE_PX = 20

NOTIFICATIONS_DISPLAY_LIMIT = 10


# ============================================================
# OUTILS
# ============================================================

def _colors() -> dict[str, Any]:
    """Couleurs du thème actif."""
    return get_current_theme_colors()


def _render_html(content: str) -> None:
    """Affiche du HTML avec compatibilité entre versions Streamlit."""
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _navigate(page_name: str) -> None:
    """Navigue vers une page BRIXIA."""
    go_to(page_name)


def _section_title(text: str) -> None:
    """Affiche un titre de section."""
    c = _colors()
    _render_html(
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{c["muted_text"]};margin:4px 0 0;">'
        f"{escape(text)}</div>"
    )


# ============================================================
# ICÔNE CLOCHE
# ============================================================

def _find_bell_file() -> Path | None:
    """Recherche le fichier cloche dans les dossiers assets."""
    here = Path(__file__).resolve()
    roots = [here.parent, here.parent.parent, Path.cwd()]

    for root in roots:
        for sub in (("assets", "icons"), ("assets",)):
            folder = root.joinpath(*sub)

            if not folder.is_dir():
                continue

            for ext in ("png", "webp", "jpg", "jpeg", "svg"):
                for candidate in folder.glob(f"*.{ext}"):
                    if candidate.stem.lower().startswith(BELL_FILE_STEM):
                        return candidate

    return None


@st.cache_data(show_spinner=False)
def _bell_data_uri(path_str: str, mtime: float) -> str:
    """
    Prépare l'image de la cloche :
    - suppression du fond blanc ;
    - suppression des marges ;
    - centrage dans un carré ;
    - redimensionnement.
    """
    path = Path(path_str)
    suffix = path.suffix.lower()

    if suffix == ".svg":
        return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode("ascii")

    try:
        import numpy as np
        from PIL import Image

        image = Image.open(path).convert("RGBA")
        data = np.array(image)

        if data[..., 3].min() == 255:
            near_white = (data[..., :3] > 238).all(axis=2)
            data[..., 3] = np.where(near_white, 0, 255)

        image = Image.fromarray(data)

        bbox = image.getchannel("A").getbbox()
        if bbox:
            image = image.crop(bbox)

        side = max(image.size)
        square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
        square = square.resize((96, 96), Image.LANCZOS)

        buffer = io.BytesIO()
        square.save(buffer, format="PNG")

        return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

    except Exception:
        mime = "image/png" if suffix == ".png" else f"image/{suffix.lstrip('.')}"
        return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _bell_css() -> str:
    """Ajoute la cloche devant le libellé Notifications."""
    bell_file = _find_bell_file()

    if bell_file is None:
        return ""

    uri = _bell_data_uri(str(bell_file), bell_file.stat().st_mtime)

    return f"""
        .st-key-home_notifications button {{
            display:flex !important;
            align-items:center;
            justify-content:center;
            gap:8px;
        }}

        .st-key-home_notifications button::before {{
            content:"";
            flex:0 0 auto;
            width:{BELL_SIZE_PX}px;
            height:{BELL_SIZE_PX}px;
            background:url('{uri}') center / contain no-repeat;
        }}
    """


# ============================================================
# MISE EN PAGE
# ============================================================

def _apply_home_layout() -> None:
    """Applique les styles spécifiques à la page d'accueil."""
    _render_html(
        f"""
        <style>
          [data-testid="stMain"] [data-testid="stImage"],
          [data-testid="stMain"] [data-testid="stImageContainer"],
          [data-testid="stMain"] [data-testid="stFullScreenFrame"],
          [data-testid="stMain"] img[alt*="logo" i],
          [data-testid="stMain"] img[alt*="brixia" i] {{
              display:none !important;
          }}

          [data-testid="stApp"]::before,
          [data-testid="stApp"]::after,
          [data-testid="stAppViewContainer"]::before,
          [data-testid="stAppViewContainer"]::after,
          [data-testid="stMain"]::before,
          [data-testid="stMain"]::after,
          [data-testid="stMainBlockContainer"]::before,
          [data-testid="stMainBlockContainer"]::after {{
              content:none !important;
              background-image:none !important;
              display:none !important;
          }}

          [data-testid="stMain"],
          [data-testid="stMainBlockContainer"] {{
              background-image:none !important;
          }}

          .st-key-home_root {{
              padding-top:{HOME_TOP_PAD_REM}rem;
          }}

          .st-key-home_root [data-testid="stVerticalBlock"] {{
              gap:{HOME_GAP_REM}rem;
          }}

          .st-key-home_root [data-testid="stVerticalBlockBorderWrapper"] {{
              padding:0;
          }}

          .st-key-home_root [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1.15rem 1.3rem;
          }}

          .st-key-home_actions button {{
              min-height:{BUTTON_MIN_HEIGHT_PX}px !important;
          }}

          .st-key-home_root .st-key-home_title_actions
          [data-testid="stVerticalBlock"] {{
              gap:{TITLE_ACTIONS_GAP_REM}rem;
          }}

          {_bell_css()}
        </style>
        """
    )


# ============================================================
# NOTIFICATIONS
# ============================================================

def _render_notifications_bar() -> None:
    """Affiche le bouton de notifications (si l'option est activée)."""
    if not st.session_state.get("show_notifications", True):
        return

    _, col_notif = st.columns(NOTIF_COLUMNS, vertical_alignment="center", gap="small")

    with col_notif:
        notifications: Any = st.session_state.get("notifications", [])

        if not isinstance(notifications, (list, tuple)):
            notifications = []

        count = len(notifications)

        label = (
            t("home.notifications.label_count", count=count)
            if count
            else t("home.notifications.label")
        )

        with st.container(key="home_notifications"):
            with st.popover(label, use_container_width=True):
                render_notifications(limit=NOTIFICATIONS_DISPLAY_LIMIT)


# ============================================================
# TITRE ET CONTEXTE
# ============================================================

def _render_title() -> None:
    """Affiche le titre et le périmètre général du projet."""
    c = _colors()

    _, col_title, _ = st.columns(TITLE_COLUMNS, vertical_alignment="center", gap="small")

    with col_title:
        _render_html(
            f"""
            <div style="text-align:center;padding:4px 0 2px;">
                <h1 style="margin:0;font-size:36px;font-weight:700;line-height:1.15;
                           color:{c['secondary']};letter-spacing:-.015em;">
                    {escape(t("home.title"))}
                </h1>

                <div style="font-size:16px;color:{c['muted_text']};margin-top:9px;">
                    {escape(t("home.scope"))}
                </div>
            </div>
            """
        )


# ============================================================
# ACTIONS PRINCIPALES
# ============================================================

def _render_actions() -> None:
    """Affiche les raccourcis vers les principales fonctionnalités."""
    _section_title(t("home.actions.title"))

    with st.container(key="home_actions"):
        cols = st.columns(4, gap="small")

        with cols[0]:
            if st.button(
                t("home.actions.new_simulation"),
                key="home_new_simulation",
                icon=":material/add:",
                type="primary",
                use_container_width=True,
            ):
                _navigate("Simulation")

        with cols[1]:
            if st.button(
                t("home.actions.load_scenario"),
                key="home_load_scenario",
                icon=":material/folder_open:",
                type="secondary",
                use_container_width=True,
            ):
                st.session_state["scenario_loader_requested"] = True
                _navigate("Simulation")

        with cols[2]:
            if st.button(
                t("home.actions.results"),
                key="home_results",
                icon=":material/monitoring:",
                type="secondary",
                use_container_width=True,
            ):
                _navigate("Résultats")

        with cols[3]:
            if st.button(
                t("home.actions.analysis"),
                key="home_analysis",
                icon=":material/analytics:",
                type="secondary",
                use_container_width=True,
            ):
                _navigate("Analyse")


# ============================================================
# PÉRIMÈTRE DU MODÈLE
# ============================================================

def _scope_card(title: str, description: str, tags: str) -> None:
    """Affiche une carte descriptive du périmètre scientifique."""
    c = _colors()

    with st.container(border=True, height=SCOPE_CARD_HEIGHT_PX):
        _render_html(
            f"""
            <div>
                <h2 style="margin:0;font-size:19px;font-weight:700;color:{c['secondary']};">
                    {escape(title)}
                </h2>

                <div style="font-size:15px;color:{c['text']};line-height:1.6;margin-top:9px;">
                    {escape(description)}
                </div>

                <div style="font-size:13px;color:{c['muted_text']};margin-top:14px;">
                    {escape(tags)}
                </div>
            </div>
            """
        )


def _render_scope() -> None:
    """Présente les deux grands domaines du modèle."""
    _section_title(t("home.model_scope.title"))

    with st.container(key="home_scope"):
        col_left, col_right = st.columns(2, gap="small")

        with col_left:
            _scope_card(
                t("home.model_scope.evaporation.title"),
                t("home.model_scope.evaporation.description"),
                t("home.model_scope.evaporation.tags"),
            )

        with col_right:
            _scope_card(
                t("home.model_scope.crystallization.title"),
                t("home.model_scope.crystallization.description"),
                t("home.model_scope.crystallization.tags"),
            )


# ============================================================
# PAGE PRINCIPALE
# ============================================================

def render_home_page() -> None:
    """Construit la page d'accueil BRIXIA."""
    _apply_home_layout()

    with st.container(key="home_root"):
        _render_notifications_bar()

        with st.container(key="home_title_actions"):
            _render_title()
            _render_actions()

        _render_scope()


def render_page() -> None:
    """Alias compatible avec les conventions des pages BRIXIA."""
    render_home_page()


def main() -> None:
    """Point d'entrée de la page appelé par app.py."""
    render_home_page()


if __name__ == "__main__":
    main()