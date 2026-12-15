"""
gui/input_forms.py
============================================================
BRIXIA - Process Input Forms

Formulaires de saisie des paramètres du procédé sucrier.

Présentation :
    1. Jus d'alimentation.
    2. Batterie d'évaporation.
    3. Cristallisation sous vide.
    4. Validation des paramètres.
    5. Construction de BaseCaseInputs.

Tous les textes passent par utils.i18n.t().
Les paramètres sont transmis au simulateur scientifique.
Aucun calcul de procédé n'est réalisé dans ce module.
============================================================
"""

from __future__ import annotations

import math
from html import escape
from typing import Any

import streamlit as st

from core.simulator_connector import (
    get_default_inputs,
    get_input_class,
)
from gui.theme_manager import get_current_theme_colors
from utils.i18n import current_language_code, t
from utils.validators import validate_base_inputs


# ============================================================
# 0. STYLE
# ============================================================

FORM_GAP_REM = 1.1
PROCESS_CARD_HEIGHT_PX = 330
SUBMIT_MIN_HEIGHT_PX = 54


def _colors() -> dict[str, Any]:
    """Couleurs du thème actif."""
    return get_current_theme_colors()


def _render_html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _card_header(title: str, description: str) -> None:
    """En-tête de carte."""
    c = _colors()
    _render_html(
        f"""
        <div>
            <div style="font-size:17px;font-weight:700;color:{c['secondary']};">
                {escape(title)}
            </div>
            <div style="font-size:13.5px;color:{c['muted_text']};margin-top:4px;">
                {escape(description)}
            </div>
        </div>
        """
    )


def _group_label(text: str) -> None:
    """Libellé d'un groupe de champs."""
    c = _colors()
    _render_html(
        f'<div style="font-size:12px;font-weight:700;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{c["muted_text"]};margin-top:2px;">'
        f"{escape(text)}</div>"
    )


def _apply_form_layout() -> None:
    """Applique les espacements du formulaire."""
    _render_html(
        f"""
        <style>
          .st-key-input_form_root [data-testid="stVerticalBlock"] {{
              gap:{FORM_GAP_REM}rem;
          }}
          .st-key-input_form_root [data-testid="stForm"] {{
              border:none !important;
              padding:0 !important;
              background:transparent !important;
          }}
          .st-key-input_form_root
          [data-testid="stVerticalBlockBorderWrapper"] {{
              padding:0;
          }}
          .st-key-input_form_root
          [data-testid="stVerticalBlockBorderWrapper"] > div {{
              padding:1rem 1.2rem;
          }}
          .st-key-input_form_root
          [data-testid="stFormSubmitButton"] button {{
              min-height:{SUBMIT_MIN_HEIGHT_PX}px !important;
          }}
        </style>
        """
    )


def _number(value: float, decimals: int = 2) -> str:
    """Formate un nombre selon la langue active (fr : 2,50 ; en : 2.50)."""
    text = f"{value:.{decimals}f}"

    if current_language_code() == "fr":
        return text.replace(".", ",")

    return text


def _param(key: str) -> str:
    """Nom lisible (traduit) d'un paramètre du procédé."""
    return t(f"input.param.{key}")


# ============================================================
# 1. LIMITES DE SAISIE
# ============================================================

LIMITS = {
    "feed_flow_kg_h": {"min": 1.0, "max": 1_000_000.0, "step": 100.0},
    "feed_temperature_C": {"min": -273.14, "max": 200.0, "step": 1.0},
    "fraction_percent": {"min": 0.0, "max": 100.0, "step": 0.5},
    "number_of_effects": {"min": 1, "max": 20, "step": 1},
    "target_soluble_solids_percent": {"min": 1.0, "max": 100.0, "step": 1.0},
    "steam_pressure_MPa_abs": {"min": 0.001, "max": 10.0, "step": 0.01},
    "last_effect_pressure_MPa_abs": {"min": 0.001, "max": 5.0, "step": 0.001},
    "crystallization_temperature_C": {"min": -273.14, "max": 200.0, "step": 1.0},
    "crystallization_pressure_MPa_abs": {"min": 0.001, "max": 5.0, "step": 0.001},
    "seed_crystals_kg_h": {"min": 0.0, "max": 100_000.0, "step": 10.0},
    "crystallizer_evaporated_water_kg_h": {"min": 0.0, "max": 1_000_000.0, "step": 10.0},
}

COMPOSITION_KEYS = [
    "water_fraction",
    "sucrose_fraction",
    "reducing_sugars_fraction",
    "soluble_non_sugars_fraction",
    "insoluble_solids_fraction",
]

COMPOSITION_TOLERANCE = 1e-9

INPUT_STATE_KEYS = [
    "feed_flow_kg_h",
    "feed_temperature_C",
    "water_percent",
    "sucrose_percent",
    "reducing_sugars_percent",
    "soluble_non_sugars_percent",
    "insoluble_solids_percent",
    "number_of_effects",
    "target_soluble_solids_percent",
    "steam_pressure_MPa_abs",
    "last_effect_pressure_MPa_abs",
    "crystallization_temperature_C",
    "crystallization_pressure_MPa_abs",
    "seed_crystals_kg_h",
    "crystallizer_evaporated_water_kg_h",
]


# ============================================================
# 2. VALEURS PAR DÉFAUT
# ============================================================

def _get_initial_values() -> dict[str, Any]:
    """
    Construit les valeurs initiales à partir du moteur.

    Les fractions massiques sont converties en pourcentages
    uniquement pour leur affichage dans l'interface.
    """
    defaults = get_default_inputs()

    return {
        "feed_flow_kg_h": defaults.feed_flow_kg_h,
        "feed_temperature_C": defaults.feed_temperature_C,
        "water_percent": defaults.water_fraction * 100.0,
        "sucrose_percent": defaults.sucrose_fraction * 100.0,
        "reducing_sugars_percent": defaults.reducing_sugars_fraction * 100.0,
        "soluble_non_sugars_percent": defaults.soluble_non_sugars_fraction * 100.0,
        "insoluble_solids_percent": defaults.insoluble_solids_fraction * 100.0,
        "number_of_effects": defaults.number_of_effects,
        "target_soluble_solids_percent": defaults.target_soluble_solids_fraction * 100.0,
        "steam_pressure_MPa_abs": defaults.steam_pressure_MPa_abs,
        "last_effect_pressure_MPa_abs": defaults.last_effect_pressure_MPa_abs,
        "crystallization_temperature_C": defaults.crystallization_temperature_C,
        "crystallization_pressure_MPa_abs": defaults.crystallization_pressure_MPa_abs,
        "seed_crystals_kg_h": defaults.seed_crystals_kg_h,
        "crystallizer_evaporated_water_kg_h": defaults.crystallizer_evaporated_water_kg_h,
    }


def initialize_input_state() -> None:
    """Initialise les champs sans écraser les valeurs existantes."""
    initial_values = _get_initial_values()

    for key, value in initial_values.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_input_state() -> None:
    """Réinitialise les paramètres du procédé."""
    reset_values = _get_initial_values()

    for key, value in reset_values.items():
        st.session_state[key] = value


# ============================================================
# 3. FORMULAIRE D'ALIMENTATION
# ============================================================

def _composition_total_tile(total_percent: float) -> None:
    """Affiche la somme des fractions massiques."""
    c = _colors()

    balanced = math.isclose(
        total_percent,
        100.0,
        rel_tol=0.0,
        abs_tol=COMPOSITION_TOLERANCE * 100.0,
    )

    color = c["success"] if balanced else c["warning"]

    if balanced:
        hint = t("input.composition.balanced")
    else:
        hint = t(
            "input.composition.unbalanced",
            difference=_number(total_percent - 100.0),
        )

    _render_html(
        f"""
        <div style="margin-top:26px;padding:7px 12px;
                    border:1px solid {c['border']};
                    border-radius:10px;background:{c['surface_alt']};">
            <div style="display:flex;align-items:center;gap:8px;">
                <span aria-hidden="true" style="width:9px;height:9px;border-radius:50%;
                             background:{color};
                             display:inline-block;flex:0 0 auto;">
                </span>
                <span style="font-size:15px;font-weight:700;color:{c['text']};">
                    {escape(t("input.composition.total"))} :
                    {escape(_number(total_percent))} %
                </span>
            </div>
            <div style="font-size:12px;color:{c['muted_text']};margin-top:2px;">
                {escape(hint)}
            </div>
        </div>
        """
    )


def render_feed_form() -> None:
    """Affiche les paramètres du jus d'alimentation."""
    with st.container(border=True):
        _card_header(t("input.feed.title"), t("input.feed.description"))

        col1, col2 = st.columns(2, gap="small")

        with col1:
            st.number_input(
                t("input.feed.flow"),
                min_value=LIMITS["feed_flow_kg_h"]["min"],
                max_value=LIMITS["feed_flow_kg_h"]["max"],
                step=LIMITS["feed_flow_kg_h"]["step"],
                key="feed_flow_kg_h",
                format="%.2f",
            )

        with col2:
            st.number_input(
                t("input.feed.temperature"),
                min_value=LIMITS["feed_temperature_C"]["min"],
                max_value=LIMITS["feed_temperature_C"]["max"],
                step=LIMITS["feed_temperature_C"]["step"],
                key="feed_temperature_C",
                format="%.2f",
            )

        _group_label(t("input.feed.composition"))

        row1 = st.columns(3, gap="small")

        with row1[0]:
            st.number_input(
                t("input.feed.water"),
                min_value=0.0, max_value=100.0, step=1.0,
                key="water_percent", format="%.2f",
            )

        with row1[1]:
            st.number_input(
                t("input.feed.sucrose"),
                min_value=0.0, max_value=100.0, step=1.0,
                key="sucrose_percent", format="%.2f",
            )

        with row1[2]:
            st.number_input(
                t("input.feed.reducing_sugars"),
                min_value=0.0, max_value=100.0, step=0.5,
                key="reducing_sugars_percent", format="%.2f",
            )

        row2 = st.columns(3, gap="small")

        with row2[0]:
            st.number_input(
                t("input.feed.soluble_non_sugars"),
                min_value=0.0, max_value=100.0, step=0.5,
                key="soluble_non_sugars_percent", format="%.2f",
            )

        with row2[1]:
            st.number_input(
                t("input.feed.insoluble_solids"),
                min_value=0.0, max_value=100.0, step=0.5,
                key="insoluble_solids_percent", format="%.2f",
            )

        with row2[2]:
            total_percent = sum(
                float(st.session_state[key])
                for key in (
                    "water_percent",
                    "sucrose_percent",
                    "reducing_sugars_percent",
                    "soluble_non_sugars_percent",
                    "insoluble_solids_percent",
                )
            )
            _composition_total_tile(total_percent)


# ============================================================
# 4. FORMULAIRE D'ÉVAPORATION
# ============================================================

def render_evaporator_form() -> None:
    """Affiche les paramètres de la batterie d'évaporation."""
    with st.container(border=True, height=PROCESS_CARD_HEIGHT_PX):
        _card_header(t("input.evaporator.title"), t("input.evaporator.description"))

        col1, col2 = st.columns(2, gap="small")

        with col1:
            st.number_input(
                t("input.evaporator.number_of_effects"),
                min_value=LIMITS["number_of_effects"]["min"],
                max_value=LIMITS["number_of_effects"]["max"],
                step=1,
                key="number_of_effects",
                format="%d",
            )

            st.number_input(
                t("input.evaporator.steam_pressure"),
                min_value=LIMITS["steam_pressure_MPa_abs"]["min"],
                max_value=LIMITS["steam_pressure_MPa_abs"]["max"],
                step=LIMITS["steam_pressure_MPa_abs"]["step"],
                key="steam_pressure_MPa_abs",
                format="%.3f",
            )

        with col2:
            st.number_input(
                t("input.evaporator.target_solids"),
                min_value=LIMITS["target_soluble_solids_percent"]["min"],
                max_value=LIMITS["target_soluble_solids_percent"]["max"],
                step=1.0,
                key="target_soluble_solids_percent",
                format="%.2f",
            )

            st.number_input(
                t("input.evaporator.last_effect_pressure"),
                min_value=LIMITS["last_effect_pressure_MPa_abs"]["min"],
                max_value=LIMITS["last_effect_pressure_MPa_abs"]["max"],
                step=LIMITS["last_effect_pressure_MPa_abs"]["step"],
                key="last_effect_pressure_MPa_abs",
                format="%.3f",
            )


# ============================================================
# 5. FORMULAIRE DE CRISTALLISATION
# ============================================================

def render_crystallizer_form() -> None:
    """Affiche les paramètres du cristalliseur sous vide."""
    with st.container(border=True, height=PROCESS_CARD_HEIGHT_PX):
        _card_header(t("input.crystallizer.title"), t("input.crystallizer.description"))

        col1, col2 = st.columns(2, gap="small")

        with col1:
            st.number_input(
                t("input.crystallizer.temperature"),
                min_value=LIMITS["crystallization_temperature_C"]["min"],
                max_value=LIMITS["crystallization_temperature_C"]["max"],
                step=LIMITS["crystallization_temperature_C"]["step"],
                key="crystallization_temperature_C",
                format="%.2f",
            )

            st.number_input(
                t("input.crystallizer.seed_flow"),
                min_value=LIMITS["seed_crystals_kg_h"]["min"],
                max_value=LIMITS["seed_crystals_kg_h"]["max"],
                step=LIMITS["seed_crystals_kg_h"]["step"],
                key="seed_crystals_kg_h",
                format="%.2f",
            )

        with col2:
            st.number_input(
                t("input.crystallizer.pressure"),
                min_value=LIMITS["crystallization_pressure_MPa_abs"]["min"],
                max_value=LIMITS["crystallization_pressure_MPa_abs"]["max"],
                step=LIMITS["crystallization_pressure_MPa_abs"]["step"],
                key="crystallization_pressure_MPa_abs",
                format="%.3f",
            )

            st.number_input(
                t("input.crystallizer.evaporated_water"),
                min_value=LIMITS["crystallizer_evaporated_water_kg_h"]["min"],
                max_value=LIMITS["crystallizer_evaporated_water_kg_h"]["max"],
                step=LIMITS["crystallizer_evaporated_water_kg_h"]["step"],
                key="crystallizer_evaporated_water_kg_h",
                format="%.2f",
            )


# ============================================================
# 6. COLLECTE ET CONVERSION DES VALEURS
# ============================================================

def collect_input_values() -> dict[str, Any]:
    """
    Récupère les valeurs du formulaire.

    Les pourcentages sont convertis en fractions massiques.
    Le nombre d'effets reste un flottant jusqu'à validation.
    """
    return {
        "feed_flow_kg_h": float(st.session_state["feed_flow_kg_h"]),
        "feed_temperature_C": float(st.session_state["feed_temperature_C"]),
        "water_fraction": float(st.session_state["water_percent"]) / 100.0,
        "sucrose_fraction": float(st.session_state["sucrose_percent"]) / 100.0,
        "reducing_sugars_fraction": (
            float(st.session_state["reducing_sugars_percent"]) / 100.0
        ),
        "soluble_non_sugars_fraction": (
            float(st.session_state["soluble_non_sugars_percent"]) / 100.0
        ),
        "insoluble_solids_fraction": (
            float(st.session_state["insoluble_solids_percent"]) / 100.0
        ),
        "number_of_effects": float(st.session_state["number_of_effects"]),
        "target_soluble_solids_fraction": (
            float(st.session_state["target_soluble_solids_percent"]) / 100.0
        ),
        "steam_pressure_MPa_abs": float(st.session_state["steam_pressure_MPa_abs"]),
        "last_effect_pressure_MPa_abs": float(
            st.session_state["last_effect_pressure_MPa_abs"]
        ),
        "crystallization_temperature_C": float(
            st.session_state["crystallization_temperature_C"]
        ),
        "crystallization_pressure_MPa_abs": float(
            st.session_state["crystallization_pressure_MPa_abs"]
        ),
        "seed_crystals_kg_h": float(st.session_state["seed_crystals_kg_h"]),
        "crystallizer_evaporated_water_kg_h": float(
            st.session_state["crystallizer_evaporated_water_kg_h"]
        ),
    }


# ============================================================
# 7. VALIDATION DES VALEURS
# ============================================================

def _validate_collected_values(parameters: dict[str, Any]) -> list[str]:
    """
    Effectue les contrôles élémentaires avant construction
    de BaseCaseInputs.

    La validation métier complète reste assurée par
    validate_base_inputs().
    """
    errors: list[str] = []

    # --------------------------------------------------------
    # Valeurs numériques finies
    # --------------------------------------------------------

    for key, value in parameters.items():
        if isinstance(value, bool):
            errors.append(t("input.validation.boolean", parameter=_param(key)))
            continue

        if not isinstance(value, (int, float)):
            errors.append(t("input.validation.numeric", parameter=_param(key)))
            continue

        if not math.isfinite(float(value)):
            errors.append(t("input.validation.finite", parameter=_param(key)))

    if errors:
        return errors

    # --------------------------------------------------------
    # Composition massique
    # --------------------------------------------------------

    for key in COMPOSITION_KEYS:
        value = parameters[key]

        if not 0.0 <= value <= 1.0:
            errors.append(t("input.validation.fraction_range", parameter=_param(key)))

    composition_total = sum(parameters[key] for key in COMPOSITION_KEYS)

    if not math.isclose(
        composition_total,
        1.0,
        rel_tol=0.0,
        abs_tol=COMPOSITION_TOLERANCE,
    ):
        errors.append(
            t(
                "input.validation.composition_sum",
                total=_number(composition_total, 8),
                percent=_number(composition_total * 100, 4),
            )
        )

    # --------------------------------------------------------
    # Nombre d'effets
    # --------------------------------------------------------

    number_of_effects = parameters["number_of_effects"]

    if not number_of_effects.is_integer():
        errors.append(t("input.validation.effects_integer"))

    elif not (
        LIMITS["number_of_effects"]["min"]
        <= number_of_effects
        <= LIMITS["number_of_effects"]["max"]
    ):
        errors.append(
            t(
                "input.validation.effects_range",
                minimum=LIMITS["number_of_effects"]["min"],
                maximum=LIMITS["number_of_effects"]["max"],
            )
        )

    # --------------------------------------------------------
    # Paramètres strictement positifs
    # --------------------------------------------------------

    positive_parameters = [
        "feed_flow_kg_h",
        "target_soluble_solids_fraction",
        "steam_pressure_MPa_abs",
        "last_effect_pressure_MPa_abs",
        "crystallization_pressure_MPa_abs",
    ]

    for key in positive_parameters:
        if parameters[key] <= 0.0:
            errors.append(t("input.validation.positive", parameter=_param(key)))

    # --------------------------------------------------------
    # Paramètres non négatifs
    # --------------------------------------------------------

    nonnegative_parameters = [
        "seed_crystals_kg_h",
        "crystallizer_evaporated_water_kg_h",
    ]

    for key in nonnegative_parameters:
        if parameters[key] < 0.0:
            errors.append(t("input.validation.nonnegative", parameter=_param(key)))

    # --------------------------------------------------------
    # Températures
    # --------------------------------------------------------

    temperature_parameters = [
        "feed_temperature_C",
        "crystallization_temperature_C",
    ]

    for key in temperature_parameters:
        if parameters[key] <= -273.15:
            errors.append(t("input.validation.absolute_zero", parameter=_param(key)))

    # --------------------------------------------------------
    # Cohérence des pressions
    # --------------------------------------------------------

    if (
        parameters["last_effect_pressure_MPa_abs"]
        >= parameters["steam_pressure_MPa_abs"]
    ):
        errors.append(t("input.validation.pressure_order"))

    return errors


# ============================================================
# 8. CONSTRUCTION DE BASECASEINPUTS
# ============================================================

def build_input_object():
    """
    Construit un objet BaseCaseInputs après validation.

    Retourne :
        (inputs, errors)

    Si les paramètres sont invalides :
        inputs = None
    """
    try:
        parameters = collect_input_values()

    except (KeyError, TypeError, ValueError, OverflowError):
        return None, [t("input.validation.collection_error")]

    errors = _validate_collected_values(parameters)

    if errors:
        return None, errors

    # Conversion en entier après validation.
    parameters["number_of_effects"] = int(parameters["number_of_effects"])

    try:
        input_class = get_input_class()
        inputs = input_class(**parameters)

        validation_errors = validate_base_inputs(inputs)

        if validation_errors:
            return None, [str(error) for error in validation_errors]

        return inputs, []

    except (TypeError, ValueError):
        return None, [t("input.validation.construction_error")]

    except Exception:
        return None, [t("input.validation.unexpected_error")]


# ============================================================
# 9. FORMULAIRE COMPLET
# ============================================================

def render_input_form() -> tuple[Any | None, list[str], bool]:
    """
    Affiche tous les formulaires.

    Retourne :
        inputs : BaseCaseInputs ou None
        errors : liste des erreurs
        submitted : indique si l'utilisateur a validé les paramètres
    """
    initialize_input_state()
    _apply_form_layout()

    with st.container(key="input_form_root"):
        st.caption(t("input.form.instruction"))

        with st.form("sugar_process_input_form"):
            render_feed_form()

            col_evaporator, col_crystallizer = st.columns(2, gap="small")

            with col_evaporator:
                render_evaporator_form()

            with col_crystallizer:
                render_crystallizer_form()

            col1, col2 = st.columns(2, gap="small")

            with col1:
                submitted = st.form_submit_button(
                    t("input.form.submit"),
                    icon=":material/play_arrow:",
                    type="primary",
                    use_container_width=True,
                )

            with col2:
                reset = st.form_submit_button(
                    t("input.form.reset"),
                    icon=":material/restart_alt:",
                    use_container_width=True,
                    on_click=reset_input_state,
                )

    # Le callback de réinitialisation est exécuté
    # avant le nouveau rendu de la page.
    if reset:
        return None, [], False

    if not submitted:
        return None, [], False

    inputs, errors = build_input_object()

    return inputs, errors, True