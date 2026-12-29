import pytest

from backend.analytics.day26_recovery_comparison import (
    selected_option,
)


def test_selected_option_returns_resource_details():
    plan = {
        "recovery_plan": {
            "selected_option": {
                "resource_id": "TR-01",
                "score": 70.5,
                "feasible": True,
                "estimated_duration_min": 20,
            }
        }
    }

    result = selected_option(plan)

    assert result["resource_id"] == "TR-01"
    assert result["score"] == 70.5
    assert result["feasible"] is True
    assert result["estimated_duration_min"] == 20


def test_selected_option_returns_none_when_no_option():
    plan = {
        "recovery_plan": {
            "selected_option": None
        }
    }

    assert selected_option(plan) is None


@pytest.mark.parametrize(
    "synthetic,osrm,expected",
    [
        (True, True, False),
        (False, True, True),
        (True, False, True),
        (False, False, False),
    ],
)
def test_feasibility_change_logic(synthetic, osrm, expected):
    assert (synthetic != osrm) is expected


@pytest.mark.parametrize(
    "synthetic,osrm,expected",
    [
        ("TR-01", "TR-01", False),
        ("TR-01", "TR-02", True),
        (None, "TR-01", False),
        ("TR-01", None, False),
        (None, None, False),
    ],
)
def test_different_resource_selection_logic(
    synthetic, osrm, expected
):
    changed = (
        synthetic is not None
        and osrm is not None
        and synthetic != osrm
    )

    assert changed is expected


@pytest.mark.parametrize(
    "synthetic,osrm,expected",
    [
        ("TR-01", "TR-01", False),
        ("TR-01", None, True),
        (None, "TR-01", True),
        (None, None, False),
    ],
)
def test_selection_availability_change_logic(
    synthetic, osrm, expected
):
    changed = (synthetic is None) != (osrm is None)

    assert changed is expected
