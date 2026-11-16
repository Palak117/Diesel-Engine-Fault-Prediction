import pandas as pd
import json
import urllib.request

df = pd.read_parquet('data/main_df_standardized.parquet')
row = df.loc[530100]

sigs = [
    "EngRPM", "EngTq", "InThrPos", "EGR_position_desired",
    "MAF", "MAP", "PrsEGR", "TempEGR", "TempCoEGR",
    "HPCInPrs", "HPCOutTemp", "CACOutTemp", "InTemp",
    "ExTemp", "LPTOutTemp", "O2concEx", "NOxconcEx"
]

calib = {
    'EngRPM': (2000.0, 650.0), 'EngTq': (180.0, 95.0), 'InThrPos': (85.0, 15.0),
    'EGR_position_desired': (0.0, 1.0), 'MAF': (48.0, 26.0), 'MAP': (165.0, 42.0),
    'PrsEGR': (175.0, 45.0), 'TempEGR': (280.0, 85.0), 'TempCoEGR': (95.0, 30.0),
    'HPCInPrs': (98.0, 2.5), 'HPCOutTemp': (110.0, 35.0), 'CACOutTemp': (42.0, 12.0),
    'InTemp': (45.0, 14.0), 'ExTemp': (420.0, 110.0), 'LPTOutTemp': (300.0, 80.0),
    'O2concEx': (8.5, 3.2), 'NOxconcEx': (320.0, 140.0)
}

z_vals = {s: round(float(row[s]), 4) for s in sigs}
p_vals = {}
for s, z in z_vals.items():
    if s == 'EGR_position_desired':
        p_vals[s] = round(float(z), 2)
    else:
        mu, sigma = calib[s]
        p_vals[s] = round(z * sigma + mu, 1 if s not in ['InThrPos', 'O2concEx', 'HPCInPrs'] else 2)

print('=== Z-SCORE FAULTY (Row 530100) ===')
print(json.dumps(z_vals, indent=2))
print('\n=== PHYSICAL FAULTY (Row 530100) ===')
print(json.dumps(p_vals, indent=2))

res_z = json.loads(urllib.request.urlopen(urllib.request.Request(
    'http://127.0.0.1:8000/api/v1/predict',
    data=json.dumps({'engine_id': 'ENG-TEST', 'input_mode': 'standardized_zscore', 'reading': z_vals, 'use_history_context': False}).encode('utf-8'),
    headers={'Content-Type': 'application/json'}
)).read())

res_p = json.loads(urllib.request.urlopen(urllib.request.Request(
    'http://127.0.0.1:8000/api/v1/predict',
    data=json.dumps({'engine_id': 'ENG-TEST', 'input_mode': 'physical_measurement', 'reading': p_vals, 'use_history_context': False}).encode('utf-8'),
    headers={'Content-Type': 'application/json'}
)).read())

print('\nZ-Result: Cond=' + res_z['condition'] + ', Prob=' + str(res_z['fault_probability']) + ', Cat=' + res_z['predicted_fault_category'] + ', Abn=' + str([s['sensor_name'] for s in res_z['sensor_diagnostics']['abnormal_sensors']]))
print('P-Result: Cond=' + res_p['condition'] + ', Prob=' + str(res_p['fault_probability']) + ', Cat=' + res_p['predicted_fault_category'] + ', Abn=' + str([s['sensor_name'] for s in res_p['sensor_diagnostics']['abnormal_sensors']]))

