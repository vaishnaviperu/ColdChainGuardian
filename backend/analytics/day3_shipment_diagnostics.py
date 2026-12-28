
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path("data/processed/day2_early_warning_cohort.csv")
PREDICTIONS = Path(
    "outputs/day3_threshold/threshold_oof_predictions.csv"
)

OUTPUT = Path("outputs/day3_diagnostics")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA)
pred = pd.read_csv(PREDICTIONS)

df["probability"] = pred["probability"]
df["predicted"] = pred["predicted"]

features = [
    "W60_T_mean",
    "W60_T_std",
    "W60_T_range",
    "W60_delta",
    "W60_slope",
    "W60_spatial_range_mean",
    "W60_spatial_std_mean",
    "W60_hot_ratio_mean",
    "W60_over_auc_mean",
    "W60_over_dur_mean",
]

print("\n1. SHIPMENT DISTRIBUTION")

summary = df.groupby("shipment_id").agg(
    rows=("target", "size"),
    positives=("target", "sum"),
    positive_rate=("target", "mean"),
    mean_probability=("probability", "mean"),
    median_probability=("probability", "median"),
    predicted_alerts=("predicted", "sum"),
    alert_rate=("predicted", "mean"),
)

summary["actual_positive_rate"] = summary["positive_rate"]

print(summary.round(4).to_string())

summary.to_csv(OUTPUT / "shipment_summary.csv")

print("\n2. FEATURE DISTRIBUTION BY SHIPMENT")

feature_summary = df.groupby("shipment_id")[features].mean()

print(feature_summary.round(3).to_string())

feature_summary.to_csv(
    OUTPUT / "shipment_feature_means.csv"
)

print("\n3. POSITIVE VS NEGATIVE FEATURE DISTRIBUTIONS")

class_summary = df.groupby("target")[features].agg(
    ["mean", "median", "std"]
)

print(class_summary.round(3).to_string())

class_summary.to_csv(
    OUTPUT / "class_feature_summary.csv"
)

print("\n4. PREDICTED PROBABILITY DISTRIBUTION")

print(
    df.groupby("target")["probability"]
    .describe()
    .round(4)
)

print("\n5. S1 VS OTHER SHIPMENTS")

s1 = df[df["shipment_id"] == "S1"]
other = df[df["shipment_id"] != "S1"]

print("\nS1 feature means:")
print(s1[features].mean().round(3))

print("\nOther shipment feature means:")
print(other[features].mean().round(3))

print("\nS1 target rate:", round(s1["target"].mean(), 4))
print("Other target rate:", round(other["target"].mean(), 4))

print("\n6. ALERT PERFORMANCE BY SHIPMENT")

for shipment, group in df.groupby("shipment_id"):

    tp = (
        (group["target"] == 1) &
        (group["predicted"] == 1)
    ).sum()

    fp = (
        (group["target"] == 0) &
        (group["predicted"] == 1)
    ).sum()

    fn = (
        (group["target"] == 1) &
        (group["predicted"] == 0)
    ).sum()

    print(
        shipment,
        "| TP:", tp,
        "| FP:", fp,
        "| FN:", fn,
        "| alerts:", tp + fp
    )

print("\nSaved diagnostics to:", OUTPUT)
