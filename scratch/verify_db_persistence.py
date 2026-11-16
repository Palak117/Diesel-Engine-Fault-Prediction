import sqlite3
import json

conn = sqlite3.connect('data/autoguard_v2.db')
c = conn.cursor()

print("==================================================")
print("AUTOGUARD AI V2 - DATABASE PERSISTENCE AUDIT")
print("==================================================")

# 1. Registered Engines
engines = c.execute("SELECT engine_id, name, manufacturer, engine_model, location, created_at FROM engines WHERE engine_id LIKE '%VERIFY%' ORDER BY created_at DESC LIMIT 5").fetchall()
print("\n--- Registered Verification Engines ---")
for e in engines:
    print(f"ID: {e[0]} | Name: {e[1]} | Model: {e[3]} | Created: {e[5]}")

# 2. Sensor Readings for ENG-VERIFY-101
readings = c.execute("SELECT id, engine_id, input_mode, recorded_at, signals_json FROM sensor_readings WHERE engine_id LIKE '%VERIFY%' ORDER BY id DESC LIMIT 5").fetchall()
print(f"\n--- Recent Sensor Readings for Verification Engines ({len(readings)} shown) ---")
for r in readings:
    sample_signals = list(json.loads(r[4]).keys())[:4]
    print(f"Reading #{r[0]} | Engine: {r[1]} | Mode: {r[2]} | Time: {r[3]} | Signals: {sample_signals}...")

total_101 = c.execute("SELECT count(*) FROM sensor_readings WHERE engine_id='ENG-VERIFY-101'").fetchone()[0]
print(f"Total Stored Readings for ENG-VERIFY-101: {total_101}")

# 3. Predictions
preds = c.execute("SELECT id, engine_id, condition, fault_probability, predicted_fault_category, priority, created_at FROM predictions WHERE engine_id LIKE '%VERIFY%' ORDER BY id DESC LIMIT 5").fetchall()
print(f"\n--- Recent Diagnostic Predictions ({len(preds)} shown) ---")
for p in preds:
    print(f"Pred #{p[0]} | Engine: {p[1]} | Cond: {p[2]} | FaultProb: {p[3]:.3f} | Class: {p[4]} | Prio: {p[5]} | Time: {p[6]}")

# 4. Maintenance Work Orders
maint = c.execute("SELECT id, engine_id, prediction_id, status, priority, fault_category, technician_notes, created_at, updated_at FROM maintenance_records WHERE engine_id LIKE '%VERIFY%' ORDER BY id DESC LIMIT 5").fetchall()
print(f"\n--- Recent Maintenance Work Orders ({len(maint)} shown) ---")
for m in maint:
    print(f"WO #{m[0]} | Engine: {m[1]} | Status: {m[3]} | Priority: {m[4]} | Fault: {m[5]} | Notes: '{m[6]}' | Updated: {m[8]}")

# 5. Forecasts & Verifications
fcs = c.execute("SELECT id, engine_id, horizons_json, history_rows_used, created_at FROM forecasts WHERE engine_id LIKE '%VERIFY%' ORDER BY id DESC LIMIT 3").fetchall()
print(f"\n--- Recent Forecast Records ({len(fcs)} shown) ---")
for f in fcs:
    print(f"Forecast #{f[0]} | Engine: {f[1]} | Horizons: {f[2]} | History Rows: {f[3]} | Time: {f[4]}")

verifs = c.execute("SELECT id, engine_id, forecast_id, mean_mae, mean_rmse, status, created_at FROM forecast_verifications WHERE engine_id LIKE '%VERIFY%' ORDER BY id DESC LIMIT 3").fetchall()
print(f"\n--- Recent Forecast Verifications ({len(verifs)} shown) ---")
for v in verifs:
    print(f"Verif #{v[0]} | Engine: {v[1]} | Forecast #{v[2]} | MAE: {v[3]} | RMSE: {v[4]} | Status: {v[5]} | Time: {v[6]}")
