
"""
validation/process_checks.py
============================

Validation globale du SUGAR PROCESS SIMULATOR.

Controle :
1. Validite des flux.
2. Bilans massiques de la batterie d'evaporation.
3. Conservation des constituants.
4. Continuite evaporateur -> cristalliseur.
5. Bilans internes du cristalliseur.
6. Coherence du rendement de cristallisation.
7. Bilan massique global du procede.
8. Controles energetiques facultatifs.

Execution :
    python -m validation.process_checks

Python :
    3.11+
"""

from __future__ import annotations

import math

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


# ============================================================
# 1. EXCEPTIONS
# ============================================================

class ProcessValidationError(Exception):
    """Erreur generale de validation."""


class ProcessInputError(ProcessValidationError):
    """Donnees de validation invalides."""


# ============================================================
# 2. RESULTATS DE VALIDATION
# ============================================================

@dataclass
class CheckResult:
    name: str
    passed: bool
    message: str
    value: Optional[float] = None
    expected: Optional[float] = None
    unit: str = ""

    def to_dict(self):
        return {
            "name": self.name,
            "passed": self.passed,
            "message": self.message,
            "value": self.value,
            "expected": self.expected,
            "unit": self.unit,
        }


@dataclass
class ValidationReport:
    checks: list[CheckResult] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    timestamp: str = field(
        default_factory=lambda: datetime.now().isoformat(
            timespec="seconds"
        )
    )

    @property
    def total_checks(self):
        return len(self.checks)

    @property
    def passed_checks(self):
        return sum(check.passed for check in self.checks)

    @property
    def failed_checks(self):
        return self.total_checks - self.passed_checks

    @property
    def success_rate(self):
        if not self.checks:
            return 0.0
        return 100.0 * self.passed_checks / self.total_checks

    @property
    def is_valid(self):
        return self.failed_checks == 0

    def add(
        self,
        name,
        passed,
        message,
        value=None,
        expected=None,
        unit="",
    ):
        self.checks.append(
            CheckResult(
                name=name,
                passed=bool(passed),
                message=message,
                value=value,
                expected=expected,
                unit=unit,
            )
        )

    def warn(self, message):
        self.warnings.append(message)

    def to_dict(self):
        return {
            "timestamp": self.timestamp,
            "total_checks": self.total_checks,
            "passed_checks": self.passed_checks,
            "failed_checks": self.failed_checks,
            "success_rate": self.success_rate,
            "is_valid": self.is_valid,
            "checks": [
                check.to_dict() for check in self.checks
            ],
            "warnings": self.warnings,
        }


# ============================================================
# 3. OUTILS
# ============================================================

COMPONENTS = (
    "water",
    "sucrose",
    "reducing_sugars",
    "soluble_non_sugars",
    "insoluble_solids",
)


def _read(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)

    return getattr(obj, name, default)


def _number(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ProcessInputError(
            f"{name} doit etre numerique."
        ) from exc

    if not math.isfinite(result):
        raise ProcessInputError(
            f"{name} doit etre fini."
        )

    return result


def _component(stream, name):
    value = _read(stream, name)

    if value is None:
        raise ProcessInputError(
            f"Constituant absent : {name}"
        )

    result = _number(value, name)

    if result < 0:
        raise ProcessInputError(
            f"Debit negatif pour {name}."
        )

    return result


def _total_flow(stream):
    return sum(
        _component(stream, component)
        for component in COMPONENTS
    )


def _close(a, b, tolerance):
    return math.isclose(
        a,
        b,
        rel_tol=tolerance,
        abs_tol=tolerance,
    )


def _add_check(
    report,
    name,
    actual,
    expected,
    tolerance,
    unit="kg/h",
):
    residual = actual - expected

    report.add(
        name=name,
        passed=_close(actual, expected, tolerance),
        message=f"Residuel = {residual:.10g} {unit}",
        value=actual,
        expected=expected,
        unit=unit,
    )


# ============================================================
# 4. VALIDATION DES FLUX
# ============================================================

def check_stream(
    stream,
    name,
    report,
    tolerance,
):
    try:
        total = _total_flow(stream)

        report.add(
            f"{name} - Debit total positif",
            total > 0,
            f"Debit total = {total:.6f} kg/h",
            value=total,
            expected=0.0,
            unit="kg/h",
        )

        water = _component(stream, "water")

        soluble = sum(
            _component(stream, component)
            for component in (
                "sucrose",
                "reducing_sugars",
                "soluble_non_sugars",
            )
        )

        solution_mass = water + soluble

        if solution_mass > 0:
            concentration = soluble / solution_mass

            report.add(
                f"{name} - Concentration physique",
                0 <= concentration <= 1,
                (
                    f"Fraction de solides solubles : "
                    f"{concentration:.8f}"
                ),
                value=concentration,
                expected=1.0,
                unit="fraction",
            )

    except ProcessInputError as exc:
        report.add(
            f"{name} - Validite",
            False,
            str(exc),
        )


# ============================================================
# 5. BATTERIE D'EVAPORATION
# ============================================================

def check_evaporator(
    evaporator_result,
    report,
    tolerance,
):
    inlet = _read(evaporator_result, "inlet")
    outlet = _read(evaporator_result, "outlet")
    effects = _read(evaporator_result, "effects", [])

    if inlet is None or outlet is None:
        report.add(
            "Evaporateur - Resultat disponible",
            False,
            "Les flux entree ou sortie sont absents.",
        )
        return

    check_stream(
        inlet,
        "Entree evaporateur",
        report,
        tolerance,
    )

    check_stream(
        outlet,
        "Sortie evaporateur",
        report,
        tolerance,
    )

    try:
        evaporation = _number(
            _read(
                evaporator_result,
                "total_evaporated_water",
            ),
            "total_evaporated_water",
        )

        if evaporation < 0:
            raise ProcessInputError(
                "L'eau evaporee ne peut pas etre negative."
            )

        inlet_water = _component(inlet, "water")
        outlet_water = _component(outlet, "water")

        _add_check(
            report,
            "Evaporateur - Bilan d'eau",
            inlet_water - outlet_water,
            evaporation,
            tolerance,
        )

        _add_check(
            report,
            "Evaporateur - Bilan massique global",
            _total_flow(inlet),
            _total_flow(outlet) + evaporation,
            tolerance,
        )

        for component in COMPONENTS:

            if component == "water":
                continue

            _add_check(
                report,
                f"Evaporateur - Conservation {component}",
                _component(inlet, component),
                _component(outlet, component),
                tolerance,
            )

        report.add(
            "Evaporateur - Nombre d'effets",
            len(effects) > 0,
            f"Nombre d'effets calcules : {len(effects)}",
            value=float(len(effects)),
            expected=None,
            unit="effets",
        )

        for effect in effects:

            number = _read(effect, "effect_number", "?")

            residual = _number(
                _read(effect, "mass_balance_residual"),
                f"effect_{number}_mass_balance_residual",
            )

            report.add(
                f"Effet {number} - Fermeture massique",
                abs(residual) <= tolerance,
                f"Residuel = {residual:.10g} kg/h",
                value=residual,
                expected=0.0,
                unit="kg/h",
            )

        global_residual = _number(
            _read(
                evaporator_result,
                "overall_mass_balance_residual",
            ),
            "overall_mass_balance_residual",
        )

        report.add(
            "Evaporateur - Residuel global declare",
            abs(global_residual) <= tolerance,
            f"Residuel = {global_residual:.10g} kg/h",
            value=global_residual,
            expected=0.0,
            unit="kg/h",
        )

        declared_closed = _read(
            evaporator_result,
            "mass_balance_closed",
        )

        if declared_closed is not None:
            report.add(
                "Evaporateur - Indicateur de fermeture",
                bool(declared_closed),
                f"mass_balance_closed = {bool(declared_closed)}",
            )

        achieved = _number(
            _read(
                evaporator_result,
                "achieved_concentration",
            ),
            "achieved_concentration",
        )

        target = _number(
            _read(
                evaporator_result,
                "target_concentration",
            ),
            "target_concentration",
        )

        report.add(
            "Evaporateur - Concentration cible",
            _close(achieved, target, tolerance),
            (
                f"Concentration obtenue = {achieved:.8f} ; "
                f"cible = {target:.8f}"
            ),
            value=achieved,
            expected=target,
            unit="fraction",
        )

        for warning in _read(
            evaporator_result,
            "warnings",
            [],
        ):
            report.warn(str(warning))

    except (ProcessInputError, TypeError) as exc:
        report.add(
            "Evaporateur - Controle des resultats",
            False,
            str(exc),
        )


# ============================================================
# 6. CONTINUITE EVAPORATEUR -> CRISTALLISEUR
# ============================================================

def check_equipment_connection(
    evaporator_result,
    crystallizer_result,
    report,
    tolerance,
):
    evaporator_outlet = _read(
        evaporator_result,
        "outlet",
    )

    if evaporator_outlet is None:
        report.add(
            "Connexion entre equipements",
            False,
            "Sortie evaporateur indisponible.",
        )
        return

    for component in COMPONENTS:

        try:
            outlet_flow = _component(
                evaporator_outlet,
                component,
            )

            crystallizer_feed = _number(
                _read(
                    crystallizer_result,
                    f"feed_{component}",
                ),
                f"feed_{component}",
            )

            _add_check(
                report,
                f"Connexion - {component}",
                outlet_flow,
                crystallizer_feed,
                tolerance,
            )

        except ProcessInputError as exc:
            report.add(
                f"Connexion - {component}",
                False,
                str(exc),
            )


# ============================================================
# 7. BILANS DU CRISTALLISEUR
# ============================================================

def check_crystallizer(
    crystallizer_result,
    report,
    tolerance,
):
    residuals = {
        "global": "overall_mass_residual",
        "water": "water_balance_residual",
        "sucrose": "sucrose_balance_residual",
        "reducing_sugars": "reducing_sugars_balance_residual",
        "soluble_non_sugars": "soluble_non_sugars_balance_residual",
        "insoluble_solids": "insoluble_solids_balance_residual",
    }

    for label, attribute in residuals.items():

        value = _read(crystallizer_result, attribute)

        if value is None:
            report.warn(
                f"Residuel du bilan {label} indisponible."
            )
            continue

        try:
            residual = _number(value, attribute)

            report.add(
                f"Cristalliseur - Bilan {label}",
                abs(residual) <= tolerance,
                f"Residuel = {residual:.10g} kg/h",
                value=residual,
                expected=0.0,
                unit="kg/h",
            )

        except ProcessInputError as exc:
            report.add(
                f"Cristalliseur - Bilan {label}",
                False,
                str(exc),
            )

    closed = _read(
        crystallizer_result,
        "mass_balance_closed",
    )

    if closed is not None:
        report.add(
            "Cristalliseur - Fermeture declaree",
            bool(closed),
            f"mass_balance_closed = {bool(closed)}",
        )

    # Croissance nette des cristaux.
    crystal_mass = _read(
        crystallizer_result,
        "crystal_mass_out",
    )

    seed_mass = _read(
        crystallizer_result,
        "seed_crystals",
    )

    net_growth = _read(
        crystallizer_result,
        "net_crystal_growth",
    )

    if all(
        value is not None
        for value in (crystal_mass, seed_mass, net_growth)
    ):
        expected_growth = (
            _number(crystal_mass, "crystal_mass_out")
            - _number(seed_mass, "seed_crystals")
        )

        actual_growth = _number(
            net_growth,
            "net_crystal_growth",
        )

        _add_check(
            report,
            "Cristalliseur - Croissance nette",
            actual_growth,
            expected_growth,
            tolerance,
        )

    recovery = _read(
        crystallizer_result,
        "sucrose_recovery",
    )

    if recovery is not None:
        recovery_value = _number(
            recovery,
            "sucrose_recovery",
        )

        report.add(
            "Cristalliseur - Recuperation nette",
            recovery_value <= 1.0 + tolerance,
            f"Recuperation nette = {recovery_value * 100:.4f} %",
            value=recovery_value,
            expected=1.0,
            unit="fraction",
        )


# ============================================================
# 8. BILAN GLOBAL DU PROCEDE
# ============================================================

def check_global_process_balance(
    feed_stream,
    evaporator_result,
    crystallizer_result,
    report,
    tolerance,
):
    """
    Entrees :
        Liqueur industrielle + semences de cristallisation.

    Sorties :
        Liqueur mere + cristaux + vapeur evaporateur
        + vapeur cristalliseur.

    IMPORTANT :
        crystal_mass_out inclut les semences restantes.
        Elles sont ajoutees une seule fois aux entrees.
    """

    try:
        feed_total = _total_flow(feed_stream)

        seed_mass = _number(
            _read(
                crystallizer_result,
                "seed_crystals",
                0.0,
            ),
            "seed_crystals",
        )

        mother_liquor_mass = _number(
            _read(
                crystallizer_result,
                "mother_liquor_mass",
            ),
            "mother_liquor_mass",
        )

        crystal_mass = _number(
            _read(
                crystallizer_result,
                "crystal_mass_out",
            ),
            "crystal_mass_out",
        )

        crystallizer_vapor = _number(
            _read(
                crystallizer_result,
                "vapor_mass",
                0.0,
            ),
            "crystallizer_vapor",
        )

        evaporation = _number(
            _read(
                evaporator_result,
                "total_evaporated_water",
            ),
            "total_evaporated_water",
        )

        total_in = feed_total + seed_mass

        total_out = (
            mother_liquor_mass
            + crystal_mass
            + crystallizer_vapor
            + evaporation
        )

        _add_check(
            report,
            "Procede - Bilan massique global",
            total_in,
            total_out,
            tolerance,
        )

    except ProcessInputError as exc:
        report.add(
            "Procede - Bilan massique global",
            False,
            str(exc),
        )


# ============================================================
# 9. COHERENCE ENERGETIQUE FACULTATIVE
# ============================================================

def check_energy_data(
    evaporator_result,
    report,
):
    """
    Controle la disponibilite et la validite des resultats
    thermiques de l'evaporateur.

    Ce controle ne declare pas un bilan energetique ferme :
    le modele actuel ne resout pas encore les bilans couples.
    """

    duty = _read(
        evaporator_result,
        "total_thermal_duty_kW",
    )

    if duty is None:
        report.warn(
            "Charge thermique totale indisponible. "
            "Verifier les proprietes thermodynamiques."
        )
    else:
        try:
            duty = _number(duty, "total_thermal_duty_kW")

            report.add(
                "Energie - Charge thermique non negative",
                duty >= 0,
                f"Charge thermique estimee = {duty:.6f} kW",
                value=duty,
                expected=0.0,
                unit="kW",
            )

        except ProcessInputError as exc:
            report.add(
                "Energie - Charge thermique",
                False,
                str(exc),
            )

    report.warn(
        "La fermeture du bilan energetique global n'est pas "
        "encore certifiee : le solveur thermique couple "
        "de la batterie reste a developper."
    )


# ============================================================
# 10. FONCTION PRINCIPALE
# ============================================================

def run_process_checks(
    feed_stream,
    evaporator_result,
    crystallizer_result,
    tolerance=1e-6,
    strict=False,
):
    """
    Lance tous les controles du procede.

    Parametres
    ----------
    feed_stream:
        Flux initial de la sucrerie.

    evaporator_result:
        Objet EvaporatorResult retourne par
        calculate_evaporation_battery().

    crystallizer_result:
        Resultat retourne par calculate_crystallizer().

    tolerance:
        Tolerance numerique des controles.

    strict:
        Leve une exception si au moins un controle echoue.
    """

    tolerance = _number(tolerance, "tolerance")

    if tolerance <= 0:
        raise ProcessInputError(
            "La tolerance doit etre strictement positive."
        )

    report = ValidationReport()

    check_stream(
        feed_stream,
        "Alimentation generale",
        report,
        tolerance,
    )

    check_evaporator(
        evaporator_result,
        report,
        tolerance,
    )

    check_equipment_connection(
        evaporator_result,
        crystallizer_result,
        report,
        tolerance,
    )

    check_crystallizer(
        crystallizer_result,
        report,
        tolerance,
    )

    check_global_process_balance(
        feed_stream,
        evaporator_result,
        crystallizer_result,
        report,
        tolerance,
    )

    check_energy_data(
        evaporator_result,
        report,
    )

    if strict and not report.is_valid:
        raise ProcessValidationError(
            f"Validation echouee : "
            f"{report.failed_checks} controle(s) en echec."
        )

    return report


# ============================================================
# 11. RAPPORT
# ============================================================

def print_process_report(report):
    print()
    print("=" * 76)
    print("SUGAR PROCESS SIMULATOR")
    print("VALIDATION GLOBALE DU PROCEDE")
    print("=" * 76)

    print(f"Date : {report.timestamp}")
    print(f"Controles : {report.total_checks}")
    print(f"Reussis : {report.passed_checks}")
    print(f"Echoues : {report.failed_checks}")
    print(f"Taux de reussite : {report.success_rate:.2f} %")

    print("-" * 76)

    for check in report.checks:
        status = "OK" if check.passed else "ECHEC"

        print(f"[{status}] {check.name}")
        print(f"       {check.message}")

    if report.warnings:
        print()
        print("AVERTISSEMENTS")

        for warning in report.warnings:
            print(f"[!] {warning}")

    print("-" * 76)

    if report.is_valid:
        print("RESULTAT : CONTROLES MASSIQUES REUSSIS")
    else:
        print("RESULTAT : ECHEC DE VALIDATION")

    print("=" * 76)


# ============================================================
# 12. POINT D'ENTREE
# ============================================================

if __name__ == "__main__":
    print(
        "Le module process_checks.py doit etre appele "
        "avec les resultats reels des modeles."
    )
    print(
        "Utiliser run_process_checks(feed_stream, "
        "evaporator_result, crystallizer_result)."
    )
