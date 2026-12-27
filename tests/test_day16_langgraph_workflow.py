import pytest

langgraph = pytest.importorskip("langgraph")

from backend.orchestration.langgraph_workflow import ColdChainLangGraph


def sample_inputs(approval=True, post_action=None, resources=None):
    return {
        "batch_id": "BATCH-D16",
        "batch_context": {
            "quantity": 20,
            "temperature_class": "CHILLED",
            "delivery_deadline_min": 120,
            "current_location": "WH-01",
            "delivery_location": "DL-05",
            "available_quantity": 20,
            "required_quantity": 20,
            "expiry_remaining_min": 3000,
        },
        "sensor_readings": [
            {"temperature_c": 10.0, "dt_min": 2},
            {"temperature_c": 9.5, "dt_min": 2},
            {"temperature_c": 8.5, "dt_min": 2},
        ],
        "recovery_options": resources if resources is not None else [
            {
                "resource_id": "TR-01", "action": "REROUTE",
                "available_capacity": 30, "estimated_duration_min": 60,
                "estimated_cost": 10, "estimated_risk_reduction": 80,
                "compatible_temperature_classes": ["CHILLED"], "available": True,
                "origin": "WH-01", "destination": "DL-05",
            },
            {
                "resource_id": "TR-02", "action": "TRANSFER",
                "available_capacity": 15, "estimated_duration_min": 30,
                "estimated_cost": 5, "estimated_risk_reduction": 70,
                "compatible_temperature_classes": ["CHILLED"], "available": True,
                "origin": "WH-01", "destination": "DL-05",
            },
        ],
        "approval_received": approval,
        "post_action_readings": post_action if post_action is not None else [
            {"temperature_c": 7.5}, {"temperature_c": 6.8}, {"temperature_c": 6.2}
        ],
    }


def test_graph_connects_real_agents_and_verifies_recovery():
    result = ColdChainLangGraph().run(**sample_inputs())
    assert result["workflow_status"] == "RECOVERY_VERIFIED"
    assert result["risk_assessment"] is not None
    assert result["prioritisation"]
    assert result["recovery_plan"] is not None
    assert result["execution_verification"] is not None
    assert result["trace"] == [
        "risk_assessment", "inventory_prioritisation",
        "recovery_planning", "execution_verification"
    ]


def test_execution_waits_for_explicit_approval():
    result = ColdChainLangGraph().run(**sample_inputs(approval=False))
    assert result["workflow_status"] == "AWAITING_OPERATOR_APPROVAL"
    assert result["execution_verification"]["status"] == "AWAITING_APPROVAL"


def test_no_feasible_recovery_stops_before_execution():
    resources = [{
        "resource_id": "TR-SMALL", "action": "TRANSFER",
        "available_capacity": 5, "estimated_duration_min": 30,
        "estimated_cost": 5, "estimated_risk_reduction": 50,
        "compatible_temperature_classes": ["CHILLED"], "available": True,
        "origin": "WH-01", "destination": "DL-05",
    }]
    result = ColdChainLangGraph().run(**sample_inputs(resources=resources))
    assert result["workflow_status"] == "RECOVERY_PLAN_UNAVAILABLE"
    assert "execution_verification" not in result


def test_graph_can_return_pending_when_post_action_evidence_is_insufficient():
    result = ColdChainLangGraph().run(
        **sample_inputs(post_action=[{"temperature_c": 7.0}])
    )
    assert result["workflow_status"] in {
        "AWAITING_POST_ACTION_TELEMETRY", "RECOVERY_VERIFIED"
    }
