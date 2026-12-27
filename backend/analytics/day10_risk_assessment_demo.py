"""Run the Day 10 deterministic risk assessment on illustrative sample cases."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from backend.agents.risk_assessment_agent import RiskAssessmentAgent


SAMPLE_READINGS = [
    {
        "asset_id": "TR-01", "batch_id": "BATCH-101",
        "temperature": 5.0, "excursion_duration_min": 0,
        "cumulative_exposure_c_min": 0, "temperature_rate": 0.0,
        "cooling_on": True, "door_open": False, "anomaly_probability": 0.08,
    },
    {
        "asset_id": "TR-02", "batch_id": "BATCH-202",
        "temperature": 8.7, "excursion_duration_min": 8,
        "cumulative_exposure_c_min": 12, "temperature_rate": 0.25,
        "cooling_on": True, "door_open": False, "anomaly_probability": 0.68,
    },
    {
        "asset_id": "WH-02", "batch_id": "BATCH-303",
        "temperature": 11.0, "excursion_duration_min": 35,
        "cumulative_exposure_c_min": 105, "temperature_rate": 0.4,
        "cooling_on": False, "door_open": True, "anomaly_probability": 0.94,
    },
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="outputs/day10_risk_assessments.csv")
    args = parser.parse_args()

    agent = RiskAssessmentAgent()
    results = [agent.assess(reading).to_dict() for reading in SAMPLE_READINGS]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(results).to_csv(output, index=False)

    print("Day 10 risk assessment demo complete.")
    print(json.dumps(results, indent=2))
    print(f"Saved: {output.resolve()}")


if __name__ == "__main__":
    main()
