import pandas as pd
import json
import urllib.request
import numpy as np

BASE_URL = "http://127.0.0.1:8000"

SIGNALS_17 = [
    "EngRPM", "EngTq", "InThrPos", "EGR_position_desired",
    "MAF", "MAP", "PrsEGR", "TempEGR", "TempCoEGR",
    "HPCInPrs", "HPCOutTemp", "CACOutTemp", "InTemp",
    "ExTemp", "LPTOutTemp", "O2concEx", "NOxconcEx"
]

# Physical baseline calibration parameters
CALIB = {
    "EngRPM": {"mean": 2000.0, "std": 650.0},
    "EngTq": {"mean": 180.0, "std": 95.0},
    "InThrPos": {"mean": 85.0, "std": 15.0},
    "EGR_position_desired": {"mean": 0.0, "std": 1.0}, # direct 1:1 identity in [0.0, 75.0%]
    "MAF": {"mean": 48.0, "std": 26.0},
    "MAP": {"mean": 165.0, "std": 42.0},
    "PrsEGR": {"mean": 175.0, "std": 45.0},
    "TempEGR": {"mean": 280.0, "std": 85.0},
    "TempCoEGR": {"mean": 95.0, "std": 30.0},
    "HPCInPrs": {"mean": 98.0, "std": 2.5},
    "HPCOutTemp": {"mean": 110.0, "std": 35.0},
    "CACOutTemp": {"mean": 42.0, "std": 12.0},
    "InTemp": {"mean": 45.0, "std": 14.0},
    "ExTemp": {"mean": 420.0, "std": 110.0},
    "LPTOutTemp": {"mean": 300.0, "std": 80.0},
    "O2concEx": {"mean": 8.5, "std": 3.2},
    "NOxconcEx": {"mean": 320.0, "std": 140.0},
}

df = pd.read_parquet("data/main_df_standardized.parquet")

# 1. Select a Healthy row from untouched test split of Cycle_WLTC (rows 699273 to 702873)
# Let's inspect rows around 700500
healthy_row_idx = 700500
h_row = df.loc[healthy_row_idx]
print(f"Healthy row {healthy_row_idx}: drive_cycle={h_row['drive_cycle']}, fault_type={h_row['fault_type']}")

# 2. Select a Faulty row from untouched test split of Cycle_RDE_Eifel2 MAFLowDrift_70 (rows 529035 to 542129)
# Let's inspect rows around 535000
faulty_row_idx = 535000
f_row = df.loc[faulty_row_idx]
print(f"Faulty row {faulty_row_idx}: drive_cycle={f_row['drive_cycle']}, fault_type={f_row['fault_type']}")

# Build Z-score dictionaries
z_healthy = {s: round(float(h_row[s]), 4) for s in SIGNALS_17}
z_faulty = {s: round(float(f_row[s]), 4) for s in SIGNALS_17}

# Convert to Physical Engineering units
def to_physical(z_dict):
    p_dict = {}
    for s, z in z_dict.items():
        if s == "EGR_position_desired":
            p_dict[s] = round(float(z), 2)
        else:
            mean = CALIB[s]["mean"]
            std = CALIB[s]["std"]
            phys = z * std + mean
            # Format nicely
            if s in ["EngRPM", "NOxconcEx"]:
                p_dict[s] = round(phys, 1)
            elif s in ["EngTq", "MAP", "PrsEGR", "TempEGR", "TempCoEGR", "HPCOutTemp", "CACOutTemp", "InTemp", "ExTemp", "LPTOutTemp"]:
                p_dict[s] = round(phys, 1)
            else:
                p_dict[s] = round(phys, 2)
    return p_dict

p_healthy = to_physical(z_healthy)
p_faulty = to_physical(z_faulty)

def test_api(mode, name, reading):
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/predict",
        data=json.dumps({
            "engine_id": "ENG-VERIF-SAMPLES",
            "input_mode": mode,
            "reading": reading,
            "use_history_context": False,
            "save_to_history": False,
            "source": "untouched_test_sample"
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        print(f"--- {name} ({mode}) ---")
        print(f"Condition: {res['condition']}")
        print(f"Fault Prob: {res['fault_probability']:.4f}")
        print(f"Predicted Category: {res['predicted_fault_category']} ({res['multiclass_confidence']*100:.1f}%)")
        print(f"Residual L2 Norm: {res['health_residual_norm']:.4f}")
        print(f"Priority: {res['priority']}")
        abn = [s['sensor_name'] for s in res.get('sensor_diagnostics', {}).get('abnormal_sensors', [])]
        print(f"Abnormal sensors: {abn}")
        return res

print("\n=== RUNNING VERIFICATION ON LIVE BACKEND ===")
h_z_res = test_api("standardized_zscore", "Healthy Sample (Row 700500)", z_healthy)
h_p_res = test_api("physical_measurement", "Healthy Sample (Physical Conversion)", p_healthy)

f_z_res = test_api("standardized_zscore", "Faulty Sample (Row 535000)", z_faulty)
f_p_res = test_api("physical_measurement", "Faulty Sample (Physical Conversion)", p_faulty)

print("\n=== RAW DATA SUMMARY ===")
print("Z-Healthy:", json.dumps(z_healthy, indent=2))
print("P-Healthy:", json.dumps(p_healthy, indent=2))
print("Z-Faulty:", json.dumps(z_faulty, indent=2))
print("P-Faulty:", json.dumps(p_faulty, indent=2))

