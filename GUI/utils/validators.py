
"""
utils/validators.py
============================================================
SUGAR PROCESS GUI

Validation des paramètres saisis par l'utilisateur.

Ce module vérifie :
- Les débits massiques.
- Les températures.
- Les pressions absolues.
- Les fractions massiques.
- Le nombre d'effets.
- Les paramètres de cristallisation.

Les règles sont cohérentes avec BaseCaseInputs du simulateur.
============================================================
"""

from __future__ import annotations

import math
from typing import Any


ABSOLUTE_ZERO_C = -273.15
MAX_NUMBER_OF_EFFECTS = 20


def _is_finite_number(value: Any) -> bool:
    """Vérifie qu'une valeur est un nombre réel fini."""
    if isinstance(value, bool):
        return False

    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


def _check_number(
    name: str,
    value: Any,
    minimum: float | None = None,
    maximum: float | None = None,
    strictly_positive: bool = False,
) -> list[str]:
    """Effectue une validation numérique élémentaire."""
    errors = []

    if not _is_finite_number(value):
        return [f"{name} doit être un nombre réel fini."]

    number = float(value)

    if strictly_positive and number <= 0:
        errors.append(f"{name} doit être strictement positif.")

    if minimum is not None and number < minimum:
        errors.append(f"{name} doit être supérieur ou égal à {minimum}.")

    if maximum is not None and number > maximum:
        errors.append(f"{name} doit être inférieur ou égal à {maximum}.")

    return errors


def validate_feed_parameters(
    feed_flow_kg_h: float,
    feed_temperature_C: float,
    water_fraction: float,
    sucrose_fraction: float,
    reducing_sugars_fraction: float,
    soluble_non_sugars_fraction: float,
    insoluble_solids_fraction: float,
) -> list[str]:
    """Valide les caractéristiques du jus d'alimentation."""

    errors = []

    errors += _check_number(
        "Débit d'alimentation (kg/h)",
        feed_flow_kg_h,
        strictly_positive=True,
    )

    errors += _check_number(
        "Température d'alimentation (°C)",
        feed_temperature_C,
        minimum=ABSOLUTE_ZERO_C,
    )

    fractions = {
        "Fraction massique d'eau": water_fraction,
        "Fraction massique de saccharose": sucrose_fraction,
        "Fraction massique de sucres réducteurs": reducing_sugars_fraction,
        "Fraction massique de non-sucres solubles": soluble_non_sugars_fraction,
        "Fraction massique de matières insolubles": insoluble_solids_fraction,
    }

    for name, value in fractions.items():
        errors += _check_number(name, value, minimum=0.0, maximum=1.0)

    if all(_is_finite_number(v) for v in fractions.values()):
        total = sum(float(v) for v in fractions.values())

        if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-9):
            errors.append(
                f"La somme des fractions massiques doit être égale à 1. "
                f"Valeur actuelle : {total:.6f}."
            )

    return errors


def validate_evaporator_parameters(
    number_of_effects: int,
    target_soluble_solids_fraction: float,
    steam_pressure_MPa_abs: float,
    last_effect_pressure_MPa_abs: float,
) -> list[str]:
    """Valide les paramètres de la batterie d'évaporation."""

    errors = []

    if (
        isinstance(number_of_effects, bool)
        or not isinstance(number_of_effects, int)
    ):
        errors.append("Le nombre d'effets doit être un entier.")
    elif not 1 <= number_of_effects <= MAX_NUMBER_OF_EFFECTS:
        errors.append(
            f"Le nombre d'effets doit être compris entre 1 et "
            f"{MAX_NUMBER_OF_EFFECTS}."
        )

    errors += _check_number(
        "Concentration cible en solides solubles",
        target_soluble_solids_fraction,
        minimum=0.0,
        maximum=1.0,
    )

    if _is_finite_number(target_soluble_solids_fraction):
        if float(target_soluble_solids_fraction) <= 0:
            errors.append("La concentration cible doit être strictement positive.")

    errors += _check_number(
        "Pression de vapeur motrice (MPa abs)",
        steam_pressure_MPa_abs,
        strictly_positive=True,
    )

    errors += _check_number(
        "Pression du dernier effet (MPa abs)",
        last_effect_pressure_MPa_abs,
        strictly_positive=True,
    )

    if (
        _is_finite_number(steam_pressure_MPa_abs)
        and _is_finite_number(last_effect_pressure_MPa_abs)
        and float(last_effect_pressure_MPa_abs) >= float(steam_pressure_MPa_abs)
    ):
        errors.append(
            "La pression du dernier effet doit être inférieure "
            "à la pression de vapeur motrice."
        )

    return errors


def validate_crystallizer_parameters(
    crystallization_temperature_C: float,
    crystallization_pressure_MPa_abs: float,
    seed_crystals_kg_h: float,
    crystallizer_evaporated_water_kg_h: float,
) -> list[str]:
    """Valide les paramètres du cristalliseur."""

    errors = []

    errors += _check_number(
        "Température de cristallisation (°C)",
        crystallization_temperature_C,
        minimum=ABSOLUTE_ZERO_C,
    )

    errors += _check_number(
        "Pression de cristallisation (MPa abs)",
        crystallization_pressure_MPa_abs,
        strictly_positive=True,
    )

    errors += _check_number(
        "Débit de semences cristallines (kg/h)",
        seed_crystals_kg_h,
        minimum=0.0,
    )

    errors += _check_number(
        "Débit d'eau évaporée dans le cristalliseur (kg/h)",
        crystallizer_evaporated_water_kg_h,
        minimum=0.0,
    )

    return errors


def validate_base_inputs(inputs: Any) -> list[str]:
    """
    Valide une instance de BaseCaseInputs.

    Retourne une liste vide si tous les paramètres sont valides.
    """
    required_attributes = [
        "feed_flow_kg_h",
        "feed_temperature_C",
        "water_fraction",
        "sucrose_fraction",
        "reducing_sugars_fraction",
        "soluble_non_sugars_fraction",
        "insoluble_solids_fraction",
        "number_of_effects",
        "target_soluble_solids_fraction",
        "steam_pressure_MPa_abs",
        "last_effect_pressure_MPa_abs",
        "crystallization_temperature_C",
        "crystallization_pressure_MPa_abs",
        "seed_crystals_kg_h",
        "crystallizer_evaporated_water_kg_h",
    ]

    missing = [
        name for name in required_attributes
        if not hasattr(inputs, name)
    ]

    if missing:
        return [
            "Paramètres manquants dans l'objet d'entrée : "
            + ", ".join(missing)
        ]

    errors = []

    errors += validate_feed_parameters(
        inputs.feed_flow_kg_h,
        inputs.feed_temperature_C,
        inputs.water_fraction,
        inputs.sucrose_fraction,
        inputs.reducing_sugars_fraction,
        inputs.soluble_non_sugars_fraction,
        inputs.insoluble_solids_fraction,
    )

    errors += validate_evaporator_parameters(
        inputs.number_of_effects,
        inputs.target_soluble_solids_fraction,
        inputs.steam_pressure_MPa_abs,
        inputs.last_effect_pressure_MPa_abs,
    )

    errors += validate_crystallizer_parameters(
        inputs.crystallization_temperature_C,
        inputs.crystallization_pressure_MPa_abs,
        inputs.seed_crystals_kg_h,
        inputs.crystallizer_evaporated_water_kg_h,
    )

    return errors


def validate_base_inputs_or_raise(inputs: Any) -> None:
    """Lève une exception si les paramètres ne sont pas valides."""
    errors = validate_base_inputs(inputs)

    if errors:
        raise ValueError(
            "Paramètres de simulation invalides :\n- "
            + "\n- ".join(errors)
        )


def validate_all_parameters(parameters: dict[str, Any]) -> dict[str, Any]:
    """
    Valide un dictionnaire de paramètres.

    Retourne :
    {
        "valid": bool,
        "errors": list[str]
    }
    """
    try:
        from core.simulator_connector import get_input_class

        input_class = get_input_class()
        inputs = input_class(**parameters)
        errors = validate_base_inputs(inputs)

    except TypeError as exc:
        errors = [f"Structure des paramètres incorrecte : {exc}"]

    except Exception as exc:
        errors = [f"Erreur pendant la validation : {exc}"]

    return {
        "valid": len(errors) == 0,
        "errors": errors,
    }
