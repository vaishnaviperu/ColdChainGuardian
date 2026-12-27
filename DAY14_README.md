# ColdChain Guardian — Day 14: Multi-Agent Workflow Orchestration

## Objective
Coordinate the four implemented agents in one sequential workflow:

1. Temperature Risk Assessment
2. Inventory Prioritisation
3. Recovery Planning
4. Execution and Verification

The workflow passes each agent's output to the next stage, records a trace,
stops if no feasible recovery plan exists, and captures errors in its state.

## Important integration design
Your previous agent modules may expose different public function signatures.
To avoid breaking them, Day 14 uses dependency-injected adapters. Each adapter
accepts one dictionary and returns a mapping, dataclass, or object with
`to_dict()`. The workflow itself does not guess internal method names.

This is a deterministic Python orchestrator and a LangGraph-ready workflow
contract. It does not yet instantiate a LangGraph `StateGraph`; that is a
separate integration step after the real agent interfaces are wired and tested.

## Add files
Merge `backend/orchestration/` into your project and copy
`tests/test_day14_workflow.py` into your existing `tests/` folder.
Copy this README to the repository root.

## Run tests
```bash
python -m pytest -q
```
Seven Day 14 tests are included. If the previous suite had 77 passing tests,
the expected total is 84.

## Quick standalone demonstration
```bash
python - <<'PY'
from backend.orchestration.cold_chain_workflow import ColdChainWorkflow

def risk_agent(payload):
    return {"batch_id": payload["batch_id"], "risk_level": "HIGH", "risk_score": 82}

def inventory_agent(payload):
    return {"priority_band": "URGENT", "rank": 1}

def recovery_agent(payload):
    return {
        "status": "PLAN_PROPOSED",
        "selected_option": {
            "action": "REROUTE", "resource_id": "TR-01", "feasible": True
        },
    }

def execution_agent(payload):
    if not payload["approval_received"]:
        return {"verification_status": "NOT_STARTED"}
    return {
        "execution_status": "SIMULATED_EXECUTION_COMPLETED",
        "verification_status": "RECOVERY_VERIFIED",
    }

workflow = ColdChainWorkflow(
    risk_agent=risk_agent,
    inventory_agent=inventory_agent,
    recovery_agent=recovery_agent,
    execution_agent=execution_agent,
)

result = workflow.run(
    batch_id="BATCH-003",
    batch_context={"quantity": 20, "temperature_class": "CHILLED"},
    sensor_readings=[{"temperature_c": 9.2}],
    recovery_options=[{"resource_id": "TR-01"}],
    approval_received=True,
    post_action_readings=[
        {"temperature_c": 7.5},
        {"temperature_c": 6.8},
        {"temperature_c": 6.2},
    ],
)

print(result.to_dict())
PY
```

## Wiring real agents
Create small adapter functions in your app entry point. For example:

```python
def risk_adapter(payload):
    # Call your existing Day 10 public API here.
    # Convert its result to a dictionary and return it.
    return risk_result

def inventory_adapter(payload):
    # Call Day 11 using the batch fields and risk result.
    return prioritisation_result

def recovery_adapter(payload):
    # Call Day 12 with batch, risk, priority and candidate resources.
    return recovery_plan

def execution_adapter(payload):
    # Call Day 13 with recovery_plan, post_action_readings,
    # and approval_received.
    return verification_result
```

Map the actual field names from your existing modules; do not invent defaults
for missing safety-critical values. Keep operator approval explicit.

## Status outcomes
- `RECOVERY_VERIFIED`
- `AWAITING_OPERATOR_APPROVAL`
- `AWAITING_POST_ACTION_TELEMETRY`
- `RECOVERY_PENDING`
- `RECOVERY_REQUIRES_ESCALATION`
- `RECOVERY_PLAN_UNAVAILABLE`
- `WORKFLOW_ERROR`

## Scope
This is a software-only orchestration layer. It does not control real cold-chain
equipment or make real product release/discard decisions.
