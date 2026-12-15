
"""
tests/test_evaporator.py
========================

Tests unitaires du modèle d'évaporation.
"""

import pytest

from models.evaporator import (
    EvaporatorStream,
    EvaporatorConfig,
    calculate_evaporation_battery,
)


@pytest.fixture
def feed():
    return EvaporatorStream(
        water=3000.0,
        sucrose=6000.0,
        reducing_sugars=200.0,
        soluble_non_sugars=800.0,
        insoluble_solids=0.0,
    )


def test_feed_total_flow(feed):
    assert feed.total_flow == pytest.approx(10000.0)


def test_evaporation_mass_balance(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        feed_configuration="forward_feed",
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    assert result.mass_balance_closed
    assert result.overall_mass_balance_residual == pytest.approx(
        0.0, abs=1e-6
    )


def test_soluble_solids_are_conserved(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    assert result.total_soluble_solids == pytest.approx(
        feed.soluble_solids, abs=1e-6
    )

    assert result.outlet.soluble_solids == pytest.approx(
        feed.soluble_solids, abs=1e-6
    )


def test_required_water_evaporation(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    # Solides solubles = 7000 kg/h.
    # Débit final = 7000 / 0.80 = 8750 kg/h.
    # Eau évaporée = 10000 - 8750 = 1250 kg/h.
    assert result.total_evaporated_water == pytest.approx(
        1250.0, abs=1e-6
    )


def test_target_concentration_reached(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    assert result.concentration_reached
    assert result.achieved_concentration == pytest.approx(
        0.80, abs=1e-6
    )


@pytest.mark.parametrize("number_of_effects", [2, 3, 4, 5, 6])
def test_variable_number_of_effects(feed, number_of_effects):
    config = EvaporatorConfig(
        number_of_effects=number_of_effects,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    assert result.number_of_effects == number_of_effects
    assert result.mass_balance_closed
    assert result.total_evaporated_water == pytest.approx(
        1250.0, abs=1e-6
    )


def test_evaporation_does_not_remove_sucrose(feed):
    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)

    assert result.outlet.sucrose == pytest.approx(
        feed.sucrose, abs=1e-8
    )


def test_invalid_number_of_effects_is_rejected():
    with pytest.raises(Exception):
        EvaporatorConfig(number_of_effects=0)
