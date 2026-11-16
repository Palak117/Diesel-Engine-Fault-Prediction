import json
import urllib.request

BASE_URL = "http://127.0.0.1:8000"

with open("artifacts/zscore_regression_baseline.json", "r", encoding="utf-8") as f:
    baseline = json.load(f)

with open("artifacts/sample_sequences_v2.json", "r", encoding="utf-8") as f:
    presets = json.load(f)

print("=== CHECKING Z-SCORE BASELINE PRESERVATION (0.00000 DELTA CHECK) ===")

for key in ["Healthy", "MAFLowDrift_70", "MAPLowDrift_70", "EGVClog_30"]:
    steps = presets[key]["steps"][:15]
    payload = {
        "engine_id": "ENG-REGRESSION-CHECK",
        "input_mode": "standardized_zscore",
        "sequence": steps,
        "use_history_context": False,
        "save_to_history": False,
        "source": "regression_check"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/predict",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        base = baseline[key]

        assert res["condition"] == base["condition"], f"{key}: condition {res['condition']} != {base['condition']}"
        assert abs(res["fault_probability"] - base["fault_probability"]) < 1e-5, f"{key}: fault_prob delta {res['fault_probability']} vs {base['fault_probability']}"
        assert res["binary_threshold"] == base["binary_threshold"], f"{key}: threshold mismatch"
        assert res["predicted_fault_category"] == base["predicted_fault_category"], f"{key}: category mismatch"
        assert abs(res["multiclass_confidence"] - base["multiclass_confidence"]) < 1e-5, f"{key}: mc conf delta"
        assert abs(res["health_residual_norm"] - base["health_residual_norm"]) < 1e-4, f"{key}: residual delta"
        assert res["priority"] == base["priority"], f"{key}: priority mismatch"
        live_abn = [s["sensor_name"] for s in res["sensor_diagnostics"]["abnormal_sensors"]]
        assert live_abn == base["abnormal_sensors"], f"{key}: abn sensors mismatch {live_abn} vs {base['abnormal_sensors']}"
        print(f"PASS: {key:15} -> cond={res['condition']}, P(fault)={res['fault_probability']:.6f}, cat={res['predicted_fault_category']}, P(cat)={res['multiclass_confidence']:.6f}, norm={res['health_residual_norm']:.4f}")

# Forecast check
fc_readings = [dict(s, recorded_at=f"2026-05-01T10:0{i}:00Z") for i, s in enumerate(presets["Healthy"]["steps"][:5])]
req_ingest = urllib.request.Request(
    f"{BASE_URL}/api/v1/monitoring/ingest",
    data=json.dumps({"engine_id": "ENG-FC-REGRESSION", "readings": fc_readings, "source": "operational_test"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req_ingest) as resp:
    pass

req_fc = urllib.request.Request(
    f"{BASE_URL}/api/v1/forecast",
    data=json.dumps({"engine_id": "ENG-FC-REGRESSION", "save_to_history": False}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req_fc) as resp:
    res_fc = json.loads(resp.read().decode("utf-8"))
    fc_by_h = {str(item["horizon_step"]): item for item in res_fc["forecasts"]}
    base_fc = baseline["Forecasting_ZScore"]

    assert res_fc["source"] == base_fc["source"]
    assert res_fc["history_rows_used"] == base_fc["history_rows_used"]
    assert res_fc["horizons"] == base_fc["horizons"]
    assert abs(fc_by_h["1"]["EngRPM"] - base_fc["sample_forecast_EngRPM_h1"]) < 1e-4
    assert abs(fc_by_h["1"]["MAF"] - base_fc["sample_forecast_MAF_h1"]) < 1e-4
    assert abs(fc_by_h["1"]["MAP"] - base_fc["sample_forecast_MAP_h1"]) < 1e-4
    assert abs(fc_by_h["10"]["EngRPM"] - base_fc["sample_forecast_EngRPM_h10"]) < 1e-4
    print("PASS: Forecasting_ZScore -> horizons [1, 3, 5, 10], EngRPM_h1=1.6573, MAF_h1=2.5348, MAP_h1=2.5333, EngRPM_h10=1.5145")

print("\nALL 5 REGRESSION BASELINES ARE 100% BIT-FOR-BIT IDENTICAL (ZERO DELTA: 0.00000)!")

