
from pathlib import Path
import json
import time

import joblib
import numpy as np
import pandas as pd

from xgboost import XGBClassifier
from sklearn.preprocessing import LabelEncoder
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
DATA_PATH = ROOT / "data" / "processed" / "engine_features.parquet"
MODEL_DIR = ROOT / "models" / "fault_classification"
ARTIFACT_DIR = ROOT / "artifacts"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

print("Loading prepared feature dataset...")
df = pd.read_parquet(DATA_PATH)

metadata = ["flag", "drive_cycle", "recording_id", "split", "fault_type"]
feature_columns = [c for c in df.columns if c not in metadata]

# Validate input data
if df[feature_columns].isna().any().any():
    raise ValueError("Missing values found in model features.")

if not np.isfinite(df[feature_columns].to_numpy()).all():
    raise ValueError("Infinite values found in model features.")

train_df = df[df["split"] == "train"]
test_df = df[df["split"] == "test"]

X_train = train_df[feature_columns]
X_test = test_df[feature_columns]

encoder = LabelEncoder()
y_train = encoder.fit_transform(train_df["fault_type"])
y_test = encoder.transform(test_df["fault_type"])

print("\nDataset summary")
print("Training rows:", len(X_train))
print("Testing rows:", len(X_test))
print("Features:", len(feature_columns))
print("Classes:", list(encoder.classes_))

print("\nTraining class distribution:")
print(train_df["fault_type"].value_counts().sort_index())

print("\nTraining XGBoost classifier...")
start = time.time()

model = XGBClassifier(
    objective="multi:softprob",
    num_class=len(encoder.classes_),
    eval_metric="mlogloss",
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

model.fit(X_train, y_train)

print(f"Training completed in {(time.time() - start) / 60:.2f} minutes.")

print("\nEvaluating on the untouched 20% test set...")
predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)
balanced_accuracy = balanced_accuracy_score(y_test, predictions)
precision = precision_score(
    y_test, predictions, average="macro", zero_division=0
)
recall = recall_score(
    y_test, predictions, average="macro", zero_division=0
)
f1 = f1_score(
    y_test, predictions, average="macro", zero_division=0
)

print("\n========== FINAL TEST RESULTS ==========")
print(f"Accuracy:          {accuracy:.4f} ({accuracy * 100:.2f}%)")
print(f"Balanced accuracy: {balanced_accuracy:.4f}")
print(f"Macro precision:   {precision:.4f}")
print(f"Macro recall:      {recall:.4f}")
print(f"Macro F1-score:    {f1:.4f}")

print("\nClassification report:")
report = classification_report(
    y_test,
    predictions,
    labels=np.arange(len(encoder.classes_)),
    target_names=encoder.classes_,
    zero_division=0
)
print(report)

print("\nConfusion matrix:")
matrix = confusion_matrix(
    y_test,
    predictions,
    labels=np.arange(len(encoder.classes_))
)
print(matrix)

# Save new model files without overwriting existing files.
model_path = MODEL_DIR / "xgboost_fault_classifier_v1.json"
encoder_path = MODEL_DIR / "fault_label_encoder_v1.joblib"

if model_path.exists() or encoder_path.exists():
    raise FileExistsError(
        "Version 1 model files already exist. Rename the output files "
        "before running again; existing models will not be overwritten."
    )

model.save_model(model_path)
joblib.dump(encoder, encoder_path)

results = {
    "model": "XGBoost",
    "test_accuracy": float(accuracy),
    "balanced_accuracy": float(balanced_accuracy),
    "macro_precision": float(precision),
    "macro_recall": float(recall),
    "macro_f1": float(f1),
    "training_rows": len(X_train),
    "test_rows": len(X_test),
    "feature_count": len(feature_columns),
    "classes": encoder.classes_.tolist(),
    "split": "Existing chronological 80/20 split within each recording",
    "limitations": [
        "Test data comes from later portions of the same recordings.",
        "This does not establish generalization to entirely unseen experiments.",
        "Dataset is simulated automotive diesel-engine data."
    ]
}

results_path = ARTIFACT_DIR / "fault_classification_xgboost_v1.json"
if results_path.exists():
    raise FileExistsError(
        f"{results_path} already exists. Refusing to overwrite it."
    )

with open(results_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

report_path = ARTIFACT_DIR / "fault_classification_report_v1.txt"
if report_path.exists():
    raise FileExistsError(
        f"{report_path} already exists. Refusing to overwrite it."
    )

with open(report_path, "w", encoding="utf-8") as f:
    f.write("XGBoost Fault Classification - Final Test Report\n")
    f.write("=" * 55 + "\n\n")
    f.write(report)
    f.write("\nConfusion Matrix:\n")
    f.write(np.array2string(matrix))
    f.write(f"\n\nAccuracy: {accuracy:.4f}")
    f.write(f"\nBalanced Accuracy: {balanced_accuracy:.4f}")
    f.write(f"\nMacro F1: {f1:.4f}")

print("\nSaved model:", model_path)
print("Saved encoder:", encoder_path)
print("Saved metrics:", results_path)
print("Saved report:", report_path)
print("\nCLASSIFICATION TRAINING COMPLETED.")
