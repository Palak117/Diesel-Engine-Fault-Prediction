import sys
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, '.')
sys.path.insert(0, 'src')
from backend.services.model_service import ModelService
from preprocessing.feature_engineering_v2 import SIGNALS

ms = ModelService()
ms.load()

# Test cases
samples = json.loads(Path('artifacts/sample_sequences_v2.json').read_text(encoding='utf-8'))
healthy_steps = samples['Healthy']['steps']

context = [dict(s) for s in healthy_steps[:-1]]
latest_healthy = dict(healthy_steps[-1])

latest_maf = dict(latest_healthy)
latest_maf['MAF'] = -2.30

latest_map = dict(latest_healthy)
latest_map['MAP'] = -2.40

latest_both = dict(latest_healthy)
latest_both['MAF'] = -2.30
latest_both['MAP'] = -2.40

cases = {
    'Test A (Healthy baseline)': (context, latest_healthy),
    'Test B (MAF-only -2.30)': (context, latest_maf),
    'Test C (MAP-only -2.40)': (context, latest_map),
    'Test D (Combined MAF -2.30, MAP -2.40)': (context, latest_both),
}

for name, (ctx, lat) in cases.items():
    print(f"\n=================== {name} ===================")
    pred_res = ms.predict_with_context(ctx, lat)
    print(f"Condition: {pred_res['condition']}")
    print(f"Binary Fault Prob: {pred_res['fault_probability']:.3f}")
    print(f"Multiclass Category: {pred_res['predicted_fault_category']} (conf: {pred_res['multiclass_confidence']:.3f})")
    
    diag = pred_res['sensor_diagnostics']
    abn = [s['sensor_name'] for s in diag.get('abnormal_sensors', [])]
    sec = [s['sensor_name'] for s in diag.get('secondary_correlated_sensors', [])]
    watch = [s['sensor_name'] for s in diag.get('elevated_watch_sensors', [])]
    norm = diag.get('normal_sensors', [])
    print(f"Primary Abnormal count: {len(abn)} -> {abn}")
    print(f"Secondary Correlated count: {len(sec)} -> {sec}")
    print(f"Watch count: {len(watch)} -> {watch}")
    print(f"Normal count: {len(norm)}")
    for a in diag['abnormal_sensors']:
        print(f"   Abnormal: {a['sensor_name']:12s} role={a['role_in_diagnosis']:24s} prio={a['maintenance_priority']:8s}")
    
    print("\nSubsystem Health:")
    for sub in pred_res['component_health']:
        print(f"   {sub['name']:32s}: status={sub['status']:35s} score={sub['health_score']:.1f}%")

    print(f"\nMaintenance Suspected Fault: {pred_res['maintenance']['suspected_fault']}")
    print(f"Maintenance Priority: {pred_res['maintenance']['priority']}")
    print(f"Maintenance Inspection: {pred_res['maintenance']['what_to_inspect'][:100]}...")
