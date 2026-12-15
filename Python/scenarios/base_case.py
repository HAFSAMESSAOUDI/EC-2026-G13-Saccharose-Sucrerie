
"""
scenarios/base_case.py
============================================================

Cas de base industriel du SUGAR PROCESS SIMULATOR.

Procédé :
    1. Alimentation en liqueur sucrée industrielle.
    2. Concentration par évaporation à multiples effets.
    3. Cristallisation du saccharose sous vide.
    4. Vérification des bilans et de la cohérence du procédé.

DONNÉES EXTERNES
---------------
- data/input_data.json
- data/reference_data.json

Les données opératoires et la table de solubilité sont chargées
depuis les fichiers JSON par data/data_loader.py.

Lancement :
    python -m scenarios.base_case

Version : 1.3.0
============================================================
"""

from __future__ import annotations

import math

from dataclasses import dataclass
from typing import Any

from data.data_loader import (
    load_input_data,
    load_reference_data,
)

from models.evaporator import (
    EvaporatorConfig,
    EvaporatorStream,
    calculate_evaporation_battery,
)

from models.solid_liquid import SolubilityTable

from models.crystallizer import (
    CrystallizerConfig,
    calculate_crystallizer,
)

from validation.process_checks import (
    run_process_checks,
    print_process_report,
)


# ============================================================
# 1. DONNÉES DU CAS DE BASE
# ============================================================

@dataclass(frozen=True)
class BaseCaseInputs:
    """Données opératoires du cas industriel de référence."""

    feed_flow_kg_h: float = 10_000.0
    feed_temperature_C: float = 80.0

    water_fraction: float = 0.30
    sucrose_fraction: float = 0.60
    reducing_sugars_fraction: float = 0.02
    soluble_non_sugars_fraction: float = 0.08
    insoluble_solids_fraction: float = 0.00

    number_of_effects: int = 4
    target_soluble_solids_fraction: float = 0.80

    steam_pressure_MPa_abs: float = 0.35
    last_effect_pressure_MPa_abs: float = 0.020

    crystallization_temperature_C: float = 60.0
    crystallization_pressure_MPa_abs: float = 0.020
    seed_crystals_kg_h: float = 50.0

    crystallizer_evaporated_water_kg_h: float = 0.0

    def __post_init__(self) -> None:
        """Contrôle de cohérence des paramètres."""

        numeric_values = {
            "feed_flow_kg_h": self.feed_flow_kg_h,
            "feed_temperature_C": self.feed_temperature_C,
            "water_fraction": self.water_fraction,
            "sucrose_fraction": self.sucrose_fraction,
            "reducing_sugars_fraction": self.reducing_sugars_fraction,
            "soluble_non_sugars_fraction": self.soluble_non_sugars_fraction,
            "insoluble_solids_fraction": self.insoluble_solids_fraction,
            "number_of_effects": self.number_of_effects,
            "target_soluble_solids_fraction": self.target_soluble_solids_fraction,
            "steam_pressure_MPa_abs": self.steam_pressure_MPa_abs,
            "last_effect_pressure_MPa_abs": self.last_effect_pressure_MPa_abs,
            "crystallization_temperature_C": self.crystallization_temperature_C,
            "crystallization_pressure_MPa_abs": self.crystallization_pressure_MPa_abs,
            "seed_crystals_kg_h": self.seed_crystals_kg_h,
            "crystallizer_evaporated_water_kg_h": (
                self.crystallizer_evaporated_water_kg_h
            ),
        }

        for name, value in numeric_values.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} doit être numérique.")

            if not math.isfinite(float(value)):
                raise ValueError(f"{name} doit être une valeur finie.")

        if self.feed_flow_kg_h <= 0:
            raise ValueError("Le débit d'alimentation doit être positif.")

        if self.feed_temperature_C < -273.15:
            raise ValueError("La température d'alimentation est invalide.")

        if (
            isinstance(self.number_of_effects, bool)
            or not isinstance(self.number_of_effects, int)
            or self.number_of_effects < 1
        ):
            raise ValueError(
                "Le nombre d'effets doit être un entier supérieur ou égal à 1."
            )

        fractions = (
            self.water_fraction,
            self.sucrose_fraction,
            self.reducing_sugars_fraction,
            self.soluble_non_sugars_fraction,
            self.insoluble_solids_fraction,
        )

        if any(value < 0 or value > 1 for value in fractions):
            raise ValueError(
                "Les fractions massiques doivent être comprises entre 0 et 1."
            )

        if not math.isclose(
            sum(fractions),
            1.0,
            rel_tol=0.0,
            abs_tol=1e-9,
        ):
            raise ValueError(
                "La somme des fractions massiques doit être égale à 1."
            )

        if not 0 < self.target_soluble_solids_fraction < 1:
            raise ValueError(
                "La concentration cible doit être comprise entre 0 et 1."
            )

        if self.steam_pressure_MPa_abs <= 0:
            raise ValueError("La pression de vapeur doit être positive.")

        if self.last_effect_pressure_MPa_abs <= 0:
            raise ValueError("La pression du dernier effet doit être positive.")

        if self.last_effect_pressure_MPa_abs >= self.steam_pressure_MPa_abs:
            raise ValueError(
                "La pression du dernier effet doit être inférieure "
                "à la pression de vapeur motrice."
            )

        if self.crystallization_temperature_C < -273.15:
            raise ValueError("La température de cristallisation est invalide.")

        if self.crystallization_pressure_MPa_abs <= 0:
            raise ValueError("La pression du cristalliseur doit être positive.")

        if self.seed_crystals_kg_h < 0:
            raise ValueError("Le débit de semences ne peut pas être négatif.")

        if self.crystallizer_evaporated_water_kg_h < 0:
            raise ValueError(
                "L'évaporation au cristalliseur ne peut pas être négative."
            )


# ============================================================
# 2. CONVERSION DU JSON VERS LES PARAMÈTRES PYTHON
# ============================================================

def load_base_case_inputs() -> BaseCaseInputs:
    """
    Construit BaseCaseInputs à partir de input_data.json.

    Les paramètres ne sont plus saisis manuellement dans
    run_base_case().
    """

    data = load_input_data()

    feed = data["feed"]
    fractions = feed["mass_fractions"]
    evaporator = data["evaporator"]
    crystallizer = data["crystallizer"]

    return BaseCaseInputs(
        feed_flow_kg_h=feed["flow_kg_h"],
        feed_temperature_C=feed["temperature_C"],

        water_fraction=fractions["water"],
        sucrose_fraction=fractions["sucrose"],
        reducing_sugars_fraction=fractions["reducing_sugars"],
        soluble_non_sugars_fraction=fractions["soluble_non_sugars"],
        insoluble_solids_fraction=fractions["insoluble_solids"],

        number_of_effects=evaporator["number_of_effects"],
        target_soluble_solids_fraction=(
            evaporator["target_soluble_solids_fraction"]
        ),

        steam_pressure_MPa_abs=evaporator["steam_pressure_MPa_abs"],
        last_effect_pressure_MPa_abs=(
            evaporator["last_effect_pressure_MPa_abs"]
        ),

        crystallization_temperature_C=crystallizer["temperature_C"],
        crystallization_pressure_MPa_abs=(
            crystallizer["pressure_MPa_abs"]
        ),
        seed_crystals_kg_h=crystallizer["seed_crystals_kg_h"],

        crystallizer_evaporated_water_kg_h=(
            crystallizer["evaporated_water_kg_h"]
        ),
    )


# ============================================================
# 3. TABLE DE SOLUBILITÉ
# ============================================================

def build_solubility_table() -> SolubilityTable:
    """
    Construit la table de solubilité depuis reference_data.json.

    Unité :
        kg de saccharose / kg d'eau.

    La provenance et le statut provisoire des données sont
    conservés dans le fichier JSON de référence.
    """

    data = load_reference_data()

    solubility_section = data["sucrose_solubility"]
    points = solubility_section["data"]

    temperatures_C = tuple(
        float(point["temperature_C"])
        for point in points
    )

    solubilities = tuple(
        float(point["solubility_kg_kg_water"])
        for point in points
    )

    return SolubilityTable(
        temperatures_C=temperatures_C,
        solubilities_kg_per_kg_water=solubilities,
    )


# ============================================================
# 4. CONSTRUCTION DE L'ALIMENTATION
# ============================================================

def build_feed_stream(inputs: BaseCaseInputs) -> EvaporatorStream:
    """Construit le courant d'alimentation à partir des fractions."""

    if not isinstance(inputs, BaseCaseInputs):
        raise TypeError("inputs doit être un objet BaseCaseInputs.")

    flow = inputs.feed_flow_kg_h

    return EvaporatorStream(
        water=flow * inputs.water_fraction,
        sucrose=flow * inputs.sucrose_fraction,
        reducing_sugars=flow * inputs.reducing_sugars_fraction,
        soluble_non_sugars=flow * inputs.soluble_non_sugars_fraction,
        insoluble_solids=flow * inputs.insoluble_solids_fraction,
    )


# ============================================================
# 5. RÉSULTAT GLOBAL DU SCÉNARIO
# ============================================================

@dataclass
class BaseCaseResult:
    """Résultats regroupés du scénario de référence."""

    inputs: BaseCaseInputs
    feed_stream: EvaporatorStream
    evaporator_result: Any
    crystallizer_result: Any
    validation_report: Any

    def to_dict(self) -> dict[str, Any]:
        """Convertit les résultats principaux en dictionnaire."""

        return {
            "scenario": "base_case",

            "feed": {
                "flow_kg_h": self.feed_stream.total_flow,
                "water_kg_h": self.feed_stream.water,
                "sucrose_kg_h": self.feed_stream.sucrose,
                "reducing_sugars_kg_h": self.feed_stream.reducing_sugars,
                "soluble_non_sugars_kg_h": (
                    self.feed_stream.soluble_non_sugars
                ),
                "soluble_solids_fraction": (
                    self.feed_stream.soluble_solids_fraction
                ),
            },

            "evaporator": {
                "number_of_effects": self.inputs.number_of_effects,
                "evaporated_water_kg_h": (
                    self.evaporator_result.total_evaporated_water
                ),
                "outlet_flow_kg_h": (
                    self.evaporator_result.outlet.total_flow
                ),
                "achieved_concentration": (
                    self.evaporator_result.achieved_concentration
                ),
                "mass_balance_closed": (
                    self.evaporator_result.mass_balance_closed
                ),
            },

            "crystallizer": {
                "crystal_mass_kg_h": (
                    self.crystallizer_result.crystal_mass_out
                ),
                "net_crystal_growth_kg_h": (
                    self.crystallizer_result.net_crystal_growth
                ),
                "mother_liquor_mass_kg_h": (
                    self.crystallizer_result.mother_liquor_mass
                ),
                "sucrose_recovery": (
                    self.crystallizer_result.sucrose_recovery
                ),
                "mass_balance_closed": (
                    self.crystallizer_result.mass_balance_closed
                ),
            },

            "validation": self.validation_report.to_dict(),
        }


# ============================================================
# 6. EXÉCUTION DU CAS DE BASE
# ============================================================

def run_base_case(
    inputs: BaseCaseInputs | None = None,
) -> BaseCaseResult:
    """
    Exécute le scénario industriel de référence.

    Si inputs est None, les données sont chargées depuis
    data/input_data.json.

    Si inputs est fourni, il est utilisé directement.
    """

    if inputs is None:
        inputs = load_base_case_inputs()

    if not isinstance(inputs, BaseCaseInputs):
        raise TypeError("inputs doit être un objet BaseCaseInputs ou None.")

    # --------------------------------------------------------
    # Étape 1 : alimentation
    # --------------------------------------------------------

    feed = build_feed_stream(inputs)

    if not math.isclose(
        feed.total_flow,
        inputs.feed_flow_kg_h,
        rel_tol=1e-9,
        abs_tol=1e-6,
    ):
        raise RuntimeError(
            "Le débit total de l'alimentation ne correspond pas "
            "au débit configuré."
        )

    # --------------------------------------------------------
    # Étape 2 : évaporation multi-effets
    # --------------------------------------------------------

    evaporator_config = EvaporatorConfig(
        number_of_effects=inputs.number_of_effects,
        feed_configuration="forward_feed",
        steam_pressure_MPa_abs=inputs.steam_pressure_MPa_abs,
        last_effect_pressure_MPa_abs=(
            inputs.last_effect_pressure_MPa_abs
        ),
        target_soluble_solids_fraction=(
            inputs.target_soluble_solids_fraction
        ),
    )

    evaporator_result = calculate_evaporation_battery(
        feed=feed,
        config=evaporator_config,
    )

    syrup = evaporator_result.outlet

    # --------------------------------------------------------
    # Étape 3 : table de solubilité issue du JSON
    # --------------------------------------------------------

    solubility_table = build_solubility_table()

    # --------------------------------------------------------
    # Étape 4 : cristallisation sous vide
    # --------------------------------------------------------

    crystallizer_config = CrystallizerConfig(
        temperature_C=inputs.crystallization_temperature_C,
        pressure_MPa_abs=inputs.crystallization_pressure_MPa_abs,
        evaporated_water=inputs.crystallizer_evaporated_water_kg_h,
        seed_crystals=inputs.seed_crystals_kg_h,
    )

    crystallizer_result = calculate_crystallizer(
        feed_water=syrup.water,
        feed_sucrose=syrup.sucrose,
        feed_reducing_sugars=syrup.reducing_sugars,
        feed_soluble_non_sugars=syrup.soluble_non_sugars,
        feed_insoluble_solids=syrup.insoluble_solids,
        solubility_table=solubility_table,
        config=crystallizer_config,
    )

    # --------------------------------------------------------
    # Étape 5 : validation du procédé
    # --------------------------------------------------------

    validation_data = load_input_data()
    simulation_config = validation_data.get("simulation", {})

    mass_tolerance = simulation_config.get(
        "mass_balance_tolerance",
        1e-6,
    )

    validation_report = run_process_checks(
        feed_stream=feed,
        evaporator_result=evaporator_result,
        crystallizer_result=crystallizer_result,
        tolerance=mass_tolerance,
        strict=simulation_config.get(
            "strict_validation",
            False,
        ),
    )

    return BaseCaseResult(
        inputs=inputs,
        feed_stream=feed,
        evaporator_result=evaporator_result,
        crystallizer_result=crystallizer_result,
        validation_report=validation_report,
    )


# ============================================================
# 7. AFFICHAGE DES RÉSULTATS
# ============================================================

def print_base_case_report(result: BaseCaseResult) -> None:
    """Affiche un rapport synthétique du scénario."""

    feed = result.feed_stream
    evaporator = result.evaporator_result
    crystallizer = result.crystallizer_result

    print("\n" + "=" * 72)
    print("SUGAR PROCESS SIMULATOR — CAS DE BASE")
    print("=" * 72)

    print("\n1. ALIMENTATION")
    print("-" * 72)
    print(f"Débit total                 : {feed.total_flow:,.2f} kg/h")
    print(
        f"Température                 : "
        f"{result.inputs.feed_temperature_C:.2f} °C"
    )
    print(f"Eau                         : {feed.water:,.2f} kg/h")
    print(f"Saccharose                  : {feed.sucrose:,.2f} kg/h")
    print(
        f"Sucres réducteurs           : "
        f"{feed.reducing_sugars:,.2f} kg/h"
    )
    print(
        f"Non-sucres solubles         : "
        f"{feed.soluble_non_sugars:,.2f} kg/h"
    )
    print(
        "Matières solubles          : "
        f"{100 * feed.soluble_solids_fraction:.2f} %"
    )

    print("\n2. ÉVAPORATION MULTI-EFFETS")
    print("-" * 72)
    print(
        f"Nombre d'effets             : "
        f"{result.inputs.number_of_effects}"
    )
    print(
        f"Eau évaporée                : "
        f"{evaporator.total_evaporated_water:,.2f} kg/h"
    )
    print(
        f"Débit de sirop              : "
        f"{evaporator.outlet.total_flow:,.2f} kg/h"
    )
    print(
        f"Concentration obtenue       : "
        f"{100 * evaporator.achieved_concentration:.2f} %"
    )
    print(
        f"Bilan massique fermé        : "
        f"{'OUI' if evaporator.mass_balance_closed else 'NON'}"
    )

    print("\n3. CRISTALLISATION SOUS VIDE")
    print("-" * 72)
    print(
        f"Température                 : "
        f"{result.inputs.crystallization_temperature_C:.2f} °C"
    )
    print(
        f"Pression absolue            : "
        f"{result.inputs.crystallization_pressure_MPa_abs:.4f} MPa"
    )
    print(
        f"Débit de cristaux           : "
        f"{crystallizer.crystal_mass_out:,.2f} kg/h"
    )
    print(
        f"Croissance nette            : "
        f"{crystallizer.net_crystal_growth:,.2f} kg/h"
    )
    print(
        f"Liqueur mère                : "
        f"{crystallizer.mother_liquor_mass:,.2f} kg/h"
    )
    print(
        f"Récupération en saccharose  : "
        f"{100 * crystallizer.sucrose_recovery:.2f} %"
    )
    print(
        f"Bilan massique fermé        : "
        f"{'OUI' if crystallizer.mass_balance_closed else 'NON'}"
    )

    print("\n4. VALIDATION DU PROCÉDÉ")
    print("-" * 72)
    print_process_report(result.validation_report)

    print("\n" + "=" * 72)
    print("FIN DU SCÉNARIO")
    print("=" * 72)


# ============================================================
# 8. POINT D'ENTRÉE
# ============================================================

def main() -> None:
    """Point d'entrée du scénario."""

    result = run_base_case()
    print_base_case_report(result)


if __name__ == "__main__":
    main()
