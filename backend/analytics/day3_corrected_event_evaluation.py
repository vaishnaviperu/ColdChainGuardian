
from pathlib import Path
import pandas as pd

PREDICTIONS = Path(
    "outputs/day3_threshold/threshold_oof_predictions.csv"
)

EVENTS = Path(
    "outputs/day3_diagnostics/actual_r2_event_onsets.csv"
)

OUTPUT = Path("outputs/day3_diagnostics")
OUTPUT.mkdir(parents=True, exist_ok=True)

WINDOW_MINUTES = 120
MAX_EPISODE_GAP_MINUTES = 20

pred = pd.read_csv(PREDICTIONS)
events = pd.read_csv(EVENTS)

pred["Time"] = pd.to_datetime(pred["Time"])
events["event_onset"] = pd.to_datetime(events["event_onset"])

# --------------------------------------------------
# 1. Reconstruct predicted alert episodes
# --------------------------------------------------

def extract_alert_episodes(group):
    alerts = group[group["predicted"] == 1].copy()

    if alerts.empty:
        return []

    alerts = alerts.sort_values("Time")

    gaps = alerts["Time"].diff().dt.total_seconds() / 60

    alerts["episode_id"] = (
        gaps.isna() |
        (gaps > MAX_EPISODE_GAP_MINUTES)
    ).cumsum()

    episodes = []

    for episode_id, episode in alerts.groupby("episode_id"):
        episodes.append({
            "shipment_id": episode["shipment_id"].iloc[0],
            "alert_start": episode["Time"].min(),
            "alert_end": episode["Time"].max(),
            "observations": len(episode),
        })

    return episodes


all_episodes = []

for shipment, group in pred.groupby("shipment_id"):
    all_episodes.extend(extract_alert_episodes(group))

episodes_df = pd.DataFrame(all_episodes)

if episodes_df.empty:
    raise ValueError("No predicted alert episodes found.")

episodes_df = episodes_df.sort_values(
    ["shipment_id", "alert_start"]
).reset_index(drop=True)

episodes_df["episode_id"] = range(len(episodes_df))

# --------------------------------------------------
# 2. Match alerts to actual events one-to-one
# --------------------------------------------------

matches = []
used_episode_ids = set()

for _, event in events.sort_values(
    ["shipment_id", "event_onset"]
).iterrows():

    shipment = event["shipment_id"]
    onset = event["event_onset"]

    window_start = (
        onset - pd.Timedelta(minutes=WINDOW_MINUTES)
    )

    shipment_episodes = episodes_df[
        episodes_df["shipment_id"] == shipment
    ]

    candidates = shipment_episodes[
        (shipment_episodes["alert_start"] >= window_start)
        & (shipment_episodes["alert_start"] < onset)
        & (~shipment_episodes["episode_id"].isin(
            used_episode_ids
        ))
    ].sort_values("alert_start")

    if len(candidates) > 0:
        # Use the earliest alert in the 120-minute window
        chosen = candidates.iloc[0]

        used_episode_ids.add(int(chosen["episode_id"]))

        lead_time = (
            onset - chosen["alert_start"]
        ).total_seconds() / 60

        matches.append({
            "shipment_id": shipment,
            "event_onset": onset,
            "window_start": window_start,
            "matched": True,
            "alert_start": chosen["alert_start"],
            "lead_time_minutes": lead_time,
            "alert_episode_id": int(chosen["episode_id"]),
        })

    else:
        matches.append({
            "shipment_id": shipment,
            "event_onset": onset,
            "window_start": window_start,
            "matched": False,
            "alert_start": pd.NaT,
            "lead_time_minutes": None,
            "alert_episode_id": None,
        })

matches_df = pd.DataFrame(matches)

# --------------------------------------------------
# 3. Classify unmatched alert episodes
# --------------------------------------------------

unmatched_alerts = episodes_df[
    ~episodes_df["episode_id"].isin(used_episode_ids)
].copy()

def inside_any_event_window(alert):
    shipment_events = events[
        events["shipment_id"] == alert["shipment_id"]
    ]

    for _, event in shipment_events.iterrows():

        start = (
            event["event_onset"]
            - pd.Timedelta(minutes=WINDOW_MINUTES)
        )

        if start <= alert["alert_start"] < event["event_onset"]:
            return True

    return False


unmatched_alerts["inside_event_window"] = (
    unmatched_alerts.apply(
        inside_any_event_window,
        axis=1
    )
)

redundant_alerts = unmatched_alerts[
    unmatched_alerts["inside_event_window"]
]

false_alerts = unmatched_alerts[
    ~unmatched_alerts["inside_event_window"]
]

# --------------------------------------------------
# 4. Event-level summary
# --------------------------------------------------

summary = []

for shipment in sorted(events["shipment_id"].unique()):

    shipment_matches = matches_df[
        matches_df["shipment_id"] == shipment
    ]

    shipment_alerts = episodes_df[
        episodes_df["shipment_id"] == shipment
    ]

    shipment_false = false_alerts[
        false_alerts["shipment_id"] == shipment
    ]

    shipment_redundant = redundant_alerts[
        redundant_alerts["shipment_id"] == shipment
    ]

    detected = int(shipment_matches["matched"].sum())
    total_events = len(shipment_matches)

    lead_times = shipment_matches.loc[
        shipment_matches["matched"],
        "lead_time_minutes"
    ].dropna()

    summary.append({
        "shipment": shipment,
        "actual_events": total_events,
        "detected_events": detected,
        "missed_events": total_events - detected,
        "event_recall": (
            detected / total_events
            if total_events else 0
        ),
        "alert_episodes": len(shipment_alerts),
        "false_alert_episodes": len(shipment_false),
        "redundant_alert_episodes": len(shipment_redundant),
        "mean_lead_time_minutes": (
            lead_times.mean()
            if len(lead_times) else None
        ),
    })

summary_df = pd.DataFrame(summary)

# --------------------------------------------------
# 5. Print and save
# --------------------------------------------------

print("\nACTUAL EVENT TO ALERT MATCHING")
print(matches_df.to_string(index=False))

print("\nSHIPMENT-WISE EVENT PERFORMANCE")
print(summary_df.round(2).to_string(index=False))

print("\nOVERALL SUMMARY")

total_events = len(matches_df)
detected_events = int(matches_df["matched"].sum())

print("Actual R2 events:", total_events)
print("Detected events:", detected_events)
print("Missed events:", total_events - detected_events)

print(
    "Event recall:",
    round(detected_events / total_events, 4)
    if total_events else 0
)

print("Total alert episodes:", len(episodes_df))
print("Matched alert episodes:", detected_events)
print("False alert episodes:", len(false_alerts))
print("Redundant alert episodes:", len(redundant_alerts))

valid_leads = matches_df.loc[
    matches_df["matched"],
    "lead_time_minutes"
].dropna()

if len(valid_leads):
    print("Mean warning lead time:", round(valid_leads.mean(), 2))
    print("Median warning lead time:", round(valid_leads.median(), 2))

matches_df.to_csv(
    OUTPUT / "corrected_event_matches.csv",
    index=False
)

summary_df.to_csv(
    OUTPUT / "corrected_event_summary.csv",
    index=False
)

episodes_df.to_csv(
    OUTPUT / "predicted_alert_episodes.csv",
    index=False
)

false_alerts.to_csv(
    OUTPUT / "false_alert_episodes.csv",
    index=False
)

redundant_alerts.to_csv(
    OUTPUT / "redundant_alert_episodes.csv",
    index=False
)

print("\nSaved corrected evaluation to:", OUTPUT)

