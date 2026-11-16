import sqlite3, json

conn = sqlite3.connect('data/autoguard_v2.db')
conn.row_factory = sqlite3.Row

print("Forecasts 22 & 23:")
for fc in conn.execute("SELECT id, engine_id, reading_ids_json FROM forecasts WHERE id IN (22, 23)").fetchall():
    print("  fc id:", fc["id"], "engine:", fc["engine_id"], "reading_ids:", fc["reading_ids_json"])

print("\nForecast Verifications for forecast_id IN (22, 23):")
for fv in conn.execute("SELECT * FROM forecast_verifications WHERE forecast_id IN (22, 23)").fetchall():
    print("  fv id:", fv["id"], "fc_id:", fv["forecast_id"], "status:", fv["status"], "mean_mae:", fv["mean_mae"], "mean_rmse:", fv["mean_rmse"])
