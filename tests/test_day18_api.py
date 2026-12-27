import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("langgraph.checkpoint.sqlite")

from fastapi.testclient import TestClient
from backend.api.app import create_app


def payload():
    return {
        "batch_id": "BATCH-API-18",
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


def test_health_endpoint(tmp_path):
    app = create_app(str(tmp_path / "health.sqlite"))
    try:
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            assert response.json()["status"] == "ok"
    finally:
        app.state.workflow.close()


def test_start_workflow_pauses_for_operator(tmp_path):
    app = create_app(str(tmp_path / "start.sqlite"))
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/workflows/api-start-18/start", json=payload()
            )
            assert response.status_code == 202
            body = response.json()
            assert body["workflow_status"] == "AWAITING_OPERATOR_APPROVAL"
            assert body["thread_id"] == "api-start-18"
    finally:
        app.state.workflow.close()


def test_operator_approval_resumes_workflow(tmp_path):
    app = create_app(str(tmp_path / "approve.sqlite"))
    try:
        with TestClient(app) as client:
            started = client.post(
                "/api/v1/workflows/api-approve-18/start", json=payload()
            )
            assert started.status_code == 202
            response = client.post(
                "/api/v1/workflows/api-approve-18/decision",
                json={"approved": True, "note": "Approved in test"},
            )
            assert response.status_code == 200
            assert response.json()["workflow_status"] == "RECOVERY_VERIFIED"
    finally:
        app.state.workflow.close()


def test_operator_rejection_stops_before_execution(tmp_path):
    app = create_app(str(tmp_path / "reject.sqlite"))
    try:
        with TestClient(app) as client:
            client.post("/api/v1/workflows/api-reject-18/start", json=payload())
            response = client.post(
                "/api/v1/workflows/api-reject-18/decision",
                json={"approved": False, "note": "Rejected in test"},
            )
            assert response.status_code == 200
            body = response.json()
            assert body["workflow_status"] == "OPERATOR_REJECTED_RECOVERY"
            assert "execution_verification" not in body["data"]
    finally:
        app.state.workflow.close()


def test_decision_rejected_when_workflow_is_not_waiting(tmp_path):
    app = create_app(str(tmp_path / "conflict.sqlite"))
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/workflows/nonexistent/decision",
                json={"approved": True},
            )
            assert response.status_code == 409
    finally:
        app.state.workflow.close()
