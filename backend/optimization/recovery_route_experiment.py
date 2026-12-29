"""Day 25: compare recovery decisions using route-planner estimates."""

from typing import Any, Iterable, Mapping

from backend.agents.recovery_planning_agent import RecoveryPlanningAgent
from backend.optimization.route_planner import RoutePlanner


class RecoveryRouteExperiment:
    """
    Enrich recovery candidates with route-planner estimates and rank them.

    The route planner can use either the synthetic graph or OSRM.
    Recovery decisions remain proposals requiring operator approval.
    """

    def __init__(
        self,
        route_planner: RoutePlanner,
        recovery_agent: RecoveryPlanningAgent | None = None,
    ) -> None:
        self.route_planner = route_planner
        self.recovery_agent = recovery_agent or RecoveryPlanningAgent()

    def evaluate(
        self,
        batch: Mapping[str, Any],
        resources: Iterable[Mapping[str, Any]],
    ) -> dict[str, Any]:

        current_location = batch.get(
            "current_location",
            batch.get("location"),
        )
        delivery_location = batch.get(
            "delivery_location",
            batch.get("destination"),
        )

        if not current_location or not delivery_location:
            raise ValueError(
                "Batch must contain current_location and delivery_location."
            )

        enriched_resources = []
        route_estimates = []

        for resource in resources:
            candidate = dict(resource)

            route_origin = candidate.get(
                "route_origin", current_location
            )
            route_destination = candidate.get(
                "route_destination", delivery_location
            )

            route = self.route_planner.plan(
                str(route_origin),
                str(route_destination),
            )

            candidate["estimated_duration_min"] = route.travel_minutes
            candidate["route_distance_km"] = route.distance_km

            candidate["routing_source"] = (
                "OSRM"
                if getattr(self.route_planner, "use_osrm", False)
                else "SYNTHETIC"
            )

            enriched_resources.append(candidate)

            route_estimates.append({
                "resource_id": candidate.get(
                    "resource_id",
                    candidate.get("truck_id", "UNKNOWN"),
                ),
                "origin": route_origin,
                "destination": route_destination,
                "nodes": route.nodes,
                "distance_km": route.distance_km,
                "estimated_duration_min": route.travel_minutes,
                "routing_source": candidate["routing_source"],
            })

        plan = self.recovery_agent.plan(
            batch,
            enriched_resources,
            current_location=str(current_location),
        )

        return {
            "batch_id": plan.batch_id,
            "routing_mode": (
                "OSRM"
                if getattr(self.route_planner, "use_osrm", False)
                else "SYNTHETIC"
            ),
            "route_estimates": route_estimates,
            "recovery_plan": plan.to_dict(),
            "research_note": (
                "Route durations are estimates. OSRM does not provide "
                "live traffic in this configuration. Recovery options "
                "are proposals and require operator approval."
            ),
        }
