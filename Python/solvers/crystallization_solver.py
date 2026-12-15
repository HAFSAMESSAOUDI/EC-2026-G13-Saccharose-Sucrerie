
"""
solvers/crystallization_solver.py
============================================================

Solveur du procédé de cristallisation du saccharose.

Projet :
    SUGAR PROCESS SIMULATOR

Version :
    1.0.0

Python :
    3.11+

OBJECTIFS
---------
1. Déterminer le débit d'eau à évaporer pour atteindre
   une récupération cible à température fixée.

2. Déterminer la température de cristallisation pour
   atteindre une récupération cible à débit d'évaporation fixé.

3. Vérifier les conditions opératoires calculées avec
   le modèle de cristalliseur.

4. Vérifier les bilans massiques et la récupération obtenue.

MÉTHODES
--------
- Résolution analytique pour le débit d'eau à évaporer.
- Dichotomie pour la recherche de température.
- Contrôle du domaine expérimental de solubilité.
- Vérification finale avec calculate_crystallizer().

CONVENTIONS
-----------
Débits : kg/h
Température : °C
Pression : MPa absolus
Solubilité : kg saccharose / kg eau

LIMITES
-------
Ce solveur repose sur le modèle d'équilibre solide-liquide
simplifié de solid_liquid.py.

Il ne calcule pas :
- la cinétique de nucléation ;
- la vitesse de croissance ;
- la granulométrie ;
- la consommation énergétique ;
- l'effet quantitatif des impuretés sur la solubilité.

La récupération est définie par :

    R = croissance nette des cristaux / saccharose entrant

Les cristaux d'ensemencement ne sont donc pas comptés
comme une production nouvelle.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

try:
    from ..models.solid_liquid import (
        SolubilityTable,
        calculate_solubility,
        SolubilityRangeError,
        SolidLiquidError,
    )

    from ..models.crystallizer import (
        CrystallizerConfig,
        CrystallizerResult,
        calculate_crystallizer,
        CrystallizerError,
    )

except ImportError:
    # Compatibilité avec une exécution directe depuis
    # la racine du projet.
    from models.solid_liquid import (
        SolubilityTable,
        calculate_solubility,
        SolubilityRangeError,
        SolidLiquidError,
    )

    from models.crystallizer import (
        CrystallizerConfig,
        CrystallizerResult,
        calculate_crystallizer,
        CrystallizerError,
    )


# ============================================================
# EXCEPTIONS
# ============================================================

class CrystallizationSolverError(Exception):
    """Erreur générale du solveur de cristallisation."""


class SolverInputError(CrystallizationSolverError):
    """Paramètres d'entrée invalides."""


class SolverConvergenceError(CrystallizationSolverError):
    """La méthode numérique n'a pas convergé."""


class TargetNotAchievableError(CrystallizationSolverError):
    """L'objectif demandé est impossible dans le domaine étudié."""


# ============================================================
# VALIDATION
# ============================================================

def _finite_number(value: float, name: str) -> float:
    """Vérifie qu'une valeur est numérique et finie."""
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise SolverInputError(
            f"{name} doit être une valeur numérique."
        ) from exc

    if not isfinite(result):
        raise SolverInputError(
            f"{name} doit être une valeur finie."
        )

    return result


def _non_negative(value: float, name: str) -> float:
    result = _finite_number(value, name)

    if result < 0:
        raise SolverInputError(
            f"{name} doit être positif ou nul."
        )

    return result


def _positive(value: float, name: str) -> float:
    result = _finite_number(value, name)

    if result <= 0:
        raise SolverInputError(
            f"{name} doit être strictement positif."
        )

    return result


def _validate_recovery(value: float) -> float:
    """
    Vérifie que la récupération cible est comprise
    entre 0 et 1, sans inclure 100 %.

    Une récupération exactement égale à 100 % demanderait
    une concentration résiduelle nulle dans la liqueur mère,
    ce qui n'est pas réalisable avec une solubilité positive
    et une quantité d'eau strictement positive.
    """
    recovery = _finite_number(
        value,
        "Récupération cible",
    )

    if not 0.0 <= recovery < 1.0:
        raise SolverInputError(
            "La récupération cible doit être comprise "
            "entre 0 et 1, sans atteindre 1."
        )

    return recovery


# ============================================================
# RÉSULTAT DU SOLVEUR
# ============================================================

@dataclass(frozen=True)
class CrystallizationSolveResult:
    """Résultat d'une résolution de cristallisation."""

    method: str

    target_recovery: float
    achieved_recovery: float
    recovery_error: float

    temperature_C: float
    pressure_MPa_abs: float
    evaporated_water: float

    iterations: int
    converged: bool

    crystallizer_result: CrystallizerResult

    def to_dict(self) -> dict:
        """Retourne les résultats sous forme de dictionnaire."""
        return {
            "method": self.method,
            "target_recovery": self.target_recovery,
            "achieved_recovery": self.achieved_recovery,
            "recovery_error": self.recovery_error,
            "temperature_C": self.temperature_C,
            "pressure_MPa_abs": self.pressure_MPa_abs,
            "evaporated_water": self.evaporated_water,
            "iterations": self.iterations,
            "converged": self.converged,
            "crystallizer_result":
                self.crystallizer_result.to_dict(),
        }


# ============================================================
# OUTILS INTERNES
# ============================================================

def _calculate_final_result(
    *,
    method: str,
    target_recovery: float,
    temperature_C: float,
    pressure_MPa_abs: float,
    evaporated_water: float,
    feed_water: float,
    feed_sucrose: float,
    feed_reducing_sugars: float,
    feed_soluble_non_sugars: float,
    feed_insoluble_solids: float,
    seed_crystals: float,
    solubility_table: SolubilityTable,
    recovery_tolerance: float,
    iterations: int,
) -> CrystallizationSolveResult:
    """Exécute le cristalliseur et vérifie la récupération."""

    config = CrystallizerConfig(
        temperature_C=temperature_C,
        pressure_MPa_abs=pressure_MPa_abs,
        evaporated_water=evaporated_water,
        seed_crystals=seed_crystals,
    )

    try:
        result = calculate_crystallizer(
            feed_water=feed_water,
            feed_sucrose=feed_sucrose,
            feed_reducing_sugars=feed_reducing_sugars,
            feed_soluble_non_sugars=feed_soluble_non_sugars,
            feed_insoluble_solids=feed_insoluble_solids,
            solubility_table=solubility_table,
            config=config,
        )
    except CrystallizerError as exc:
        raise CrystallizationSolverError(
            f"Échec du calcul du cristalliseur : {exc}"
        ) from exc

    achieved = result.sucrose_recovery
    error = achieved - target_recovery

    converged = abs(error) <= recovery_tolerance

    if not converged:
        raise SolverConvergenceError(
            "La récupération calculée ne correspond pas à "
            f"la cible. Cible={target_recovery:.8f}, "
            f"obtenue={achieved:.8f}, erreur={error:.3e}."
        )

    return CrystallizationSolveResult(
        method=method,
        target_recovery=target_recovery,
        achieved_recovery=achieved,
        recovery_error=error,
        temperature_C=temperature_C,
        pressure_MPa_abs=pressure_MPa_abs,
        evaporated_water=evaporated_water,
        iterations=iterations,
        converged=converged,
        crystallizer_result=result,
    )


def _validate_feed(
    feed_water: float,
    feed_sucrose: float,
    feed_reducing_sugars: float,
    feed_soluble_non_sugars: float,
    feed_insoluble_solids: float,
) -> tuple[float, float, float, float, float]:
    """Valide les débits d'alimentation."""

    water = _positive(feed_water, "Débit d'eau")
    sucrose = _positive(feed_sucrose, "Débit de saccharose")

    reducing = _non_negative(
        feed_reducing_sugars,
        "Débit de sucres réducteurs",
    )

    non_sugars = _non_negative(
        feed_soluble_non_sugars,
        "Débit de non-sucres solubles",
    )

    insolubles = _non_negative(
        feed_insoluble_solids,
        "Débit de solides insolubles",
    )

    return water, sucrose, reducing, non_sugars, insolubles


def _validate_table(
    table: SolubilityTable,
) -> None:
    """Vérifie la table de solubilité."""
    if not isinstance(table, SolubilityTable):
        raise SolverInputError(
            "solubility_table doit être un objet SolubilityTable."
        )


# ============================================================
# SOLVEUR 1 : DÉBIT D'EAU À ÉVAPORER
# ============================================================

def solve_evaporation_for_target_recovery(
    *,
    feed_water: float,
    feed_sucrose: float,
    target_recovery: float,
    temperature_C: float,
    pressure_MPa_abs: float,
    solubility_table: SolubilityTable,
    seed_crystals: float = 0.0,
    feed_reducing_sugars: float = 0.0,
    feed_soluble_non_sugars: float = 0.0,
    feed_insoluble_solids: float = 0.0,
    recovery_tolerance: float = 1e-8,
) -> CrystallizationSolveResult:
    """
    Détermine analytiquement le débit d'eau à évaporer.

    La récupération cible est atteinte en imposant :

        R = 1 - (S_eq * W_final / m_sucrose)

    Donc :

        W_final = m_sucrose * (1 - R) / S_eq

    Et :

        W_evaporated = W_initial - W_final

    où :
        S_eq = solubilité à la température choisie.

    Cette résolution est valable dans le cadre du modèle
    d'équilibre utilisé par crystallizer.py.
    """

    water, sucrose, reducing, non_sugars, insolubles = (
        _validate_feed(
            feed_water,
            feed_sucrose,
            feed_reducing_sugars,
            feed_soluble_non_sugars,
            feed_insoluble_solids,
        )
    )

    _validate_table(solubility_table)

    recovery = _validate_recovery(target_recovery)

    temperature = _finite_number(
        temperature_C,
        "Température",
    )

    pressure = _positive(
        pressure_MPa_abs,
        "Pression absolue",
    )

    seeds = _non_negative(
        seed_crystals,
        "Cristaux d'ensemencement",
    )

    tolerance = _positive(
        recovery_tolerance,
        "Tolérance de récupération",
    )

    try:
        solubility_result = calculate_solubility(
            temperature_C=temperature,
            table=solubility_table,
        )
    except SolidLiquidError as exc:
        raise TargetNotAchievableError(
            f"Solubilité indisponible à {temperature:.3f} °C : {exc}"
        ) from exc

    solubility = (
        solubility_result.solubility_kg_per_kg_water
    )

    # Masse de saccharose devant rester dissoute
    # pour atteindre la récupération demandée.
    target_mother_sucrose = sucrose * (1.0 - recovery)

    # Quantité d'eau nécessaire pour dissoudre
    # cette masse de saccharose à saturation.
    required_final_water = target_mother_sucrose / solubility

    required_evaporation = water - required_final_water

    if required_evaporation < -1e-10:
        raise TargetNotAchievableError(
            "La récupération cible nécessiterait un ajout d'eau "
            "au lieu d'une évaporation. La température choisie "
            "et la composition de l'alimentation ne permettent "
            "pas d'atteindre cette cible par évaporation seule."
        )

    required_evaporation = max(0.0, required_evaporation)

    if required_evaporation >= water:
        raise TargetNotAchievableError(
            "La quantité d'eau à évaporer laisserait une quantité "
            "d'eau nulle ou négative."
        )

    return _calculate_final_result(
        method="analytical_evaporation",
        target_recovery=recovery,
        temperature_C=temperature,
        pressure_MPa_abs=pressure,
        evaporated_water=required_evaporation,
        feed_water=water,
        feed_sucrose=sucrose,
        feed_reducing_sugars=reducing,
        feed_soluble_non_sugars=non_sugars,
        feed_insoluble_solids=insolubles,
        seed_crystals=seeds,
        solubility_table=solubility_table,
        recovery_tolerance=tolerance,
        iterations=1,
    )


# ============================================================
# SOLVEUR 2 : TEMPÉRATURE DE CRISTALLISATION
# ============================================================

def solve_temperature_for_target_recovery(
    *,
    feed_water: float,
    feed_sucrose: float,
    target_recovery: float,
    evaporated_water: float,
    pressure_MPa_abs: float,
    solubility_table: SolubilityTable,
    seed_crystals: float = 0.0,
    feed_reducing_sugars: float = 0.0,
    feed_soluble_non_sugars: float = 0.0,
    feed_insoluble_solids: float = 0.0,
    recovery_tolerance: float = 1e-8,
    max_iterations: int = 200,
) -> CrystallizationSolveResult:
    """
    Recherche la température nécessaire pour atteindre
    une récupération cible à évaporation fixée.

    La relation d'équilibre donne :

        S_required = m_sucrose * (1 - R) / W_final

    Le solveur recherche la température pour laquelle :

        S(T) = S_required

    La table de solubilité doit être strictement croissante
    avec la température afin de garantir l'unicité de la
    solution dans le domaine étudié.

    La recherche est réalisée par dichotomie.
    """

    water, sucrose, reducing, non_sugars, insolubles = (
        _validate_feed(
            feed_water,
            feed_sucrose,
            feed_reducing_sugars,
            feed_soluble_non_sugars,
            feed_insoluble_solids,
        )
    )

    _validate_table(solubility_table)

    recovery = _validate_recovery(target_recovery)

    evaporation = _non_negative(
        evaporated_water,
        "Débit d'eau évaporé",
    )

    pressure = _positive(
        pressure_MPa_abs,
        "Pression absolue",
    )

    seeds = _non_negative(
        seed_crystals,
        "Cristaux d'ensemencement",
    )

    tolerance = _positive(
        recovery_tolerance,
        "Tolérance de récupération",
    )

    if isinstance(max_iterations, bool) or not isinstance(
        max_iterations, int
    ):
        raise SolverInputError(
            "max_iterations doit être un entier."
        )

    if max_iterations <= 0:
        raise SolverInputError(
            "max_iterations doit être strictement positif."
        )

    final_water = water - evaporation

    if final_water <= 0:
        raise SolverInputError(
            "Le débit d'eau restant doit être strictement positif."
        )

    temperatures = solubility_table.temperatures_C
    solubilities = (
        solubility_table.solubilities_kg_per_kg_water
    )

    # Vérification de la monotonie de la table.
    if any(
        solubilities[i] >= solubilities[i + 1]
        for i in range(len(solubilities) - 1)
    ):
        raise SolverInputError(
            "La recherche par dichotomie exige une solubilité "
            "strictement croissante avec la température."
        )

    required_solubility = (
        sucrose * (1.0 - recovery) / final_water
    )

    minimum_solubility = solubilities[0]
    maximum_solubility = solubilities[-1]

    if not (
        minimum_solubility
        <= required_solubility
        <= maximum_solubility
    ):
        raise TargetNotAchievableError(
            "La solubilité nécessaire est hors du domaine "
            "expérimental disponible. "
            f"Solubilité requise={required_solubility:.6f} kg/kg eau ; "
            f"domaine=[{minimum_solubility:.6f}, "
            f"{maximum_solubility:.6f}] kg/kg eau."
        )

    # --------------------------------------------------------
    # Recherche par dichotomie
    # --------------------------------------------------------

    lower = temperatures[0]
    upper = temperatures[-1]

    iterations = 0
    solved_temperature = None

    # Cas où la solution est exactement à une borne.
    if required_solubility == minimum_solubility:
        solved_temperature = lower

    elif required_solubility == maximum_solubility:
        solved_temperature = upper

    else:
        for iterations in range(1, max_iterations + 1):
            middle = 0.5 * (lower + upper)

            middle_solubility = calculate_solubility(
                temperature_C=middle,
                table=solubility_table,
            ).solubility_kg_per_kg_water

            residual = middle_solubility - required_solubility

            if abs(residual) <= 1e-12:
                solved_temperature = middle
                break

            if residual < 0:
                lower = middle
            else:
                upper = middle

            if abs(upper - lower) <= 1e-10:
                solved_temperature = 0.5 * (lower + upper)
                break

        if solved_temperature is None:
            raise SolverConvergenceError(
                "La recherche de température n'a pas convergé "
                f"après {max_iterations} itérations."
            )

    # Vérification finale par le modèle de cristalliseur.
    return _calculate_final_result(
        method="temperature_bisection",
        target_recovery=recovery,
        temperature_C=solved_temperature,
        pressure_MPa_abs=pressure,
        evaporated_water=evaporation,
        feed_water=water,
        feed_sucrose=sucrose,
        feed_reducing_sugars=reducing,
        feed_soluble_non_sugars=non_sugars,
        feed_insoluble_solids=insolubles,
        seed_crystals=seeds,
        solubility_table=solubility_table,
        recovery_tolerance=tolerance,
        iterations=iterations,
    )


# ============================================================
# RAPPORT
# ============================================================

def print_solver_report(
    result: CrystallizationSolveResult,
) -> None:
    """Affiche le rapport de résolution."""

    print("\n" + "=" * 72)
    print("SUGAR PROCESS SIMULATOR")
    print("RÉSOLUTION DU PROCÉDÉ DE CRISTALLISATION")
    print("=" * 72)

    print("\n1. MÉTHODE")
    print("-" * 72)
    print(f"Méthode utilisée             : {result.method}")
    print(f"Convergence                  : {result.converged}")
    print(f"Nombre d'itérations          : {result.iterations}")

    print("\n2. OBJECTIF")
    print("-" * 72)
    print(
        f"Récupération cible           : "
        f"{result.target_recovery * 100:.4f} %"
    )
    print(
        f"Récupération obtenue         : "
        f"{result.achieved_recovery * 100:.4f} %"
    )
    print(
        f"Écart                        : "
        f"{result.recovery_error:.3e}"
    )

    print("\n3. CONDITIONS OPÉRATOIRES")
    print("-" * 72)
    print(
        f"Température                  : "
        f"{result.temperature_C:.4f} °C"
    )
    print(
        f"Pression absolue             : "
        f"{result.pressure_MPa_abs:.6f} MPa"
    )
    print(
        f"Eau à évaporer               : "
        f"{result.evaporated_water:.4f}"
    )

    print("\n4. PRODUCTION")
    print("-" * 72)
    print(
        f"Cristaux en sortie           : "
        f"{result.crystallizer_result.crystal_mass_out:.4f}"
    )
    print(
        f"Croissance nette             : "
        f"{result.crystallizer_result.net_crystal_growth:.4f}"
    )
    print(
        f"Débit de liqueur mère        : "
        f"{result.crystallizer_result.mother_liquor_mass:.4f}"
    )

    print("\n5. VALIDATION")
    print("-" * 72)
    print(
        f"Bilan massique fermé         : "
        f"{result.crystallizer_result.mass_balance_closed}"
    )
    print(
        f"Résidu global                : "
        f"{result.crystallizer_result.overall_mass_residual:.3e}"
    )

    print("=" * 72)


# ============================================================
# TESTS
# ============================================================

def run_crystallization_solver_tests() -> None:
    """
    Tests du solveur avec une table artificielle.

    Les valeurs de solubilité sont fictives et servent
    uniquement à vérifier les algorithmes.
    """

    table = SolubilityTable(
        temperatures_C=(20.0, 40.0, 60.0, 80.0),
        solubilities_kg_per_kg_water=(
            2.0,
            2.5,
            3.0,
            3.5,
        ),
    )

    # --------------------------------------------------------
    # TEST 1 : calcul analytique de l'évaporation
    # --------------------------------------------------------

    result_evaporation = solve_evaporation_for_target_recovery(
        feed_water=100.0,
        feed_sucrose=300.0,
        target_recovery=0.25,
        temperature_C=40.0,
        pressure_MPa_abs=0.020,
        solubility_table=table,
        seed_crystals=5.0,
    )

    # Solubilité = 2.5 kg/kg eau
    # Saccharose résiduel = 300 * (1 - 0.25) = 225 kg/h
    # Eau finale = 225 / 2.5 = 90 kg/h
    # Eau évaporée = 100 - 90 = 10 kg/h

    assert abs(result_evaporation.evaporated_water - 10.0) < 1e-8
    assert abs(result_evaporation.achieved_recovery - 0.25) < 1e-8
    assert result_evaporation.converged
    assert result_evaporation.crystallizer_result.mass_balance_closed

    # --------------------------------------------------------
    # TEST 2 : recherche de température
    # --------------------------------------------------------

    # Avec 100 kg/h d'eau et 300 kg/h de saccharose,
    # une évaporation de 10 kg/h laisse 90 kg/h d'eau.
    #
    # Pour une récupération de 25 % :
    # S_required = 300 * 0.75 / 90 = 2.5 kg/kg eau.
    #
    # Dans la table artificielle, cette solubilité correspond
    # exactement à 40 °C.

    result_temperature = solve_temperature_for_target_recovery(
        feed_water=100.0,
        feed_sucrose=300.0,
        target_recovery=0.25,
        evaporated_water=10.0,
        pressure_MPa_abs=0.020,
        solubility_table=table,
        seed_crystals=5.0,
    )

    assert abs(result_temperature.temperature_C - 40.0) < 1e-6
    assert abs(result_temperature.achieved_recovery - 0.25) < 1e-8
    assert result_temperature.converged

    # --------------------------------------------------------
    # TEST 3 : objectif impossible hors du domaine
    # --------------------------------------------------------

    try:
        solve_temperature_for_target_recovery(
            feed_water=100.0,
            feed_sucrose=1000.0,
            target_recovery=0.50,
            evaporated_water=0.0,
            pressure_MPa_abs=0.020,
            solubility_table=table,
        )
    except TargetNotAchievableError:
        pass
    else:
        raise AssertionError(
            "Le solveur aurait dû refuser une cible hors domaine."
        )

    # --------------------------------------------------------
    # TEST 4 : évaporation négative impossible
    # --------------------------------------------------------

    try:
        solve_evaporation_for_target_recovery(
            feed_water=10.0,
            feed_sucrose=300.0,
            target_recovery=0.20,
            temperature_C=40.0,
            pressure_MPa_abs=0.020,
            solubility_table=table,
        )
    except TargetNotAchievableError:
        pass
    else:
        raise AssertionError(
            "Le solveur aurait dû refuser un besoin d'ajout d'eau."
        )

    print("Tous les tests de crystallization_solver.py sont réussis.")


# ============================================================
# EXÉCUTION DIRECTE
# ============================================================

if __name__ == "__main__":
    run_crystallization_solver_tests()
