import pytest
from backend.agents.execution_verification_agent import (
    ExecutionVerificationAgent, VerificationProfile, execute_and_verify_recovery
)

def plan(status="PLAN_PROPOSED", feasible=True):
    return {
        "batch_id": "B-13",
        "status": status,
        "selected_option": {
            "action": "REROUTE",
            "resource_id": "TR-01",
            "feasible": feasible,
        } if status == "PLAN_PROPOSED" else None,
    }

def readings(values):
    return [{"temperature_c": x} for x in values]

def test_execution_waits_for_operator_approval():
    result = ExecutionVerificationAgent().execute_and_verify(
        plan(), readings([5, 5, 5]), approval_received=False
    )
    assert result.execution_status == "AWAITING_APPROVAL"
    assert result.verification_status == "NOT_STARTED"

def test_three_consecutive_in_range_readings_verify_recovery():
    result = ExecutionVerificationAgent().execute_and_verify(
        plan(), readings([9, 7, 6, 5]), approval_received=True
    )
    assert result.verification_status == "RECOVERY_VERIFIED"
    assert result.consecutive_in_range_readings == 3

def test_all_in_range_but_too_few_readings_remains_pending():
    result = ExecutionVerificationAgent().execute_and_verify(
        plan(), readings([5, 6]), approval_received=True
    )
    assert result.verification_status == "RECOVERY_PENDING"

def test_out_of_range_latest_reading_does_not_verify_recovery():
    result = ExecutionVerificationAgent().execute_and_verify(
        plan(), readings([5, 6, 9]), approval_received=True
    )
    assert result.verification_status == "RECOVERY_FAILED_OR_UNSTABLE"

def test_no_feasible_plan_escalates_without_execution():
    result = ExecutionVerificationAgent().execute_and_verify(
        plan(status="NO_FEASIBLE_RECOVERY"), readings([5]), approval_received=True
    )
    assert result.execution_status == "NOT_EXECUTED"
    assert result.next_action == "ESCALATE_FOR_MANUAL_RECOVERY_PLANNING"

def test_approved_plan_without_telemetry_requests_readings():
    result = ExecutionVerificationAgent().execute_and_verify(
        plan(), [], approval_received=True
    )
    assert result.verification_status == "INSUFFICIENT_EVIDENCE"

def test_invalid_selected_option_is_rejected():
    with pytest.raises(ValueError, match="not marked feasible"):
        ExecutionVerificationAgent().execute_and_verify(
            plan(feasible=False), readings([5, 5, 5]), approval_received=True
        )

def test_invalid_temperature_reading_is_rejected():
    with pytest.raises(ValueError, match="numeric"):
        ExecutionVerificationAgent().execute_and_verify(
            plan(), [{"temperature_c": "cold"}], approval_received=True
        )

def test_custom_verification_profile():
    profile = VerificationProfile(min_temp_c=0, max_temp_c=5, required_consecutive_in_range=2)
    result = ExecutionVerificationAgent(profile).execute_and_verify(
        plan(), readings([4, 5]), approval_received=True
    )
    assert result.verification_status == "RECOVERY_VERIFIED"

def test_missing_batch_id_is_rejected():
    with pytest.raises(ValueError, match="batch_id"):
        ExecutionVerificationAgent().execute_and_verify(
            {"status": "PLAN_PROPOSED"}, readings([5]), approval_received=True
        )
