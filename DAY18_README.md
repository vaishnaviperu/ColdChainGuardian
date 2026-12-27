# ColdChain Guardian — Day 18: FastAPI Backend

## Objective
Expose the Day 17 persistent human-approval workflow through REST endpoints.
This creates a backend interface that a future React dashboard can call.

## Files
- `backend/api/__init__.py`
- `backend/api/schemas.py`
- `backend/api/app.py`
- `tests/test_day18_api.py`

## Install dependencies

```bash
python -m pip install fastapi "uvicorn[standard]" httpx
```

Add to `requirements.txt`:

```text
fastapi
uvicorn[standard]
httpx
```

Day 17 dependencies `langgraph` and `langgraph-checkpoint-sqlite` must also
remain installed.

## Add files

Merge the `backend/api` folder and copy the Day 18 test into `tests/`.

## Run tests

```bash
python -m pytest -q
```

Five tests are included. If the previous suite had 96 passing tests, expected
total is 101.

## Start API server

```bash
uvicorn backend.api.app:app --reload
```

Open interactive API documentation:
`http://127.0.0.1:8000/docs`

Health endpoint:
`GET http://127.0.0.1:8000/health`

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/v1/workflows/{thread_id}/start` | Start and pause for approval |
| GET | `/api/v1/workflows/{thread_id}` | Read saved workflow state |
| POST | `/api/v1/workflows/{thread_id}/decision` | Approve or reject |

## Example request body for starting a workflow

```json
{
  "batch_id": "BATCH-API-18",
  "batch_context": {
    "quantity": 20,
    "temperature_class": "CHILLED",
    "delivery_deadline_min": 120,
    "current_location": "WH-01",
    "delivery_location": "DL-05",
    "available_quantity": 20,
    "required_quantity": 20,
    "expiry_remaining_min": 3000
  },
  "sensor_readings": [
    {"temperature_c": 10.0, "dt_min": 2},
    {"temperature_c": 9.5, "dt_min": 2},
    {"temperature_c": 8.5, "dt_min": 2}
  ],
  "recovery_options": [
    {
      "resource_id": "TR-01",
      "action": "REROUTE",
      "available_capacity": 30,
      "estimated_duration_min": 60,
      "estimated_cost": 10,
      "estimated_risk_reduction": 80,
      "compatible_temperature_classes": ["CHILLED"],
      "available": true,
      "origin": "WH-01",
      "destination": "DL-05"
    }
  ],
  "post_action_readings": [
    {"temperature_c": 7.5},
    {"temperature_c": 6.8},
    {"temperature_c": 6.2}
  ]
}
```

Start with:
`POST /api/v1/workflows/BATCH-API-18/start`

The response should report `AWAITING_OPERATOR_APPROVAL`.

Approve:
`POST /api/v1/workflows/BATCH-API-18/decision`

```json
{"approved": true, "note": "Approved by operator"}
```

Reject instead:

```json
{"approved": false, "note": "Recovery option rejected"}
```

## Notes
- The `thread_id` identifies the persisted LangGraph workflow. Use a unique ID
  for each simulation run.
- The API validates incoming request shapes with Pydantic.
- Workflow state is stored in the SQLite checkpoint file configured by
  `create_app()`.
- This API is a local simulation backend; it does not authenticate users or
  authorize real operational decisions. Add authentication/authorization
  before exposing it beyond a trusted local development environment.
- No real dispatch, transfer, release, or discard occurs.
