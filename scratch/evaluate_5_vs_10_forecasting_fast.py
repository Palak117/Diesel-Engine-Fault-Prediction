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
print("FAST CHRONOLOGICAL EVALUATION: 5-STEP VS 10-STEP FORECASTING")
print("================================================================================")

forecaster: SensorForecasterV2 = joblib.load("models/forecasting/sensor_forecaster_v2.joblib")

# Read prepared dataset directly (only needed columns)
cols = list(SIGNALS) + ["split", "recording_id"]
t0 = time.time()
df = pd.read_parquet("data/processed/engine_data_prepared_v2.parquet", columns=cols)
print(f"Loaded prepared dataset in {time.time() - t0:.2f}s: shape={df.shape}")

test_df = df[df["split"] == "test"].copy()
print(f"Test split rows: {len(test_df)}")

# Group by recording_id
g = test_df.groupby("recording_id")

# Sample 100 windows per test recording (33 recordings * 100 = ~3,300 diverse windows)
sequences_5 = []
sequences_10 = []
actuals = {h: [] for h in SUPPORTED_HORIZONS}

for rid, rec in g:
    rec_sigs = rec[SIGNALS].reset_index(drop=True)
    n = len(rec_sigs)
    if n < 30:
        continue
    # Sample up to 25 evaluation points per recording across all 33 recordings (~700 diverse windows)
    indices = np.linspace(10, n - 11, min(25, max(3, (n - 21) // 20)), dtype=int)
    for i in indices:
        s5 = rec_sigs.iloc[i-4 : i+1].copy()
        s10 = rec_sigs.iloc[i-9 : i+1].copy()
        sequences_5.append(s5)
        sequences_10.append(s10)
        for h in SUPPORTED_HORIZONS:
            actuals[h].append(rec_sigs.iloc[i + h].to_numpy(dtype=np.float32))

n_samples = len(sequences_5)
print(f"Sampled {n_samples} diverse evaluation windows across all 33 test recordings.", flush=True)

preds_5 = {h: [] for h in SUPPORTED_HORIZONS}
preds_10 = {h: [] for h in SUPPORTED_HORIZONS}

t1 = time.time()
print("Running 5-reading forecasts...")
for idx, s5 in enumerate(sequences_5):
    res = forecaster.forecast_from_sequence(s5)
    for f in res["forecasts"]:
        h = f["horizon_step"]
        arr = [f[sig] for sig in SIGNALS]
        preds_5[h].append(arr)
print(f"5-reading forecasts complete in {time.time() - t1:.2f}s")

t2 = time.time()
print("Running 10-reading forecasts...")
for idx, s10 in enumerate(sequences_10):
    res = forecaster.forecast_from_sequence(s10)
    for f in res["forecasts"]:
        h = f["horizon_step"]
        arr = [f[sig] for sig in SIGNALS]
        preds_10[h].append(arr)
print(f"10-reading forecasts complete in {time.time() - t2:.2f}s")

# Convert to numpy
for h in SUPPORTED_HORIZONS:
    actuals[h] = np.array(actuals[h], dtype=np.float32)
    preds_5[h] = np.array(preds_5[h], dtype=np.float32)
    preds_10[h] = np.array(preds_10[h], dtype=np.float32)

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
    
    comparison_report[int(h)] = {
        "horizon": int(h),
        "mean_r2_5_steps": round(float(np.mean(r2_5_list)), 4),
        "mean_r2_10_steps": round(float(np.mean(r2_10_list)), 4),
        "mean_r2_delta": round(float(np.mean(r2_5_list) - np.mean(r2_10_list)), 4),
        "mean_mae_5_steps": round(float(np.mean(mae_5_list)), 4),
        "mean_mae_10_steps": round(float(np.mean(mae_10_list)), 4),
        "mean_mae_delta": round(float(np.mean(mae_5_list) - np.mean(mae_10_list)), 4),
        "per_sensor": per_sensor,
    }

print("\n" + "=" * 80)
print(f"{'Horizon':<10} | {'5-Step R2':<12} | {'10-Step R2':<12} | {'R2 Delta':<10} | {'5-Step MAE':<12} | {'10-Step MAE':<12} | {'MAE Delta':<10}")
print("-" * 80)
for h in SUPPORTED_HORIZONS:
    c = comparison_report[int(h)]
    print(f"+{h:<9} | {c['mean_r2_5_steps']:<12.4f} | {c['mean_r2_10_steps']:<12.4f} | {c['mean_r2_delta']:<+10.4f} | {c['mean_mae_5_steps']:<12.4f} | {c['mean_mae_10_steps']:<12.4f} | {c['mean_mae_delta']:<+10.4f}")

with open("artifacts/forecasting_5_vs_10_comparison.json", "w", encoding="utf-8") as f:
    json.dump(comparison_report, f, indent=2)

print("\nSUCCESS: Comparison saved to artifacts/forecasting_5_vs_10_comparison.json")
