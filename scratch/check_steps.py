import sys
sys.path.insert(0, '.')
sys.path.insert(0, 'src')

import joblib, json
import pandas as pd
import numpy as np

forecaster = joblib.load('models/forecasting/sensor_forecaster_v2.joblib')
with open('artifacts/sample_sequences_v2.json', 'r') as f:
    sample_seq = json.load(f)

steps = sample_seq['Healthy']['steps']
df_steps = pd.DataFrame(steps)
print("Steps shape:", df_steps.shape)

from preprocessing.feature_engineering_v2 import SIGNALS
df_signals = df_steps[[s for s in SIGNALS if s in df_steps.columns]]

# 5 rows
fc_5 = forecaster.forecast_from_sequence(df_signals.iloc[:5])
print("5-row forecast (horizon 1):", {k: round(fc_5['forecasts'][0][k], 2) for k in list(SIGNALS)[:3]})

# 10 rows using build_forecast_feature_matrix
from src.forecasting.forecaster_v2 import build_forecast_feature_matrix
X_10, _ = build_forecast_feature_matrix(df_signals.iloc[:10])
print("X_10 shape:", X_10.shape)
xs_10 = forecaster.scalers[1].transform(X_10[[-1]])
pred_10 = forecaster.models[1].predict(xs_10)[0]
print("10-row forecast (horizon 1):", {k: round(float(pred_10[i]), 2) for i, k in enumerate(SIGNALS[:3])})
