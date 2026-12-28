
from pathlib import Path
import pandas as pd

RAW = Path(
    "data/raw/strawberry_transport/data/w60_all.parquet"
)

OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "y_next_120_R2"

# Historical features only
FEATURES = [
    "W60_T_mean",
    "W60_T_std",
    "W60_T_min",
    "W60_T_max",
    "W60_T_range",
    "W60_delta",
    "W60_slope",
    "W60_spatial_range_mean",
    "W60_spatial_range_max",
    "W60_spatial_std_mean",
    "W60_hot_ratio_mean",
    "W60_hot_ratio_max",
    "W60_over_auc_mean",
    "W60_over_auc_max",
    "W60_under_auc_mean",
    "W60_under_auc_max",
    "W60_over_dur_mean",
    "W60_under_dur_mean",
]

df = pd.read_parquet(RAW)

# Confirm required columns exist
required = (
    FEATURES
    + [
        TARGET,
        "risk_level",
        "shipment_id",
        "Time",
        "is_trainable",
    ]
)

missing = [col for col in required if col not in df.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

# Restrict to pre-R2 observations
cohort = df[
    df["risk_level"].isin([0, 1])
    & df[TARGET].notna()
].copy()

# Keep only rows with usable historical feature data.
# Do not impute missing values at this stage.
cohort = cohort.dropna(subset=FEATURES)

# Retain only the fields required for modelling and evaluation
prepared = cohort[
    [
        "shipment_id",
        "Time",
        "risk_level",
        "is_trainable",
        TARGET,
    ] + FEATURES
].copy()

prepared = prepared.sort_values(
    ["shipment_id", "Time"]
).reset_index(drop=True)

# Rename target for modelling
prepared = prepared.rename(
    columns={TARGET: "target"}
)

prepared["target"] = prepared["target"].astype(int)

# Save without modifying original data
output_file = OUTPUT_DIR / "day2_early_warning_cohort.csv"
prepared.to_csv(output_file, index=False)

print("\nEARLY-WARNING DATASET")
print("Shape:", prepared.shape)
print("Saved:", output_file)

print("\nTARGET DISTRIBUTION")
print(prepared["target"].value_counts())

print("\nTARGET PERCENTAGES")
print(
    (prepared["target"].value_counts(normalize=True) * 100)
    .round(2)
)

print("\nSHIPMENT-WISE TARGET DISTRIBUTION")
print(
    pd.crosstab(
        prepared["shipment_id"],
        prepared["target"],
        margins=True
    )
)

print("\nTRAINABILITY")
print(
    pd.crosstab(
        prepared["is_trainable"],
        prepared["target"],
        margins=True
    )
)

print("\nMISSING VALUES IN SELECTED FEATURES")
print(
    prepared[FEATURES].isna().sum().sort_values(
        ascending=False
    )
)
