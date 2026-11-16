"""AutoGuard AI V2 - Comprehensive Real-Input, Manual-Input & Maintenance Validator.

Tests the frozen v2 models and FastAPI backend end-to-end against:
1. Labelled untouched test-split records across ALL 10 fault classes & RPM regimes
   (both 15-step historical sequences and isolated 1-row snapshots).
2. Genuinely manually entered sensor readings (Healthy, perturbed MAF/MAP/EGR,
   ExPrs alias + unsupported channels, out-of-range physical RPM, invalid NaN).
3. Predictive maintenance domain alignment, priority justification, conflict safety,
   evidence warnings, SQLite persistence, and technician status updates.
4. Multi-horizon forecasting (+1, +3, +5, +10) & Digital Twin subsystem derivation.

Strictly NEVER uses test labels as inputs and NEVER tunes models/thresholds on test data.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import create_app
from backend.services.model_service import ModelService
from preprocessing.feature_engineering_v2 import SIGNALS

ARTIFACT_DIR = ROOT / "artifacts"
FEATURES_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"

EXPECTED_DOMAIN_KEYWORDS = {
    "Healthy": ("no corrective", "normal", "routine", "monitor"),
    "EGVClog": ("egr", "nox", "tempegr", "cooler", "valve", "throttle"),
    "MAFLowDrift": ("maf", "mass air flow", "intake", "airflow"),
    "MAPLowDrift": ("map", "manifold absolute pressure", "boost", "charge air", "turbo"),
    "Undifferentiated": ("highest-residual", "top deviating", "sequential", "anomaly"),
}


def check_maintenance_domain_alignment(
    ground_truth: str,
    condition: str,
    mc_pred: str,
    maint: dict[str, Any],
) -> tuple[bool, str]:
    text = (
        f"{maint['suspected_fault']} {maint['recommended_inspection']} "
        f"{' '.join(maint['suggested_actions'])}"
    ).lower()

    if condition == "Healthy" and mc_pred == "Healthy":
        ok = maint["priority"] in ("Low", "Medium") and any(
            kw in text for kw in EXPECTED_DOMAIN_KEYWORDS["Healthy"]
        )
        return ok, "Healthy_baseline_ok" if ok else "Unexpected_repair_on_Healthy"

    if condition == "Healthy" and mc_pred != "Healthy":
        # Reverse conflict safeguard: must NOT assign Critical and must say unconfirmed/conflicting
        ok = maint["priority"] in ("Low", "Medium") and "unconfirmed" in maint["suspected_fault"].lower()
        return ok, "Reverse_conflict_safe" if ok else f"Unsafe_priority_{maint['priority']}"

    if condition == "Faulty" and mc_pred == "Healthy":
        ok = "undifferentiated" in maint["suspected_fault"].lower() and any(
            kw in text for kw in EXPECTED_DOMAIN_KEYWORDS["Undifferentiated"]
        )
        return ok, "Binary_anomaly_safe" if ok else "Missing_undifferentiated_guidance"

    prefix = next((p for p in ("EGVClog", "MAFLowDrift", "MAPLowDrift") if mc_pred.startswith(p)), None)
    if prefix:
        ok = any(kw in text for kw in EXPECTED_DOMAIN_KEYWORDS[prefix])
        return ok, f"Aligned_{prefix}" if ok else f"Misaligned_{prefix}"
    return False, "Unknown_fault_mapping"


def build_manual_test_cases() -> list[dict[str, Any]]:
    cruising_base = {
        "TempEGR": 0.45,
        "HPCInPrs": 0.35,
        "EngRPM": 0.60,
        "CACOutTemp": 0.30,
        "MAF": 0.55,
        "EngTq": 0.50,
        "O2concEx": -0.35,
        "TempCoEGR": 0.40,
        "ExTemp": 0.50,
        "InThrPos": 0.50,
        "NOxconcEx": 0.40,
        "PrsEGR": 0.45,
        "HPCOutTemp": 0.45,
        "InTemp": 0.25,
        "LPTOutTemp": 0.45,
        "MAP": 0.55,
        "EGR_position_desired": 30.0,
    }
    idle_nominal = {k: (22.84 if k == "EGR_position_desired" else 0.0) for k in SIGNALS}

    maf_perturbed = dict(cruising_base)
    maf_perturbed["MAF"] = -1.80
    maf_perturbed["O2concEx"] = 0.85

    map_perturbed = dict(cruising_base)
    map_perturbed["MAP"] = -1.85
    map_perturbed["HPCInPrs"] = 0.40

    egr_perturbed = dict(cruising_base)
    egr_perturbed["EGR_position_desired"] = 45.0
    egr_perturbed["TempEGR"] = -0.90
    egr_perturbed["TempCoEGR"] = -0.75
    egr_perturbed["PrsEGR"] = -0.50
    egr_perturbed["NOxconcEx"] = 1.90

    unsupported_alias_case = dict(cruising_base)
    unsupported_alias_case["ExPrs"] = unsupported_alias_case.pop("PrsEGR")
    unsupported_alias_case["CHT"] = 195.0
    unsupported_alias_case["FuelFlow"] = 8.4
    unsupported_alias_case["OilTemp"] = 92.0
    unsupported_alias_case["OilPrs"] = 44.0
    unsupported_alias_case["Vibration"] = 0.55
    unsupported_alias_case["BatteryVoltage"] = 13.9
    unsupported_alias_case["AlternatorCurrent"] = 48.0

    wrong_unit_rpm = dict(cruising_base)
    wrong_unit_rpm["EngRPM"] = 2400.0

    return [
        {"name": "manual_idle_nominal", "expected_behavior": "Healthy nominal", "payload": idle_nominal},
        {"name": "manual_cruising_healthy", "expected_behavior": "Healthy cruise", "payload": cruising_base},
        {"name": "manual_perturbed_maf_drop", "expected_behavior": "Detect MAF/airflow anomaly", "payload": maf_perturbed},
        {"name": "manual_perturbed_map_drop", "expected_behavior": "Detect MAP/boost anomaly", "payload": map_perturbed},
        {"name": "manual_perturbed_egr_clog", "expected_behavior": "Detect EGR/NOx anomaly", "payload": egr_perturbed},
        {"name": "manual_exprs_alias_and_unsupported", "expected_behavior": "Accept ExPrs alias & ignore unsupported channels cleanly", "payload": unsupported_alias_case},
        {"name": "manual_wrong_unit_physical_rpm", "expected_behavior": "Emit out-of-range warning and block Critical escalation", "payload": wrong_unit_rpm},
    ]


def main() -> None:
    print("=" * 75)
    print("AUTOGUARD AI V2 - COMPREHENSIVE BACKEND REAL-INPUT & MAINTENANCE AUDIT")
    print("=" * 75)

    df = pd.read_parquet(FEATURES_PATH)
    test_df = df[df["split"] == "test"]

    ml = ModelService()
    ml.load()

    tmp_dir = Path(tempfile.mkdtemp())
    app = create_app(db_path=tmp_dir / "e2e_audit_v2.db", preload_models=False, model_service=ml)

    # Select 63 real test-set cases across all 10 classes & RPM regimes (early/mid/late)
    dataset_cases = []
    for cls_name in sorted(test_df["fault_type"].unique()):
        sub = test_df[test_df["fault_type"] == cls_name]
        for rid in sorted(sub["recording_id"].unique())[:2]:
            rec = sub[sub["recording_id"] == rid].reset_index(drop=True)
            for tag, frac in [("early_low", 0.15), ("mid", 0.50), ("late_high", 0.85)]:
                end_idx = min(len(rec) - 1, max(15, int(len(rec) * frac)))
                seq_df = rec.iloc[end_idx - 14 : end_idx + 1]
                dataset_cases.append({
                    "case_id": f"{cls_name}_rid{rid}_{tag}",
                    "ground_truth": str(cls_name),
                    "drive_cycle": str(rec["drive_cycle"].iloc[0]),
                    "regime": tag,
                    "seq": [{c: round(float(r[c]), 6) for c in SIGNALS} for _, r in seq_df.iterrows()],
                })

    for cyc in ("Cycle_US06m", "Cycle_WLTC", "Cycle_RDE_Aachen"):
        rec = test_df[(test_df["fault_type"] == "Healthy") & (test_df["drive_cycle"] == cyc)].reset_index(drop=True)
        end_idx = min(len(rec) - 1, int(len(rec) * 0.6))
        seq_df = rec.iloc[end_idx - 14 : end_idx + 1]
        dataset_cases.append({
            "case_id": f"Healthy_{cyc}",
            "ground_truth": "Healthy",
            "drive_cycle": cyc,
            "regime": "cycle_variety",
            "seq": [{c: round(float(r[c]), 6) for c in SIGNALS} for _, r in seq_df.iterrows()],
        })

    records_csv = []
    summary: dict[str, Any] = {"dataset_modes": {}, "manual_cases": [], "workflow_checks": {}}

    with TestClient(app) as client:
        for mode in ("sequence_15", "single_snapshot"):
            bin_ok = 0
            mc_ok = 0
            maint_ok = 0
            fn_count = 0
            fp_count = 0
            per_class_stats: dict[str, dict[str, Any]] = {}

            for idx, case in enumerate(dataset_cases):
                eid = f"E2E-{mode}-{idx}"
                persist = (mode == "sequence_15" and idx < 20)
                payload = (
                    {"engine_id": eid, "sequence": case["seq"], "save_to_history": persist}
                    if mode == "sequence_15"
                    else {
                        "engine_id": eid,
                        "reading": case["seq"][-1],
                        "use_history_context": False,
                        "save_to_history": False,
                    }
                )
                t0 = time.perf_counter()
                r = client.post("/api/v1/predict", json=payload)
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                assert r.status_code == 200, r.text
                d = r.json()

                gt = case["ground_truth"]
                gt_bin = "Healthy" if gt == "Healthy" else "Faulty"
                pred_bin = d["condition"]
                pred_mc = d["predicted_fault_category"]
                b_hit = pred_bin == gt_bin
                m_hit = pred_mc == gt
                bin_ok += int(b_hit)
                mc_ok += int(m_hit)
                if gt_bin == "Faulty" and pred_bin == "Healthy":
                    fn_count += 1
                elif gt_bin == "Healthy" and pred_bin == "Faulty":
                    fp_count += 1

                aligned, align_note = check_maintenance_domain_alignment(gt, pred_bin, pred_mc, d["maintenance"])
                maint_ok += int(aligned)

                st = per_class_stats.setdefault(gt, {"n": 0, "binary_correct": 0, "multiclass_correct": 0, "maint_aligned": 0})
                st["n"] += 1
                st["binary_correct"] += int(b_hit)
                st["multiclass_correct"] += int(m_hit)
                st["maint_aligned"] += int(aligned)

                last_sig = case["seq"][-1]
                records_csv.append({
                    "mode": mode,
                    "case_id": case["case_id"],
                    "drive_cycle": case["drive_cycle"],
                    "regime": case["regime"],
                    "ground_truth": gt,
                    "EngRPM": last_sig["EngRPM"],
                    "MAF": last_sig["MAF"],
                    "MAP": last_sig["MAP"],
                    "TempEGR": last_sig["TempEGR"],
                    "PrsEGR": last_sig["PrsEGR"],
                    "EGR_position_desired": last_sig["EGR_position_desired"],
                    "binary_prediction": pred_bin,
                    "fault_probability": d["fault_probability"],
                    "multiclass_prediction": pred_mc,
                    "multiclass_confidence": d["multiclass_confidence"],
                    "binary_correct": b_hit,
                    "multiclass_correct": m_hit,
                    "health_residual_norm": d["health_residual_norm"],
                    "maintenance_priority": d["priority"],
                    "suspected_fault": d["maintenance"]["suspected_fault"],
                    "maint_aligned": aligned,
                    "maint_note": align_note,
                    "ticket_created": d["maintenance_ticket_id"] is not None,
                    "evidence_warnings_count": len(d["maintenance"]["evidence_warnings"]),
                    "api_roundtrip_ms": elapsed_ms,
                })

            summary["dataset_modes"][mode] = {
                "total_cases": len(dataset_cases),
                "binary_correct": bin_ok,
                "binary_accuracy": round(bin_ok / len(dataset_cases), 4),
                "multiclass_correct": mc_ok,
                "multiclass_accuracy": round(mc_ok / len(dataset_cases), 4),
                "false_negatives_fault_as_healthy": fn_count,
                "false_positives_healthy_as_fault": fp_count,
                "maintenance_aligned_count": maint_ok,
                "per_class": per_class_stats,
            }
            print(
                f"[{mode}] Binary={bin_ok}/{len(dataset_cases)} ({bin_ok/len(dataset_cases)*100:.1f}%) | "
                f"MC={mc_ok}/{len(dataset_cases)} ({mc_ok/len(dataset_cases)*100:.1f}%) | "
                f"FN={fn_count}, FP={fp_count} | MaintAligned={maint_ok}/{len(dataset_cases)}"
            )

        # Manual sensor input suite
        print("\n=== MANUAL SENSOR INPUT TESTS ===")
        for mcase in build_manual_test_cases():
            t0 = time.perf_counter()
            r = client.post(
                "/api/v1/predict",
                json={
                    "engine_id": f"MAN-{mcase['name']}",
                    "reading": mcase["payload"],
                    "use_history_context": False,
                    "save_to_history": True,
                },
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            assert r.status_code == 200, r.text
            d = r.json()
            entry = {
                "name": mcase["name"],
                "expected_behavior": mcase["expected_behavior"],
                "binary_prediction": d["condition"],
                "fault_probability": d["fault_probability"],
                "multiclass_prediction": d["predicted_fault_category"],
                "multiclass_confidence": d["multiclass_confidence"],
                "top_residuals_z": d["top_sensor_residuals_z"],
                "health_residual_norm": d["health_residual_norm"],
                "priority": d["priority"],
                "suspected_fault": d["maintenance"]["suspected_fault"],
                "evidence_warnings": d["maintenance"]["evidence_warnings"],
                "range_warnings": d["range_warnings"],
                "ignored_unsupported_fields": d["ignored_unsupported_fields"],
                "api_roundtrip_ms": elapsed_ms,
            }
            summary["manual_cases"].append(entry)
            print(
                f"  {mcase['name']:36s} -> Bin={d['condition']:7s} ({d['fault_probability']:.3f}) | "
                f"MC={d['predicted_fault_category']:14s} | Prio={d['priority']:8s} | TopRes={list(d['top_sensor_residuals_z'].items())[:2]}"
            )

        # Forecast, Digital Twin & Maintenance Workflow Checks
        fc_seq = dataset_cases[0]["seq"]
        r_fc = client.post("/api/v1/forecast", json={"engine_id": "E2E-sequence_15-0", "sequence": fc_seq})
        r_twin = client.get("/api/v1/digital-twin/E2E-sequence_15-0")
        r_maint_list = client.get("/api/v1/maintenance?limit=50")
        maint_items = r_maint_list.json()["items"]
        assert len(maint_items) > 0
        first_ticket_id = maint_items[0]["id"]
        r_patch = client.patch(
            f"/api/v1/maintenance/{first_ticket_id}",
            json={"status": "Resolved", "technician_notes": "Verified via E2E audit suite."},
        )
        r_hist = client.get("/api/v1/predictions/history?limit=100")

        summary["workflow_checks"] = {
            "forecast_status": r_fc.status_code,
            "forecast_horizons": r_fc.json()["horizons"],
            "digital_twin_overall_health": r_twin.json()["overall_health_index"],
            "digital_twin_subsystems": [
                {"id": s["subsystem_id"], "status": s["status"], "health_score": s["health_score"]}
                for s in r_twin.json()["subsystems"]
            ],
            "maintenance_update_status": r_patch.json()["record"]["status"],
            "saved_predictions_count": r_hist.json()["total"],
        }

    pd.DataFrame(records_csv).to_csv(ARTIFACT_DIR / "backend_real_input_cases_v2.csv", index=False)
    (ARTIFACT_DIR / "backend_real_input_validation_v2.json").write_text(
        json.dumps(summary, indent=4), encoding="utf-8"
    )
    print(f"\nSaved {len(records_csv)} case records to artifacts/backend_real_input_cases_v2.csv")
    print("Saved summary report to artifacts/backend_real_input_validation_v2.json")


if __name__ == "__main__":
    main()

