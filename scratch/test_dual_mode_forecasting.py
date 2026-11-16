import json
import urllib.request

BASE_URL = "http://127.0.0.1:8000"

# 1. Test Z-Score Forecasting (Regression check)
with open("artifacts/zscore_regression_baseline.json", "r", encoding="utf-8") as f:
    expected_baselines = json.load(f)

req_fc_z = urllib.request.Request(
    f"{BASE_URL}/api/v1/forecast",
    data=json.dumps({"engine_id": "ENG-FC-BASELINE", "input_mode": "standardized_zscore", "save_to_history": False}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req_fc_z) as resp:
    res_z = json.loads(resp.read().decode("utf-8"))
    fc_by_h = {str(item["horizon_step"]): item for item in res_z["forecasts"]}
    z_observed = {
        "source": res_z["source"],
        "history_rows_used": res_z["history_rows_used"],
        "horizons": res_z["horizons"],
        "sample_forecast_EngRPM_h1": round(fc_by_h["1"]["EngRPM"], 4),
        "sample_forecast_MAF_h1": round(fc_by_h["1"]["MAF"], 4),
        "sample_forecast_MAP_h1": round(fc_by_h["1"]["MAP"], 4),
        "sample_forecast_EngRPM_h10": round(fc_by_h["10"]["EngRPM"], 4),
    }

print("=== 1. Z-SCORE FORECASTING REGRESSION COMPARISON ===")
print("Expected:", expected_baselines["Forecasting_ZScore"])
print("Observed:", z_observed)
assert expected_baselines["Forecasting_ZScore"] == z_observed, "Z-Score regression mismatch!"
print(">>> Z-Score regression PASSED with 0 difference!\n")

# 2. Test Physical Forecasting
# Register a dedicated physical test engine: ENG-PHYS-FC
urllib.request.urlopen(urllib.request.Request(
    f"{BASE_URL}/api/v1/engines",
    data=json.dumps({"engine_id": "ENG-PHYS-FC", "name": "Physical Engine FC Rig", "location": "Lab 2"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
))

# Ingest 5 physical readings into ENG-PHYS-FC
phys_sample_base = {
    "EngRPM": 2000.0,
    "EngTq": 180.0,
    "InThrPos": 85.0,
    "EGR_position_desired": 22.0,
    "MAF": 48.0,
    "MAP": 165.0,
    "PrsEGR": 175.0,
    "TempEGR": 280.0,
    "TempCoEGR": 95.0,
    "HPCInPrs": 98.0,
    "HPCOutTemp": 110.0,
    "CACOutTemp": 42.0,
    "InTemp": 45.0,
    "ExTemp": 420.0,
    "LPTOutTemp": 300.0,
    "O2concEx": 8.5,
    "NOxconcEx": 320.0
}

# Ingest 5 sequential physical readings with small physical variations
for i in range(5):
    p_step = dict(phys_sample_base)
    p_step["EngRPM"] += i * 15.0
    p_step["MAP"] += i * 2.0
    p_step["MAF"] += i * 0.8
    req_pred = urllib.request.Request(
        f"{BASE_URL}/api/v1/predict",
        data=json.dumps({
            "engine_id": "ENG-PHYS-FC",
            "input_mode": "physical_measurement",
            "reading": p_step,
            "use_history_context": False,
            "save_to_history": True,
            "source": "operational_test"
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(req_pred)

# Now trigger Physical Forecast on ENG-PHYS-FC
req_fc_phys = urllib.request.Request(
    f"{BASE_URL}/api/v1/forecast",
    data=json.dumps({
        "engine_id": "ENG-PHYS-FC",
        "input_mode": "physical_measurement",
        "save_to_history": True
    }).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req_fc_phys) as resp:
    res_p = json.loads(resp.read().decode("utf-8"))
    print("=== 2. PHYSICAL FORECASTING RESULTS ===")
    print("Engine ID:", res_p["engine_id"])
    print("Forecast ID:", res_p["forecast_id"])
    print("Input Mode:", res_p["input_mode"])
    print("Source:", res_p["source"])
    print("History Rows Used:", res_p["history_rows_used"])
    print("Reading IDs Used:", res_p["reading_ids_used"])
    print("Horizons:", res_p["horizons"])
    print("Current Physical EngRPM:", res_p["current_physical_values"].get("EngRPM"))
    print("Current Physical MAP:", res_p["current_physical_values"].get("MAP"))
    print("Current Physical MAF:", res_p["current_physical_values"].get("MAF"))
    print("Physical Forecasts (+1, +3, +5, +10):")
    for f in res_p["physical_forecasts"]:
        print(f"  +{f['horizon_step']} step: EngRPM={f['EngRPM']} RPM, MAP={f['MAP']} kPa, MAF={f['MAF']} g/s, EGR={f['EGR_position_desired']}%")
    print("\nCalibration Audit Info:")
    print("  Profile:", res_p["calibration_audit"]["calibration_profile"])
    print("  Direct Channels:", res_p["calibration_audit"]["direct_verified_channels"])
    print("  Sample formula (EngRPM):", res_p["calibration_audit"]["channel_specs"]["EngRPM"]["formula"])
    print("  Sample formula (EGR):", res_p["calibration_audit"]["channel_specs"]["EGR_position_desired"]["formula"])

    # Verify standard technical audit outputs are present
    assert len(res_p["standardized_forecasts"]) == 4
    assert res_p["history_rows_used"] == 5
    print("\n>>> Physical Forecasting PASSED with 100% verified structures!")

