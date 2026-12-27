from backend.orchestration.agent_adapters import ColdChainAgentSuite, run_real_agent_workflow


def sample_inputs():
    context = {
        "quantity": 20,
        "temperature_class": "CHILLED",
        "delivery_deadline_min": 120,
        "current_location": "WH-01",
        "delivery_location": "DL-05",
        "available_quantity": 20,
        "required_quantity": 20,
        "expiry_remaining_min": 3000,
    }
    sensors = [
        {"temperature_c": 10.0, "dt_min": 2},
        {"temperature_c": 9.5, "dt_min": 2},
        {"temperature_c": 8.5, "dt_min": 2},
    ]
    resources = [
        {
            "resource_id": "TR-01",
            "action": "REROUTE",
            "available_capacity": 30,
            "estimated_duration_min": 60,
            "estimated_cost": 10,
            "estimated_risk_reduction": 80,
            "compatible_temperature_classes": ["CHILLED"],
            "available": True,
            "origin": "WH-01",
            "destination": "DL-05",
        },
        {
            "resource_id": "TR-02",
            "action": "TRANSFER",
            "available_capacity": 15,
            "estimated_duration_min": 30,
            "estimated_cost": 5,
            "estimated_risk_reduction": 70,
            "compatible_temperature_classes": ["CHILLED"],
            "available": True,
            "origin": "WH-01",
            "destination": "DL-05",
        },
    ]
    post = [
        {"temperature_c": 7.5},
        {"temperature_c": 6.8},
        {"temperature_c": 6.2},
    ]
    return context, sensors, resources, post


def test_real_agents_are_connected_and_plan_is_proposed():
    context, sensors, resources, post = sample_inputs()
    result = run_real_agent_workflow(
        batch_id="BATCH-D15",
        batch_context=context,
        sensor_readings=sensors,
        recovery_options=resources,
        approval_received=True,
        post_action_readings=post,
    )
    assert result["risk_assessment"]["batch_id"] == "BATCH-D15"
    assert result["prioritisation"]["batch_id"] == "BATCH-D15"
    assert result["recovery_plan"]["status"] == "PLAN_PROPOSED"
    assert result["recovery_plan"]["selected_option"]["resource_id"] == "TR-01"
    assert result["execution_verification"]["verification_status"] == "RECOVERY_VERIFIED"
    assert result["workflow_status"] == "RECOVERY_VERIFIED"


def test_real_workflow_does_not_execute_without_approval():
    context, sensors, resources, post = sample_inputs()
    result = run_real_agent_workflow(
        batch_id="BATCH-D15",
        batch_context=context,
        sensor_readings=sensors,
        recovery_options=resources,
        approval_received=False,
        post_action_readings=post,
    )
    assert result["execution_verification"]["execution_status"] == "AWAITING_APPROVAL"
    assert result["workflow_status"] == "AWAITING_OPERATOR_APPROVAL"


def test_real_recovery_agent_rejects_insufficient_capacity_option():
    context, sensors, resources, post = sample_inputs()
    resources = [resources[1]]
    result = run_real_agent_workflow(
        batch_id="BATCH-D15",
        batch_context=context,
        sensor_readings=sensors,
        recovery_options=resources,
        approval_received=True,
        post_action_readings=post,
    )
    assert result["recovery_plan"]["status"] == "NO_FEASIBLE_RECOVERY"
    assert result["execution_verification"] is None
    assert result["workflow_status"] == "RECOVERY_PLAN_UNAVAILABLE"


def test_real_agent_suite_can_be_reused():
    context, sensors, resources, post = sample_inputs()
    suite = ColdChainAgentSuite()
    result = run_real_agent_workflow(
        batch_id="BATCH-D15",
        batch_context=context,
        sensor_readings=sensors,
        recovery_options=resources,
        approval_received=True,
        post_action_readings=post,
        suite=suite,
    )
    assert result["workflow_status"] == "RECOVERY_VERIFIED"
