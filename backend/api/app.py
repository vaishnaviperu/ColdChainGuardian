"""FastAPI endpoints for starting and controlling simulated workflows."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from backend.api.schemas import (
    OperatorDecisionRequest,
    StartWorkflowRequest,
    WorkflowResponse,
)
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
        version="1.0.0",
        description=(
            "API for the software-only cold-chain simulation. "
            "All recovery execution is simulated and requires operator approval."
        ),
    )
    workflow = HumanApprovalWorkflow(db_path=db_path)
    api.state.workflow = workflow

    @api.get("/health")
    def health():
        return {"status": "ok", "service": "coldchain-guardian-api"}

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
                sensor_readings=[item.model_dump() for item in request.sensor_readings],
                recovery_options=[item.model_dump() for item in request.recovery_options],
                post_action_readings=[
                    item.model_dump() for item in request.post_action_readings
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
                raise HTTPException(status_code=404, detail="Workflow thread not found")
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
