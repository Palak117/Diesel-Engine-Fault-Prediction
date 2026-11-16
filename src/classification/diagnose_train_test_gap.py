
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, classification_report

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data/processed/engine_features.parquet"
MODEL = ROOT / "models/fault_classification/xgboost_fault_classifier_v1.json"
ENCODER = ROOT / "models/fault_classification/fault_label_encoder_v1.joblib"

print("Loading dataset...")
df = pd.read_parquet(DATA)

metadata = ["flag", "drive_cycle", "recording_id", "split", "fault_type"]
features = [c for c in df.columns if c not in metadata]

# Sample training rows for a manageable diagnostic.
train_sample = (
    df[df["split"] == "train"]
    .groupby("fault_type", group_keys=False)
    .sample(n=5000, random_state=42)
)

test = df[df["split"] == "test"]

encoder = joblib.load(ENCODER)
model = XGBClassifier()
model.load_model(MODEL)

def evaluate(frame, name):
    X = frame[features]
    y = encoder.transform(frame["fault_type"])
    pred = model.predict(X)

    print(f"\n{name}")
    print("-" * 55)
    print(f"Accuracy: {accuracy_score(y, pred) * 100:.2f}%")
    print(
        classification_report(
            y,
            pred,
            labels=np.arange(len(encoder.classes_)),
            target_names=encoder.classes_,
            zero_division=0
        )
    )

evaluate(train_sample, "TRAINING SAMPLE PERFORMANCE")
evaluate(test, "UNTOUCHED TEST PERFORMANCE")

print("\nTOP 20 FEATURE IMPORTANCES")
importance = pd.DataFrame({
    "feature": features,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=False)

print(importance.head(20).to_string(index=False))

print("\nTOP FEATURE GROUPS")
importance["group"] = importance["feature"].str.replace(
    r"_(rolling_mean|rolling_std|diff)_\d+$",
    "",
    regex=True
)
print(
    importance.groupby("group")["importance"]
    .sum()
    .sort_values(ascending=False)
    .head(20)
    .to_string()
)

print("\nDIAGNOSTIC COMPLETED.")
