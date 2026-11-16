
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

ORIGINAL = ROOT / "data/main_df_standardized.parquet"
PREPARED = ROOT / "data/processed/engine_data_prepared.parquet"

signals = [
    "EngRPM",
    "EngTq",
    "InTemp",
    "PrsEGR",
    "ExPrs",
    "MAP",
    "MAF"
]

print("Loading original dataset...")
original = pd.read_parquet(ORIGINAL)

print("\n1. ORIGINAL DATASET DISTRIBUTIONS")
print(original[signals].describe().T.to_string())

print("\n2. ORIGINAL FEATURE CORRELATIONS")
print(original[signals].corr().round(4).to_string())

print("\n3. CHECK IDENTICAL SIGNALS")
for a, b in [
    ("PrsEGR", "ExPrs"),
    ("MAP", "HPCInPrs"),
    ("EngRPM", "EngTq")
]:
    if a in original.columns and b in original.columns:
        difference = (original[a] - original[b]).abs()
        print(
            f"{a} vs {b}: "
            f"exactly_equal={original[a].equals(original[b])}, "
            f"mean_absolute_difference={difference.mean():.6f}"
        )

print("\n4. TRAIN/TEST DISTRIBUTIONS IN ORIGINAL DATA")
prepared = pd.read_parquet(PREPARED)

for signal in signals:
    print(f"\n{signal}")
    for split in ["train", "test"]:
        values = prepared.loc[prepared["split"] == split, signal]
        print(
            f"{split}: mean={values.mean():.5f}, "
            f"std={values.std():.5f}, "
            f"min={values.min():.5f}, "
            f"max={values.max():.5f}"
        )

print("\nSCALING INSPECTION COMPLETED.")
