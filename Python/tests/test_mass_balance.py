
"""
tests/test_mass_balance.py
==========================

Tests de conservation de la matière dans le procédé sucrier.
"""

import pytest

from models.evaporator import (
    EvaporatorStream,
    EvaporatorConfig,
    calculate_evaporation_battery,
)

from models.crystallizer import (
    CrystallizerConfig,
    calculate_crystallizer,
)

from scenarios.base_case import build_solubility_table


@pytest.fixture
def feed():
    return EvaporatorStream(
        water=3000.0,
        sucrose=6000.0,
        reducing_sugars=200.0,
        soluble_non_sugars=800.0,
        insoluble_solids=0.0,
    )


def test_overall_feed_mass(feed):
    assert feed.total_flow == pytest.approx(10000.0)


def test_evaporator_total_mass_conservation(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    total_out = (
        result.outlet.total_flow
        + result.total_evaporated_water
    )

    assert total_out == pytest.approx(feed.total_flow, abs=1e-6)


def test_evaporator_water_balance(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    water_out = (
        result.outlet.water
        + result.total_evaporated_water
    )

    assert water_out == pytest.approx(feed.water, abs=1e-6)


def test_evaporator_solids_conservation(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    assert result.outlet.sucrose == pytest.approx(feed.sucrose)
    assert result.outlet.reducing_sugars == pytest.approx(
        feed.reducing_sugars
    )
    assert result.outlet.soluble_non_sugars == pytest.approx(
        feed.soluble_non_sugars
    )
    assert result.outlet.insoluble_solids == pytest.approx(
        feed.insoluble_solids
    )


def test_crystallizer_total_mass_conservation():
    config = CrystallizerConfig(
        temperature_C=60.0,
        pressure_MPa_abs=0.020,
        evaporated_water=100.0,
        seed_crystals=50.0,
    )

    result = calculate_crystallizer(
        feed_water=1750.0,
        feed_sucrose=6000.0,
        feed_reducing_sugars=200.0,
        feed_soluble_non_sugars=800.0,
        feed_insoluble_solids=0.0,
        solubility_table=build_solubility_table(),
        config=config,
    )

    assert result.total_input_mass == pytest.approx(
        result.total_output_mass, abs=1e-6
    )


def test_crystallizer_sucrose_conservation():
    config = CrystallizerConfig(
        temperature_C=60.0,
        pressure_MPa_abs=0.020,
        seed_crystals=50.0,
    )

    result = calculate_crystallizer(
        feed_water=1750.0,
        feed_sucrose=6000.0,
        feed_reducing_sugars=200.0,
        feed_soluble_non_sugars=800.0,
        feed_insoluble_solids=0.0,
        solubility_table=build_solubility_table(),
        config=config,
    )

    sucrose_in = result.feed_sucrose + result.seed_crystals

    sucrose_out = (
        result.mother_liquor_sucrose
        + result.crystal_mass_out
    )

    assert sucrose_out == pytest.approx(sucrose_in, abs=1e-6)


def test_crystallizer_water_conservation():
    config = CrystallizerConfig(
        temperature_C=60.0,
        pressure_MPa_abs=0.020,
        evaporated_water=100.0,
    )

    result = calculate_crystallizer(
        feed_water=1750.0,
        feed_sucrose=6000.0,
        feed_reducing_sugars=200.0,
        feed_soluble_non_sugars=800.0,
        feed_insoluble_solids=0.0,
        solubility_table=build_solubility_table(),
        config=config,
    )

    water_out = result.mother_liquor_water + result.vapor_mass

    assert water_out == pytest.approx(
        result.feed_water, abs=1e-6
    )
