
"""
scenarios/optimization.py
============================================================

Optimisation paramétrique du procédé de fabrication du sucre.

Données externes :
    data/scenarios.json
    data/input_data.json

Méthode :
    Recherche exhaustive sur une grille de paramètres.

Objectifs :
    - maximize_sucrose_recovery
    - minimize_thermal_duty

IMPORTANT :
    La puissance thermique calculée reste une estimation.
    Elle ne représente pas la consommation réelle de vapeur
    vive d'une batterie multi-effets thermiquement couplée.

Lancement :
    python -m scenarios.optimization

Version : 1.3.0
============================================================
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product
from math import isfinite
from typing import Optional

from data.data_loader import load_scenarios

from scenarios.base_case import (
    BaseCaseInputs,
    load_base_case_inputs,
    run_base_case,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class OptimizationError(Exception):
    """Erreur générale du module d'optimisation."""


class OptimizationInputError(OptimizationError):
    """Erreur dans les paramètres d'optimisation."""


class OptimizationExecutionError(OptimizationError):
    """Erreur pendant l'exécution de l'optimisation."""


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass(frozen=True)
class OptimizationConfig:
    """
    Paramètres de la recherche sur grille.

    Les valeurs par défaut sont des valeurs de démonstration.
    Pour charger les plages du projet, utiliser
    load_optimization_config().
    """

    number_of_effects_values: tuple[int, ...] = (
        2, 3, 4, 5, 6
    )

    target_concentration_values: tuple[float, ...] = (
        0.72, 0.76, 0.80, 0.84
    )

    crystallization_temperature_values: tuple[float, ...] = (
        30.0, 40.0, 50.0, 60.0, 70.0, 80.0
    )

    crystallizer_evaporation_values: tuple[float, ...] = (
        0.0, 100.0, 200.0, 300.0, 400.0, 500.0
    )

    seed_crystals_values: tuple[float, ...] = (
        0.0, 25.0, 50.0, 75.0, 100.0
    )

    objective: str = "maximize_sucrose_recovery"

    def __post_init__(self) -> None:
        """Vérification des paramètres."""

        collections = {
            "number_of_effects_values": self.number_of_effects_values,
            "target_concentration_values": self.target_concentration_values,
            "crystallization_temperature_values":
                self.crystallization_temperature_values,
            "crystallizer_evaporation_values":
                self.crystallizer_evaporation_values,
            "seed_crystals_values": self.seed_crystals_values,
        }

        for name, values in collections.items():
            if not isinstance(values, (tuple, list)) or not values:
                raise OptimizationInputError(
                    f"{name} doit être une collection non vide."
                )

        if any(
            isinstance(n, bool)
            or not isinstance(n, int)
            or n < 1
            for n in self.number_of_effects_values
        ):
            raise OptimizationInputError(
                "Les nombres d'effets doivent être des entiers positifs."
            )

        for value in self.target_concentration_values:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or not 0.0 < value < 1.0
            ):
                raise OptimizationInputError(
                    "Les concentrations cibles doivent être "
                    "comprises entre 0 et 1."
                )

        for value in self.crystallization_temperature_values:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value < -273.15
            ):
                raise OptimizationInputError(
                    "Une température de cristallisation est invalide."
                )

        for name, values in (
            ("crystallizer_evaporation_values",
             self.crystallizer_evaporation_values),
            ("seed_crystals_values", self.seed_crystals_values),
        ):
            for value in values:
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not isfinite(value)
                    or value < 0.0
                ):
                    raise OptimizationInputError(
                        f"{name} contient une valeur invalide."
                    )

        valid_objectives = {
            "maximize_sucrose_recovery",
            "minimize_thermal_duty",
        }

        if self.objective not in valid_objectives:
            raise OptimizationInputError(
                f"Objectif inconnu : {self.objective}. "
                f"Valeurs autorisées : {valid_objectives}"
            )


# ============================================================
# CHARGEMENT DE LA CONFIGURATION JSON
# ============================================================

def load_optimization_config(
    objective: str = "maximize_sucrose_recovery",
) -> OptimizationConfig:
    """
    Construit OptimizationConfig depuis data/scenarios.json.

    Le choix de l'objectif reste contrôlé par l'appelant.
    Les plages de paramètres proviennent du fichier JSON.
    """

    data = load_scenarios()
    optimization = data["optimization"]

    return OptimizationConfig(
        number_of_effects_values=tuple(
            optimization["number_of_effects"]
        ),

        target_concentration_values=tuple(
            optimization["target_soluble_solids_fraction"]
        ),

        crystallization_temperature_values=tuple(
            optimization["crystallization_temperature_C"]
        ),

        crystallizer_evaporation_values=tuple(
            optimization["crystallizer_evaporated_water_kg_h"]
        ),

        seed_crystals_values=tuple(
            optimization["seed_crystals_kg_h"]
        ),

        objective=objective,
    )


# ============================================================
# RÉSULTAT D'UNE SIMULATION
# ============================================================

@dataclass(frozen=True)
class OptimizationCandidate:
    """Résultat d'un point de la recherche."""

    inputs: BaseCaseInputs

    sucrose_recovery: float
    crystal_mass_kg_h: float
    net_crystal_growth_kg_h: float

    thermal_duty_kW: Optional[float]

    evaporated_water_kg_h: float
    syrup_flow_kg_h: float
    achieved_concentration: float

    mother_liquor_mass_kg_h: float

    evaporator_mass_balance_closed: bool
    crystallizer_mass_balance_closed: bool

    objective_value: float

    def to_dict(self) -> dict:
        """Conversion en dictionnaire."""

        return {
            "number_of_effects": self.inputs.number_of_effects,
            "target_concentration":
                self.inputs.target_soluble_solids_fraction,
            "crystallization_temperature_C":
                self.inputs.crystallization_temperature_C,
            "crystallizer_evaporation_kg_h":
                self.inputs.crystallizer_evaporated_water_kg_h,
            "seed_crystals_kg_h": self.inputs.seed_crystals_kg_h,
            "sucrose_recovery": self.sucrose_recovery,
            "crystal_mass_kg_h": self.crystal_mass_kg_h,
            "net_crystal_growth_kg_h": self.net_crystal_growth_kg_h,
            "thermal_duty_kW": self.thermal_duty_kW,
            "evaporated_water_kg_h": self.evaporated_water_kg_h,
            "syrup_flow_kg_h": self.syrup_flow_kg_h,
            "achieved_concentration": self.achieved_concentration,
            "mother_liquor_mass_kg_h": self.mother_liquor_mass_kg_h,
            "evaporator_mass_balance_closed":
                self.evaporator_mass_balance_closed,
            "crystallizer_mass_balance_closed":
                self.crystallizer_mass_balance_closed,
            "objective_value": self.objective_value,
        }


# ============================================================
# RÉSULTAT GLOBAL DE L'OPTIMISATION
# ============================================================

@dataclass(frozen=True)
class OptimizationResult:
    """Résultat complet de l'étude d'optimisation."""

    base_inputs: BaseCaseInputs
    config: OptimizationConfig

    candidates: tuple[OptimizationCandidate, ...]

    failed_simulations: int
    rejected_candidates: int

    @property
    def total_simulations(self) -> int:
        return (
            len(self.candidates)
            + self.failed_simulations
            + self.rejected_candidates
        )

    @property
    def feasible_candidates(self) -> int:
        return len(self.candidates)

    @property
    def best_candidate(self) -> OptimizationCandidate:
        if not self.candidates:
            raise OptimizationExecutionError(
                "Aucune solution admissible trouvée."
            )

        return self.candidates[0]

    @property
    def top_candidates(self) -> tuple[OptimizationCandidate, ...]:
        return self.candidates[:10]

    def to_dict(self) -> dict:
        return {
            "objective": self.config.objective,
            "total_simulations": self.total_simulations,
            "feasible_candidates": self.feasible_candidates,
            "failed_simulations": self.failed_simulations,
            "rejected_candidates": self.rejected_candidates,
            "best_candidate": self.best_candidate.to_dict(),
            "top_candidates": [
                candidate.to_dict()
                for candidate in self.top_candidates
            ],
        }


# ============================================================
# CONSTRUCTION D'UN CANDIDAT
# ============================================================

def _simulate_candidate(
    inputs: BaseCaseInputs,
    objective: str,
) -> Optional[OptimizationCandidate]:
    """Exécute le modèle pour un jeu de paramètres."""

    result = run_base_case(inputs)

    evaporator = result.evaporator_result
    crystallizer = result.crystallizer_result

    # Vérification des bilans massiques.
    if not evaporator.mass_balance_closed:
        return None

    if not crystallizer.mass_balance_closed:
        return None

    # Vérification de la concentration cible.
    if not evaporator.concentration_reached:
        return None

    # Extraction de la récupération.
    recovery = float(crystallizer.sucrose_recovery)

    if not isfinite(recovery) or not 0.0 <= recovery <= 1.0:
        return None

    # Extraction de la puissance thermique estimée.
    thermal_duty = evaporator.total_thermal_duty_kW

    if thermal_duty is not None:
        thermal_duty = float(thermal_duty)

        if not isfinite(thermal_duty) or thermal_duty < 0.0:
            thermal_duty = None

    if objective == "minimize_thermal_duty" and thermal_duty is None:
        return None

    # Fonction objectif.
    if objective == "maximize_sucrose_recovery":
        objective_value = recovery

    elif objective == "minimize_thermal_duty":
        objective_value = thermal_duty

    else:
        raise OptimizationInputError(
            f"Objectif non pris en charge : {objective}"
        )

    return OptimizationCandidate(
        inputs=inputs,
        sucrose_recovery=recovery,
        crystal_mass_kg_h=float(crystallizer.crystal_mass_out),
        net_crystal_growth_kg_h=float(
            crystallizer.net_crystal_growth
        ),
        thermal_duty_kW=thermal_duty,
        evaporated_water_kg_h=float(
            evaporator.total_evaporated_water
        ),
        syrup_flow_kg_h=float(evaporator.outlet.total_flow),
        achieved_concentration=float(
            evaporator.achieved_concentration
        ),
        mother_liquor_mass_kg_h=float(
            crystallizer.mother_liquor_mass
        ),
        evaporator_mass_balance_closed=bool(
            evaporator.mass_balance_closed
        ),
        crystallizer_mass_balance_closed=bool(
            crystallizer.mass_balance_closed
        ),
        objective_value=float(objective_value),
    )


# ============================================================
# CLASSEMENT DES SOLUTIONS
# ============================================================

def _sort_candidates(
    candidates: list[OptimizationCandidate],
    objective: str,
) -> list[OptimizationCandidate]:
    """Classe les solutions selon l'objectif choisi."""

    if objective == "maximize_sucrose_recovery":
        return sorted(
            candidates,
            key=lambda candidate: (
                -candidate.sucrose_recovery,
                (
                    candidate.thermal_duty_kW
                    if candidate.thermal_duty_kW is not None
                    else float("inf")
                ),
                candidate.inputs.number_of_effects,
            ),
        )

    if objective == "minimize_thermal_duty":
        return sorted(
            candidates,
            key=lambda candidate: (
                candidate.objective_value,
                -candidate.sucrose_recovery,
                candidate.inputs.number_of_effects,
            ),
        )

    raise OptimizationInputError(
        f"Objectif non reconnu : {objective}"
    )


# ============================================================
# OPTIMISATION PRINCIPALE
# ============================================================

def run_optimization(
    base_inputs: Optional[BaseCaseInputs] = None,
    config: Optional[OptimizationConfig] = None,
) -> OptimizationResult:
    """
    Recherche les meilleures conditions opératoires.

    Les plages sont chargées depuis scenarios.json si aucune
    configuration explicite n'est fournie.
    """

    if base_inputs is None:
        base_inputs = load_base_case_inputs()

    if not isinstance(base_inputs, BaseCaseInputs):
        raise OptimizationInputError(
            "base_inputs doit être un objet BaseCaseInputs."
        )

    if config is None:
        config = load_optimization_config()

    if not isinstance(config, OptimizationConfig):
        raise OptimizationInputError(
            "config doit être un objet OptimizationConfig."
        )

    candidates: list[OptimizationCandidate] = []

    failed_simulations = 0
    rejected_candidates = 0

    combinations = product(
        config.number_of_effects_values,
        config.target_concentration_values,
        config.crystallization_temperature_values,
        config.crystallizer_evaporation_values,
        config.seed_crystals_values,
    )

    for (
        number_of_effects,
        target_concentration,
        crystallization_temperature,
        crystallizer_evaporation,
        seed_crystals,
    ) in combinations:

        try:
            candidate_inputs = replace(
                base_inputs,
                number_of_effects=number_of_effects,
                target_soluble_solids_fraction=target_concentration,
                crystallization_temperature_C=crystallization_temperature,
                crystallizer_evaporated_water_kg_h=(
                    crystallizer_evaporation
                ),
                seed_crystals_kg_h=seed_crystals,
            )

            candidate = _simulate_candidate(
                inputs=candidate_inputs,
                objective=config.objective,
            )

            if candidate is None:
                rejected_candidates += 1
                continue

            candidates.append(candidate)

        except Exception:
            failed_simulations += 1

    if not candidates:
        raise OptimizationExecutionError(
            "Aucune solution admissible n'a été trouvée. "
            "Vérifier les bornes, les conditions opératoires "
            "et les modèles physiques."
        )

    ranked_candidates = _sort_candidates(
        candidates,
        config.objective,
    )

    return OptimizationResult(
        base_inputs=base_inputs,
        config=config,
        candidates=tuple(ranked_candidates),
        failed_simulations=failed_simulations,
        rejected_candidates=rejected_candidates,
    )


# ============================================================
# RAPPORT
# ============================================================

def print_optimization_report(
    result: OptimizationResult,
) -> None:
    """Affiche le rapport d'optimisation."""

    best = result.best_candidate

    print("\n" + "=" * 72)
    print("OPTIMISATION DU PROCÉDÉ SUCRIER")
    print("=" * 72)

    print(f"\nObjectif : {result.config.objective}")

    print("\n--- Bilan de la recherche ---")
    print(f"Simulations prévues : {result.total_simulations}")
    print(f"Solutions admissibles : {result.feasible_candidates}")
    print(f"Simulations en erreur : {result.failed_simulations}")
    print(f"Solutions rejetées : {result.rejected_candidates}")

    print("\n--- Meilleure solution ---")
    print(f"Nombre d'effets : {best.inputs.number_of_effects}")
    print(
        f"Concentration cible : "
        f"{best.inputs.target_soluble_solids_fraction:.2%}"
    )
    print(
        f"Température de cristallisation : "
        f"{best.inputs.crystallization_temperature_C:.2f} °C"
    )
    print(
        f"Eau évaporée au cristalliseur : "
        f"{best.inputs.crystallizer_evaporated_water_kg_h:.2f} kg/h"
    )
    print(
        f"Ensemencement : "
        f"{best.inputs.seed_crystals_kg_h:.2f} kg/h"
    )

    print("\n--- Performances calculées ---")
    print(f"Récupération nette du saccharose : {best.sucrose_recovery:.2%}")
    print(f"Masse de cristaux : {best.crystal_mass_kg_h:.2f} kg/h")
    print(
        f"Croissance nette des cristaux : "
        f"{best.net_crystal_growth_kg_h:.2f} kg/h"
    )
    print(f"Débit de sirop : {best.syrup_flow_kg_h:.2f} kg/h")
    print(f"Concentration obtenue : {best.achieved_concentration:.2%}")

    if best.thermal_duty_kW is not None:
        print(
            f"Puissance thermique estimée : "
            f"{best.thermal_duty_kW:.2f} kW"
        )
    else:
        print("Puissance thermique : non disponible")

    print("\n--- Contrôles de validité ---")
    print(
        f"Bilan évaporateur fermé : "
        f"{'OUI' if best.evaporator_mass_balance_closed else 'NON'}"
    )
    print(
        f"Bilan cristalliseur fermé : "
        f"{'OUI' if best.crystallizer_mass_balance_closed else 'NON'}"
    )

    print("\n--- Dix meilleures solutions ---")

    for index, candidate in enumerate(
        result.top_candidates,
        start=1,
    ):
        thermal_text = (
            f"{candidate.thermal_duty_kW:.2f} kW"
            if candidate.thermal_duty_kW is not None
            else "indisponible"
        )

        print(
            f"{index:02d}. "
            f"Effets={candidate.inputs.number_of_effects}, "
            f"Brix={candidate.inputs.target_soluble_solids_fraction:.0%}, "
            f"Tcrist={candidate.inputs.crystallization_temperature_C:.0f} °C, "
            f"Eau cristalliseur="
            f"{candidate.inputs.crystallizer_evaporated_water_kg_h:.1f} kg/h, "
            f"Semences={candidate.inputs.seed_crystals_kg_h:.1f} kg/h, "
            f"Récupération={candidate.sucrose_recovery:.2%}, "
            f"Q={thermal_text}"
        )

    print("\n--- Limites scientifiques ---")
    print(
        "La puissance thermique est une estimation issue "
        "des modèles actuels."
    )
    print(
        "La consommation réelle de vapeur vive n'est pas encore "
        "calculée par un solveur énergétique couplé."
    )
    print(
        "Les résultats dépendent des données de solubilité "
        "et des hypothèses du modèle."
    )
    print(
        "Les solutions obtenues sont des optimums numériques "
        "du modèle, et non des optimums industriels validés."
    )

    print("\n" + "=" * 72)


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main() -> None:
    """Exécute une optimisation de démonstration."""

    config = load_optimization_config(
        objective="minimize_thermal_duty"
    )

    result = run_optimization(
        config=config,
    )

    print_optimization_report(result)


if __name__ == "__main__":
    main()
