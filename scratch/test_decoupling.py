import sys
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, '.')
sys.path.insert(0, 'src')
from backend.services.model_service import ModelService
from preprocessing.physics_residuals_v2 import BASE_SIGNALS, TARGET_SIGNALS, OP_CORE_COLS

pipe = joblib.load('models/fault_classification/autoguard_binary_classifier_v2.joblib')
rt = pipe.residual_transformer

samples = json.loads(Path('artifacts/sample_sequences_v2.json').read_text(encoding='utf-8'))
healthy_steps = samples['Healthy']['steps']
df_two = pd.DataFrame(healthy_steps)
df_two.loc[df_two.index[-1], 'MAF'] = -2.30
df_two.loc[df_two.index[-1], 'MAP'] = -2.40

# Inspect linear weights w_{i, j} in xs_models_
col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}
for target in ['HPCInPrs', 'InThrPos', 'O2concEx', 'PrsEGR', 'TempEGR', 'MAF', 'MAP']:
    reg = rt.xs_models_[target]
    scaler = rt.xs_scalers_[target]
    pred_signals = [c for c in BASE_SIGNALS if c != target]
    
    # The effective weight for each input signal: w_j / scale_j
    weights = reg.coef_ / scaler.scale_
    weight_dict = {pred_signals[k]: round(weights[k], 4) for k in range(len(pred_signals))}
    # Sort by absolute weight
    top_w = sorted(weight_dict.items(), key=lambda kv: abs(kv[1]), reverse=True)[:5]
    print(f"\nTarget {target:12s} Top weights in xs_model:")
    for sig, w in top_w:
        print(f"   {sig:15s}: coef = {w:+.4f}")

