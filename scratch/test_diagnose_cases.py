import sys
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, '.')
sys.path.insert(0, 'src')
from backend.services.sensor_diagnostics import SENSOR_SPECS, compute_baselines_for_latest_row
from preprocessing.physics_residuals_v2 import BASE_SIGNALS, TARGET_SIGNALS, OP_CORE_COLS

pipe = joblib.load('models/fault_classification/autoguard_binary_classifier_v2.joblib')
rt = pipe.residual_transformer

df = pd.read_parquet('data/main_df_standardized.parquet')
healthy_seq = df[df['fault_type'] == 'Healthy'].iloc[5000:5025].copy()

cases = {
    'Test A (Healthy baseline)': healthy_seq.copy(),
    'Test B (MAF-only -2.30)': healthy_seq.copy(),
    'Test C (MAP-only -2.40)': healthy_seq.copy(),
    'Test D (Combined MAF -2.30, MAP -2.40)': healthy_seq.copy(),
}

cases['Test B (MAF-only -2.30)'].loc[cases['Test B (MAF-only -2.30)'].index[-1], 'MAF'] = -2.30
cases['Test C (MAP-only -2.40)'].loc[cases['Test C (MAP-only -2.40)'].index[-1], 'MAP'] = -2.40
cases['Test D (Combined MAF -2.30, MAP -2.40)'].loc[cases['Test D (Combined MAF -2.30, MAP -2.40)'].index[-1], 'MAF'] = -2.30
cases['Test D (Combined MAF -2.30, MAP -2.40)'].loc[cases['Test D (Combined MAF -2.30, MAP -2.40)'].index[-1], 'MAP'] = -2.40

PRIMARY_DRIVER_MAP = {
    "MAFLowDrift": ("MAF",),
    "MAPLowDrift": ("MAP",),
    "EGVClog": ("TempEGR", "TempCoEGR", "PrsEGR"),
}

def diagnose_signals_with_decoupling(df_case, condition="Faulty", predicted_fault_category="Healthy"):
    baselines = compute_baselines_for_latest_row(rt, df_case)
    latest_row = df_case.iloc[-1]
    
    engine_fault_prefix = next(
        (p for p in ("EGVClog", "MAFLowDrift", "MAPLowDrift") if predicted_fault_category.startswith(p)),
        None,
    )
    primary_targets = PRIMARY_DRIVER_MAP.get(engine_fault_prefix, ())
    
    # 1. First pass: find candidate primary abnormal signals
    primary_candidates = []
    for col in TARGET_SIGNALS:
        spec = SENSOR_SPECS[col]
        b = baselines[col]
        op_z = b['op_res_z']
        xs_z = b['xs_res_z']
        xs_p95 = float(spec.get('xs_p95', 2.0))
        xs_p99 = float(spec.get('xs_p99', 3.5))
        op_p99 = float(spec.get('op_p99', 3.5))
        
        is_primary_target = (condition == "Faulty" and col in primary_targets)
        
        if condition == "Healthy":
            is_candidate = (abs(xs_z) >= max(xs_p99, 4.0) and abs(op_z) >= max(op_p99, 2.5))
        else:
            is_candidate = (
                (abs(op_z) >= op_p99 and abs(xs_z) >= xs_p95)
                or (abs(xs_z) >= xs_p99 and abs(op_z) >= 2.5)
                or (is_primary_target and abs(xs_z) >= xs_p95 and abs(op_z) >= 1.5)
            )
        if is_candidate:
            primary_candidates.append(col)
    
    # 2. Build clean vector replacing primary candidate signals with their op_expected values
    clean_row = latest_row[BASE_SIGNALS].copy()
    for col in primary_candidates:
        clean_row[col] = baselines[col]['op_expected']
        
    col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}
    decoupled_residuals = {}
    for col in TARGET_SIGNALS:
        pred_idx = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
        clean_sub = clean_row.iloc[pred_idx].to_numpy(dtype=np.float64).reshape(1, -1)
        xs_in = rt.xs_scalers_[col].transform(clean_sub)
        xs_exp_decoupled = float(rt.xs_models_[col].predict(xs_in)[0])
        xs_std = float(rt.xs_res_std_[col])
        xs_z_decoupled = (baselines[col]['actual'] - xs_exp_decoupled) / xs_std
        decoupled_residuals[col] = {
            'xs_z_raw': baselines[col]['xs_res_z'],
            'xs_z_decoupled': xs_z_decoupled,
            'op_z': baselines[col]['op_res_z'],
        }
        
    # 3. Classify each sensor into: Primary Abnormal, Secondary Correlated, Watch, Normal
    results = {'primary_abnormal': [], 'secondary_correlated': [], 'watch': [], 'normal': []}
    for col in TARGET_SIGNALS:
        spec = SENSOR_SPECS[col]
        d = decoupled_residuals[col]
        raw_xs_z = d['xs_z_raw']
        dec_xs_z = d['xs_z_decoupled']
        op_z = d['op_z']
        xs_p95 = float(spec.get('xs_p95', 2.0))
        xs_p99 = float(spec.get('xs_p99', 3.5))
        op_p99 = float(spec.get('op_p99', 3.5))
        
        if col in primary_candidates:
            results['primary_abnormal'].append({
                'sensor': col,
                'op_z': round(op_z, 2),
                'xs_z': round(raw_xs_z, 2),
                'decoupled_z': round(dec_xs_z, 2),
                'role': 'primary_fault_driver'
            })
        elif primary_candidates and abs(raw_xs_z) >= xs_p95 and abs(dec_xs_z) < xs_p99 and abs(op_z) < op_p99:
            # High raw cross-sensor residual was mathematically coupled to primary candidates
            results['secondary_correlated'].append({
                'sensor': col,
                'op_z': round(op_z, 2),
                'xs_z': round(raw_xs_z, 2),
                'decoupled_z': round(dec_xs_z, 2),
                'role': 'secondary_correlated_deviation',
                'attributed_to': primary_candidates
            })
        elif abs(dec_xs_z) >= xs_p99 and abs(op_z) >= op_p99:
            # Genuine independent failure on peer sensor
            results['primary_abnormal'].append({
                'sensor': col,
                'op_z': round(op_z, 2),
                'xs_z': round(raw_xs_z, 2),
                'decoupled_z': round(dec_xs_z, 2),
                'role': 'primary_fault_driver'
            })
        elif abs(dec_xs_z) >= xs_p95 or abs(op_z) >= 2.0:
            results['watch'].append({
                'sensor': col,
                'op_z': round(op_z, 2),
                'xs_z': round(raw_xs_z, 2),
                'decoupled_z': round(dec_xs_z, 2),
                'role': 'watch'
            })
        else:
            results['normal'].append(col)
            
    return results

for name, df_case in cases.items():
    cond = "Healthy" if "Healthy" in name else "Faulty"
    flt = "Healthy"
    if "MAF" in name and "MAP" not in name:
        flt = "MAFLowDrift_80"
    elif "MAP" in name and "MAF" not in name:
        flt = "MAPLowDrift_90"
    elif "Combined" in name:
        flt = "Healthy"
    print(f"\n=================== {name} ===================")
    res = diagnose_signals_with_decoupling(df_case, condition=cond, predicted_fault_category=flt)
    print(f"Primary Abnormal ({len(res['primary_abnormal'])}): {[x['sensor'] for x in res['primary_abnormal']]}")
    print(f"Secondary Correlated ({len(res['secondary_correlated'])}): {[x['sensor'] for x in res['secondary_correlated']]}")
    print(f"Watch ({len(res['watch'])}): {[x['sensor'] for x in res['watch']]}")
    print(f"Normal ({len(res['normal'])}): {res['normal']}")
