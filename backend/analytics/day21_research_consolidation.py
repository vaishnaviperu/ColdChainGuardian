
from pathlib import Path
from datetime import datetime

import pandas as pd


ROOT = Path(".")
OUTPUT = ROOT / "outputs/day21_research_consolidation"
OUTPUT.mkdir(parents=True, exist_ok=True)


def read_csv(path):

    path = ROOT / path

    if not path.exists():
        print(f"[SKIPPED] Missing: {path}")
        return None

    try:
        return pd.read_csv(path)
    except Exception as error:
        print(f"[WARNING] Could not read {path}: {error}")
        return None


def format_value(value):

    if pd.isna(value):
        return "N/A"

    if isinstance(value, float):
        return f"{value:.4f}"

    return str(value)


def dataframe_to_markdown(df):

    if df is None or df.empty:
        return "No data available.\n"

    return df.to_string(index=False)


def collect_output_inventory():

    records = []

    directories = [
        "outputs/day2_loso",
        "outputs/day3_diagnostics",
        "outputs/day4_advanced_loso",
        "outputs/day5_nested_threshold",
        "outputs/day6_event_comparison",
        "outputs/day7_warning_robustness",
        "outputs/day8_explainability",
        "outputs/day9_permutation_importance",
        "outputs/day10_shipment_error_analysis",
        "outputs/day11_distribution_shift",
        "outputs/day12_class_conditional_analysis",
        "outputs/day13_probability_calibration",
        "outputs/day14_calibration_comparison",
        "outputs/day15_calibrated_decisions",
        "outputs/day16_threshold_sensitivity",
        "outputs/day17_event_threshold_analysis",
        "outputs/day18_alert_burden_analysis",
        "outputs/day19_temporal_validation",
        "outputs/day20_temporal_error_analysis",
    ]

    for directory in directories:

        folder = ROOT / directory

        if not folder.exists():
            continue

        for file in folder.glob("*.csv"):

            records.append({
                "experiment": directory.split("/")[-1],
                "file_name": file.name,
                "relative_path": str(file),
                "size_kb": round(
                    file.stat().st_size / 1024, 2
                ),
            })

    return pd.DataFrame(records)


def main():

    print("\n" + "=" * 75)
    print("DAY 21: RESEARCH CONSOLIDATION")
    print("=" * 75)

    # Load major experimental outputs.

    day19 = read_csv(
        "outputs/day19_temporal_validation/"
        "day19_temporal_model_metrics.csv"
    )

    day20_overall = read_csv(
        "outputs/day20_temporal_error_analysis/"
        "day20_overall_error_summary.csv"
    )

    day20_events = read_csv(
        "outputs/day20_temporal_error_analysis/"
        "day20_event_temporal_analysis.csv"
    )

    day18 = read_csv(
        "outputs/day18_alert_burden_analysis/"
        "day18_alert_burden_summary.csv"
    )

    day17 = read_csv(
        "outputs/day17_event_threshold_analysis/"
        "day17_event_threshold_summary.csv"
    )

    day14 = read_csv(
        "outputs/day14_calibration_comparison/"
        "day14_calibration_metrics.csv"
    )

    day2 = read_csv(
        "outputs/day2_loso/model_comparison.csv"
    )

    day6 = read_csv(
        "outputs/day6_event_comparison/"
        "day6_model_event_comparison.csv"
    )

    # Inventory experiment outputs.

    inventory = collect_output_inventory()

    inventory_path = (
        OUTPUT / "day21_experiment_output_inventory.csv"
    )

    inventory.to_csv(
        inventory_path,
        index=False,
    )

    print("\nExperiment output inventory:")
    print("CSV files discovered:", len(inventory))

    # Temporal validation summary.

    print("\nDAY 19: TEMPORAL MODEL RESULTS")

    if day19 is not None:
        print(day19.to_string(index=False))
    else:
        print("Temporal results unavailable.")

    # Day 20 error analysis.

    print("\nDAY 20: OVERALL ERROR RESULTS")

    if day20_overall is not None:
        print(day20_overall.to_string(index=False))
    else:
        print("Error results unavailable.")

    # Coverage-aware event results.

    print("\nDAY 20: EVENT COVERAGE RESULTS")

    event_summary = None

    if day20_events is not None:

        event_summary = (
            day20_events.groupby("coverage_status")
            .agg(
                event_count=("event_onset", "count"),
                detected_events=("event_detected", "sum"),
            )
            .reset_index()
        )

        print(event_summary.to_string(index=False))

        fully = day20_events[
            day20_events["coverage_status"]
            == "Fully evaluable"
        ]

        detected = int(
            fully["event_detected"].sum()
        )

        evaluable = len(fully)

        print(
            f"\nFully evaluable detection: "
            f"{detected}/{evaluable}"
        )

        if evaluable:
            print(
                "Detection rate:",
                f"{detected / evaluable:.2%}",
            )

    # Create research report.

    report = []

    report.append(
        "# ColdChain Guardian: Research Consolidation Report"
    )

    report.append(
        f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )

    report.append("""
## 1. Research overview

ColdChain Guardian is a software-based intelligent cold-chain
monitoring and decision-support research project.

The research uses real strawberry cold-chain transportation
sensor observations to investigate early warning of future
risk-level transitions.

The logistics network and autonomous recovery environment
are simulated. The real dataset is not pharmaceutical-specific
and does not represent Bengaluru-specific transport conditions.

## 2. Research question

Does incorporating historical sensor patterns and predictive
risk assessment improve early warning and recovery decisions
compared with a simple baseline?

## 3. Dataset

- Dataset: Professor29/Cold-Chain-Transportation-Strawberry
- Observations in the original processed dataset: 14,398
- Shipments: S1–S6
- Sensor positions: 9
- Early-warning cohort: 2,523 observations
- Positive target observations: 214
- Negative target observations: 2,309
- Positive prevalence: approximately 8.48%

The target represents a future risk-level outcome.
It must not be interpreted as independently verified
physical product damage.

## 4. Experimental methodology

The research included:

1. Dataset exploration and preprocessing.
2. Leave-one-shipment-out baseline evaluation.
3. Threshold optimisation.
4. Advanced model comparison.
5. Event-level evaluation.
6. Warning-window robustness.
7. Model explainability.
8. Permutation feature importance.
9. Shipment-level error analysis.
10. Distribution shift analysis.
11. Class-conditional feature analysis.
12. Probability calibration.
13. Nested calibration comparison.
14. Calibrated decision analysis.
15. Threshold sensitivity.
16. Event-level threshold analysis.
17. Alert burden analysis.
18. Temporal validation.
19. Temporal error analysis.
20. Coverage-aware event evaluation.

## 5. Day 19: Temporal validation

The chronological experiment used a 70/30 within-shipment split
with a 120-minute purge before each test period.

The model was trained on pooled earlier observations from
all six shipments.

This is a pooled temporal evaluation, not an unseen-shipment
generalisation experiment.

""")

    if day19 is not None:

        report.append("### Temporal model comparison\n")

        report.append(
            dataframe_to_markdown(day19)
        )

    report.append("""
## 6. Day 20: Temporal error analysis

The temporal Logistic Regression evaluation produced:

- Test observations: 760
- True positives: 37
- True negatives: 630
- False positives: 23
- False negatives: 70
- Precision: 61.67%
- Recall: 34.58%

The model produced relatively few false positives but missed
a substantial proportion of positive observations at the
0.50 classification threshold.

""")

    if day20_overall is not None:

        report.append(
            dataframe_to_markdown(day20_overall)
        )

    report.append("""
## 7. Coverage-aware event evaluation

Event evaluation was restricted to the 120-minute period
before reconstructed risk-level transitions.

Only events with all 12 expected observations were included
in the primary detection-rate calculation.

Partially observed and unavailable windows were reported
separately rather than treated as model failures.

""")

    if day20_events is not None:

        report.append(
            dataframe_to_markdown(
                day20_events[
                    [
                        "shipment_id",
                        "event_onset",
                        "coverage_status",
                        "observations_available",
                        "event_detected",
                        "lead_time_minutes",
                    ]
                ]
            )
        )

    report.append("""
## 8. Earlier experiment outputs

The following tables are included when their source files
are available.

### Day 2: LOSO baseline comparison

""")

    if day2 is not None:
        report.append(dataframe_to_markdown(day2))
    else:
        report.append("Source table not found.")

    report.append("""
### Day 6: Event-level comparison

""")

    if day6 is not None:
        report.append(dataframe_to_markdown(day6))
    else:
        report.append("Source table not found.")

    report.append("""
### Day 14: Calibration comparison

""")

    if day14 is not None:
        report.append(dataframe_to_markdown(day14))
    else:
        report.append("Source table not found.")

    report.append("""
### Day 17: Event threshold comparison

""")

    if day17 is not None:
        report.append(dataframe_to_markdown(day17))
    else:
        report.append("Source table not found.")

    report.append("""
### Day 18: Alert burden comparison

""")

    if day18 is not None:
        report.append(dataframe_to_markdown(day18))
    else:
        report.append("Source table not found.")

    report.append("""
## 9. Research findings

The experiments indicate:

1. Class imbalance makes accuracy alone insufficient.
2. Shipment-level heterogeneity affects model performance.
3. Threshold selection creates a trade-off between recall
   and false-alert burden.
4. Calibration improves probability interpretation but does
   not automatically improve classification decisions.
5. Spatial sensor variation is an important predictive signal.
6. Temporal validation produces different results from
   leave-one-shipment-out validation.
7. Event-level evaluation requires explicit coverage rules.

## 10. Research limitations

- Only six shipments are available.
- The number of reconstructed risk-level transitions is small.
- Overlapping future prediction windows create dependence
  between positive observations.
- Risk-level transitions are not confirmed physical damage events.
- The strawberry dataset is not pharmaceutical-specific.
- The dataset is not specific to Bengaluru.
- Real weather and routing integration has not yet been
  experimentally validated.
- The simulator is not validated for pharmaceutical stability,
  regulatory compliance, or autonomous release decisions.
- Temporal and LOSO validation estimate different forms
  of generalisation.

## 11. Future work

1. Integrate real weather observations.
2. Integrate route distance and travel-time estimates.
3. Compare fixed-environment and context-aware simulations.
4. Improve temporal generalisation.
5. Evaluate event-level alert burden and warning lead time.
6. Integrate predictive risk outputs with recovery planning.
7. Evaluate autonomous decisions using controlled scenarios.

## 12. Conclusion

ColdChain Guardian establishes an experimental foundation
for combining real sensor-based risk prediction with
simulated autonomous cold-chain decision support.

The results demonstrate useful predictive signals but also
highlight shipment heterogeneity, missed positive observations,
and the limitations of the available dataset.

Further evaluation is required before making claims about
real-world pharmaceutical cold-chain performance.
""")

    report_text = "\n".join(report)

    report_path = (
        OUTPUT / "day21_final_research_report.md"
    )

    report_path.write_text(
        report_text,
        encoding="utf-8",
    )

    print("\n" + "=" * 75)
    print("DAY 21 CONSOLIDATION COMPLETED")
    print("=" * 75)

    print("\nGenerated files:")
    print(report_path)
    print(inventory_path)

    print("\nReport size:", len(report_text), "characters")
    print("Available experiment CSV files:", len(inventory))


if __name__ == "__main__":
    main()

