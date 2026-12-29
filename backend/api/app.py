
"""FastAPI endpoints for simulation, workflows and Day 27 context intelligence."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.api.schemas import (
    OperatorDecisionRequest,
    StartWorkflowRequest,
    WorkflowResponse,
)
from backend.api.simulation_service import SimulationService
from backend.api.context_service import ContextService
from backend.orchestration.human_approval_workflow import HumanApprovalWorkflow


def _jsonable(value: Any) -> Any:
    """Convert common Python values into JSON-safe values."""
    if hasattr(value, "model_dump") and callable(value.model_dump):
        return _jsonable(value.model_dump())
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _jsonable(value.to_dict())
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "__dict__"):
        return _jsonable(vars(value))
    return str(value)


def _response(thread_id: str, state: dict[str, Any]) -> dict[str, Any]:
    safe = _jsonable(state)
    return {
        "thread_id": thread_id,
        "workflow_status": safe.get("workflow_status", "UNKNOWN"),
        "current_stage": safe.get("current_stage"),
        "trace": safe.get("trace", []),
        "data": safe,
    }


def create_app(db_path: str = "outputs/coldchain_checkpoints.sqlite") -> FastAPI:
    api = FastAPI(
        title="ColdChain Guardian API",
        version="1.2.0",
        description=(
            "API for the software-only cold-chain simulation and "
            "Day 27 weather, routing and context intelligence. "
            "Recovery execution remains simulated and requires operator approval."
        ),
    )

    api.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    workflow = HumanApprovalWorkflow(db_path=db_path)
    telemetry = SimulationService()
    context = ContextService()

    api.state.workflow = workflow
    api.state.simulation_service = telemetry
    api.state.context_service = context

    @api.get("/health")
    def health():
        return {"status": "ok", "service": "coldchain-guardian-api"}

    # Day 27 context intelligence endpoints.

    @api.get("/api/v1/context/weather")
    def context_weather():
        try:
            return context.weather_forecast()
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @api.get("/api/v1/context/route")
    def context_route(
        origin: str = Query(..., min_length=1),
        destination: str = Query(..., min_length=1),
    ):
        try:
            return context.route_estimate(origin, destination)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Routing service failed: {exc}",
            ) from exc

    @api.post("/api/v1/context/assess")
    def context_assessment(request: dict[str, Any]):
        reading = request.get("reading")
        origin = request.get("origin")
        destination = request.get("destination")

        if not isinstance(reading, dict):
            raise HTTPException(
                status_code=422,
                detail="A sensor reading object is required.",
            )

        if not origin or not destination:
            raise HTTPException(
                status_code=422,
                detail="Both origin and destination are required.",
            )

        try:
            route = context.route_estimate(
                str(origin),
                str(destination),
            )
            return context.assess_context(
                reading=reading,
                route=route,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Context assessment failed: {exc}",
            ) from exc

    # Existing simulation and telemetry endpoints.

    @api.post("/api/v1/simulation/start")
    def start_simulation():
        try:
            return telemetry.start()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @api.get("/api/v1/simulation/status")
    def simulation_status():
        return telemetry.status()

    @api.get("/api/v1/fleet")
    def fleet():
        items = telemetry.fleet()
        return {"items": items, "count": len(items)}

    @api.get("/api/v1/warehouses")
    def warehouses():
        items = telemetry.warehouses()
        return {"items": items, "count": len(items)}

    @api.get("/api/v1/batches")
    def batches():
        items = telemetry.batches()
        return {"items": items, "count": len(items)}

    @api.get("/api/v1/telemetry/trucks")
    def truck_telemetry(
        truck_id: str | None = None,
        limit: int = Query(default=1000, ge=1, le=5000),
    ):
        return {"items": telemetry.truck_telemetry(truck_id, limit)}

    @api.get("/api/v1/telemetry/warehouses")
    def warehouse_telemetry(
        warehouse_id: str | None = None,
        limit: int = Query(default=1000, ge=1, le=5000),
    ):
        return {"items": telemetry.warehouse_telemetry(warehouse_id, limit)}

    @api.get("/api/v1/incidents")
    def incidents(limit: int = Query(default=200, ge=1, le=1000)):
        items = telemetry.incidents(limit)
        return {"items": items, "count": len(items)}

    # Existing human-approval workflow endpoints.

    @api.post(
        "/api/v1/workflows/{thread_id}/start",
        response_model=WorkflowResponse,
        status_code=202,
    )
    def start_workflow(thread_id: str, request: StartWorkflowRequest):
        try:
            result = workflow.start(
                thread_id=thread_id,
                batch_id=request.batch_id,
                batch_context=request.batch_context.model_dump(),
                sensor_readings=[
                    item.model_dump() for item in request.sensor_readings
                ],
                recovery_options=[
                    item.model_dump() for item in request.recovery_options
                ],
                post_action_readings=[
                    item.model_dump()
                    for item in request.post_action_readings
                ],
            )
            return _response(thread_id, result)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get(
        "/api/v1/workflows/{thread_id}",
        response_model=WorkflowResponse,
    )
    def get_workflow(thread_id: str):
        try:
            snapshot = workflow.get_state(thread_id=thread_id)
            if not snapshot.values and not snapshot.next:
                raise HTTPException(
                    status_code=404,
                    detail="Workflow thread not found",
                )
            values = dict(snapshot.values)
            values["is_paused"] = bool(snapshot.next)
            values["next_nodes"] = list(snapshot.next)
            return _response(thread_id, values)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post(
        "/api/v1/workflows/{thread_id}/decision",
        response_model=WorkflowResponse,
    )
    def submit_decision(thread_id: str, request: OperatorDecisionRequest):
        try:
            snapshot = workflow.get_state(thread_id=thread_id)
            if not snapshot.next:
                raise HTTPException(
                    status_code=409,
                    detail="Workflow is not paused and awaiting an operator decision",
                )
            result = workflow.resume(
                thread_id=thread_id,
                approved=request.approved,
                note=request.note,
            )
            return _response(thread_id, result)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return api


app = create_app()
