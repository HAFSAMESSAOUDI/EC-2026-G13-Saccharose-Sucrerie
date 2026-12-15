
"""
scenarios/sensitivity.py
============================================================

Analyse de sensibilité du SUGAR PROCESS SIMULATOR.

Données externes :
    - data/input_data.json
    - data/scenarios.json
    - data/reference_data.json (via base_case.py)

Études :
    1. Nombre d'effets.
    2. Concentration cible du sirop.
    3. Température de cristallisation.
    4. Eau évaporée au cristalliseur.
    5. Débit de cristaux d'ensemencement.

Lancement :
    python -m scenarios.sensitivity

Version : 1.3.0
============================================================
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from typing import Any

from data.data_loader import load_scenarios

from scenarios.base_case import (
    BaseCaseInputs,
    BaseCaseResult,
    load_base_case_inputs,
    run_base_case,
)


# ============================================================
# 1. EXCEPTIONS
# ============================================================

class SensitivityError(Exception):
    """Erreur générale de l'analyse de sensibilité."""


class SensitivityInputError(SensitivityError):
    """Paramètres invalides pour l'analyse de sensibilité."""


class SensitivityExportError(SensitivityError):
    """Erreur lors de l'exportation des résultats."""


# ============================================================
# 2. CONFIGURATION DE L'ANALYSE
# ============================================================

@dataclass(frozen=True)
class SensitivityConfig:
    """
    Paramètres de l'analyse de sensibilité.

    Les valeurs par défaut sont des valeurs de démonstration.
    Pour utiliser les paramètres du projet, appeler
    load_sensitivity_config().
    """

    number_of_effects_values: tuple[int, ...] = (
        2, 3, 4, 5, 6, 7, 8
    )

    target_concentration_values: tuple[float, ...] = (
        0.72, 0.75, 0.78, 0.80, 0.82, 0.85
    )

    crystallization_temperature_values_C: tuple[float, ...] = (
        30.0, 40.0, 50.0, 60.0, 70.0, 80.0
    )

    crystallizer_evaporation_values_kg_h: tuple[float, ...] = (
        0.0, 100.0, 250.0, 500.0
    )

    seed_crystals_values_kg_h: tuple[float, ...] = (
        0.0, 25.0, 50.0, 75.0, 100.0
    )

    def __post_init__(self) -> None:
        """Contrôle les séries de paramètres."""

        series = {
            "number_of_effects_values":
                self.number_of_effects_values,
            "target_concentration_values":
                self.target_concentration_values,
            "crystallization_temperature_values_C":
                self.crystallization_temperature_values_C,
            "crystallizer_evaporation_values_kg_h":
                self.crystallizer_evaporation_values_kg_h,
            "seed_crystals_values_kg_h":
                self.seed_crystals_values_kg_h,
        }

        for name, values in series.items():
            if not isinstance(values, (tuple, list)) or not values:
                raise SensitivityInputError(
                    f"La série {name} doit être non vide."
                )

        if any(
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 1
            for value in self.number_of_effects_values
        ):
            raise SensitivityInputError(
                "Les nombres d'effets doivent être des entiers positifs."
            )

        for value in self.target_concentration_values:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or not 0.0 < value < 1.0
            ):
                raise SensitivityInputError(
                    "Les concentrations cibles doivent être comprises "
                    "entre 0 et 1."
                )

        for value in self.crystallization_temperature_values_C:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value < -273.15
            ):
                raise SensitivityInputError(
                    "Une température de cristallisation est invalide."
                )

        for name, values in (
            (
                "crystallizer_evaporation_values_kg_h",
                self.crystallizer_evaporation_values_kg_h,
            ),
            (
                "seed_crystals_values_kg_h",
                self.seed_crystals_values_kg_h,
            ),
        ):
            for value in values:
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not isfinite(value)
                    or value < 0.0
                ):
                    raise SensitivityInputError(
                        f"La série {name} contient une valeur invalide."
                    )


# ============================================================
# 3. CHARGEMENT DE LA CONFIGURATION JSON
# ============================================================

def load_sensitivity_config() -> SensitivityConfig:
    """
    Charge les paramètres d'analyse depuis data/scenarios.json.

    Les séries sont définies dans la section 'sensitivity'.
    """

    data = load_scenarios()
    sensitivity = data["sensitivity"]

    return SensitivityConfig(
        number_of_effects_values=tuple(
            sensitivity["number_of_effects"]
        ),

        target_concentration_values=tuple(
            sensitivity["target_soluble_solids_fraction"]
        ),

        crystallization_temperature_values_C=tuple(
            sensitivity["crystallization_temperature_C"]
        ),

        crystallizer_evaporation_values_kg_h=tuple(
            sensitivity["crystallizer_evaporated_water_kg_h"]
        ),

        seed_crystals_values_kg_h=tuple(
            sensitivity["seed_crystals_kg_h"]
        ),
    )


# ============================================================
# 4. STRUCTURE D'UN POINT DE SENSIBILITÉ
# ============================================================

@dataclass(frozen=True)
class SensitivityPoint:
    """
    Résultats d'une simulation pour une valeur donnée
    d'un paramètre opératoire.
    """

    study_name: str
    parameter_name: str
    parameter_value: float

    number_of_effects: int
    target_concentration: float
    crystallization_temperature_C: float
    crystallizer_evaporation_kg_h: float
    seed_crystals_kg_h: float

    evaporated_water_kg_h: float
    syrup_flow_kg_h: float
    achieved_concentration: float

    thermal_duty_kW: float | None

    crystal_mass_kg_h: float
    net_crystal_growth_kg_h: float
    mother_liquor_mass_kg_h: float
    sucrose_recovery: float

    evaporator_mass_balance_closed: bool
    crystallizer_mass_balance_closed: bool

    status: str
    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convertit le point en dictionnaire."""

        return {
            "study_name": self.study_name,
            "parameter_name": self.parameter_name,
            "parameter_value": self.parameter_value,
            "number_of_effects": self.number_of_effects,
            "target_concentration": self.target_concentration,
            "crystallization_temperature_C":
                self.crystallization_temperature_C,
            "crystallizer_evaporation_kg_h":
                self.crystallizer_evaporation_kg_h,
            "seed_crystals_kg_h": self.seed_crystals_kg_h,
            "evaporated_water_kg_h": self.evaporated_water_kg_h,
            "syrup_flow_kg_h": self.syrup_flow_kg_h,
            "achieved_concentration": self.achieved_concentration,
            "thermal_duty_kW": self.thermal_duty_kW,
            "crystal_mass_kg_h": self.crystal_mass_kg_h,
            "net_crystal_growth_kg_h": self.net_crystal_growth_kg_h,
            "mother_liquor_mass_kg_h": self.mother_liquor_mass_kg_h,
            "sucrose_recovery": self.sucrose_recovery,
            "evaporator_mass_balance_closed":
                self.evaporator_mass_balance_closed,
            "crystallizer_mass_balance_closed":
                self.crystallizer_mass_balance_closed,
            "status": self.status,
            "error_message": self.error_message,
        }


# ============================================================
# 5. RÉSULTAT GLOBAL DE L'ANALYSE
# ============================================================

@dataclass(frozen=True)
class SensitivityAnalysisResult:
    """Contient tous les résultats des études de sensibilité."""

    base_inputs: BaseCaseInputs
    configuration: SensitivityConfig
    points: tuple[SensitivityPoint, ...]

    @property
    def total_simulations(self) -> int:
        return len(self.points)

    @property
    def successful_simulations(self) -> int:
        return sum(
            point.status == "SUCCESS"
            for point in self.points
        )

    @property
    def failed_simulations(self) -> int:
        return sum(
            point.status == "FAILED"
            for point in self.points
        )

    @property
    def success_rate_percent(self) -> float:
        if not self.points:
            return 0.0

        return (
            100.0
            * self.successful_simulations
            / self.total_simulations
        )

    def get_study(
        self,
        study_name: str,
    ) -> tuple[SensitivityPoint, ...]:
        """Retourne les résultats d'une étude particulière."""

        return tuple(
            point
            for point in self.points
            if point.study_name == study_name
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario": "sensitivity_analysis",
            "total_simulations": self.total_simulations,
            "successful_simulations": self.successful_simulations,
            "failed_simulations": self.failed_simulations,
            "success_rate_percent": self.success_rate_percent,
            "points": [
                point.to_dict()
                for point in self.points
            ],
        }


# ============================================================
# 6. EXTRACTION DES RÉSULTATS
# ============================================================

def _extract_sensitivity_point(
    study_name: str,
    parameter_name: str,
    parameter_value: float,
    inputs: BaseCaseInputs,
    result: BaseCaseResult,
) -> SensitivityPoint:
    """Extrait les indicateurs du cas simulé."""

    evaporator = result.evaporator_result
    crystallizer = result.crystallizer_result

    thermal_duty = evaporator.total_thermal_duty_kW

    if thermal_duty is not None:
        thermal_duty = float(thermal_duty)

        if not isfinite(thermal_duty) or thermal_duty < 0.0:
            thermal_duty = None

    return SensitivityPoint(
        study_name=study_name,
        parameter_name=parameter_name,
        parameter_value=float(parameter_value),

        number_of_effects=inputs.number_of_effects,
        target_concentration=inputs.target_soluble_solids_fraction,
        crystallization_temperature_C=(
            inputs.crystallization_temperature_C
        ),
        crystallizer_evaporation_kg_h=(
            inputs.crystallizer_evaporated_water_kg_h
        ),
        seed_crystals_kg_h=inputs.seed_crystals_kg_h,

        evaporated_water_kg_h=float(
            evaporator.total_evaporated_water
        ),
        syrup_flow_kg_h=float(
            evaporator.outlet.total_flow
        ),
        achieved_concentration=float(
            evaporator.achieved_concentration
        ),

        thermal_duty_kW=thermal_duty,

        crystal_mass_kg_h=float(
            crystallizer.crystal_mass_out
        ),
        net_crystal_growth_kg_h=float(
            crystallizer.net_crystal_growth
        ),
        mother_liquor_mass_kg_h=float(
            crystallizer.mother_liquor_mass
        ),
        sucrose_recovery=float(
            crystallizer.sucrose_recovery
        ),

        evaporator_mass_balance_closed=bool(
            evaporator.mass_balance_closed
        ),
        crystallizer_mass_balance_closed=bool(
            crystallizer.mass_balance_closed
        ),

        status="SUCCESS",
    )


# ============================================================
# 7. EXÉCUTION D'UNE SIMULATION
# ============================================================

def _run_single_simulation(
    study_name: str,
    parameter_name: str,
    parameter_value: float,
    inputs: BaseCaseInputs,
) -> SensitivityPoint:
    """
    Exécute une simulation et capture les erreurs.

    Une simulation échouée est conservée dans les résultats
    afin de ne pas interrompre toute l'analyse.
    """

    try:
        result = run_base_case(inputs)

        return _extract_sensitivity_point(
            study_name=study_name,
            parameter_name=parameter_name,
            parameter_value=parameter_value,
            inputs=inputs,
            result=result,
        )

    except Exception as exc:
        return SensitivityPoint(
            study_name=study_name,
            parameter_name=parameter_name,
            parameter_value=float(parameter_value),

            number_of_effects=inputs.number_of_effects,
            target_concentration=(
                inputs.target_soluble_solids_fraction
            ),
            crystallization_temperature_C=(
                inputs.crystallization_temperature_C
            ),
            crystallizer_evaporation_kg_h=(
                inputs.crystallizer_evaporated_water_kg_h
            ),
            seed_crystals_kg_h=inputs.seed_crystals_kg_h,

            evaporated_water_kg_h=float("nan"),
            syrup_flow_kg_h=float("nan"),
            achieved_concentration=float("nan"),

            thermal_duty_kW=None,

            crystal_mass_kg_h=float("nan"),
            net_crystal_growth_kg_h=float("nan"),
            mother_liquor_mass_kg_h=float("nan"),
            sucrose_recovery=float("nan"),

            evaporator_mass_balance_closed=False,
            crystallizer_mass_balance_closed=False,

            status="FAILED",
            error_message=str(exc),
        )


# ============================================================
# 8. ÉTUDE 1 : NOMBRE D'EFFETS
# ============================================================

def study_number_of_effects(
    base_inputs: BaseCaseInputs,
    values: tuple[int, ...],
) -> list[SensitivityPoint]:
    """Étudie l'influence du nombre d'effets."""

    points = []

    for value in values:
        inputs = replace(
            base_inputs,
            number_of_effects=value,
        )

        points.append(
            _run_single_simulation(
                study_name="number_of_effects",
                parameter_name="number_of_effects",
                parameter_value=value,
                inputs=inputs,
            )
        )

    return points


# ============================================================
# 9. ÉTUDE 2 : CONCENTRATION CIBLE
# ============================================================

def study_target_concentration(
    base_inputs: BaseCaseInputs,
    values: tuple[float, ...],
) -> list[SensitivityPoint]:
    """Étudie l'influence de la concentration cible du sirop."""

    points = []

    for value in values:
        inputs = replace(
            base_inputs,
            target_soluble_solids_fraction=value,
        )

        points.append(
            _run_single_simulation(
                study_name="target_concentration",
                parameter_name="target_soluble_solids_fraction",
                parameter_value=value,
                inputs=inputs,
            )
        )

    return points


# ============================================================
# 10. ÉTUDE 3 : TEMPÉRATURE DE CRISTALLISATION
# ============================================================

def study_crystallization_temperature(
    base_inputs: BaseCaseInputs,
    values: tuple[float, ...],
) -> list[SensitivityPoint]:
    """Étudie l'influence de la température de cristallisation."""

    points = []

    for value in values:
        inputs = replace(
            base_inputs,
            crystallization_temperature_C=value,
        )

        points.append(
            _run_single_simulation(
                study_name="crystallization_temperature",
                parameter_name="crystallization_temperature_C",
                parameter_value=value,
                inputs=inputs,
            )
        )

    return points


# ============================================================
# 11. ÉTUDE 4 : ÉVAPORATION AU CRISTALLISEUR
# ============================================================

def study_crystallizer_evaporation(
    base_inputs: BaseCaseInputs,
    values: tuple[float, ...],
) -> list[SensitivityPoint]:
    """Étudie l'influence de l'évaporation au cristalliseur."""

    points = []

    for value in values:
        inputs = replace(
            base_inputs,
            crystallizer_evaporated_water_kg_h=value,
        )

        points.append(
            _run_single_simulation(
                study_name="crystallizer_evaporation",
                parameter_name="crystallizer_evaporated_water_kg_h",
                parameter_value=value,
                inputs=inputs,
            )
        )

    return points


# ============================================================
# 12. ÉTUDE 5 : DÉBIT DE SEMENCES
# ============================================================

def study_seed_crystals(
    base_inputs: BaseCaseInputs,
    values: tuple[float, ...],
) -> list[SensitivityPoint]:
    """Étudie l'influence du débit de cristaux d'ensemencement."""

    points = []

    for value in values:
        inputs = replace(
            base_inputs,
            seed_crystals_kg_h=value,
        )

        points.append(
            _run_single_simulation(
                study_name="seed_crystals",
                parameter_name="seed_crystals_kg_h",
                parameter_value=value,
                inputs=inputs,
            )
        )

    return points


# ============================================================
# 13. ANALYSE DE SENSIBILITÉ COMPLÈTE
# ============================================================

def run_sensitivity_analysis(
    base_inputs: BaseCaseInputs | None = None,
    config: SensitivityConfig | None = None,
) -> SensitivityAnalysisResult:
    """
    Exécute toutes les études de sensibilité.

    Si les paramètres ne sont pas fournis explicitement :
        - le cas de référence est lu dans input_data.json ;
        - les séries de sensibilité sont lues dans scenarios.json.
    """

    if base_inputs is None:
        base_inputs = load_base_case_inputs()

    if config is None:
        config = load_sensitivity_config()

    if not isinstance(base_inputs, BaseCaseInputs):
        raise SensitivityInputError(
            "base_inputs doit être un objet BaseCaseInputs."
        )

    if not isinstance(config, SensitivityConfig):
        raise SensitivityInputError(
            "config doit être un objet SensitivityConfig."
        )

    points: list[SensitivityPoint] = []

    points.extend(
        study_number_of_effects(
            base_inputs,
            config.number_of_effects_values,
        )
    )

    points.extend(
        study_target_concentration(
            base_inputs,
            config.target_concentration_values,
        )
    )

    points.extend(
        study_crystallization_temperature(
            base_inputs,
            config.crystallization_temperature_values_C,
        )
    )

    points.extend(
        study_crystallizer_evaporation(
            base_inputs,
            config.crystallizer_evaporation_values_kg_h,
        )
    )

    points.extend(
        study_seed_crystals(
            base_inputs,
            config.seed_crystals_values_kg_h,
        )
    )

    return SensitivityAnalysisResult(
        base_inputs=base_inputs,
        configuration=config,
        points=tuple(points),
    )


# ============================================================
# 14. EXPORTATION CSV
# ============================================================

def export_sensitivity_csv(
    result: SensitivityAnalysisResult,
    filepath: str | Path = (
        "results/tables/analyse_sensitivity.csv"
    ),
) -> Path:
    """
    Exporte les résultats dans un fichier CSV.

    Le séparateur est le point-virgule pour faciliter
    l'ouverture dans Excel avec les paramètres français.
    """

    if not isinstance(result, SensitivityAnalysisResult):
        raise SensitivityExportError(
            "result doit être un SensitivityAnalysisResult."
        )

    destination = Path(filepath)

    try:
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        rows = [
            point.to_dict()
            for point in result.points
        ]

        if not rows:
            raise SensitivityExportError(
                "Aucun résultat à exporter."
            )

        with destination.open(
            mode="w",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(rows[0].keys()),
                delimiter=";",
            )

            writer.writeheader()
            writer.writerows(rows)

        return destination

    except SensitivityExportError:
        raise

    except OSError as exc:
        raise SensitivityExportError(
            f"Impossible d'exporter les résultats : {exc}"
        ) from exc


# ============================================================
# 15. RAPPORT SYNTHÉTIQUE
# ============================================================

def print_sensitivity_report(
    result: SensitivityAnalysisResult,
) -> None:
    """Affiche les résultats des études de sensibilité."""

    print("\n" + "=" * 88)
    print("SUGAR PROCESS SIMULATOR")
    print("ANALYSE DE SENSIBILITÉ")
    print("=" * 88)

    print(f"Nombre total de simulations : {result.total_simulations}")
    print(f"Simulations réussies        : {result.successful_simulations}")
    print(f"Simulations échouées        : {result.failed_simulations}")
    print(f"Taux de réussite            : {result.success_rate_percent:.2f} %")

    studies = (
        "number_of_effects",
        "target_concentration",
        "crystallization_temperature",
        "crystallizer_evaporation",
        "seed_crystals",
    )

    for study_name in studies:
        points = result.get_study(study_name)

        if not points:
            continue

        print("\n" + "-" * 88)
        print(f"ÉTUDE : {study_name.upper()}")
        print("-" * 88)

        print(
            f"{'Paramètre':>14} | "
            f"{'Eau évap.':>12} | "
            f"{'Sirop':>12} | "
            f"{'Cristaux':>12} | "
            f"{'Récup. (%)':>12} | "
            f"{'État':>10}"
        )

        print("-" * 88)

        for point in points:
            if point.status != "SUCCESS":
                print(
                    f"{point.parameter_value:14.4f} | "
                    f"SIMULATION ÉCHOUÉE : {point.error_message}"
                )
                continue

            validation_ok = (
                point.evaporator_mass_balance_closed
                and point.crystallizer_mass_balance_closed
            )

            print(
                f"{point.parameter_value:14.4f} | "
                f"{point.evaporated_water_kg_h:12.2f} | "
                f"{point.syrup_flow_kg_h:12.2f} | "
                f"{point.crystal_mass_kg_h:12.2f} | "
                f"{100 * point.sucrose_recovery:12.2f} | "
                f"{'OK' if validation_ok else 'BILAN NON FERMÉ':>10}"
            )

    print("\n" + "=" * 88)
    print("FIN DE L'ANALYSE DE SENSIBILITÉ")
    print("=" * 88)


# ============================================================
# 16. POINT D'ENTRÉE
# ============================================================

def main() -> None:
    """Lance l'analyse de sensibilité."""

    print("\nDémarrage de l'analyse de sensibilité...")

    result = run_sensitivity_analysis()

    print_sensitivity_report(result)

    if result.successful_simulations > 0:
        try:
            filepath = export_sensitivity_csv(result)

            print(
                "\nFichier CSV créé : "
                f"{filepath.resolve()}"
            )

        except SensitivityExportError as exc:
            print(f"\nAVERTISSEMENT EXPORT : {exc}")

    if result.failed_simulations:
        print(
            "\nATTENTION : certaines simulations ont échoué. "
            "Consulte les messages d'erreur avant d'interpréter "
            "les résultats."
        )


if __name__ == "__main__":
    main()
