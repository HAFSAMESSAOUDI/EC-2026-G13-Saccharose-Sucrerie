
"""
models/energy_balance.py
========================

Outils de bilans energetiques du SUGAR PROCESS SIMULATOR.

Unites :
    Debit massique : kg/h
    Enthalpie      : kJ/kg
    Energie        : kJ/h
    Puissance      : kW

Convention :
    Residuel = energie entrante - energie sortante
              - energie accumulee

Les pertes thermiques sont positives lorsqu'elles quittent
le systeme.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


class EnergyBalanceError(Exception):
    """Erreur generale de bilan energetique."""


class EnergyInputError(EnergyBalanceError):
    """Donnees energetiques invalides."""


def _finite(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise EnergyInputError(
            f"{name} doit etre numerique."
        ) from exc

    if not math.isfinite(result):
        raise EnergyInputError(
            f"{name} doit etre fini."
        )

    return result


def _nonnegative(value, name):
    result = _finite(value, name)

    if result < 0:
        raise EnergyInputError(
            f"{name} ne peut pas etre negatif."
        )

    return result


@dataclass(frozen=True)
class EnergyStream:
    """Flux energetique associe a un debit et une enthalpie."""

    mass_flow_kg_h: float
    specific_enthalpy_kJ_kg: float
    name: str = "stream"

    def __post_init__(self):
        if _nonnegative(
            self.mass_flow_kg_h,
            "mass_flow_kg_h",
        ) < 0:
            raise EnergyInputError("Debit invalide.")

        _finite(
            self.specific_enthalpy_kJ_kg,
            "specific_enthalpy_kJ_kg",
        )

    @property
    def energy_flow_kJ_h(self) -> float:
        return (
            self.mass_flow_kg_h
            * self.specific_enthalpy_kJ_kg
        )

    @property
    def power_kW(self) -> float:
        return self.energy_flow_kJ_h / 3600.0


@dataclass(frozen=True)
class EnergyBalanceResult:
    energy_in_kJ_h: float
    energy_out_kJ_h: float
    heat_added_kJ_h: float
    heat_loss_kJ_h: float
    accumulation_kJ_h: float
    residual_kJ_h: float
    relative_residual: float
    closed: bool

    @property
    def residual_kW(self):
        return self.residual_kJ_h / 3600.0

    def to_dict(self):
        return {
            "energy_in_kJ_h": self.energy_in_kJ_h,
            "energy_out_kJ_h": self.energy_out_kJ_h,
            "heat_added_kJ_h": self.heat_added_kJ_h,
            "heat_loss_kJ_h": self.heat_loss_kJ_h,
            "accumulation_kJ_h": self.accumulation_kJ_h,
            "residual_kJ_h": self.residual_kJ_h,
            "relative_residual": self.relative_residual,
            "residual_kW": self.residual_kW,
            "closed": self.closed,
        }


def calculate_energy_balance(
    inlet_streams: list[EnergyStream],
    outlet_streams: list[EnergyStream],
    heat_added_kW: float = 0.0,
    heat_loss_kW: float = 0.0,
    accumulation_kW: float = 0.0,
    tolerance: float = 1e-6,
) -> EnergyBalanceResult:
    """
    Bilan energetique general.

    Convention :
        E_in + Q_added
        = E_out + Q_loss + E_accumulation

    Les termes thermiques sont fournis en kW puis convertis
    en kJ/h.
    """

    if not inlet_streams or not outlet_streams:
        raise EnergyInputError(
            "Les flux entrants et sortants doivent etre fournis."
        )

    heat_added = _finite(heat_added_kW, "heat_added_kW")
    heat_loss = _nonnegative(heat_loss_kW, "heat_loss_kW")
    accumulation = _finite(
        accumulation_kW,
        "accumulation_kW",
    )
    tolerance = _nonnegative(tolerance, "tolerance")

    if tolerance == 0:
        raise EnergyInputError(
            "La tolerance doit etre strictement positive."
        )

    energy_in = sum(
        stream.energy_flow_kJ_h
        for stream in inlet_streams
    )

    energy_out = sum(
        stream.energy_flow_kJ_h
        for stream in outlet_streams
    )

    q_added = heat_added * 3600.0
    q_loss = heat_loss * 3600.0
    e_accumulation = accumulation * 3600.0

    residual = (
        energy_in
        + q_added
        - energy_out
        - q_loss
        - e_accumulation
    )

    scale = max(
        abs(energy_in),
        abs(energy_out),
        abs(q_added),
        abs(q_loss),
        abs(e_accumulation),
        1.0,
    )

    relative_residual = abs(residual) / scale

    return EnergyBalanceResult(
        energy_in_kJ_h=energy_in,
        energy_out_kJ_h=energy_out,
        heat_added_kJ_h=q_added,
        heat_loss_kJ_h=q_loss,
        accumulation_kJ_h=e_accumulation,
        residual_kJ_h=residual,
        relative_residual=relative_residual,
        closed=relative_residual <= tolerance,
    )


def sensible_heat_kJ_h(
    mass_flow_kg_h: float,
    cp_kJ_kg_K: float,
    inlet_temperature_C: float,
    outlet_temperature_C: float,
) -> float:
    """Calcul de chaleur sensible."""

    mass_flow = _nonnegative(
        mass_flow_kg_h,
        "mass_flow_kg_h",
    )
    cp = _nonnegative(cp_kJ_kg_K, "cp_kJ_kg_K")

    if cp == 0 and mass_flow > 0:
        raise EnergyInputError("Cp doit etre positif.")

    tin = _finite(inlet_temperature_C, "inlet_temperature_C")
    tout = _finite(outlet_temperature_C, "outlet_temperature_C")

    return mass_flow * cp * (tout - tin)


def latent_heat_duty_kJ_h(
    evaporated_mass_kg_h: float,
    latent_heat_kJ_kg: float,
) -> float:
    """Charge de vaporisation en kJ/h."""

    mass = _nonnegative(
        evaporated_mass_kg_h,
        "evaporated_mass_kg_h",
    )
    latent = _nonnegative(
        latent_heat_kJ_kg,
        "latent_heat_kJ_kg",
    )

    return mass * latent


def energy_kJ_h_to_power_kW(energy_kJ_h: float) -> float:
    return _finite(energy_kJ_h, "energy_kJ_h") / 3600.0


def power_kW_to_energy_kJ_h(power_kW: float) -> float:
    return _finite(power_kW, "power_kW") * 3600.0


def calculate_heat_transfer_duty_kW(
    overall_coefficient_W_m2_K: float,
    area_m2: float,
    lmtd_K: float,
) -> float:
    """Q = U * A * LMTD, avec Q en kW."""

    U = _nonnegative(
        overall_coefficient_W_m2_K,
        "overall_coefficient_W_m2_K",
    )
    area = _nonnegative(area_m2, "area_m2")
    delta_t = _nonnegative(lmtd_K, "lmtd_K")

    if U == 0 or area == 0 or delta_t == 0:
        return 0.0

    return U * area * delta_t / 1000.0


def calculate_lmtd(
    delta_t_hot_end_K: float,
    delta_t_cold_end_K: float,
) -> float:
    """
    Difference moyenne logarithmique de temperature.

    Les deux ecarts doivent etre strictement positifs.
    """

    dt1 = _finite(delta_t_hot_end_K, "delta_t_hot_end_K")
    dt2 = _finite(delta_t_cold_end_K, "delta_t_cold_end_K")

    if dt1 <= 0 or dt2 <= 0:
        raise EnergyInputError(
            "Les ecarts de temperature doivent etre positifs."
        )

    if math.isclose(dt1, dt2, rel_tol=1e-12, abs_tol=1e-12):
        return dt1

    return (dt1 - dt2) / math.log(dt1 / dt2)


if __name__ == "__main__":
    inlet = [
        EnergyStream(1000.0, 100.0, "liquor_in")
    ]

    outlet = [
        EnergyStream(1000.0, 100.0, "liquor_out")
    ]

    result = calculate_energy_balance(
        inlet_streams=inlet,
        outlet_streams=outlet,
    )

    print("TEST DU BILAN ENERGETIQUE")
    print(result.to_dict())
