import json
import urllib.request

BASE_URL = "http://127.0.0.1:8000"

# Load sample presets
with open("artifacts/sample_sequences_v2.json", "r", encoding="utf-8") as f:
    presets = json.load(f)

baselines = {}

def get_prediction(name, preset_key):
    steps = presets[preset_key]["steps"][:15]
    payload = {
        "engine_id": "ENG-BASELINE-TEST",
        "input_mode": "standardized_zscore",
        "sequence": steps,
        "use_history_context": False,
        "save_to_history": False,
        "source": "regression_test"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/predict",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        baselines[name] = {
            "condition": res["condition"],
            "fault_probability": round(res["fault_probability"], 6),
            "binary_threshold": res["binary_threshold"],
            "predicted_fault_category": res["predicted_fault_category"],
            "multiclass_confidence": round(res["multiclass_confidence"], 6),
            "health_residual_norm": round(res["health_residual_norm"], 4),
            "priority": res["priority"],
            "abnormal_sensors": [s["sensor_name"] for s in res["sensor_diagnostics"]["abnormal_sensors"]],
        }

for key in ["Healthy", "MAFLowDrift_70", "MAPLowDrift_70", "EGVClog_30"]:
    get_prediction(key, key)

# Now test forecasting with 5 stored readings
# 1. Ingest 5 healthy readings for ENG-FC-BASELINE
fc_readings = [dict(s, recorded_at=f"2026-05-01T10:0{i}:00Z") for i, s in enumerate(presets["Healthy"]["steps"][:5])]
req_ingest = urllib.request.Request(
    f"{BASE_URL}/api/v1/monitoring/ingest",
    data=json.dumps({"engine_id": "ENG-FC-BASELINE", "readings": fc_readings, "source": "operational_test"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req_ingest) as resp:
    pass

# 2. Trigger forecast
req_fc = urllib.request.Request(
    f"{BASE_URL}/api/v1/forecast",
    data=json.dumps({"engine_id": "ENG-FC-BASELINE", "save_to_history": False}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req_fc) as resp:
    res_fc = json.loads(resp.read().decode("utf-8"))
    fc_by_h = {str(item["horizon_step"]): item for item in res_fc["forecasts"]}
    baselines["Forecasting_ZScore"] = {
        "source": res_fc["source"],
        "history_rows_used": res_fc["history_rows_used"],
        "horizons": res_fc["horizons"],
        "sample_forecast_EngRPM_h1": round(fc_by_h["1"]["EngRPM"], 4),
        "sample_forecast_MAF_h1": round(fc_by_h["1"]["MAF"], 4),
        "sample_forecast_MAP_h1": round(fc_by_h["1"]["MAP"], 4),
        "sample_forecast_EngRPM_h10": round(fc_by_h["10"]["EngRPM"], 4),
    }

print("=== RECORDED Z-SCORE BASELINES ===")
print(json.dumps(baselines, indent=2))

with open("artifacts/zscore_regression_baseline.json", "w", encoding="utf-8") as f:
    json.dump(baselines, f, indent=2)
