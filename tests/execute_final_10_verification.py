"""AutoGuard AI — Complete Final 10-Reading Dual-Mode Verification Script.

Target Engine: DUAL-MODE-FINAL-TEST-01
Test Distribution:
- Physical Mode: 2 Healthy + 3 Faulty (EGVClog_30, MAFLowDrift_90, MAPLowDrift_90) = 5 readings
- Standardized Z-Score Mode: 2 Healthy + 3 Faulty (EGVClog_30, MAFLowDrift_90, MAPLowDrift_90) = 5 readings
Total Readings Stored: EXACTLY 10 readings.
"""

from __future__ import annotations

import datetime
import json
import math
import sys
from pathlib import Path
from typing import Any
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import SAMPLE_SEQUENCES_PATH
from backend.services.physical_units import DIESEL_PHYSICAL_CALIBRATION, ACTIVE_SIGNALS as SIGNALS

LIVE_BASE = "https://autoguard-ai-backend-h74t.onrender.com/api/v1"
ENGINE_ID = "DUAL-MODE-FINAL-TEST-01"


def to_physical(z_dict: dict[str, float]) -> dict[str, float]:
    phys = {}
    for s in SIGNALS:
        cal = DIESEL_PHYSICAL_CALIBRATION[s]
        if s == "EGR_position_desired":
            phys[s] = round(float(z_dict[s]), 2)
        else:
            phys[s] = round(float(z_dict[s]) * cal["std"] + cal["mean"], 2)
    return phys


def to_physical_unrounded(z_dict: dict[str, float]) -> dict[str, float]:
    phys = {}
    for s in SIGNALS:
        cal = DIESEL_PHYSICAL_CALIBRATION[s]
        if s == "EGR_position_desired":
            phys[s] = float(z_dict[s])
        else:
            phys[s] = float(z_dict[s]) * cal["std"] + cal["mean"]
    return phys


def execute():
    session = requests.Session()
    session.headers.update({"User-Agent": "AutoGuard-Final10Verification/2.0"})

    print("=" * 70)
    print("STEP 1: Verify Pre-Cleaned Database State for DUAL-MODE-FINAL-TEST-01")
    print("=" * 70)
    eng_res = session.get(f"{LIVE_BASE}/engines/{ENGINE_ID}").json()
    eng_data = eng_res.get("engine", eng_res)
    print(f"Engine ID: {ENGINE_ID}")
    print(f"Current Reading Count: {eng_data.get('reading_count')}")
    print(f"Current Test Count: {eng_data.get('test_count')}/20")
    assert eng_data.get("reading_count") == 0, f"Expected 0 readings, got {eng_data.get('reading_count')}"

    print("\n" * 1)
    print("=" * 70)
    print("STEP 2: Prepare 5 Matched Pairs of Genuine Dataset Test Samples")
    print("=" * 70)
    with open(SAMPLE_SEQUENCES_PATH) as f:
        samples = json.load(f)

    test_samples = [
        {
            "pair_index": 1,
            "condition_type": "Healthy",
            "actual_label": "Healthy",
            "family": "Healthy",
            "description": "Cruising Nominal Baseline Sample 1",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #1, Step 5)",
            "zscore_signals": samples["Healthy"]["steps"][5],
        },
        {
            "pair_index": 2,
            "condition_type": "Healthy",
            "actual_label": "Healthy",
            "family": "Healthy",
            "description": "Cruising Nominal Baseline Sample 2",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #1, Step 10)",
            "zscore_signals": samples["Healthy"]["steps"][10],
        },
        {
            "pair_index": 3,
            "condition_type": "Faulty",
            "actual_label": "EGVClog_30",
            "family": "EGVClog",
            "description": "EGR Valve Flow Restriction (30% Clog)",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #12, Step 9)",
            "zscore_signals": samples["EGVClog_30"]["steps"][9],
        },
        {
            "pair_index": 4,
            "condition_type": "Faulty",
            "actual_label": "MAFLowDrift_90",
            "family": "MAFLowDrift",
            "description": "Mass Air Flow Sensor Low Drift (90% Nominal Airflow)",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #4, Step 19)",
            "zscore_signals": samples["MAFLowDrift_90"]["steps"][19],
        },
        {
            "pair_index": 5,
            "condition_type": "Faulty",
            "actual_label": "MAPLowDrift_90",
            "family": "MAPLowDrift",
            "description": "Manifold Absolute Pressure Sensor Low Drift (90% Nominal Boost)",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #8, Step 5)",
            "zscore_signals": samples["MAPLowDrift_90"]["steps"][5],
        },
    ]

    for s in test_samples:
        print(f"Sample #{s['pair_index']}: {s['actual_label']} ({s['condition_type']}) - {s['description']}")

    # Base timestamp
    now = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)

    diagnostics_results = []

    print("\n" * 1)
    print("=" * 70)
    print("STEP 3: Submit 5 Physical Measurement Readings (Chronological Order)")
    print("=" * 70)

    physical_reading_ids = []
    for i, item in enumerate(test_samples):
        ts = (now + datetime.timedelta(seconds=i * 15)).isoformat()
        phys_signals = to_physical(item["zscore_signals"])
        payload = {
            "engine_id": ENGINE_ID,
            "input_mode": "physical_measurement",
            "source": f"f10_phys_{item['actual_label'].lower()[:10]}",
            "reading": {"recorded_at": ts, **phys_signals},
            "use_history_context": False,
            "save_to_history": True,
        }
        res = session.post(f"{LIVE_BASE}/predict", json=payload, timeout=45)
        assert res.status_code == 200, f"Physical predict failed for sample {i+1}: {res.text}"
        data = res.json()
        physical_reading_ids.append(data["reading_id"])

        diag_entry = {
            "reading_index": i + 1,
            "input_mode": "physical_measurement",
            "pair_index": item["pair_index"],
            "condition_type": item["condition_type"],
            "actual_label": item["actual_label"],
            "family": item["family"],
            "description": item["description"],
            "reading_id": data["reading_id"],
            "prediction_id": data["prediction_id"],
            "recorded_at": ts,
            "signals": phys_signals,
            "binary_prediction": data["condition"],
            "fault_probability": data["fault_probability"],
            "binary_threshold": data["binary_threshold"],
            "predicted_fault_class": data["predicted_fault_category"],
            "confidence": data["multiclass_confidence"],
            "is_binary_correct": (data["condition"] == "Faulty" if item["condition_type"] == "Faulty" else data["condition"] == "Healthy"),
            "is_exact_match": (data["predicted_fault_category"] == item["actual_label"]),
            "is_family_match": (
                data["predicted_fault_category"].startswith(item["family"]) or 
                data["predicted_fault_category"] == item["actual_label"] or
                (item["condition_type"] == "Healthy" and data["predicted_fault_category"] == "Healthy")
            ),
            "priority": data["priority"],
            "health_residual_norm": data["health_residual_norm"],
            "maintenance": data["maintenance"],
            "top_alternatives": data.get("top_alternatives", []),
        }
        diagnostics_results.append(diag_entry)
        print(f"Reading #{diag_entry['reading_id']} (Physical #{i+1}): {item['actual_label']}")
        print(f"  Binary: {data['condition']} (Fault Prob: {data['fault_probability']:.4%}, Thr: {data['binary_threshold']:.1%}) -> {'CORRECT' if diag_entry['is_binary_correct'] else 'WRONG'}")
        print(f"  Category: {data['predicted_fault_category']} (Conf: {data['multiclass_confidence']:.4%}) -> {'EXACT' if diag_entry['is_exact_match'] else ('FAMILY' if diag_entry['is_family_match'] else 'MISMATCH')}")
        print(f"  Priority: {data['priority']} | Residual Norm: {data['health_residual_norm']:.4f}")

    print("\n" * 1)
    print("=" * 70)
    print("STEP 4: Submit 5 Standardized Z-Score Readings (Chronological Order)")
    print("=" * 70)

    zscore_reading_ids = []
    for i, item in enumerate(test_samples):
        ts = (now + datetime.timedelta(seconds=(i + 5) * 15)).isoformat()
        z_signals = item["zscore_signals"]
        payload = {
            "engine_id": ENGINE_ID,
            "input_mode": "standardized_zscore",
            "source": f"f10_stan_{item['actual_label'].lower()[:10]}",
            "reading": {"recorded_at": ts, **z_signals},
            "use_history_context": False,
            "save_to_history": True,
        }
        res = session.post(f"{LIVE_BASE}/predict", json=payload, timeout=45)
        assert res.status_code == 200, f"Z-score predict failed for sample {i+1}: {res.text}"
        data = res.json()
        zscore_reading_ids.append(data["reading_id"])

        diag_entry = {
            "reading_index": i + 6,
            "input_mode": "standardized_zscore",
            "pair_index": item["pair_index"],
            "condition_type": item["condition_type"],
            "actual_label": item["actual_label"],
            "family": item["family"],
            "description": item["description"],
            "reading_id": data["reading_id"],
            "prediction_id": data["prediction_id"],
            "recorded_at": ts,
            "signals": z_signals,
            "binary_prediction": data["condition"],
            "fault_probability": data["fault_probability"],
            "binary_threshold": data["binary_threshold"],
            "predicted_fault_class": data["predicted_fault_category"],
            "confidence": data["multiclass_confidence"],
            "is_binary_correct": (data["condition"] == "Faulty" if item["condition_type"] == "Faulty" else data["condition"] == "Healthy"),
            "is_exact_match": (data["predicted_fault_category"] == item["actual_label"]),
            "is_family_match": (
                data["predicted_fault_category"].startswith(item["family"]) or 
                data["predicted_fault_category"] == item["actual_label"] or
                (item["condition_type"] == "Healthy" and data["predicted_fault_category"] == "Healthy")
            ),
            "priority": data["priority"],
            "health_residual_norm": data["health_residual_norm"],
            "maintenance": data["maintenance"],
            "top_alternatives": data.get("top_alternatives", []),
        }
        diagnostics_results.append(diag_entry)
        print(f"Reading #{diag_entry['reading_id']} (Z-Score #{i+1}): {item['actual_label']}")
        print(f"  Binary: {data['condition']} (Fault Prob: {data['fault_probability']:.4%}, Thr: {data['binary_threshold']:.1%}) -> {'CORRECT' if diag_entry['is_binary_correct'] else 'WRONG'}")
        print(f"  Category: {data['predicted_fault_category']} (Conf: {data['multiclass_confidence']:.4%}) -> {'EXACT' if diag_entry['is_exact_match'] else ('FAMILY' if diag_entry['is_family_match'] else 'MISMATCH')}")
        print(f"  Priority: {data['priority']} | Residual Norm: {data['health_residual_norm']:.4f}")

    print("\n" * 1)
    print("=" * 70)
    print("STEP 5: Future Forecasting Execution & Verification")
    print("=" * 70)

    # 1. Physical mode forecast using stored history (5 readings: 2 healthy + 3 faulty)
    phys_fc_payload = {
        "engine_id": ENGINE_ID,
        "input_mode": "physical_measurement",
        "save_to_history": True,
    }
    phys_fc_res = session.post(f"{LIVE_BASE}/forecast", json=phys_fc_payload, timeout=45)
    assert phys_fc_res.status_code == 200, f"Physical forecast failed: {phys_fc_res.text}"
    phys_fc_data = phys_fc_res.json()
    print(f"Physical Mode Forecast ID: {phys_fc_data.get('forecast_id')}")
    print(f"Physical Mode Readings Used: {phys_fc_data.get('reading_ids_used')} (Expected: {physical_reading_ids})")
    assert phys_fc_data.get("reading_ids_used") == physical_reading_ids, "Physical forecast did not use exact 5 physical readings!"

    # 2. Z-score mode forecast using stored history (5 readings: 2 healthy + 3 faulty)
    z_fc_payload = {
        "engine_id": ENGINE_ID,
        "input_mode": "standardized_zscore",
        "save_to_history": True,
    }
    z_fc_res = session.post(f"{LIVE_BASE}/forecast", json=z_fc_payload, timeout=45)
    assert z_fc_res.status_code == 200, f"Z-score forecast failed: {z_fc_res.text}"
    z_fc_data = z_fc_res.json()
    print(f"Z-Score Mode Forecast ID: {z_fc_data.get('forecast_id')}")
    print(f"Z-Score Mode Readings Used: {z_fc_data.get('reading_ids_used')} (Expected: {zscore_reading_ids})")
    assert z_fc_data.get("reading_ids_used") == zscore_reading_ids, "Z-score forecast did not use exact 5 z-score readings!"

    # Check validity of forecasts (all 17 sensors, 4 horizons, no NaNs)
    horizons = ["+1 step", "+3 steps", "+5 steps", "+10 steps"]
    for mode_name, fc_result in [("Physical", phys_fc_data["physical_forecasts"]), ("Z-Score", z_fc_data["forecasts"])]:
        for h in horizons:
            assert h in fc_result, f"Horizon {h} missing in {mode_name} forecast"
            h_data = fc_result[h]
            for s in SIGNALS:
                assert s in h_data, f"Signal {s} missing in {mode_name} {h}"
                val = h_data[s]
                assert not math.isnan(val) and not math.isinf(val), f"Invalid numeric value {val} for {s} in {mode_name} {h}"

    print("Both Physical and Z-Score forecasts validated: 17 sensors across 4 horizons, 0 NaNs/Infinities.")

    # Convert Z-Score forecasts to physical units for direct comparison
    z_converted_to_physical = {}
    for h in horizons:
        z_converted_to_physical[h] = to_physical_unrounded(z_fc_data["forecasts"][h])

    # Calculate per-sensor and per-horizon differences
    forecast_comparison = {}
    for h in horizons:
        forecast_comparison[h] = {}
        for s in SIGNALS:
            p_val = phys_fc_data["physical_forecasts"][h][s]
            z_conv_val = z_converted_to_physical[h][s]
            diff = abs(p_val - z_conv_val)
            pct = (diff / abs(p_val) * 100.0) if abs(p_val) > 1e-6 else 0.0
            forecast_comparison[h][s] = {
                "physical_forecast": round(p_val, 2),
                "zscore_converted_forecast": round(z_conv_val, 2),
                "absolute_difference": round(diff, 4),
                "relative_difference_pct": round(pct, 4),
            }

    print("\n" * 1)
    print("=" * 70)
    print("STEP 6: Audit Final Database Record Count & State")
    print("=" * 70)
    stream_res = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=50").json()
    stored_readings = stream_res.get("readings", [])
    total_stored = stream_res.get("total_stored", len(stored_readings))
    print(f"Total Stored Readings for {ENGINE_ID}: {total_stored} (Expected: EXACTLY 10)")
    assert total_stored == 10, f"Expected exactly 10 readings in database, found {total_stored}!"

    eng_final = session.get(f"{LIVE_BASE}/engines/{ENGINE_ID}").json()
    eng_final_data = eng_final.get("engine", eng_final)
    print(f"Final Reading Count: {eng_final_data.get('reading_count')}")
    print(f"Final Test Count: {eng_final_data.get('test_count')}/20")
    print(f"Tests Remaining: {eng_final_data.get('tests_remaining')}")
    assert eng_final_data.get("reading_count") == 10, f"Expected engine reading_count == 10, got {eng_final_data.get('reading_count')}"

    # Compile comprehensive final results
    final_output = {
        "engine_id": ENGINE_ID,
        "execution_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "total_test_readings": 10,
        "physical_reading_ids": physical_reading_ids,
        "zscore_reading_ids": zscore_reading_ids,
        "diagnostics": diagnostics_results,
        "forecasting": {
            "physical_mode": {
                "forecast_id": phys_fc_data.get("forecast_id"),
                "reading_ids_used": phys_fc_data.get("reading_ids_used"),
                "horizons": phys_fc_data.get("horizons"),
                "physical_forecasts": phys_fc_data.get("physical_forecasts"),
                "projected_fault_risk": phys_fc_data.get("projected_fault_risk"),
                "warnings": phys_fc_data.get("warnings"),
            },
            "zscore_mode": {
                "forecast_id": z_fc_data.get("forecast_id"),
                "reading_ids_used": z_fc_data.get("reading_ids_used"),
                "horizons": z_fc_data.get("horizons"),
                "forecasts": z_fc_data.get("forecasts"),
                "projected_fault_risk": z_fc_data.get("projected_fault_risk"),
                "warnings": z_fc_data.get("warnings"),
            },
            "comparison": forecast_comparison,
            "window_characteristic": "Mixed 5-reading sequence: 2 Healthy (nominal baseline) followed by 3 Faulty (cascading subsystem anomalies). Forecast models system inertia across transition.",
        },
        "database_audit": {
            "reading_count": eng_final_data.get("reading_count"),
            "test_count": eng_final_data.get("test_count"),
            "tests_remaining": eng_final_data.get("tests_remaining"),
            "max_tests_limit": eng_final_data.get("max_tests_limit"),
        },
    }

    out_file = Path("tests/final_10_verification_results.json")
    with open(out_file, "w") as f:
        json.dump(final_output, f, indent=2)

    print(f"\nAll verification results saved to {out_file}")
    print("Verification successfully completed with 0 errors!")


if __name__ == "__main__":
    execute()
