import pytest
from backend.agents.recovery_planning_agent import RecoveryPlanningAgent, RecoveryWeights, create_recovery_plan


def batch(**updates):
    data = {
        "batch_id": "B-100", "risk_score": 80, "quantity": 20,
        "temperature_class": "CHILLED", "delivery_deadline_min": 120,
        "current_location": "WH-01", "delivery_location": "DL-05",
    }
    data.update(updates)
    return data


def resource(**updates):
    data = {
        "resource_id": "TR-01", "action": "REROUTE",
        "available_capacity": 30, "estimated_duration_min": 60,
        "estimated_cost": 10, "estimated_risk_reduction": 80,
        "compatible_temperature_classes": ["CHILLED"],
        "available": True, "origin": "WH-01", "destination": "DL-05",
    }
    data.update(updates)
    return data


def test_selects_best_feasible_resource():
    agent = RecoveryPlanningAgent()
    plan = agent.plan(batch(), [
        resource(resource_id="TR-SLOW", estimated_duration_min=90, estimated_cost=20),
        resource(resource_id="TR-FAST", estimated_duration_min=30, estimated_cost=12),
    ])
    assert plan.status == "PLAN_PROPOSED"
    assert plan.selected_option.resource_id == "TR-FAST"


def test_rejects_insufficient_capacity():
    plan = RecoveryPlanningAgent().plan(batch(), [resource(available_capacity=10)])
    assert plan.status == "NO_FEASIBLE_RECOVERY"
    assert "Insufficient capacity" in plan.alternatives[0].reasons[0]


def test_rejects_temperature_incompatible_resource():
    plan = RecoveryPlanningAgent().plan(
        batch(temperature_class="FROZEN"),
        [resource(compatible_temperature_classes=["CHILLED"])],
    )
    assert plan.status == "NO_FEASIBLE_RECOVERY"


def test_rejects_unavailable_resource():
    plan = RecoveryPlanningAgent().plan(batch(), [resource(available=False)])
    assert plan.status == "NO_FEASIBLE_RECOVERY"


def test_rejects_candidate_that_misses_delivery_deadline():
    plan = RecoveryPlanningAgent().plan(
        batch(delivery_deadline_min=20),
        [resource(estimated_duration_min=30)],
    )
    assert plan.status == "NO_FEASIBLE_RECOVERY"


def test_rejects_origin_mismatch():
    plan = RecoveryPlanningAgent().plan(batch(), [resource(origin="WH-02")])
    assert plan.status == "NO_FEASIBLE_RECOVERY"


def test_no_candidates_returns_manual_escalation():
    plan = RecoveryPlanningAgent().plan(batch(), [])
    assert plan.status == "NO_FEASIBLE_RECOVERY"
    assert plan.selected_option is None


def test_invalid_batch_and_weights_are_rejected():
    with pytest.raises(ValueError, match="batch_id"):
        RecoveryPlanningAgent().plan({"risk_score": 20, "quantity": 1}, [])
    with pytest.raises(ValueError, match="not all zero"):
        RecoveryPlanningAgent(RecoveryWeights(0, 0, 0, 0))


def test_convenience_function_is_json_serialisable_shape():
    result = create_recovery_plan(batch(), [resource()])
    assert result["status"] == "PLAN_PROPOSED"
    assert result["selected_option"]["requires_operator_approval"] is True
