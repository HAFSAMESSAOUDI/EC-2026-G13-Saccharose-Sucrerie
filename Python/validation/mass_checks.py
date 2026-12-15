
"""
validation/mass_checks.py
=========================

Contrôles des bilans massiques du SUGAR PROCESS SIMULATOR.

Unités :
    Débit massique : kg/h

Convention :
    Résiduel = entrées - sorties

Ce module vérifie les résultats des modèles sans modifier
les objets de simulation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


COMPONENTS = (
    "water",
    "sucrose",
    "reducing_sugars",
    "soluble_non_sugars",
    "insoluble_solids",
)


class MassCheckError(Exception):
    """Erreur générale de validation massique."""


class MassCheckInputError(MassCheckError):
    """Donnée massique invalide."""


@dataclass(frozen=True)
class MassCheck:
    name: str
    passed: bool
    residual_kg_h: float | None
    tolerance_kg_h: float
    message: str

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "residual_kg_h": self.residual_kg_h,
            "tolerance_kg_h": self.tolerance_kg_h,
            "message": self.message,
        }


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise MassCheckInputError(f"{name} ne peut pas être booléen.")

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise MassCheckInputError(
            f"{name} doit être numérique."
        ) from exc

    if not math.isfinite(result):
        raise MassCheckInputError(f"{name} doit être fini.")

    return result


def _nonnegative(value: Any, name: str) -> float:
    result = _finite(value, name)

    if result < 0:
        raise MassCheckInputError(
            f"{name} ne peut pas être négatif."
        )

    return result


def _make_check(
    name: str,
    residual: float,
    tolerance: float,
    message: str = "",
) -> MassCheck:
    residual = _finite(residual, "residual")
    tolerance = _nonnegative(tolerance, "tolerance")

    if tolerance == 0:
        raise MassCheckInputError(
            "La tolérance doit être strictement positive."
        )

    return MassCheck(
        name=name,
        passed=abs(residual) <= tolerance,
        residual_kg_h=residual,
        tolerance_kg_h=tolerance,
        message=message or (
            "Bilan fermé."
            if abs(residual) <= tolerance
            else "Bilan non fermé."
        ),
    )


def check_stream(stream: Any, name: str = "Flux") -> list[MassCheck]:
    """Vérifie les débits et la somme des constituants d'un flux."""

    checks = []

    component_flows = {}

    for component in COMPONENTS:
        value = _nonnegative(
            getattr(stream, component),
            f"{name}.{component}",
        )
        component_flows[component] = value

        checks.append(
            MassCheck(
                name=f"{name} - {component} non négatif",
                passed=True,
                residual_kg_h=None,
                tolerance_kg_h=0.0,
                message=f"{value:.8f} kg/h",
            )
        )

    calculated_total = sum(component_flows.values())
    declared_total = _nonnegative(
        stream.total_flow,
        f"{name}.total_flow",
    )

    checks.append(
        _make_check(
            f"{name} - Somme des constituants",
            calculated_total - declared_total,
            max(1e-8, 1e-10 * max(calculated_total, 1.0)),
            "Comparaison du débit total déclaré et de la somme "
            "des constituants.",
        )
    )

    return checks


def check_evaporator_mass_balance(
    result: Any,
    tolerance_kg_h: float = 1e-6,
) -> list[MassCheck]:
    """Vérifie les bilans massiques de la batterie d'évaporation."""

    tolerance = _nonnegative(tolerance_kg_h, "tolerance_kg_h")
    if tolerance == 0:
        raise MassCheckInputError("La tolérance doit être positive.")

    checks = []

    inlet = result.inlet
    outlet = result.outlet

    evaporated = _nonnegative(
        result.total_evaporated_water,
        "total_evaporated_water",
    )

    for component in COMPONENTS:
        inlet_value = _nonnegative(
            getattr(inlet, component),
            f"inlet.{component}",
        )
        outlet_value = _nonnegative(
            getattr(outlet, component),
            f"outlet.{component}",
        )

        expected_outlet = (
            inlet_value - evaporated
            if component == "water"
            else inlet_value
        )

        checks.append(
            _make_check(
                f"Évaporateur - Conservation {component}",
                expected_outlet - outlet_value,
                tolerance,
            )
        )

    global_residual = (
        inlet.total_flow
        - outlet.total_flow
        - evaporated
    )

    checks.append(
        _make_check(
            "Évaporateur - Bilan global",
            global_residual,
            tolerance,
        )
    )

    declared_residual = _finite(
        result.overall_mass_balance_residual,
        "overall_mass_balance_residual",
    )

    checks.append(
        _make_check(
            "Évaporateur - Résiduel déclaré",
            declared_residual,
            tolerance,
        )
    )

    for effect in result.effects:
        residual = _finite(
            effect.mass_balance_residual,
            "effect.mass_balance_residual",
        )
        checks.append(
            _make_check(
                f"Effet {effect.effect_number} - Bilan massique",
                residual,
                tolerance,
            )
        )

    checks.append(
        MassCheck(
            name="Évaporateur - Indicateur de fermeture",
            passed=bool(result.mass_balance_closed),
            residual_kg_h=None,
            tolerance_kg_h=tolerance,
            message=f"mass_balance_closed = {result.mass_balance_closed}",
        )
    )

    return checks


def check_crystallizer_mass_balance(
    result: Any,
    tolerance_kg_h: float = 1e-6,
) -> list[MassCheck]:
    """Vérifie les bilans par constituant du cristalliseur."""

    tolerance = _nonnegative(tolerance_kg_h, "tolerance_kg_h")
    if tolerance == 0:
        raise MassCheckInputError("La tolérance doit être positive.")

    checks = []

    residual_fields = {
        "water": "water_balance_residual",
        "sucrose": "sucrose_balance_residual",
        "reducing_sugars": "reducing_sugars_balance_residual",
        "soluble_non_sugars": "soluble_non_sugars_balance_residual",
        "insoluble_solids": "insoluble_solids_balance_residual",
    }

    for component, field in residual_fields.items():
        residual = _finite(
            getattr(result, field),
            field,
        )
        checks.append(
            _make_check(
                f"Cristalliseur - Bilan {component}",
                residual,
                tolerance,
            )
        )

    checks.append(
        _make_check(
            "Cristalliseur - Bilan global",
            _finite(
                result.overall_mass_residual,
                "overall_mass_residual",
            ),
            tolerance,
        )
    )

    checks.append(
        _make_check(
            "Cristalliseur - Croissance nette",
            (
                result.crystal_mass_out
                - result.seed_crystals
                - result.net_crystal_growth
            ),
            tolerance,
        )
    )

    checks.append(
        MassCheck(
            name="Cristalliseur - Indicateur de fermeture",
            passed=bool(result.mass_balance_closed),
            residual_kg_h=None,
            tolerance_kg_h=tolerance,
            message=f"mass_balance_closed = {result.mass_balance_closed}",
        )
    )

    return checks


def check_equipment_connection(
    upstream: Any,
    downstream: Any,
    tolerance_kg_h: float = 1e-6,
) -> list[MassCheck]:
    """Vérifie que la sortie d'un équipement alimente le suivant."""

    tolerance = _nonnegative(tolerance_kg_h, "tolerance_kg_h")
    if tolerance == 0:
        raise MassCheckInputError("La tolérance doit être positive.")

    checks = []

    for component in COMPONENTS:
        upstream_value = _finite(
            getattr(upstream, component),
            f"upstream.{component}",
        )
        downstream_value = _finite(
            getattr(downstream, component),
            f"downstream.{component}",
        )

        checks.append(
            _make_check(
                f"Connexion - {component}",
                upstream_value - downstream_value,
                tolerance,
            )
        )

    return checks


def print_mass_checks(checks: list[MassCheck]) -> None:
    """Affiche un rapport synthétique des contrôles massiques."""

    passed = sum(check.passed for check in checks)
    failed = len(checks) - passed

    print("\n" + "=" * 68)
    print("VALIDATION DES BILANS MASSIQUES")
    print("=" * 68)

    for check in checks:
        status = "OK" if check.passed else "ÉCHEC"
        print(f"[{status}] {check.name}")

        if check.residual_kg_h is not None:
            print(
                f"       Résiduel : "
                f"{check.residual_kg_h:.10g} kg/h"
            )

        if check.message:
            print(f"       {check.message}")

    print("-" * 68)
    print(f"Contrôles : {len(checks)}")
    print(f"Réussis   : {passed}")
    print(f"Échoués   : {failed}")
    print("=" * 68)


if __name__ == "__main__":
    print(
        "Module mass_checks.py chargé. "
        "Les contrôles nécessitent des résultats de simulation."
    )
