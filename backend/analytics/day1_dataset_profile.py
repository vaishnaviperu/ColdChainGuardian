
from pathlib import Path
import pandas as pd

DATA = Path("data/raw/strawberry_transport/data/w60_all.parquet")

df = pd.read_parquet(DATA)

print("\nDATASET SHAPE")
print(df.shape)

print("\nSHIPMENT DISTRIBUTION")
print(df["shipment_id"].value_counts(dropna=False))

print("\nTEMPERATURE SUMMARY")
sensor_cols = [
    "Front_Top", "Front_Middle", "Front_Bottom",
    "Middle_Top", "Middle_Middle", "Middle_Bottom",
    "Rear_Top", "Rear_Middle", "Rear_Bottom"
]

print(df[sensor_cols].describe().round(2))

print("\nLABEL DISTRIBUTION")
for col in ["risk_level", "label_R0", "label_R1", "label_R2"]:
    if col in df.columns:
        print(f"\n{col}")
        print(df[col].value_counts(dropna=False))

print("\nTRAINABILITY")
if "is_trainable" in df.columns:
    print(df["is_trainable"].value_counts(dropna=False))

print("\nTIME RANGE")
print(df["Time"].min(), "to", df["Time"].max())

print("\nDUPLICATE ROWS")
print(df.duplicated().sum())


print("\n" + "=" * 55)
print("LABEL CONSISTENCY CHECK")
print("=" * 55)

print("\nRisk level vs encoded labels:")

label_columns = ["label_R0", "label_R1", "label_R2"]

print(
    pd.crosstab(
        df["risk_level"],
        df["label_R0"],
        dropna=False
    )
)

print("\nChecking whether labels match risk levels:")

for risk, label in [(0, "label_R0"),
                    (1, "label_R1"),
                    (2, "label_R2")]:

    valid = df["risk_level"].notna() & df[label].notna()

    matches = (
        df.loc[valid, "risk_level"] ==
        risk
    ) == (
        df.loc[valid, label] == 1
    )

    print(
        f"{label}: "
        f"{matches.sum()} matching rows / "
        f"{len(matches)} checked"
    )

print("\nTRAINABILITY VS RISK LEVEL")
print(
    pd.crosstab(
        df["risk_level"],
        df["is_trainable"],
        margins=True
    )
)

print("\nMISSING SENSOR READINGS (%)")
sensor_cols = [
    "Front_Top", "Front_Middle", "Front_Bottom",
    "Middle_Top", "Middle_Middle", "Middle_Bottom",
    "Rear_Top", "Rear_Middle", "Rear_Bottom"
]

print(
    (df[sensor_cols].isna().mean() * 100)
    .round(2)
    .sort_values(ascending=False)
)

print("\n" + "=" * 60)
print("SHIPMENT-WISE DATA QUALITY ANALYSIS")
print("=" * 60)

sensor_cols = [
    "Front_Top", "Front_Middle", "Front_Bottom",
    "Middle_Top", "Middle_Middle", "Middle_Bottom",
    "Rear_Top", "Rear_Middle", "Rear_Bottom"
]

# 1. Risk-class distribution per shipment
print("\nRISK LEVEL BY SHIPMENT")
print(
    pd.crosstab(
        df["shipment_id"],
        df["risk_level"],
        margins=True,
        dropna=False
    )
)

# 2. Missing sensor percentage per shipment
print("\nMISSING SENSOR READINGS BY SHIPMENT (%)")
missing_by_shipment = (
    df.groupby("shipment_id")[sensor_cols]
    .apply(lambda group: group.isna().mean() * 100)
)

print(missing_by_shipment.round(2).to_string())

# 3. Missingness by risk level
print("\nMISSING SENSOR READINGS BY RISK LEVEL (%)")
missing_by_risk = (
    df.groupby("risk_level")[sensor_cols]
    .apply(lambda group: group.isna().mean() * 100)
)

print(missing_by_risk.round(2).to_string())

# 4. Trainability by risk level
print("\nTRAINABILITY BY RISK LEVEL")
print(
    pd.crosstab(
        df["risk_level"],
        df["is_trainable"],
        margins=True,
        dropna=False
    )
)

# 5. Inspect non-trainable labelled rows
print("\nNON-TRAINABLE ROWS WITH KNOWN RISK")
non_trainable = df[
    (df["is_trainable"] == False) &
    (df["risk_level"].notna())
]

print("Count:", len(non_trainable))
print(
    non_trainable[
        ["shipment_id", "Time", "risk_level"] + sensor_cols
    ].head(10).to_string(index=False)
)

# 6. Inspect all column names for possible leakage
print("\nALL DATASET COLUMNS")
for col in df.columns:
    print(col)
