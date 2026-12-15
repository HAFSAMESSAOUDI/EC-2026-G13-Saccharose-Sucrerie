
"""
solver/process_solver.py
========================

Solveur global du procédé sucrier.

Enchaînement :
1. Alimentation.
2. Évaporation à multiples effets.
3. Transfert du sirop.
4. Cristallisation sous vide.
5. Contrôle des bilans massiques.

Le module orchestre les modèles physiques existants.
Il ne prétend pas résoudre un système énergétique
global couplé tant que les équations thermiques
de la batterie et du cristalliseur ne sont pas établies.
"""

from dataclasses import dataclass
import math

from scenarios.base_case import (
    BaseCaseInputs,
    build_feed_stream,
    build_solubility_table,
)

from models.evaporator import EvaporatorConfig

from solvers.evaporator_solver import (
    solve_evaporator,
    EvaporatorSolverConfig,
)

from models.crystallizer import (
    CrystallizerConfig,
    calculate_crystallizer,
)

from validation.process_checks import run_process_checks


class ProcessSolverError(Exception):
    """Erreur générale du solveur global."""


class ProcessSolverInputError(ProcessSolverError):
    """Entrées du procédé invalides."""


@dataclass(frozen=True)
class ProcessSolverResult:
    """Résultat global de simulation."""

    inputs: BaseCaseInputs
    feed_stream: object
    evaporator_solution: object
    crystallizer_result: object
    validation_report: object
    success: bool

    @property
    def evaporator_result(self):
        return self.evaporator_solution.evaporator_result

    @property
    def crystal_mass_kg_h(self):
        return self.crystallizer_result.crystal_mass_out

    @property
    def sucrose_recovery(self):
        return self.crystallizer_result.sucrose_recovery


def solve_process(
    inputs=None,
    evaporator_solver_config=None,
):
    """
    Exécute la simulation complète du procédé.

    Les données de base sont définies dans BaseCaseInputs.
    """

    inputs = inputs or BaseCaseInputs()

    if not isinstance(inputs, BaseCaseInputs):
        raise ProcessSolverInputError(
            "inputs doit être un objet BaseCaseInputs."
        )

    if evaporator_solver_config is None:
        evaporator_solver_config = EvaporatorSolverConfig()

    try:
        # 1. Préparation de l'alimentation
        feed = build_feed_stream(inputs)

        # 2. Configuration et résolution de l'évaporation
        evaporator_config = EvaporatorConfig(
            number_of_effects=inputs.number_of_effects,
            feed_configuration="forward_feed",
            steam_pressure_MPa_abs=inputs.steam_pressure_MPa_abs,
            last_effect_pressure_MPa_abs=inputs.last_effect_pressure_MPa_abs,
            target_soluble_solids_fraction=inputs.target_soluble_solids_fraction,
        )

        evaporator_solution = solve_evaporator(
            feed=feed,
            evaporator_config=evaporator_config,
            solver_config=evaporator_solver_config,
        )

        syrup = evaporator_solution.evaporator_result.outlet

        # 3. Configuration du cristalliseur
        crystallizer_config = CrystallizerConfig(
            temperature_C=inputs.crystallization_temperature_C,
            pressure_MPa_abs=inputs.crystallization_pressure_MPa_abs,
            evaporated_water=inputs.crystallizer_evaporated_water_kg_h,
            seed_crystals=inputs.seed_crystals_kg_h,
        )

        # 4. Résolution de la cristallisation
        crystallizer_result = calculate_crystallizer(
            feed_water=syrup.water,
            feed_sucrose=syrup.sucrose,
            feed_reducing_sugars=syrup.reducing_sugars,
            feed_soluble_non_sugars=syrup.soluble_non_sugars,
            feed_insoluble_solids=syrup.insoluble_solids,
           solubility_table=build_solubility_table(),
            config=crystallizer_config,
        )

        # 5. Validation globale
        validation_report = run_process_checks(
            feed_stream=feed,
            evaporator_result=evaporator_solution.evaporator_result,
            crystallizer_result=crystallizer_result,
            tolerance=1e-6,
            strict=False,
        )

        success = (
            evaporator_solution.success
            and evaporator_solution.mass_balance_closed
            and crystallizer_result.mass_balance_closed
        )

        return ProcessSolverResult(
            inputs=inputs,
            feed_stream=feed,
            evaporator_solution=evaporator_solution,
            crystallizer_result=crystallizer_result,
            validation_report=validation_report,
            success=success,
        )

    except ProcessSolverError:
        raise

    except Exception as exc:
        raise ProcessSolverError(
            f"Échec de la simulation globale : {exc}"
        ) from exc


def print_process_solver_report(result):
    """Affiche le rapport global du procédé."""

    print("\n" + "=" * 70)
    print("RÉSULTATS DU SOLVEUR GLOBAL DU PROCÉDÉ SUCRIER")
    print("=" * 70)

    print(
        "État de la simulation :",
        "SUCCÈS" if result.success else "ÉCHEC",
    )

    print("\nÉVAPORATION")
    print(
        f"Nombre d'effets : "
        f"{result.evaporator_result.number_of_effects}"
    )
    print(
        f"Eau évaporée : "
        f"{result.evaporator_result.total_evaporated_water:.3f} kg/h"
    )
    print(
        f"Débit de sirop : "
        f"{result.evaporator_result.outlet.total_flow:.3f} kg/h"
    )

    print("\nCRISTALLISATION")
    print(
        f"Température : "
        f"{result.crystallizer_result.temperature_C:.2f} °C"
    )
    print(
        f"Masse de cristaux : "
        f"{result.crystal_mass_kg_h:.3f} kg/h"
    )
    print(
        f"Récupération en saccharose : "
        f"{result.sucrose_recovery * 100:.2f} %"
    )

    print("\nVALIDATION")
    print(
        "Bilan évaporateur :",
        "OK" if result.evaporator_result.mass_balance_closed else "ÉCHEC",
    )
    print(
        "Bilan cristalliseur :",
        "OK" if result.crystallizer_result.mass_balance_closed else "ÉCHEC",
    )

    print("=" * 70)


if __name__ == "__main__":
    result = solve_process()
    print_process_solver_report(result)
