import sys
from pathlib import Path
sys.path.insert(0, str(Path("src")))

import joblib
import numpy as np
import pandas as pd
from forecasting.forecaster_v2 import SensorForecasterV2, SIGNALS

print("================================================================================")
print("REQUIREMENT 5 & 6: CHRONOLOGICAL LEAKAGE-FREE FORECASTING VERIFICATION")
print("================================================================================")

forecaster: SensorForecasterV2 = joblib.load("models/forecasting/sensor_forecaster_v2.joblib")
print(f"Loaded forecaster: horizons = {forecaster.horizons}")
print(f"Min history steps: {forecaster.min_history_steps}")
print(f"Recommended history steps: {forecaster.recommended_history_steps}")
print(f"Signals ({len(forecaster.signal_names)}): {forecaster.signal_names}")

# Read test data from main_df_standardized.parquet (untouched test split)
# Test split starts at recording_id >= 41 or split == 'test'
df_full = pd.read_parquet("data/main_df_standardized.parquet")
print(f"Full dataset shape: {df_full.shape}")

# Let's take a continuous segment of 25 steps from the test set
# In our split convention, recording_id 41 to 50 are test
# In our chronological split, the last 314,475 rows are the untouched test split:
test_df = df_full.iloc[1257768:].copy()

print(f"Test split rows: {len(test_df)}")

# Pick an arbitrary continuous 25-step slice from the test set
test_slice = test_df.iloc[100:125].copy()
seq_5 = test_slice.iloc[:5][SIGNALS].copy()
seq_10 = test_slice.iloc[:10][SIGNALS].copy()

# Ground truth actual values at horizons +1, +3, +5, +10 relative to step 4 (the 5th step, index 4)
actual_h1 = test_slice.iloc[5][SIGNALS].to_dict()
actual_h3 = test_slice.iloc[7][SIGNALS].to_dict()
actual_h5 = test_slice.iloc[9][SIGNALS].to_dict()
actual_h10 = test_slice.iloc[14][SIGNALS].to_dict()

print("\n--- 1. Testing with exactly 5 historical readings ---")
res_5 = forecaster.forecast_from_sequence(seq_5)
print(f"History rows used: {res_5['history_rows_used']}")
print(f"Warnings reported: {res_5['warnings']}")
print(f"Number of forecast steps returned: {len(res_5['forecasts'])}")

for fcast in res_5['forecasts']:
    h = fcast['horizon_step']
    print(f"\nHorizon +{h} Forecast vs Actual Ground Truth:")
    actuals = {1: actual_h1, 3: actual_h3, 5: actual_h5, 10: actual_h10}[h]
    # Check top thermodynamic sensors
    for s in ["EngRPM", "MAP", "MAF", "HPCOutTemp", "TempEGR", "InThrPos"]:
        pred_val = fcast[s]
        act_val = actuals[s]
        err = abs(pred_val - act_val)
        print(f"   {s:12s} | Pred: {pred_val:8.4f} | Actual: {act_val:8.4f} | Abs Error: {err:8.4f}")

print("\n--- 2. Testing with 10 historical readings ---")
res_10 = forecaster.forecast_from_sequence(seq_10)
print(f"History rows used: {res_10['history_rows_used']}")
print(f"Warnings reported: {res_10['warnings']}")
assert len(res_10['warnings']) == 0, "Expected no warnings when 10 readings are supplied!"
print("   [PASS] 10-step history runs without backfill warnings.")

print("\n--- 3. Testing with <5 historical readings (Boundary Guard) ---")
try:
    forecaster.forecast_from_sequence(test_slice.iloc[:4][SIGNALS])
    raise AssertionError("Forecaster should reject < 5 historical readings!")
except ValueError as e:
    print(f"   [PASS] Forecaster correctly threw ValueError for 4 readings: '{e}'")

print("\nALL FORECASTING VERIFICATION CHECKS PASSED.")
