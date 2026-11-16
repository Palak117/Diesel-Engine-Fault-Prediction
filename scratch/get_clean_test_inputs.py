import pandas as pd
import json
import urllib.request

df = pd.read_parquet('data/processed/engine_data_prepared_v2.parquet')
test_df = df[df['split'] == 'test']

# 1. Healthy (from Cycle_WLTC)
healthy_row = test_df[(test_df['fault_type'] == 'Healthy') & (test_df['drive_cycle'] == 'Cycle_WLTC')].iloc[500]

# 2. MAFLowDrift_80 (from Cycle_RDE_Eifel)
maf_row = test_df[(test_df['fault_type'] == 'MAFLowDrift_80') & (test_df['drive_cycle'] == 'Cycle_RDE_Eifel')].iloc[500]

# 3. MAPLowDrift_70 (from Cycle_RDE_Eifel2)
map_row = test_df[(test_df['fault_type'] == 'MAPLowDrift_70') & (test_df['drive_cycle'] == 'Cycle_RDE_Eifel2')].iloc[500]

# 4. EGVClog_20 (from Cycle_RDE_Eifel, actively open valve)
egr_cands = test_df[(test_df['fault_type'] == 'EGVClog_20') & (test_df['EGR_position_desired'] > 25.0)]
egr_row = egr_cands.iloc[200]

SIGNALS = [
    'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
    'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
    'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx'
]

samples = [
    ('Sample 1: Healthy Baseline', healthy_row),
    ('Sample 2: Air Intake MAF Drift (MAFLowDrift_80)', maf_row),
    ('Sample 3: Turbocharger MAP Drift (MAPLowDrift_70)', map_row),
    ('Sample 4: EGR Valve Clogging (EGVClog_20)', egr_row)
]

output_data = []

for title, row in samples:
    sig_dict = {col: round(float(row[col]), 6) for col in SIGNALS}
    req_data = {
        'engine_id': 'ENG-TEST',
        'input_mode': 'standardized_zscore',
        'reading': sig_dict,
        'use_history_context': False,
        'save_to_history': False
    }
    req = urllib.request.Request(
        'http://127.0.0.1:8000/api/v1/predict',
        data=json.dumps(req_data).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    res = json.loads(urllib.request.urlopen(req).read().decode())
    
    item = {
        'title': title,
        'drive_cycle': str(row.drive_cycle),
        'recording_id': int(row.recording_id),
        'split': str(row.split),
        'ground_truth': str(row.fault_type),
        'predicted_condition': res['condition'],
        'fault_probability': res['fault_probability'],
        'predicted_category': res['predicted_fault_category'],
        'multiclass_confidence': res['multiclass_confidence'],
        'health_residual_norm': res['health_residual_norm'],
        'priority': res['priority'],
        'signals': sig_dict
    }
    output_data.append(item)
    
    print('='*70)
    print(f"TITLE: {title}")
    print(f"Drive Cycle: {row.drive_cycle} | Recording ID: {row.recording_id} | Split: {row.split}")
    print(f"Ground Truth Label:   {row.fault_type}")
    print(f"Predicted Condition:  {res['condition']} (Fault Prob: {res['fault_probability']*100:.1f}%)")
    print(f"Predicted Category:   {res['predicted_fault_category']} (Conf: {res['multiclass_confidence']*100:.1f}%)")
    print(f"Health Residual Norm: {res['health_residual_norm']} | Priority: {res['priority']}")
    print("Signals JSON:")
    print(json.dumps(sig_dict))

with open('scratch/test_input_samples_verified.json', 'w') as f:
    json.dump(output_data, f, indent=2)

