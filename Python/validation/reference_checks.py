
"""
validation/reference_checks.py
===============================

Comparaison des résultats du simulateur avec des données
de référence expérimentales, bibliographiques ou industrielles.

Aucune donnée de référence n'est inventée dans ce module.

Chaque référence doit être accompagnée, si possible, de :
    - sa source bibliographique ;
    - sa valeur ;
    - son unité ;
    - ses conditions expérimentales ;
    - son incertitude.

Les comparaisons ne sont pertinentes que si les conditions
et les conventions sont compatibles.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional


class ReferenceCheckError(Exception):
    """Erreur générale de comparaison aux références."""


class ReferenceCheckInputError(ReferenceCheckError):
    """Donnée de référence invalide."""


@dataclass(frozen=True)
class ReferenceValue:
    name: str
    value: float
    unit: str
    source: str
    conditions: str = ""
    uncertainty: Optional[float] = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ReferenceCheckInputError(
                "Le nom de la référence est obligatoire."
            )

        if not self.unit.strip():
            raise ReferenceCheckInputError(
                "L'unité de référence est obligatoire."
            )

        if not self.source.strip():
            raise ReferenceCheckInputError(
                "La source de référence est obligatoire."
            )

        _finite(self.value, "reference.value")

        if self.uncertainty is not None:
            uncertainty = _finite(
                self.uncertainty,
                "reference.uncertainty",
            )
            if uncertainty < 0:
                raise ReferenceCheckInputError(
                    "L'incertitude ne peut pas être négative."
                )


@dataclass(frozen=True)
class ReferenceComparison:
    name: str
    simulated_value: float
    reference_value: float
    absolute_error: float
    relative_error_percent: Optional[float]
    tolerance_percent: float
    passed: bool
    unit: str
    source: str
    conditions: str

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "simulated_value": self.simulated_value,
            "reference_value": self.reference_value,
            "absolute_error": self.absolute_error,
            "relative_error_percent": self.relative_error_percent,
            "tolerance_percent": self.tolerance_percent,
            "passed": self.passed,
            "unit": self.unit,
            "source": self.source,
            "conditions": self.conditions,
        }


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ReferenceCheckInputError(
            f"{name} ne peut pas être booléen."
        )

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ReferenceCheckInputError(
            f"{name} doit être numérique."
        ) from exc

    if not math.isfinite(result):
        raise ReferenceCheckInputError(
            f"{name} doit être fini."
        )

    return result


def compare_with_reference(
    simulated_value: float,
    reference: ReferenceValue,
    tolerance_percent: float = 5.0,
) -> ReferenceComparison:
    """
    Compare une valeur simulée à une référence.

    Erreur absolue :
        |simulation - référence|

    Erreur relative :
        100 * |simulation - référence| / |référence|

    Si la référence est nulle, l'erreur relative n'est pas
    définie. La comparaison utilise alors l'erreur absolue
    avec une tolérance absolue nulle uniquement si les deux
    valeurs sont identiques.
    """

    simulated = _finite(simulated_value, "simulated_value")
    reference_value = _finite(
        reference.value,
        "reference.value",
    )
    tolerance = _finite(
        tolerance_percent,
        "tolerance_percent",
    )

    if tolerance < 0:
        raise ReferenceCheckInputError(
            "La tolérance ne peut pas être négative."
        )

    absolute_error = abs(simulated - reference_value)

    if reference_value != 0:
        relative_error = (
            100.0 * absolute_error / abs(reference_value)
        )
        passed = relative_error <= tolerance
    else:
        relative_error = None
        passed = absolute_error == 0.0

    return ReferenceComparison(
        name=reference.name,
        simulated_value=simulated,
        reference_value=reference_value,
        absolute_error=absolute_error,
        relative_error_percent=relative_error,
        tolerance_percent=tolerance,
        passed=passed,
        unit=reference.unit,
        source=reference.source,
        conditions=reference.conditions,
    )


def compare_many(
    simulated_values: dict[str, float],
    references: dict[str, ReferenceValue],
    tolerance_percent: float = 5.0,
) -> list[ReferenceComparison]:
    """
    Compare plusieurs résultats.

    Les clés des deux dictionnaires doivent correspondre.
    Les grandeurs absentes ne sont pas comparées.
    """

    comparisons = []

    for key, reference in references.items():
        if key not in simulated_values:
            raise ReferenceCheckInputError(
                f"Valeur simulée absente pour : {key}"
            )

        comparisons.append(
            compare_with_reference(
                simulated_value=simulated_values[key],
                reference=reference,
                tolerance_percent=tolerance_percent,
            )
        )

    return comparisons


def print_reference_report(
    comparisons: list[ReferenceComparison],
) -> None:
    """Affiche les comparaisons avec les références."""

    passed = sum(item.passed for item in comparisons)
    failed = len(comparisons) - passed

    print("\n" + "=" * 72)
    print("COMPARAISON AUX DONNÉES DE RÉFÉRENCE")
    print("=" * 72)

    if not comparisons:
        print("Aucune donnée de référence fournie.")
        print("=" * 72)
        return

    for item in comparisons:
        status = "OK" if item.passed else "ÉCART"

        print(f"\n[{status}] {item.name}")
        print(
            f"  Simulation : {item.simulated_value:.8g} "
            f"{item.unit}"
        )
        print(
            f"  Référence  : {item.reference_value:.8g} "
            f"{item.unit}"
        )
        print(
            f"  Écart absolu : {item.absolute_error:.8g} "
            f"{item.unit}"
        )

        if item.relative_error_percent is not None:
            print(
                f"  Écart relatif : "
                f"{item.relative_error_percent:.4f} %"
            )
        else:
            print("  Écart relatif : non défini (référence nulle)")

        print(
            f"  Tolérance : {item.tolerance_percent:.4f} %"
        )
        print(f"  Source : {item.source}")

        if item.conditions:
            print(f"  Conditions : {item.conditions}")

    print("\n" + "-" * 72)
    print(f"Comparaisons : {len(comparisons)}")
    print(f"Conformes    : {passed}")
    print(f"Écarts       : {failed}")
    print("=" * 72)


if __name__ == "__main__":
    print(
        "Module reference_checks.py chargé. "
        "Fournir des références documentées pour effectuer "
        "les comparaisons."
    )
