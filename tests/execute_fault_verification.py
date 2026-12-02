"""AutoGuard AI — Complete Fault Condition Ingestion and Diagnosis Verification.

Target Engine: DUAL-MODE-FINAL-TEST-01
Fault Conditions:
1. EGR Valve Restriction (EGVClog_30, labelled sample from Cycle_RDE_Eifel2 recording 12)
2. MAF Sensor Low Drift (MAFLowDrift_90, labelled sample from Cycle_RDE_Eifel2 recording 4)
"""

from __future__ import annotations

import datetime
import json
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


def execute():
    session = requests.Session()
    session.headers.update({"User-Agent": "AutoGuard-FaultVerifier/2.0"})
    
    with open(SAMPLE_SEQUENCES_PATH) as f:
        samples = json.load(f)

    def to_physical(z_dict):
        phys = {}
        for s in SIGNALS:
            cal = DIESEL_PHYSICAL_CALIBRATION[s]
            if s == "EGR_position_desired":
                phys[s] = round(float(z_dict[s]), 2)
            else:
                phys[s] = round(float(z_dict[s]) * cal["std"] + cal["mean"], 2)
        return phys

    # 1. Prepare fault test cases
    # EGVClog_30 (step 9) captures verified EGR restriction signature
    # MAFLowDrift_90 (step 19) captures verified 10% airflow drop signature
    fault_cases = [
        {
            "actual_fault": "EGVClog_30",
            "family": "EGVClog",
            "description": "EGR Valve Restriction (30% Clog / Passage Restriction)",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #12, Test Split)",
            "step_index": 9,
            "zscore_signals": samples["EGVClog_30"]["steps"][9],
        },
        {
            "actual_fault": "MAFLowDrift_90",
            "family": "MAFLowDrift",
            "description": "Mass Air Flow Sensor Low Drift (90% of Nominal Airflow)",
            "recording_info": "Cycle_RDE_Eifel2 (Recording #4, Test Split)",
            "step_index": 19,
            "zscore_signals": samples["MAFLowDrift_90"]["steps"][19],
        },
    ]

    results = []
    now_base = datetime.datetime.now(datetime.timezone.utc)

    for i, case in enumerate(fault_cases):
        actual = case["actual_fault"]
        family = case["family"]
        z_sigs = case["zscore_signals"]
        p_sigs = to_physical(z_sigs)
        ts = (now_base + datetime.timedelta(seconds=i * 20)).isoformat()
        
        print(f"\n=======================================================")
        print(f"Testing Fault: {actual} — {case['description']}")
        print(f"Dataset Origin: {case['recording_info']}")
        print(f"=======================================================")

        # Run diagnosis for both modes
        mode_records = {}
        for mode, sigs in [("standardized_zscore", z_sigs), ("physical_measurement", p_sigs)]:
            payload = {
                "engine_id": ENGINE_ID,
                "input_mode": mode,
                "source": f"fault_{actual.lower()}_{mode[:4]}",
                "reading": {"recorded_at": ts, **sigs},
                "use_history_context": False, # Evaluated against model's Healthy baseline
                "save_to_history": True,
            }
            res = session.post(f"{LIVE_BASE}/predict", json=payload, timeout=45)
            assert res.status_code == 200, f"Predict failed for {actual} {mode}: {res.text}"
            data = res.json()
            mode_records[mode] = data

            cond = data["condition"]
            p_fault = data["fault_probability"]
            cat = data["predicted_fault_category"]
            conf = data["multiclass_confidence"]
            priority = data["priority"]
            maint = data["maintenance"]
            norm = data["health_residual_norm"]
            pid = data.get("prediction_id")

            # Determine correctness
            is_binary_correct = cond == "Faulty"
            is_exact_class_correct = cat == actual
            is_family_correct = cat.startswith(family) or cat == actual

            print(f"[{mode}] Prediction #{pid}:")
            print(f"  Binary Condition:    {cond} (Fault Prob: {p_fault:.4%}, Thr: {data['binary_threshold']:.1%}) -> {'CORRECT' if is_binary_correct else 'INCORRECT'}")
            print(f"  Predicted Category:  {cat} (Confidence: {conf:.4%}) -> {'EXACT MATCH' if is_exact_class_correct else ('FAMILY MATCH (' + family + ')' if is_family_correct else 'MISMATCH')}")
            print(f"  Physics Residual L2: {norm:.4f} (Healthy baseline p99: 2.78)")
            print(f"  Maintenance Priority: {priority}")
            print(f"  Inspection Focus:    {maint.get('what_to_inspect')}")

        # Compare modes
        z_rec = mode_records["standardized_zscore"]
        p_rec = mode_records["physical_measurement"]

        results.append({
            "actual_fault": actual,
            "fault_family": family,
            "description": case["description"],
            "recording_origin": case["recording_info"],
            "step_index": case["step_index"],
            "zscore_telemetry": z_sigs,
            "physical_telemetry": p_sigs,
            "standardized_zscore_result": {
                "reading_id": z_rec.get("reading_id"),
                "prediction_id": z_rec.get("prediction_id"),
                "condition": z_rec["condition"],
                "fault_probability": round(z_rec["fault_probability"], 6),
                "threshold": z_rec["binary_threshold"],
                "predicted_fault_class": z_rec["predicted_fault_category"],
                "confidence": round(z_rec["multiclass_confidence"], 6),
                "is_binary_correct": z_rec["condition"] == "Faulty",
                "is_exact_match": z_rec["predicted_fault_category"] == actual,
                "is_family_match": z_rec["predicted_fault_category"].startswith(family),
                "health_residual_norm": z_rec["health_residual_norm"],
                "top_residuals": z_rec.get("top_sensor_residuals_z", {}),
                "maintenance_priority": z_rec["priority"],
                "maintenance_action": z_rec["maintenance"].get("what_to_inspect"),
                "suggested_actions": z_rec["maintenance"].get("suggested_actions", []),
                "top_alternatives": [
                    {"label": k, "probability": v}
                    for k, v in sorted(z_rec["class_probabilities"].items(), key=lambda kv: kv[1], reverse=True)[:3]
                ],
            },
            "physical_measurement_result": {
                "reading_id": p_rec.get("reading_id"),
                "prediction_id": p_rec.get("prediction_id"),
                "condition": p_rec["condition"],
                "fault_probability": round(p_rec["fault_probability"], 6),
                "threshold": p_rec["binary_threshold"],
                "predicted_fault_class": p_rec["predicted_fault_category"],
                "confidence": round(p_rec["multiclass_confidence"], 6),
                "is_binary_correct": p_rec["condition"] == "Faulty",
                "is_exact_match": p_rec["predicted_fault_category"] == actual,
                "is_family_match": p_rec["predicted_fault_category"].startswith(family),
                "health_residual_norm": p_rec["health_residual_norm"],
                "top_residuals": p_rec.get("top_sensor_residuals_z", {}),
                "maintenance_priority": p_rec["priority"],
                "maintenance_action": p_rec["maintenance"].get("what_to_inspect"),
                "suggested_actions": p_rec["maintenance"].get("suggested_actions", []),
                "top_alternatives": [
                    {"label": k, "probability": v}
                    for k, v in sorted(p_rec["class_probabilities"].items(), key=lambda kv: kv[1], reverse=True)[:3]
                ],
            },
            "mode_agreement": {
                "binary_matches": z_rec["condition"] == p_rec["condition"],
                "class_matches": z_rec["predicted_fault_category"] == p_rec["predicted_fault_category"],
                "fault_probability_difference": round(abs(z_rec["fault_probability"] - p_rec["fault_probability"]), 6),
                "confidence_difference": round(abs(z_rec["multiclass_confidence"] - p_rec["multiclass_confidence"]), 6),
            }
        })

    # Save to JSON
    out_file = "tests/fault_test_final_results.json"
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nAll fault verification results written to {out_file}")


if __name__ == "__main__":
    execute()
