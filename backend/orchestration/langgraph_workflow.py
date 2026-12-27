"""Day 16: LangGraph orchestration for ColdChain Guardian."""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from backend.agents.temperature_risk_agent import TemperatureRiskAssessmentAgent
from backend.agents.inventory_prioritisation_agent import InventoryPrioritisationAgent
from backend.agents.recovery_planning_agent import RecoveryPlanningAgent
from backend.agents.execution_verification_agent import execute_and_verify_recovery


class ColdChainState(TypedDict, total=False):
    batch_id: str
    batch_context: dict[str, Any]
    sensor_readings: list[dict[str, Any]]
    recovery_options: list[dict[str, Any]]
    approval_received: bool
    post_action_readings: list[dict[str, Any]]
    risk_assessment: Any
    prioritisation: Any
    recovery_plan: Any
    execution_verification: dict[str, Any]
    workflow_status: str
    current_stage: str
    trace: list[str]
    error: str


def _plain(value: Any) -> Any:
    """Recursively convert dataclasses and nested objects to plain values."""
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


class ColdChainLangGraph:
    def __init__(self) -> None:
        self.risk_agent = TemperatureRiskAssessmentAgent()
        self.inventory_agent = InventoryPrioritisationAgent()
        self.recovery_agent = RecoveryPlanningAgent()
        self.graph = self._build_graph()

    @staticmethod
    def _append(state: ColdChainState, stage: str) -> list[str]:
        return [*state.get("trace", []), stage]

    def risk_node(self, state: ColdChainState) -> dict[str, Any]:
        try:
            context = state.get("batch_context", {})
            result = self.risk_agent.assess(
                state["batch_id"],
                state.get("sensor_readings", []),
                anomaly_probability=context.get("anomaly_probability"),
                additional_exposure_c_min=context.get("additional_exposure_c_min", 0.0),
                additional_excursion_duration_min=context.get(
                    "additional_excursion_duration_min", 0.0
                ),
            )
            return {
                "risk_assessment": result,
                "workflow_status": "RISK_ASSESSED",
                "current_stage": "risk_assessment",
                "trace": self._append(state, "risk_assessment"),
            }
        except Exception as exc:
            return {"workflow_status": "WORKFLOW_ERROR", "error": str(exc),
                    "current_stage": "risk_assessment",
                    "trace": self._append(state, "risk_assessment_error")}

    def inventory_node(self, state: ColdChainState) -> dict[str, Any]:
        try:
            context = dict(state.get("batch_context", {}))
            risk = _plain(state["risk_assessment"])
            context.update({
                "batch_id": state["batch_id"],
                "risk_score": risk.get("risk_score", risk.get("score", 0.0)),
                "risk_level": risk.get("risk_level", "LOW"),
            })
            result = self.inventory_agent.prioritise([context])
            return {
                "prioritisation": result,
                "workflow_status": "INVENTORY_PRIORITISED",
                "current_stage": "inventory_prioritisation",
                "trace": self._append(state, "inventory_prioritisation"),
            }
        except Exception as exc:
            return {"workflow_status": "WORKFLOW_ERROR", "error": str(exc),
                    "current_stage": "inventory_prioritisation",
                    "trace": self._append(state, "inventory_prioritisation_error")}

    def recovery_node(self, state: ColdChainState) -> dict[str, Any]:
        try:
            context = dict(state.get("batch_context", {}))
            risk = _plain(state["risk_assessment"])
            context.update({
                "batch_id": state["batch_id"],
                "risk_score": risk.get("risk_score", risk.get("score", 0.0)),
            })
            result = self.recovery_agent.plan(
                context,
                state.get("recovery_options", []),
                current_location=context.get("current_location"),
            )
            plan = _plain(result)
            selected = plan.get("selected_option")
            feasible = bool(selected) and bool(selected.get("feasible", False))
            if not feasible or str(plan.get("status", "")).upper() not in {
                "PLAN_PROPOSED", "PROPOSED", "FEASIBLE"
            }:
                return {
                    "recovery_plan": result,
                    "workflow_status": "RECOVERY_PLAN_UNAVAILABLE",
                    "current_stage": "recovery_planning",
                    "trace": self._append(state, "recovery_plan_unavailable"),
                }
            return {
                "recovery_plan": result,
                "workflow_status": "AWAITING_OPERATOR_APPROVAL",
                "current_stage": "recovery_planning",
                "trace": self._append(state, "recovery_planning"),
            }
        except Exception as exc:
            return {"workflow_status": "WORKFLOW_ERROR", "error": str(exc),
                    "current_stage": "recovery_planning",
                    "trace": self._append(state, "recovery_planning_error")}

    def route_after_risk(self, state: ColdChainState) -> str:
        return "inventory" if state.get("workflow_status") == "RISK_ASSESSED" else "finish"

    def route_after_inventory(self, state: ColdChainState) -> str:
        return "recovery" if state.get("workflow_status") == "INVENTORY_PRIORITISED" else "finish"

    def route_after_recovery(self, state: ColdChainState) -> str:
        return "execution" if state.get("workflow_status") == "AWAITING_OPERATOR_APPROVAL" else "finish"

    def execution_node(self, state: ColdChainState) -> dict[str, Any]:
        try:
            if not state.get("approval_received", False):
                result = {
                    "status": "AWAITING_APPROVAL",
                    "execution_status": "NOT_STARTED",
                    "next_action": "REQUEST_OPERATOR_APPROVAL",
                }
                status = "AWAITING_OPERATOR_APPROVAL"
            else:
                # Day 12 returns a RecoveryPlan dataclass. Day 13 consumes a
                # mapping, so normalize the full nested structure at this boundary.
                plan_payload = _plain(state["recovery_plan"])
                result = execute_and_verify_recovery(
                    plan_payload,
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
                "trace": self._append(state, "execution_verification"),
            }
        except Exception as exc:
            return {"workflow_status": "WORKFLOW_ERROR", "error": str(exc),
                    "current_stage": "execution_verification",
                    "trace": self._append(state, "execution_verification_error")}

    def _build_graph(self):
        builder = StateGraph(ColdChainState)
        builder.add_node("risk", self.risk_node)
        builder.add_node("inventory", self.inventory_node)
        builder.add_node("recovery", self.recovery_node)
        builder.add_node("execution", self.execution_node)
        builder.add_edge(START, "risk")
        builder.add_conditional_edges(
            "risk", self.route_after_risk, {"inventory": "inventory", "finish": END}
        )
        builder.add_conditional_edges(
            "inventory", self.route_after_inventory, {"recovery": "recovery", "finish": END}
        )
        builder.add_conditional_edges(
            "recovery", self.route_after_recovery, {"execution": "execution", "finish": END}
        )
        builder.add_edge("execution", END)
        return builder.compile()

    def run(self, **inputs: Any) -> ColdChainState:
        initial: ColdChainState = {
            **inputs,
            "workflow_status": "STARTED",
            "current_stage": "initialisation",
            "trace": [],
        }
        return self.graph.invoke(initial)


def build_langgraph_workflow():
    return ColdChainLangGraph()


def run_langgraph_workflow(**inputs: Any) -> ColdChainState:
    return build_langgraph_workflow().run(**inputs)
