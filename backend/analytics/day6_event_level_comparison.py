
from pathlib import Path

import pandas as pd


EVENTS_FILE = Path(
    "outputs/day3_diagnostics/actual_r2_event_onsets.csv"
)

OUTPUT = Path("outputs/day6_event_comparison")
OUTPUT.mkdir(parents=True, exist_ok=True)

WARNING_WINDOW_MINUTES = 120
MAX_ALERT_GAP_MINUTES = 20

MODEL_FILES = {
    "Logistic Regression": {
        "Fixed 0.50": Path(
            "outputs/day4_advanced_loso/"
            "logistic_regression_oof_predictions.csv"
        ),
        "Nested tuned": Path(
            "outputs/day5_nested_threshold/"
            "logistic_regression_nested_oof_predictions.csv"
        ),
    },
    "Random Forest": {
        "Fixed 0.50": Path(
            "outputs/day4_advanced_loso/"
            "random_forest_oof_predictions.csv"
        ),
        "Nested tuned": Path(
            "outputs/day5_nested_threshold/"
            "random_forest_nested_oof_predictions.csv"
        ),
    },
    "Extra Trees": {
        "Fixed 0.50": Path(
            "outputs/day4_advanced_loso/"
            "extra_trees_oof_predictions.csv"
        ),
        "Nested tuned": Path(
            "outputs/day5_nested_threshold/"
            "extra_trees_nested_oof_predictions.csv"
        ),
    },
}


def load_predictions(path, strategy):
    if not path.exists():
        raise FileNotFoundError(f"Missing prediction file: {path}")

    df = pd.read_csv(path)

    required = ["shipment_id", "Time"]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"{path}: missing columns {missing}")

    if strategy == "Fixed 0.50":
        column = (
            "predicted"
            if "predicted" in df.columns
            else "fixed_prediction"
        )
    else:
        column = "tuned_prediction"

    if column not in df.columns:
        raise ValueError(f"{path}: missing prediction column {column}")

    df["Time"] = pd.to_datetime(df["Time"], errors="raise")
    df["prediction"] = df[column].astype(int)

    if not df["prediction"].isin([0, 1]).all():
        raise ValueError(f"{path}: predictions must be binary")

    return df[["shipment_id", "Time", "prediction"]].sort_values(
        ["shipment_id", "Time"]
    ).reset_index(drop=True)


def build_alert_episodes(predictions):
    episodes = []
    episode_id = 0

    for shipment, group in predictions.groupby("shipment_id"):
        alerts = group[group["prediction"] == 1].sort_values("Time")

        if alerts.empty:
            continue

        timestamps = alerts["Time"].tolist()
        current = [timestamps[0]]

        for timestamp in timestamps[1:]:
            gap = (
                timestamp - current[-1]
            ).total_seconds() / 60

            if gap <= MAX_ALERT_GAP_MINUTES:
                current.append(timestamp)
            else:
                episode_id += 1
                episodes.append({
                    "episode_id": episode_id,
                    "shipment_id": shipment,
                    "alert_start": current[0],
                    "alert_end": current[-1],
                    "alert_observations": len(current),
                    "timestamps": current,
                })
                current = [timestamp]

        episode_id += 1
        episodes.append({
            "episode_id": episode_id,
            "shipment_id": shipment,
            "alert_start": current[0],
            "alert_end": current[-1],
            "alert_observations": len(current),
            "timestamps": current,
        })

    return episodes


def evaluate_events(episodes, events):
    matches = []
    used_episodes = set()

    for _, event in events.sort_values(
        ["shipment_id", "event_onset"]
    ).iterrows():

        onset = event["event_onset"]
        window_start = onset - pd.Timedelta(
            minutes=WARNING_WINDOW_MINUTES
        )

        candidates = []

        for episode in episodes:
            if episode["shipment_id"] != event["shipment_id"]:
                continue

            if episode["episode_id"] in used_episodes:
                continue

            # Use an alert observation inside the warning window,
            # even if its episode started before the window.
            valid_alerts = [
                timestamp
                for timestamp in episode["timestamps"]
                if window_start <= timestamp < onset
            ]

            if valid_alerts:
                first_valid_alert = min(valid_alerts)
                candidates.append((
                    first_valid_alert,
                    episode["episode_id"],
                    episode,
                ))

        if candidates:
            alert_time, selected_id, selected_episode = min(
                candidates,
                key=lambda item: item[0],
            )

            used_episodes.add(selected_id)

            lead_time = (
                onset - alert_time
            ).total_seconds() / 60

            matches.append({
                "shipment_id": event["shipment_id"],
                "event_onset": onset,
                "window_start": window_start,
                "matched": True,
                "alert_time": alert_time,
                "lead_time_minutes": lead_time,
                "alert_episode_id": selected_id,
            })
        else:
            matches.append({
                "shipment_id": event["shipment_id"],
                "event_onset": onset,
                "window_start": window_start,
                "matched": False,
                "alert_time": pd.NaT,
                "lead_time_minutes": None,
                "alert_episode_id": None,
            })

    match_df = pd.DataFrame(matches)

    false_episodes = []
    redundant_episodes = []

    for episode in episodes:
        if episode["episode_id"] in used_episodes:
            continue

        inside_any_event_window = False

        for _, event in events.iterrows():
            if episode["shipment_id"] != event["shipment_id"]:
                continue

            start = event["event_onset"] - pd.Timedelta(
                minutes=WARNING_WINDOW_MINUTES
            )

            if any(
                start <= timestamp < event["event_onset"]
                for timestamp in episode["timestamps"]
            ):
                inside_any_event_window = True
                break

        if inside_any_event_window:
            redundant_episodes.append(episode)
        else:
            false_episodes.append(episode)

    return match_df, false_episodes, redundant_episodes


def summarize(
    model_name,
    strategy,
    episodes,
    matches,
    false_episodes,
    redundant_episodes,
    events,
):
    detected = int(matches["matched"].sum())
    total_events = len(events)
    missed = total_events - detected

    leads = matches.loc[
        matches["matched"], "lead_time_minutes"
    ].dropna()

    return {
        "model": model_name,
        "strategy": strategy,
        "actual_events": total_events,
        "detected_events": detected,
        "missed_events": missed,
        "event_recall": (
            detected / total_events if total_events else 0
        ),
        "alert_episodes": len(episodes),
        "matched_alert_episodes": detected,
        "false_alert_episodes": len(false_episodes),
        "redundant_alert_episodes": len(redundant_episodes),
        "mean_lead_time_minutes": (
            leads.mean() if len(leads) else None
        ),
        "median_lead_time_minutes": (
            leads.median() if len(leads) else None
        ),
    }


def main():
    if not EVENTS_FILE.exists():
        raise FileNotFoundError(
            f"Missing reconstructed events file: {EVENTS_FILE}"
        )

    events = pd.read_csv(EVENTS_FILE)
    required = ["shipment_id", "event_onset"]

    if any(c not in events.columns for c in required):
        raise ValueError(
            f"Event file must contain {required}"
        )

    events["event_onset"] = pd.to_datetime(
        events["event_onset"], errors="raise"
    )

    all_summaries = []
    all_matches = []

    for model_name, strategies in MODEL_FILES.items():
        for strategy, path in strategies.items():
            print("\n" + "=" * 65)
            print(f"{model_name} | {strategy}")
            print("=" * 65)

            predictions = load_predictions(path, strategy)

            episodes = build_alert_episodes(predictions)

            matches, false_episodes, redundant_episodes = (
                evaluate_events(episodes, events)
            )

            summary = summarize(
                model_name,
                strategy,
                episodes,
                matches,
                false_episodes,
                redundant_episodes,
                events,
            )

            all_summaries.append(summary)

            matches.insert(0, "model", model_name)
            matches.insert(1, "strategy", strategy)
            all_matches.append(matches)

            print(
                matches[
                    [
                        "shipment_id",
                        "event_onset",
                        "matched",
                        "alert_time",
                        "lead_time_minutes",
                    ]
                ].to_string(index=False)
            )

            print("\nSUMMARY")
            print(pd.Series(summary).to_string())

            prefix = (
                model_name.lower().replace(" ", "_")
                + "_"
                + strategy.lower().replace(" ", "_")
            )

            episode_export = pd.DataFrame([
                {
                    "episode_id": ep["episode_id"],
                    "shipment_id": ep["shipment_id"],
                    "alert_start": ep["alert_start"],
                    "alert_end": ep["alert_end"],
                    "alert_observations": ep["alert_observations"],
                }
                for ep in episodes
            ])

            episode_export.to_csv(
                OUTPUT / f"{prefix}_alert_episodes.csv",
                index=False,
            )

            pd.DataFrame(false_episodes).drop(
                columns=["timestamps"], errors="ignore"
            ).to_csv(
                OUTPUT / f"{prefix}_false_alerts.csv",
                index=False,
            )

            pd.DataFrame(redundant_episodes).drop(
                columns=["timestamps"], errors="ignore"
            ).to_csv(
                OUTPUT / f"{prefix}_redundant_alerts.csv",
                index=False,
            )

    summary_df = pd.DataFrame(all_summaries)
    match_df = pd.concat(all_matches, ignore_index=True)

    summary_df.to_csv(
        OUTPUT / "day6_model_event_comparison.csv",
        index=False,
    )

    match_df.to_csv(
        OUTPUT / "day6_event_matches.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("FINAL DAY 6 EVENT-LEVEL COMPARISON")
    print("=" * 75)

    print(
        summary_df.round(3).to_string(index=False)
    )

    print("\nSaved all Day 6 results to:", OUTPUT)


if __name__ == "__main__":
    main()

