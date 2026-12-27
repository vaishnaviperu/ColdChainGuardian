import pytest

pytest.importorskip("langgraph")
pytest.importorskip("langgraph.checkpoint.sqlite")

from backend.orchestration.human_approval_workflow import HumanApprovalWorkflow


def inputs():
    return {
        "batch_id": "BATCH-D17",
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
        "recovery_options": [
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
        "post_action_readings": [
            {"temperature_c": 7.5}, {"temperature_c": 6.8}, {"temperature_c": 6.2}
        ],
    }


def test_workflow_pauses_for_operator_approval(tmp_path):
    app = HumanApprovalWorkflow(str(tmp_path / "approval.sqlite"))
    try:
        result = app.start(thread_id="pause-test", **inputs())
        assert result["workflow_status"] == "AWAITING_OPERATOR_APPROVAL"
        assert result["current_stage"] == "recovery_planning"
        snapshot = app.get_state(thread_id="pause-test")
        assert snapshot.next
        assert snapshot.tasks
        assert snapshot.tasks[0].interrupts
    finally:
        app.close()


def test_approval_resumes_and_verifies_recovery(tmp_path):
    app = HumanApprovalWorkflow(str(tmp_path / "approve.sqlite"))
    try:
        app.start(thread_id="approve-test", **inputs())
        result = app.resume(thread_id="approve-test", approved=True, note="Approved")
        assert result["workflow_status"] == "RECOVERY_VERIFIED"
        assert result["approval_received"] is True
        assert result["execution_verification"] is not None
    finally:
        app.close()


def test_rejection_resumes_without_execution(tmp_path):
    app = HumanApprovalWorkflow(str(tmp_path / "reject.sqlite"))
    try:
        result = app.start(thread_id="reject-test", **inputs())
        result = app.resume(thread_id="reject-test", approved=False, note="Reject")
        assert result["workflow_status"] == "OPERATOR_REJECTED_RECOVERY"
        assert result["approval_received"] is False
        assert "execution_verification" not in result
    finally:
        app.close()


def test_checkpoint_can_be_resumed_by_new_workflow_instance(tmp_path):
    db_path = str(tmp_path / "persistent.sqlite")
    first = HumanApprovalWorkflow(db_path)
    first.start(thread_id="restart-test", **inputs())
    first.close()

    second = HumanApprovalWorkflow(db_path)
    try:
        result = second.resume(thread_id="restart-test", approved=True, note="Resume after restart")
        assert result["workflow_status"] == "RECOVERY_VERIFIED"
    finally:
        second.close()
