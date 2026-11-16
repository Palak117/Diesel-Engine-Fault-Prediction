import json
from pathlib import Path

data = json.load(open("artifacts/forecasting_5_vs_10_comparison.json", encoding="utf-8"))

print("=" * 80)
print("5-READING HISTORICAL FORECASTING BENCHMARK ACCURACY (UNTOUCHED TEST SPLIT)")
print("=" * 80)
print(f"{'Horizon':<10} | {'Mean R²':<12} | {'Mean MAE (z)':<14} | Reliability Assessment")
print("-" * 80)
for h in ["1", "3", "5", "10"]:
    r2 = data[h]["mean_r2_5_steps"]
    mae = data[h]["mean_mae_5_steps"]
    note = "High inertia (near-deterministic)" if int(h) <= 3 else "Moderate inertia" if int(h) == 5 else "Lower (exogenous throttle demand)"
    print(f"+{h:<9} | {r2:<12.4f} | {mae:<14.4f} | {note}")

print("\n" + "=" * 80)
print("PER-SIGNAL ACCURACY FOR 5-READING FORECASTING (+1, +3, +5, +10 HORIZONS)")
print("=" * 80)
print(f"{'Signal':<20} | {'+1 R²':<8} {'+1 MAE':<8} | {'+3 R²':<8} {'+3 MAE':<8} | {'+5 R²':<8} {'+5 MAE':<8} | {'+10 R²':<8} {'+10 MAE':<8}")
print("-" * 80)

signals = list(data["1"]["per_sensor"].keys())
for s in sorted(signals):
    r1 = data["1"]["per_sensor"][s]["r2_5_steps"]
    m1 = data["1"]["per_sensor"][s]["mae_5_steps"]
    r3 = data["3"]["per_sensor"][s]["r2_5_steps"]
    m3 = data["3"]["per_sensor"][s]["mae_5_steps"]
    r5 = data["5"]["per_sensor"][s]["r2_5_steps"]
    m5 = data["5"]["per_sensor"][s]["mae_5_steps"]
    r10 = data["10"]["per_sensor"][s]["r2_5_steps"]
    m10 = data["10"]["per_sensor"][s]["mae_5_steps"]
    print(f"{s:<20} | {r1:0.4f}   {m1:0.4f}   | {r3:0.4f}   {m3:0.4f}   | {r5:0.4f}   {m5:0.4f}   | {r10:0.4f}    {m10:0.4f}")

