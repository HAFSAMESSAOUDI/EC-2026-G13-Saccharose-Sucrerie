"""
gui/theme_manager.py
============================================================
BRIXIA - Thème unique
============================================================
Une seule palette claire, neutre et sobre.
- Fond gris clair, cartes blanches.
- Un accent bleu profond.
- Couleurs d'état (succès, avertissement, erreur) réservées
  aux écarts et toujours accompagnées d'un symbole.

La palette est définie dans config.py (THEME). Les API
historiques sont conservées pour les autres modules.
============================================================
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

import streamlit as st


# ============================================================
# 1. CHARGEMENT DE LA CONFIGURATION
# ============================================================

GUI_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = GUI_ROOT / "config.py"

if not CONFIG_PATH.is_file():
    raise FileNotFoundError(f"Configuration BRIXIA introuvable : {CONFIG_PATH}")

CONFIG_MODULE_NAME = "_brixia_theme_config"

if CONFIG_MODULE_NAME in sys.modules:
    gui_config = sys.modules[CONFIG_MODULE_NAME]
else:
    spec = importlib.util.spec_from_file_location(CONFIG_MODULE_NAME, CONFIG_PATH)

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
# 2. PALETTE
# ============================================================

THEME_NAME = "Brixia"
DEFAULT_THEME = THEME_NAME

HEX_COLOR_PATTERN = re.compile(r"^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")
FALLBACK_COLORS = {
    "background": "#F2F6FA",
    "surface": "#FFFFFF",
    "surface_alt": "#E4EBF3",
    "border": "#D3DDE8",
    "secondary": "#12365C",
    "sidebar": "#12365C",
    "sidebar_alt": "#1C4670",
    "sidebar_text": "#F2F6FA",
    "sidebar_muted": "#B8C7D6",
    "accent": "#0C9AAD",
    "accent_text": "#14212E",
    "text": "#14212E",
    "muted_text": "#4A5B6C",
    "border_strong": "#6F8399",
    "success": "#1E7A3C",
    "warning": "#8A5300",
    "error": "#B42318",
    "chart_primary": "#0C9AAD",
    "chart_secondary": "#12365C",
}

FALLBACK_SERIES = ["#0C9AAD", "#12365C", "#6B7785", "#B35900", "#A23B72", "#2E86C1"]
# Compatibilité : certains modules lisent encore THEMES.
THEMES = {THEME_NAME: getattr(gui_config, "THEME", {})}

# Seuils WCAG AA : texte normal, composants d'interface.
MIN_TEXT_CONTRAST = 4.5
MIN_UI_CONTRAST = 3.0


def is_valid_hex_color(value: Any) -> bool:
    """Vérifie qu'une couleur est au format hexadécimal."""
    return isinstance(value, str) and bool(HEX_COLOR_PATTERN.fullmatch(value.strip()))


def _normalize_hex_color(value: str) -> str:
    value = value.strip()
    if len(value) == 4:
        return "#" + "".join(ch * 2 for ch in value[1:])
    return value.upper()


def _get_complete_colors() -> dict:
    """Palette complète et normalisée (config.py, sinon valeurs de secours)."""
    raw = getattr(gui_config, "THEME", {})
    raw = raw if isinstance(raw, dict) else {}

    colors = {}
    for name, fallback in FALLBACK_COLORS.items():
        candidate = raw.get(name)
        colors[name] = _normalize_hex_color(candidate if is_valid_hex_color(candidate) else fallback)

    series = raw.get("chart_series")
    if (
        isinstance(series, (list, tuple))
        and series
        and all(is_valid_hex_color(c) for c in series)
    ):
        colors["chart_series"] = [_normalize_hex_color(c) for c in series]
    else:
        colors["chart_series"] = list(FALLBACK_SERIES)

    return colors


# ============================================================
# 3. API HISTORIQUE (thème unique)
# ============================================================

def get_available_themes() -> list[str]:
    return [THEME_NAME]


def get_theme_count() -> int:
    return 1


def validate_theme(theme_name: Any) -> bool:
    return theme_name == THEME_NAME


def initialize_theme() -> str:
    return THEME_NAME


def get_current_theme() -> str:
    return THEME_NAME


def set_theme(theme_name: str) -> bool:
    """Conservée pour compatibilité : il n'existe qu'un seul thème."""
    return validate_theme(theme_name)


def reset_theme() -> str:
    return THEME_NAME


def is_dark_theme(theme_name: str | None = None) -> bool:
    return False


def get_theme(theme_name: str | None = None) -> dict:
    """Définition complète du thème (clé 'colors' normalisée)."""
    return {"name": THEME_NAME, "mode": "light", "colors": _get_complete_colors()}


def get_current_theme_colors() -> dict:
    """Couleurs du thème."""
    return _get_complete_colors()


# ============================================================
# 4. CONTRASTE
# ============================================================

def _relative_luminance(color: str) -> float:
    color = _normalize_hex_color(color)
    channels = []
    for index in (1, 3, 5):
        channel = int(color[index:index + 2], 16) / 255
        channels.append(
            channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        )
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(color_a: str, color_b: str) -> float:
    """Rapport de contraste WCAG entre deux couleurs hexadécimales."""
    lum_a, lum_b = _relative_luminance(color_a), _relative_luminance(color_b)
    return (max(lum_a, lum_b) + 0.05) / (min(lum_a, lum_b) + 0.05)


def validate_theme_contrast() -> list[str]:
    """Liste les contrastes insuffisants de la palette (vide si conforme)."""
    c = _get_complete_colors()
    checks = [
        ("text", "background", MIN_TEXT_CONTRAST),
        ("text", "surface", MIN_TEXT_CONTRAST),
        ("muted_text", "background", MIN_TEXT_CONTRAST),
        ("muted_text", "surface", MIN_TEXT_CONTRAST),
        ("secondary", "background", MIN_TEXT_CONTRAST),
        ("accent_text", "accent", MIN_TEXT_CONTRAST),
        ("sidebar_text", "sidebar", MIN_TEXT_CONTRAST),
        ("sidebar_muted", "sidebar", MIN_TEXT_CONTRAST),
        ("sidebar_text", "sidebar_alt", MIN_TEXT_CONTRAST),
        ("accent", "background", MIN_UI_CONTRAST),
        ("accent", "sidebar", MIN_UI_CONTRAST),
        ("success", "surface", MIN_TEXT_CONTRAST),
        ("warning", "surface", MIN_TEXT_CONTRAST),
        ("error", "surface", MIN_TEXT_CONTRAST),
        ("border_strong", "surface", MIN_UI_CONTRAST),
    ]
    problems = []
    for foreground, background, minimum in checks:
        ratio = contrast_ratio(c[foreground], c[background])
        if ratio < minimum:
            problems.append(f"{foreground}/{background} = {ratio:.1f} (minimum {minimum})")

    for series_color in c["chart_series"]:
        ratio = contrast_ratio(series_color, c["surface"])
        if ratio < MIN_UI_CONTRAST:
            problems.append(f"série {series_color}/surface = {ratio:.1f} (minimum {MIN_UI_CONTRAST})")

    return problems


def validate_configuration() -> bool:
    """Lève une exception si la palette présente un contraste insuffisant."""
    problems = validate_theme_contrast()
    if problems:
        raise ValueError("Palette BRIXIA non conforme :\n- " + "\n- ".join(problems))
    return True


# ============================================================
# 5. GRAPHIQUES
# ============================================================

def get_plotly_layout(theme_name: str | None = None) -> dict:
    """Mise en forme Plotly alignée sur la palette (fond plat, grille discrète)."""
    c = _get_complete_colors()

    return {
        "paper_bgcolor": c["surface"],
        "plot_bgcolor": c["surface"],
        "font": {"color": c["muted_text"]},
        "colorway": c["chart_series"],
        "title": {"font": {"color": c["text"]}},
        "xaxis": {"gridcolor": c["border"], "linecolor": c["border_strong"], "zeroline": False},
        "yaxis": {"gridcolor": c["border"], "linecolor": c["border_strong"], "zeroline": False},
    }


# ============================================================
# 6. CSS
# ============================================================

def generate_theme_css(theme_name: str | None = None) -> str:
    """CSS : répartition 60 % fond, 30 % bleu nuit, 10 % accent."""
    c = _get_complete_colors()

    return f"""
<style>
/* 60 % : dominante */
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stHeader"] {{
    background: {c['background']} !important;
    color: {c['text']};
}}

[data-testid="stMainBlockContainer"] {{
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}}

h1, h2, h3, h4, h5, h6 {{
    color: {c['secondary']} !important;
    font-weight: 650 !important;
}}

[data-testid="stCaptionContainer"], small {{
    color: {c['muted_text']} !important;
}}

/* 30 % : barre latérale */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div:first-child {{
    background: {c['sidebar']} !important;
}}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
    color: {c['sidebar_text']} !important;
}}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
    color: {c['sidebar_muted']} !important;
}}

[data-testid="stSidebar"] hr {{ border-color: {c['sidebar_alt']} !important; }}

[data-testid="stPageLink-NavLink"] {{
    border-left: 3px solid transparent;
    border-radius: 6px;
}}
[data-testid="stPageLink-NavLink"],
[data-testid="stPageLink-NavLink"] * {{
    color: {c['sidebar_text']} !important;
}}
[data-testid="stPageLink-NavLink"]:hover {{
    background: {c['sidebar_alt']} !important;
}}
[data-testid="stPageLink-NavLink"][aria-current="page"] {{
    background: {c['sidebar_alt']} !important;
    border-left-color: {c['accent']};
    font-weight: 650;
}}

/* Cartes : blanc, filet d'accent en haut des indicateurs */
[data-testid="stMetric"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"] {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 8px;
}}

[data-testid="stMetric"] {{
    border-top: 3px solid {c['accent']};
    padding: 14px 16px;
}}
[data-testid="stMetricLabel"] {{ color: {c['muted_text']} !important; }}
[data-testid="stMetricValue"] {{ color: {c['secondary']} !important; }}

input, textarea, [data-baseweb="select"] > div {{
    background: {c['surface']} !important;
    color: {c['text']} !important;
    border-color: {c['border_strong']} !important;
}}

/* 10 % : accent */
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {{
    background: {c['accent']} !important;
    color: {c['accent_text']} !important;
    border: 1px solid {c['accent']} !important;
    border-radius: 6px !important;
    font-weight: 650 !important;
}}

[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-secondaryFormSubmit"],
.stDownloadButton > button {{
    background: {c['surface']} !important;
    color: {c['secondary']} !important;
    border: 1px solid {c['border_strong']} !important;
    border-radius: 6px !important;
}}
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
.stDownloadButton > button:hover {{
    border-color: {c['accent']} !important;
}}

button[role="tab"][aria-selected="true"] {{ color: {c['secondary']} !important; font-weight: 650; }}
[data-baseweb="tab-highlight"] {{ background-color: {c['accent']} !important; }}

.stProgress > div > div > div > div,
[data-testid="stProgress"] [role="progressbar"] > div {{
    background: {c['accent']} !important;
}}

:focus-visible {{
    outline: 2px solid {c['accent']} !important;
    outline-offset: 2px;
}}

hr {{ border-color: {c['border']} !important; }}
</style>
"""

def apply_theme(theme_name: str | None = None) -> None:
    """
    Injecte le CSS dans l'application Streamlit.

    À appeler en tout début d'app.py, avant la navigation :
    les pages qui ajoutent leur propre CSS le font ensuite.
    """
    st.markdown(generate_theme_css(), unsafe_allow_html=True)