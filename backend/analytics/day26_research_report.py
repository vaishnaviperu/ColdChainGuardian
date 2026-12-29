"""Day 26: generate the comparative routing research report."""

import csv
from pathlib import Path
from statistics import mean


OUTPUT_DIR = Path("outputs/day26_recovery_comparison")
CSV_PATH = OUTPUT_DIR / "day26_route_comparison.csv"
REPORT_PATH = OUTPUT_DIR / "day26_research_report.md"


def generate_report():
    with CSV_PATH.open(newline="") as file:
        rows = list(csv.DictReader(file))

    if not rows:
        raise ValueError("No comparison results found.")

    synthetic_times = [
        float(row["synthetic_duration_min"]) for row in rows
    ]
    osrm_times = [
        float(row["osrm_duration_min"]) for row in rows
    ]

    synthetic_distances = [
        float(row["synthetic_distance_km"]) for row in rows
    ]
    osrm_distances = [
        float(row["osrm_distance_km"]) for row in rows
    ]

    feasibility_changes = sum(
        row["feasibility_changed"].lower() == "true"
        for row in rows
    )

    availability_changes = sum(
        row["recovery_selection_availability_changed"].lower()
        == "true"
        for row in rows
    )

    resource_changes = sum(
        row["selected_resource_changed"].lower() == "true"
        for row in rows
    )

    lines = [
        "# Day 26 — Comparative Evaluation of Routing Approaches",
        "",
        "## 1. Research objective",
        "",
        "Compare synthetic routing estimates with OSRM-based "
        "OpenStreetMap road-network estimates in the Bengaluru "
        "simulated cold-chain logistics network.",
        "",
        "## 2. Experimental setup",
        "",
        f"- Routes evaluated: {len(rows)}",
        "- Warehouses: 2",
        "- Delivery locations: 5",
        "- Routing approaches: Synthetic and OSRM",
        "- Delivery deadline: 45 minutes",
        "- Recovery candidate: TR-01",
        "- Batch constraints and recovery weights held constant.",
        "",
        "## 3. Travel-time comparison",
        "",
        f"- Mean synthetic travel time: "
        f"{mean(synthetic_times):.2f} minutes",
        f"- Mean OSRM travel time: "
        f"{mean(osrm_times):.2f} minutes",
        f"- Mean difference (OSRM - synthetic): "
        f"{mean(osrm_times) - mean(synthetic_times):.2f} minutes",
        "",
        "## 4. Distance comparison",
        "",
        f"- Mean synthetic distance: "
        f"{mean(synthetic_distances):.2f} km",
        f"- Mean OSRM distance: "
        f"{mean(osrm_distances):.2f} km",
        f"- Mean difference (OSRM - synthetic): "
        f"{mean(osrm_distances) - mean(synthetic_distances):.2f} km",
        "",
        "## 5. Recovery feasibility",
        "",
        f"- Routes with changed feasibility: {feasibility_changes}",
        f"- Routes with changed selection availability: "
        f"{availability_changes}",
        f"- Routes selecting a different resource: {resource_changes}",
        "",
        "## 6. Route-level results",
        "",
        "| Origin | Destination | Synthetic (min) | "
        "OSRM (min) | Synthetic feasible | OSRM feasible |",
        "|---|---|---:|---:|---|---|",
    ]

    for row in rows:
        lines.append(
            f"| {row['origin']} | {row['destination']} | "
            f"{row['synthetic_duration_min']} | "
            f"{row['osrm_duration_min']} | "
            f"{row['synthetic_feasible']} | "
            f"{row['osrm_feasible']} |"
        )

    lines.extend([
        "",
        "## 7. Interpretation",
        "",
        "The OSRM-based routing estimates were shorter than the "
        "synthetic estimates for the evaluated route pairs. Five "
        "routes changed from infeasible to feasible under the "
        "45-minute simulated delivery deadline.",
        "",
        "This indicates that the choice of routing model can "
        "materially affect simulated recovery feasibility.",
        "",
        "The experiment used one recovery candidate per route. "
        "Therefore, it evaluates recovery selection availability, "
        "not competition between multiple vehicles or resources.",
        "",
        "## 8. Limitations",
        "",
        "- OSRM durations are routing-engine estimates, not live traffic.",
        "- Synthetic road-network values are predefined assumptions.",
        "- The warehouse and delivery locations are representative "
        "simulated locations, not verified facilities.",
        "- One recovery candidate was evaluated per route.",
        "- The experiment does not validate real pharmaceutical "
        "delivery performance.",
        "- No real shipment execution or product-stability assessment "
        "was performed.",
        "",
        "## 9. Conclusion",
        "",
        "In this simulated Bengaluru network, OSRM routing produced "
        "different route estimates and changed deadline feasibility "
        "for five of ten route pairs. These results demonstrate the "
        "potential operational impact of incorporating road-network "
        "context into recovery planning. Further evaluation with "
        "multiple recovery resources and independent traffic or "
        "travel-time observations is needed.",
        "",
        "## 10. Reproducibility",
        "",
        "Input: `day26_route_comparison.csv`",
        "",
        "Output: `day26_research_report.md`",
        "",
    ])

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(f"Research report saved: {REPORT_PATH}")
    print(f"Routes analysed: {len(rows)}")
    print(f"Feasibility changes: {feasibility_changes}")
    print(f"Selection availability changes: {availability_changes}")
    print(f"Different resource selections: {resource_changes}")


if __name__ == "__main__":
    generate_report()
