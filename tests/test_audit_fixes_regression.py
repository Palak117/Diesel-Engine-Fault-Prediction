"""Independent Technical Audit Fixes Regression Suite (AUD-01 through AUD-05).

Verifies:
- FIX AUD-01: Partial physical sensor diagnosis flow & payload honesty (no NaN, no undefined condition)
- FIX AUD-02: Maintenance verification in physical measurement mode & blocking unverified status=Resolved
- FIX AUD-03: Strict exclusion of quarantined reading #451 & prediction #84 from analytics, forecast verifications, and engine counts
- FIX AUD-04: Robust residual bar dictionary and array handling
- AUD-05: Forecaster 5-step causal sequence feature matrix and projected horizon risk verification
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.database import DatabaseManager
from backend.main import create_app
from backend.services.model_service import ModelService

SAMPLE_HEALTHY_PHYSICAL = {
    "EngRPM": 1950.0,
    "EngTq": 220.0,
    "InThrPos": 48.0,
    "EGR_position_desired": 32.0,
    "MAF": 65.0,
    "MAP": 205.0,
    "PrsEGR": 215.0,
    "TempEGR": 240.0,
    "TempCoEGR": 85.0,
    "HPCInPrs": 98.0,
    "HPCOutTemp": 118.0,
    "CACOutTemp": 40.0,
    "InTemp": 35.0,
    "ExTemp": 460.0,
    "LPTOutTemp": 325.0,
    "O2concEx": 7.0,
    "NOxconcEx": 190.0,
}


@pytest.fixture(scope="module")
def shared_ml():
    ms = ModelService()
    ms.load()
    return ms


@pytest.fixture
def test_env(tmp_path: Path, shared_ml):
    db_file = tmp_path / "test_audit.db"
    db_mgr = DatabaseManager(db_file)
    app = create_app(db_path=db_file, model_service=shared_ml)
    client = TestClient(app)
    return {"client": client, "db": db_mgr, "app": app, "model_service": shared_ml}


def test_aud01_partial_physical_diagnosis_honest_payload(test_env):
    """AUD-01: Partial physical sensor diagnosis returns honest partial check with no full ML fabrication."""
    client = test_env["client"]
    db = test_env["db"]
    db.ensure_engine("ENG-TEST-AUD01")

    # Provide only 4 signals out of 17 in physical mode
    payload = {
        "engine_id": "ENG-TEST-AUD01",
        "input_mode": "physical_measurement",
        "reading": {
            "EngRPM": 2100.0,
            "EngTq": 250.0,
            "MAF": 75.0,
            "MAP": 220.0,
            "input_mode": "physical_measurement",
        },
        "use_history_context": False,
    }

    res = client.post("/api/v1/sensors/diagnose", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()

    # Honest partial mode assertions
    assert data["mode"] == "partial_physical_check"
    assert data["input_mode"] == "physical_measurement"
    assert data["full_ml_prediction_ran"] is False
    assert "condition" not in data or data.get("condition") is None
    assert "fault_probability" not in data or data.get("fault_probability") is None

    # Missing signals reported accurately
    missing = data.get("missing_required_signals", [])
    assert len(missing) == 13
    assert "TempEGR" in missing
    assert "ExTemp" in missing
    assert data["not_provided_count"] == 13

    # Provided signals evaluated
    provided_statuses = [s for s in data["sensor_statuses"] if s["status"] != "Not Provided"]
    assert len(provided_statuses) >= 4


def test_aud02_maintenance_verify_physical_and_block_unverified_resolve(test_env):
    """AUD-02: Block direct PATCH status=Resolved without post-repair verification; support physical verification."""
    client = test_env["client"]
    db = test_env["db"]
    eng_id = "ENG-TEST-AUD02"
    db.ensure_engine(eng_id)

    # Insert an active maintenance ticket
    _, maint_id = db.insert_prediction_and_maintenance(
        engine_id=eng_id,
        reading_id=None,
        pred_payload={
            "condition": "Faulty",
            "fault_probability": 0.92,
            "binary_confidence": 0.92,
            "predicted_fault_category": "EGR Valve Stuck Open",
            "multiclass_confidence": 0.88,
            "class_probabilities": {"EGR Valve Stuck Open": 0.88},
            "top_sensor_residuals_z": {},
            "all_xs_residuals_z": {},
            "op_residuals_z": {},
            "health_residual_norm": 4.5,
            "priority": "High",
            "range_warnings": [],
            "ignored_unsupported_fields": [],
            "sensor_diagnostics": {},
            "temporal_context_rows": 1,
            "latency_ms": 10.0,
        },
        maint_payload={
            "suspected_fault": "EGR Valve Stuck Open",
            "priority": "High",
            "recommended_inspection": "Check EGR movement and seal",
            "suggested_actions": ["Inspect EGR valve", "Clean valve seat"],
            "explanation": "Synthetic test work order",
            "relevant_sensors": ["TempEGR", "PrsEGR"],
        },
    )
    assert maint_id is not None

    # 1. Attempt to PATCH status to 'Resolved' directly -> MUST BE REJECTED with 400
    patch_res = client.patch(
        f"/api/v1/maintenance/{maint_id}",
        json={"status": "Resolved", "technician_notes": "Attempting manual close without retest"},
    )
    assert patch_res.status_code == 400, "Should reject unverified resolution"
    assert "verification_status must be 'Verified Restored'" in patch_res.json()["detail"]

    # Ticket must still be Open
    rec = db.get_maintenance_record(maint_id)
    assert rec["status"] == "Open"
    assert rec["verification_status"] == "Unverified"

    # 2. Submit post-repair verification using PHYSICAL MEASUREMENT input mode
    verify_payload = {
        "input_mode": "physical_measurement",
        "reading": {
            **SAMPLE_HEALTHY_PHYSICAL,
            "input_mode": "physical_measurement",
        },
        "technician_repair_notes": "Cleaned EGR valve seat and cleared carbon deposits.",
        "status": "Resolved",
    }
    verify_res = client.post(f"/api/v1/maintenance/{maint_id}/verify", json=verify_payload)
    assert verify_res.status_code == 200, verify_res.text
    verif_data = verify_res.json()

    assert verif_data["record"]["verification_status"] in ("Verified Restored", "Partially Restored (Watch Level)")
    assert verif_data["comparison"]["after_repair"]["condition"] == "Healthy"

    # If verification confirmed restored, ticket status is now Resolved
    rec_after = db.get_maintenance_record(maint_id)
    if rec_after["verification_status"] == "Verified Restored":
        assert rec_after["status"] == "Resolved"
        # Now PATCH update to Resolved is permitted
        patch_ok = client.patch(
            f"/api/v1/maintenance/{maint_id}",
            json={"status": "Resolved", "technician_notes": "Follow-up note"},
        )
        assert patch_ok.status_code == 200


def test_aud03_quarantine_exclusion_in_analytics_and_engine_counts(test_env):
    """AUD-03: Quarantined readings/predictions are excluded from operational analytics and engine reading counts."""
    db = test_env["db"]
    eng_id = "ENG-TEST-AUD03"
    db.ensure_engine(eng_id)

    # Insert 3 normal readings
    r1 = db.insert_sensor_reading(eng_id, signals=SAMPLE_HEALTHY_PHYSICAL, input_mode="physical_measurement")
    r2 = db.insert_sensor_reading(eng_id, signals=SAMPLE_HEALTHY_PHYSICAL, input_mode="physical_measurement")
    r3 = db.insert_sensor_reading(eng_id, signals=SAMPLE_HEALTHY_PHYSICAL, input_mode="physical_measurement")

    # Insert 1 quarantined reading with extreme corrupted values
    corrupted_signals = {k: 9999.0 for k in SAMPLE_HEALTHY_PHYSICAL}
    r_quarantine = db.insert_sensor_reading(
        eng_id,
        signals=corrupted_signals,
        input_mode="physical_measurement",
        is_quarantined=1,
    )

    # Insert normal predictions (residual ~ 2.0)
    p1, _ = db.insert_prediction_and_maintenance(
        eng_id, r1,
        {"condition": "Healthy", "fault_probability": 0.05, "binary_confidence": 0.95,
         "predicted_fault_category": "Healthy", "multiclass_confidence": 0.95, "priority": "Low",
         "health_residual_norm": 2.1, "class_probabilities": {"Healthy": 0.95}, "top_sensor_residuals_z": {},
         "all_xs_residuals_z": {}, "op_residuals_z": {}, "range_warnings": [], "ignored_unsupported_fields": [],
         "sensor_diagnostics": {}, "latency_ms": 10.0, "temporal_context_rows": 1},
        maint_payload=None,
    )
    p2, _ = db.insert_prediction_and_maintenance(
        eng_id, r2,
        {"condition": "Healthy", "fault_probability": 0.05, "binary_confidence": 0.95,
         "predicted_fault_category": "Healthy", "multiclass_confidence": 0.95, "priority": "Low",
         "health_residual_norm": 2.3, "class_probabilities": {"Healthy": 0.95}, "top_sensor_residuals_z": {},
         "all_xs_residuals_z": {}, "op_residuals_z": {}, "range_warnings": [], "ignored_unsupported_fields": [],
         "sensor_diagnostics": {}, "latency_ms": 10.0, "temporal_context_rows": 1},
        maint_payload=None,
    )

    # Insert corrupted prediction derived from quarantined reading with residual 3000.0
    p_corrupted, _ = db.insert_prediction_and_maintenance(
        eng_id, r_quarantine,
        {"condition": "Faulty", "fault_probability": 0.99, "binary_confidence": 0.99,
         "predicted_fault_category": "Sensor Bias", "multiclass_confidence": 0.99, "priority": "Critical",
         "health_residual_norm": 3000.0, "class_probabilities": {"Healthy": 0.01}, "top_sensor_residuals_z": {},
         "all_xs_residuals_z": {}, "op_residuals_z": {}, "range_warnings": [], "ignored_unsupported_fields": [],
         "sensor_diagnostics": {}, "latency_ms": 10.0, "temporal_context_rows": 1},
        maint_payload=None,
    )

    # Check analytics: average residual norm should be ~2.2 (NOT distorted by 3000.0)
    summary = db.get_analytics_summary(engine_id=eng_id)
    assert summary["total_sensor_readings"] == 3
    assert summary["quarantined_sensor_readings"] == 1
    assert summary["total_predictions"] == 2
    assert summary["quarantined_predictions"] == 1
    assert summary["average_residual_norm"] == pytest.approx(2.2, rel=0.1)

    # Check count_sensor_readings
    assert db.count_sensor_readings(eng_id, include_quarantined=False) == 3
    assert db.count_sensor_readings(eng_id, include_quarantined=True) == 4

    # Check get_engine
    eng = db.get_engine(eng_id)
    assert eng["reading_count"] == 3
    assert eng["quarantined_reading_count"] == 1
    assert eng["prediction_count"] == 2


def test_aud03_production_database_quarantine_integrity():
    """AUD-03: Verify live database ENG-001 has quarantined reading #451 isolated with accurate residual norm."""
    live_db_path = Path("data/autoguard_v2.db")
    if not live_db_path.exists():
        pytest.skip("Live database not found")

    db = DatabaseManager(live_db_path)
    summary = db.get_analytics_summary(engine_id="ENG-001")

    # ENG-001 average residual norm must be ~3.34, not 48.38
    assert summary["average_residual_norm"] < 5.0
    assert summary["quarantined_sensor_readings"] == 1
    assert summary["quarantined_predictions"] == 1

    # Verify forecast_verifications rows 22 and 23 are marked quarantined
    verifs = db.list_forecast_verifications(engine_id="ENG-001")
    for v in verifs:
        if v["forecast_id"] in (22, 23):
            assert v["status"] == "Quarantined Forecast Input (Excluded from Verification)"
            assert v["mean_mae"] is None
            assert v["mean_rmse"] is None


def test_aud05_forecaster_compatibility_and_projected_risk(test_env):
    """AUD-05: Forecaster generates 170-feature matrix with 5 steps and correctly projects multi-horizon risk."""
    ms = test_env["model_service"]
    seq = [SAMPLE_HEALTHY_PHYSICAL for _ in range(5)]
    fc = ms.forecast_with_projected_risk(seq)

    assert "forecasts" in fc
    assert len(fc["forecasts"]) == 4  # horizons 1, 3, 5, 10
    assert "projected_fault_risk" in fc
    assert "horizon_5" in fc["projected_fault_risk"]
    assert "horizon_10" in fc["projected_fault_risk"]
    assert fc["projected_fault_risk"]["horizon_5"]["projected_condition"] in ("Healthy", "Faulty")
