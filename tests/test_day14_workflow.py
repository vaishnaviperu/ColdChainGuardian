from backend.orchestration.cold_chain_workflow import ColdChainWorkflow


def make_agents(verification_status="RECOVERY_VERIFIED", plan_status="PLAN_PROPOSED"):
    calls = []

    def risk(payload):
        calls.append("risk")
        return {"risk_level": "HIGH", "risk_score": 82, "batch_id": payload["batch_id"]}

    def inventory(payload):
        calls.append("inventory")
        assert payload["risk_assessment"]["risk_level"] == "HIGH"
        return {"priority_band": "URGENT", "rank": 1}

    def recovery(payload):
        calls.append("recovery")
        assert payload["prioritisation"]["priority_band"] == "URGENT"
        return {
            "status": plan_status,
            "selected_option": {
                "action": "REROUTE", "resource_id": "TR-01", "feasible": True
            } if plan_status == "PLAN_PROPOSED" else None,
        }

    def execution(payload):
        calls.append("execution")
        assert payload["recovery_plan"]["status"] == "PLAN_PROPOSED"
        return {
            "execution_status": "SIMULATED_EXECUTION_COMPLETED" if payload["approval_received"] else "AWAITING_APPROVAL",
            "verification_status": verification_status if payload["approval_received"] else "NOT_STARTED",
            "approval_received": payload["approval_received"],
        }

    return calls, risk, inventory, recovery, execution


def test_workflow_runs_agents_in_expected_order():
    calls, risk, inventory, recovery, execution = make_agents()
    workflow = ColdChainWorkflow(
        risk_agent=risk, inventory_agent=inventory,
        recovery_agent=recovery, execution_agent=execution
    )
    state = workflow.run(
        batch_id="B-14", batch_context={"quantity": 20},
        sensor_readings=[{"temperature_c": 9}],
        recovery_options=[{"resource_id": "TR-01"}],
        approval_received=True, post_action_readings=[{"temperature_c": 5}],
    )
    assert calls == ["risk", "inventory", "recovery", "execution"]
    assert state.workflow_status == "RECOVERY_VERIFIED"
    assert len(state.trace) == 4


def test_workflow_waits_for_operator_approval():
    _, risk, inventory, recovery, execution = make_agents()
    workflow = ColdChainWorkflow(
        risk_agent=risk, inventory_agent=inventory,
        recovery_agent=recovery, execution_agent=execution
    )
    state = workflow.run(
        batch_id="B-14", batch_context={},
        sensor_readings=[], recovery_options=[], approval_received=False
    )
    assert state.workflow_status == "AWAITING_OPERATOR_APPROVAL"


def test_execution_is_skipped_when_no_feasible_plan():
    calls, risk, inventory, recovery, execution = make_agents(plan_status="NO_FEASIBLE_RECOVERY")
    workflow = ColdChainWorkflow(
        risk_agent=risk, inventory_agent=inventory,
        recovery_agent=recovery, execution_agent=execution
    )
    state = workflow.run(
        batch_id="B-14", batch_context={},
        sensor_readings=[], recovery_options=[], approval_received=True
    )
    assert calls == ["risk", "inventory", "recovery"]
    assert state.workflow_status == "RECOVERY_PLAN_UNAVAILABLE"
    assert state.execution_verification is None


def test_workflow_maps_pending_and_failed_verification():
    for verification, expected in [
        ("RECOVERY_PENDING", "RECOVERY_PENDING"),
        ("RECOVERY_FAILED_OR_UNSTABLE", "RECOVERY_REQUIRES_ESCALATION"),
        ("INSUFFICIENT_EVIDENCE", "AWAITING_POST_ACTION_TELEMETRY"),
    ]:
        _, risk, inventory, recovery, execution = make_agents(verification_status=verification)
        workflow = ColdChainWorkflow(
            risk_agent=risk, inventory_agent=inventory,
            recovery_agent=recovery, execution_agent=execution
        )
        state = workflow.run(
            batch_id="B-14", batch_context={},
            sensor_readings=[], recovery_options=[], approval_received=True
        )
        assert state.workflow_status == expected


def test_agent_error_is_captured_in_workflow_state():
    def broken(_):
        raise RuntimeError("risk service unavailable")
    _, _, inventory, recovery, execution = make_agents()
    workflow = ColdChainWorkflow(
        risk_agent=broken, inventory_agent=inventory,
        recovery_agent=recovery, execution_agent=execution
    )
    state = workflow.run(
        batch_id="B-14", batch_context={},
        sensor_readings=[], recovery_options=[]
    )
    assert state.workflow_status == "WORKFLOW_ERROR"
    assert "risk service unavailable" in state.errors[0]


def test_batch_id_is_required():
    _, risk, inventory, recovery, execution = make_agents()
    workflow = ColdChainWorkflow(
        risk_agent=risk, inventory_agent=inventory,
        recovery_agent=recovery, execution_agent=execution
    )
    import pytest
    with pytest.raises(ValueError, match="batch_id"):
        workflow.run(batch_id="", batch_context={}, sensor_readings=[], recovery_options=[])


def test_agent_dataclass_result_is_normalized():
    from dataclasses import dataclass
    @dataclass
    class Risk:
        risk_level: str = "HIGH"
    calls, _, inventory, recovery, execution = make_agents()
    def risk(_):
        calls.append("risk")
        return Risk()
    workflow = ColdChainWorkflow(
        risk_agent=risk, inventory_agent=inventory,
        recovery_agent=recovery, execution_agent=execution
    )
    state = workflow.run(
        batch_id="B-14", batch_context={},
        sensor_readings=[], recovery_options=[], approval_received=True
    )
    assert state.risk_assessment == {"risk_level": "HIGH"}
