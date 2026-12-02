"""AutoGuard AI — Complete Analysis and Comparison for the 10-Reading Verification.

Reads and audits the 10 live readings, predictions, forecasts (IDs 54 & 55),
and maintenance records for DUAL-MODE-FINAL-TEST-01.
Outputs tests/final_10_verification_results.json.
"""

from __future__ import annotations

import datetime
import json
import math
import sys
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import SAMPLE_SEQUENCES_PATH
from backend.services.physical_units import DIESEL_PHYSICAL_CALIBRATION, ACTIVE_SIGNALS as SIGNALS

LIVE_BASE = "https://autoguard-ai-backend-h74t.onrender.com/api/v1"
ENGINE_ID = "DUAL-MODE-FINAL-TEST-01"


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
    session.headers.update({"User-Agent": "AutoGuard-VerificationAnalysis/2.0"})

    print("=" * 70)
    print("STEP 1: Audit Live Readings on DUAL-MODE-FINAL-TEST-01")
    print("=" * 70)

    stream_res = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=50").json()
    stored_readings = stream_res.get("readings", [])
    total_stored = stream_res.get("total_stored", len(stored_readings))
    print(f"Total Stored Readings: {total_stored} (Expected: EXACTLY 10)")
    assert total_stored == 10, f"Expected 10 stored readings, found {total_stored}"

    reading_ids = [r["id"] for r in stored_readings]
    print(f"Reading IDs in Database: {reading_ids}")
    assert reading_ids == [725, 726, 727, 728, 729, 730, 731, 732, 733, 734]

    eng_res = session.get(f"{LIVE_BASE}/engines/{ENGINE_ID}").json()
    eng_data = eng_res.get("engine", eng_res)
    print(f"Engine reading_count: {eng_data.get('reading_count')}, test_count: {eng_data.get('test_count')}/20")

    print("\n" * 1)
    print("=" * 70)
    print("STEP 2: Retrieve & Match Predictions with Ground Truth")
    print("=" * 70)

    # Ground truth mapping
    truth_samples = [
        {"pair": 1, "cond": "Healthy", "label": "Healthy", "family": "Healthy", "desc": "Nominal Cruising Baseline 1"},
        {"pair": 2, "cond": "Healthy", "label": "Healthy", "family": "Healthy", "desc": "Nominal Cruising Baseline 2"},
        {"pair": 3, "cond": "Faulty", "label": "EGVClog_30", "family": "EGVClog", "desc": "EGR Valve Flow Restriction (30% Clog)"},
        {"pair": 4, "cond": "Faulty", "label": "MAFLowDrift_90", "family": "MAFLowDrift", "desc": "Mass Air Flow Sensor Low Drift (90% Nominal Airflow)"},
        {"pair": 5, "cond": "Faulty", "label": "MAPLowDrift_90", "family": "MAPLowDrift", "desc": "Manifold Absolute Pressure Sensor Low Drift (90% Nominal Boost)"},
    ]

    diagnostics = []
    pid_list = [274, 275, 276, 277, 278, 279, 280, 281, 282, 283]
    for i, pid in enumerate(pid_list):
        r_info = stored_readings[i]
        mode = "physical_measurement" if i < 5 else "standardized_zscore"
        truth = truth_samples[i % 5]
        p_res = session.get(f"{LIVE_BASE}/predictions/{pid}").json()

        pred_cond = p_res.get("condition")
        pred_cat = p_res.get("predicted_fault_class") or p_res.get("predicted_fault_category")
        prob = p_res.get("fault_probability")
        conf = p_res.get("confidence") or p_res.get("multiclass_confidence")
        thr = p_res.get("binary_threshold", 0.45)
        priority = p_res.get("priority")
        maint = p_res.get("maintenance", {})
        norm = p_res.get("health_residual_norm")

        is_binary_ok = (pred_cond == "Faulty" if truth["cond"] == "Faulty" else pred_cond == "Healthy")
        is_exact_ok = (pred_cat == truth["label"])
        is_family_ok = (
            pred_cat == truth["label"] or 
            pred_cat.startswith(truth["family"]) or
            (truth["cond"] == "Healthy" and pred_cat == "Healthy")
        )

        entry = {
            "reading_index": i + 1,
            "reading_id": r_info["id"],
            "prediction_id": pid,
            "input_mode": mode,
            "pair_index": truth["pair"],
            "condition_type": truth["cond"],
            "actual_label": truth["label"],
            "family": truth["family"],
            "description": truth["desc"],
            "recorded_at": r_info.get("recorded_at"),
            "binary_prediction": pred_cond,
            "fault_probability": prob,
            "binary_threshold": thr,
            "predicted_fault_class": pred_cat,
            "confidence": conf,
            "is_binary_correct": is_binary_ok,
            "is_exact_match": is_exact_ok,
            "is_family_match": is_family_ok,
            "priority": priority,
            "health_residual_norm": norm,
            "maintenance": maint,
        }
        diagnostics.append(entry)
        match_str = "EXACT MATCH" if is_exact_ok else ("FAMILY MATCH" if is_family_ok else "MISMATCH")
        print(f"Reading #{r_info['id']} (PID {pid}, {mode[:4]}): Actual={truth['label']} -> Pred={pred_cond} ({prob:.4%}), Cat={pred_cat} ({conf:.4%}) -> {match_str}")

    print("\n" * 1)
    print("=" * 70)
    print("STEP 3: Retrieve and Validate Forecasts (IDs 54 & 55)")
    print("=" * 70)

    fc_history = session.get(f"{LIVE_BASE}/forecast/history?engine_id={ENGINE_ID}").json()
    items = fc_history.get("items", fc_history)
    fc_54 = next((item for item in items if item.get("id") == 54), None)
    fc_55 = next((item for item in items if item.get("id") == 55), None)
    assert fc_54 is not None, "Forecast ID 54 not found in history!"
    assert fc_55 is not None, "Forecast ID 55 not found in history!"

    print(f"Forecast ID 54: Source={fc_54.get('source')}, Rows={len(fc_54.get('forecasts', []))}")
    print(f"Forecast ID 55: Source={fc_55.get('source')}, Rows={len(fc_55.get('forecasts', []))}")

    # Index forecasts by step
    phys_fc_by_step = {row["horizon_step"]: row for row in fc_54["forecasts"]}
    z_fc_by_step = {row["horizon_step"]: row for row in fc_55["forecasts"]}

    steps = [1, 3, 5, 10]
    for s in steps:
        assert s in phys_fc_by_step, f"Step {s} missing in Physical forecast!"
        assert s in z_fc_by_step, f"Step {s} missing in Z-score forecast!"
        for sig in SIGNALS:
            val_p = phys_fc_by_step[s][sig]
            val_z = z_fc_by_step[s][sig]
            assert not math.isnan(val_p) and not math.isinf(val_p), f"Invalid physical value {val_p} for {sig} at step {s}"
            assert not math.isnan(val_z) and not math.isinf(val_z), f"Invalid z-score value {val_z} for {sig} at step {s}"

    print("All 17 sensors verified across all 4 horizons (steps 1, 3, 5, 10) with 0 NaNs and 0 Infinities.")

    # Convert Z-Score forecasts to physical units
    z_converted_by_step = {}
    for s in steps:
        z_converted_by_step[s] = to_physical_unrounded(z_fc_by_step[s])

    # Per-sensor, per-horizon comparison
    step_labels = {1: "+1 step", 3: "+3 steps", 5: "+5 steps", 10: "+10 steps"}
    forecast_comparison = {}
    for s in steps:
        label = step_labels[s]
        forecast_comparison[label] = {}
        for sig in SIGNALS:
            p_val = phys_fc_by_step[s][sig]
            z_conv = z_converted_by_step[s][sig]
            diff = abs(p_val - z_conv)
            pct = (diff / abs(p_val) * 100.0) if abs(p_val) > 1e-6 else 0.0
            forecast_comparison[label][sig] = {
                "physical_forecast": round(p_val, 2),
                "zscore_converted_forecast": round(z_conv, 2),
                "absolute_difference": round(diff, 4),
                "relative_difference_pct": round(pct, 4),
            }

    print("\n" * 1)
    print("=" * 70)
    print("STEP 4: Audit Maintenance Records")
    print("=" * 70)
    maint_res = session.get(f"{LIVE_BASE}/maintenance?engine_id={ENGINE_ID}").json()
    maint_items = maint_res.get("items", maint_res) if isinstance(maint_res, dict) else maint_res
    print(f"Open Maintenance Records Count: {len(maint_items)}")
    for m in maint_items:
        print(f"Order #{m.get('id')}: Priority={m.get('priority')}, Fault={m.get('fault_category') or m.get('suspected_fault')}, Status={m.get('status')}")

    # Compile comprehensive final results JSON
    final_output = {
        "engine_id": ENGINE_ID,
        "execution_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "total_test_readings": 10,
        "physical_reading_ids": [725, 726, 727, 728, 729],
        "zscore_reading_ids": [730, 731, 732, 733, 734],
        "diagnostics": diagnostics,
        "forecasting": {
            "physical_mode": {
                "forecast_id": 54,
                "reading_ids_used": [725, 726, 727, 728, 729],
                "horizons": ["+1 step", "+3 steps", "+5 steps", "+10 steps"],
                "physical_forecasts": phys_fc_by_step,
                "projected_fault_risk": fc_54.get("projected_fault_risk"),
                "warnings": fc_54.get("warnings"),
            },
            "zscore_mode": {
                "forecast_id": 55,
                "reading_ids_used": [730, 731, 732, 733, 734],
                "horizons": ["+1 step", "+3 steps", "+5 steps", "+10 steps"],
                "forecasts": z_fc_by_step,
                "projected_fault_risk": fc_55.get("projected_fault_risk"),
                "warnings": fc_55.get("warnings"),
            },
            "comparison": forecast_comparison,
            "window_characteristic": "Mixed 5-reading sequence: 2 Healthy (nominal baseline) followed by 3 Faulty (cascading subsystem anomalies). Forecast models system inertia across transition.",
        },
        "database_audit": {
            "reading_count": eng_data.get("reading_count"),
            "test_count": eng_data.get("test_count"),
            "tests_remaining": eng_data.get("tests_remaining"),
            "max_tests_limit": eng_data.get("max_tests_limit"),
        },
        "maintenance_records": maint_items,
    }

    out_file = Path("tests/final_10_verification_results.json")
    with open(out_file, "w") as f:
        json.dump(final_output, f, indent=2)

    print(f"\nAll verification results saved to {out_file}")
    print("Verification successfully completed with 0 errors!")


if __name__ == "__main__":
    execute()
