
"""
validation/unit_checks.py
=========================

Contrôles de cohérence des unités du SUGAR PROCESS SIMULATOR.

Conventions du projet :
    Débit massique       : kg/h
    Température          : °C
    Pression absolue     : MPa
    Enthalpie spécifique : kJ/kg
    Énergie              : kJ/h
    Puissance            : kW
    Masse volumique      : kg/m3
    Chaleur spécifique   : kJ/(kg.K)
    Coefficient U        : W/(m2.K)
    Surface              : m2
    Écart de température : K

Ce module contrôle les valeurs et les conversions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


class UnitCheckError(Exception):
    """Erreur générale de contrôle des unités."""


class UnitCheckInputError(UnitCheckError):
    """Valeur ou unité invalide."""


@dataclass(frozen=True)
class UnitCheck:
    name: str
    passed: bool
    value: float | None
    unit: str
    message: str

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "value": self.value,
            "unit": self.unit,
            "message": self.message,
        }


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise UnitCheckInputError(
            f"{name} ne peut pas être booléen."
        )

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise UnitCheckInputError(
            f"{name} doit être numérique."
        ) from exc

    if not math.isfinite(result):
        raise UnitCheckInputError(
            f"{name} doit être fini."
        )

    return result


def _positive(
    value: Any,
    name: str,
    unit: str,
    allow_zero: bool = False,
) -> UnitCheck:
    number = _finite(value, name)

    passed = number >= 0 if allow_zero else number > 0

    condition = (
        "doit être positif ou nul"
        if allow_zero
        else "doit être strictement positif"
    )

    return UnitCheck(
        name=name,
        passed=passed,
        value=number,
        unit=unit,
        message=(
            "Valeur admissible."
            if passed
            else f"La grandeur {condition}."
        ),
    )


def check_mass_flow(value: Any, name: str = "Débit massique") -> UnitCheck:
    return _positive(value, name, "kg/h", allow_zero=True)


def check_temperature(
    value: Any,
    name: str = "Température",
) -> UnitCheck:
    number = _finite(value, name)
    passed = number > -273.15

    return UnitCheck(
        name=name,
        passed=passed,
        value=number,
        unit="°C",
        message=(
            "Température supérieure au zéro absolu."
            if passed
            else "Température inférieure ou égale au zéro absolu."
        ),
    )


def check_absolute_pressure(
    value: Any,
    name: str = "Pression absolue",
) -> UnitCheck:
    return _positive(value, name, "MPa abs")


def check_specific_enthalpy(
    value: Any,
    name: str = "Enthalpie spécifique",
) -> UnitCheck:
    number = _finite(value, name)

    # Une enthalpie peut être négative selon la référence choisie.
    return UnitCheck(
        name=name,
        passed=True,
        value=number,
        unit="kJ/kg",
        message="Valeur finie ; le signe dépend de l'état de référence.",
    )


def check_specific_heat_capacity(
    value: Any,
    name: str = "Chaleur spécifique",
) -> UnitCheck:
    return _positive(value, name, "kJ/(kg.K)")


def check_power(
    value: Any,
    name: str = "Puissance",
) -> UnitCheck:
    return _positive(value, name, "kW", allow_zero=True)


def check_energy(
    value: Any,
    name: str = "Énergie",
) -> UnitCheck:
    return _positive(value, name, "kJ/h")


def check_density(
    value: Any,
    name: str = "Masse volumique",
) -> UnitCheck:
    return _positive(value, name, "kg/m3")


def check_temperature_difference(
    value: Any,
    name: str = "Écart de température",
) -> UnitCheck:
    return _positive(value, name, "K", allow_zero=True)


def check_energy_conversion(
    energy_kJ_h: float,
    power_kW: float,
    tolerance: float = 1e-9,
) -> UnitCheck:
    """
    Vérifie :
        P(kW) = E(kJ/h) / 3600
    """

    energy = _finite(energy_kJ_h, "energy_kJ_h")
    power = _finite(power_kW, "power_kW")
    tolerance = _finite(tolerance, "tolerance")

    if tolerance <= 0:
        raise UnitCheckInputError(
            "La tolérance doit être strictement positive."
        )

    calculated_power = energy / 3600.0
    residual = calculated_power - power
    passed = abs(residual) <= tolerance

    return UnitCheck(
        name="Conversion kJ/h vers kW",
        passed=passed,
        value=residual,
        unit="kW",
        message=(
            "Conversion cohérente."
            if passed
            else "Incohérence dans la conversion énergie-puissance."
        ),
    )


def check_pressure_conversion(
    pressure_bar: float,
    pressure_MPa: float,
    tolerance_MPa: float = 1e-10,
) -> UnitCheck:
    """
    Vérifie :
        1 bar = 0.1 MPa
    """

    bar = _finite(pressure_bar, "pressure_bar")
    mpa = _finite(pressure_MPa, "pressure_MPa")
    tolerance = _finite(tolerance_MPa, "tolerance_MPa")

    if bar <= 0 or mpa <= 0 or tolerance <= 0:
        raise UnitCheckInputError(
            "Pressions et tolérance doivent être positives."
        )

    residual = bar * 0.1 - mpa
    passed = abs(residual) <= tolerance

    return UnitCheck(
        name="Conversion bar vers MPa",
        passed=passed,
        value=residual,
        unit="MPa",
        message=(
            "Conversion cohérente."
            if passed
            else "Incohérence : 1 bar doit correspondre à 0.1 MPa."
        ),
    )


def run_unit_checks() -> list[UnitCheck]:
    """Exécute les contrôles des conversions fondamentales."""

    return [
        check_energy_conversion(
            energy_kJ_h=3600.0,
            power_kW=1.0,
        ),
        check_pressure_conversion(
            pressure_bar=2.0,
            pressure_MPa=0.2,
        ),
        check_temperature(25.0),
        check_absolute_pressure(0.020),
        check_mass_flow(1000.0),
        check_specific_enthalpy(2500.0),
        check_specific_heat_capacity(4.18),
        check_power(100.0),
        check_energy(360000.0),
        check_density(998.0),
        check_temperature_difference(10.0),
    ]


def print_unit_checks(checks: list[UnitCheck]) -> None:
    """Affiche le rapport des contrôles d'unités."""

    passed = sum(check.passed for check in checks)
    failed = len(checks) - passed

    print("\n" + "=" * 68)
    print("VALIDATION DES UNITÉS")
    print("=" * 68)

    for check in checks:
        status = "OK" if check.passed else "ÉCHEC"
        print(f"[{status}] {check.name}")

        if check.value is not None:
            print(f"       Valeur : {check.value} {check.unit}")

        print(f"       {check.message}")

    print("-" * 68)
    print(f"Contrôles : {len(checks)}")
    print(f"Réussis   : {passed}")
    print(f"Échoués   : {failed}")
    print("=" * 68)


if __name__ == "__main__":
    print_unit_checks(run_unit_checks())
