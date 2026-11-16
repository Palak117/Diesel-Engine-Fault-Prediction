
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data/processed/engine_features.parquet"
MODEL = ROOT / "models/fault_classification/xgboost_fault_classifier_v1.json"

print("Loading dataset and trained model...")
df = pd.read_parquet(DATA)

metadata = ["flag", "drive_cycle", "recording_id", "split", "fault_type"]
features = [c for c in df.columns if c not in metadata]

model = XGBClassifier()
model.load_model(MODEL)

importance = pd.DataFrame({
    "feature": features,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=False)

top_features = importance.head(10)["feature"].tolist()

print("\nTOP 10 FEATURES:")
print(importance.head(10).to_string(index=False))

print("\nTRAIN/TEST FEATURE DRIFT BY CLASS")
print("Standardized mean difference (SMD):")
print("Large absolute values indicate a distribution shift.")
print("-" * 75)

for class_name in sorted(df["fault_type"].unique()):
    train = df[
        (df["split"] == "train") &
        (df["fault_type"] == class_name)
    ]

    test = df[
        (df["split"] == "test") &
        (df["fault_type"] == class_name)
    ]

    print(f"\nCLASS: {class_name}")

    for feature in top_features:
        a = train[feature]
        b = test[feature]

        pooled_std = np.sqrt((a.var() + b.var()) / 2)

        if pooled_std == 0 or not np.isfinite(pooled_std):
            smd = 0.0 if a.mean() == b.mean() else np.inf
        else:
            smd = (b.mean() - a.mean()) / pooled_std

        print(
            f"{feature:<38} "
            f"Train={a.mean():>10.4f} "
            f"Test={b.mean():>10.4f} "
            f"SMD={smd:>8.3f}"
        )

print("\nRECORDING AND CLASS DISTRIBUTION")
summary = (
    df.groupby(["recording_id", "split", "fault_type", "drive_cycle"])
    .size()
    .rename("rows")
    .reset_index()
)
print(summary.to_string(index=False))

print("\nFEATURE DRIFT DIAGNOSTIC COMPLETED.")
