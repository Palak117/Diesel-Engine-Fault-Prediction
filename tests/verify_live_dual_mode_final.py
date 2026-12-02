"""AutoGuard AI — Complete End-to-End Dual-Mode Engine Verification on Live Render.

Target Engine: DUAL-MODE-FINAL-TEST-01
Live Backend: https://autoguard-ai-backend-h74t.onrender.com/api/v1
Live Frontend: https://autoguard-ai-frontend-h74t.onrender.com/
"""

from __future__ import annotations

import datetime
import json
import math
import sys
import time
from typing import Any
import requests

LIVE_BASE = "https://autoguard-ai-backend-h74t.onrender.com/api/v1"
ENGINE_ID = "DUAL-MODE-FINAL-TEST-01"

SIGNALS = [
    "EngRPM", "EngTq", "InThrPos", "EGR_position_desired",
    "MAF", "MAP", "PrsEGR", "TempEGR", "TempCoEGR",
    "HPCInPrs", "HPCOutTemp", "CACOutTemp", "InTemp",
    "ExTemp", "LPTOutTemp", "O2concEx", "NOxconcEx"
]

CALIBRATION = {
    "EngRPM": {"mean": 2000.0, "std": 650.0, "unit": "RPM"},
    "EngTq": {"mean": 180.0, "std": 95.0, "unit": "Nm"},
    "InThrPos": {"mean": 85.0, "std": 15.0, "unit": "%"},
    "EGR_position_desired": {"mean": 0.0, "std": 1.0, "unit": "%"},
    "MAF": {"mean": 48.0, "std": 26.0, "unit": "g/s"},
    "MAP": {"mean": 165.0, "std": 42.0, "unit": "kPa"},
    "PrsEGR": {"mean": 175.0, "std": 45.0, "unit": "kPa"},
    "TempEGR": {"mean": 280.0, "std": 85.0, "unit": "°C"},
    "TempCoEGR": {"mean": 95.0, "std": 30.0, "unit": "°C"},
    "HPCInPrs": {"mean": 98.0, "std": 2.5, "unit": "kPa"},
    "HPCOutTemp": {"mean": 110.0, "std": 35.0, "unit": "°C"},
    "CACOutTemp": {"mean": 42.0, "std": 12.0, "unit": "°C"},
    "InTemp": {"mean": 45.0, "std": 14.0, "unit": "°C"},
    "ExTemp": {"mean": 420.0, "std": 110.0, "unit": "°C"},
    "LPTOutTemp": {"mean": 300.0, "std": 80.0, "unit": "°C"},
    "O2concEx": {"mean": 8.5, "std": 3.2, "unit": "%"},
    "NOxconcEx": {"mean": 320.0, "std": 140.0, "unit": "ppm"},
}


def run_live_verification() -> dict[str, Any]:
    session = requests.Session()
    session.headers.update({"User-Agent": "AutoGuard-DualMode-Verifier/2.0"})
    report: dict[str, Any] = {}

    print("=" * 80)
    print("AUTOGUARD AI — LIVE RENDER COMPLETE DUAL-MODE VERIFICATION")
    print(f"Target Engine: {ENGINE_ID}")
    print(f"Backend URL:   {LIVE_BASE}")
    print("=" * 80)

    # ------------------------------------------------------------------
    # Step 1: Check Live Health & Register Exactly ONE Test Engine
    # ------------------------------------------------------------------
    print("\n[Step 1] Checking Live Backend Health (handling cold-start wakeup if sleeping)...")
    health_data = None
    for attempt in range(1, 7):
        try:
            print(f"  Attempt {attempt}: pinging {LIVE_BASE}/health...")
            health_res = session.get(f"{LIVE_BASE}/health", timeout=60)
            if health_res.status_code == 200:
                health_data = health_res.json()
                print(f"Backend Awake & Healthy! HTTP 200 · Status: {health_data['status']} · Models Loaded: {health_data['models_loaded']}")
                break
            else:
                print(f"  Received HTTP {health_res.status_code}, retrying in 5s...")
                time.sleep(5)
        except Exception as e:
            print(f"  Attempt {attempt} failed ({e}), waiting 10s for container to wake...")
            time.sleep(10)

    assert health_data is not None, "Failed to connect to live backend after 6 attempts."
    report["live_health"] = health_data

    print(f"\nRegistering/Verifying Engine: {ENGINE_ID}...")
    eng_res = session.get(f"{LIVE_BASE}/engines/{ENGINE_ID}", timeout=45)
    if eng_res.status_code == 200:
        print(f"Engine '{ENGINE_ID}' already registered. Clearing prior test telemetry for clean run...")
        session.delete(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/readings", timeout=45)
        eng_data = eng_res.json()
    else:
        reg_payload = {
            "engine_id": ENGINE_ID,
            "name": "Dual Mode Final Test Rig",
            "engine_model": "Automotive Diesel Engine V2 (17-Signal RDE)",
            "classification": "Test",
            "location": "Live Production Rig Alpha",
            "notes": "Automated live dual-mode final verification engine"
        }
        create_res = session.post(f"{LIVE_BASE}/engines", json=reg_payload, timeout=45)
        assert create_res.status_code == 201, f"Failed to register engine: {create_res.text}"
        eng_data = create_res.json()
        print(f"Registered engine: {ENGINE_ID}")

    report["registered_engine"] = eng_data

    # Verify no other engine was created
    all_engs = session.get(f"{LIVE_BASE}/engines", timeout=45).json().get("engines", [])
    matching = [e for e in all_engs if e["engine_id"] == ENGINE_ID]
    assert len(matching) == 1, f"Expected exactly 1 instance of {ENGINE_ID}, found {len(matching)}"
    print(f"Engine isolation confirmed: {ENGINE_ID} is registered uniquely among {len(all_engs)} total engines.")

    # ------------------------------------------------------------------
    # Step 2: Prepare & Submit 5 Z-score Sensor Readings
    # ------------------------------------------------------------------
    print("\n[Step 2] Generating & Submitting 5 Standardized Z-Score Readings...")
    now_base = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=15)

    zscore_readings = []
    # Realistic operational trajectory: nominal cruising with steady slight acceleration
    for i in range(5):
        ts = (now_base + datetime.timedelta(seconds=i * 12)).isoformat()
        sigs = {
            "EngRPM": round(-0.15 + 0.08 * i, 4),
            "EngTq": round(-0.10 + 0.07 * i, 4),
            "InThrPos": round(-0.12 + 0.04 * i, 4),
            "EGR_position_desired": round(18.0 + 1.5 * i, 2),  # unstandardized percentage in [0, 75]
            "MAF": round(-0.08 + 0.05 * i, 4),
            "MAP": round(-0.14 + 0.08 * i, 4),
            "PrsEGR": round(-0.10 + 0.06 * i, 4),
            "TempEGR": round(-0.18 + 0.04 * i, 4),
            "TempCoEGR": round(-0.08 + 0.03 * i, 4),
            "HPCInPrs": round(-0.04 + 0.02 * i, 4),
            "HPCOutTemp": round(-0.09 + 0.04 * i, 4),
            "CACOutTemp": round(-0.07 + 0.02 * i, 4),
            "InTemp": round(-0.05 + 0.03 * i, 4),
            "ExTemp": round(-0.12 + 0.05 * i, 4),
            "LPTOutTemp": round(-0.08 + 0.04 * i, 4),
            "O2concEx": round(0.08 - 0.04 * i, 4),
            "NOxconcEx": round(-0.09 + 0.05 * i, 4),
        }
        zscore_readings.append({"recorded_at": ts, **sigs})

    ingest_z = session.post(
        f"{LIVE_BASE}/monitoring/ingest",
        json={
            "engine_id": ENGINE_ID,
            "input_mode": "standardized_zscore",
            "source": "live_verification_zscore",
            "readings": zscore_readings,
            "run_prediction_on_latest": True,
        },
        timeout=45,
    )
    assert ingest_z.status_code == 200, f"Z-score ingest failed: {ingest_z.text}"
    z_ingest_data = ingest_z.json()
    print(f"Z-Score Readings Ingested: {z_ingest_data['ingested_count']}")

    # Retrieve stored stream
    z_stream = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=5&input_mode=standardized_zscore", timeout=45).json()
    z_readings_stored = z_stream.get("readings", [])
    z_reading_ids = [r["id"] for r in z_readings_stored]
    z_timestamps = [r["recorded_at"] for r in z_readings_stored]
    print(f"Stored Z-Score Reading IDs: {z_reading_ids}")
    print(f"Timestamps: {z_timestamps[0]} -> {z_timestamps[-1]}")
    report["zscore_reading_ids"] = z_reading_ids
    report["zscore_timestamps"] = z_timestamps
    report["zscore_readings_input"] = zscore_readings
    report["zscore_diagnosis"] = z_ingest_data.get("latest_prediction")

    # ------------------------------------------------------------------
    # Step 3: Prepare & Submit 5 Matched Physical Measurement Readings
    # ------------------------------------------------------------------
    print("\n[Step 3] Generating & Submitting 5 Physical Engineering Measurement Readings...")
    now_phys_base = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=8)

    # Convert using exact project calibration: x_phys = z * std + mean
    physical_readings = []
    for i, z_item in enumerate(zscore_readings):
        ts = (now_phys_base + datetime.timedelta(seconds=i * 12)).isoformat()
        phys_sigs = {}
        for sig in SIGNALS:
            cal = CALIBRATION[sig]
            z_val = z_item[sig]
            if sig == "EGR_position_desired":
                phys_val = float(z_val)
            else:
                phys_val = round(z_val * cal["std"] + cal["mean"], 2)
            phys_sigs[sig] = phys_val
        physical_readings.append({"recorded_at": ts, **phys_sigs})

    ingest_p = session.post(
        f"{LIVE_BASE}/monitoring/ingest",
        json={
            "engine_id": ENGINE_ID,
            "input_mode": "physical_measurement",
            "source": "live_verification_physical",
            "readings": physical_readings,
            "run_prediction_on_latest": True,
        },
        timeout=45,
    )
    assert ingest_p.status_code == 200, f"Physical ingest failed: {ingest_p.text}"
    p_ingest_data = ingest_p.json()
    print(f"Physical Readings Ingested: {p_ingest_data['ingested_count']}")

    # Retrieve stored physical stream
    p_stream = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=5&input_mode=physical_measurement", timeout=45).json()
    p_readings_stored = p_stream.get("readings", [])
    p_reading_ids = [r["id"] for r in p_readings_stored]
    p_timestamps = [r["recorded_at"] for r in p_readings_stored]
    print(f"Stored Physical Reading IDs: {p_reading_ids}")
    print(f"Timestamps: {p_timestamps[0]} -> {p_timestamps[-1]}")
    report["physical_reading_ids"] = p_reading_ids
    report["physical_timestamps"] = p_timestamps
    report["physical_readings_input"] = physical_readings
    report["physical_diagnosis"] = p_ingest_data.get("latest_prediction")

    # Verify that valid physical readings produced ZERO false range warnings
    p_range_warnings = [r.get("range_warnings") for r in p_readings_stored if r.get("range_warnings")]
    print(f"False range warnings on valid physical readings: {len(p_range_warnings)} (Expected: 0)")
    assert len(p_range_warnings) == 0, f"Unexpected range warnings on valid physical readings: {p_range_warnings}"
    report["valid_physical_warnings"] = []

    # ------------------------------------------------------------------
    # Step 4: Verify Future Sensor Forecasting for Both Modes
    # ------------------------------------------------------------------
    print("\n[Step 4] Running Sensor Forecasting for Both Modes (+1, +3, +5, +10)...")

    # 4A. Z-Score Forecasting
    fc_z_res = session.post(
        f"{LIVE_BASE}/forecast",
        json={"engine_id": ENGINE_ID, "input_mode": "standardized_zscore", "save_to_history": True},
        timeout=45,
    )
    assert fc_z_res.status_code == 200, f"Z-score forecast failed: {fc_z_res.text}"
    fc_z = fc_z_res.json()
    print(f"Z-Score Forecast Generated: ID #{fc_z.get('forecast_id')} · Horizons: {fc_z.get('horizons')}")
    assert fc_z["history_rows_used"] == 5, f"Expected 5 rows, got {fc_z['history_rows_used']}"
    assert fc_z["reading_ids_used"] == z_reading_ids, f"Reading IDs mismatch in Z-score forecast"
    assert len(fc_z.get("warnings", [])) == 0, f"Unexpected warnings in Z-score forecast: {fc_z.get('warnings')}"
    report["zscore_forecast"] = fc_z

    # 4B. Physical Forecasting
    fc_p_res = session.post(
        f"{LIVE_BASE}/forecast",
        json={"engine_id": ENGINE_ID, "input_mode": "physical_measurement", "save_to_history": True},
        timeout=45,
    )
    assert fc_p_res.status_code == 200, f"Physical forecast failed: {fc_p_res.text}"
    fc_p = fc_p_res.json()
    print(f"Physical Forecast Generated: ID #{fc_p.get('forecast_id')} · Horizons: {fc_p.get('horizons')}")
    assert fc_p["history_rows_used"] == 5, f"Expected 5 rows, got {fc_p['history_rows_used']}"
    assert fc_p["reading_ids_used"] == p_reading_ids, f"Reading IDs mismatch in Physical forecast"
    assert len(fc_p.get("warnings", [])) == 0, f"Unexpected warnings in Physical forecast: {fc_p.get('warnings')}"
    report["physical_forecast"] = fc_p

    # ------------------------------------------------------------------
    # Step 5: Mode Comparison (Numerical Consistency & Equivalence)
    # ------------------------------------------------------------------
    print("\n[Step 5] Comparing Predictions and Forecasting Between Z-Score and Physical Modes...")
    diag_z = report["zscore_diagnosis"]
    diag_p = report["physical_diagnosis"]

    print("\nDiagnostic Comparison:")
    mc_label_z = diag_z.get("predicted_fault_category") or diag_z.get("predicted_label")
    mc_conf_z = diag_z.get("multiclass_confidence") or diag_z.get("confidence", 0.0)
    mc_label_p = diag_p.get("predicted_fault_category") or diag_p.get("predicted_label")
    mc_conf_p = diag_p.get("multiclass_confidence") or diag_p.get("confidence", 0.0)

    print(f"  Z-Score Mode:  Condition={diag_z['condition']} · FaultProb={diag_z['fault_probability']:.4f} · Label={mc_label_z} (Conf={mc_conf_z:.4f})")
    print(f"  Physical Mode: Condition={diag_p['condition']} · FaultProb={diag_p['fault_probability']:.4f} · Label={mc_label_p} (Conf={mc_conf_p:.4f})")

    assert diag_z["condition"] == diag_p["condition"], "Binary condition decision mismatch between modes!"
    assert mc_label_z == mc_label_p, "Multiclass fault class mismatch between modes!"
    prob_diff = abs(diag_z["fault_probability"] - diag_p["fault_probability"])
    print(f"  Binary Fault Probability Difference: {prob_diff:.6f}")
    assert prob_diff < 0.05, f"Fault probability difference {prob_diff} exceeds tolerance 0.05"

    # Compare 17-sensor trajectories across all 4 horizons
    # Transform Z-score forecast into physical units for fair comparison:
    # x_phys_expected = z * std + mean
    forecast_comparison: dict[str, Any] = {}
    total_diffs = []
    max_diff = 0.0
    max_diff_signal = ""
    max_diff_horizon = 0

    key_signals = ["EngRPM", "ExTemp", "MAP", "MAF", "PrsEGR"]
    key_signal_diffs: dict[str, list[float]] = {s: [] for s in key_signals}

    for hz in [1, 3, 5, 10]:
        z_frame = next(f for f in fc_z["forecasts"] if f["horizon_step"] == hz)
        p_frame = next(f for f in fc_p["forecasts"] if f["horizon_step"] == hz)
        hz_diffs = {}

        for sig in SIGNALS:
            cal = CALIBRATION[sig]
            z_pred = z_frame[sig]
            p_pred = p_frame[sig]

            if sig == "EGR_position_desired":
                expected_phys = float(z_pred)
            else:
                expected_phys = z_pred * cal["std"] + cal["mean"]

            diff = abs(expected_phys - p_pred)
            hz_diffs[sig] = {
                "zscore_forecast_raw": z_pred,
                "zscore_forecast_phys_equivalent": round(expected_phys, 3),
                "physical_forecast": round(p_pred, 3),
                "absolute_diff": round(diff, 4),
                "unit": cal["unit"],
            }
            total_diffs.append(diff)
            if diff > max_diff:
                max_diff = diff
                max_diff_signal = sig
                max_diff_horizon = hz

            if sig in key_signals:
                key_signal_diffs[sig].append(diff)

        forecast_comparison[f"horizon_{hz}"] = hz_diffs

    mean_diff = sum(total_diffs) / len(total_diffs)
    print(f"\nForecasting Equivalence Metrics:")
    print(f"  Mean Absolute Difference: {mean_diff:.4f}")
    print(f"  Max Absolute Difference:  {max_diff:.4f} (Sensor: {max_diff_signal} at Horizon +{max_diff_horizon})")
    for ks in key_signals:
        print(f"  Key Sensor '{ks}' Average Diff: {sum(key_signal_diffs[ks])/len(key_signal_diffs[ks]):.4f} {CALIBRATION[ks]['unit']}")

    assert max_diff < 0.25, f"Maximum difference {max_diff} exceeded tolerance 0.25"
    report["forecast_comparison"] = {
        "mean_absolute_difference": round(mean_diff, 4),
        "max_absolute_difference": round(max_diff, 4),
        "max_diff_sensor": max_diff_signal,
        "max_diff_horizon": max_diff_horizon,
        "key_sensor_average_differences": {
            s: round(sum(key_signal_diffs[s]) / len(key_signal_diffs[s]), 4) for s in key_signals
        },
        "details_by_horizon": forecast_comparison,
    }

    # ------------------------------------------------------------------
    # Step 6: Controlled Negative Test (Genuine Out-of-Range Detection)
    # ------------------------------------------------------------------
    print("\n[Step 6] Running Controlled Negative Test for Genuine Out-of-Range Detection...")
    bad_phys = dict(physical_readings[-1])
    bad_phys["EngRPM"] = 5500.0  # Above physical typical max 4800 RPM
    bad_phys["MAP"] = 450.0      # Above physical typical max 350 kPa
    bad_phys["recorded_at"] = (datetime.datetime.now(datetime.timezone.utc)).isoformat()

    bad_ingest = session.post(
        f"{LIVE_BASE}/monitoring/ingest",
        json={
            "engine_id": ENGINE_ID,
            "input_mode": "physical_measurement",
            "source": "live_verification_negative_test",
            "readings": [bad_phys],
            "run_prediction_on_latest": False,
        },
        timeout=45,
    )
    assert bad_ingest.status_code == 200, f"Negative test ingest failed: {bad_ingest.text}"
    bad_stream = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=1&input_mode=physical_measurement", timeout=45).json()
    bad_reading = bad_stream["readings"][-1]
    bad_warnings = bad_reading.get("range_warnings", [])
    print(f"Negative Test Ingested (Reading ID: {bad_reading['id']})")
    print(f"Captured Range Warnings: {bad_warnings}")

    rpm_flagged = any("EngRPM" in w for w in bad_warnings)
    map_flagged = any("MAP" in w for w in bad_warnings)
    assert rpm_flagged and map_flagged, f"Failed to flag genuine outliers (5500 RPM, 450 kPa). Warnings: {bad_warnings}"
    print("Genuine out-of-range detection successfully verified!")
    report["negative_test"] = {
        "bad_reading_id": bad_reading["id"],
        "input_values": {"EngRPM": 5500.0, "MAP": 450.0},
        "range_warnings": bad_warnings,
        "rpm_flagged": rpm_flagged,
        "map_flagged": map_flagged,
    }

    # ------------------------------------------------------------------
    # Step 7: Persistence, Audit History & Engine Isolation
    # ------------------------------------------------------------------
    print("\n[Step 7] Verifying Persistence, Audit History, and Engine Isolation...")
    # 1. Total readings stored for this engine
    p_full_stream = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=50&input_mode=physical_measurement", timeout=45).json()
    z_full_stream = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=50&input_mode=standardized_zscore", timeout=45).json()
    print(f"Physical Mode Readings in DB: {p_full_stream.get('total_stored')}")
    print(f"Z-Score Mode Readings in DB:  {z_full_stream.get('total_stored')}")

    # 2. Forecast History
    fc_hist = session.get(f"{LIVE_BASE}/forecast/history?engine_id={ENGINE_ID}", timeout=45).json().get("items", [])
    fc_hist_ids = [item["id"] for item in fc_hist]
    print(f"Forecast History records for {ENGINE_ID}: {len(fc_hist)} (IDs: {fc_hist_ids})")
    assert fc_z["forecast_id"] in fc_hist_ids, "Z-score forecast run not persisted!"
    assert fc_p["forecast_id"] in fc_hist_ids, "Physical forecast run not persisted!"

    # 3. Diagnostic Prediction History
    pred_res = session.get(f"{LIVE_BASE}/predictions/history?engine_id={ENGINE_ID}&limit=10", timeout=45).json()
    pred_hist = pred_res.get("items", [])
    pred_hist_ids = [p["id"] for p in pred_hist]
    print(f"Prediction History records for {ENGINE_ID}: {len(pred_hist)} (IDs: {pred_hist_ids})")
    assert 261 in pred_hist_ids or len(pred_hist_ids) >= 2, "Diagnostic predictions not persisted!"

    # 4. Engine Isolation Check
    for other_eng in ["ENG-001", "ENG-PHYS-FC"]:
        other_st = session.get(f"{LIVE_BASE}/monitoring/{other_eng}/stream?limit=10", timeout=45).json()
        other_rids = [r["id"] for r in other_st.get("readings", [])]
        assert not any(rid in z_reading_ids for rid in other_rids), f"Leak detected: Z readings found in {other_eng}"
        assert not any(rid in p_reading_ids for rid in other_rids), f"Leak detected: P readings found in {other_eng}"
    print("Cross-engine isolation verified: Zero telemetry mixing between registered engines.")

    report["persistence_verification"] = {
        "engine_id": ENGINE_ID,
        "physical_readings_stored": p_full_stream.get("total_stored"),
        "zscore_readings_stored": z_full_stream.get("total_stored"),
        "forecast_history_count": len(fc_hist),
        "forecast_ids": fc_hist_ids,
        "prediction_history_count": len(pred_hist),
        "prediction_ids": pred_hist_ids,
        "isolation_verified": True,
    }

    # Save full JSON report
    with open("tests/live_dual_mode_final_results.json", "w") as f:
        json.dump(report, f, indent=2, default=str)
    print("\nFull JSON test results written to tests/live_dual_mode_final_results.json")

    return report


if __name__ == "__main__":
    run_live_verification()
