
"""
solver/evaporator_solver.py
===========================

Solveur numérique de la batterie d'évaporation à multiples effets.

Objectifs :
- Résoudre les débits de liquide et de vapeur par effet.
- Vérifier les bilans massiques.
- Vérifier la convergence numérique.
- Préparer le couplage avec les bilans énergétiques.

Convention :
- Débits : kg/h
- Pressions : MPa absolus
- Énergie : kJ/h ou kW
- Températures : °C

Limite :
Ce solveur utilise actuellement une répartition initiale
de l'évaporation. Il ne constitue pas encore un solveur
thermique complet de batterie.
"""

from dataclasses import dataclass
import math

from scipy.optimize import least_squares

from models.evaporator import (
    EvaporatorConfig,
    EvaporatorStream,
    calculate_evaporation_battery,
    calculate_required_evaporation,
)


class EvaporatorSolverError(Exception):
    """Erreur générale du solveur d'évaporation."""


class EvaporatorSolverInputError(EvaporatorSolverError):
    """Entrées physiques invalides."""


class EvaporatorSolverConvergenceError(EvaporatorSolverError):
    """Échec de convergence numérique."""


@dataclass(frozen=True)
class EvaporatorSolverConfig:
    """Paramètres numériques du solveur."""

    tolerance: float = 1e-8
    max_nfev: int = 5000
    method: str = "trf"

    def __post_init__(self):
        if not math.isfinite(self.tolerance) or self.tolerance <= 0:
            raise EvaporatorSolverInputError(
                "La tolérance doit être strictement positive."
            )

        if isinstance(self.max_nfev, bool) or self.max_nfev <= 0:
            raise EvaporatorSolverInputError(
                "max_nfev doit être un entier positif."
            )

        if self.method not in ("trf", "dogbox"):
            raise EvaporatorSolverInputError(
                "Méthode autorisée : trf ou dogbox."
            )


@dataclass(frozen=True)
class EvaporatorSolverResult:
    """Résultat de la résolution."""

    evaporator_result: object
    success: bool
    message: str
    evaluations: int
    residual_norm: float
    mass_balance_closed: bool
    method: str

    @property
    def total_evaporated_water_kg_h(self):
        return self.evaporator_result.total_evaporated_water

    @property
    def outlet_flow_kg_h(self):
        return self.evaporator_result.outlet.total_flow


def _validate_feed(feed):
    if not isinstance(feed, EvaporatorStream):
        raise EvaporatorSolverInputError(
            "L'alimentation doit être un EvaporatorStream."
        )

    values = [
        feed.water,
        feed.sucrose,
        feed.reducing_sugars,
        feed.soluble_non_sugars,
        feed.insoluble_solids,
    ]

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
        for value in values
    ):
        raise EvaporatorSolverInputError(
            "Les débits des constituants doivent être finis et positifs ou nuls."
        )

    if feed.total_flow <= 0:
        raise EvaporatorSolverInputError(
            "Le débit total d'alimentation doit être positif."
        )


def solve_evaporator(
    feed,
    evaporator_config=None,
    solver_config=None,
):
    """
    Résout la batterie d'évaporation.

    La variable numérique représente la quantité totale
    d'eau évaporée. La contrainte de concentration cible
    détermine cette quantité par conservation des solides.

    La distribution entre effets reste celle du modèle
    d'évaporateur actuel.
    """

    _validate_feed(feed)

    evaporator_config = evaporator_config or EvaporatorConfig()
    solver_config = solver_config or EvaporatorSolverConfig()

    if not isinstance(evaporator_config, EvaporatorConfig):
        raise EvaporatorSolverInputError(
            "Configuration d'évaporateur invalide."
        )

    if not isinstance(solver_config, EvaporatorSolverConfig):
        raise EvaporatorSolverInputError(
            "Configuration numérique invalide."
        )

    target = evaporator_config.target_soluble_solids_fraction

    try:
        required_evaporation = calculate_required_evaporation(
            feed,
            target,
        )
    except Exception as exc:
        raise EvaporatorSolverInputError(
            f"Impossible de calculer l'évaporation requise : {exc}"
        ) from exc

    if not math.isfinite(required_evaporation):
        raise EvaporatorSolverInputError(
            "La quantité d'eau à évaporer est invalide."
        )

    # Résolution d'une équation scalaire :
    # x - évaporation requise = 0.
    def residual(x):
        return [
            (float(x[0]) - required_evaporation)
            / max(feed.total_flow, 1.0)
        ]

    upper_bound = max(feed.water, required_evaporation, 1.0)

    result = least_squares(
        residual,
        x0=[min(required_evaporation, upper_bound)],
        bounds=([0.0], [upper_bound]),
        method=solver_config.method,
        ftol=solver_config.tolerance,
        xtol=solver_config.tolerance,
        gtol=solver_config.tolerance,
        max_nfev=solver_config.max_nfev,
    )

    residual_norm = float(
        math.sqrt(sum(value * value for value in result.fun))
    )

    if not result.success or residual_norm > solver_config.tolerance:
        raise EvaporatorSolverConvergenceError(
            f"Échec de convergence : {result.message}. "
            f"Norme du résidu = {residual_norm:.3e}"
        )

    # Le modèle d'équipement conserve la responsabilité
    # du calcul des flux par effet.
    evaporator_result = calculate_evaporation_battery(
        feed=feed,
        config=evaporator_config,
    )

    return EvaporatorSolverResult(
        evaporator_result=evaporator_result,
        success=True,
        message=result.message,
        evaluations=result.nfev,
        residual_norm=residual_norm,
        mass_balance_closed=evaporator_result.mass_balance_closed,
        method=solver_config.method,
    )


def print_evaporator_solver_report(result):
    """Affiche un rapport du solveur."""

    print("\n" + "=" * 65)
    print("RAPPORT DU SOLVEUR D'ÉVAPORATION")
    print("=" * 65)

    print("Convergence :", "OK" if result.success else "ÉCHEC")
    print("Méthode :", result.method)
    print("Évaluations :", result.evaluations)
    print(f"Norme du résidu : {result.residual_norm:.3e}")

    print(
        f"Eau évaporée : "
        f"{result.total_evaporated_water_kg_h:.3f} kg/h"
    )

    print(
        f"Débit de sortie : "
        f"{result.outlet_flow_kg_h:.3f} kg/h"
    )

    print(
        "Fermeture du bilan massique :",
        "OK" if result.mass_balance_closed else "ÉCHEC",
    )

    print("=" * 65)


if __name__ == "__main__":
    from scenarios.base_case import BaseCaseInputs, build_feed_stream

    inputs = BaseCaseInputs()
    feed = build_feed_stream(inputs)

    config = EvaporatorConfig(
        number_of_effects=inputs.number_of_effects,
        feed_configuration="forward_feed",
        steam_pressure_MPa_abs=inputs.steam_pressure_MPa_abs,
        last_effect_pressure_MPa_abs=inputs.last_effect_pressure_MPa_abs,
        target_soluble_solids_fraction=inputs.target_soluble_solids_fraction,
    )

    solution = solve_evaporator(feed, config)
    print_evaporator_solver_report(solution)
