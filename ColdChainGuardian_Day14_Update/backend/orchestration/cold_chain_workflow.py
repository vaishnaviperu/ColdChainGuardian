"""Day 14: dependency-injected multi-agent workflow coordinator.

The coordinator deliberately uses adapters (callables) so it does not assume
specific method names or constructor signatures inside individual agents.
Connect each existing agent through a small wrapper in the application layer.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Mapping, Optional


AgentCallable = Callable[[dict[str, Any]], Any]


@dataclass
class WorkflowState:
    batch_id: str
    batch_context: dict[str, Any]
    sensor_readings: list[dict[str, Any]]
    recovery_options: list[dict[str, Any]] = field(default_factory=list)
    risk_assessment: Optional[dict[str, Any]] = None
    prioritisation: Optional[dict[str, Any]] = None
    recovery_plan: Optional[dict[str, Any]] = None
    execution_verification: Optional[dict[str, Any]] = None
    workflow_status: str = "INITIALIZED"
    current_stage: str = "START"
    approval_received: bool = False
    errors: list[str] = field(default_factory=list)
    trace: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _as_dict(value: Any, label: str) -> dict[str, Any]:
    if hasattr(value, "to_dict") and callable(value.to_dict):
        value = value.to_dict()
    elif hasattr(value, "__dataclass_fields__"):
        value = asdict(value)
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must return a mapping, dataclass, or object with to_dict()")
    return dict(value)


class ColdChainWorkflow:
    """Coordinate risk, inventory, planning and verification agents.

    Each injected callable accepts one dictionary payload and returns a
    mapping-like result. This makes the orchestration independent of the
    internal APIs of the individual agent implementations.
    """

    def __init__(
        self,
        *,
        risk_agent: AgentCallable,
        inventory_agent: AgentCallable,
        recovery_agent: AgentCallable,
        execution_agent: AgentCallable,
    ) -> None:
        self.risk_agent = risk_agent
        self.inventory_agent = inventory_agent
        self.recovery_agent = recovery_agent
        self.execution_agent = execution_agent

    def run(
        self,
        *,
        batch_id: str,
        batch_context: Mapping[str, Any],
        sensor_readings: list[dict[str, Any]],
        recovery_options: list[dict[str, Any]],
        approval_received: bool = False,
        post_action_readings: Optional[list[dict[str, Any]]] = None,
    ) -> WorkflowState:
        if not str(batch_id).strip():
            raise ValueError("batch_id is required")
        if not isinstance(batch_context, Mapping):
            raise TypeError("batch_context must be a mapping")
        if not isinstance(sensor_readings, list):
            raise TypeError("sensor_readings must be a list")
        if not isinstance(recovery_options, list):
            raise TypeError("recovery_options must be a list")

        state = WorkflowState(
            batch_id=str(batch_id),
            batch_context=dict(batch_context),
            sensor_readings=list(sensor_readings),
            recovery_options=list(recovery_options),
            approval_received=bool(approval_received),
        )

        try:
            state.current_stage = "TEMPERATURE_RISK_ASSESSMENT"
            state.trace.append({"stage": state.current_stage, "status": "RUNNING"})
            risk = _as_dict(
                self.risk_agent({
                    "batch_id": state.batch_id,
                    "batch_context": state.batch_context,
                    "sensor_readings": state.sensor_readings,
                }),
                "risk_agent",
            )
            state.risk_assessment = risk
            state.trace[-1]["status"] = "COMPLETED"

            state.current_stage = "INVENTORY_PRIORITISATION"
            state.trace.append({"stage": state.current_stage, "status": "RUNNING"})
            priority = _as_dict(
                self.inventory_agent({
                    "batch_id": state.batch_id,
                    "batch_context": state.batch_context,
                    "risk_assessment": risk,
                }),
                "inventory_agent",
            )
            state.prioritisation = priority
            state.trace[-1]["status"] = "COMPLETED"

            state.current_stage = "RECOVERY_PLANNING"
            state.trace.append({"stage": state.current_stage, "status": "RUNNING"})
            plan = _as_dict(
                self.recovery_agent({
                    "batch_id": state.batch_id,
                    "batch_context": state.batch_context,
                    "risk_assessment": risk,
                    "prioritisation": priority,
                    "recovery_options": state.recovery_options,
                }),
                "recovery_agent",
            )
            state.recovery_plan = plan
            state.trace[-1]["status"] = "COMPLETED"

            selected = plan.get("selected_option")
            if plan.get("status") != "PLAN_PROPOSED" or not isinstance(selected, Mapping):
                state.workflow_status = "RECOVERY_PLAN_UNAVAILABLE"
                state.current_stage = "END"
                state.trace.append({"stage": "EXECUTION_VERIFICATION", "status": "SKIPPED_NO_FEASIBLE_PLAN"})
                return state

            state.current_stage = "EXECUTION_VERIFICATION"
            state.trace.append({"stage": state.current_stage, "status": "RUNNING"})
            verification = _as_dict(
                self.execution_agent({
                    "batch_id": state.batch_id,
                    "recovery_plan": plan,
                    "post_action_readings": list(post_action_readings or []),
                    "approval_received": state.approval_received,
                }),
                "execution_agent",
            )
            state.execution_verification = verification
            state.trace[-1]["status"] = "COMPLETED"

            verification_status = verification.get("verification_status")
            if verification_status == "RECOVERY_VERIFIED":
                state.workflow_status = "RECOVERY_VERIFIED"
            elif verification_status == "NOT_STARTED":
                state.workflow_status = "AWAITING_OPERATOR_APPROVAL"
            elif verification_status == "INSUFFICIENT_EVIDENCE":
                state.workflow_status = "AWAITING_POST_ACTION_TELEMETRY"
            elif verification_status == "RECOVERY_PENDING":
                state.workflow_status = "RECOVERY_PENDING"
            elif verification_status == "RECOVERY_FAILED_OR_UNSTABLE":
                state.workflow_status = "RECOVERY_REQUIRES_ESCALATION"
            else:
                state.workflow_status = "EXECUTION_REVIEW_REQUIRED"

            state.current_stage = "END"
            return state

        except Exception as exc:
            state.workflow_status = "WORKFLOW_ERROR"
            state.errors.append(f"{type(exc).__name__}: {exc}")
            state.trace.append({"stage": state.current_stage, "status": "FAILED"})
            state.current_stage = "END"
            return state


def create_workflow(
    *,
    risk_agent: AgentCallable,
    inventory_agent: AgentCallable,
    recovery_agent: AgentCallable,
    execution_agent: AgentCallable,
) -> ColdChainWorkflow:
    """Factory for application wiring and tests."""
    return ColdChainWorkflow(
        risk_agent=risk_agent,
        inventory_agent=inventory_agent,
        recovery_agent=recovery_agent,
        execution_agent=execution_agent,
    )
