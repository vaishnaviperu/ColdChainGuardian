# ColdChain Guardian — Day 16: LangGraph Orchestration

## Objective
Replace the custom sequential coordinator with an actual LangGraph `StateGraph`.
The graph calls the real Day 10–13 agents and uses conditional edges to decide
whether to continue, wait for approval, or stop safely.

## Files
- `backend/orchestration/langgraph_workflow.py`
- `tests/test_day16_langgraph_workflow.py`

## Install dependency
Activate your existing virtual environment, then run:

```bash
python -m pip install langgraph
```

If your project maintains `requirements.txt`, add:

```text
langgraph
```

## Run tests

```bash
python -m pytest -q
```

Four Day 16 tests are included. If all previous 88 tests remain green,
the expected total is 92.

## Run the end-to-end demo

```bash
python - <<'PY'
from backend.orchestration.langgraph_workflow import run_langgraph_workflow

batch_context = {
    "quantity": 20,
    "temperature_class": "CHILLED",
    "delivery_deadline_min": 120,
    "current_location": "WH-01",
    "delivery_location": "DL-05",
    "available_quantity": 20,
    "required_quantity": 20,
    "expiry_remaining_min": 3000,
}

recovery_options = [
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
]

result = run_langgraph_workflow(
    batch_id="BATCH-D16",
    batch_context=batch_context,
    sensor_readings=[
        {"temperature_c": 10.0, "dt_min": 2},
        {"temperature_c": 9.5, "dt_min": 2},
        {"temperature_c": 8.5, "dt_min": 2},
    ],
    recovery_options=recovery_options,
    approval_received=True,
    post_action_readings=[
        {"temperature_c": 7.5},
        {"temperature_c": 6.8},
        {"temperature_c": 6.2},
    ],
)

print("WORKFLOW STATUS:", result["workflow_status"])
print("TRACE:", " -> ".join(result["trace"]))
print("RISK:", result.get("risk_assessment"))
print("PRIORITY:", result.get("prioritisation"))
print("RECOVERY PLAN:", result.get("recovery_plan"))
print("VERIFICATION:", result.get("execution_verification"))
PY
```

Expected successful status: `RECOVERY_VERIFIED`.
Expected trace:
`risk_assessment -> inventory_prioritisation -> recovery_planning -> execution_verification`

## Graph structure

```text
START
  |
  v
Risk Assessment
  | success
  v
Inventory Prioritisation
  | success
  v
Recovery Planning
  | feasible plan
  v
Execution & Verification
  |
  v
 END

Risk/inventory errors, or no feasible recovery plan -> END
Execution without approval -> AWAITING_OPERATOR_APPROVAL
```

## Important design notes
- The graph state is a TypedDict shared between nodes.
- Conditional edges stop the graph if an upstream stage fails or no feasible
  recovery option exists.
- Execution node checks explicit operator approval before invoking the
  Day 13 execution/verification function.
- This is a synchronous graph for the current simulation. Human approval is
  supplied as `approval_received`; a future iteration can use LangGraph
  interrupts and checkpoint persistence for a true pause/resume approval flow.
- All temperature bands, exposure thresholds, risk scores and resource
  estimates are illustrative simulation parameters, not validated
  pharmaceutical stability or regulatory rules.
- No real truck, warehouse, inventory, or medicine is controlled.
