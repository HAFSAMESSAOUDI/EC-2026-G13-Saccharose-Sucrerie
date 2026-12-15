
"""
validation/crystallizer_checks.py
============================================================

Validation indépendante du modèle de cristallisation
du SUGAR PROCESS SIMULATOR.

Version : 1.0.0
Python  : 3.11+

OBJECTIFS
---------
1. Vérifier les entrées du cristalliseur.
2. Vérifier la conservation de la masse totale.
3. Vérifier les bilans par constituant.
4. Vérifier la cohérence de l'équilibre solide-liquide.
5. Vérifier la récupération du saccharose.
6. Vérifier le comportement des cristaux d'ensemencement.
7. Vérifier les deux modes du solveur.
8. Produire un rapport de validation.

IMPORTANT
---------
Les données de solubilité définies dans ce fichier sont
ARTIFICIELLES.

Elles permettent uniquement de tester les algorithmes.
Elles ne constituent pas une validation expérimentale
du modèle physique du saccharose.

Exécution depuis la racine du projet :
    python -m validation.crystallizer_checks
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose, isfinite
from typing import Callable

try:
    from ..models.solid_liquid import (
        SolubilityTable,
        SolubilityRangeError,
    )

    from ..models.crystallizer import (
        CrystallizerConfig,
        CrystallizerResult,
        calculate_crystallizer,
        CrystallizerInputError,
        CrystallizerBalanceError,
        CrystallizerSolubilityError,
    )

    from ..solvers.crystallization_solver import (
        solve_evaporation_for_target_recovery,
        solve_temperature_for_target_recovery,
        TargetNotAchievableError,
        SolverInputError,
        SolverConvergenceError,
    )

except ImportError:
    from models.solid_liquid import (
        SolubilityTable,
        SolubilityRangeError,
    )

    from models.crystallizer import (
        CrystallizerConfig,
        CrystallizerResult,
        calculate_crystallizer,
        CrystallizerInputError,
        CrystallizerBalanceError,
        CrystallizerSolubilityError,
    )

    from solvers.crystallization_solver import (
        solve_evaporation_for_target_recovery,
        solve_temperature_for_target_recovery,
        TargetNotAchievableError,
        SolverInputError,
        SolverConvergenceError,
    )


# ============================================================
# CONFIGURATION DES TESTS
# ============================================================

DEFAULT_BALANCE_TOLERANCE = 1e-7
DEFAULT_NUMERICAL_TOLERANCE = 1e-8


# ============================================================
# EXCEPTIONS
# ============================================================

class ValidationError(Exception):
    """Erreur générale de validation."""


class ValidationSuiteError(ValidationError):
    """Un ou plusieurs contrôles de validation ont échoué."""


# ============================================================
# STRUCTURES DE RÉSULTATS
# ============================================================

@dataclass(frozen=True)
class CheckResult:
    """Résultat individuel d'un contrôle."""

    name: str
    passed: bool
    message: str
    category: str


@dataclass(frozen=True)
class ValidationReport:
    """Rapport complet de validation."""

    checks: tuple[CheckResult, ...]
    total_checks: int
    passed_checks: int
    failed_checks: int
    warnings: tuple[str, ...]
    validation_passed: bool

    def to_dict(self) -> dict:
        return {
            "total_checks": self.total_checks,
            "passed_checks": self.passed_checks,
            "failed_checks": self.failed_checks,
            "validation_passed": self.validation_passed,
            "warnings": list(self.warnings),
            "checks": [
                {
                    "name": check.name,
                    "passed": check.passed,
                    "message": check.message,
                    "category": check.category,
                }
                for check in self.checks
            ],
        }


# ============================================================
# OUTILS DE VALIDATION
# ============================================================

def _assert_close(
    actual: float,
    expected: float,
    *,
    tolerance: float = DEFAULT_NUMERICAL_TOLERANCE,
    name: str = "valeur",
) -> None:
    """Vérifie l'égalité de deux valeurs numériques."""

    if not isfinite(actual):
        raise AssertionError(
            f"{name} : la valeur calculée n'est pas finie."
        )

    if not isclose(
        actual,
        expected,
        rel_tol=tolerance,
        abs_tol=tolerance,
    ):
        raise AssertionError(
            f"{name} incorrect : obtenu={actual:.12g}, "
            f"attendu={expected:.12g}, "
            f"tolérance={tolerance:.3e}."
        )


def _assert_non_negative(
    value: float,
    name: str,
    tolerance: float = DEFAULT_NUMERICAL_TOLERANCE,
) -> None:
    """Vérifie qu'une grandeur physique est positive ou nulle."""

    if not isfinite(value):
        raise AssertionError(
            f"{name} n'est pas une valeur finie."
        )

    if value < -tolerance:
        raise AssertionError(
            f"{name} est négatif : {value:.12g}."
        )


def _expect_exception(
    function: Callable,
    expected_exception: type[Exception],
    description: str,
) -> None:
    """Vérifie qu'une fonction déclenche une exception attendue."""

    try:
        function()
    except expected_exception:
        return
    except Exception as exc:
        raise AssertionError(
            f"{description} : exception incorrecte "
            f"({type(exc).__name__}) : {exc}"
        ) from exc

    raise AssertionError(
        f"{description} : aucune exception n'a été déclenchée."
    )


# ============================================================
# DONNÉES DE TEST
# ============================================================

def build_test_solubility_table() -> SolubilityTable:
    """
    Construit une table artificielle de solubilité.

    Les valeurs sont fictives et ne doivent pas être
    utilisées pour une simulation industrielle.
    """

    return SolubilityTable(
        temperatures_C=(20.0, 40.0, 60.0, 80.0),
        solubilities_kg_per_kg_water=(
            2.0,
            2.5,
            3.0,
            3.5,
        ),
    )


def build_standard_config(
    *,
    temperature_C: float = 40.0,
    pressure_MPa_abs: float = 0.020,
    evaporated_water: float = 10.0,
    seed_crystals: float = 5.0,
) -> CrystallizerConfig:
    """Configuration standard des tests."""

    return CrystallizerConfig(
        temperature_C=temperature_C,
        pressure_MPa_abs=pressure_MPa_abs,
        evaporated_water=evaporated_water,
        seed_crystals=seed_crystals,
    )


def build_standard_result() -> CrystallizerResult:
    """Résultat de référence utilisé dans plusieurs tests."""

    return calculate_crystallizer(
        feed_water=100.0,
        feed_sucrose=300.0,
        feed_reducing_sugars=5.0,
        feed_soluble_non_sugars=10.0,
        feed_insoluble_solids=0.0,
        solubility_table=build_test_solubility_table(),
        config=build_standard_config(),
    )


# ============================================================
# GROUPE 1 : VALIDATION DES ENTRÉES
# ============================================================

def check_input_validation() -> list[CheckResult]:
    """Contrôles des conditions d'entrée."""

    checks = []
    table = build_test_solubility_table()

    def test_negative_water():
        calculate_crystallizer(
            feed_water=-100.0,
            feed_sucrose=300.0,
            solubility_table=table,
            config=build_standard_config(),
        )

    def test_negative_sucrose():
        calculate_crystallizer(
            feed_water=100.0,
            feed_sucrose=-300.0,
            solubility_table=table,
            config=build_standard_config(),
        )

    def test_excessive_evaporation():
        calculate_crystallizer(
            feed_water=100.0,
            feed_sucrose=300.0,
            solubility_table=table,
            config=CrystallizerConfig(
                temperature_C=40.0,
                pressure_MPa_abs=0.020,
                evaporated_water=120.0,
            ),
        )

    def test_zero_pressure():
        CrystallizerConfig(
            temperature_C=40.0,
            pressure_MPa_abs=0.0,
        )

    def test_temperature_outside_table():
        calculate_crystallizer(
            feed_water=100.0,
            feed_sucrose=300.0,
            solubility_table=table,
            config=CrystallizerConfig(
                temperature_C=100.0,
                pressure_MPa_abs=0.020,
            ),
        )

    tests = [
        (
            "Refus d'un débit d'eau négatif",
            test_negative_water,
            CrystallizerInputError,
        ),
        (
            "Refus d'un débit de saccharose négatif",
            test_negative_sucrose,
            CrystallizerInputError,
        ),
        (
            "Refus d'une évaporation supérieure à l'eau entrante",
            test_excessive_evaporation,
            CrystallizerBalanceError,
        ),
        (
            "Refus d'une pression nulle",
            test_zero_pressure,
            CrystallizerInputError,
        ),
        (
            "Refus d'une température hors domaine expérimental",
            test_temperature_outside_table,
            CrystallizerSolubilityError,
        ),
    ]

    for name, function, exception_type in tests:
        try:
            _expect_exception(
                function,
                exception_type,
                name,
            )
            checks.append(
                CheckResult(
                    name=name,
                    passed=True,
                    message="Comportement conforme.",
                    category="Entrées",
                )
            )
        except AssertionError as exc:
            checks.append(
                CheckResult(
                    name=name,
                    passed=False,
                    message=str(exc),
                    category="Entrées",
                )
            )

    return checks


# ============================================================
# GROUPE 2 : BILANS MASSIQUES
# ============================================================

def check_mass_balances() -> list[CheckResult]:
    """Vérifie les bilans globaux et par constituant."""

    checks = []
    result = build_standard_result()

    residuals = {
        "Bilan global": result.overall_mass_residual,
        "Bilan d'eau": result.water_balance_residual,
        "Bilan de saccharose": result.sucrose_balance_residual,
        "Bilan des sucres réducteurs":
            result.reducing_sugars_balance_residual,
        "Bilan des non-sucres solubles":
            result.soluble_non_sugars_balance_residual,
        "Bilan des solides insolubles":
            result.insoluble_solids_balance_residual,
    }

    for name, residual in residuals.items():
        passed = (
            isfinite(residual)
            and abs(residual) <= DEFAULT_BALANCE_TOLERANCE
        )

        checks.append(
            CheckResult(
                name=name,
                passed=passed,
                message=(
                    f"Résidu = {residual:.3e}"
                    if passed
                    else f"Résidu hors tolérance : {residual:.3e}"
                ),
                category="Bilans massiques",
            )
        )

    # Vérification indépendante du bilan global.
    independently_calculated_input = (
        result.feed_water
        + result.feed_sucrose
        + result.feed_reducing_sugars
        + result.feed_soluble_non_sugars
        + result.feed_insoluble_solids
        + result.seed_crystals
    )

    independently_calculated_output = (
        result.mother_liquor_mass
        + result.crystal_mass_out
        + result.vapor_mass
    )

    independent_residual = (
        independently_calculated_input
        - independently_calculated_output
    )

    passed = abs(independent_residual) <= DEFAULT_BALANCE_TOLERANCE

    checks.append(
        CheckResult(
            name="Recalcul indépendant du bilan global",
            passed=passed,
            message=f"Résidu indépendant = {independent_residual:.3e}",
            category="Bilans massiques",
        )
    )

    return checks


# ============================================================
# GROUPE 3 : ÉQUILIBRE SOLIDE-LIQUIDE
# ============================================================

def check_solid_liquid_equilibrium() -> list[CheckResult]:
    """Vérifie la cohérence de l'équilibre."""

    checks = []
    result = build_standard_result()

    # --------------------------------------------------------
    # Capacité de saturation
    # --------------------------------------------------------

    expected_capacity = (
        result.solubility_kg_per_kg_water
        * result.mother_liquor_water
    )

    try:
        _assert_close(
            result.saturation_capacity,
            expected_capacity,
            name="Capacité de saturation",
        )
        checks.append(
            CheckResult(
                name="Calcul de la capacité de saturation",
                passed=True,
                message="Capacité conforme à S × masse d'eau.",
                category="Équilibre solide-liquide",
            )
        )
    except AssertionError as exc:
        checks.append(
            CheckResult(
                name="Calcul de la capacité de saturation",
                passed=False,
                message=str(exc),
                category="Équilibre solide-liquide",
            )
        )

    # --------------------------------------------------------
    # Saccharose dans la liqueur mère
    # --------------------------------------------------------

    expected_mother_sucrose = min(
        result.feed_sucrose + result.seed_crystals,
        result.saturation_capacity,
    )

    try:
        _assert_close(
            result.mother_liquor_sucrose,
            expected_mother_sucrose,
            name="Saccharose dans la liqueur mère",
        )
        checks.append(
            CheckResult(
                name="Saccharose dissous à l'équilibre",
                passed=True,
                message="Quantité dissoute conforme à la capacité.",
                category="Équilibre solide-liquide",
            )
        )
    except AssertionError as exc:
        checks.append(
            CheckResult(
                name="Saccharose dissous à l'équilibre",
                passed=False,
                message=str(exc),
                category="Équilibre solide-liquide",
            )
        )

    # --------------------------------------------------------
    # Masse de cristaux
    # --------------------------------------------------------

    expected_crystals = max(
        0.0,
        result.feed_sucrose
        + result.seed_crystals
        - result.mother_liquor_sucrose,
    )

    try:
        _assert_close(
            result.crystal_mass_out,
            expected_crystals,
            name="Masse de cristaux",
        )
        checks.append(
            CheckResult(
                name="Calcul de la masse de cristaux",
                passed=True,
                message="Masse conforme au bilan de saccharose.",
                category="Équilibre solide-liquide",
            )
        )
    except AssertionError as exc:
        checks.append(
            CheckResult(
                name="Calcul de la masse de cristaux",
                passed=False,
                message=str(exc),
                category="Équilibre solide-liquide",
            )
        )

    # --------------------------------------------------------
    # Liqueur mère saturée en présence de cristaux
    # --------------------------------------------------------

    if result.crystal_mass_out > 0:
        actual_concentration = (
            result.mother_liquor_sucrose
            / result.mother_liquor_water
        )

        try:
            _assert_close(
                actual_concentration,
                result.solubility_kg_per_kg_water,
                name="Concentration de la liqueur mère",
            )
            passed = True
            message = "Liqueur mère saturée."
        except AssertionError as exc:
            passed = False
            message = str(exc)
    else:
        passed = (
            result.mother_liquor_sucrose
            <= result.saturation_capacity
            + DEFAULT_NUMERICAL_TOLERANCE
        )
        message = (
            "Absence de cristaux : la liqueur mère ne dépasse "
            "pas la capacité de saturation."
        )

    checks.append(
        CheckResult(
            name="Cohérence de la saturation de la liqueur mère",
            passed=passed,
            message=message,
            category="Équilibre solide-liquide",
        )
    )

    # --------------------------------------------------------
    # Grandeurs positives
    # --------------------------------------------------------

    non_negative_quantities = {
        "Eau dans la liqueur mère": result.mother_liquor_water,
        "Saccharose dans la liqueur mère": result.mother_liquor_sucrose,
        "Cristaux en sortie": result.crystal_mass_out,
        "Vapeur produite": result.vapor_mass,
        "Masse de liqueur mère": result.mother_liquor_mass,
    }

    for name, value in non_negative_quantities.items():
        try:
            _assert_non_negative(value, name)
            passed = True
            message = f"Valeur = {value:.6f}"
        except AssertionError as exc:
            passed = False
            message = str(exc)

        checks.append(
            CheckResult(
                name=f"Positivité : {name}",
                passed=passed,
                message=message,
                category="Équilibre solide-liquide",
            )
        )

    return checks


# ============================================================
# GROUPE 4 : RÉCUPÉRATION ET ENSEMENCEMENT
# ============================================================

def check_crystallization_performance() -> list[CheckResult]:
    """Vérifie les performances de cristallisation."""

    checks = []
    table = build_test_solubility_table()

    # --------------------------------------------------------
    # Cas de cristallisation avec croissance
    # --------------------------------------------------------

    growth_result = build_standard_result()

    expected_growth = (
        growth_result.crystal_mass_out
        - growth_result.seed_crystals
    )

    try:
        _assert_close(
            growth_result.net_crystal_growth,
            expected_growth,
            name="Croissance nette",
        )
        passed = True
        message = "Croissance nette correctement calculée."
    except AssertionError as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Calcul de la croissance nette",
            passed=passed,
            message=message,
            category="Performances",
        )
    )

    # --------------------------------------------------------
    # Récupération nette
    # --------------------------------------------------------

    expected_recovery = (
        growth_result.net_crystal_growth
        / growth_result.feed_sucrose
    )

    try:
        _assert_close(
            growth_result.sucrose_recovery,
            expected_recovery,
            name="Récupération nette",
        )
        passed = True
        message = (
            f"Récupération = "
            f"{growth_result.sucrose_recovery * 100:.4f} %"
        )
    except AssertionError as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Calcul de la récupération nette",
            passed=passed,
            message=message,
            category="Performances",
        )
    )

    # --------------------------------------------------------
    # Dissolution des semences
    # --------------------------------------------------------

    dissolution_result = calculate_crystallizer(
        feed_water=100.0,
        feed_sucrose=100.0,
        solubility_table=table,
        config=CrystallizerConfig(
            temperature_C=40.0,
            pressure_MPa_abs=0.020,
            seed_crystals=10.0,
        ),
    )

    passed = (
        dissolution_result.crystal_mass_out == 0.0
        and dissolution_result.net_crystal_growth == -10.0
        and dissolution_result.saturation_state == "seed_dissolution"
    )

    checks.append(
        CheckResult(
            name="Détection de la dissolution des semences",
            passed=passed,
            message=(
                "La dissolution nette des semences est correctement "
                "identifiée."
                if passed
                else "La dissolution des semences est mal calculée."
            ),
            category="Performances",
        )
    )

    # --------------------------------------------------------
    # Solution non saturée sans semences
    # --------------------------------------------------------

    undersaturated_result = calculate_crystallizer(
        feed_water=100.0,
        feed_sucrose=100.0,
        solubility_table=table,
        config=CrystallizerConfig(
            temperature_C=40.0,
            pressure_MPa_abs=0.020,
        ),
    )

    passed = (
        undersaturated_result.crystal_mass_out == 0.0
        and undersaturated_result.saturation_state == "no_crystals"
    )

    checks.append(
        CheckResult(
            name="Absence de cristaux en solution non saturée",
            passed=passed,
            message=(
                "Aucun cristal n'est produit en solution non saturée."
                if passed
                else "Production de cristaux incohérente."
            ),
            category="Performances",
        )
    )

    # --------------------------------------------------------
    # Fraction massique des cristaux
    # --------------------------------------------------------

    expected_fraction = (
        growth_result.crystal_mass_out
        / (
            growth_result.crystal_mass_out
            + growth_result.mother_liquor_mass
        )
    )

    try:
        _assert_close(
            growth_result.crystal_mass_fraction_in_mother_and_crystals,
            expected_fraction,
            name="Fraction massique des cristaux",
        )
        passed = True
        message = "Fraction calculée sans inclure la vapeur."
    except AssertionError as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Fraction massique des cristaux",
            passed=passed,
            message=message,
            category="Performances",
        )
    )

    return checks


# ============================================================
# GROUPE 5 : VALIDATION DU SOLVEUR
# ============================================================

def check_crystallization_solver() -> list[CheckResult]:
    """Vérifie les deux modes de résolution."""

    checks = []
    table = build_test_solubility_table()

    # --------------------------------------------------------
    # Solveur d'évaporation
    # --------------------------------------------------------

    try:
        evaporation_result = solve_evaporation_for_target_recovery(
            feed_water=100.0,
            feed_sucrose=300.0,
            target_recovery=0.25,
            temperature_C=40.0,
            pressure_MPa_abs=0.020,
            solubility_table=table,
            seed_crystals=5.0,
        )

        _assert_close(
            evaporation_result.evaporated_water,
            10.0,
            name="Eau évaporée par le solveur",
        )

        _assert_close(
            evaporation_result.achieved_recovery,
            0.25,
            name="Récupération du solveur d'évaporation",
        )

        passed = evaporation_result.converged
        message = (
            "Le solveur retrouve 10 kg/h d'eau évaporée "
            "pour une récupération cible de 25 %."
        )

    except Exception as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Solveur de débit d'évaporation",
            passed=passed,
            message=message,
            category="Solveur",
        )
    )

    # --------------------------------------------------------
    # Solveur de température
    # --------------------------------------------------------

    try:
        temperature_result = solve_temperature_for_target_recovery(
            feed_water=100.0,
            feed_sucrose=300.0,
            target_recovery=0.25,
            evaporated_water=10.0,
            pressure_MPa_abs=0.020,
            solubility_table=table,
            seed_crystals=5.0,
        )

        _assert_close(
            temperature_result.temperature_C,
            40.0,
            tolerance=1e-6,
            name="Température du solveur",
        )

        _assert_close(
            temperature_result.achieved_recovery,
            0.25,
            name="Récupération du solveur de température",
        )

        passed = temperature_result.converged
        message = (
            "Le solveur retrouve 40 °C pour une récupération "
            "cible de 25 %."
        )

    except Exception as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Solveur de température",
            passed=passed,
            message=message,
            category="Solveur",
        )
    )

    # --------------------------------------------------------
    # Objectif impossible
    # --------------------------------------------------------

    def impossible_target():
        solve_temperature_for_target_recovery(
            feed_water=100.0,
            feed_sucrose=1000.0,
            target_recovery=0.50,
            evaporated_water=0.0,
            pressure_MPa_abs=0.020,
            solubility_table=table,
        )

    try:
        _expect_exception(
            impossible_target,
            TargetNotAchievableError,
            "Refus d'une cible hors domaine",
        )
        passed = True
        message = "La cible irréalisable est correctement refusée."
    except AssertionError as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Refus d'un objectif irréalisable",
            passed=passed,
            message=message,
            category="Solveur",
        )
    )

    # --------------------------------------------------------
    # Récupération invalide
    # --------------------------------------------------------

    def invalid_recovery():
        solve_evaporation_for_target_recovery(
            feed_water=100.0,
            feed_sucrose=300.0,
            target_recovery=1.0,
            temperature_C=40.0,
            pressure_MPa_abs=0.020,
            solubility_table=table,
        )

    try:
        _expect_exception(
            invalid_recovery,
            SolverInputError,
            "Refus d'une récupération égale à 100 %",
        )
        passed = True
        message = "La récupération égale à 100 % est refusée."
    except AssertionError as exc:
        passed = False
        message = str(exc)

    checks.append(
        CheckResult(
            name="Validation de la récupération cible",
            passed=passed,
            message=message,
            category="Solveur",
        )
    )

    return checks


# ============================================================
# EXÉCUTION DE LA SUITE DE VALIDATION
# ============================================================

def run_crystallizer_validation(
    *,
    strict: bool = False,
) -> ValidationReport:
    """
    Exécute tous les groupes de validation.

    strict=True :
        Déclenche ValidationSuiteError si au moins un test échoue.

    Retour :
        ValidationReport
    """

    all_checks: list[CheckResult] = []

    all_checks.extend(check_input_validation())
    all_checks.extend(check_mass_balances())
    all_checks.extend(check_solid_liquid_equilibrium())
    all_checks.extend(check_crystallization_performance())
    all_checks.extend(check_crystallization_solver())

    total = len(all_checks)
    passed = sum(check.passed for check in all_checks)
    failed = total - passed

    warnings = (
        "Les données de solubilité des tests sont artificielles.",
        "La validation numérique ne constitue pas une validation expérimentale.",
        "La pression est une condition enregistrée ; elle ne calcule pas "
        "encore l'évaporation.",
        "Le modèle ne comprend pas encore la cinétique de cristallisation.",
        "L'effet des impuretés sur la solubilité n'est pas modélisé.",
        "Aucun bilan énergétique du cristalliseur n'est encore réalisé.",
    )

    report = ValidationReport(
        checks=tuple(all_checks),
        total_checks=total,
        passed_checks=passed,
        failed_checks=failed,
        warnings=warnings,
        validation_passed=(failed == 0),
    )

    if strict and failed > 0:
        failed_names = [
            check.name
            for check in all_checks
            if not check.passed
        ]

        raise ValidationSuiteError(
            f"{failed} contrôle(s) en échec : "
            + "; ".join(failed_names)
        )

    return report


# ============================================================
# AFFICHAGE DU RAPPORT
# ============================================================

def print_validation_report(
    report: ValidationReport,
) -> None:
    """Affiche les résultats détaillés."""

    print("\n" + "=" * 78)
    print("SUGAR PROCESS SIMULATOR")
    print("VALIDATION DU MODÈLE DE CRISTALLISATION")
    print("=" * 78)

    categories = [
        "Entrées",
        "Bilans massiques",
        "Équilibre solide-liquide",
        "Performances",
        "Solveur",
    ]

    for category in categories:
        category_checks = [
            check
            for check in report.checks
            if check.category == category
        ]

        if not category_checks:
            continue

        print(f"\n{category.upper()}")
        print("-" * 78)

        for check in category_checks:
            status = "RÉUSSI" if check.passed else "ÉCHEC"

            print(f"[{status}] {check.name}")
            print(f"         {check.message}")

    print("\nSYNTHÈSE")
    print("-" * 78)
    print(f"Nombre total de contrôles : {report.total_checks}")
    print(f"Contrôles réussis         : {report.passed_checks}")
    print(f"Contrôles échoués         : {report.failed_checks}")

    print(
        "Résultat                  : "
        + (
            "VALIDATION NUMÉRIQUE RÉUSSIE"
            if report.validation_passed
            else "VALIDATION NUMÉRIQUE ÉCHOUÉE"
        )
    )

    print("\nAVERTISSEMENTS SCIENTIFIQUES")
    print("-" * 78)

    for warning in report.warnings:
        print(f"- {warning}")

    print("=" * 78)


# ============================================================
# POINT D'ENTRÉE
# ============================================================

def main() -> None:
    """Lance la suite complète de validation."""

    report = run_crystallizer_validation(strict=False)
    print_validation_report(report)

    if not report.validation_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
