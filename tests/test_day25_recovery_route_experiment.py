import pytest

from backend.optimization.recovery_route_experiment import (
    RecoveryRouteExperiment,
)
from backend.optimization.route_planner import RouteResult


class FakeRoutePlanner:
    def __init__(self, use_osrm=False):
        self.use_osrm = use_osrm

    def plan(self, origin, destination):
        durations = {
            "DL-01": 20,
            "DL-02": 40,
            "DL-03": 70,
        }

        if origin != "WH-01":
            raise ValueError("Unexpected origin")

        if destination not in durations:
            raise ValueError("Unknown destination")

        return RouteResult(
            nodes=[origin, destination],
            distance_km=float(durations[destination]) / 2,
            travel_minutes=durations[destination],
        )


@pytest.fixture
def batch():
    return {
        "batch_id": "B-25",
        "risk_score": 80,
        "quantity": 20,
        "temperature_class": "CHILLED",
        "delivery_deadline_min": 60,
        "current_location": "WH-01",
        "delivery_location": "DL-01",
    }


@pytest.fixture
def resources():
    return [
        {
            "resource_id": "TR-01",
            "action": "REROUTE",
            "available_capacity": 30,
            "estimated_cost": 10,
            "estimated_risk_reduction": 80,
            "compatible_temperature_classes": ["CHILLED"],
            "available": True,
            "origin": "WH-01",
            "destination": "DL-01",
        },
        {
            "resource_id": "TR-02",
            "action": "TRANSFER",
            "available_capacity": 30,
            "estimated_cost": 15,
            "estimated_risk_reduction": 70,
            "compatible_temperature_classes": ["CHILLED"],
            "available": True,
            "origin": "WH-01",
            "destination": "DL-01",
            "route_destination": "DL-02",
        },
    ]


def test_route_duration_is_added_to_recovery_candidates(
    batch, resources
):
    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    result = experiment.evaluate(batch, resources)

    estimates = result["route_estimates"]

    assert estimates[0]["estimated_duration_min"] == 20
    assert estimates[1]["estimated_duration_min"] == 40


def test_route_distance_is_recorded(batch, resources):
    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    result = experiment.evaluate(batch, resources)

    assert result["route_estimates"][0]["distance_km"] == 10


def test_recovery_planner_uses_route_duration(batch, resources):
    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    result = experiment.evaluate(batch, resources)

    plan = result["recovery_plan"]

    assert plan["status"] == "PLAN_PROPOSED"
    assert plan["selected_option"]["resource_id"] == "TR-01"
    assert plan["selected_option"]["estimated_duration_min"] == 20


def test_candidate_missing_deadline_becomes_infeasible(
    batch, resources
):
    batch["delivery_deadline_min"] = 30

    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    result = experiment.evaluate(batch, resources)

    plan = result["recovery_plan"]

    assert plan["status"] == "PLAN_PROPOSED"
    assert plan["selected_option"]["resource_id"] == "TR-01"

    second = next(
        x for x in plan["alternatives"]
        if x["resource_id"] == "TR-02"
    )

    assert second["feasible"] is False


def test_osrm_mode_is_recorded(batch, resources):
    experiment = RecoveryRouteExperiment(
        FakeRoutePlanner(use_osrm=True)
    )

    result = experiment.evaluate(batch, resources)

    assert result["routing_mode"] == "OSRM"
    assert all(
        x["routing_source"] == "OSRM"
        for x in result["route_estimates"]
    )


def test_missing_batch_locations_are_rejected(resources):
    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    with pytest.raises(ValueError, match="current_location"):
        experiment.evaluate(
            {"batch_id": "B-25"},
            resources,
        )


def test_operator_approval_is_preserved(batch, resources):
    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    result = experiment.evaluate(batch, resources)

    assert (
        result["recovery_plan"]["selected_option"]
        ["requires_operator_approval"]
        is True
    )


def test_empty_resource_list_returns_no_feasible_plan(batch):
    experiment = RecoveryRouteExperiment(FakeRoutePlanner())

    result = experiment.evaluate(batch, [])

    assert result["recovery_plan"]["status"] == "NO_FEASIBLE_RECOVERY"
    assert result["recovery_plan"]["selected_option"] is None
