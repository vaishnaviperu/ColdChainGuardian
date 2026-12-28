
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/raw/strawberry_transport")

files = list(DATA_DIR.rglob("*.parquet"))

if not files:
    raise FileNotFoundError("No Parquet files found. Check the download.")

print(f"Found {len(files)} Parquet files")

for file in files:
    df = pd.read_parquet(file)

    print("\n" + "=" * 60)
    print("FILE:", file)
    print("SHAPE:", df.shape)

    print("\nCOLUMNS:")
    print(df.columns.tolist())

    print("\nFIRST 5 ROWS:")
    print(df.head())

    print("\nMISSING VALUES:")
    print(df.isnull().sum().sort_values(ascending=False).head(10))

    print("\nDATA TYPES:")
    print(df.dtypes)
