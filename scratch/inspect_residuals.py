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
healthy_seq = pd.DataFrame(samples['Healthy']['steps'])
print('\nHealthy sample sequence length:', len(healthy_seq))

from backend.services.sensor_diagnostics import compute_baselines_for_latest_row
b_healthy = compute_baselines_for_latest_row(rt, healthy_seq)
print('\nHealthy sample residuals:')
for col in TARGET_SIGNALS:
    print(f'  {col:20s}: xs_z={b_healthy[col]["xs_res_z"]:+.2f}, op_z={b_healthy[col]["op_res_z"]:+.2f}')

two_fault = healthy_seq.copy()
two_fault.loc[two_fault.index[-1], 'MAF'] = -2.30
two_fault.loc[two_fault.index[-1], 'MAP'] = -2.40
b_two = compute_baselines_for_latest_row(rt, two_fault)
print('\nTwo-fault row residuals (MAF=-2.30, MAP=-2.40):')
for col in TARGET_SIGNALS:
    print(f'  {col:20s}: actual={two_fault[col].iloc[-1]:+.2f}, xs_exp={b_two[col]["xs_expected"]:+.2f}, xs_z={b_two[col]["xs_res_z"]:+.2f}, op_z={b_two[col]["op_res_z"]:+.2f}')
