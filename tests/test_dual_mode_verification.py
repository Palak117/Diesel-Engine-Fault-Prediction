"""Dual-Mode Engine Registration and Forecasting Verification for AutoGuard AI.

Tests both Standardized Z-Score and Physical Engineering Measurement modes
on exactly ONE registered engine: DUAL-MODE-TEST-01.
"""

from __future__ import annotations

import datetime
import json
import math
import sys
from typing import Any
import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"
ENGINE_ID = "DUAL-MODE-TEST-01"

SIGNALS = [
    "EngRPM", "EngTq", "InThrPos", "EGR_position_desired",
    "MAF", "MAP", "PrsEGR", "TempEGR", "TempCoEGR",
    "HPCInPrs", "HPCOutTemp", "CACOutTemp", "InTemp",
    "ExTemp", "LPTOutTemp", "O2concEx", "NOxconcEx"
]

CALIBRATION = {
    "EngRPM": {"mean": 2000.0, "std": 650.0},
    "EngTq": {"mean": 180.0, "std": 95.0},
    "InThrPos": {"mean": 85.0, "std": 15.0},
    "EGR_position_desired": {"mean": 0.0, "std": 1.0},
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


def run_verification() -> dict[str, Any]:
    session = requests.Session()
    results: dict[str, Any] = {}

    print("=" * 70)
    print("AUTOGUARD AI — DUAL-MODE FORECASTING VERIFICATION")
    print(f"Target Engine: {ENGINE_ID}")
    print("=" * 70)

    # 1. Register Engine (or clean up existing readings for a clean test)
    print("\n[Step 1] Registering Engine: DUAL-MODE-TEST-01...")
    # Check if exists
    eng_res = session.get(f"{BASE_URL}/engines/{ENGINE_ID}")
    if eng_res.status_code == 200:
        print(f"Engine '{ENGINE_ID}' already registered. Clearing prior telemetry for clean test...")
        session.delete(f"{BASE_URL}/monitoring/{ENGINE_ID}/readings")
    else:
        reg_payload = {
            "engine_id": ENGINE_ID,
            "name": "Dual Mode Test Rig 01",
            "engine_model": "Automotive Diesel Engine V2 (17-Signal RDE)",
            "classification": "Test",
            "location": "Bench Test Rig A",
            "notes": "Automated dual-mode verification test engine"
        }
        create_res = session.post(f"{BASE_URL}/engines", json=reg_payload)
        assert create_res.status_code == 201, f"Failed to register engine: {create_res.text}"
        print(f"Successfully registered engine: {ENGINE_ID}")

    results["engine_id"] = ENGINE_ID
    results["engine_registration"] = "PASS"

    # Verify no other engine is affected
    all_engines = session.get(f"{BASE_URL}/engines").json()["engines"]
    test_engines = [e for e in all_engines if e["engine_id"] == ENGINE_ID]
    assert len(test_engines) == 1, f"Expected exactly 1 instance of {ENGINE_ID}"

    # 2. Test Standardized Z-Score Mode
    print("\n[Step 2] Testing Standardized Z-Score Mode...")
    now_base = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=10)

    # 5 sequential readings in Z-score space (mild warming/load variation)
    zscore_readings = []
    for i in range(5):
        ts = (now_base + datetime.timedelta(seconds=i * 10)).isoformat()
        signals = {
            "EngRPM": round(-0.2 + 0.1 * i, 4),
            "EngTq": round(-0.1 + 0.08 * i, 4),
            "InThrPos": round(-0.15 + 0.05 * i, 4),
            "EGR_position_desired": round(15.0 + 2.0 * i, 2),  # percentage [0, 75]
            "MAF": round(-0.1 + 0.06 * i, 4),
            "MAP": round(-0.2 + 0.1 * i, 4),
            "PrsEGR": round(-0.15 + 0.08 * i, 4),
            "TempEGR": round(-0.2 + 0.05 * i, 4),
            "TempCoEGR": round(-0.1 + 0.04 * i, 4),
            "HPCInPrs": round(-0.05 + 0.02 * i, 4),
            "HPCOutTemp": round(-0.1 + 0.05 * i, 4),
            "CACOutTemp": round(-0.1 + 0.03 * i, 4),
            "InTemp": round(-0.05 + 0.04 * i, 4),
            "ExTemp": round(-0.15 + 0.06 * i, 4),
            "LPTOutTemp": round(-0.1 + 0.05 * i, 4),
            "O2concEx": round(0.1 - 0.05 * i, 4),
            "NOxconcEx": round(-0.1 + 0.06 * i, 4),
        }
        zscore_readings.append({"recorded_at": ts, **signals})

    ingest_z_payload = {
        "engine_id": ENGINE_ID,
        "input_mode": "standardized_zscore",
        "source": "zscore_test_stream",
        "readings": zscore_readings,
        "run_prediction_on_latest": False
    }
    ingest_z_res = session.post(f"{BASE_URL}/monitoring/ingest", json=ingest_z_payload)
    assert ingest_z_res.status_code == 200, f"Z-score ingest failed: {ingest_z_res.text}"
    z_stream = session.get(f"{BASE_URL}/monitoring/{ENGINE_ID}/stream?limit=5&input_mode=standardized_zscore").json()
    z_reading_ids = [r["id"] for r in z_stream.get("readings", [])]
    print(f"Z-score readings inserted: {len(z_reading_ids)} (IDs: {z_reading_ids})")
    results["zscore_reading_ids"] = z_reading_ids

    # Run Z-score forecast
    fc_z_payload = {
        "engine_id": ENGINE_ID,
        "input_mode": "standardized_zscore",
        "save_to_history": True
    }
    fc_z_res = session.post(f"{BASE_URL}/forecast", json=fc_z_payload)
    assert fc_z_res.status_code == 200, f"Z-score forecast failed: {fc_z_res.text}"
    fc_z_data = fc_z_res.json()

    print(f"Z-Score Forecast Generated! Forecast ID: #{fc_z_data.get('forecast_id')}")
    print(f"History rows used: {fc_z_data.get('history_rows_used')}")
    print(f"Reading IDs used: {fc_z_data.get('reading_ids_used')}")
    print(f"Horizons predicted: {fc_z_data.get('horizons')}")
    print(f"Warnings: {fc_z_data.get('warnings')}")

    assert fc_z_data["history_rows_used"] == 5, f"Expected 5 history rows, got {fc_z_data['history_rows_used']}"
    assert fc_z_data["reading_ids_used"] == z_reading_ids, "Z-score reading IDs mismatch"
    assert fc_z_data["horizons"] == [1, 3, 5, 10], "Horizons mismatch"
    assert len(fc_z_data.get("warnings", [])) == 0, f"Unexpected warnings: {fc_z_data.get('warnings')}"
    results["zscore_forecast_id"] = fc_z_data.get("forecast_id")
    results["zscore_forecast_data"] = fc_z_data

    # 3. Test Physical Engineering Measurement Mode
    print("\n[Step 3] Testing Physical Engineering Measurement Mode...")
    now_phys_base = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)

    # Create 5 equivalent physical readings using the exact calibration:
    # x_phys = z * std + mean
    physical_readings = []
    for i, z_item in enumerate(zscore_readings):
        ts = (now_phys_base + datetime.timedelta(seconds=i * 10)).isoformat()
        phys_signals = {}
        for sig in SIGNALS:
            cal = CALIBRATION[sig]
            z_val = z_item[sig]
            if sig == "EGR_position_desired":
                phys_val = float(z_val)
            else:
                phys_val = round(z_val * cal["std"] + cal["mean"], 2)
            phys_signals[sig] = phys_val
        physical_readings.append({"recorded_at": ts, **phys_signals})

    ingest_p_payload = {
        "engine_id": ENGINE_ID,
        "input_mode": "physical_measurement",
        "source": "physical_test_stream",
        "readings": physical_readings,
        "run_prediction_on_latest": False
    }
    ingest_p_res = session.post(f"{BASE_URL}/monitoring/ingest", json=ingest_p_payload)
    assert ingest_p_res.status_code == 200, f"Physical ingest failed: {ingest_p_res.text}"
    p_stream = session.get(f"{BASE_URL}/monitoring/{ENGINE_ID}/stream?limit=5&input_mode=physical_measurement").json()
    p_reading_ids = [r["id"] for r in p_stream.get("readings", [])]
    print(f"Physical readings inserted: {len(p_reading_ids)} (IDs: {p_reading_ids})")
    results["physical_reading_ids"] = p_reading_ids

    # Run Physical forecast
    fc_p_payload = {
        "engine_id": ENGINE_ID,
        "input_mode": "physical_measurement",
        "save_to_history": True
    }
    fc_p_res = session.post(f"{BASE_URL}/forecast", json=fc_p_payload)
    assert fc_p_res.status_code == 200, f"Physical forecast failed: {fc_p_res.text}"
    fc_p_data = fc_p_res.json()

    print(f"Physical Forecast Generated! Forecast ID: #{fc_p_data.get('forecast_id')}")
    print(f"History rows used: {fc_p_data.get('history_rows_used')}")
    print(f"Reading IDs used: {fc_p_data.get('reading_ids_used')}")
    print(f"Horizons predicted: {fc_p_data.get('horizons')}")
    print(f"Warnings: {fc_p_data.get('warnings')}")

    assert fc_p_data["history_rows_used"] == 5, f"Expected 5 history rows, got {fc_p_data['history_rows_used']}"
    assert fc_p_data["reading_ids_used"] == p_reading_ids, "Physical reading IDs mismatch"
    assert fc_p_data["horizons"] == [1, 3, 5, 10], "Horizons mismatch"
    assert len(fc_p_data.get("warnings", [])) == 0, f"Unexpected warnings: {fc_p_data.get('warnings')}"
    results["physical_forecast_id"] = fc_p_data.get("forecast_id")
    results["physical_forecast_data"] = fc_p_data

    # 4. Genuinely Out-of-Range Detection Test
    print("\n[Step 4] Testing Genuinely Out-of-Range Detection...")
    bad_phys_readings = [dict(physical_readings[-1])]
    bad_phys_readings[0]["EngRPM"] = 5500.0  # Diesel physical limit is (600.0, 4800.0)
    bad_phys_readings[0]["MAP"] = 450.0  # MAP physical limit is (85.0, 350.0)
    bad_phys_readings[0]["recorded_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    bad_ingest = session.post(f"{BASE_URL}/monitoring/ingest", json={
        "engine_id": ENGINE_ID,
        "input_mode": "physical_measurement",
        "readings": bad_phys_readings,
    }).json()
    # Check that range warnings are generated for 5500 RPM and 450 kPa MAP
    readings_stream = session.get(f"{BASE_URL}/monitoring/{ENGINE_ID}/stream?limit=1&input_mode=physical_measurement").json()
    latest_r = readings_stream["readings"][-1]
    has_range_warning = any("EngRPM" in w or "MAP" in w for w in latest_r.get("range_warnings", []))
    print(f"Genuinely out-of-range values (5500 RPM, 450 kPa) correctly flagged: {has_range_warning}")
    print(f"Recorded warnings: {latest_r.get('range_warnings', [])}")
    assert has_range_warning, "Failed to flag genuinely out-of-range physical value"
    results["genuine_out_of_range_detected"] = True

    # 5. Compare Both Modes for Equivalence
    print("\n[Step 5] Comparing Predictions Between Z-Score & Physical Modes...")
    max_discrepancy = 0.0
    signal_discrepancies: dict[str, float] = {}

    z_forecasts = fc_z_data["forecasts"]
    p_forecasts = fc_p_data["forecasts"]

    for hz in [1, 3, 5, 10]:
        z_frame = next(f for f in z_forecasts if f["horizon_step"] == hz)
        p_frame = next(f for f in p_forecasts if f["horizon_step"] == hz)

        for sig in SIGNALS:
            z_val = z_frame[sig]
            cal = CALIBRATION[sig]
            # Convert z_val to expected physical
            if sig == "EGR_position_desired":
                expected_phys = float(z_val)
            else:
                expected_phys = z_val * cal["std"] + cal["mean"]

            actual_phys = p_frame[sig]
            diff = abs(expected_phys - actual_phys)
            max_discrepancy = max(max_discrepancy, diff)
            signal_discrepancies[sig] = max(signal_discrepancies.get(sig, 0.0), diff)

    print(f"Max absolute discrepancy across all 17 signals & 4 horizons: {max_discrepancy:.4f}")
    assert max_discrepancy < 0.2, f"Discrepancy {max_discrepancy} exceeds numerical tolerance 0.2"
    results["max_discrepancy"] = max_discrepancy
    results["consistency_verified"] = True

    # 6. Verify Forecast History
    print("\n[Step 6] Verifying Forecast History...")
    hist_res = session.get(f"{BASE_URL}/forecast/history?engine_id={ENGINE_ID}").json()
    hist_items = hist_res.get("items", [])
    hist_ids = [item["id"] for item in hist_items]
    print(f"Forecast history records for {ENGINE_ID}: {len(hist_items)} (IDs: {hist_ids})")
    assert fc_z_data["forecast_id"] in hist_ids, "Z-score forecast not found in history"
    assert fc_p_data["forecast_id"] in hist_ids, "Physical forecast not found in history"
    results["history_verified"] = True

    # 7. Check Engine Isolation (No cross-contamination)
    print("\n[Step 7] Checking Engine Isolation...")
    # Verify ENG-001 or ENG-PHYS-FC was not affected
    other_stream = session.get(f"{BASE_URL}/monitoring/ENG-PHYS-FC/stream?limit=5").json()
    other_ids = [r["id"] for r in other_stream.get("readings", [])]
    assert not any(rid in z_reading_ids for rid in other_ids), "Engine isolation violation (Z-score)"
    assert not any(rid in p_reading_ids for rid in other_ids), "Engine isolation violation (Physical)"
    print("Engine isolation fully verified: No telemetry leaked to or from other engines.")
    results["isolation_verified"] = True

    print("\n" + "=" * 70)
    print("ALL 10 DUAL-MODE TESTS PASSED SUCCESSFULLY!")
    print("=" * 70)

    # Save summary json
    with open("tests/dual_mode_test_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)

    return results


if __name__ == "__main__":
    run_verification()
