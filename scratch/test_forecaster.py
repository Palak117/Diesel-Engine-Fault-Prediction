import sys
sys.path.insert(0, '.')
sys.path.insert(0, 'src')

import joblib, json
import pandas as pd
import numpy as np

forecaster = joblib.load('models/forecasting/sensor_forecaster_v2.joblib')
print("Forecaster loaded successfully.")
print("Scalers shape:", {h: forecaster.scalers[h].mean_.shape for h in forecaster.horizons})
print("Models coef shape:", {h: forecaster.models[h].coef_.shape for h in forecaster.horizons})

with open('artifacts/sample_sequences_v2.json', 'r') as f:
    sample_seq = json.load(f)

# Find first sequence with >= 10 rows
seq_key = list(sample_seq.keys())[0]
raw_seq = sample_seq[seq_key]
if isinstance(raw_seq, dict) and "sequence" in raw_seq:
    df = pd.DataFrame(raw_seq["sequence"])
elif isinstance(raw_seq, list):
    df = pd.DataFrame(raw_seq)
else:
    print("Keys in sample_seq:", sample_seq.keys())
    df = None

if df is not None:
    print(f"Loaded {seq_key} with shape {df.shape}")
    from preprocessing.feature_engineering_v2 import SIGNALS
    df_signals = df[[s for s in SIGNALS if s in df.columns]]
    print("Signals shape:", df_signals.shape)

    # Test 5 rows
    res_5 = forecaster.forecast_from_sequence(df_signals.iloc[:5])
    print("5 rows forecast step 1:", {k: round(res_5['forecasts'][0][k], 2) for k in list(SIGNALS)[:3]})

    # Test 10 rows without truncation
    from src.forecasting.forecaster_v2 import build_forecast_feature_matrix
    X_10, _ = build_forecast_feature_matrix(df_signals.iloc[:10])
    print("X_10 shape:", X_10.shape)
    xs_10 = forecaster.scalers[1].transform(X_10[[-1]])
    pred_10 = forecaster.models[1].predict(xs_10)[0]
    print("10 rows forecast step 1:", {k: round(float(pred_10[i]), 2) for i, k in enumerate(SIGNALS[:3])})
