
"""
models/energy_performance.py
============================

Indicateurs de performance energetique du procede sucrier.

Unites :
    Vapeur       : kg/h
    Eau evaporee : kg/h
    Energie      : kW
    Produit      : kg/h
    Energie spec.: kWh/kg

Les indicateurs sont calcules uniquement lorsque les donnees
necessaires sont disponibles.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


class EnergyPerformanceError(Exception):
    """Erreur de calcul de performance energetique."""


def _finite(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise EnergyPerformanceError(
            f"{name} doit etre numerique."
        ) from exc

    if not math.isfinite(result):
        raise EnergyPerformanceError(
            f"{name} doit etre fini."
        )

    return result


def _positive(value, name):
    result = _finite(value, name)

    if result <= 0:
        raise EnergyPerformanceError(
            f"{name} doit etre strictement positif."
        )

    return result


def _nonnegative(value, name):
    result = _finite(value, name)

    if result < 0:
        raise EnergyPerformanceError(
            f"{name} ne peut pas etre negatif."
        )

    return result


@dataclass(frozen=True)
class EnergyPerformanceResult:
    evaporation_kg_h: float
    live_steam_kg_h: float | None
    steam_economy: float | None
    specific_steam_consumption_kg_kg: float | None
    thermal_duty_kW: float | None
    specific_energy_kWh_kg_evaporated: float | None
    product_flow_kg_h: float | None
    energy_intensity_kWh_t_product: float | None
    heat_loss_fraction: float | None
    warnings: tuple[str, ...]

    def to_dict(self):
        return {
            "evaporation_kg_h": self.evaporation_kg_h,
            "live_steam_kg_h": self.live_steam_kg_h,
            "steam_economy": self.steam_economy,
            "specific_steam_consumption_kg_kg": (
                self.specific_steam_consumption_kg_kg
            ),
            "thermal_duty_kW": self.thermal_duty_kW,
            "specific_energy_kWh_kg_evaporated": (
                self.specific_energy_kWh_kg_evaporated
            ),
            "product_flow_kg_h": self.product_flow_kg_h,
            "energy_intensity_kWh_t_product": (
                self.energy_intensity_kWh_t_product
            ),
            "heat_loss_fraction": self.heat_loss_fraction,
            "warnings": list(self.warnings),
        }


def calculate_energy_performance(
    evaporation_kg_h: float,
    live_steam_kg_h: float | None = None,
    thermal_duty_kW: float | None = None,
    product_flow_kg_h: float | None = None,
    heat_loss_kW: float | None = None,
) -> EnergyPerformanceResult:
    """
    Calcule les indicateurs de performance.

    Economie de vapeur :
        steam_economy = eau evaporee / vapeur vive consommee

    Consommation specifique :
        vapeur vive / eau evaporee

    Intensite energetique :
        energie thermique / tonne de produit

    La vapeur vive doit etre mesuree ou calculee par un solveur
    thermique. Ne pas utiliser l'equivalent vapeur simple effet
    comme s'il s'agissait de la consommation reelle.
    """

    evaporation = _nonnegative(
        evaporation_kg_h,
        "evaporation_kg_h",
    )

    warnings = []

    steam_economy = None
    specific_steam = None

    if live_steam_kg_h is not None:

        steam = _positive(
            live_steam_kg_h,
            "live_steam_kg_h",
        )

        if evaporation > 0:
            steam_economy = evaporation / steam
            specific_steam = steam / evaporation

    else:
        steam = None
        warnings.append(
            "Vapeur vive non fournie : economie de vapeur "
            "et consommation specifique indisponibles."
        )

    if thermal_duty_kW is not None:

        duty = _nonnegative(
            thermal_duty_kW,
            "thermal_duty_kW",
        )

        if evaporation > 0:
            specific_energy = duty / evaporation

            # kWh/kg numeriquement egal a kW/(kg/h).
        else:
            specific_energy = None

    else:
        duty = None
        specific_energy = None
        warnings.append(
            "Charge thermique non fournie : intensite "
            "energetique indisponible."
        )

    if product_flow_kg_h is not None:

        product_flow = _positive(
            product_flow_kg_h,
            "product_flow_kg_h",
        )

        if duty is not None:
            energy_intensity = (
                duty / product_flow * 1000.0
            )
        else:
            energy_intensity = None

    else:
        product_flow = None
        energy_intensity = None

    if heat_loss_kW is not None:

        losses = _nonnegative(
            heat_loss_kW,
            "heat_loss_kW",
        )

        if duty is not None and duty > 0:
            loss_fraction = losses / duty
        else:
            loss_fraction = None

    else:
        loss_fraction = None

    if steam_economy is not None:
        warnings.append(
            "L'economie de vapeur est un indicateur global. "
            "Comparer uniquement des cas ayant les memes "
            "frontieres de bilan et les memes conventions."
        )

    return EnergyPerformanceResult(
        evaporation_kg_h=evaporation,
        live_steam_kg_h=steam,
        steam_economy=steam_economy,
        specific_steam_consumption_kg_kg=specific_steam,
        thermal_duty_kW=duty,
        specific_energy_kWh_kg_evaporated=specific_energy,
        product_flow_kg_h=product_flow,
        energy_intensity_kWh_t_product=energy_intensity,
        heat_loss_fraction=loss_fraction,
        warnings=tuple(warnings),
    )


def print_energy_performance(
    result: EnergyPerformanceResult,
) -> None:
    print()
    print("=" * 65)
    print("PERFORMANCE ENERGETIQUE")
    print("=" * 65)

    print(
        f"Eau evaporee : {result.evaporation_kg_h:.3f} kg/h"
    )

    print(
        f"Vapeur vive : "
        f"{result.live_steam_kg_h if result.live_steam_kg_h is not None else 'N/D'}"
    )

    print(
        f"Economie de vapeur : "
        f"{result.steam_economy if result.steam_economy is not None else 'N/D'}"
    )

    print(
        f"Consommation specifique : "
        f"{result.specific_steam_consumption_kg_kg if result.specific_steam_consumption_kg_kg is not None else 'N/D'}"
    )

    print(
        f"Charge thermique : "
        f"{result.thermal_duty_kW if result.thermal_duty_kW is not None else 'N/D'} kW"
    )

    print(
        f"Energie specifique : "
        f"{result.specific_energy_kWh_kg_evaporated if result.specific_energy_kWh_kg_evaporated is not None else 'N/D'} kWh/kg evap."
    )

    print(
        f"Intensite energetique : "
        f"{result.energy_intensity_kWh_t_product if result.energy_intensity_kWh_t_product is not None else 'N/D'} kWh/t"
    )

    if result.warnings:
        print("\nAVERTISSEMENTS")
        for warning in result.warnings:
            print(f"- {warning}")

    print("=" * 65)


if __name__ == "__main__":
    demo = calculate_energy_performance(
        evaporation_kg_h=1250.0,
        live_steam_kg_h=500.0,
        thermal_duty_kW=800.0,
        product_flow_kg_h=8750.0,
    )
    print_energy_performance(demo)
