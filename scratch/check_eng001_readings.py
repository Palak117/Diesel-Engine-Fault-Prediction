import sqlite3
import json

conn = sqlite3.connect("data/autoguard_v2.db")
conn.row_factory = sqlite3.Row
rows = conn.execute("SELECT id, engine_id, source, input_mode, signals_json FROM sensor_readings WHERE engine_id = 'ENG-001' ORDER BY id DESC LIMIT 15").fetchall()
print(f"Total readings found: {len(rows)}")
for r in rows:
    sig = json.loads(r["signals_json"])
    print(f"ID {r['id']}: mode={r['input_mode']}, source={r['source']}, EngRPM={sig.get('EngRPM')}, TempEGR={sig.get('TempEGR')}")

