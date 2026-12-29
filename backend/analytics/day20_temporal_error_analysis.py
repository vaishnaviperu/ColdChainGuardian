
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import confusion_matrix


PREDICTION_FILE = Path(
    "outputs/day19_temporal_validation/"
    "day19_temporal_predictions.csv"
)

EVENT_FILE = Path(
    "outputs/day3_diagnostics/"
    "actual_r2_event_onsets.csv"
)

OUTPUT = Path(
    "outputs/day20_temporal_error_analysis"
)

OUTPUT.mkdir(parents=True, exist_ok=True)


def load_data():

    predictions = pd.read_csv(PREDICTION_FILE)

    predictions["Time"] = pd.to_datetime(
        predictions["Time"]
    )

    predictions = predictions[
        predictions["model"] == "Logistic Regression"
    ].copy()

    predictions = predictions.sort_values(
        ["shipment_id", "Time"]
    ).reset_index(drop=True)

    events = pd.read_csv(EVENT_FILE)

    events["event_onset"] = pd.to_datetime(
        events["event_onset"]
    )

    return predictions, events


def classify_errors(df):

    df = df.copy()

    df["error_type"] = np.select(
        [
            (df["target"] == 1) & (df["prediction"] == 1),
            (df["target"] == 0) & (df["prediction"] == 0),
            (df["target"] == 0) & (df["prediction"] == 1),
            (df["target"] == 1) & (df["prediction"] == 0),
        ],
        [
            "True Positive",
            "True Negative",
            "False Positive",
            "False Negative",
        ],
        default="Unknown",
    )

    return df


def overall_analysis(df):

    tn, fp, fn, tp = confusion_matrix(
        df["target"],
        df["prediction"],
        labels=[0, 1],
    ).ravel()

    return pd.DataFrame([{
        "total_observations": len(df),
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": tp / (tp + fp) if tp + fp else 0,
        "recall": tp / (tp + fn) if tp + fn else 0,
        "false_positive_rate": (
            fp / (fp + tn) if fp + tn else 0
        ),
        "false_negative_rate": (
            fn / (fn + tp) if fn + tp else 0
        ),
    }])


def shipment_analysis(df):

    results = []

    for shipment, group in df.groupby("shipment_id"):

        tn, fp, fn, tp = confusion_matrix(
            group["target"],
            group["prediction"],
            labels=[0, 1],
        ).ravel()

        results.append({
            "shipment_id": shipment,
            "observations": len(group),
            "positive_observations": int(
                group["target"].sum()
            ),
            "true_positives": tp,
            "false_positives": fp,
            "true_negatives": tn,
            "false_negatives": fn,
            "precision": (
                tp / (tp + fp) if tp + fp else 0
            ),
            "recall": (
                tp / (tp + fn) if tp + fn else 0
            ),
        })

    return pd.DataFrame(results)


def temporal_analysis(df):

    data = df.copy()

    data["date"] = data["Time"].dt.date
    data["hour"] = data["Time"].dt.hour

    daily = (
        data.groupby(["shipment_id", "date"])
        .agg(
            observations=("target", "size"),
            positive_count=("target", "sum"),
            false_positives=(
                "error_type",
                lambda x: (x == "False Positive").sum()
            ),
            false_negatives=(
                "error_type",
                lambda x: (x == "False Negative").sum()
            ),
            mean_probability=("probability", "mean"),
        )
        .reset_index()
    )

    hourly = (
        data.groupby(["shipment_id", "hour"])
        .agg(
            observations=("target", "size"),
            positive_count=("target", "sum"),
            false_positives=(
                "error_type",
                lambda x: (x == "False Positive").sum()
            ),
            false_negatives=(
                "error_type",
                lambda x: (x == "False Negative").sum()
            ),
            mean_probability=("probability", "mean"),
        )
        .reset_index()
    )

    return daily, hourly


def probability_analysis(df):

    data = df.copy()

    data["probability_band"] = pd.cut(
        data["probability"],
        bins=[
            0, 0.1, 0.2, 0.3, 0.4,
            0.5, 0.6, 0.7, 0.8, 0.9, 1.0
        ],
        include_lowest=True,
    )

    return (
        data.groupby(
            "probability_band",
            observed=False,
        )
        .agg(
            observations=("target", "size"),
            actual_positive_rate=("target", "mean"),
            predicted_positive_count=("prediction", "sum"),
        )
        .reset_index()
    )


def event_analysis(df, events):

    results = []

    for shipment, shipment_events in events.groupby(
        "shipment_id"
    ):

        shipment_data = df[
            df["shipment_id"] == shipment
        ].copy()

        for _, event in shipment_events.iterrows():

            onset = event["event_onset"]

            window_start = (
                onset - pd.Timedelta(minutes=120)
            )

            before = shipment_data[
                (shipment_data["Time"] >= window_start)
                & (shipment_data["Time"] < onset)
            ].copy()

            before = before.sort_values("Time")

            observation_count = len(before)

            expected_observations = 12

            if observation_count == 0:

                coverage = "Not evaluable"
                fully_evaluable = False

            else:

                expected_times = pd.date_range(
                    start=window_start,
                    periods=expected_observations,
                    freq="10min",
                )

                available_times = pd.DatetimeIndex(
                    before["Time"]
                )

                fully_evaluable = (
                    len(available_times) == expected_observations
                    and available_times.equals(expected_times)
                )

                coverage = (
                    "Fully evaluable"
                    if fully_evaluable
                    else "Partially evaluable"
                )

            alerts = before[
                before["prediction"] == 1
            ]

            first_alert = (
                alerts["Time"].min()
                if not alerts.empty
                else pd.NaT
            )

            lead_time = (
                (onset - first_alert).total_seconds() / 60
                if pd.notna(first_alert)
                else np.nan
            )

            detected = not alerts.empty

            results.append({
                "shipment_id": shipment,
                "event_onset": onset,
                "window_start": window_start,
                "observations_available": observation_count,
                "expected_observations": expected_observations,
                "coverage_status": coverage,
                "fully_evaluable": fully_evaluable,
                "alerts_before_event": len(alerts),
                "first_alert_time": first_alert,
                "lead_time_minutes": lead_time,
                "max_probability": (
                    before["probability"].max()
                    if not before.empty
                    else np.nan
                ),
                "event_detected": detected,
                "evaluable_detection": (
                    detected if fully_evaluable else np.nan
                ),
            })

    return pd.DataFrame(results)


def main():

    print("\n" + "=" * 75)
    print("DAY 20: TEMPORAL ERROR ANALYSIS")
    print("=" * 75)

    predictions, events = load_data()

    predictions = classify_errors(predictions)

    print("\nTotal Logistic Regression test observations:")
    print(len(predictions))

    print("\nError distribution:")
    print(
        predictions["error_type"]
        .value_counts()
        .to_string()
    )

    overall = overall_analysis(predictions)

    print("\nOVERALL ERROR SUMMARY")
    print(overall.round(4).to_string(index=False))

    shipment = shipment_analysis(predictions)

    print("\nSHIPMENT-LEVEL ERROR ANALYSIS")
    print(shipment.round(4).to_string(index=False))

    daily, hourly = temporal_analysis(predictions)

    print("\nDAILY ERROR ANALYSIS")
    print(daily.to_string(index=False))

    print("\nHOURLY ERROR ANALYSIS")
    print(hourly.to_string(index=False))

    probability = probability_analysis(predictions)

    print("\nPROBABILITY BAND ANALYSIS")
    print(probability.to_string(index=False))

    event_results = event_analysis(
        predictions,
        events,
    )

    print("\nEVENT-LEVEL TEMPORAL ANALYSIS")
    print(event_results.to_string(index=False))

    print("\nEVENT COVERAGE SUMMARY")

    print(
        event_results["coverage_status"]
        .value_counts()
        .to_string()
    )

    fully_evaluable = event_results[
        event_results["fully_evaluable"]
    ].copy()

    partially_evaluable = event_results[
        event_results["coverage_status"]
        == "Partially evaluable"
    ]

    not_evaluable = event_results[
        event_results["coverage_status"]
        == "Not evaluable"
    ]

    detected = int(
        fully_evaluable["event_detected"].sum()
    )

    total_evaluable = len(fully_evaluable)

    print("\nCOVERAGE-AWARE EVENT RESULTS")

    print("Total reconstructed events:", len(event_results))
    print("Fully evaluable events:", total_evaluable)
    print("Partially evaluable events:", len(partially_evaluable))
    print("Not evaluable events:", len(not_evaluable))

    if total_evaluable > 0:

        detection_rate = detected / total_evaluable

        print("Detected fully evaluable events:", detected)

        print(
            "Coverage-aware event detection rate:",
            f"{detection_rate:.2%}",
        )

        detected_events = fully_evaluable[
            fully_evaluable["event_detected"]
        ]

        if not detected_events.empty:

            print(
                "Mean lead time:",
                round(
                    detected_events["lead_time_minutes"].mean(),
                    2,
                ),
                "minutes",
            )

            print(
                "Median lead time:",
                round(
                    detected_events["lead_time_minutes"].median(),
                    2,
                ),
                "minutes",
            )

    else:

        print(
            "No fully evaluable events. "
            "Coverage-aware detection rate cannot be calculated."
        )

    # Save all results

    predictions.to_csv(
        OUTPUT / "day20_classified_predictions.csv",
        index=False,
    )

    overall.to_csv(
        OUTPUT / "day20_overall_error_summary.csv",
        index=False,
    )

    shipment.to_csv(
        OUTPUT / "day20_shipment_error_analysis.csv",
        index=False,
    )

    daily.to_csv(
        OUTPUT / "day20_daily_error_analysis.csv",
        index=False,
    )

    hourly.to_csv(
        OUTPUT / "day20_hourly_error_analysis.csv",
        index=False,
    )

    probability.to_csv(
        OUTPUT / "day20_probability_band_analysis.csv",
        index=False,
    )

    event_results.to_csv(
        OUTPUT / "day20_event_temporal_analysis.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("DAY 20 ANALYSIS COMPLETED")
    print("=" * 75)

    print("Results saved to:", OUTPUT)


if __name__ == "__main__":
    main()
