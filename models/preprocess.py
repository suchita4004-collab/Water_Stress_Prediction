# models/preprocess.py

import pandas as pd
from pathlib import Path

# ----------------------------
# Paths
# ----------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "dataset" / "water_stress_raw.csv"
OUT_PATH = BASE_DIR / "dataset" / "water_stress_preprocessed.csv"

if not RAW_PATH.exists():
    raise FileNotFoundError(f"Raw dataset not found at {RAW_PATH}")

# ----------------------------
# Load data
# ----------------------------
df = pd.read_csv(RAW_PATH)

# ----------------------------
# Basic cleaning
# ----------------------------
df.dropna(inplace=True)

# Normalize text columns
df["crop_type"] = df["crop_type"].str.lower().str.strip()
df["electricity_usage_level"] = df["electricity_usage_level"].str.lower().str.strip()

# ----------------------------
# Feature Engineering
# ----------------------------
# This column FIXES your KeyError
df["water_stress_index"] = (
    df["rainfall_gap_days"] * 0.7 +
    df["tanker_demand_per_month"] * 1.3
)

# ----------------------------
# Save processed dataset
# ----------------------------
df.to_csv(OUT_PATH, index=False)

print("✅ Preprocessing completed successfully")
print(f"Saved file → {OUT_PATH}")
