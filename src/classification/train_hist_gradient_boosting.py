
from pathlib import Path
import json
import time

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import HistGradientBoostingClassifier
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

MODEL_PATH = MODEL_DIR / "hist_gradient_boosting_binary_v1.joblib"
REPORT_PATH = ARTIFACT_DIR / "hist_gradient_boosting_binary_v1.json"

if MODEL_PATH.exists() or REPORT_PATH.exists():
    raise FileExistsError(
        "Output already exists. Refusing to overwrite existing files."
    )

print("Loading dataset...")
df = pd.read_parquet(DATA)

metadata = ["flag", "drive_cycle", "recording_id", "split", "fault_type"]
features = [
    c for c in df.columns
    if c not in metadata and c != "ExPrs"
]

if df[features].isna().any().any():
    raise ValueError("Missing feature values detected.")

if not np.isfinite(df[features].to_numpy()).all():
    raise ValueError("Infinite feature values detected.")

train = df[df["split"] == "train"].copy()
test = df[df["split"] == "test"].copy()

train["binary_target"] = (train["fault_type"] != "Healthy").astype("int8")
y_test = (test["fault_type"] != "Healthy").astype("int8")

# Balanced sample: 150,000 healthy and 150,000 faulty training rows.
# Sampling is performed only from the training partition.
balanced_train = (
    train.groupby("binary_target", group_keys=False)
    .sample(n=150_000, random_state=42)
)

X_train = balanced_train[features]
y_train = balanced_train["binary_target"]

X_test = test[features]

print("\nDATASET SUMMARY")
print("Training sample rows:", len(X_train))
print("Testing rows:", len(X_test))
print("Features:", len(features))
print("\nTraining sample distribution:")
print(y_train.value_counts().sort_index())
print("\nTest distribution:")
print(y_test.value_counts().sort_index())

print("\nTraining HistGradientBoostingClassifier...")
start = time.time()

model = HistGradientBoostingClassifier(
    learning_rate=0.08,
    max_iter=120,
    max_leaf_nodes=31,
    min_samples_leaf=50,
    l2_regularization=2.0,
    early_stopping=True,
    validation_fraction=0.1,
    n_iter_no_change=15,
    random_state=42
)

model.fit(X_train, y_train)

print(f"Training time: {(time.time() - start) / 60:.2f} minutes")
print("Iterations used:", model.n_iter_)

print("\nEvaluating untouched test data...")
predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)
balanced = balanced_accuracy_score(y_test, predictions)
precision = precision_score(y_test, predictions, zero_division=0)
recall = recall_score(y_test, predictions, zero_division=0)
f1 = f1_score(y_test, predictions, zero_division=0)

print("\n========== HIST GRADIENT BOOSTING RESULTS ==========")
print(f"Accuracy:          {accuracy * 100:.2f}%")
print(f"Balanced accuracy: {balanced * 100:.2f}%")
print(f"Fault precision:   {precision * 100:.2f}%")
print(f"Fault recall:      {recall * 100:.2f}%")
print(f"Fault F1-score:    {f1 * 100:.2f}%")

print("\nClassification report:")
print(classification_report(
    y_test,
    predictions,
    labels=[0, 1],
    target_names=["Healthy", "Faulty"],
    zero_division=0
))

matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
print("Confusion matrix:")
print(matrix)

joblib.dump(model, MODEL_PATH)

results = {
    "model": "HistGradientBoostingClassifier",
    "test_accuracy": float(accuracy),
    "balanced_accuracy": float(balanced),
    "fault_precision": float(precision),
    "fault_recall": float(recall),
    "fault_f1": float(f1),
    "training_sample_rows": len(X_train),
    "test_rows": len(X_test),
    "feature_count": len(features),
    "training_sampling": "150000 rows per binary class from training partition",
    "split": "Existing chronological 80/20 split within each recording",
    "confusion_matrix": matrix.tolist(),
    "limitations": [
        "Test samples are later portions of existing recordings.",
        "Generalization to unseen experiments is not established.",
        "Dataset represents simulated automotive diesel-engine data."
    ]
}

with open(REPORT_PATH, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nSaved model:", MODEL_PATH)
print("Saved report:", REPORT_PATH)
print("\nHIST GRADIENT BOOSTING TRAINING COMPLETED.")
