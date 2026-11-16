import sqlite3
import json

conn = sqlite3.connect('data/autoguard_v2.db')
conn.row_factory = sqlite3.Row

print("=== CHECK PREDICTION #112 ===")
p112 = conn.execute("SELECT * FROM predictions WHERE id = 112").fetchone()
if p112:
    p = dict(p112)
    for k in ['id', 'engine_id', 'created_at', 'input_mode', 'condition', 'fault_probability', 'predicted_fault_category', 'priority', 'sensor_reading_id', 'temporal_context_rows']:
        print(f"{k}: {p.get(k)}")
    if p.get('class_probabilities_json'):
        probs = json.loads(p['class_probabilities_json'])
        print("top class probabilities:", sorted(probs.items(), key=lambda x: x[1], reverse=True)[:3])
else:
    print("Prediction #112 not found.")

print("\n=== ALL PREDICTIONS FOR engine-101 ===")
preds101 = conn.execute("SELECT id, reading_id, created_at, input_mode, condition, fault_probability, predicted_fault_category, temporal_context_rows FROM predictions WHERE engine_id = 'engine-101' ORDER BY id DESC").fetchall()
for pr in preds101:
    print(dict(pr))

print("\n=== LATEST PREDICTIONS ACROSS ALL ENGINES ===")
recent_preds = conn.execute("SELECT id, engine_id, created_at, condition, fault_probability, predicted_fault_category FROM predictions ORDER BY id DESC LIMIT 5").fetchall()
for rp in recent_preds:
    print(dict(rp))

print("\n=== WORK ORDERS #56 & #57 ===")
for wid in [56, 57]:
    w = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (wid,)).fetchone()
    if w:
        wd = dict(w)
        for k in ['id', 'engine_id', 'created_at', 'priority', 'suspected_fault', 'status', 'prediction_id', 'resolved_at']:
            print(f"WO #{wid} - {k}: {wd.get(k)}")
    else:
        print(f"Work Order #{wid} not found!")

print("\n=== ALL WORK ORDERS FOR engine-101 ===")
wos101 = conn.execute("SELECT id, engine_id, created_at, priority, suspected_fault, status, prediction_id FROM maintenance_records WHERE engine_id = 'engine-101' ORDER BY id DESC").fetchall()
for wo in wos101:
    print(dict(wo))
