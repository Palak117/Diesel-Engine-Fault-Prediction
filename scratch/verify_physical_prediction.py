import json
import urllib.request

BASE_URL = "http://127.0.0.1:8000"

# Set 1: Healthy Highway Cruising (Physical Engineering Units)
set1_cruising = {
    "EngRPM": 2100.0,
    "EngTq": 220.0,
    "InThrPos": 85.0,
    "EGR_position_desired": 24.5,
    "MAF": 52.0,
    "MAP": 175.0,
    "PrsEGR": 182.0,
    "TempEGR": 295.0,
    "TempCoEGR": 102.0,
    "HPCInPrs": 98.2,
    "HPCOutTemp": 115.0,
    "CACOutTemp": 44.0,
    "InTemp": 46.0,
    "ExTemp": 435.0,
    "LPTOutTemp": 310.0,
    "O2concEx": 8.2,
    "NOxconcEx": 340.0
}

# Set 2: Healthy Warm Idle (Physical Engineering Units)
set2_idle = {
    "EngRPM": 750.0,
    "EngTq": 45.0,
    "InThrPos": 65.0,
    "EGR_position_desired": 15.0,
    "MAF": 16.0,
    "MAP": 102.0,
    "PrsEGR": 106.0,
    "TempEGR": 140.0,
    "TempCoEGR": 60.0,
    "HPCInPrs": 98.5,
    "HPCOutTemp": 50.0,
    "CACOutTemp": 32.0,
    "InTemp": 32.0,
    "ExTemp": 210.0,
    "LPTOutTemp": 160.0,
    "O2concEx": 14.5,
    "NOxconcEx": 120.0
}

# Set 3: Cruising with Simulated Low MAF Sensor Drift (12 g/s instead of 52 g/s)
set3_maf_drift = dict(set1_cruising)
set3_maf_drift["MAF"] = 12.0

def test_api_predict(name, signals):
    req_body = {
        "engine_id": "ENG-001",
        "input_mode": "physical_measurement",
        "reading": signals,
        "use_history_context": False,
        "save_to_history": False,
        "source": "manual_physical_test"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/predict",
        data=json.dumps(req_body).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        print(f"=== {name} ===")
        print(f"Status Code: {resp.status}")
        print(f"Input Mode: {res.get('input_mode')}")
        print(f"Condition: {res.get('condition')}")
        print(f"Fault Probability: {res.get('fault_probability'):.3f}")
        print(f"Predicted Fault Category: {res.get('predicted_fault_category')}")
        print(f"Residual Norm: {res.get('health_residual_norm'):.4f}")
        print(f"Priority: {res.get('priority')}")
        print(f"Verified Signals: {res.get('verified_count')}/17")
        print(f"Physical Prediction Supported: {res.get('physical_prediction_supported')}")
        abn = res.get('sensor_diagnostics', {}).get('abnormal_sensors', [])
        print(f"Abnormal Sensors Count: {len(abn)}")
        if abn:
            print(f"Abnormal Sensors: {[s['sensor_name'] for s in abn]}")
        comp = res.get('component_health')
        if isinstance(comp, dict):
            subsystems = comp.get('subsystems', [])
        elif isinstance(comp, list):
            subsystems = comp
        else:
            subsystems = []
        sub_list = [f"{s.get('subsystem')}: {s.get('health_index', 0):.1f}% ({s.get('status')})" for s in subsystems]
        print(f"Subsystems: {sub_list}")
        print()

test_api_predict("Set 1: Healthy Cruising (Physical Units)", set1_cruising)
test_api_predict("Set 2: Healthy Idle (Physical Units)", set2_idle)
test_api_predict("Set 3: MAF Low Drift Fault (Physical Units)", set3_maf_drift)
