
from pathlib import Path

import pandas as pd

EVENTS_FILE = Path(
    "outputs/day3_diagnostics/actual_r2_event_onsets.csv"
)
OUTPUT = Path("outputs/day7_warning_robustness")
OUTPUT.mkdir(parents=True, exist_ok=True)

WINDOWS = [30, 60, 90, 120]
MAX_ALERT_GAP = 20

MODEL_FILES = {
    "Logistic Regression": {
        "Fixed": Path(
            "outputs/day4_advanced_loso/"
            "logistic_regression_oof_predictions.csv"
        ),
        "Tuned": Path(
            "outputs/day5_nested_threshold/"
            "logistic_regression_nested_oof_predictions.csv"
        ),
    },
    "Random Forest": {
        "Fixed": Path(
            "outputs/day4_advanced_loso/"
            "random_forest_oof_predictions.csv"
        ),
        "Tuned": Path(
            "outputs/day5_nested_threshold/"
            "random_forest_nested_oof_predictions.csv"
        ),
    },
    "Extra Trees": {
        "Fixed": Path(
            "outputs/day4_advanced_loso/"
            "extra_trees_oof_predictions.csv"
        ),
        "Tuned": Path(
            "outputs/day5_nested_threshold/"
            "extra_trees_nested_oof_predictions.csv"
        ),
    },
}


def load_predictions(path, strategy):
    df = pd.read_csv(path)
    df["Time"] = pd.to_datetime(df["Time"])

    if strategy == "Fixed":
        col = (
            "predicted"
            if "predicted" in df.columns
            else "fixed_prediction"
        )
    else:
        col = "tuned_prediction"

    df["prediction"] = df[col].astype(int)

    return df[["shipment_id", "Time", "prediction"]]


def build_episodes(df):
    episodes = []
    episode_id = 0

    for shipment, group in df.groupby("shipment_id"):
        alerts = group[group["prediction"] == 1].sort_values("Time")
        timestamps = alerts["Time"].tolist()

        if not timestamps:
            continue

        current = [timestamps[0]]

        for timestamp in timestamps[1:]:
            gap = (timestamp - current[-1]).total_seconds() / 60

            if gap <= MAX_ALERT_GAP:
                current.append(timestamp)
            else:
                episode_id += 1
                episodes.append({
                    "episode_id": episode_id,
                    "shipment_id": shipment,
                    "timestamps": current,
                    "start": current[0],
                    "end": current[-1],
                })
                current = [timestamp]

        episode_id += 1
        episodes.append({
            "episode_id": episode_id,
            "shipment_id": shipment,
            "timestamps": current,
            "start": current[0],
            "end": current[-1],
        })

    return episodes


def evaluate_window(episodes, events, window):
    used = set()
    matches = []

    for _, event in events.sort_values(
        ["shipment_id", "event_onset"]
    ).iterrows():

        onset = event["event_onset"]
        start = onset - pd.Timedelta(minutes=window)

        candidates = []

        for ep in episodes:
            if ep["shipment_id"] != event["shipment_id"]:
                continue

            if ep["episode_id"] in used:
                continue

            valid = [
                t for t in ep["timestamps"]
                if start <= t < onset
            ]

            if valid:
                candidates.append((
                    min(valid),
                    ep["episode_id"],
                ))

        if candidates:
            alert_time, episode_id = min(candidates)
            used.add(episode_id)

            matches.append({
                "shipment_id": event["shipment_id"],
                "event_onset": onset,
                "matched": True,
                "alert_time": alert_time,
                "lead_time_minutes": (
                    onset - alert_time
                ).total_seconds() / 60,
            })
        else:
            matches.append({
                "shipment_id": event["shipment_id"],
                "event_onset": onset,
                "matched": False,
                "alert_time": pd.NaT,
                "lead_time_minutes": None,
            })

    match_df = pd.DataFrame(matches)

    false_count = 0
    redundant_count = 0

    for ep in episodes:
        if ep["episode_id"] in used:
            continue

        overlaps = False

        for _, event in events.iterrows():
            if ep["shipment_id"] != event["shipment_id"]:
                continue

            start = event["event_onset"] - pd.Timedelta(
                minutes=window
            )

            if any(start <= t < event["event_onset"]
                   for t in ep["timestamps"]):
                overlaps = True
                break

        if overlaps:
            redundant_count += 1
        else:
            false_count += 1

    detected = int(match_df["matched"].sum())
    total = len(events)
    leads = match_df.loc[
        match_df["matched"], "lead_time_minutes"
    ].dropna()

    return {
        "warning_window_minutes": window,
        "actual_events": total,
        "detected_events": detected,
        "missed_events": total - detected,
        "event_recall": detected / total if total else 0,
        "total_alert_episodes": len(episodes),
        "matched_alert_episodes": detected,
        "false_alert_episodes": false_count,
        "redundant_alert_episodes": redundant_count,
        "mean_lead_time_minutes": (
            leads.mean() if len(leads) else None
        ),
        "median_lead_time_minutes": (
            leads.median() if len(leads) else None
        ),
    }, match_df


def main():
    events = pd.read_csv(EVENTS_FILE)
    events["event_onset"] = pd.to_datetime(
        events["event_onset"]
    )

    summaries = []
    match_outputs = []

    for model_name, strategies in MODEL_FILES.items():
        for strategy, path in strategies.items():
            print(f"\n{model_name} | {strategy}")

            predictions = load_predictions(path, strategy)
            episodes = build_episodes(predictions)

            for window in WINDOWS:
                summary, matches = evaluate_window(
                    episodes, events, window
                )

                summary["model"] = model_name
                summary["strategy"] = strategy
                summaries.append(summary)

                matches["model"] = model_name
                matches["strategy"] = strategy
                matches["warning_window_minutes"] = window
                match_outputs.append(matches)

                print(
                    f"{window} min | "
                    f"recall={summary['event_recall']:.3f} | "
                    f"detected={summary['detected_events']}/"
                    f"{summary['actual_events']} | "
                    f"false={summary['false_alert_episodes']} | "
                    f"lead={summary['mean_lead_time_minutes']}"
                )

    summary_df = pd.DataFrame(summaries)
    matches_df = pd.concat(match_outputs, ignore_index=True)

    summary_df.to_csv(
        OUTPUT / "warning_window_comparison.csv",
        index=False,
    )
    matches_df.to_csv(
        OUTPUT / "warning_window_event_matches.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("DAY 7: FINAL WARNING WINDOW ROBUSTNESS RESULTS")
    print("=" * 75)

    columns = [
        "model",
        "strategy",
        "warning_window_minutes",
        "event_recall",
        "detected_events",
        "missed_events",
        "false_alert_episodes",
        "redundant_alert_episodes",
        "mean_lead_time_minutes",
    ]

    print(summary_df[columns].round(3).to_string(index=False))
    print("\nSaved to:", OUTPUT)


if __name__ == "__main__":
    main()

