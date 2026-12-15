
"""
models/juice_properties.py
==========================

Proprietes thermophysiques simplifiees des solutions sucre-eau.

Convention :
- Temperature : degC
- Fraction massique : kg/kg
- Cp : kJ/(kg.K)
- Enthalpie sensible : kJ/kg

ATTENTION :
Le modele de Cp est une approximation par melange ideal.
Il ne remplace pas une correlation experimentale validee
pour les jus industriels concentres.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


class JuicePropertiesError(Exception):
    """Erreur de calcul des proprietes de la liqueur."""


def _finite(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise JuicePropertiesError(
            f"{name} doit etre numerique."
        ) from exc

    if not math.isfinite(result):
        raise JuicePropertiesError(
            f"{name} doit etre fini."
        )

    return result


def _fraction(value, name):
    result = _finite(value, name)
    if not 0.0 <= result <= 1.0:
        raise JuicePropertiesError(
            f"{name} doit etre compris entre 0 et 1."
        )
    return result


@dataclass(frozen=True)
class JuicePropertyConfig:
    """
    Parametres du modele de melange ideal.

    cp_water_kJ_kg_K :
        Capacite thermique massique de l'eau liquide.

    cp_soluble_solids_kJ_kg_K :
        Valeur representative estimee pour les solides
        solubles. A remplacer par une donnee experimentale.

    reference_temperature_C :
        Temperature de reference de l'enthalpie sensible.
    """

    cp_water_kJ_kg_K: float = 4.18
    cp_soluble_solids_kJ_kg_K: float = 1.25
    reference_temperature_C: float = 0.0

    def __post_init__(self):
        for name in (
            "cp_water_kJ_kg_K",
            "cp_soluble_solids_kJ_kg_K",
        ):
            value = _finite(getattr(self, name), name)
            if value <= 0:
                raise JuicePropertiesError(
                    f"{name} doit etre positif."
                )

        _finite(
            self.reference_temperature_C,
            "reference_temperature_C",
        )


@dataclass(frozen=True)
class JuiceProperties:
    temperature_C: float
    soluble_solids_fraction: float
    water_fraction: float
    sucrose_fraction: float
    purity_fraction: float | None
    cp_kJ_kg_K: float
    sensible_enthalpy_kJ_kg: float
    model: str = "ideal_mass_weighted_estimate"

    def to_dict(self):
        return {
            "temperature_C": self.temperature_C,
            "soluble_solids_fraction": self.soluble_solids_fraction,
            "water_fraction": self.water_fraction,
            "sucrose_fraction": self.sucrose_fraction,
            "purity_fraction": self.purity_fraction,
            "cp_kJ_kg_K": self.cp_kJ_kg_K,
            "sensible_enthalpy_kJ_kg": (
                self.sensible_enthalpy_kJ_kg
            ),
            "model": self.model,
        }


def calculate_juice_properties(
    temperature_C: float,
    water_mass: float,
    sucrose_mass: float,
    reducing_sugars_mass: float = 0.0,
    soluble_non_sugars_mass: float = 0.0,
    insoluble_solids_mass: float = 0.0,
    config: JuicePropertyConfig | None = None,
) -> JuiceProperties:
    """
    Calcule les proprietes estimees d'une liqueur.

    Le Brix simplifie est defini sur :
        eau + solides solubles

    Les solides insolubles sont exclus du calcul du Brix.
    """

    if config is None:
        config = JuicePropertyConfig()

    temperature = _finite(temperature_C, "temperature_C")

    components = {
        "water_mass": water_mass,
        "sucrose_mass": sucrose_mass,
        "reducing_sugars_mass": reducing_sugars_mass,
        "soluble_non_sugars_mass": soluble_non_sugars_mass,
        "insoluble_solids_mass": insoluble_solids_mass,
    }

    masses = {
        name: _finite(value, name)
        for name, value in components.items()
    }

    if any(value < 0 for value in masses.values()):
        raise JuicePropertiesError(
            "Les masses des constituants ne peuvent pas etre negatives."
        )

    water = masses["water_mass"]

    sucrose = masses["sucrose_mass"]

    soluble_solids = (
        sucrose
        + masses["reducing_sugars_mass"]
        + masses["soluble_non_sugars_mass"]
    )

    solution_mass = water + soluble_solids

    if solution_mass <= 0:
        raise JuicePropertiesError(
            "La masse de la solution doit etre positive."
        )

    total_mass = solution_mass + masses["insoluble_solids_mass"]

    x_water = water / solution_mass
    x_solids = soluble_solids / solution_mass

    x_sucrose = sucrose / solution_mass

    purity = (
        sucrose / soluble_solids
        if soluble_solids > 0
        else None
    )

    cp = (
        x_water * config.cp_water_kJ_kg_K
        + x_solids * config.cp_soluble_solids_kJ_kg_K
    )

    delta_temperature = (
        temperature - config.reference_temperature_C
    )

    enthalpy = cp * delta_temperature

    return JuiceProperties(
        temperature_C=temperature,
        soluble_solids_fraction=x_solids,
        water_fraction=x_water,
        sucrose_fraction=x_sucrose,
        purity_fraction=purity,
        cp_kJ_kg_K=cp,
        sensible_enthalpy_kJ_kg=enthalpy,
    )


def calculate_brix(
    water_mass: float,
    sucrose_mass: float,
    reducing_sugars_mass: float = 0.0,
    soluble_non_sugars_mass: float = 0.0,
) -> float:
    """Retourne le Brix massique simplifie en pourcentage."""

    water = _finite(water_mass, "water_mass")
    solids = (
        _finite(sucrose_mass, "sucrose_mass")
        + _finite(reducing_sugars_mass, "reducing_sugars_mass")
        + _finite(soluble_non_sugars_mass, "soluble_non_sugars_mass")
    )

    if water < 0 or solids < 0:
        raise JuicePropertiesError(
            "Les masses ne peuvent pas etre negatives."
        )

    total = water + solids

    if total <= 0:
        raise JuicePropertiesError(
            "La masse totale doit etre positive."
        )

    return 100.0 * solids / total


def calculate_sucrose_purity(
    sucrose_mass: float,
    reducing_sugars_mass: float = 0.0,
    soluble_non_sugars_mass: float = 0.0,
) -> float:
    """Purete saccharose = saccharose / solides solubles."""

    sucrose = _finite(sucrose_mass, "sucrose_mass")
    other = (
        _finite(reducing_sugars_mass, "reducing_sugars_mass")
        + _finite(soluble_non_sugars_mass, "soluble_non_sugars_mass")
    )

    if sucrose < 0 or other < 0:
        raise JuicePropertiesError(
            "Les masses ne peuvent pas etre negatives."
        )

    soluble_solids = sucrose + other

    if soluble_solids <= 0:
        raise JuicePropertiesError(
            "Les solides solubles doivent etre positifs."
        )

    return 100.0 * sucrose / soluble_solids


def calculate_sensible_heat_kJ_h(
    mass_flow_kg_h: float,
    cp_kJ_kg_K: float,
    inlet_temperature_C: float,
    outlet_temperature_C: float,
) -> float:
    """Chaleur sensible : m_dot * Cp * delta_T."""

    mass_flow = _finite(mass_flow_kg_h, "mass_flow_kg_h")
    cp = _finite(cp_kJ_kg_K, "cp_kJ_kg_K")
    tin = _finite(inlet_temperature_C, "inlet_temperature_C")
    tout = _finite(outlet_temperature_C, "outlet_temperature_C")

    if mass_flow < 0 or cp <= 0:
        raise JuicePropertiesError(
            "Debit non negatif et Cp strictement positif requis."
        )

    return mass_flow * cp * (tout - tin)


if __name__ == "__main__":
    properties = calculate_juice_properties(
        temperature_C=90.0,
        water_mass=3000.0,
        sucrose_mass=6000.0,
        reducing_sugars_mass=200.0,
        soluble_non_sugars_mass=800.0,
    )

    print("PROPRIETES ESTIMEES DE LA LIQUEUR")
    for key, value in properties.to_dict().items():
        print(f"{key}: {value}")
