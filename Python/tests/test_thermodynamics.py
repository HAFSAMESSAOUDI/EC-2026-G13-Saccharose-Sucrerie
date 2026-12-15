
"""
tests/test_thermodynamique.py
=============================

Tests du module thermodynamique basé sur IAPWS-IF97.

Unités :
- Pression : MPa absolus
- Température : °C
- Enthalpie : kJ/kg
- Entropie : kJ/(kg.K)
- Masse volumique : kg/m3

Ces tests vérifient la cohérence numérique et physique
des propriétés thermodynamiques de l'eau et de la vapeur.
"""

import math
import pytest

from models.thermodynamics import (
    saturation_temperature,
    saturation_properties_at_pressure,
    latent_heat_vaporization,
    TRIPLE_POINT_PRESSURE_MPA,
    CRITICAL_PRESSURE_MPA,
)


# ---------------------------------------------------------
# 1. TESTS DE VALIDITÉ DES PRESSIONS
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "pressure",
    [0.020, 0.050, 0.100, 0.200, 0.500, 1.000, 2.000],
)
def test_saturation_temperature_is_finite(pressure):
    temperature = saturation_temperature(pressure)

    assert math.isfinite(temperature)


def test_invalid_zero_pressure_is_rejected():
    with pytest.raises(Exception):
        saturation_temperature(0.0)


def test_negative_pressure_is_rejected():
    with pytest.raises(Exception):
        saturation_temperature(-0.1)


def test_pressure_below_triple_point_is_rejected():
    with pytest.raises(Exception):
        saturation_temperature(TRIPLE_POINT_PRESSURE_MPA / 2)


def test_pressure_above_critical_is_rejected():
    with pytest.raises(Exception):
        saturation_temperature(CRITICAL_PRESSURE_MPA + 1.0)


# ---------------------------------------------------------
# 2. TEMPÉRATURE DE SATURATION
# ---------------------------------------------------------

def test_saturation_temperature_at_020_mpa():
    temperature = saturation_temperature(0.020)

    # Valeur indicative IAPWS-IF97 :
    # Tsat à 0.020 MPa est proche de 60.06 °C.
    assert temperature == pytest.approx(
        60.06, abs=0.15
    )


def test_saturation_temperature_increases_with_pressure():
    pressures = [0.020, 0.050, 0.100, 0.200, 0.500]

    temperatures = [
        saturation_temperature(p)
        for p in pressures
    ]

    assert temperatures == sorted(temperatures)


# ---------------------------------------------------------
# 3. PROPRIÉTÉS DE SATURATION
# ---------------------------------------------------------

def test_saturation_properties_are_returned():
    properties = saturation_properties_at_pressure(0.020)

    assert properties.pressure_MPa_abs == pytest.approx(0.020)

    assert math.isfinite(properties.temperature_C)
    assert math.isfinite(properties.liquid_enthalpy_kj_kg)
    assert math.isfinite(properties.vapor_enthalpy_kj_kg)
    assert math.isfinite(properties.liquid_entropy_kj_kg_K)
    assert math.isfinite(properties.vapor_entropy_kj_kg_K)
    assert math.isfinite(properties.liquid_density_kg_m3)
    assert math.isfinite(properties.vapor_density_kg_m3)
    assert math.isfinite(properties.latent_heat_kj_kg)


def test_vapor_enthalpy_is_greater_than_liquid_enthalpy():
    properties = saturation_properties_at_pressure(0.020)

    assert (
        properties.vapor_enthalpy_kj_kg
        > properties.liquid_enthalpy_kj_kg
    )


def test_latent_heat_is_positive():
    properties = saturation_properties_at_pressure(0.020)

    assert properties.latent_heat_kj_kg > 0.0


def test_liquid_density_is_greater_than_vapor_density():
    properties = saturation_properties_at_pressure(0.020)

    assert (
        properties.liquid_density_kg_m3
        > properties.vapor_density_kg_m3
    )


def test_entropy_vapor_is_greater_than_entropy_liquid():
    properties = saturation_properties_at_pressure(0.020)

    assert (
        properties.vapor_entropy_kj_kg_K
        > properties.liquid_entropy_kj_kg_K
    )


# ---------------------------------------------------------
# 4. CHALEUR LATENTE
# ---------------------------------------------------------

def test_latent_heat_function_returns_positive_value():
    latent_heat = latent_heat_vaporization(0.020)

    assert latent_heat > 0.0
    assert math.isfinite(latent_heat)


def test_latent_heat_matches_enthalpy_difference():
    properties = saturation_properties_at_pressure(0.020)

    expected = (
        properties.vapor_enthalpy_kj_kg
        - properties.liquid_enthalpy_kj_kg
    )

    assert properties.latent_heat_kj_kg == pytest.approx(
        expected, rel=1e-8
    )

    assert latent_heat_vaporization(0.020) == pytest.approx(
        expected, rel=1e-8
    )


def test_latent_heat_decreases_with_pressure():
    pressures = [0.020, 0.050, 0.100, 0.200, 0.500]

    latent_heats = [
        latent_heat_vaporization(p)
        for p in pressures
    ]

    for previous, current in zip(
        latent_heats,
        latent_heats[1:],
    ):
        assert current < previous


# ---------------------------------------------------------
# 5. COHÉRENCE PHYSIQUE DES PROPRIÉTÉS
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "pressure",
    [0.020, 0.050, 0.100, 0.200, 0.500, 1.000],
)
def test_physical_properties_are_positive(pressure):
    properties = saturation_properties_at_pressure(pressure)

    assert properties.liquid_density_kg_m3 > 0.0
    assert properties.vapor_density_kg_m3 > 0.0
    assert properties.latent_heat_kj_kg > 0.0


@pytest.mark.parametrize(
    "pressure",
    [0.020, 0.050, 0.100, 0.200, 0.500],
)
def test_temperature_is_within_physical_range(pressure):
    temperature = saturation_temperature(pressure)

    assert 0.0 < temperature < 373.946


# ---------------------------------------------------------
# 6. TEST DE COHÉRENCE ENTRE LES FONCTIONS
# ---------------------------------------------------------

def test_saturation_temperature_matches_properties():
    pressure = 0.020

    temperature_1 = saturation_temperature(pressure)

    properties = saturation_properties_at_pressure(pressure)

    assert temperature_1 == pytest.approx(
        properties.temperature_C,
        abs=1e-8,
    )


if __name__ == "__main__":
    raise SystemExit(
        pytest.main([__file__, "-v"])
    )
