import sqlite3

conn = sqlite3.connect('data/autoguard_v2.db')
conn.row_factory = sqlite3.Row

# Before excluding quarantined
old_res = conn.execute("SELECT AVG(health_residual_norm) FROM predictions WHERE engine_id = 'ENG-001'").fetchone()[0]
print("Old avg residual norm for ENG-001:", old_res)

# After excluding quarantined
new_res = conn.execute("""
    SELECT AVG(health_residual_norm) FROM predictions
    WHERE engine_id = 'ENG-001'
    AND (reading_id IS NULL OR reading_id NOT IN (SELECT id FROM sensor_readings WHERE is_quarantined = 1))
""").fetchone()[0]
print("New avg residual norm for ENG-001:", new_res)
