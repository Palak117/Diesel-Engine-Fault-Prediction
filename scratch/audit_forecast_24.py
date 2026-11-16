import sqlite3
import json

conn = sqlite3.connect("data/autoguard_v2.db")
conn.row_factory = sqlite3.Row

# 1. Forecast #24
fc = conn.execute("SELECT * FROM forecasts WHERE id = 24").fetchone()
if fc:
    print("=== FORECAST #24 ===")
    for k in fc.keys():
        val = fc[k]
        if "json" in k:
            try:
                parsed = json.loads(val)
                print(f"{k}: {json.dumps(parsed, indent=2)}")
            except:
                print(f"{k}: {val}")
        else:
            print(f"{k}: {val}")
else:
    print("Forecast #24 not found!")

# 2. Reading IDs 531 to 540
print("\n=== READINGS 531 to 540 ===")
readings = conn.execute("SELECT id, engine_id, recorded_at, source, input_mode, signals_json FROM sensor_readings WHERE id BETWEEN 531 AND 540 ORDER BY id ASC").fetchall()
for r in readings:
    sig = json.loads(r["signals_json"])
    print(f"ID {r['id']}: engine={r['engine_id']}, ts={r['recorded_at']}, src={r['source']}, mode={r['input_mode']}, EngRPM={sig.get('EngRPM')}, MAF={sig.get('MAF')}, MAP={sig.get('MAP')}")

# 3. Why is ID 533 absent or what is ID 533?
r533 = conn.execute("SELECT * FROM sensor_readings WHERE id = 533").fetchone()
print(f"\n=== READING 533 DETAILS ===")
if r533:
    for k in r533.keys():
        print(f"{k}: {r533[k]}")
else:
    print("Reading 533 does not exist in sensor_readings table!")

