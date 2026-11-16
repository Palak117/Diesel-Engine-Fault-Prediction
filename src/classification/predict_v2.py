"""AutoGuard AI V2 - Standalone Inference CLI for New Engine Sensor Readings.

Loads the saved v2 binary and multiclass pipelines (with causal feature
generation, Healthy-only PhysicsResidualTransformer, StandardScaler, and
trained MLP classifiers) and outputs structured predictive-maintenance
diagnostics.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BIN_MODEL_PATH = PROJECT_ROOT / "models" / "fault_classification" / "autoguard_binary_classifier_v2.joblib"
MC_MODEL_PATH = PROJECT_ROOT / "models" / "fault_classification" / "autoguard_best_classifier_v2.joblib"
SAMPLE_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "engine_data_prepared_v2.parquet"


def predict_dataframe(df_input: pd.DataFrame) -> list[dict]:
    """Run both Binary V2 screening and Multiclass V2 fault diagnosis."""
    bin_pipe = joblib.load(BIN_MODEL_PATH)
    mc_pipe = joblib.load(MC_MODEL_PATH)

    bin_out = bin_pipe.predict_with_details(df_input)
    mc_out = mc_pipe.predict_with_details(df_input)

    results = []
    for i, (b, m) in enumerate(zip(bin_out, mc_out)):
        results.append({
            "row_index": i,
            "binary_condition": b["condition"],
            "binary_fault_probability": b["fault_probability"],
            "binary_confidence": b["confidence"],
            "multiclass_fault_type": m["predicted_label"],
            "multiclass_confidence": m["confidence"],
            "top_sensor_residuals_z": m["top_sensor_residuals_z"],
            "maintenance_recommendation": m["maintenance_recommendation"],
            "range_warnings": b["range_warnings"],
        })
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="AutoGuard AI V2 Inference CLI")
    parser.add_argument("--input", type=Path, help="Path to CSV or Parquet file containing 17/18 engine signals.")
    parser.add_argument("--output", type=Path, help="Optional path to save JSON predictions.")
    parser.add_argument("--demo", action="store_true", help="Run inference demo on sample untouched test sequences.")
    args = parser.parse_args()

    if args.demo:
        from preprocessing.feature_engineering_v2 import SIGNALS

        df_prep = pd.read_parquet(SAMPLE_DATA_PATH)
        test_df = df_prep[df_prep["split"] == "test"]
        h_seq = test_df[test_df["fault_type"] == "Healthy"][SIGNALS].iloc[:15]
        f_seq = test_df[test_df["fault_type"] == "MAPLowDrift_70"][SIGNALS].iloc[:15]

        print("=== Demo 1: Healthy sequence (last step) ===")
        print(json.dumps(predict_dataframe(h_seq)[-1], indent=2))
        print("\n=== Demo 2: MAPLowDrift_70 sequence (last step) ===")
        print(json.dumps(predict_dataframe(f_seq)[-1], indent=2))
        return

    if args.input is None:
        parser.error("Provide --input <file.csv|file.parquet> or use --demo.")

    if args.input.suffix.lower() == ".parquet":
        df_in = pd.read_parquet(args.input)
    else:
        df_in = pd.read_csv(args.input)

    results = predict_dataframe(df_in)
    if args.output is not None:
        args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"Saved {len(results)} predictions to {args.output}")
    else:
        print(json.dumps(results[:5], indent=2))
        if len(results) > 5:
            print(f"... ({len(results)} total rows predicted; pass --output to save all)")


if __name__ == "__main__":
    main()

