"""Configuration and path definitions for AutoGuard AI V2 Backend."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts"
MODEL_DIR = PROJECT_ROOT / "models"

BINARY_MODEL_PATH = MODEL_DIR / "fault_classification" / "autoguard_binary_classifier_v2.joblib"
MULTICLASS_MODEL_PATH = MODEL_DIR / "fault_classification" / "autoguard_best_classifier_v2.joblib"
FORECASTER_MODEL_PATH = MODEL_DIR / "forecasting" / "sensor_forecaster_v2.joblib"

BINARY_METRICS_PATH = ARTIFACT_DIR / "binary_fault_report_v2.json"
MULTICLASS_METRICS_PATH = ARTIFACT_DIR / "fault_classification_metrics_v2.json"
FORECAST_METRICS_PATH = ARTIFACT_DIR / "sensor_forecasting_metrics_v2.json"
COMPARISON_CSV_PATH = ARTIFACT_DIR / "model_comparison_v1_vs_v2.csv"
VALIDATION_BINARY_BENCHMARK_PATH = ARTIFACT_DIR / "validation_binary_benchmark_v2.csv"
VALIDATION_MULTICLASS_BENCHMARK_PATH = ARTIFACT_DIR / "validation_multiclass_benchmark_v2.csv"
SAMPLE_SEQUENCES_PATH = ARTIFACT_DIR / "sample_sequences_v2.json"


def get_db_path() -> Path:
    env_path = os.environ.get("AUTOGUARD_DB_PATH")
    if env_path:
        return Path(env_path)
    return PROJECT_ROOT / "data" / "autoguard_v2.db"


API_VERSION = "2.0.0"
APP_TITLE = "AutoGuard AI — Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting"

