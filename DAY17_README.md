# ColdChain Guardian — Day 17: Human Approval & Persistent Checkpointing

## Objective
Pause the LangGraph workflow when a feasible recovery plan is ready, request an
explicit operator decision, and resume the same workflow thread after approval
or rejection. SQLite stores graph checkpoints so a paused workflow can be
resumed by a new application instance.

## Files
- `backend/orchestration/human_approval_workflow.py`
- `tests/test_day17_human_approval_workflow.py`

## Install dependencies

```bash
python -m pip install langgraph langgraph-checkpoint-sqlite
```

Add to `requirements.txt`:

```text
langgraph
langgraph-checkpoint-sqlite
```

## Run tests

```bash
python -m pytest -q
```

Four tests are included. If the previous suite has 92 passing tests, expected
total is 96.

## Start and pause at approval

```python
from backend.orchestration.human_approval_workflow import HumanApprovalWorkflow

app = HumanApprovalWorkflow("outputs/coldchain_checkpoints.sqlite")
result = app.start(thread_id="batch-d17-demo", **workflow_inputs)
print(result["workflow_status"])  # AWAITING_OPERATOR_APPROVAL
```

`workflow_inputs` should contain the same fields as the Day 16 demo:
`batch_id`, `batch_context`, `sensor_readings`, `recovery_options`, and
`post_action_readings`.

The graph emits an interrupt payload containing the batch ID, selected
resource/action, estimated duration, and estimated risk reduction. In an
application UI, show that payload to the operator for review.

## Resume after approval or rejection

```python
approved_result = app.resume(
    thread_id="batch-d17-demo",
    approved=True,
    note="Operator approved the simulated recovery plan",
)
print(approved_result["workflow_status"])  # RECOVERY_VERIFIED
```

For rejection:

```python
rejected_result = app.resume(
    thread_id="batch-d17-demo",
    approved=False,
    note="Operator rejected the proposed recovery plan",
)
print(rejected_result["workflow_status"])  # OPERATOR_REJECTED_RECOVERY
```

Close the app's SQLite connection when finished:

```python
app.close()
```

## Persistence demonstration
1. Create `HumanApprovalWorkflow` with a file-backed SQLite path.
2. Call `start()` with a unique thread ID. It pauses at the approval interrupt.
3. Close the first workflow instance (simulates application shutdown).
4. Create a new instance using the same SQLite path.
5. Call `resume()` with the same thread ID and operator decision.

The test `test_checkpoint_can_be_resumed_by_new_workflow_instance` exercises this
restart/resume sequence.

## Graph structure

```text
START -> Risk -> Inventory -> Recovery Plan
                                |
                       feasible plan?
                         /       \
                       no         yes
                       |           |
                      END     HUMAN APPROVAL
                                  |
                           approve / reject
                             /       \
                          approve   reject
                            |         |
                        Execute     END
                            |
                           END
```

## Safety and scope
- Approval is a simulated operator decision. No real-world action is performed.
- Rejection prevents the execution node from running.
- All temperature bands, risk scores, exposure calculations and recovery
  estimates remain illustrative simulation parameters.
- SQLite checkpointing persists workflow state, not external truck or
  warehouse operations.
- Keep checkpoint database files out of Git if they contain operational data.
