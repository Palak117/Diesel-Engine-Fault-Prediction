"""AutoGuard AI V2 - Train & Evaluate Supervised Multi-Horizon Sensor Forecaster.

Uses strict recording+split grouped causal lags and rolling features:
- Tunes Ridge alpha strictly on chronological_inner validation inside split=='train'.
- Fits final scalers and Ridge models on split=='train' only.
- Evaluates once on the untouched chronological test set (split=='test').
- Exports verified untouched test-set sample sequences for API presets/demos.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from forecasting.forecaster_v2 import (
    SUPPORTED_HORIZONS,
    SensorForecasterV2,
    build_forecast_feature_matrix,
)
from preprocessing.feature_engineering_v2 import SIGNALS

ROOT = Path(__file__).resolve().parents[2]
FEATURES_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"
MODEL_DIR = ROOT / "models" / "forecasting"
ARTIFACT_DIR = ROOT / "artifacts"


def export_sample_sequences(df: pd.DataFrame) -> None:
    """Export genuine 25-step sequences from the untouched test split for frontend presets."""
    test_df = df[df["split"] == "test"]
    samples: dict[str, dict] = {}
    for cls_name in sorted(test_df["fault_type"].unique()):
        cls_df = test_df[test_df["fault_type"] == cls_name]
        # Take first recording in test for this class, steps 100..124 (steady active region)
        first_rid = int(cls_df["recording_id"].iloc[0])
        seg = cls_df[cls_df["recording_id"] == first_rid].reset_index(drop=True)
        start = min(100, max(0, len(seg) - 25))
        sl = seg.iloc[start : start + 25]
        rows = [
            {col: round(float(row[col]), 6) for col in SIGNALS}
            for _, row in sl.iterrows()
        ]
        samples[str(cls_name)] = {
            "fault_type": str(cls_name),
            "drive_cycle": str(sl["drive_cycle"].iloc[0]),
            "recording_id": first_rid,
            "source_split": "test",
            "steps": rows,
        }
    (ARTIFACT_DIR / "sample_sequences_v2.json").write_text(
        json.dumps(samples, indent=2), encoding="utf-8"
    )
    print(f"Exported {len(samples)} real test-set sample sequences to artifacts/sample_sequences_v2.json")


def main() -> None:
    print("=" * 72)
    print("AUTOGUARD AI V2 - SUPERVISED MULTI-HORIZON SENSOR FORECASTER TRAINING")
    print("=" * 72)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    df = pd.read_parquet(FEATURES_PATH)
    print(f"Loaded {FEATURES_PATH.name}: {df.shape} in {time.time() - t0:.2f}s")

    export_sample_sequences(df)

    X_all, valid_lags = build_forecast_feature_matrix(df, group_cols=("recording_id", "split"))
    g = df.groupby(["recording_id", "split"], sort=False)

    split_arr = df["split"].to_numpy()
    ranks = g.cumcount().to_numpy()
    seg_len = g["EngRPM"].transform("count").to_numpy()
    frac = ranks / np.maximum(seg_len, 1)

    tr_full_mask = (split_arr == "train") & valid_lags
    te_full_mask = (split_arr == "test") & valid_lags
    in_tr_mask = tr_full_mask & (frac < 0.75)
    in_va_mask = tr_full_mask & (frac >= 0.75)

    scalers: dict[int, StandardScaler] = {}
    models: dict[int, Ridge] = {}
    metrics_by_horizon: dict[int, dict] = {}

    for h in SUPPORTED_HORIZONS:
        th0 = time.time()
        Y = np.column_stack([g[col].shift(-h).to_numpy(dtype=np.float32) for col in SIGNALS])
        valid_y = np.isfinite(Y).all(axis=1)

        # Tune alpha strictly on inner chronological train -> val
        in_tr_idx = np.where(in_tr_mask & valid_y)[0]
        in_va_idx = np.where(in_va_mask & valid_y)[0]

        sc_inner = StandardScaler()
        X_in_tr = sc_inner.fit_transform(X_all[in_tr_idx])
        X_in_va = sc_inner.transform(X_all[in_va_idx])

        best_alpha = 100.0
        best_val_r2 = -np.inf
        for alpha in (10.0, 100.0, 500.0):
            reg = Ridge(alpha=alpha)
            reg.fit(X_in_tr, Y[in_tr_idx])
            val_pred = reg.predict(X_in_va)
            mean_r2 = float(np.mean([r2_score(Y[in_va_idx, j], val_pred[:, j]) for j in range(len(SIGNALS))]))
            if mean_r2 > best_val_r2:
                best_val_r2 = mean_r2
                best_alpha = alpha

        # Fit final scaler + Ridge on full split == 'train'
        tr_idx = np.where(tr_full_mask & valid_y)[0]
        te_idx = np.where(te_full_mask & valid_y)[0]

        sc_final = StandardScaler()
        X_tr = sc_final.fit_transform(X_all[tr_idx])
        X_te = sc_final.transform(X_all[te_idx])

        reg_final = Ridge(alpha=best_alpha)
        reg_final.fit(X_tr, Y[tr_idx])
        te_pred = reg_final.predict(X_te)

        per_sensor = {}
        r2_list, mae_list, rmse_list = [], [], []
        for j, sig in enumerate(SIGNALS):
            r2 = float(r2_score(Y[te_idx, j], te_pred[:, j]))
            mae = float(mean_absolute_error(Y[te_idx, j], te_pred[:, j]))
            rmse = float(np.sqrt(mean_squared_error(Y[te_idx, j], te_pred[:, j])))
            per_sensor[sig] = {"r2": round(r2, 4), "mae": round(mae, 4), "rmse": round(rmse, 4)}
            r2_list.append(r2)
            mae_list.append(mae)
            rmse_list.append(rmse)

        scalers[h] = sc_final
        models[h] = reg_final
        metrics_by_horizon[h] = {
            "horizon_steps": h,
            "selected_alpha": best_alpha,
            "inner_val_mean_r2": round(best_val_r2, 4),
            "test_mean_r2": round(float(np.mean(r2_list)), 4),
            "test_min_r2": round(float(np.min(r2_list)), 4),
            "test_mean_mae": round(float(np.mean(mae_list)), 4),
            "test_mean_rmse": round(float(np.mean(rmse_list)), 4),
            "train_rows": int(len(tr_idx)),
            "test_rows": int(len(te_idx)),
            "fit_time_sec": round(time.time() - th0, 2),
            "per_sensor": per_sensor,
        }
        print(
            f"Horizon +{h:2d} | alpha={best_alpha:5.1f} | inner_val_R2={best_val_r2:.4f} | "
            f"test_mean_R2={metrics_by_horizon[h]['test_mean_r2']:.4f} | "
            f"test_MAE={metrics_by_horizon[h]['test_mean_mae']:.4f} | {time.time() - th0:.2f}s"
        )

    forecaster = SensorForecasterV2(
        horizons=SUPPORTED_HORIZONS,
        signal_names=list(SIGNALS),
        scalers=scalers,
        models=models,
        metrics_by_horizon=metrics_by_horizon,
    )
    model_path = MODEL_DIR / "sensor_forecaster_v2.joblib"
    joblib.dump(forecaster, model_path)

    report = {
        "model": "Multi-Horizon Ridge Forecaster V2 (170 causal lag & rolling features)",
        "supported_horizons": list(SUPPORTED_HORIZONS),
        "min_history_steps": forecaster.min_history_steps,
        "recommended_history_steps": forecaster.recommended_history_steps,
        "limitations": [
            "Forecasting is reliable for short horizons (+1 to +10 steps) when >=10 consecutive historical readings are available.",
            "Horizons >10 steps are unsupported because future driver throttle/RPM demand is exogenous in driving cycles.",
            "Forecasting does not replace RUL estimation; dataset lacks run-to-failure continuous degradation trajectories.",
        ],
        "horizons": {str(k): v for k, v in metrics_by_horizon.items()},
    }
    (ARTIFACT_DIR / "sensor_forecasting_metrics_v2.json").write_text(
        json.dumps(report, indent=4), encoding="utf-8"
    )
    print(f"\nSaved forecaster to {model_path}")
    print(f"Saved metrics to {ARTIFACT_DIR / 'sensor_forecasting_metrics_v2.json'}")


if __name__ == "__main__":
    main()

