"""
config.py
============================================================
BRIXIA - Configuration de l'interface
============================================================

Contient uniquement des constantes et un contrôle de cohérence.
Aucun calcul scientifique n'est réalisé ici.
============================================================
"""

from __future__ import annotations

import os
from pathlib import Path


# ============================================================
# 1. IDENTITÉ DE L'APPLICATION
# ============================================================

APP_NAME = "BRIXIA"
APP_SUBTITLE = "Performance Énergétique - Unité Sucrière"
APP_VERSION = "1.0.0"

PAGE_TITLE = "BRIXIA"
PAGE_ICON = ":material/science:"
LAYOUT = "wide"
INITIAL_SIDEBAR_STATE = "expanded"


# ============================================================
# 2. CHEMINS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# Dossier du moteur scientifique SUGAR_PROCESS_SIMULATOR.
# À ADAPTER : reprenez la valeur de votre ancien config.py.
# Une variable d'environnement permet de la surcharger sans modifier le code.
SIMULATOR_ROOT = Path(
    os.environ.get(
        "SUGAR_PROCESS_SIMULATOR_ROOT",
        BASE_DIR.parent / "SUGAR_PROCESS_SIMULATOR",
    )
)


# ============================================================
# 3. NAVIGATION
# ============================================================

PAGES = [
    "Accueil",
    "Simulation",
    "Résultats",
    "Analyse",
    "Paramètres",
    "Aide",
]

PAGE_FILES = {
    "Accueil": "gui/home_page.py",
    "Simulation": "gui/simulation_page.py",
    "Résultats": "gui/results_page.py",
    "Analyse": "gui/analysis_page.py",
    "Paramètres": "gui/settings_page.py",
    "Aide": "gui/help_page.py",
}

PAGE_ICONS = {
    "Accueil": ":material/home:",
    "Simulation": ":material/science:",
    "Résultats": ":material/monitoring:",
    "Analyse": ":material/analytics:",
    "Paramètres": ":material/settings:",
    "Aide": ":material/help_outline:",
}


# ============================================================
# 4. THÈME UNIQUE
# ============================================================
# Palette claire et neutre : fond gris clair, cartes blanches,
# un seul accent bleu profond. Les couleurs d'état (succès,
# avertissement, erreur) sont réservées aux écarts et toujours
# accompagnées d'un symbole.
# Contrastes (WCAG AA) vérifiables avec
# gui.theme_manager.validate_theme_contrast().

THEME = {
    "background": "#F4F5F7",
    "surface": "#FFFFFF",
    "surface_alt": "#E9ECEF",
    "sidebar": "#E9ECEF",
    "text": "#1F2933",
    "muted_text": "#52606D",
    "border": "#D5DAE0",
    "border_strong": "#7B8794",
    "accent": "#1F4E79",
    "accent_text": "#FFFFFF",
    "secondary": "#6B7785",
    "chart_primary": "#1F4E79",
    "chart_secondary": "#B35900",
    "success": "#1E7A3C",
    "warning": "#8A5300",
    "error": "#B42318",
    "chart_series": [
        "#1F4E79", "#B35900", "#00796B",
        "#A23B72", "#2E86C1", "#6B7785",
    ],
}

THEME = {
    # 60 % : dominante (fond clair)
    "background": "#F2F6FA",
    "surface": "#FFFFFF",
    "surface_alt": "#E4EBF3",
    "border": "#D3DDE8",

    # 30 % : secondaire (bleu nuit)
    "secondary": "#12365C",
    "sidebar": "#12365C",
    "sidebar_alt": "#1C4670",
    "sidebar_text": "#F2F6FA",
    "sidebar_muted": "#B8C7D6",

    # 10 % : accent (turquoise)
    "accent": "#0C9AAD",
    "accent_text": "#14212E",

    # Couleurs fonctionnelles (hors règle)
    "text": "#14212E",
    "muted_text": "#4A5B6C",
    "border_strong": "#6F8399",
    "success": "#1E7A3C",
    "warning": "#8A5300",
    "error": "#B42318",

    # Graphiques
    "chart_primary": "#0C9AAD",
    "chart_secondary": "#12365C",
    "chart_series": [
        "#0C9AAD", "#12365C", "#6B7785",
        "#B35900", "#A23B72", "#2E86C1",
    ],
}

REQUIRED_THEME_COLORS = (
    "background", "surface", "surface_alt", "border", "secondary",
    "sidebar", "sidebar_alt", "sidebar_text", "sidebar_muted",
    "accent", "accent_text", "text", "muted_text", "border_strong",
    "success", "warning", "error", "chart_primary", "chart_secondary",
)
THEMES = {
    "Brixia": {
        "description": "Thème unique, clair et sobre.",
        "mode": "light",
        "colors": THEME,
    }
}

DEFAULT_THEME = "Brixia"


# ============================================================
# 5. DÉVELOPPEURS
# ============================================================
# Les liens vides ne sont pas affichés. LinkedIn doit commencer
# par « https:// ».

DEVELOPERS = [
    {
        "name": "Développeur 1",
        "role": "Développeur BRIXIA",
        "linkedin": "",
        "email": "",
    },
    {
        "name": "Développeur 2",
        "role": "Développeur BRIXIA",
        "linkedin": "",
        "email": "",
    },
]


# ============================================================
# 6. PARAMÈTRES PAR DÉFAUT DE SESSION
# ============================================================

DEFAULT_UNIT_SYSTEM = "Système international"
LANGUAGE_DEFAULT = "Français"

NUMERIC_SETTINGS = {"decimals": 2}
DISPLAY_SETTINGS = {"animations": False}
SOLVER_SETTINGS = {}
EXPORT_SETTINGS = {}
MODEL_ASSUMPTIONS = {}
PROCESS_DEFAULTS = {}

# Références bibliographiques affichées dans l'onglet Documentation
# de la page Aide. À renseigner avec vos sources vérifiées.
MODEL_REFERENCES: list[str] = []


# ============================================================
# 7. CONTRÔLE DE COHÉRENCE
# ============================================================

REQUIRED_PAGES = [
    "Accueil", "Simulation", "Résultats", "Analyse", "Paramètres", "Aide",
]

REQUIRED_THEME_COLORS = (
    "background", "surface", "surface_alt", "sidebar", "text", "muted_text",
    "border", "border_strong", "accent", "accent_text", "secondary",
    "chart_primary", "chart_secondary", "success", "warning", "error",
)


def _validate_configuration() -> None:
    """Vérifie les pages et le thème unique au chargement."""
    errors: list[str] = []

    if list(PAGES) != REQUIRED_PAGES:
        errors.append("PAGES doit contenir les six pages officielles, dans l'ordre.")

    if set(PAGE_FILES) != set(REQUIRED_PAGES):
        errors.append("PAGE_FILES doit définir les six pages officielles.")

    if not isinstance(THEMES, dict) or len(THEMES) != 1:
        errors.append("BRIXIA doit disposer d'un seul thème.")

    if DEFAULT_THEME not in THEMES:
        errors.append(f"Thème par défaut introuvable : {DEFAULT_THEME}")

    for theme_name, theme_data in THEMES.items():
        colors = theme_data.get("colors") if isinstance(theme_data, dict) else None

        if not isinstance(colors, dict) or not colors:
            errors.append(f"Le thème {theme_name} ne contient pas de couleurs.")
            continue

        for color_name in REQUIRED_THEME_COLORS:
            if color_name not in colors:
                errors.append(f"{theme_name} : couleur « {color_name} » manquante.")

    if errors:
        raise ValueError("Configuration BRIXIA invalide :\n- " + "\n- ".join(errors))


_validate_configuration()