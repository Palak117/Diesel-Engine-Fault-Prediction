import sys
from pathlib import Path
sys.path.insert(0, '.')

from backend.database import DatabaseManager

db = DatabaseManager(Path('data/autoguard_v2.db'))

res = db.evaluate_and_record_forecast_verifications('ENG-001')
print(f"Evaluated {len(res)} forecasts.")

verifs = db.list_forecast_verifications('ENG-001')
for v in verifs:
    if v['forecast_id'] in (22, 23):
        print(f"Forecast {v['forecast_id']}: status={v['status']}, mean_mae={v['mean_mae']}, mean_rmse={v['mean_rmse']}")

analytics = db.get_analytics_summary(engine_id='ENG-001')
print("\nENG-001 Analytics:")
print("  total_valid_readings:", analytics['total_sensor_readings'])
print("  quarantined_readings:", analytics['quarantined_sensor_readings'])
print("  total_predictions:", analytics['total_predictions'])
print("  quarantined_predictions:", analytics['quarantined_predictions'])
print("  average_residual_norm:", analytics['average_residual_norm'])
