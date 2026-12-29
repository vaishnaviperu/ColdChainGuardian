"""Day 26: compare synthetic and OSRM recovery decisions."""

import csv
import json
from pathlib import Path

from backend.config import BENGALURU_NETWORK
from backend.optimization.recovery_route_experiment import (
    RecoveryRouteExperiment,
)
from backend.optimization.route_planner import RoutePlanner


OUTPUT_DIR = Path("outputs/day26_recovery_comparison")


def get_route_pairs():
    """Generate every warehouse-to-delivery route pair."""

    warehouses = BENGALURU_NETWORK["warehouses"]
    delivery_locations = BENGALURU_NETWORK["delivery_locations"]

    return [
        (warehouse["id"], destination["id"])
        for warehouse in warehouses
        for destination in delivery_locations
    ]


def evaluate_pair(origin, destination, planner):
    """Evaluate one route using identical recovery constraints."""

    batch = {
        "batch_id": f"DAY26-{origin}-{destination}",
        "risk_score": 80,
        "quantity": 20,
        "temperature_class": "CHILLED",
        "delivery_deadline_min": 45,
        "current_location": origin,
        "delivery_location": destination,
    }

    resources = [
        {
            "resource_id": "TR-01",
            "action": "REROUTE",
            "available_capacity": 30,
            "estimated_cost": 10,
            "estimated_risk_reduction": 80,
            "compatible_temperature_classes": ["CHILLED"],
            "available": True,
            "origin": origin,
            "destination": destination,
        }
    ]

    experiment = RecoveryRouteExperiment(planner)
    return experiment.evaluate(batch, resources)


def selected_option(plan):
    option = plan["recovery_plan"]["selected_option"]

    if option is None:
        return None

    return {
        "resource_id": option["resource_id"],
        "score": option["score"],
        "feasible": option["feasible"],
        "estimated_duration_min": option["estimated_duration_min"],
    }


def run_comparison():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    synthetic_planner = RoutePlanner(use_osrm=False)
    osrm_planner = RoutePlanner(use_osrm=True)

    results = []

    route_pairs = get_route_pairs()

    print(f"Comparing {len(route_pairs)} warehouse-to-delivery routes.")

    for index, (origin, destination) in enumerate(route_pairs, start=1):
        print(
            f"[{index}/{len(route_pairs)}] "
            f"Evaluating {origin} -> {destination}"
        )

        synthetic = evaluate_pair(
            origin,
            destination,
            synthetic_planner,
        )

        osrm = evaluate_pair(
            origin,
            destination,
            osrm_planner,
        )

        synthetic_route = synthetic["route_estimates"][0]
        osrm_route = osrm["route_estimates"][0]

        synthetic_option = selected_option(synthetic)
        osrm_option = selected_option(osrm)

        synthetic_feasible = (
            synthetic_option["feasible"]
            if synthetic_option else False
        )

        osrm_feasible = (
            osrm_option["feasible"]
            if osrm_option else False
        )

        synthetic_resource = (
            synthetic_option["resource_id"]
            if synthetic_option else None
        )

        osrm_resource = (
            osrm_option["resource_id"]
            if osrm_option else None
        )

        results.append({
            "origin": origin,
            "destination": destination,

            "synthetic_distance_km":
                synthetic_route["distance_km"],

            "osrm_distance_km":
                osrm_route["distance_km"],

            "distance_difference_km": round(
                osrm_route["distance_km"]
                - synthetic_route["distance_km"],
                2,
            ),

            "synthetic_duration_min":
                synthetic_route["estimated_duration_min"],

            "osrm_duration_min":
                osrm_route["estimated_duration_min"],

            "duration_difference_min": (
                osrm_route["estimated_duration_min"]
                - synthetic_route["estimated_duration_min"]
            ),

            "synthetic_feasible": synthetic_feasible,
            "osrm_feasible": osrm_feasible,

            "synthetic_recovery_score": (
                synthetic_option["score"]
                if synthetic_option else None
            ),

            "osrm_recovery_score": (
                osrm_option["score"]
                if osrm_option else None
            ),

            "synthetic_selected_resource": synthetic_resource,
            "osrm_selected_resource": osrm_resource,

            "feasibility_changed":
                synthetic_feasible != osrm_feasible,

            "selected_resource_changed": (
                synthetic_resource is not None
                and osrm_resource is not None
                and synthetic_resource != osrm_resource
            ),

            "recovery_selection_availability_changed": (
                (synthetic_resource is None)
                != (osrm_resource is None)
            ),
        })

    csv_path = OUTPUT_DIR / "day26_route_comparison.csv"
    json_path = OUTPUT_DIR / "day26_route_comparison.json"

    if results:
        with csv_path.open("w", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys(),
            )
            writer.writeheader()
            writer.writerows(results)

    with json_path.open("w") as file:
        json.dump(results, file, indent=4)

    total = len(results)
    feasibility_changes = sum(
        row["feasibility_changed"] for row in results
    )
    selection_changes = sum(
        row["selected_resource_changed"] for row in results
    )

    availability_changes = sum(
        row["recovery_selection_availability_changed"]
        for row in results
    )

    print("\nDAY 26 COMPARISON SUMMARY")
    print("=" * 45)
    print(f"Routes evaluated: {total}")
    print(f"Feasibility changes: {feasibility_changes}")
    print(f"Different resources selected: {selection_changes}")
    print(f"Recovery selection availability changes: {availability_changes}")
    print("\nDetailed comparison:")
    for row in results:
        print(
            f"{row['origin']} -> {row['destination']} | "
            f"Synthetic: {row['synthetic_duration_min']} min | "
            f"OSRM: {row['osrm_duration_min']} min | "
            f"Feasibility changed: {row['feasibility_changed']}"
        )

    print(f"\nCSV saved: {csv_path}")
    print(f"JSON saved: {json_path}")

    print(
        "\nNote: OSRM durations are routing estimates, "
        "not live traffic measurements."
    )


if __name__ == "__main__":
    run_comparison()
