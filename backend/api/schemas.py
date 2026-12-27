"""Request/response schemas for the ColdChain Guardian API."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class RecoveryOptionInput(BaseModel):
    resource_id: str
    action: str
    available_capacity: float
    estimated_duration_min: float
    estimated_cost: float = 0.0
    estimated_risk_reduction: float = 0.0
    compatible_temperature_classes: list[str] = Field(default_factory=list)
    available: bool = True
    origin: str | None = None
    destination: str | None = None


class BatchContextInput(BaseModel):
    quantity: float
    temperature_class: str
    delivery_deadline_min: float
    current_location: str
    delivery_location: str
    available_quantity: float | None = None
    required_quantity: float | None = None
    expiry_remaining_min: float | None = None
    anomaly_probability: float | None = None
    additional_exposure_c_min: float = 0.0
    additional_excursion_duration_min: float = 0.0


class SensorReadingInput(BaseModel):
    temperature_c: float
    dt_min: float = 1.0


class PostActionReadingInput(BaseModel):
    temperature_c: float


class StartWorkflowRequest(BaseModel):
    batch_id: str
    batch_context: BatchContextInput
    sensor_readings: list[SensorReadingInput]
    recovery_options: list[RecoveryOptionInput]
    post_action_readings: list[PostActionReadingInput] = Field(default_factory=list)


class OperatorDecisionRequest(BaseModel):
    approved: bool
    note: str = Field(default="", max_length=1000)


class WorkflowResponse(BaseModel):
    thread_id: str
    workflow_status: str
    current_stage: str | None = None
    trace: list[str] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
