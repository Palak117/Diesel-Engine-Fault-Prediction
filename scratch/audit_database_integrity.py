import sqlite3
import json

conn = sqlite3.connect('data/autoguard_v2.db')
conn.row_factory = sqlite3.Row

print("=== 1. ENGINES TABLE ===")
engines = conn.execute("SELECT * FROM engines").fetchall()
for e in engines:
    ed = dict(e)
    print(f"Engine: {ed['engine_id']} | Name: {ed['name']} | Status: {ed['status']} | Model: {ed['engine_model']}")

print("\n=== 2. SENSOR READINGS AUDIT ===")
total_readings = conn.execute("SELECT count(*) as c FROM sensor_readings").fetchone()['c']
print(f"Total sensor readings: {total_readings}")
mode_counts = conn.execute("SELECT input_mode, count(*) as c FROM sensor_readings GROUP BY input_mode").fetchall()
for mc in mode_counts:
    print(f"  Mode '{mc['input_mode']}': {mc['c']}")
engine_readings = conn.execute("SELECT engine_id, input_mode, count(*) as c FROM sensor_readings GROUP BY engine_id, input_mode").fetchall()
for er in engine_readings:
    print(f"  Engine '{er['engine_id']}' [{er['input_mode']}]: {er['c']}")

print("\n=== 3. PREDICTIONS AUDIT ===")
total_preds = conn.execute("SELECT count(*) as c FROM predictions").fetchone()['c']
print(f"Total predictions: {total_preds}")
pred_modes = conn.execute("SELECT input_mode, count(*) as c FROM predictions GROUP BY input_mode").fetchall()
for pm in pred_modes:
    print(f"  Mode '{pm['input_mode']}': {pm['c']}")
pred_conditions = conn.execute("SELECT condition, count(*) as c FROM predictions GROUP BY condition").fetchall()
for pc in pred_conditions:
    print(f"  Condition '{pc['condition']}': {pc['c']}")
pred_categories = conn.execute("SELECT predicted_fault_category, count(*) as c FROM predictions GROUP BY predicted_fault_category").fetchall()
for pcat in pred_categories:
    print(f"  Category '{pcat['predicted_fault_category']}': {pcat['c']}")

print("\n=== 4. FORECASTS AUDIT ===")
total_fcs = conn.execute("SELECT count(*) as c FROM forecasts").fetchone()['c']
print(f"Total forecasts: {total_fcs}")
fc_engines = conn.execute("SELECT engine_id, count(*) as c FROM forecasts GROUP BY engine_id").fetchall()
for fce in fc_engines:
    print(f"  Engine '{fce['engine_id']}': {fce['c']}")

print("\n=== 5. FORECAST VERIFICATIONS AUDIT ===")
total_verifs = conn.execute("SELECT count(*) as c FROM forecast_verifications").fetchone()['c']
print(f"Total forecast verifications: {total_verifs}")
verif_statuses = conn.execute("SELECT status, count(*) as c FROM forecast_verifications GROUP BY status").fetchall()
for vs in verif_statuses:
    print(f"  Status '{vs['status']}': {vs['c']}")

print("\n=== 6. MAINTENANCE RECORDS AUDIT ===")
total_maint = conn.execute("SELECT count(*) as c FROM maintenance_records").fetchone()['c']
print(f"Total maintenance records: {total_maint}")
maint_statuses = conn.execute("SELECT status, count(*) as c FROM maintenance_records GROUP BY status").fetchall()
for ms in maint_statuses:
    print(f"  Status '{ms['status']}': {ms['c']}")
maint_verifs = conn.execute("SELECT verification_status, count(*) as c FROM maintenance_records WHERE verification_status IS NOT NULL GROUP BY verification_status").fetchall()
for mv in maint_verifs:
    print(f"  Verification Status '{mv['verification_status']}': {mv['c']}")
