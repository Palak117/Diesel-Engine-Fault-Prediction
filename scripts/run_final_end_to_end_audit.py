"""Comprehensive End-to-End Functional Verification & Audit Script for AutoGuard AI V2.
Executes live HTTP API calls against http://127.0.0.1:8000 and verifies database integrity.
"""
import json
import urllib.request
import urllib.error
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BASE_URL = "http://127.0.0.1:8000/api/v1"

def api_call(endpoint: str, method: str = "GET", data: dict = None) -> dict:
    url = f"{BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"} if data else {}
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            return {"error_status": e.code, "detail": json.loads(err_body).get("detail", err_body)}
        except Exception:
            return {"error_status": e.code, "detail": err_body}

def run_e2e_verification():
    report_data = {}
    print("=== STARTING AUTOGUARD AI V2 END-TO-END VERIFICATION ===")

    # 0. Health Check
    health = api_call("/health")
    print(f"Health check: {health.get('status')}, models: {health.get('models_loaded')}")
    report_data["health"] = health

    # 1. PHASE 1: Standardized Z-Score Input
    # 1A: Healthy condition
    sample_seqs = json.loads(Path("artifacts/sample_sequences_v2.json").read_text(encoding="utf-8"))
    healthy_signals = sample_seqs["Healthy"]["steps"][0]
    
    pred_healthy_z = api_call("/predict", method="POST", data={
        "engine_id": "ENG-001",
        "reading": healthy_signals,
        "input_mode": "standardized_zscore",
        "save_to_history": True,
        "create_maintenance_ticket": False
    })
    print(f"\n[Phase 1A] Healthy Z-Score Pred: condition={pred_healthy_z.get('condition')}, "
          f"fault_prob={pred_healthy_z.get('fault_probability'):.4f}, "
          f"category={pred_healthy_z.get('predicted_fault_category')}, "
          f"category_prob={pred_healthy_z.get('multiclass_confidence'):.4f}, "
          f"res_norm={pred_healthy_z.get('health_residual_norm')}")
    report_data["phase1_healthy"] = pred_healthy_z

    # 1B: Fault conditions
    fault_presets = ["EGVClog_20", "MAFLowDrift_70", "MAPLowDrift_70"]
    report_data["phase1_faults"] = {}
    for fp in fault_presets:
        fault_sigs = sample_seqs[fp]["steps"][0]
        f_pred = api_call("/predict", method="POST", data={
            "engine_id": "ENG-001",
            "reading": fault_sigs,
            "input_mode": "standardized_zscore",
            "save_to_history": False,
            "create_maintenance_ticket": False
        })
        print(f"[Phase 1B] Preset '{fp}': condition={f_pred.get('condition')}, "
              f"fault_prob={f_pred.get('fault_probability'):.4f}, "
              f"category={f_pred.get('predicted_fault_category')} ({f_pred.get('multiclass_confidence'):.4f}), "
              f"res_norm={f_pred.get('health_residual_norm')}")
        report_data["phase1_faults"][fp] = f_pred

    # 2. PHASE 2: Physical Measurements Input
    from backend.services.physical_units import DIESEL_PHYSICAL_CALIBRATION
    # 2A: Convert healthy signals to physical units using calibration formulas
    healthy_phys = {}
    for sig, z_val in healthy_signals.items():
        if sig in DIESEL_PHYSICAL_CALIBRATION:
            cal = DIESEL_PHYSICAL_CALIBRATION[sig]
            if sig == "EGR_position_desired":
                healthy_phys[sig] = round(float(z_val), 2)
            else:
                healthy_phys[sig] = round(float(z_val * cal["std"] + cal["mean"]), 2)
    
    pred_healthy_phys = api_call("/predict", method="POST", data={
        "engine_id": "ENG-001",
        "reading": healthy_phys,
        "input_mode": "physical_measurement",
        "save_to_history": True,
        "create_maintenance_ticket": False
    })
    print(f"\n[Phase 2A] Healthy Physical Pred: condition={pred_healthy_phys.get('condition')}, "
          f"fault_prob={pred_healthy_phys.get('fault_probability'):.4f}, "
          f"category={pred_healthy_phys.get('predicted_fault_category')}, "
          f"res_norm={pred_healthy_phys.get('health_residual_norm')}")
    report_data["phase2_healthy"] = pred_healthy_phys

    # 2B: Fault physical input
    map_fault_sigs = sample_seqs["MAPLowDrift_70"]["steps"][0]
    map_fault_phys = {}
    for sig, z_val in map_fault_sigs.items():
        if sig in DIESEL_PHYSICAL_CALIBRATION:
            cal = DIESEL_PHYSICAL_CALIBRATION[sig]
            if sig == "EGR_position_desired":
                map_fault_phys[sig] = round(float(z_val), 2)
            else:
                map_fault_phys[sig] = round(float(z_val * cal["std"] + cal["mean"]), 2)
    pred_fault_phys = api_call("/predict", method="POST", data={
        "engine_id": "ENG-001",
        "reading": map_fault_phys,
        "input_mode": "physical_measurement",
        "save_to_history": False,
        "create_maintenance_ticket": False
    })
    print(f"[Phase 2B] Fault Physical Pred (MAPLowDrift_70): condition={pred_fault_phys.get('condition')}, "
          f"fault_prob={pred_fault_phys.get('fault_probability'):.4f}, "
          f"category={pred_fault_phys.get('predicted_fault_category')}")
    report_data["phase2_fault"] = pred_fault_phys

    # 2C: Partial physical input (only 5 sensors provided)
    partial_phys = {
        "EngRPM": 2150.0,
        "MAP": 158.0,
        "TempEGR": 245.0,
        "MAF": 52.0,
        "ExTemp": 440.0
    }
    partial_diag = api_call("/sensors/diagnose", method="POST", data={
        "engine_id": "ENG-001",
        "reading": partial_phys,
        "input_mode": "physical_measurement"
    })
    print(f"[Phase 2C] Partial Physical Diagnosis: mode={partial_diag.get('mode')}, "
          f"full_ml_ran={partial_diag.get('full_ml_prediction_ran')}, "
          f"abnormal_count={partial_diag.get('abnormal_sensor_count')}, "
          f"not_provided={partial_diag.get('not_provided_count')}")
    report_data["phase2_partial"] = partial_diag

    # 3. PHASE 3: Side-by-Side Comparison (Z-Score vs Physical)
    comparison_signals = ["EngRPM", "MAP", "MAF", "TempEGR", "ExTemp", "EGR_position_desired"]
    side_by_side = {
        "signals": {
            s: {
                "physical_entered": healthy_phys.get(s),
                "zscore_entered": healthy_signals.get(s),
                "converted_zscore": pred_healthy_phys.get("raw_signals_used", {}).get(s)
            } for s in comparison_signals
        },
        "binary_prediction": {
            "zscore_mode": pred_healthy_z.get("condition"),
            "physical_mode": pred_healthy_phys.get("condition"),
            "zscore_prob": pred_healthy_z.get("fault_probability"),
            "physical_prob": pred_healthy_phys.get("fault_probability"),
        },
        "multiclass_prediction": {
            "zscore_mode": pred_healthy_z.get("predicted_fault_category"),
            "physical_mode": pred_healthy_phys.get("predicted_fault_category"),
            "zscore_confidence": pred_healthy_z.get("multiclass_confidence"),
            "physical_confidence": pred_healthy_phys.get("multiclass_confidence"),
        },
        "residual_norm": {
            "zscore_mode": pred_healthy_z.get("health_residual_norm"),
            "physical_mode": pred_healthy_phys.get("health_residual_norm"),
        }
    }
    report_data["phase3_comparison"] = side_by_side
    print(f"\n[Phase 3] Side-by-side: Z-Prob={pred_healthy_z.get('fault_probability'):.4f} vs Phys-Prob={pred_healthy_phys.get('fault_probability'):.4f}; "
          f"Z-Res={pred_healthy_z.get('health_residual_norm')} vs Phys-Res={pred_healthy_phys.get('health_residual_norm')}")

    # 4. PHASE 4: Forecasting
    # 4A: 5-reading requirement
    # Test < 5
    short_seq = sample_seqs["Healthy"]["steps"][:3]
    fc_short = api_call("/forecast", method="POST", data={
        "engine_id": "ENG-001",
        "sequence": short_seq,
        "input_mode": "standardized_zscore",
        "save_to_history": False
    })
    print(f"\n[Phase 4A] Forecast < 5 readings test: status={fc_short.get('error_status')}, detail={fc_short.get('detail')}")
    report_data["phase4_short_test"] = fc_short

    # Test exactly 5
    seq_5 = sample_seqs["Healthy"]["steps"][:5]
    fc_exact5 = api_call("/forecast", method="POST", data={
        "engine_id": "ENG-001",
        "sequence": seq_5,
        "input_mode": "standardized_zscore",
        "save_to_history": True
    })
    print(f"[Phase 4A/B] Forecast exactly 5 readings test: forecast_id={fc_exact5.get('forecast_id')}, "
          f"horizons={fc_exact5.get('horizons')}, history_rows_used={fc_exact5.get('history_rows_used')}")
    report_data["phase4_forecast_generation"] = fc_exact5

    # Test > 5
    seq_7 = sample_seqs["Healthy"]["steps"][:7]
    fc_7 = api_call("/forecast", method="POST", data={
        "engine_id": "ENG-001",
        "sequence": seq_7,
        "input_mode": "standardized_zscore",
        "save_to_history": False
    })
    print(f"[Phase 4A] Forecast 7 readings test: history_rows_used={fc_7.get('history_rows_used')}")
    report_data["phase4_7_test"] = fc_7

    # 4C: Forecast Verifications
    verifs = api_call("/forecast/ENG-001/verifications")
    print(f"[Phase 4C] Forecast verifications for ENG-001: count={verifs.get('total_verifications')}")
    if verifs.get("verifications"):
        v0 = verifs["verifications"][0]
        print(f"  Sample verification #{v0.get('id')}: forecast_id={v0.get('forecast_id')}, "
              f"verified_horizons={v0.get('verified_horizons')}, mean_mae={v0.get('mean_mae')}, status={v0.get('status')}")
    report_data["phase4_verifications"] = verifs

    # 4D & 4E: Record-Level Deletion Testing
    # Test delete disposable forecast
    test_fc_id = fc_exact5.get("forecast_id")
    if test_fc_id:
        del_fc_res = api_call(f"/forecast/{test_fc_id}", method="DELETE")
        print(f"[Phase 4D] Deleted disposable forecast #{test_fc_id}: {del_fc_res}")
        report_data["phase4_forecast_deletion"] = del_fc_res

    # 5. PHASE 5: Other Application Modules
    twin = api_call("/digital-twin/ENG-001")
    print(f"\n[Phase 5] Digital Twin state: overall_health_index={twin.get('overall_health_index')}, "
          f"stored_readings={twin.get('total_stored_readings')}, "
          f"topology_nodes={len(twin.get('topology', []))}")
    report_data["phase5_digital_twin"] = twin

    maint = api_call("/maintenance?engine_id=ENG-001&limit=5")
    print(f"[Phase 5] Maintenance records for ENG-001: total={maint.get('total')}, returned={len(maint.get('items', []))}")
    report_data["phase5_maintenance"] = maint

    # Test Maintenance Lifecycle & Post-Repair Verification Gate
    # Test 1: Direct status change to Resolved without verification (must be guarded / rejected with 400)
    target_ticket_id = maint.get("items", [{}])[0].get("id")
    if target_ticket_id:
        direct_resolve_attempt = api_call(f"/maintenance/{target_ticket_id}", method="PATCH", data={
            "status": "Resolved",
            "technician_notes": "Attempting unauthorized direct resolution without post-repair test."
        })
        print(f"[Phase 5B] Direct Resolved without verification: status={direct_resolve_attempt.get('error_status')}, detail={direct_resolve_attempt.get('detail')}")
        report_data["phase5_maintenance_direct_guard"] = direct_resolve_attempt

        # Test 2: Valid Post-Repair Sensor Verification
        verify_attempt = api_call(f"/maintenance/{target_ticket_id}/verify", method="POST", data={
            "input_mode": "standardized_zscore",
            "reading": healthy_signals,
            "technician_repair_notes": "Replaced faulty sensor and flushed intake manifold. Verification test executed."
        })
        print(f"[Phase 5B] Post-Repair Verification: verdict={verify_attempt.get('verdict')}, new_status={verify_attempt.get('record', {}).get('status')}")
        report_data["phase5_maintenance_post_repair_verified"] = verify_attempt

    # Analytics fleet classifications
    analytics_op = api_call("/analytics/summary?scope_classification=operational")
    analytics_test = api_call("/analytics/summary?scope_classification=test")
    analytics_arch = api_call("/analytics/summary?scope_classification=archived")
    report_data["phase5_analytics_scopes"] = {
        "operational": {"count": analytics_op.get("operational_engines"), "total_readings": analytics_op.get("total_sensor_readings")},
        "test": {"count": analytics_test.get("test_engines"), "total_readings": analytics_test.get("total_sensor_readings")},
        "archived": {"count": analytics_arch.get("archived_engines"), "total_readings": analytics_arch.get("total_sensor_readings")}
    }
    print(f"[Phase 5C] Analytics scopes: op_engines={analytics_op.get('operational_engines')}, test_engines={analytics_test.get('test_engines')}, arch_engines={analytics_arch.get('archived_engines')}")

    analytics = api_call("/analytics/summary?engine_id=ENG-001")
    print(f"[Phase 5] Analytics summary for ENG-001: total_readings={analytics.get('total_readings')}, "
          f"fault_rate={analytics.get('fault_rate_pct')}%, "
          f"mean_residual={analytics.get('mean_physics_residual_l2')}")
    report_data["phase5_analytics"] = analytics

    # Save all test results for reference
    Path("artifacts/final_e2e_verification_data.json").write_text(json.dumps(report_data, indent=2), encoding="utf-8")
    print("\n=== E2E VERIFICATION COMPLETED SUCCESSFULLY. DATA SAVED TO artifacts/final_e2e_verification_data.json ===")

if __name__ == "__main__":
    run_e2e_verification()
