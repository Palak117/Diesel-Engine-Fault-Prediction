"""Comprehensive Regression Test Suite for AutoGuard AI V2 Priority Bug Fixes.

Covers:
- FIX 1: Physical partial sensor diagnosis (No 500 NameError, physical plausibility bounds, standardized mode preserved)
- FIX 2: Batch ingestion input-mode preservation, mixed-mode rejection, physical magnitude guard in z-mode, reading #451 quarantine
- FIX 3: Forecast verification scale compatibility, unit isolation, exclusion of incompatible scales
- FIX 4: Repair verification state machine (failed remains active, watch remains In Progress, healthy resolves, notes preserved)
- FIX 5: Work order deduplication, priority non-downgrade, and unique partial index enforcement
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.database import DatabaseManager
from backend.main import create_app
from backend.services.model_service import ModelService

SAMPLE_PHYSICAL_READING = {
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

SAMPLE_ZSCORE_READING = {
    "EngRPM": 0.12,
    "EngTq": 0.18,
    "InThrPos": 0.04,
    "EGR_position_desired": 24.0,
    "MAF": 0.08,
    "MAP": 0.10,
    "PrsEGR": 0.06,
    "TempEGR": 0.20,
    "TempCoEGR": -0.12,
    "HPCInPrs": 0.01,
    "HPCOutTemp": 0.10,
    "CACOutTemp": -0.03,
    "InTemp": 0.02,
    "ExTemp": 0.16,
    "LPTOutTemp": 0.08,
    "O2concEx": -0.07,
    "NOxconcEx": 0.12,
}

FAULTY_MAF_70_ZSCORE = {
    "EngRPM": 0.9542,
    "EngTq": 3.3878,
    "InThrPos": -1.8247,
    "EGR_position_desired": 11.0101,
    "MAF": 2.0989,
    "MAP": 2.7520,
    "PrsEGR": 2.4060,
    "TempEGR": 1.3787,
    "TempCoEGR": -0.2480,
    "HPCInPrs": 2.6085,
    "HPCOutTemp": 1.9605,
    "CACOutTemp": 1.0262,
    "InTemp": -0.5239,
    "ExTemp": 2.1703,
    "LPTOutTemp": 1.0059,
    "O2concEx": -0.9723,
    "NOxconcEx": 5.0744,
}


@pytest.fixture(scope="module")
def shared_ml():
    ml = ModelService()
    ml.load()
    return ml


@pytest.fixture
def client(tmp_path: Path, shared_ml: ModelService):
    test_db = tmp_path / "test_priority_fixes.db"
    app = create_app(db_path=test_db, preload_models=False, model_service=shared_ml)
    with TestClient(app) as tc:
        yield tc


# ==============================================================================
# FIX 1: Physical Partial Sensor Diagnosis
# ==============================================================================
def test_fix1_physical_partial_sensor_diagnosis_no_500(client: TestClient):
    """FIX 1: Submitting partial physical sensor measurements must not crash with NameError (HTTP 500)."""
    res = client.post(
        "/api/v1/sensors/diagnose",
        json={
            "engine_id": "ENG-FIX1-TEST",
            "input_mode": "physical_measurement",
            "reading": {
                "EngRPM": 1900.0,
                "MAP": 215.0,
                "EGR_position_desired": 40.0,
            },
        },
    )
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    out = res.json()
    assert out["input_mode"] == "physical_measurement"
    assert out["mode"] == "partial_physical_check"
    assert out["full_ml_prediction_ran"] is False
    assert "EngRPM" in out["converted_signals"]
    assert "MAP" in out["converted_signals"]
    assert "EGR_position_desired" in out["converted_signals"]
    assert len(out["sensor_statuses"]) == 17


def test_fix1_physical_out_of_range_plausibility(client: TestClient):
    """FIX 1: Physically implausible values (e.g. 12000 RPM) must be flagged as Abnormal."""
    res = client.post(
        "/api/v1/sensors/diagnose",
        json={
            "engine_id": "ENG-FIX1-TEST",
            "input_mode": "physical_measurement",
            "reading": {
                "EngRPM": 12000.0,
                "EGR_position_desired": 30.0,
            },
        },
    )
    assert res.status_code == 200
    out = res.json()
    assert out["abnormal_sensor_count"] >= 1
    abn_sensors = [s["sensor_name"] for s in out["abnormal_sensors"]]
    assert "EngRPM" in abn_sensors


def test_fix1_standardized_partial_preserved(client: TestClient):
    """FIX 1: Standardized mode partial diagnosis must continue to operate without regression."""
    res = client.post(
        "/api/v1/sensors/diagnose",
        json={
            "engine_id": "ENG-FIX1-TEST",
            "input_mode": "standardized_zscore",
            "reading": {
                "EngRPM": 0.15,
                "MAP": 0.10,
            },
        },
    )
    assert res.status_code == 200
    out = res.json()
    assert out["input_mode"] == "standardized_zscore"
    assert out["full_ml_prediction_ran"] is False


# ==============================================================================
# FIX 2: Batch Ingestion Input-Mode Preservation & Safeguards
# ==============================================================================
def test_fix2_batch_ingest_physical_mode(client: TestClient):
    """FIX 2: Batch ingestion with physical mode preserves mode and raw engineering measurements."""
    readings = [
        dict(SAMPLE_PHYSICAL_READING, recorded_at=f"2026-11-13T10:00:0{i}Z")
        for i in range(3)
    ]
    res = client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": "ENG-FIX2-PHYS",
            "input_mode": "physical_measurement",
            "readings": readings,
            "source": "batch_physical_stream",
        },
    )
    assert res.status_code == 200
    out = res.json()
    assert out["input_mode"] == "physical_measurement"
    assert out["ingested_count"] == 3

    # Verify database persistence via monitoring stream
    stream_res = client.get("/api/v1/monitoring/ENG-FIX2-PHYS/stream?limit=10")
    assert stream_res.status_code == 200
    stream = stream_res.json()["readings"]
    assert len(stream) == 3
    assert stream[0]["input_mode"] == "physical_measurement"
    assert stream[0]["raw_inputs"]["EngRPM"] == 1950.0


def test_fix2_batch_ingest_mixed_modes_strictly_rejected(client: TestClient):
    """FIX 2: A batch with mixed input modes must be rejected with HTTP 422."""
    r1 = dict(SAMPLE_ZSCORE_READING, input_mode="standardized_zscore")
    r2 = dict(SAMPLE_PHYSICAL_READING, input_mode="physical_measurement")
    res = client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": "ENG-FIX2-MIXED",
            "input_mode": "standardized_zscore",
            "readings": [r1, r2],
        },
    )
    assert res.status_code == 422
    assert "Mixed input modes are strictly prohibited" in res.json()["detail"]


def test_fix2_batch_ingest_physical_magnitudes_in_zscore_rejected(client: TestClient):
    """FIX 2: Obvious physical magnitudes (RPM 2900) submitted under z-score mode must be rejected with 422."""
    bad_z = dict(SAMPLE_PHYSICAL_READING, input_mode="standardized_zscore")
    res = client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": "ENG-FIX2-GUARD",
            "input_mode": "standardized_zscore",
            "readings": [bad_z],
        },
    )
    assert res.status_code == 422
    assert "exceed standardized z-score bounds" in res.json()["detail"]


def test_fix2_reading_451_quarantine_integrity(tmp_path: Path, shared_ml: ModelService):
    """FIX 2: Contaminated reading #451 must be safely quarantined and excluded from recent readings."""
    test_db = tmp_path / "test_q451.db"
    db = DatabaseManager(db_path=test_db)
    # Simulate historical insertion of reading 451 with physical magnitudes under z-score
    with db.connection() as conn:
        conn.execute(
            """
            INSERT INTO sensor_readings (id, engine_id, recorded_at, source, signals_json, raw_inputs_json, converted_signals_json, input_mode)
            VALUES (451, 'ENG-001', '2026-11-13T09:40:50Z', 'batch_import', '{"EngRPM": 2921.9, "TempEGR": 457.1}', '{}', '{}', 'standardized_zscore')
            """
        )
    # Run init_db to execute migration and quarantine
    db.init_db()

    # Verify quarantine flag in DB
    with db.connection() as conn:
        row = conn.execute("SELECT is_quarantined, quarantine_reason FROM sensor_readings WHERE id = 451").fetchone()
        assert row["is_quarantined"] == 1
        assert "Contaminated" in row["quarantine_reason"]

    # Verify exclusion from get_recent_readings
    recent = db.get_recent_readings("ENG-001", limit=10)
    assert len(recent) == 0, "Quarantined reading #451 must be excluded from recent readings"


# ==============================================================================
# FIX 3: Forecast Verification Scale Mismatch Prevention
# ==============================================================================
def test_fix3_forecast_verification_compatible_scales(client: TestClient):
    """FIX 3: Forecast verification must evaluate compatible scales and mark Verified."""
    # Ingest 5 z-score history steps
    history = [
        dict(SAMPLE_ZSCORE_READING, recorded_at=f"2026-11-13T10:00:0{i}Z")
        for i in range(5)
    ]
    client.post("/api/v1/monitoring/ingest", json={"engine_id": "ENG-FC-SCALE", "readings": history, "input_mode": "standardized_zscore"})

    # Run forecast in standardized mode
    r_fc = client.post("/api/v1/forecast", json={"engine_id": "ENG-FC-SCALE", "input_mode": "standardized_zscore", "save_to_history": True})
    assert r_fc.status_code == 200

    # Ingest 2 subsequent standardized readings
    subsequent = [
        dict(SAMPLE_ZSCORE_READING, recorded_at=f"2026-11-13T10:01:0{i}Z")
        for i in range(2)
    ]
    client.post("/api/v1/monitoring/ingest", json={"engine_id": "ENG-FC-SCALE", "readings": subsequent, "input_mode": "standardized_zscore"})

    # Check verification
    r_verif = client.get("/api/v1/forecast/ENG-FC-SCALE/verifications")
    assert r_verif.status_code == 200
    items = r_verif.json()["verifications"]
    assert len(items) >= 1
    assert items[0]["status"] == "Verified"
    assert items[0]["mean_mae"] is not None
    assert items[0]["mean_mae"] < 5.0, "MAE on standardized scale should be modest, not thousands"


def test_fix3_forecast_verification_incompatible_scales_excluded(client: TestClient):
    """FIX 3: A physical forecast cannot be verified against subsequent z-score readings."""
    # Ingest 5 physical history steps
    history = [
        dict(SAMPLE_PHYSICAL_READING, recorded_at=f"2026-11-13T11:00:0{i}Z")
        for i in range(5)
    ]
    client.post("/api/v1/monitoring/ingest", json={"engine_id": "ENG-FC-INCOMPAT", "readings": history, "input_mode": "physical_measurement"})

    # Run forecast in physical mode
    r_fc = client.post("/api/v1/forecast", json={"engine_id": "ENG-FC-INCOMPAT", "input_mode": "physical_measurement", "save_to_history": True})
    assert r_fc.status_code == 200

    # Ingest 2 subsequent readings but on STANDARDIZED z-score scale
    subsequent_z = [
        dict(SAMPLE_ZSCORE_READING, recorded_at=f"2026-11-13T11:01:0{i}Z")
        for i in range(2)
    ]
    client.post("/api/v1/monitoring/ingest", json={"engine_id": "ENG-FC-INCOMPAT", "readings": subsequent_z, "input_mode": "standardized_zscore"})

    # Check verification: incompatible scale must NOT be marked Verified
    r_verif = client.get("/api/v1/forecast/ENG-FC-INCOMPAT/verifications")
    assert r_verif.status_code == 200
    items = r_verif.json()["verifications"]
    assert len(items) >= 1
    assert items[0]["status"] != "Verified"
    assert "Awaiting Future Readings" in items[0]["status"]
    assert items[0]["mean_mae"] is None


# ==============================================================================
# FIX 4: Repair Verification State Machine
# ==============================================================================
def test_fix4_repair_verification_failed_remains_active(client: TestClient):
    """FIX 4: When post-repair reading remains Faulty, ticket cannot be marked Resolved."""
    # Create an initial faulty prediction to open a work order
    r_pred = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-REPAIR-TEST", "reading": FAULTY_MAF_70_ZSCORE, "save_to_history": True},
    )
    assert r_pred.status_code == 200

    # Get the open maintenance record
    r_maint = client.get("/api/v1/maintenance?engine_id=ENG-REPAIR-TEST")
    records = r_maint.json()["items"]
    assert len(records) >= 1
    rec_id = records[0]["id"]
    assert records[0]["status"] == "Open"

    # Attempt to verify with the SAME FAULTY READING
    r_verify = client.post(
        f"/api/v1/maintenance/{rec_id}/verify",
        json={
            "reading": FAULTY_MAF_70_ZSCORE,
            "technician_repair_notes": "Attempted MAF sensor cleaning, re-testing.",
            "status": "Resolved",  # Technician requested resolution, but engine remains faulty
        },
    )
    assert r_verify.status_code == 200
    out = r_verify.json()
    assert "Verification Failed" in out["comparison"]["verification_verdict"]
    # CRITICAL: Status must NOT be marked Resolved
    assert out["record"]["status"] in ("Open", "In Progress")
    assert out["record"]["status"] != "Resolved"
    assert out["record"]["resolved_at"] is None


def test_fix4_repair_verification_restored_resolves_ticket(client: TestClient):
    """FIX 4: When post-repair reading is confirmed Healthy, ticket can be marked Resolved."""
    # Create initial faulty ticket
    client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-RESTORE-TEST", "reading": FAULTY_MAF_70_ZSCORE, "save_to_history": True},
    )
    r_maint = client.get("/api/v1/maintenance?engine_id=ENG-RESTORE-TEST")
    rec_id = r_maint.json()["items"][0]["id"]

    # Verify with genuine Healthy reading
    r_verify = client.post(
        f"/api/v1/maintenance/{rec_id}/verify",
        json={
            "reading": SAMPLE_ZSCORE_READING,
            "technician_repair_notes": "Replaced MAF sensor with OEM Euro 6 unit.",
            "status": "Resolved",
        },
    )
    assert r_verify.status_code == 200
    out = r_verify.json()
    assert out["comparison"]["verification_verdict"] == "Verified Restored"
    assert out["record"]["status"] == "Resolved"
    assert out["record"]["resolved_at"] is not None
    assert "Replaced MAF sensor" in out["record"]["technician_notes"]


# ==============================================================================
# FIX 5: Work Order Deduplication & Priority Non-Downgrade
# ==============================================================================
def test_fix5_duplicate_work_order_prevention(client: TestClient):
    """FIX 5: Repeated fault predictions for the same engine and fault category must update, not duplicate."""
    # Send fault prediction 1
    client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-DEDUP-TEST", "reading": FAULTY_MAF_70_ZSCORE, "save_to_history": True},
    )
    # Send fault prediction 2 (same fault category)
    client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-DEDUP-TEST", "reading": FAULTY_MAF_70_ZSCORE, "save_to_history": True},
    )

    r_maint = client.get("/api/v1/maintenance?engine_id=ENG-DEDUP-TEST")
    items = r_maint.json()["items"]
    # Only 1 open ticket should exist for MAFLowDrift_70 on this engine
    assert len(items) == 1, f"Expected 1 deduplicated ticket, found {len(items)}"


def test_fix5_work_order_priority_never_downgraded(tmp_path: Path):
    """FIX 5: Merging predictions must never downgrade an existing Critical/High priority work order."""
    test_db = tmp_path / "test_pri_downgrade.db"
    db = DatabaseManager(db_path=test_db)
    maint_high = {
        "suspected_fault": "MAFLowDrift_70",
        "priority": "Critical",
        "recommended_inspection": "Inspect immediately.",
        "suggested_actions": ["Emergency inspection"],
        "explanation": "Critical MAF failure.",
        "relevant_sensors": ["MAF"],
    }
    pred_payload = {
        "condition": "Faulty",
        "fault_probability": 0.99,
        "binary_confidence": 0.99,
        "predicted_fault_category": "MAFLowDrift_70",
        "multiclass_confidence": 0.98,
        "class_probabilities": {"MAFLowDrift_70": 0.98},
        "top_sensor_residuals_z": {},
        "all_xs_residuals_z": {},
        "op_residuals_z": {},
        "health_residual_norm": 5.4,
        "priority": "Critical",
        "range_warnings": [],
        "ignored_unsupported_fields": {},
        "temporal_context_rows": 1,
        "latency_ms": 2.5,
    }

    # Insert initial Critical ticket
    db.ensure_engine("ENG-PRI")
    _, m1 = db.insert_prediction_and_maintenance("ENG-PRI", None, pred_payload, maint_high)

    # Subsequent prediction arrives with Low priority
    maint_low = {
        "suspected_fault": "MAFLowDrift_70",
        "priority": "Low",
        "recommended_inspection": "Routine check.",
        "suggested_actions": ["Log telemetry"],
        "explanation": "Mild anomaly.",
        "relevant_sensors": ["MAF"],
    }
    _, m2 = db.insert_prediction_and_maintenance("ENG-PRI", None, pred_payload, maint_low)

    assert m1 == m2, "Should update the same ticket"
    record = db.get_maintenance_record(m1)
    assert record["priority"] == "Critical", "Critical priority must not be downgraded to Low"


def test_fix5_unique_partial_index_active_in_clean_db(tmp_path: Path):
    """FIX 5: In a clean database without legacy duplicate groups, the unique partial index must exist."""
    test_db = tmp_path / "test_clean_index.db"
    db = DatabaseManager(db_path=test_db)
    with db.connection() as conn:
        indexes = conn.execute("PRAGMA index_list('maintenance_records')").fetchall()
        idx_names = [r["name"] for r in indexes]
        assert "idx_unique_open_work_orders" in idx_names, f"Expected idx_unique_open_work_orders in {idx_names}"
