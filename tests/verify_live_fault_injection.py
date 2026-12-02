"""AutoGuard AI — Live Faulty Sensor Telemetry Ingestion and Diagnosis Verification.

Target Engine: DUAL-MODE-FINAL-TEST-01 (Preserving existing history)
Fault Conditions:
1. EGR Valve Clog / Restriction (EGVClog_30)
2. MAF Sensor Low Drift (MAFLowDrift_90)
Modes: Standardized Z-Score & Physical Engineering Measurements
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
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


def run_fault_injection_test() -> dict[str, Any]:
    session = requests.Session()
    session.headers.update({"User-Agent": "AutoGuard-FaultVerifier/2.0"})
    report: dict[str, Any] = {}

    print("=" * 80)
    print("AUTOGUARD AI — LIVE FAULTY SENSOR VERIFICATION ON EXISTING ENGINE")
    print(f"Target Engine: {ENGINE_ID}")
    print(f"Backend URL:   {LIVE_BASE}")
    print("=" * 80)

    # 1. Verify Backend Health
    print("\n[Step 1] Checking Backend Health...")
    health = session.get(f"{LIVE_BASE}/health", timeout=45).json()
    print(f"Status: {health['status']} · Models: {health['models_loaded']}")
    report["health"] = health

    # 2. Verify Existing Engine & Prior History (Preserving all data)
    print(f"\n[Step 2] Verifying Engine {ENGINE_ID} and existing history...")
    eng_res = session.get(f"{LIVE_BASE}/engines/{ENGINE_ID}", timeout=45).json()
    eng_info = eng_res.get("engine", eng_res)
    prior_stream = session.get(f"{LIVE_BASE}/monitoring/{ENGINE_ID}/stream?limit=50", timeout=45).json()
    prior_count = prior_stream.get("total_stored", 0)
    print(f"Engine: {eng_info.get('engine_id')} ({eng_info.get('name')})")
    print(f"Existing stored readings before test: {prior_count} (Preserved)")
    report["prior_readings_count"] = prior_count

    # 3. Load Real Labelled Fault Steps from Dataset Presets
    print("\n[Step 3] Loading Labelled Fault Telemetry from Dataset Presets...")
    with open(SAMPLE_SEQUENCES_PATH) as f:
        samples = json.load(f)

    # Select representative fault steps
    # We use step 9 from each preset, which captures clear established fault signatures
    egv_z_raw = samples["EGVClog_30"]["steps"][9]
    maf_z_raw = samples["MAFLowDrift_90"]["steps"][9]

    # Convert to Physical Units using project calibration: x_phys = z * std + mean
    def to_physical(z_dict: dict[str, float]) -> dict[str, float]:
        phys = {}
        for s in SIGNALS:
            cal = DIESEL_PHYSICAL_CALIBRATION[s]
            if s == "EGR_position_desired":
                phys[s] = round(float(z_dict[s]), 2)
            else:
                phys[s] = round(float(z_dict[s]) * cal["std"] + cal["mean"], 2)
        return phys

    egv_p_raw = to_physical(egv_z_raw)
    maf_p_raw = to_physical(maf_z_raw)

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    ts_egv = (now_utc - datetime.timedelta(seconds=40)).isoformat()
    ts_maf = now_utc.isoformat()

    fault_tests = [
        {
            "fault_label": "EGVClog_30",
            "description": "EGR Valve Restriction (30% Clog)",
            "timestamp": ts_egv,
            "zscore_signals": egv_z_raw,
            "physical_signals": egv_p_raw,
        },
        {
            "fault_label": "MAFLowDrift_90",
            "description": "Mass Air Flow Sensor Low Drift (90% Nominal)",
            "timestamp": ts_maf,
            "zscore_signals": maf_z_raw,
            "physical_signals": maf_p_raw,
        },
    ]

    # ------------------------------------------------------------------
    # Step 4: Submit Faulty Readings & Run Diagnostics for Both Modes
    # ------------------------------------------------------------------
    results: list[dict[str, Any]] = []

    for item in fault_tests:
        label = item["fault_label"]
        desc = item["description"]
        ts = item["timestamp"]
        print(f"\n--- Testing Fault Condition: {label} ({desc}) ---")

        # 4A. Test in Standardized Z-Score Mode
        z_payload = {
            "engine_id": ENGINE_ID,
            "input_mode": "standardized_zscore",
            "source": f"fault_test_{label.lower()}_zscore",
            "readings": [{"recorded_at": ts, **item["zscore_signals"]}],
            "run_prediction_on_latest": True,
        }
        res_z = session.post(f"{LIVE_BASE}/monitoring/ingest", json=z_payload, timeout=45)
        assert res_z.status_code == 200, f"Z-Score ingest failed: {res_z.text}"
        data_z = res_z.json()
        pred_z = data_z["latest_prediction"]
        rid_z = data_z["latest_reading_id"]
        maint_z = pred_z.get("maintenance", {})

        # 4B. Test in Physical Measurement Mode
        p_payload = {
            "engine_id": ENGINE_ID,
            "input_mode": "physical_measurement",
            "source": f"fault_test_{label.lower()}_physical",
            "readings": [{"recorded_at": ts, **item["physical_signals"]}],
            "run_prediction_on_latest": True,
        }
        res_p = session.post(f"{LIVE_BASE}/monitoring/ingest", json=p_payload, timeout=45)
        assert res_p.status_code == 200, f"Physical ingest failed: {res_p.text}"
        data_p = res_p.json()
        pred_p = data_p["latest_prediction"]
        rid_p = data_p["latest_reading_id"]
        maint_p = pred_p.get("maintenance", {})

        print(f"  [Z-Score Mode] Reading ID: {rid_z}")
        print(f"    Binary Condition:       {pred_z['condition']} (Fault Prob: {pred_z['fault_probability']:.4%}, Threshold: {pred_z['binary_threshold']:.1%})")
        print(f"    Multiclass Category:    {pred_z['predicted_fault_category']} (Confidence: {pred_z['multiclass_confidence']:.4%})")
        print(f"    Maintenance Priority:   {pred_z.get('priority')}")
        print(f"    Recommended Action:     {maint_z.get('what_to_inspect')}")

        print(f"  [Physical Mode] Reading ID: {rid_p}")
        print(f"    Binary Condition:       {pred_p['condition']} (Fault Prob: {pred_p['fault_probability']:.4%}, Threshold: {pred_p['binary_threshold']:.1%})")
        print(f"    Multiclass Category:    {pred_p['predicted_fault_category']} (Confidence: {pred_p['multiclass_confidence']:.4%})")
        print(f"    Maintenance Priority:   {pred_p.get('priority')}")
        print(f"    Recommended Action:     {maint_p.get('what_to_inspect')}")

        # Compare both modes
        cond_match = pred_z["condition"] == pred_p["condition"]
        cat_match = pred_z["predicted_fault_category"] == pred_p["predicted_fault_category"]
        prob_diff = abs(pred_z["fault_probability"] - pred_p["fault_probability"])
        conf_diff = abs(pred_z["multiclass_confidence"] - pred_p["multiclass_confidence"])

        print(f"  Mode Consistency: Binary Match={cond_match} · Multiclass Match={cat_match} · Prob Diff={prob_diff:.6f} · Conf Diff={conf_diff:.6f}")

        results.append({
            "actual_fault_label": label,
            "description": desc,
            "timestamp": ts,
            "zscore_reading_id": rid_z,
            "physical_reading_id": rid_p,
            "zscore_prediction": {
                "prediction_id": pred_z.get("prediction_id"),
                "ticket_id": pred_z.get("maintenance_ticket_id"),
                "condition": pred_z["condition"],
                "fault_probability": round(pred_z["fault_probability"], 6),
                "binary_threshold": pred_z["binary_threshold"],
                "predicted_fault_category": pred_z["predicted_fault_category"],
                "multiclass_confidence": round(pred_z["multiclass_confidence"], 6),
                "top_alternatives": [
                    {"label": k, "probability": v}
                    for k, v in sorted(pred_z["class_probabilities"].items(), key=lambda kv: kv[1], reverse=True)[:3]
                ],
                "priority": pred_z["priority"],
                "suspected_fault": maint_z.get("suspected_fault"),
                "what_to_inspect": maint_z.get("what_to_inspect"),
                "suggested_actions": maint_z.get("suggested_actions", []),
                "health_residual_norm": pred_z["health_residual_norm"],
                "range_warnings": pred_z.get("range_warnings", []),
            },
            "physical_prediction": {
                "prediction_id": pred_p.get("prediction_id"),
                "ticket_id": pred_p.get("maintenance_ticket_id"),
                "condition": pred_p["condition"],
                "fault_probability": round(pred_p["fault_probability"], 6),
                "binary_threshold": pred_p["binary_threshold"],
                "predicted_fault_category": pred_p["predicted_fault_category"],
                "multiclass_confidence": round(pred_p["multiclass_confidence"], 6),
                "top_alternatives": [
                    {"label": k, "probability": v}
                    for k, v in sorted(pred_p["class_probabilities"].items(), key=lambda kv: kv[1], reverse=True)[:3]
                ],
                "priority": pred_p["priority"],
                "suspected_fault": maint_p.get("suspected_fault"),
                "what_to_inspect": maint_p.get("what_to_inspect"),
                "suggested_actions": maint_p.get("suggested_actions", []),
                "health_residual_norm": pred_p["health_residual_norm"],
                "range_warnings": pred_p.get("range_warnings", []),
            },
            "mode_consistency": {
                "binary_condition_match": cond_match,
                "multiclass_category_match": cat_match,
                "fault_probability_difference": round(prob_diff, 6),
                "confidence_difference": round(conf_diff, 6),
            },
        })

    report["fault_tests"] = results

    # 5. Verify History & Maintenance Work Orders Generated
    print("\n[Step 5] Checking Live Maintenance Work Orders & History for Engine...")
    maint_res = session.get(f"{LIVE_BASE}/maintenance?engine_id={ENGINE_ID}&limit=10", timeout=45).json()
    work_orders = maint_res.get("items", [])
    print(f"Total Maintenance Work Orders recorded for {ENGINE_ID}: {len(work_orders)}")
    for wo in work_orders[:4]:
        print(f"  Ticket #{wo['id']}: [{wo['priority']}] {wo['title']} · Status: {wo['status']}")
    report["work_orders"] = work_orders

    # Save detailed JSON output
    out_path = "tests/live_fault_injection_results.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nFull fault test results saved to {out_path}")

    return report


if __name__ == "__main__":
    run_fault_injection_test()
