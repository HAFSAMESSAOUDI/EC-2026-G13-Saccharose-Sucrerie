
"""
validation/energy_checks.py
===========================

Contrôles énergétiques du SUGAR PROCESS SIMULATOR.

Unités :
    Puissance : kW
    Énergie   : kJ/h
    Enthalpie : kJ/kg

Ce module vérifie les résultats du bilan énergétique
et les charges thermiques disponibles.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


class EnergyCheckError(Exception):
    """Erreur générale de validation énergétique."""


class EnergyCheckInputError(EnergyCheckError):
    """Donnée énergétique invalide."""


@dataclass(frozen=True)
class EnergyCheck:
    name: str
    passed: bool
    residual: float | None
    unit: str
    message: str

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "residual": self.residual,
            "unit": self.unit,
            "message": self.message,
        }


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise EnergyCheckInputError(
            f"{name} ne peut pas être booléen."
        )

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise EnergyCheckInputError(
            f"{name} doit être numérique."
        ) from exc

    if not math.isfinite(result):
        raise EnergyCheckInputError(
            f"{name} doit être fini."
        )

    return result


def _check(
    name: str,
    residual: float,
    tolerance: float,
    unit: str,
    message: str = "",
) -> EnergyCheck:
    residual = _finite(residual, "residual")
    tolerance = _finite(tolerance, "tolerance")

    if tolerance <= 0:
        raise EnergyCheckInputError(
            "La tolérance doit être strictement positive."
        )

    return EnergyCheck(
        name=name,
        passed=abs(residual) <= tolerance,
        residual=residual,
        unit=unit,
        message=message,
    )


def check_energy_balance(
    result: Any,
    relative_tolerance: float = 1e-6,
    absolute_tolerance_kJ_h: float = 1e-3,
) -> list[EnergyCheck]:
    """
    Vérifie un EnergyBalanceResult.

    La fermeture est évaluée avec le résidu relatif calculé
    par calculate_energy_balance(), et aussi avec le résidu
    absolu pour éviter une validation trompeuse à très faible
    échelle énergétique.
    """

    relative = _finite(relative_tolerance, "relative_tolerance")
    absolute = _finite(
        absolute_tolerance_kJ_h,
        "absolute_tolerance_kJ_h",
    )

    if relative <= 0 or absolute <= 0:
        raise EnergyCheckInputError(
            "Les tolérances doivent être positives."
        )

    checks = []

    residual = _finite(result.residual_kJ_h, "residual_kJ_h")
    relative_residual = _finite(
        result.relative_residual,
        "relative_residual",
    )

    checks.append(
        _check(
            "Bilan énergétique - Résidu absolu",
            residual,
            absolute,
            "kJ/h",
        )
    )

    checks.append(
        _check(
            "Bilan énergétique - Résidu relatif",
            relative_residual,
            relative,
            "-",
        )
    )

    # Vérification indépendante de l'équation du bilan :
    # E_in + Q_added - E_out - Q_loss - accumulation = 0.
    calculated_residual = (
        result.energy_in_kJ_h
        + result.heat_added_kJ_h
        - result.energy_out_kJ_h
        - result.heat_loss_kJ_h
        - result.accumulation_kJ_h
    )

    checks.append(
        _check(
            "Bilan énergétique - Cohérence de l'équation",
            calculated_residual - residual,
            absolute,
            "kJ/h",
        )
    )

    checks.append(
        EnergyCheck(
            name="Bilan énergétique - Indicateur de fermeture",
            passed=bool(result.closed),
            residual=relative_residual,
            unit="-",
            message=f"closed = {result.closed}",
        )
    )

    return checks


def check_evaporator_thermal_duty(
    evaporator_result: Any,
) -> list[EnergyCheck]:
    """
    Vérifie la charge thermique estimée de l'évaporateur.

    Cette fonction ne certifie pas la fermeture du bilan
    énergétique global de la batterie.
    """

    checks = []

    total_duty = evaporator_result.total_thermal_duty_kW

    if total_duty is None:
        return [
            EnergyCheck(
                name="Évaporateur - Charge thermique disponible",
                passed=False,
                residual=None,
                unit="kW",
                message="Charge thermique non calculée.",
            )
        ]

    total_duty = _finite(total_duty, "total_thermal_duty_kW")

    checks.append(
        _check(
            "Évaporateur - Charge thermique non négative",
            min(total_duty, 0.0),
            1e-12,
            "kW",
        )
    )

    effect_duties = []

    for effect in evaporator_result.effects:
        duty = _finite(
            effect.thermal_duty_kW,
            f"effect_{effect.effect_number}.thermal_duty_kW",
        )
        effect_duties.append(duty)

        checks.append(
            _check(
                f"Effet {effect.effect_number} - Charge thermique",
                min(duty, 0.0),
                1e-12,
                "kW",
            )
        )

    summed_duty = sum(effect_duties)

    checks.append(
        _check(
            "Évaporateur - Somme des charges des effets",
            summed_duty - total_duty,
            max(1e-6, abs(total_duty) * 1e-8),
            "kW",
        )
    )

    return checks


def check_power_energy_conversion(
    energy_kJ_h: float,
    power_kW: float,
    tolerance_kW: float = 1e-9,
) -> EnergyCheck:
    """Vérifie la conversion entre kJ/h et kW."""

    energy = _finite(energy_kJ_h, "energy_kJ_h")
    power = _finite(power_kW, "power_kW")

    expected_power = energy / 3600.0

    return _check(
        "Conversion énergie-puissance",
        expected_power - power,
        tolerance_kW,
        "kW",
        "Vérification de la relation P = E / 3600.",
    )


def print_energy_checks(checks: list[EnergyCheck]) -> None:
    """Affiche les résultats des contrôles énergétiques."""

    passed = sum(check.passed for check in checks)
    failed = len(checks) - passed

    print("\n" + "=" * 68)
    print("VALIDATION DES BILANS ÉNERGÉTIQUES")
    print("=" * 68)

    for check in checks:
        status = "OK" if check.passed else "ÉCHEC"
        print(f"[{status}] {check.name}")

        if check.residual is not None:
            print(
                f"       Résidu : {check.residual:.10g} "
                f"{check.unit}"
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
        "Module energy_checks.py chargé. "
        "Les contrôles nécessitent des résultats énergétiques."
    )
