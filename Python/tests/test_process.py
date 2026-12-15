
"""
tests/test_process.py
=====================

Tests d'intégration du procédé sucrier complet.
"""

import pytest

from scenarios.base_case import (
    BaseCaseInputs,
    run_base_case,
)


@pytest.fixture
def process_result():
    return run_base_case()


def test_base_case_returns_result(process_result):
    assert process_result is not None


def test_feed_flow_is_positive(process_result):
    assert process_result.feed_stream.total_flow > 0.0


def test_evaporator_mass_balance_is_closed(process_result):
    result = process_result.evaporator_result

    assert result.mass_balance_closed
    assert result.overall_mass_balance_residual == pytest.approx(
        0.0, abs=1e-6
    )


def test_syrup_flow_is_positive(process_result):
    assert process_result.evaporator_result.outlet.total_flow > 0.0


def test_syrup_concentration_reached(process_result):
    result = process_result.evaporator_result

    assert result.concentration_reached


def test_crystallizer_mass_balance_is_closed(process_result):
    assert process_result.crystallizer_result.mass_balance_closed


def test_crystal_production_is_nonnegative(process_result):
    assert process_result.crystallizer_result.crystal_mass_out >= 0.0


def test_sucrose_recovery_is_bounded(process_result):
    recovery = process_result.crystallizer_result.sucrose_recovery

    assert 0.0 <= recovery <= 1.0


def test_process_input_configuration():
    inputs = BaseCaseInputs()

    assert inputs.feed_flow_kg_h > 0.0
    assert inputs.number_of_effects >= 1
    assert 0.0 < inputs.target_soluble_solids_fraction < 1.0


def test_process_component_conservation(process_result):
    feed = process_result.feed_stream
    syrup = process_result.evaporator_result.outlet

    assert syrup.sucrose == pytest.approx(feed.sucrose, abs=1e-6)
    assert syrup.reducing_sugars == pytest.approx(
        feed.reducing_sugars, abs=1e-6
    )
    assert syrup.soluble_non_sugars == pytest.approx(
        feed.soluble_non_sugars, abs=1e-6
    )
