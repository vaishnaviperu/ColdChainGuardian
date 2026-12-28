
from pathlib import Path
import pandas as pd

DATA = Path(
    "data/raw/strawberry_transport/data/w60_all.parquet"
)

df = pd.read_parquet(DATA)

TARGET = "y_next_120_R2"

# Keep only observations with known targets
known = df[df[TARGET].notna()].copy()

print("\nKNOWN TARGET OBSERVATIONS")
print(len(known))

# Separate current risk states
print("\nTARGET DISTRIBUTION BY CURRENT RISK")
print(
    pd.crosstab(
        known["risk_level"],
        known[TARGET],
        margins=True
    )
)

# Early-warning candidate observations:
# Current risk is not already severe, but future target is positive.
early_candidates = known[
    (known["risk_level"].isin([0, 1])) &
    (known[TARGET] == 1)
]

print("\nPRE-R2 EARLY-WARNING CANDIDATES")
print(len(early_candidates))

print("\nEARLY-WARNING CANDIDATES BY SHIPMENT")
print(
    early_candidates["shipment_id"]
    .value_counts()
    .sort_index()
)

# Current severe-risk observations
already_severe = known[
    known["risk_level"] == 2
]

print("\nOBSERVATIONS ALREADY IN R2")
print(len(already_severe))

# Trainability comparison for known target rows
print("\nKNOWN TARGETS VS TRAINABILITY")
print(
    pd.crosstab(
        known["is_trainable"],
        known[TARGET],
        margins=True
    )
)

# Check temporal ordering and duplicate timestamps
print("\nTIMESTAMP CHECK")
print("Missing timestamps:", df["Time"].isna().sum())

print("\nROWS PER SHIPMENT AFTER TIME SORTING")
for shipment, group in df.groupby("shipment_id"):
    group = group.sort_values("Time")
    print(
        shipment,
        "| rows:", len(group),
        "| first:", group["Time"].min(),
        "| last:", group["Time"].max(),
        "| duplicate timestamps:",
        group["Time"].duplicated().sum()
    )

print("\nTARGET AND CURRENT RISK EXAMPLES")
print(
    known[
        [
            "shipment_id",
            "Time",
            "risk_level",
            TARGET,
            "is_trainable"
        ]
    ].head(20).to_string(index=False)
)
