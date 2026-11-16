
from pathlib import Path
import json
import time

import joblib
import numpy as np
import pandas as pd

from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data/processed/engine_features.parquet"
MODEL_DIR = ROOT / "models/fault_classification"
ARTIFACT_DIR = ROOT / "artifacts"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "xgboost_binary_fault_v1.json"
REPORT_PATH = ARTIFACT_DIR / "binary_fault_report_v1.json"

if MODEL_PATH.exists() or REPORT_PATH.exists():
    raise FileExistsError(
        "Version 1 binary model or report already exists. "
        "Existing files will not be overwritten."
    )

print("Loading dataset...")
df = pd.read_parquet(DATA)

metadata = [
    "flag",
    "drive_cycle",
    "recording_id",
    "split",
    "fault_type"
]

features = [
    c for c in df.columns
    if c not in metadata and c != "ExPrs"
]

# Verify the duplicate signal is excluded.
assert "PrsEGR" in features
assert "ExPrs" not in features

if df[features].isna().any().any():
    raise ValueError("Missing model feature values detected.")

if not np.isfinite(df[features].to_numpy()).all():
    raise ValueError("Infinite model feature values detected.")

train = df[df["split"] == "train"]
test = df[df["split"] == "test"]

X_train = train[features]
X_test = test[features]

# Healthy = 0, every fault category = 1
y_train = (train["fault_type"] != "Healthy").astype(int)
y_test = (test["fault_type"] != "Healthy").astype(int)

# Balanced sample weights calculated from training data only.
class_counts = y_train.value_counts()
weights = {
    cls: len(y_train) / (2 * count)
    for cls, count in class_counts.items()
}
sample_weights = y_train.map(weights)

print("\nDATASET SUMMARY")
print("Training rows:", len(X_train))
print("Testing rows:", len(X_test))
print("Features:", len(features))
print("Training class counts:")
print(y_train.value_counts().sort_index())
print("Training sample weights:", weights)

print("\nTraining binary XGBoost classifier...")
start = time.time()

model = XGBClassifier(
    objective="binary:logistic",
    eval_metric="logloss",
    tree_method="hist",
    n_estimators=150,
    max_depth=6,
    learning_rate=0.08,
    subsample=0.8,
    colsample_bytree=0.8,
    reg_lambda=1.0,
    random_state=42,
    n_jobs=4
)

model.fit(
    X_train,
    y_train,
    sample_weight=sample_weights
)

print(
    f"Training time: {(time.time() - start) / 60:.2f} minutes"
)

print("\nEvaluating untouched test data...")
probabilities = model.predict_proba(X_test)[:, 1]
predictions = (probabilities >= 0.5).astype(int)

accuracy = accuracy_score(y_test, predictions)
balanced = balanced_accuracy_score(y_test, predictions)
precision = precision_score(y_test, predictions, zero_division=0)
recall = recall_score(y_test, predictions, zero_division=0)
f1 = f1_score(y_test, predictions, zero_division=0)

print("\n========== BINARY TEST RESULTS ==========")
print(f"Accuracy:          {accuracy * 100:.2f}%")
print(f"Balanced accuracy: {balanced * 100:.2f}%")
print(f"Fault precision:   {precision * 100:.2f}%")
print(f"Fault recall:      {recall * 100:.2f}%")
print(f"Fault F1-score:    {f1 * 100:.2f}%")

print("\nClassification report:")
print(
    classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        target_names=["Healthy", "Faulty"],
        zero_division=0
    )
)

matrix = confusion_matrix(y_test, predictions, labels=[0, 1])

print("Confusion matrix:")
print(matrix)

model.save_model(MODEL_PATH)

results = {
    "model": "XGBoost binary fault classifier",
    "classes": {
        "0": "Healthy",
        "1": "Faulty"
    },
    "test_accuracy": float(accuracy),
    "balanced_accuracy": float(balanced),
    "fault_precision": float(precision),
    "fault_recall": float(recall),
    "fault_f1": float(f1),
    "training_rows": len(X_train),
    "test_rows": len(X_test),
    "feature_count": len(features),
    "excluded_duplicate_feature": "ExPrs",
    "threshold": 0.5,
    "split": "Existing chronological 80/20 split within each recording",
    "limitations": [
        "Test samples are later portions of existing recordings.",
        "Generalization to unseen experiments is not established.",
        "Dataset represents simulated automotive diesel-engine data."
    ],
    "confusion_matrix": matrix.tolist()
}

with open(REPORT_PATH, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nSaved model:", MODEL_PATH)
print("Saved report:", REPORT_PATH)
print("\nBINARY CLASSIFICATION COMPLETED.")
