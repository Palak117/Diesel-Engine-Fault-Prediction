
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, recall_score

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data/processed/engine_features.parquet"
MODEL = ROOT / "models/fault_classification/xgboost_fault_classifier_v1.json"
ENCODER = ROOT / "models/fault_classification/fault_label_encoder_v1.joblib"

print("Loading test data...")
df = pd.read_parquet(DATA)
test = df[df["split"] == "test"].copy()

metadata = ["flag", "drive_cycle", "recording_id", "split", "fault_type"]
features = [c for c in df.columns if c not in metadata]

encoder = joblib.load(ENCODER)
model = XGBClassifier()
model.load_model(MODEL)

print("Generating predictions...")
X = test[features]
y_true = encoder.transform(test["fault_type"])
y_pred = model.predict(X)

test["actual"] = encoder.inverse_transform(y_true)
test["predicted"] = encoder.inverse_transform(y_pred)

print("\nOVERALL TEST ACCURACY")
print(f"{accuracy_score(y_true, y_pred) * 100:.2f}%")

print("\n1. ACCURACY BY RECORDING")
for recording_id, group in test.groupby("recording_id", sort=True):
    accuracy = accuracy_score(group["actual"], group["predicted"])
    actual_class = group["actual"].iloc[0]

    print(
        f"Recording {recording_id:>2} | "
        f"Actual: {actual_class:<16} | "
        f"Accuracy: {accuracy * 100:6.2f}% | "
        f"Rows: {len(group)}"
    )

print("\n2. RECALL BY ACTUAL CLASS")
for class_name, group in test.groupby("actual"):
    recall = (group["actual"] == group["predicted"]).mean()
    print(f"{class_name:<18} {recall * 100:6.2f}%")

print("\n3. MOST COMMON WRONG PREDICTIONS")
wrong = test[test["actual"] != test["predicted"]]

errors = (
    wrong.groupby(["actual", "predicted"])
    .size()
    .sort_values(ascending=False)
    .head(20)
)

print(errors.to_string())

print("\n4. ACCURACY BY DRIVE CYCLE")
for cycle, group in test.groupby("drive_cycle"):
    accuracy = accuracy_score(group["actual"], group["predicted"])
    print(f"{cycle:<22} {accuracy * 100:6.2f}%")

print("\n5. PREDICTED CLASS DISTRIBUTION")
print(test["predicted"].value_counts().sort_index())

print("\nDIAGNOSTIC COMPLETED.")
