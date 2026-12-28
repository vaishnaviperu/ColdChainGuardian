
from pathlib import Path
import pandas as pd

RAW = Path(
    "data/raw/strawberry_transport/data/w60_all.parquet"
)

OUTPUT = Path("outputs/day3_diagnostics")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_parquet(RAW)

df["Time"] = pd.to_datetime(df["Time"])
df = df.sort_values(["shipment_id", "Time"]).copy()

events = []

for shipment, group in df.groupby("shipment_id"):

    group = group.sort_values("Time").copy()

    # Only identify an onset when the previous observation
    # has a known non-R2 risk state.
    previous_risk = group["risk_level"].shift(1)

    onset_mask = (
        (group["risk_level"] == 2)
        & (previous_risk.notna())
        & (previous_risk != 2)
    )

    onsets = group.loc[onset_mask]

    for _, row in onsets.iterrows():

        events.append({
            "shipment_id": shipment,
            "event_onset": row["Time"],
            "previous_risk_level": previous_risk.loc[row.name],
        })

events_df = pd.DataFrame(events)

print("\nACTUAL R2 EVENT ONSETS")
print(events_df.to_string(index=False))

print("\nEVENT COUNT BY SHIPMENT")

if not events_df.empty:
    print(
        events_df.groupby("shipment_id")
        .size()
        .to_string()
    )

print("\nTOTAL R2 ONSETS:", len(events_df))

events_df.to_csv(
    OUTPUT / "actual_r2_event_onsets.csv",
    index=False
)

# Inspect time intervals between consecutive R2 onsets
print("\nTIME BETWEEN R2 ONSETS")

if len(events_df) > 1:
    for shipment, group in events_df.groupby("shipment_id"):
        group = group.sort_values("event_onset")

        print(f"\n{shipment}")
        print(
            group["event_onset"]
            .diff()
            .dropna()
            .to_string(index=False)
        )

print("\nSaved to:", OUTPUT)
