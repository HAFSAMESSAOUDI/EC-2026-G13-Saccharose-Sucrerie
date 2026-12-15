"""
app.py
============================================================
BRIXIA - Industrial Sugar Process Simulation

Application principale : navigation Streamlit (URL uniques),
barre latérale (logo + un seul ovale d'icônes PNG, étroit,
aligné sur l'hexagone du logo et étiré du bas du logo jusqu'au
pied de la barre, sans ligne de séparation avec la page),
thème clair « ingénierie / bureau d'études » (gris acier et
bleu), police IBM Plex Sans, état de session et connexion au
moteur scientifique.

Les calculs scientifiques sont délégués à SUGAR_PROCESS_SIMULATOR.
============================================================
"""

from __future__ import annotations

import base64
import html
import importlib
import importlib.util
import io
import sys
import unicodedata
from pathlib import Path

import streamlit as st


# ============================================================
# 1. CHARGEMENT DE LA CONFIGURATION
# ============================================================

GUI_ROOT = Path(__file__).resolve().parent
GUI_CONFIG_PATH = GUI_ROOT / "config.py"

if not GUI_CONFIG_PATH.is_file():
    raise FileNotFoundError(f"Configuration BRIXIA introuvable : {GUI_CONFIG_PATH}")

CONFIG_MODULE_NAME = "_brixia_gui_config"

if CONFIG_MODULE_NAME in sys.modules:
    gui_config = sys.modules[CONFIG_MODULE_NAME]
else:
    spec = importlib.util.spec_from_file_location(CONFIG_MODULE_NAME, GUI_CONFIG_PATH)
    if spec is None or spec.loader is None:
        raise ImportError("Impossible de charger config.py.")
    gui_config = importlib.util.module_from_spec(spec)
    sys.modules[CONFIG_MODULE_NAME] = gui_config
    try:
        spec.loader.exec_module(gui_config)
    except Exception:
        sys.modules.pop(CONFIG_MODULE_NAME, None)
        raise


# ============================================================
# 2. VALIDATION DE LA CONFIGURATION
# ============================================================

REQUIRED_CONFIG_ATTRIBUTES = (
    "APP_NAME", "APP_SUBTITLE", "APP_VERSION", "PAGE_TITLE", "PAGE_ICON",
    "LAYOUT", "INITIAL_SIDEBAR_STATE", "PAGES", "PAGE_FILES",
    "SIMULATOR_ROOT", "THEMES", "DEFAULT_THEME", "DEVELOPERS",
)

missing_attributes = [n for n in REQUIRED_CONFIG_ATTRIBUTES if not hasattr(gui_config, n)]
if missing_attributes:
    raise ImportError("Attributs manquants dans config.py : " + ", ".join(missing_attributes))

EXPECTED_PAGES = ["Accueil", "Simulation", "Résultats", "Analyse", "Paramètres", "Aide"]

if list(gui_config.PAGES) != EXPECTED_PAGES:
    raise ValueError("La navigation doit respecter exactement l'ordre officiel des six pages.")

if set(gui_config.PAGE_FILES) != set(EXPECTED_PAGES):
    raise ValueError("PAGE_FILES doit définir les six pages officielles.")


# ============================================================
# 3. PARAMÈTRES DE L'APPLICATION
# ============================================================

APP_NAME = gui_config.APP_NAME
APP_SUBTITLE = gui_config.APP_SUBTITLE
APP_VERSION = gui_config.APP_VERSION
PAGE_TITLE = gui_config.PAGE_TITLE
PAGE_ICON = gui_config.PAGE_ICON
LAYOUT = gui_config.LAYOUT
INITIAL_SIDEBAR_STATE = gui_config.INITIAL_SIDEBAR_STATE

SIMULATOR_ROOT = Path(gui_config.SIMULATOR_ROOT).expanduser().resolve()

PAGES = list(gui_config.PAGES)
PAGE_FILES = dict(gui_config.PAGE_FILES)

# Icônes Material : utilisées seulement si l'icône PNG est introuvable.
PAGE_ICONS = getattr(
    gui_config,
    "PAGE_ICONS",
    {
        "Accueil": ":material/home:",
        "Simulation": ":material/science:",
        "Résultats": ":material/monitoring:",
        "Analyse": ":material/analytics:",
        "Paramètres": ":material/settings:",
        "Aide": ":material/help_outline:",
    },
)

# --- Identité visuelle : gris acier, texte bleu-gris foncé, accent azur ---
BRAND = {
    "background": "#EEF1F5",
    "surface": "#FFFFFF",
    "surface_alt": "#F7F9FB",
    "sidebar": "#EEF1F5",       # identique au fond : aucun bord entre les deux zones
    "border": "#D3DAE4",
    "text": "#14202E",
    "muted": "#5B6B7D",
    "azure": "#1E6FD9",
    "azure_dark": "#1859B0",
    "royal": "#2F4FBF",
    "success": "#1E8E5A",
    "warning": "#B7791F",
    "error": "#C0392B",
}

# --- Typographie : IBM Plex Sans (chargée depuis Google Fonts, repli système si hors ligne) ---
FONT_STACK = '"IBM Plex Sans", "Inter", "Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif'
FONT_MONO_STACK = '"IBM Plex Mono", "Cascadia Mono", Consolas, "Courier New", monospace'
FONT_IMPORT_URL = (
    "https://fonts.googleapis.com/css2?"
    "family=IBM+Plex+Sans:wght@400;500;600;700"
    "&family=IBM+Plex+Mono:wght@400;500&display=swap"
)

# Effets d'animation continus (flottement) : désactivés pour un rendu sobre.
FLOATING_EFFECTS = False

# --- Dimensions de la barre latérale (px) ---
SIDEBAR_WIDTH = 190          # assez large pour que tous les noms de pages restent visibles
SIDEBAR_PAD_TOP = 8          # marge haute du contenu de la barre
SIDEBAR_BLOCK_GAP = 8        # espace vertical automatique entre les blocs de la barre
SIDEBAR_FOOT_SPACE = 42      # hauteur réservée sous l'ovale (contacts + version) : plus petit = ovale plus long
LOGO_PILL_GAP = -10          # négatif : le haut arrondi de l'ovale remonte sous le bas du logo

PILL_WIDTH = 46              # largeur de l'ovale
PILL_LEFT_OFFSET = 40        # position de l'ovale ; axe = 40 + 46/2 = 63
PILL_GAP = 14                # espacement régulier entre les icônes
PILL_PAD_Y = 18              # marge intérieure haute et basse de l'ovale
NAV_BUTTON_SIZE = 38
NAV_ICON_SIZE = 22
ICON_NORMALIZED_PX = 128

# --- Logo de la barre latérale ---
LOGO_WIDTH = 125             # largeur d'affichage
LOGO_MAX_HEIGHT = 140        # hauteur maximale d'affichage
LOGO_RENDER_SCALE = 3        # image réduite à 3x la taille d'affichage (netteté sur écrans HD)

NAV_TOP = ("Accueil", "Simulation", "Analyse", "Résultats")
NAV_BOTTOM = ("Paramètres", "Aide")

NAV_KEYS = {
    "Accueil": "accueil",
    "Simulation": "simulation",
    "Résultats": "resultats",
    "Analyse": "analyse",
    "Paramètres": "parametres",
    "Aide": "aide",
}

ICON_ALIASES = {
    "Accueil": ("accueil", "home", "house", "maison"),
    "Simulation": ("simulation", "simulat", "flask"),
    "Résultats": ("resultat", "result", "chart"),
    "Analyse": ("analyse", "analysis", "analytic"),
    "Paramètres": ("parametre", "setting", "gear", "config"),
    "Aide": ("aide", "help", "question", "support"),
}

# Fichiers d'assets qui ne sont pas des icônes de navigation.
NON_NAV_ASSETS = ("logo", "cloche")


def _asset_folders(*subfolders: str) -> list[Path]:
    roots = [GUI_ROOT, GUI_ROOT.parent, Path.cwd()]
    folders = []
    for root in roots:
        folder = root.joinpath("assets", *subfolders)
        if folder.is_dir() and folder not in folders:
            folders.append(folder)
    return folders


def _plain(text: str) -> str:
    """Minuscules sans accents."""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower()


def _find_logo() -> Path | None:
    """Cherche un fichier « logo » dans assets/."""
    for folder in _asset_folders():
        for pattern in ("brixia_logo.*", "*logo*.png", "*logo*.jpg",
                        "*logo*.jpeg", "*logo*.webp", "*logo*.svg"):
            matches = sorted(folder.glob(pattern))
            if matches:
                return matches[0]
    return None


LOGO_PATH = _find_logo()


def _find_nav_icon(page_name: str) -> Path | None:
    """Trouve l'icône d'une page dans assets/icons (ou assets/), nom flexible."""
    aliases = ICON_ALIASES[page_name]
    folders = _asset_folders("icons") + _asset_folders()

    candidates: list[Path] = []
    for folder in folders:
        for ext in ("png", "webp", "svg"):
            candidates.extend(folder.glob(f"*.{ext}"))
            candidates.extend(folder.glob(f"*.{ext.upper()}"))

    candidates = [
        p for p in candidates
        if not any(word in _plain(p.stem) for word in NON_NAV_ASSETS)
    ]

    for alias in aliases:
        for path in candidates:
            if _plain(path.stem) == alias:
                return path
    for alias in aliases:
        for path in candidates:
            if alias in _plain(path.stem):
                return path
    return None


@st.cache_data(show_spinner=False)
def _icon_data_uri(path_str: str, mtime: float) -> str:
    """
    Data-URI de l'icône, normalisée : marges transparentes retirées,
    carré centré, redimensionné (taille visuelle homogène).
    """
    path = Path(path_str)
    suffix = path.suffix.lower()

    if suffix == ".svg":
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/svg+xml;base64,{encoded}"

    try:
        from PIL import Image

        image = Image.open(path).convert("RGBA")
        bbox = image.getchannel("A").getbbox()
        if bbox:
            image = image.crop(bbox)

        side = max(image.size)
        square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
        square = square.resize((ICON_NORMALIZED_PX, ICON_NORMALIZED_PX), Image.LANCZOS)

        buffer = io.BytesIO()
        square.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"

    except Exception:
        mime = "image/png" if suffix == ".png" else f"image/{suffix.lstrip('.')}"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"


def _detect_symbol_center(image) -> float:
    """
    Position horizontale (0 à 1) du centre de l'hexagone du logo : on prend
    le plus grand élément connecté de l'image (les lettres du mot BRIXIA
    sont de petits éléments séparés). Retourne 0.5 si la détection échoue.
    """
    try:
        import numpy as np
        from scipy import ndimage

        rgba = np.array(image.convert("RGBA"))
        alpha = rgba[..., 3]

        if alpha.min() < 250:
            mask = alpha > 40
        else:
            corner = rgba[0, 0, :3].astype(int)
            mask = np.abs(rgba[..., :3].astype(int) - corner).sum(axis=2) > 90

        labels, count = ndimage.label(mask)
        if count == 0:
            return 0.5

        sizes = ndimage.sum(mask, labels, range(1, count + 1))
        largest = int(np.argmax(sizes)) + 1
        columns = np.where((labels == largest).any(axis=0))[0]
        if columns.size == 0:
            return 0.5

        return float((columns.min() + columns.max() + 1) / 2 / image.width)

    except Exception:
        return 0.5


@st.cache_data(show_spinner=False)
def _logo_render_data(
    path_str: str, mtime: float, display_width: int, scale: int
) -> tuple[str, float, float]:
    """
    Logo prêt à afficher : fond clair uni rendu transparent, marges retirées, réduit
    avec un filtre de haute qualité (LANCZOS) à `scale` fois la taille d'affichage,
    jamais agrandi. Retourne (data-URI, rapport hauteur/largeur, position de l'hexagone).
    """
    path = Path(path_str)
    suffix = path.suffix.lower()

    if suffix == ".svg":
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/svg+xml;base64,{encoded}", 1.0, 0.5

    try:
        import numpy as np
        from PIL import Image

        image = Image.open(path).convert("RGBA")
        data = np.array(image)

        # Image sans transparence : si le coin est clair, on le traite comme un fond.
        if data[..., 3].min() == 255:
            corner = data[0, 0, :3].astype(int)
            if (corner > 225).all():
                distance = np.abs(data[..., :3].astype(int) - corner).sum(axis=2)
                data[..., 3] = np.where(distance < 40, 0, 255)
                image = Image.fromarray(data)

        bbox = image.getchannel("A").getbbox()
        if bbox:
            image = image.crop(bbox)

        target_width = display_width * scale
        if image.width > target_width:
            new_height = max(1, round(image.height * target_width / image.width))
            image = image.resize((target_width, new_height), Image.LANCZOS)

        symbol_center = _detect_symbol_center(image)

        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}", image.height / image.width, symbol_center

    except Exception:
        mime = "image/png" if suffix == ".png" else f"image/{suffix.lstrip('.')}"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}", 1.0, 0.5


def _logo_layout() -> dict | None:
    """
    Géométrie du logo : taille d'affichage et décalage gauche qui place
    le centre de l'hexagone sur l'axe vertical de l'ovale.
    """
    if LOGO_PATH is None:
        return None

    uri, ratio, symbol_center = _logo_render_data(
        str(LOGO_PATH), LOGO_PATH.stat().st_mtime, LOGO_WIDTH, LOGO_RENDER_SCALE
    )
    ratio = ratio if ratio > 0 else 1.0

    height = min(round(LOGO_WIDTH * ratio), LOGO_MAX_HEIGHT)
    width = round(height / ratio)

    pill_axis = PILL_LEFT_OFFSET + PILL_WIDTH / 2
    margin_left = max(0, round(pill_axis - symbol_center * width))

    return {"uri": uri, "width": width, "height": height, "margin_left": margin_left}


# ============================================================
# 4. CONFIGURATION STREAMLIT
# ============================================================

st.set_page_config(
    page_title="BRIXIA",
    page_icon=LOGO_PATH,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 5. IMPORTATION DES MODULES BRIXIA
# ============================================================

from core.simulator_connector import check_simulator_available  # noqa: E402

from gui.navigation import register_pages  # noqa: E402

from gui.theme_manager import (  # noqa: E402
    initialize_theme,
    apply_theme,
    get_available_themes,
    get_current_theme,
    set_theme,
)


# ============================================================
# 6. CORRESPONDANCE DES MODULES
# ============================================================

PAGE_MODULES = {
    "Accueil": "gui.home_page",
    "Simulation": "gui.simulation_page",
    "Résultats": "gui.results_page",
    "Analyse": "gui.analysis_page",
    "Paramètres": "gui.settings_page",
    "Aide": "gui.help_page",
}

PAGE_URLS = {
    "Accueil": "accueil",
    "Simulation": "simulation",
    "Résultats": "resultats",
    "Analyse": "analyse",
    "Paramètres": "parametres",
    "Aide": "aide",
}


# ============================================================
# 7. CLÉS DE SESSION
# ============================================================

BASE_CASE_KEYS = {
    "base_case_result": None,
    "base_case_inputs": None,
    "base_case_report": None,
    "base_case_figures": [],
    "base_case_status": "NOT_RUN",
    "base_case_error": None,
}

SENSITIVITY_KEYS = {"sensitivity_result": None, "sensitivity_status": "NOT_RUN"}
OPTIMIZATION_KEYS = {"optimization_result": None, "optimization_status": "NOT_RUN"}

GLOBAL_SESSION_DEFAULTS = {
    **BASE_CASE_KEYS,
    **SENSITIVITY_KEYS,
    **OPTIMIZATION_KEYS,
    "simulation_history": [],
    "current_simulation_status": "NOT_RUN",
    "user_name": "Utilisateur",
    "notifications": [],
    "selected_unit_system": getattr(gui_config, "DEFAULT_UNIT_SYSTEM", "Système international"),
    "selected_language": getattr(gui_config, "LANGUAGE_DEFAULT", "Français"),
    "numeric_settings": dict(getattr(gui_config, "NUMERIC_SETTINGS", {})),
    "display_settings": dict(getattr(gui_config, "DISPLAY_SETTINGS", {})),
    "solver_settings": dict(getattr(gui_config, "SOLVER_SETTINGS", {})),
    "export_settings": dict(getattr(gui_config, "EXPORT_SETTINGS", {})),
    "model_assumptions": dict(getattr(gui_config, "MODEL_ASSUMPTIONS", {})),
    "process_defaults": dict(getattr(gui_config, "PROCESS_DEFAULTS", {})),
}


def initialize_app_state() -> None:
    """Initialise les variables de session BRIXIA."""
    for key, value in GLOBAL_SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value.copy() if isinstance(value, (dict, list)) else value


# ============================================================
# 8. OUTILS GÉNÉRAUX
# ============================================================

def get_simulator_status() -> bool:
    """Vérifie la disponibilité du moteur scientifique."""
    try:
        return bool(check_simulator_available())
    except Exception:
        return False


def get_analysis_data() -> list:
    """Retourne les résultats des modules scientifiques."""
    return [
        ("Simulation de référence", st.session_state.get("base_case_result"),
         st.session_state.get("base_case_status", "NOT_RUN")),
        ("Analyse de sensibilité", st.session_state.get("sensitivity_result"),
         st.session_state.get("sensitivity_status", "NOT_RUN")),
        ("Optimisation", st.session_state.get("optimization_result"),
         st.session_state.get("optimization_status", "NOT_RUN")),
    ]


def get_status_label(status: str) -> str:
    """Traduit les statuts techniques."""
    labels = {
        "SUCCESS": "Terminée",
        "COMPLETED": "Terminée",
        "CONVERGED": "Convergée",
        "ERROR": "Erreur",
        "FAILED": "Échec",
        "RUNNING": "En cours",
        "NOT_RUN": "Non exécutée",
        "OK": "Validée",
        "WARNING": "Avertissement",
    }
    return labels.get(str(status).upper(), "État inconnu")


def get_theme_colors() -> dict:
    """Palette BRIXIA claire (ingénierie / bureau d'études)."""
    return {
        "background": BRAND["background"],
        "surface": BRAND["surface"],
        "surface_alt": BRAND["surface_alt"],
        "sidebar": BRAND["sidebar"],
        "sidebar_alt": BRAND["surface_alt"],
        "sidebar_text": BRAND["text"],
        "sidebar_muted": BRAND["muted"],
        "text": BRAND["text"],
        "muted": BRAND["muted"],
        "border": BRAND["border"],
        "accent": BRAND["azure"],
        "secondary": BRAND["royal"],
        "chart_primary": BRAND["azure"],
        "chart_secondary": BRAND["royal"],
        "success": BRAND["success"],
        "warning": BRAND["warning"],
        "error": BRAND["error"],
    }


def navigate_to(page: str) -> None:
    """Fonction conservée pour compatibilité."""
    if page in PAGES:
        st.session_state["_brixia_requested_page"] = page


# ============================================================
# 9. RENDU HTML
# ============================================================

def render_html(content: str) -> None:
    """Affiche du HTML."""
    if not isinstance(content, str):
        raise TypeError("Le contenu HTML doit être une chaîne.")
    content = content.strip()
    if not content:
        return
    renderer = getattr(st, "html", None)
    if callable(renderer):
        renderer(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


# ============================================================
# 10. GESTION DU THÈME
# ============================================================

def synchronize_theme() -> None:
    """Vérifie que le thème actif reste valide."""
    if get_current_theme() not in get_available_themes():
        set_theme(gui_config.DEFAULT_THEME)


# ============================================================
# 11. PIED DE BARRE : CONTACTS + VERSION
# ============================================================

def render_sidebar_footer() -> None:
    """
    Pied de la barre latérale, centré sur l'axe de l'ovale :
    liens des développeurs puis numéro de version (compact).
    """
    developers = getattr(gui_config, "DEVELOPERS", [])
    links = []

    for developer in developers:
        if not isinstance(developer, dict):
            continue
        name = str(developer.get("name", "")).strip()
        linkedin = str(developer.get("linkedin", "")).strip()
        email = str(developer.get("email", "")).strip()

        if linkedin.startswith("https://"):
            links.append(
                f'<a href="{html.escape(linkedin, quote=True)}" target="_blank" '
                f'rel="noopener noreferrer" title="LinkedIn {html.escape(name)}" '
                f'style="color:{BRAND["muted"]};text-decoration:none;">in</a>'
            )
        if email and "@" in email:
            links.append(
                f'<a href="mailto:{html.escape(email, quote=True)}" '
                f'title="E-mail {html.escape(name)}" '
                f'style="color:{BRAND["muted"]};text-decoration:none;">✉</a>'
            )

    version = html.escape(str(APP_VERSION).lstrip("vV"))
    links_html = (
        f'<div style="display:flex;justify-content:center;gap:9px;'
        f'font-size:12px;font-weight:700;line-height:1.1;">{"".join(links)}</div>'
        if links
        else ""
    )

    render_html(
        f"""
        <div style="width:{PILL_WIDTH}px;margin-left:{PILL_LEFT_OFFSET}px;
                    display:flex;flex-direction:column;align-items:center;gap:3px;">
            {links_html}
            <div style="font-size:10px;line-height:1.1;color:{BRAND["muted"]};
                        letter-spacing:.04em;">v{version}</div>
        </div>
        """
    )


# ============================================================
# 12. ÉCRAN DE SORTIE (conservé, non relié à un bouton)
# ============================================================

def logout() -> None:
    """Quitte l'interface BRIXIA et réinitialise la session."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state["_brixia_logged_out"] = True


def render_logout_screen() -> None:
    """Écran de sortie."""
    render_html(
        f"""
        <div style="min-height:75vh;display:flex;align-items:center;justify-content:center;
                    text-align:center;padding:30px;">
            <div class="brixia-card" style="max-width:540px;width:100%;padding:45px 35px;">
                <h1 style="color:{BRAND["text"]};font-size:26px;margin:0 0 12px;">À bientôt</h1>
                <p style="color:{BRAND["muted"]};font-size:14px;line-height:1.7;margin:0;">
                    Vous avez quitté l'interface BRIXIA.
                    Votre session a été réinitialisée.
                </p>
            </div>
        </div>
        """
    )

    st.button(
        "Revenir à BRIXIA",
        key="brixia_reconnect_button",
        type="primary",
        on_click=lambda: st.session_state.update({"_brixia_logged_out": False}),
    )


# ============================================================
# 13. BARRE LATÉRALE
# ============================================================

def render_sidebar_header() -> None:
    """
    Logo net (réduction LANCZOS), sans fond ni effet, non cliquable.
    Il est décalé pour que le centre de l'hexagone soit sur l'axe vertical de l'ovale.
    """
    layout = _logo_layout()

    if layout is None:
        render_html(
            f"""
            <div style="width:{PILL_WIDTH}px;margin-left:{PILL_LEFT_OFFSET}px;text-align:center;
                        font-size:34px;font-weight:800;color:{BRAND["azure"]};">B</div>
            """
        )
        st.caption("Logo introuvable dans assets/.")
        return

    render_html(
        f"""
        <style>
          .brixia-logo-wrap {{
              width:100%; margin:0; padding:0;
              pointer-events:none; user-select:none;
          }}
          .brixia-logo-img {{
              width:{layout["width"]}px; height:{layout["height"]}px;
              margin-left:{layout["margin_left"]}px;
              background:url('{layout["uri"]}') center / contain no-repeat;
              image-rendering:auto;
          }}
        </style>
        <div class="brixia-logo-wrap"><div class="brixia-logo-img"></div></div>
        """
    )


def _nav_link(name: str, page_map: dict) -> None:
    has_icon = _find_nav_icon(name) is not None
    with st.container(key=f"nav_ico_{NAV_KEYS[name]}"):
        st.page_link(
            page_map[name],
            label=name,
            icon=None if has_icon else PAGE_ICONS.get(name),
            use_container_width=True,
        )


def render_sidebar(navigation_pages: list) -> None:
    """Logo, ovale pleine hauteur (Paramètres et Aide en bas), pied de barre."""
    page_map = dict(zip(PAGES, navigation_pages))

    with st.sidebar:
        render_sidebar_header()

        with st.container(key="nav_pill"):
            for name in NAV_TOP:
                _nav_link(name, page_map)

            st.markdown('<div class="nav-spacer"></div>', unsafe_allow_html=True)

            for name in NAV_BOTTOM:
                _nav_link(name, page_map)

        render_sidebar_footer()


# ============================================================
# 14. CSS GLOBAL ET BARRE LATÉRALE
# ============================================================

def apply_application_styles() -> None:
    """Style global clair : surfaces nettes, typographie IBM Plex Sans, éléments Streamlit masqués."""
    animations_enabled = st.session_state.get("display_settings", {}).get("animations", True)

    animation_css = (
        """
        @keyframes brixiaFadeIn {
            from { opacity:0; transform:translateY(6px); }
            to { opacity:1; transform:translateY(0); }
        }
        [data-testid="stMainBlockContainer"] { animation:brixiaFadeIn .35s ease both; }
        """
        if animations_enabled
        else ""
    )

    floating_css = (
        """
        @keyframes brixiaFloatSoft {
            0%, 100% { transform:translateY(0); }
            50%      { transform:translateY(-3px); }
        }
        .st-key-nav_pill { animation:brixiaFloatSoft 7s ease-in-out infinite; }
        """
        if (animations_enabled and FLOATING_EFFECTS)
        else ""
    )

    b = BRAND

    render_html(
        f"""
        <style>
        @import url('{FONT_IMPORT_URL}');

        :root {{ color-scheme: light; }}

        html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {{
            background:{b["background"]} !important;
            color:{b["text"]} !important;
            font-family:{FONT_STACK};
        }}

        /* ---------- Police professionnelle (icônes Material préservées) ---------- */
        .stApp, .stApp p, .stApp li, .stApp label, .stApp a,
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        .stApp td, .stApp th, .stApp button, .stApp input, .stApp textarea,
        .stApp select, .stApp div,
        .stApp span:not([data-testid="stIconMaterial"]) {{
            font-family:{FONT_STACK} !important;
        }}
        .stApp code, .stApp pre, .stApp kbd, .stApp samp {{
            font-family:{FONT_MONO_STACK} !important;
        }}
        .stApp {{
            font-variant-numeric: tabular-nums;
            -webkit-font-smoothing: antialiased;
            text-rendering: optimizeLegibility;
            line-height:1.55;
        }}

        [data-testid="stMain"],
        [data-testid="stMainBlockContainer"] {{
            background:transparent !important;
            color:{b["text"]} !important;
        }}
        [data-testid="stMainBlockContainer"] {{ max-width:1400px; padding-top:1.2rem; }}

        /* ---------- Éléments de développement masqués ---------- */
        #MainMenu, footer,
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        [data-testid="stAppDeployButton"],
        [data-testid="stMainMenu"],
        .stDeployButton, .viewerBadge_container__r5tak {{
            display:none !important;
            visibility:hidden !important;
        }}
        [data-testid="stHeader"] {{ background:transparent !important; height:0 !important; }}
        [data-testid="stSidebarNav"] {{ display:none !important; }}

        /* ---------- Typographie ---------- */
        h1, h2, h3, h4, h5, h6 {{
            color:{b["text"]} !important;
            font-weight:600;
            letter-spacing:-.01em;
        }}
        [data-testid="stMarkdownContainer"], label, p, span {{ color:{b["text"]}; }}
        [data-testid="stCaptionContainer"] {{ color:{b["muted"]} !important; }}

        /* ---------- Cartes : surfaces nettes ---------- */
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stExpander"],
        [data-testid="stMetric"],
        .brixia-card, .brixia-glass {{
            background:{b["surface"]} !important;
            border:1px solid {b["border"]} !important;
            border-radius:14px !important;
            box-shadow:0 1px 2px rgba(20,32,46,.05), 0 6px 18px rgba(20,32,46,.06);
            transition:border-color .25s ease, box-shadow .25s ease;
        }}
        [data-testid="stVerticalBlockBorderWrapper"]:hover,
        .brixia-card:hover, .brixia-glass:hover {{
            border-color:rgba(30,111,217,.45) !important;
            box-shadow:0 1px 2px rgba(20,32,46,.06), 0 8px 22px rgba(30,111,217,.12);
        }}
        [data-testid="stMetric"] {{ padding:14px; }}
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {{
            color:{b["text"]} !important;
        }}

        /* ---------- Boutons : aucun texte tronqué ---------- */
        .stButton > button,
        [data-testid^="stBaseButton"] {{
            height:auto !important;
            min-height:44px;
            padding:8px 18px !important;
            border-radius:10px !important;
            white-space:normal !important;
            line-height:1.25;
            transition:background .2s ease, border-color .2s ease,
                       box-shadow .2s ease, transform .2s ease;
        }}
        .stButton > button p,
        [data-testid^="stBaseButton"] p,
        [data-testid^="stBaseButton"] [data-testid="stMarkdownContainer"] {{
            white-space:normal !important;
            overflow:visible !important;
            text-overflow:clip !important;
            font-size:14.5px;
            font-weight:600;
            line-height:1.25;
        }}
        button[kind="primary"], [data-testid="stBaseButton-primary"] {{
            background:{b["azure"]} !important;
            color:#FFFFFF !important;
            border:1px solid {b["azure"]} !important;
            box-shadow:0 1px 2px rgba(30,111,217,.25);
        }}
        button[kind="primary"] p, [data-testid="stBaseButton-primary"] p {{ color:#FFFFFF !important; }}
        button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {{
            background:{b["azure_dark"]} !important;
            border-color:{b["azure_dark"]} !important;
            transform:translateY(-1px);
            box-shadow:0 6px 16px rgba(30,111,217,.28);
        }}
        button[kind="secondary"], [data-testid="stBaseButton-secondary"] {{
            background:{b["surface"]} !important;
            color:{b["text"]} !important;
            border:1px solid {b["border"]} !important;
        }}
        button[kind="secondary"] p, [data-testid="stBaseButton-secondary"] p {{ color:{b["text"]} !important; }}
        button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover {{
            border-color:{b["azure"]} !important;
            background:{b["surface_alt"]} !important;
            transform:translateY(-1px);
            box-shadow:0 6px 16px rgba(20,32,46,.09);
        }}
        .stButton > button:active {{ transform:translateY(0); }}

        /* ---------- Champs ---------- */
        input, textarea, [data-baseweb="select"] > div {{
            background:{b["surface"]} !important;
            color:{b["text"]} !important;
            border:1px solid {b["border"]} !important;
            border-radius:10px !important;
            transition:box-shadow .2s ease, border-color .2s ease;
        }}
        input:focus, textarea:focus, [data-baseweb="select"] > div:focus-within {{
            border-color:{b["azure"]} !important;
            box-shadow:0 0 0 3px rgba(30,111,217,.18) !important;
        }}
        input::placeholder {{ color:{b["muted"]} !important; }}

        [data-testid="stPopoverBody"] {{
            background:{b["surface"]} !important;
            border:1px solid {b["border"]} !important;
            border-radius:12px !important;
            box-shadow:0 10px 30px rgba(20,32,46,.14);
        }}

        [data-testid="stAlert"] {{
            background:{b["surface"]} !important;
            border:1px solid {b["border"]} !important;
            border-radius:12px !important;
        }}

        hr {{ border-color:{b["border"]} !important; }}

        ::-webkit-scrollbar {{ width:8px; height:8px; }}
        ::-webkit-scrollbar-thumb {{ background:#C3CCD8; border-radius:8px; }}
        ::-webkit-scrollbar-thumb:hover {{ background:#A9B5C4; }}

        {animation_css}
        {floating_css}

        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration:.01ms !important;
                animation-iteration-count:1 !important;
                transition-duration:.01ms !important;
            }}
        }}
        </style>
        """
    )


def apply_sidebar_styles() -> None:
    """Ovale étroit étiré au maximum, aligné sur l'hexagone, icônes centrées, noms de pages dans la barre."""
    b = BRAND

    layout = _logo_layout()
    logo_height = layout["height"] if layout else 40

    # L'ovale va du bas du logo jusqu'au-dessus du pied de barre.
    pill_min_height = (
        f"calc(100vh - {SIDEBAR_PAD_TOP + logo_height + LOGO_PILL_GAP + SIDEBAR_FOOT_SPACE}px)"
    )

    page_rules = []

    for name in PAGES:
        key = NAV_KEYS[name]
        link = f".st-key-nav_ico_{key} [data-testid='stPageLink-NavLink']"
        label = name.replace('"', "")

        # Nom de la page affiché à droite de l'icône (texte seul, sans fond).
        page_rules.append(
            f"""
            {link} {{ position:relative; }}
            {link}::after {{
                content:"{label}";
                position:absolute;
                left:calc(100% + 10px);
                top:50%;
                transform:translate(-6px, -50%);
                opacity:0;
                pointer-events:none;
                white-space:nowrap;
                font-size:12.5px;
                font-weight:600;
                letter-spacing:.2px;
                color:{b["text"]};
                background:none;
                transition:opacity .2s ease, transform .3s cubic-bezier(.22,1,.36,1);
                z-index:99999;
            }}
            {link}:hover::after,
            {link}:focus-visible::after {{
                opacity:1;
                transform:translate(0, -50%);
            }}
            """
        )

        icon_file = _find_nav_icon(name)
        if icon_file is None:
            page_rules.append(f"{link} p {{display:none !important;}}")
            continue

        uri = _icon_data_uri(str(icon_file), icon_file.stat().st_mtime)
        page_rules.append(
            f"""
            {link} > * {{ display:none !important; }}
            {link}::before {{
                content:"";
                display:block;
                flex:0 0 auto;
                width:{NAV_ICON_SIZE}px;
                height:{NAV_ICON_SIZE}px;
                margin:0 auto;
                background:url('{uri}') center / contain no-repeat;
            }}
            """
        )

    render_html(
        f"""
        <style>
        /* Barre latérale : même couleur que la page, sans bordure ni ombre. */
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div:first-child {{
            background:{b["background"]} !important;
            border-right:none !important;
            box-shadow:none !important;
            width:{SIDEBAR_WIDTH}px !important;
            min-width:{SIDEBAR_WIDTH}px !important;
        }}

        /* Aucune ligne, ombre ni poignée entre la barre latérale et la page */
        section[data-testid="stSidebar"],
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div,
        [data-testid="stSidebarContent"] {{
            border:none !important;
            border-right:none !important;
            outline:none !important;
            box-shadow:none !important;
        }}
        [data-testid="stSidebar"]::before,
        [data-testid="stSidebar"]::after {{ display:none !important; }}
        [data-testid="stSidebarResizeHandle"],
        [data-testid="stSidebarResizer"],
        [data-testid="stSidebar"] [role="separator"],
        [data-testid="stSidebar"] > div:last-child:not(:first-child) {{
            display:none !important;
            width:0 !important;
            background:transparent !important;
        }}
        [data-testid="stMain"],
        [data-testid="stAppViewContainer"] > section:not([data-testid="stSidebar"]) {{
            border-left:none !important;
            box-shadow:none !important;
        }}

        [data-testid="stSidebarContent"] {{ padding:{SIDEBAR_PAD_TOP}px 0.4rem 0 !important; }}
        [data-testid="stSidebarUserContent"] {{ padding:0 !important; }}
        [data-testid="stSidebarHeader"] {{ display:none !important; }}
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stSidebarCollapsedControl"] {{ display:none !important; }}

        /* Espacement vertical contrôlé entre logo, ovale et pied de barre. */
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap:{SIDEBAR_BLOCK_GAP}px; }}

        /* Les noms de pages ne sont jamais rognés. */
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div,
        [data-testid="stSidebarContent"],
        [data-testid="stSidebarUserContent"],
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"],
        [data-testid="stSidebar"] [data-testid="stElementContainer"],
        .st-key-nav_pill {{
            overflow:visible !important;
        }}
        [data-testid="stSidebar"] {{ z-index:99999 !important; }}

        /* ---------- Ovale étroit, du bas du logo jusqu'au pied de la barre ---------- */
        [data-testid="stSidebar"] .st-key-nav_pill {{
            width:{PILL_WIDTH}px;
            margin:{LOGO_PILL_GAP - SIDEBAR_BLOCK_GAP}px 0 0 {PILL_LEFT_OFFSET}px;
            padding:{PILL_PAD_Y}px 0;
            min-height:{pill_min_height};
            background:{b["surface"]};
            border:1px solid {b["border"]};
            border-radius:999px;
            align-items:center;
            gap:{PILL_GAP}px;
            box-shadow:0 1px 2px rgba(20,32,46,.06), 0 8px 24px rgba(20,32,46,.09);
        }}

        /* Séparation : pages principales en haut, Paramètres et Aide en bas. */
        .st-key-nav_pill > div:has(.nav-spacer) {{
            flex:1 1 auto;
            display:flex !important;
            flex-direction:column;
            justify-content:flex-end;
            align-items:center;
        }}
        .st-key-nav_pill > div:has(.nav-spacer)::after {{
            content:"";
            display:block;
            width:20px;
            height:1px;
            background:{b["border"]};
            margin:0 auto 2px;
        }}

        /* ---------- Alignement et centrage des icônes dans l'ovale ---------- */
        .st-key-nav_pill > div:not(:has(.nav-spacer)),
        .st-key-nav_pill [data-testid="stElementContainer"],
        .st-key-nav_pill [class*="st-key-nav_ico_"],
        .st-key-nav_pill [data-testid="stPageLink"] {{
            width:100% !important;
            display:flex !important;
            justify-content:center !important;
            align-items:center !important;
        }}

        .st-key-nav_pill [data-testid="stPageLink-NavLink"] {{
            width:{NAV_BUTTON_SIZE}px;
            height:{NAV_BUTTON_SIZE}px;
            min-width:{NAV_BUTTON_SIZE}px;
            padding:0 !important;
            margin:0 auto !important;
            display:flex;
            align-items:center;
            justify-content:center;
            border-radius:50%;
            background:transparent !important;
            color:{b["text"]} !important;
            transition:transform .45s cubic-bezier(.34,1.56,.64,1),
                       background .2s ease, box-shadow .2s ease;
        }}
        .st-key-nav_pill [data-testid="stPageLink-NavLink"] * {{ color:{b["text"]} !important; }}

        .st-key-nav_pill [data-testid="stPageLink-NavLink"]:hover {{
            background:rgba(30,111,217,.12) !important;
            transform:scale(1.15);
            animation:brixiaBulge 1.1s ease-in-out infinite alternate;
        }}
        .st-key-nav_pill [data-testid="stPageLink-NavLink"][aria-current="page"] {{
            background:rgba(30,111,217,.16) !important;
            box-shadow:inset 0 0 0 1.5px {b["azure"]};
        }}

        @keyframes brixiaBulge {{
            0%   {{ border-radius:50% 50% 50% 50% / 50% 50% 50% 50%; }}
            33%  {{ border-radius:60% 40% 55% 45% / 48% 58% 42% 52%; }}
            66%  {{ border-radius:42% 58% 45% 55% / 58% 42% 58% 42%; }}
            100% {{ border-radius:55% 45% 58% 42% / 45% 55% 45% 55%; }}
        }}

        {"".join(page_rules)}
        </style>
        """
    )


# ============================================================
# 15. CHARGEMENT DES PAGES
# ============================================================

def load_page_entrypoints() -> dict:
    """Importe les six modules et récupère leur fonction main()."""
    entrypoints = {}

    for page_name in PAGES:
        module_name = PAGE_MODULES.get(page_name)
        if not module_name:
            raise ImportError(f"Aucun module défini pour la page : {page_name}")

        full_path = (GUI_ROOT / Path(PAGE_FILES[page_name])).resolve()
        if not full_path.is_file():
            raise FileNotFoundError(f"Page BRIXIA introuvable : {full_path}")

        try:
            module = importlib.import_module(module_name)
        except Exception as exc:
            raise ImportError(
                f"Impossible d'importer {module_name} pour la page {page_name}."
            ) from exc

        page_main = getattr(module, "main", None)
        if not callable(page_main):
            raise AttributeError(
                f"La page {page_name} ({module_name}) ne possède pas de fonction main()."
            )

        entrypoints[page_name] = page_main

    return entrypoints


# ============================================================
# 16. CONSTRUCTION DE LA NAVIGATION
# ============================================================

def build_navigation_pages() -> list:
    """Construit les six pages avec des URL uniques."""
    entrypoints = load_page_entrypoints()

    pages = [
        st.Page(
            entrypoints[name],
            title=name,
            icon=PAGE_ICONS.get(name),
            url_path=PAGE_URLS[name],
            default=(name == "Accueil"),
        )
        for name in PAGES
    ]

    register_pages(dict(zip(PAGES, pages)))
    return pages


# ============================================================
# 17. APPLICATION PRINCIPALE
# ============================================================

def main() -> None:
    """Point d'entrée principal de BRIXIA."""

    if st.session_state.get("_brixia_logged_out", False):
        initialize_theme()
        apply_theme()
        apply_application_styles()

        render_html(
            """
            <style>[data-testid="stSidebar"] { display:none !important; }</style>
            """
        )
        render_logout_screen()
        return

    initialize_app_state()
    initialize_theme()
    synchronize_theme()

    apply_theme()
    apply_application_styles()
    apply_sidebar_styles()

    pages = build_navigation_pages()
    navigation = st.navigation(pages, position="hidden")

    render_sidebar(pages)
    navigation.run()


# ============================================================
# 18. LANCEMENT
# ============================================================

if __name__ == "__main__":
    main()