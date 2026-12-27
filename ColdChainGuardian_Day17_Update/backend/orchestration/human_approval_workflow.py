"""Day 17: Human-in-the-loop approval with SQLite checkpoint persistence."""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, is_dataclass
from typing import Any, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from backend.agents.temperature_risk_agent import TemperatureRiskAssessmentAgent
from backend.agents.inventory_prioritisation_agent import InventoryPrioritisationAgent
from backend.agents.recovery_planning_agent import RecoveryPlanningAgent
from backend.agents.execution_verification_agent import execute_and_verify_recovery


class ApprovalWorkflowState(TypedDict, total=False):
    batch_id: str
    batch_context: dict[str, Any]
    sensor_readings: list[dict[str, Any]]
    recovery_options: list[dict[str, Any]]
    post_action_readings: list[dict[str, Any]]

    risk_assessment: Any
    prioritisation: Any
    recovery_plan: Any
    approval_decision: dict[str, Any]
    approval_received: bool
    execution_verification: dict[str, Any]

    workflow_status: str
    current_stage: str
    trace: list[str]
    error: str


def _plain(value: Any) -> Any:
    """Recursively normalize agent dataclasses/objects to serializable values."""
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _plain(value.to_dict())
    if is_dataclass(value) and not isinstance(value, type):
        return _plain(asdict(value))
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if hasattr(value, "__dict__"):
        return _plain(vars(value))
    return value


class HumanApprovalWorkflow:
    """Persistent LangGraph workflow.

    Keep one instance open while running/resuming a workflow. The SQLite
    database stores checkpoints, so a new instance using the same database
    can resume a paused thread after an application restart.
    """

    def __init__(self, db_path: str = "outputs/coldchain_checkpoints.sqlite") -> None:
        from pathlib import Path

        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(str(path), check_same_thread=False)
        self._checkpointer = SqliteSaver(self._connection)
        self._checkpointer.setup()

        self.risk_agent = TemperatureRiskAssessmentAgent()
        self.inventory_agent = InventoryPrioritisationAgent()
        self.recovery_agent = RecoveryPlanningAgent()
        self.graph = self._build_graph()

    @staticmethod
    def _trace(state: ApprovalWorkflowState, stage: str) -> list[str]:
        return [*state.get("trace", []), stage]

    def risk_node(self, state: ApprovalWorkflowState) -> dict[str, Any]:
        context = state.get("batch_context", {})
        risk = self.risk_agent.assess(
            state["batch_id"],
            state.get("sensor_readings", []),
            anomaly_probability=context.get("anomaly_probability"),
            additional_exposure_c_min=context.get("additional_exposure_c_min", 0.0),
            additional_excursion_duration_min=context.get(
                "additional_excursion_duration_min", 0.0
            ),
        )
        return {
            "risk_assessment": _plain(risk),
            "workflow_status": "RISK_ASSESSED",
            "current_stage": "risk_assessment",
            "trace": self._trace(state, "risk_assessment"),
        }

    def inventory_node(self, state: ApprovalWorkflowState) -> dict[str, Any]:
        context = dict(state.get("batch_context", {}))
        risk = _plain(state["risk_assessment"])
        context.update({
            "batch_id": state["batch_id"],
            "risk_score": risk.get("risk_score", risk.get("score", 0.0)),
            "risk_level": risk.get("risk_level", "LOW"),
        })
        priorities = self.inventory_agent.prioritise([context])
        return {
            "prioritisation": _plain(priorities),
            "workflow_status": "INVENTORY_PRIORITISED",
            "current_stage": "inventory_prioritisation",
            "trace": self._trace(state, "inventory_prioritisation"),
        }

    def recovery_node(self, state: ApprovalWorkflowState) -> dict[str, Any]:
        context = dict(state.get("batch_context", {}))
        risk = _plain(state["risk_assessment"])
        context.update({
            "batch_id": state["batch_id"],
            "risk_score": risk.get("risk_score", risk.get("score", 0.0)),
        })
        plan = self.recovery_agent.plan(
            context,
            state.get("recovery_options", []),
            current_location=context.get("current_location"),
        )
        plan_dict = _plain(plan)
        selected = plan_dict.get("selected_option")
        feasible = bool(selected) and bool(selected.get("feasible", False))
        if not feasible or str(plan_dict.get("status", "")).upper() not in {
            "PLAN_PROPOSED", "PROPOSED", "FEASIBLE"
        }:
            return {
                "recovery_plan": plan_dict,
                "workflow_status": "RECOVERY_PLAN_UNAVAILABLE",
                "current_stage": "recovery_planning",
                "trace": self._trace(state, "recovery_plan_unavailable"),
            }
        return {
            "recovery_plan": plan_dict,
            "workflow_status": "AWAITING_OPERATOR_APPROVAL",
            "current_stage": "recovery_planning",
            "trace": self._trace(state, "recovery_planning"),
        }

    def approval_node(self, state: ApprovalWorkflowState) -> dict[str, Any]:
        """Pause execution until an operator resumes this thread."""
        plan = _plain(state["recovery_plan"])
        selected = plan.get("selected_option") or {}
        decision = interrupt({
            "type": "RECOVERY_PLAN_APPROVAL",
            "message": "Review the proposed simulated recovery action.",
            "batch_id": state["batch_id"],
            "selected_resource": selected.get("resource_id"),
            "selected_action": selected.get("action"),
            "estimated_duration_min": selected.get("estimated_duration_min"),
            "estimated_risk_reduction": selected.get("risk_reduction_score"),
            "requires_operator_decision": True,
            "allowed_decisions": ["approve", "reject"],
        })
        if isinstance(decision, str):
            approved = decision.strip().lower() in {"approve", "approved", "yes"}
            note = decision
        elif isinstance(decision, dict):
            approved = bool(decision.get("approved", False))
            note = str(decision.get("note", ""))
        else:
            approved = False
            note = "Invalid approval response"

        return {
            "approval_decision": {"approved": approved, "note": note},
            "approval_received": approved,
            "workflow_status": "APPROVED_FOR_SIMULATED_EXECUTION" if approved
                               else "OPERATOR_REJECTED_RECOVERY",
            "current_stage": "operator_approval",
            "trace": self._trace(state, "operator_approval_approved" if approved
                                 else "operator_approval_rejected"),
        }

    def execution_node(self, state: ApprovalWorkflowState) -> dict[str, Any]:
        result = execute_and_verify_recovery(
            _plain(state["recovery_plan"]),
            state.get("post_action_readings", []),
            approval_received=True,
        )
        verification_status = str(
            result.get("verification_status", result.get("status", ""))
        )
        if verification_status == "RECOVERY_VERIFIED":
            status = "RECOVERY_VERIFIED"
        elif verification_status in {"RECOVERY_FAILED_OR_UNSTABLE", "FAILED"}:
            status = "RECOVERY_REQUIRES_ESCALATION"
        else:
            status = "AWAITING_POST_ACTION_TELEMETRY"
        return {
            "execution_verification": result,
            "workflow_status": status,
            "current_stage": "execution_verification",
            "trace": self._trace(state, "execution_verification"),
        }

    @staticmethod
    def route_after_recovery(state: ApprovalWorkflowState) -> str:
        return "approval" if state.get("workflow_status") == "AWAITING_OPERATOR_APPROVAL" else "finish"

    @staticmethod
    def route_after_approval(state: ApprovalWorkflowState) -> str:
        return "execution" if state.get("approval_received") else "finish"

    def _build_graph(self):
        builder = StateGraph(ApprovalWorkflowState)
        builder.add_node("risk", self.risk_node)
        builder.add_node("inventory", self.inventory_node)
        builder.add_node("recovery", self.recovery_node)
        builder.add_node("approval", self.approval_node)
        builder.add_node("execution", self.execution_node)
        builder.add_edge(START, "risk")
        builder.add_edge("risk", "inventory")
        builder.add_edge("inventory", "recovery")
        builder.add_conditional_edges(
            "recovery", self.route_after_recovery,
            {"approval": "approval", "finish": END},
        )
        builder.add_conditional_edges(
            "approval", self.route_after_approval,
            {"execution": "execution", "finish": END},
        )
        builder.add_edge("execution", END)
        return builder.compile(checkpointer=self._checkpointer)

    @staticmethod
    def _config(thread_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": str(thread_id)}}

    def start(self, *, thread_id: str, **inputs: Any) -> dict[str, Any]:
        """Start a workflow. It pauses at approval if a feasible plan exists."""
        initial: ApprovalWorkflowState = {
            **inputs,
            "workflow_status": "STARTED",
            "current_stage": "initialisation",
            "trace": [],
        }
        return self.graph.invoke(initial, config=self._config(thread_id))

    def resume(self, *, thread_id: str, approved: bool, note: str = "") -> dict[str, Any]:
        """Resume a paused workflow with an explicit operator decision."""
        return self.graph.invoke(
            Command(resume={"approved": bool(approved), "note": note}),
            config=self._config(thread_id),
        )

    def get_state(self, *, thread_id: str):
        return self.graph.get_state(self._config(thread_id))

    def close(self) -> None:
        self._connection.close()


def build_human_approval_workflow(db_path: str = "outputs/coldchain_checkpoints.sqlite"):
    return HumanApprovalWorkflow(db_path=db_path)
