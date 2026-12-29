from pathlib import Path

import pandas as pd


COHORT_FILE = Path(
    "data/processed/day2_early_warning_cohort.csv"
)

PREDICTIONS_FILE = Path(
    "outputs/day15_calibrated_decisions/"
    "day15_nested_oof_predictions.csv"
)

THRESHOLDS_FILE = Path(
    "outputs/day15_calibrated_decisions/"
    "day15_selected_thresholds.csv"
)

EVENTS_FILE = Path(
    "outputs/day3_diagnostics/actual_r2_event_onsets.csv"
)

OUTPUT = Path("outputs/day17_event_threshold_analysis")
OUTPUT.mkdir(parents=True, exist_ok=True)

WARNING_WINDOW_MINUTES = 120
MAX_ALERT_GAP_MINUTES = 20


def load_and_align_data():

    cohort = pd.read_csv(COHORT_FILE)
    predictions = pd.read_csv(PREDICTIONS_FILE)
    thresholds = pd.read_csv(THRESHOLDS_FILE)
    events = pd.read_csv(EVENTS_FILE)

    cohort["Time"] = pd.to_datetime(
        cohort["Time"], errors="raise"
    )

    events["event_onset"] = pd.to_datetime(
        events["event_onset"], errors="raise"
    )

    # Reconstruct row index within each shipment.
    cohort["row_index"] = range(len(cohort))

    required = [
        "shipment_id",
        "row_index",
        "target",
        "Time",
    ]

    if not all(c in cohort.columns for c in required):
        raise ValueError("Cohort is missing required columns.")

    required_predictions = [
        "shipment_id",
        "row_index",
        "actual",
        "raw_probability",
        "platt_probability",
    ]

    if not all(c in predictions.columns for c in required_predictions):
        raise ValueError("Prediction file is missing required columns.")

    df = cohort[
        ["shipment_id", "row_index", "Time", "target"]
    ].merge(
        predictions,
        on=["shipment_id", "row_index"],
        how="inner",
        validate="one_to_one",
    )

    if len(df) != len(cohort) or len(df) != len(predictions):
        raise ValueError(
            "Alignment failed: cohort and predictions "
            "do not have matching rows."
        )

    if not (df["target"].astype(int) == df["actual"].astype(int)).all():
        raise ValueError(
            "Target mismatch after alignment. "
            "Do not continue with event evaluation."
        )

    if df[["raw_probability", "platt_probability"]].isna().any().any():
        raise ValueError("Missing probability values detected.")

    print("Alignment validation passed.")
    print("Aligned rows:", len(df))
    print("Shipments:", df["shipment_id"].nunique())

    return df, thresholds, events


def build_alert_episodes(predictions):

    episodes = []
    episode_id = 0

    for shipment, group in predictions.groupby("shipment_id"):

        alerts = group[
            group["prediction"] == 1
        ].sort_values("Time")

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

            valid_alerts = [
                timestamp
                for timestamp in episode["timestamps"]
                if window_start <= timestamp < onset
            ]

            if valid_alerts:

                first_alert = min(valid_alerts)

                candidates.append((
                    first_alert,
                    episode["episode_id"],
                ))

        if candidates:

            alert_time, selected_id = min(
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
                "matched": True,
                "alert_time": alert_time,
                "lead_time_minutes": lead_time,
                "alert_episode_id": selected_id,
            })

        else:

            matches.append({
                "shipment_id": event["shipment_id"],
                "event_onset": onset,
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

        inside_window = False

        for _, event in events.iterrows():

            if episode["shipment_id"] != event["shipment_id"]:
                continue

            window_start = event["event_onset"] - pd.Timedelta(
                minutes=WARNING_WINDOW_MINUTES
            )

            if any(
                window_start <= timestamp < event["event_onset"]
                for timestamp in episode["timestamps"]
            ):
                inside_window = True
                break

        if inside_window:
            redundant_episodes.append(episode)
        else:
            false_episodes.append(episode)

    return match_df, false_episodes, redundant_episodes


def summarize(name, episodes, matches, false_alerts,
              redundant_alerts, events):

    detected = int(matches["matched"].sum())

    leads = matches.loc[
        matches["matched"], "lead_time_minutes"
    ].dropna()

    return {
        "strategy": name,
        "actual_events": len(events),
        "detected_events": detected,
        "missed_events": len(events) - detected,
        "event_recall": detected / len(events) if len(events) else 0,
        "alert_episodes": len(episodes),
        "false_alert_episodes": len(false_alerts),
        "redundant_alert_episodes": len(redundant_alerts),
        "mean_lead_time_minutes": (
            leads.mean() if len(leads) else None
        ),
        "median_lead_time_minutes": (
            leads.median() if len(leads) else None
        ),
    }


def main():

    df, thresholds, events = load_and_align_data()

    strategies = {}

    # Strategy 1: Original fixed threshold.
    strategies["Original Fixed 0.50"] = (
        df["raw_probability"] >= 0.50
    ).astype(int)

    # Strategy 2: Pooled threshold from Day 16.
    # Exploratory only: selected and evaluated on pooled predictions.
    strategies["Original Pooled 0.39"] = (
        df["raw_probability"] >= 0.39
    ).astype(int)

    # Strategies 3 and 4: Day 15 nested shipment thresholds.
    threshold_lookup = thresholds.set_index(
        "held_out_shipment"
    )

    raw_predictions = []
    platt_predictions = []

    for _, row in df.iterrows():

        shipment = row["shipment_id"]

        if shipment not in threshold_lookup.index:
            raise ValueError(
                f"Missing threshold for shipment {shipment}"
            )

        selected = threshold_lookup.loc[shipment]

        raw_predictions.append(
            int(
                row["raw_probability"]
                >= selected["raw_threshold"]
            )
        )

        platt_predictions.append(
            int(
                row["platt_probability"]
                >= selected["platt_threshold"]
            )
        )

    strategies["Original Nested Threshold"] = raw_predictions
    strategies["Platt Nested Threshold"] = platt_predictions

    all_summaries = []
    all_matches = []

    for name, prediction_values in strategies.items():

        print("\n" + "=" * 70)
        print(name)
        print("=" * 70)

        current = df[
            ["shipment_id", "Time", "target"]
        ].copy()

        current["prediction"] = prediction_values

        episodes = build_alert_episodes(current)

        matches, false_alerts, redundant_alerts = (
            evaluate_events(episodes, events)
        )

        summary = summarize(
            name,
            episodes,
            matches,
            false_alerts,
            redundant_alerts,
            events,
        )

        all_summaries.append(summary)

        matches.insert(0, "strategy", name)
        all_matches.append(matches)

        print(pd.Series(summary).to_string())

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

        prefix = (
            name.lower()
            .replace(" ", "_")
        )

        episode_export.to_csv(
            OUTPUT / f"{prefix}_episodes.csv",
            index=False,
        )

        pd.DataFrame(false_alerts).drop(
            columns=["timestamps"], errors="ignore"
        ).to_csv(
            OUTPUT / f"{prefix}_false_alerts.csv",
            index=False,
        )

        pd.DataFrame(redundant_alerts).drop(
            columns=["timestamps"], errors="ignore"
        ).to_csv(
            OUTPUT / f"{prefix}_redundant_alerts.csv",
            index=False,
        )

    summary_df = pd.DataFrame(all_summaries)

    match_df = pd.concat(
        all_matches,
        ignore_index=True,
    )

    summary_df.to_csv(
        OUTPUT / "day17_event_threshold_summary.csv",
        index=False,
    )

    match_df.to_csv(
        OUTPUT / "day17_event_matches.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("FINAL DAY 17 EVENT-LEVEL COMPARISON")
    print("=" * 75)

    print(summary_df.round(3).to_string(index=False))

    print("\nResults saved to:", OUTPUT)


if __name__ == "__main__":
    main()
