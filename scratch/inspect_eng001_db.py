import sqlite3
import json

conn = sqlite3.connect('data/autoguard_v2.db')
c = conn.cursor()
rows = c.execute("SELECT id, recorded_at, signals_json FROM sensor_readings WHERE engine_id='ENG-001' ORDER BY id DESC LIMIT 15").fetchall()
print(f"Total readings for ENG-001: {len(rows)}")
for r in rows:
    sigs = json.loads(r[2])
    print(f"ID: {r[0]} | Time: {r[1]} | MAP: {sigs.get('MAP')} | MAF: {sigs.get('MAF')} | HPCInPrs: {sigs.get('HPCInPrs')}")

