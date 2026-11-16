import sys
import json
import time
from pathlib import Path
sys.path.insert(0, str(Path("src")))

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from forecasting.forecaster_v2 import SensorForecasterV2, SIGNALS, SUPPORTED_HORIZONS

print("================================================================================")
print("EVALUATING 5-READING VS 10-READING FORECAST ACCURACY ON UNTOUCHED TEST SET")
print("================================================================================")

forecaster: SensorForecasterV2 = joblib.load("models/forecasting/sensor_forecaster_v2.joblib")

# Load test split
df = pd.read_parquet("data/processed/engine_features_v2.parquet")
test_df = df[df["split"] == "test"].copy()
print(f"Total test rows: {len(test_df)}")

# Group by recording_id so we only extract contiguous sequences inside each recording
g = test_df.groupby("recording_id")

# Sample windows: take sequences where we have at least 10 historical steps + 10 future steps (20 steps total)
# We evaluate on a comprehensive sample across all 33 test recordings (e.g., stride of 25 steps to get thousands of diverse test points)
sequences_5 = []
sequences_10 = []
actuals = {h: [] for h in SUPPORTED_HORIZONS}

max_stride = 25  # evaluates ~12,000 distinct test windows across all drive cycles and fault types
print(f"Sampling evaluation windows across {len(g)} test recordings (stride = {max_stride})...")

for rid, rec in g:
    rec_sigs = rec[SIGNALS].reset_index(drop=True)
    n = len(rec_sigs)
    # We need at least 10 history steps + 10 future steps = 20 steps
    # At index i (where i >= 9 and i + 10 < n):
    # 5-reading window: rec_sigs.iloc[i-4 : i+1]  (5 steps: t-4 .. t)
    # 10-reading window: rec_sigs.iloc[i-9 : i+1] (10 steps: t-9 .. t)
    for i in range(9, n - 10, max_stride):
        s5 = rec_sigs.iloc[i-4 : i+1].copy()
        s10 = rec_sigs.iloc[i-9 : i+1].copy()
        sequences_5.append(s5)
        sequences_10.append(s10)
        for h in SUPPORTED_HORIZONS:
            actuals[h].append(rec_sigs.iloc[i + h].to_numpy(dtype=np.float32))

n_samples = len(sequences_5)
print(f"Collected {n_samples} evaluation test windows across all test drive cycles and fault classes.")

# Now evaluate both configurations
preds_5 = {h: [] for h in SUPPORTED_HORIZONS}
preds_10 = {h: [] for h in SUPPORTED_HORIZONS}

t0 = time.time()
print("Running 5-reading forecaster inference...")
for idx, s5 in enumerate(sequences_5):
    res = forecaster.forecast_from_sequence(s5)
    for f in res["forecasts"]:
        h = f["horizon_step"]
        arr = np.array([f[sig] for sig in SIGNALS], dtype=np.float32)
        preds_5[h].append(arr)
    if (idx + 1) % 2000 == 0:
        print(f"  Processed {idx + 1}/{n_samples} 5-reading windows...")

print(f"5-reading inference completed in {time.time() - t0:.2f}s")

t0 = time.time()
print("Running 10-reading forecaster inference...")
for idx, s10 in enumerate(sequences_10):
    res = forecaster.forecast_from_sequence(s10)
    for f in res["forecasts"]:
        h = f["horizon_step"]
        arr = np.array([f[sig] for sig in SIGNALS], dtype=np.float32)
        preds_10[h].append(arr)
    if (idx + 1) % 2000 == 0:
        print(f"  Processed {idx + 1}/{n_samples} 10-reading windows...")

print(f"10-reading inference completed in {time.time() - t0:.2f}s")

# Convert to numpy arrays
for h in SUPPORTED_HORIZONS:
    actuals[h] = np.array(actuals[h], dtype=np.float32)
    preds_5[h] = np.array(preds_5[h], dtype=np.float32)
    preds_10[h] = np.array(preds_10[h], dtype=np.float32)

# Compute metrics per horizon and per sensor
comparison_report = {}

for h in SUPPORTED_HORIZONS:
    y_true = actuals[h]
    y_p5 = preds_5[h]
    y_p10 = preds_10[h]
    
    per_sensor = {}
    r2_5_list, r2_10_list = [], []
    mae_5_list, mae_10_list = [], []
    
    for j, sig in enumerate(SIGNALS):
        r2_5 = float(r2_score(y_true[:, j], y_p5[:, j]))
        r2_10 = float(r2_score(y_true[:, j], y_p10[:, j]))
        mae_5 = float(mean_absolute_error(y_true[:, j], y_p5[:, j]))
        mae_10 = float(mean_absolute_error(y_true[:, j], y_p10[:, j]))
        
        r2_5_list.append(r2_5)
        r2_10_list.append(r2_10)
        mae_5_list.append(mae_5)
        mae_10_list.append(mae_10)
        
        per_sensor[sig] = {
            "r2_5_steps": round(r2_5, 4),
            "r2_10_steps": round(r2_10, 4),
            "r2_delta": round(r2_5 - r2_10, 4),
            "mae_5_steps": round(mae_5, 4),
            "mae_10_steps": round(mae_10, 4),
            "mae_delta": round(mae_5 - mae_10, 4),
        }
    
    comparison_report[h] = {
        "horizon": h,
        "mean_r2_5_steps": round(float(np.mean(r2_5_list)), 4),
        "mean_r2_10_steps": round(float(np.mean(r2_10_list)), 4),
        "mean_r2_delta": round(float(np.mean(r2_5_list) - np.mean(r2_10_list)), 4),
        "mean_mae_5_steps": round(float(np.mean(mae_5_list)), 4),
        "mean_mae_10_steps": round(float(np.mean(mae_10_list)), 4),
        "mean_mae_delta": round(float(np.mean(mae_5_list) - np.mean(mae_10_list)), 4),
        "per_sensor": per_sensor,
    }

print("\n" + "=" * 80)
print("SUMMARY COMPARISON: 5-READING VS 10-READING FORECASTING")
print("=" * 80)
print(f"{'Horizon':<10} | {'5-Step R2':<12} | {'10-Step R2':<12} | {'R2 Delta':<10} | {'5-Step MAE':<12} | {'10-Step MAE':<12} | {'MAE Delta':<10}")
print("-" * 80)
for h in SUPPORTED_HORIZONS:
    c = comparison_report[h]
    print(f"+{h:<9} | {c['mean_r2_5_steps']:<12.4f} | {c['mean_r2_10_steps']:<12.4f} | {c['mean_r2_delta']:<+10.4f} | {c['mean_mae_5_steps']:<12.4f} | {c['mean_mae_10_steps']:<12.4f} | {c['mean_mae_delta']:<+10.4f}")

# Save detailed report
with open("artifacts/forecasting_5_vs_10_comparison.json", "w", encoding="utf-8") as f:
    json.dump(comparison_report, f, indent=2)

print("\nSaved detailed comparison to artifacts/forecasting_5_vs_10_comparison.json")

