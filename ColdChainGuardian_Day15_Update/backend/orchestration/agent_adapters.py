"""Day 15: adapters that connect the real Day 10–13 agent implementations."""
from __future__ import annotations

from typing import Any, Mapping, Optional

from backend.agents.temperature_risk_agent import (
    TemperatureProfile,
    TemperatureRiskAssessmentAgent,
)
from backend.agents.inventory_prioritisation_agent import (
    InventoryPrioritisationAgent,
)
from backend.agents.recovery_planning_agent import RecoveryPlanningAgent
from backend.agents.execution_verification_agent import (
    VerificationProfile,
    execute_and_verify_recovery,
)
from backend.orchestration.cold_chain_workflow import ColdChainWorkflow


class ColdChainAgentSuite:
    """Wire the existing four agents to the Day 14 workflow contract.

    Expected batch_context fields:
      quantity, temperature_class, delivery_deadline_min,
      current_location, delivery_location
    Optional inventory fields:
      available_quantity, required_quantity, expiry_remaining_min
    Sensor readings use temperature_c and optional dt_min.
    Recovery options use the Day 12 resource schema.
    """

    def __init__(
        self,
        *,
        temperature_profile: Optional[TemperatureProfile] = None,
        verification_profile: Optional[VerificationProfile] = None,
    ) -> None:
        self.risk = TemperatureRiskAssessmentAgent(temperature_profile)
        self.inventory = InventoryPrioritisationAgent()
        self.recovery = RecoveryPlanningAgent()
        self.verification_profile = verification_profile

    def risk_adapter(self, payload: dict[str, Any]) -> dict[str, Any]:
        context = payload["batch_context"]
        return self.risk.assess(
            batch_id=payload["batch_id"],
            readings=payload["sensor_readings"],
            anomaly_probability=context.get("anomaly_probability"),
            additional_exposure_c_min=context.get("additional_exposure_c_min", 0.0),
            additional_excursion_duration_min=context.get(
                "additional_excursion_duration_min", 0.0
            ),
        ).to_dict()

    def inventory_adapter(self, payload: dict[str, Any]) -> dict[str, Any]:
        batch = dict(payload["batch_context"])
        batch["batch_id"] = payload["batch_id"]
        risk = payload["risk_assessment"]
        batch["risk_score"] = risk["risk_score"]
        batch["risk_level"] = risk["risk_level"]
        ranked = self.inventory.prioritise([batch])
        if not ranked:
            raise RuntimeError("Inventory agent returned no priority result")
        return ranked[0].to_dict()

    def recovery_adapter(self, payload: dict[str, Any]) -> dict[str, Any]:
        batch = dict(payload["batch_context"])
        batch["batch_id"] = payload["batch_id"]
        batch["risk_score"] = payload["risk_assessment"]["risk_score"]
        plan = self.recovery.plan(
            batch,
            payload["recovery_options"],
            current_location=batch.get("current_location", batch.get("location")),
        )
        return plan.to_dict()

    def execution_adapter(self, payload: dict[str, Any]) -> dict[str, Any]:
        return execute_and_verify_recovery(
            payload["recovery_plan"],
            payload["post_action_readings"],
            approval_received=payload["approval_received"],
            profile=self.verification_profile,
        )

    def build_workflow(self) -> ColdChainWorkflow:
        return ColdChainWorkflow(
            risk_agent=self.risk_adapter,
            inventory_agent=self.inventory_adapter,
            recovery_agent=self.recovery_adapter,
            execution_agent=self.execution_adapter,
        )


def run_real_agent_workflow(
    *,
    batch_id: str,
    batch_context: Mapping[str, Any],
    sensor_readings: list[dict[str, Any]],
    recovery_options: list[dict[str, Any]],
    approval_received: bool = False,
    post_action_readings: Optional[list[dict[str, Any]]] = None,
    suite: Optional[ColdChainAgentSuite] = None,
) -> dict[str, Any]:
    """Run the four real agents and return the complete workflow state."""
    agent_suite = suite or ColdChainAgentSuite()
    state = agent_suite.build_workflow().run(
        batch_id=batch_id,
        batch_context=batch_context,
        sensor_readings=sensor_readings,
        recovery_options=recovery_options,
        approval_received=approval_received,
        post_action_readings=post_action_readings,
    )
    return state.to_dict()
