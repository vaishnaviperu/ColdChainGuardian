
from pathlib import Path
import pandas as pd

DATA = Path(
    "data/raw/strawberry_transport/data/w60_all.parquet"
)

df = pd.read_parquet(DATA)

print("DATASET:", df.shape)

# Target distribution
target = "y_next_120_R2"

print("\nTARGET DISTRIBUTION")
print(df[target].value_counts(dropna=False))

print("\nTARGET DISTRIBUTION BY SHIPMENT")
print(
    pd.crosstab(
        df["shipment_id"],
        df[target],
        margins=True,
        dropna=False
    )
)

# Target availability and trainability
print("\nTARGET VS TRAINABILITY")
print(
    pd.crosstab(
        df[target],
        df["is_trainable"],
        margins=True,
        dropna=False
    )
)

# Future target availability by risk level
print("\nCURRENT RISK VS FUTURE TARGET")
print(
    pd.crosstab(
        df["risk_level"],
        df[target],
        margins=True,
        dropna=False
    )
)

# Check missingness in the target
print("\nTARGET MISSING VALUES")
print(df[target].isna().sum())

# Historical feature availability
historical_features = [
    "W60_T_mean",
    "W60_T_std",
    "W60_T_min",
    "W60_T_max",
    "W60_T_range",
    "W60_slope",
    "W60_hot_ratio_mean",
    "W60_over_dur_mean",
    "W60_under_dur_mean",
]

print("\nHISTORICAL FEATURE MISSINGNESS (%)")
print(
    (df[historical_features].isna().mean() * 100)
    .round(2)
)

# Count usable temperature sensors per observation
sensor_cols = [
    "Front_Top", "Front_Middle", "Front_Bottom",
    "Middle_Top", "Middle_Middle", "Middle_Bottom",
    "Rear_Top", "Rear_Middle", "Rear_Bottom"
]

df["available_sensors"] = df[sensor_cols].notna().sum(axis=1)

print("\nAVAILABLE SENSOR COUNT")
print(df["available_sensors"].value_counts().sort_index())

print("\nTARGET BY AVAILABLE SENSOR COUNT")
print(
    pd.crosstab(
        df["available_sensors"],
        df[target],
        margins=True,
        dropna=False
    )
)
