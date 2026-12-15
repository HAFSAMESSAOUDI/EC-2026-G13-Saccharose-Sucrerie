
"""
tests/test_crystallizer.py
==========================

Tests unitaires du modèle de cristallisation.
"""

import pytest

from models.crystallizer import (
    CrystallizerConfig,
    calculate_crystallizer,
)
from scenarios.base_case import build_solubility_table


@pytest.fixture
def crystallizer_result():
    config = CrystallizerConfig(
        temperature_C=60.0,
        pressure_MPa_abs=0.020,
        evaporated_water=0.0,
        seed_crystals=50.0,
    )

    return calculate_crystallizer(
        feed_water=1750.0,
        feed_sucrose=6000.0,
        feed_reducing_sugars=200.0,
        feed_soluble_non_sugars=800.0,
        feed_insoluble_solids=0.0,
        solubility_table=build_solubility_table(),
        config=config,
    )


def test_crystallizer_mass_balance(crystallizer_result):
    assert crystallizer_result.mass_balance_closed
    assert crystallizer_result.overall_mass_residual == pytest.approx(
        0.0, abs=1e-6
    )


def test_crystals_are_formed(crystallizer_result):
    assert crystallizer_result.crystal_mass_out > 0.0


def test_crystal_mass_is_not_negative(crystallizer_result):
    assert crystallizer_result.crystal_mass_out >= 0.0


def test_sucrose_balance(crystallizer_result):
    residual = crystallizer_result.sucrose_balance_residual

    assert residual == pytest.approx(0.0, abs=1e-6)


def test_water_balance(crystallizer_result):
    residual = crystallizer_result.water_balance_residual

    assert residual == pytest.approx(0.0, abs=1e-6)


def test_reducing_sugars_balance(crystallizer_result):
    assert crystallizer_result.reducing_sugars_balance_residual == (
        pytest.approx(0.0, abs=1e-6)
    )


def test_soluble_non_sugars_balance(crystallizer_result):
    assert crystallizer_result.soluble_non_sugars_balance_residual == (
        pytest.approx(0.0, abs=1e-6)
    )


def test_insoluble_solids_balance(crystallizer_result):
    assert crystallizer_result.insoluble_solids_balance_residual == (
        pytest.approx(0.0, abs=1e-6)
    )


def test_sucrose_recovery_is_bounded(crystallizer_result):
    assert 0.0 <= crystallizer_result.sucrose_recovery <= 1.0


def test_seed_crystals_are_accounted_for(crystallizer_result):
    assert crystallizer_result.seed_crystals == pytest.approx(50.0)

    assert crystallizer_result.net_crystal_growth == pytest.approx(
        crystallizer_result.crystal_mass_out - 50.0,
        abs=1e-6,
    )


def test_mother_liquor_mass_is_positive(crystallizer_result):
    assert crystallizer_result.mother_liquor_mass > 0.0


def test_invalid_crystallizer_temperature_is_rejected():
    with pytest.raises(Exception):
        CrystallizerConfig(
            temperature_C=-10.0,
            pressure_MPa_abs=0.020,
        )
