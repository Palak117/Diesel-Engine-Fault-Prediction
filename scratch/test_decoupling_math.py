import sys
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, '.')
sys.path.insert(0, 'src')
from preprocessing.physics_residuals_v2 import BASE_SIGNALS, TARGET_SIGNALS, OP_CORE_COLS

pipe = joblib.load('models/fault_classification/autoguard_binary_classifier_v2.joblib')
rt = pipe.residual_transformer

samples = json.loads(Path('artifacts/sample_sequences_v2.json').read_text(encoding='utf-8'))
healthy_steps = samples['Healthy']['steps']
df_two = pd.DataFrame(healthy_steps)
df_two.loc[df_two.index[-1], 'MAF'] = -2.30
df_two.loc[df_two.index[-1], 'MAP'] = -2.40

from backend.services.sensor_diagnostics import compute_baselines_for_latest_row
baselines = compute_baselines_for_latest_row(rt, df_two)

# Identify which sensors are truly abnormal at the operating point (|op_z| >= 2.5 or 3.0)
op_abnormal = {col: baselines[col] for col in TARGET_SIGNALS if abs(baselines[col]['op_res_z']) >= 2.5}
print("Sensors with |op_z| >= 2.5:")
for col, b in op_abnormal.items():
    print(f"  {col}: op_z={b['op_res_z']:+.2f}, actual={b['actual']:.2f}, op_exp={b['op_expected']:.2f}")

# Now build a clean vector where op_abnormal sensors are replaced with their op_expected values
clean_row = df_two[BASE_SIGNALS].iloc[-1].copy()
for col in op_abnormal:
    clean_row[col] = baselines[col]['op_expected']

col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}
print("\nDecoupled Cross-Sensor Residuals (with op-abnormal peers replaced by their expected operating values):")
for col in TARGET_SIGNALS:
    pred_idx = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
    xs_in = rt.xs_scalers_[col].transform(clean_row[pred_idx].to_numpy().reshape(1, -1))
    xs_exp_decoupled = float(rt.xs_models_[col].predict(xs_in)[0])
    xs_std = float(rt.xs_res_std_[col])
    xs_z_decoupled = (baselines[col]['actual'] - xs_exp_decoupled) / xs_std
    raw_xs_z = baselines[col]['xs_res_z']
    print(f"  {col:20s}: raw_xs_z={raw_xs_z:+.2f}  ==>  decoupled_xs_z={xs_z_decoupled:+.2f}  (op_z={baselines[col]['op_res_z']:+.2f})")

