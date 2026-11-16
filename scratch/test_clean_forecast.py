import requests
import json

BASE = "http://127.0.0.1:8000/api/v1"

presets = requests.get(f"{BASE}/sensors/presets").json()["presets"]
healthy_seq = presets["Healthy"]["steps"][:5]

res_z = requests.post(f"{BASE}/forecast", json={
    "engine_id": "ENG-CLEAN-DEMO",
    "input_mode": "standardized_zscore",
    "sequence": healthy_seq,
    "save_to_history": False
}).json()

print("STANDARDIZED Z-SCORE FORECAST (5 clean steps):")
print("  Warnings:", res_z.get("warnings"))
for fc in res_z.get("forecasts", []):
    print(f"  Horizon +{fc['horizon_step']}: EngRPM={fc['EngRPM']:.4f}, MAF={fc['MAF']:.4f}, MAP={fc['MAP']:.4f}")

# Physical forecast via API
res_p = requests.post(f"{BASE}/forecast", json={
    "engine_id": "ENG-CLEAN-DEMO",
    "input_mode": "physical_measurement",
    "sequence": [
        {
            "EngRPM": round(2000.0 + s["EngRPM"] * 650.0, 1),
            "EngTq": round(180.0 + s["EngTq"] * 95.0, 1),
            "InThrPos": round(85.0 + s["InThrPos"] * 15.0, 2),
            "EGR_position_desired": s["EGR_position_desired"],
            "MAF": round(48.0 + s["MAF"] * 26.0, 2),
            "MAP": round(165.0 + s["MAP"] * 42.0, 1),
            "PrsEGR": round(175.0 + s["PrsEGR"] * 45.0, 1),
            "TempEGR": round(280.0 + s["TempEGR"] * 85.0, 1),
            "TempCoEGR": round(95.0 + s["TempCoEGR"] * 30.0, 1),
            "HPCInPrs": round(98.0 + s["HPCInPrs"] * 2.5, 2),
            "HPCOutTemp": round(110.0 + s["HPCOutTemp"] * 35.0, 1),
            "CACOutTemp": round(42.0 + s["CACOutTemp"] * 12.0, 1),
            "InTemp": round(45.0 + s["InTemp"] * 14.0, 1),
            "ExTemp": round(420.0 + s["ExTemp"] * 110.0, 1),
            "LPTOutTemp": round(300.0 + s["LPTOutTemp"] * 80.0, 1),
            "O2concEx": round(8.5 + s["O2concEx"] * 3.2, 2),
            "NOxconcEx": round(320.0 + s["NOxconcEx"] * 140.0, 1),
        }
        for s in healthy_seq
    ],
    "save_to_history": False
}).json()

print("\nACTUAL PHYSICAL FORECAST (5 clean steps):")
print("  Warnings:", res_p.get("warnings"))
for fc in res_p.get("physical_forecasts", []):
    print(f"  Horizon +{fc['horizon_step']}: EngRPM={fc['EngRPM']:.1f} RPM, MAF={fc['MAF']:.1f} g/s, MAP={fc['MAP']:.1f} kPa")
