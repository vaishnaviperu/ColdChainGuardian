
from pathlib import Path
import pandas as pd

DATA = Path("outputs/day3_threshold/threshold_oof_predictions.csv")
OUTPUT = Path("outputs/day3_diagnostics")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA)
df["Time"] = pd.to_datetime(df["Time"])

# An episode ends when the gap between flagged observations
# exceeds 20 minutes.
MAX_GAP_MINUTES = 20

def extract_episodes(group, flag_column):
    selected = group[group[flag_column] == 1].copy()

    if selected.empty:
        return []

    selected = selected.sort_values("Time")

    gap = selected["Time"].diff().dt.total_seconds() / 60

    selected["episode_id"] = (
        gap.isna() | (gap > MAX_GAP_MINUTES)
    ).cumsum()

    episodes = []

    for episode_id, episode in selected.groupby("episode_id"):
        episodes.append({
            "start": episode["Time"].min(),
            "end": episode["Time"].max(),
            "observations": len(episode),
        })

    return episodes


results = []

for shipment, group in df.groupby("shipment_id"):

    group = group.sort_values("Time")

    actual_episodes = extract_episodes(
        group, "actual"
    )

    predicted_episodes = extract_episodes(
        group, "predicted"
    )

    matched = 0
    false_alerts = 0

    for alert in predicted_episodes:

        overlaps = any(
            alert["start"] <= actual["end"]
            and alert["end"] >= actual["start"]
            for actual in actual_episodes
        )

        if overlaps:
            matched += 1
        else:
            false_alerts += 1

    missed_episodes = 0

    for actual in actual_episodes:

        detected = any(
            alert["start"] <= actual["end"]
            and alert["end"] >= actual["start"]
            for alert in predicted_episodes
        )

        if not detected:
            missed_episodes += 1

    results.append({
        "shipment": shipment,
        "actual_positive_episodes": len(actual_episodes),
        "predicted_alert_episodes": len(predicted_episodes),
        "matched_alert_episodes": matched,
        "false_alert_episodes": false_alerts,
        "missed_positive_episodes": missed_episodes,
    })

result_df = pd.DataFrame(results)

print("\nEVENT-LEVEL EVALUATION")
print(result_df.to_string(index=False))

print("\nTOTALS")
print(
    result_df.drop(columns="shipment")
    .sum()
    .to_string()
)

result_df.to_csv(
    OUTPUT / "event_level_evaluation.csv",
    index=False
)

print("\nSaved to:", OUTPUT)
