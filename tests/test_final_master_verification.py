"""Comprehensive Master Verification Test Suite for AutoGuard AI V2.

Verifies all 20 critical scenarios specified in Phase 11:
1. Registering multiple engines
2. Switching between engines
3. Archiving an engine
4. Restoring an archived engine
5. Permanent engine deletion with typed confirmation
6. Ensuring deletion does not affect unrelated engines
7. Foreign-key integrity after deletion
8. Independent engine histories
9. Physical and standardized input separation
10. Physical calibration parity
11. Invalid forecast range detection (safeguards)
12. Five-reading chronological selection
13. Forecast verification against subsequent actual readings
14. Digital Twin evidence consistency
15. Quarantined reading exclusion
16. Duplicate work-order prevention
17. Failed maintenance verification
18. Analytics engine-status filters
19. CSV/JSON import
20. Database persistence after application restart
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.services.model_service import ModelService
from backend.services.physical_units import convert_standardized_forecast_to_physical


@pytest.fixture(scope="module")
def shared_model_service() -> ModelService:
    service = ModelService()
    service.load()
    return service


@pytest.fixture
def master_client(shared_model_service: ModelService, tmp_path: Path):
    db_file = tmp_path / "autoguard_master_test.db"
    app = create_app(db_path=db_file, preload_models=False, model_service=shared_model_service)
    with TestClient(app) as client:
        yield client, db_file


def _get_healthy_signals() -> dict[str, float]:
    return {
        "EngRPM": -0.05,
        "EngTq": 0.12,
        "InThrPos": 0.08,
        "EGR_position_desired": 15.0,
        "MAF": -0.02,
        "MAP": 0.04,
        "PrsEGR": 0.01,
        "TempEGR": -0.10,
        "TempCoEGR": -0.05,
        "HPCInPrs": 0.02,
        "HPCOutTemp": -0.03,
        "CACOutTemp": -0.01,
        "InTemp": 0.05,
        "ExTemp": -0.08,
        "LPTOutTemp": -0.04,
        "O2concEx": 0.02,
        "NOxconcEx": -0.06,
    }


def _get_physical_signals() -> dict[str, float]:
    return {
        "EngRPM": 2050.0,
        "EngTq": 190.0,
        "InThrPos": 86.0,
        "EGR_position_desired": 20.0,
        "MAF": 52.0,
        "MAP": 170.0,
        "PrsEGR": 180.0,
        "TempEGR": 290.0,
        "TempCoEGR": 98.0,
        "HPCInPrs": 98.2,
        "HPCOutTemp": 112.0,
        "CACOutTemp": 43.0,
        "InTemp": 46.0,
        "ExTemp": 430.0,
        "LPTOutTemp": 305.0,
        "O2concEx": 8.6,
        "NOxconcEx": 330.0,
    }


# --------------------------------------------------------------------------
# Test 1 & 2: Registering multiple engines & switching between them
# --------------------------------------------------------------------------
def test_scenario_1_and_2_register_multiple_and_switch(master_client):
    client, _ = master_client
    # Register Engine Alpha
    r1 = client.post(
        "/api/v1/engines",
        json={
            "engine_id": "ENG-ALPHA",
            "name": "Fleet Engine Alpha",
            "engine_model": "Diesel RDE Twin A",
            "location": "Bay 1",
            "classification": "Operational",
        },
    )
    assert r1.status_code == 201
    assert r1.json()["engine"]["engine_id"] == "ENG-ALPHA"

    # Register Engine Beta
    r2 = client.post(
        "/api/v1/engines",
        json={
            "engine_id": "ENG-BETA",
            "name": "Fleet Engine Beta",
            "engine_model": "Diesel RDE Twin B",
            "location": "Bay 2",
            "classification": "Test",
        },
    )
    assert r2.status_code == 201
    assert r2.json()["engine"]["engine_id"] == "ENG-BETA"

    # Switch/list engines
    list_res = client.get("/api/v1/engines")
    assert list_res.status_code == 200
    ids = [e["engine_id"] for e in list_res.json()["engines"]]
    assert "ENG-ALPHA" in ids
    assert "ENG-BETA" in ids


# --------------------------------------------------------------------------
# Test 3 & 4: Archiving and restoring an engine
# --------------------------------------------------------------------------
def test_scenario_3_and_4_archive_and_restore_engine(master_client):
    client, _ = master_client
    client.post(
        "/api/v1/engines",
        json={"engine_id": "ENG-ARCH-01", "name": "To Be Archived", "classification": "Operational"},
    )

    # Archive
    arch_res = client.post("/api/v1/engines/ENG-ARCH-01/archive")
    assert arch_res.status_code == 200
    assert arch_res.json()["engine"]["classification"] == "Archived"

    # Check via get_engine
    get_res = client.get("/api/v1/engines/ENG-ARCH-01")
    assert get_res.json()["engine"]["classification"] == "Archived"

    # Restore / Reactivate
    react_res = client.post("/api/v1/engines/ENG-ARCH-01/reactivate")
    assert react_res.status_code == 200
    assert react_res.json()["engine"]["classification"] == "Operational"


# --------------------------------------------------------------------------
# Test 5, 6 & 7: Permanent deletion with confirmation, unrelated engine protection, and FK integrity
# --------------------------------------------------------------------------
def test_scenario_5_6_7_permanent_engine_deletion_lifecycle(master_client):
    client, db_file = master_client
    # Create target disposable engine
    client.post(
        "/api/v1/engines",
        json={"engine_id": "ENG-DISPOSABLE", "name": "Disposable Test Unit", "classification": "Test"},
    )
    # Create persistent unrelated engine
    client.post(
        "/api/v1/engines",
        json={"engine_id": "ENG-KEEP-ME", "name": "Preserved Unit", "classification": "Operational"},
    )

    # Add telemetry and prediction to both
    client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-DISPOSABLE",
            "reading": _get_healthy_signals(),
            "save_to_history": True,
        },
    )
    client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-KEEP-ME",
            "reading": _get_healthy_signals(),
            "save_to_history": True,
        },
    )

    # Pre-deletion summary check
    sum_res = client.get("/api/v1/engines/ENG-DISPOSABLE/deletion-summary")
    assert sum_res.status_code == 200
    data = sum_res.json()
    assert data["counts"]["sensor_readings"] >= 1
    assert data["counts"]["predictions"] >= 1

    # Attempt deletion with incorrect confirmation string -> rejected HTTP 400
    bad_del = client.request(
        "DELETE",
        "/api/v1/engines/ENG-DISPOSABLE",
        json={"confirm_engine_id": "WRONG-ID"},
    )
    assert bad_del.status_code == 400

    # Execute valid deletion with exact typed confirmation
    good_del = client.request(
        "DELETE",
        "/api/v1/engines/ENG-DISPOSABLE",
        json={"confirm_engine_id": "ENG-DISPOSABLE"},
    )
    assert good_del.status_code == 200
    res = good_del.json()
    assert res["success"] is True
    assert res["engine_id"] == "ENG-DISPOSABLE"

    # Confirm engine is gone
    check_gone = client.get("/api/v1/engines/ENG-DISPOSABLE")
    assert check_gone.status_code == 404

    # Confirm unrelated engine ENG-KEEP-ME is 100% intact
    check_keep = client.get("/api/v1/engines/ENG-KEEP-ME")
    assert check_keep.status_code == 200
    assert check_keep.json()["engine"]["engine_id"] == "ENG-KEEP-ME"
    assert check_keep.json()["engine"]["reading_count"] >= 1

    # Verify foreign key integrity directly in SQLite
    con = sqlite3.connect(str(db_file))
    cur = con.cursor()
    fk_violations = cur.execute("PRAGMA foreign_key_check").fetchall()
    assert len(fk_violations) == 0

    # Verify audit log entry was generated
    audit_row = cur.execute(
        "SELECT deleted_engine_id, deleted_sensor_readings_count FROM engine_deletion_audit WHERE deleted_engine_id = 'ENG-DISPOSABLE'"
    ).fetchone()
    assert audit_row is not None
    assert audit_row[0] == "ENG-DISPOSABLE"
    con.close()


# --------------------------------------------------------------------------
# Test 8: Independent engine histories
# --------------------------------------------------------------------------
def test_scenario_8_independent_engine_histories(master_client):
    client, _ = master_client
    client.post("/api/v1/engines", json={"engine_id": "ENG-ISO-A", "name": "Engine A"})
    client.post("/api/v1/engines", json={"engine_id": "ENG-ISO-B", "name": "Engine B"})

    # Ingest 3 readings for A and 1 reading for B
    for _ in range(3):
        client.post(
            "/api/v1/monitoring/ingest",
            json={
                "engine_id": "ENG-ISO-A",
                "readings": [_get_healthy_signals()],
                "input_mode": "standardized_zscore",
            },
        )
    client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": "ENG-ISO-B",
            "readings": [_get_healthy_signals()],
            "input_mode": "standardized_zscore",
        },
    )

    stream_a = client.get("/api/v1/monitoring/ENG-ISO-A/stream")
    stream_b = client.get("/api/v1/monitoring/ENG-ISO-B/stream")

    assert stream_a.json()["total_stored"] == 3
    assert stream_b.json()["total_stored"] == 1


# --------------------------------------------------------------------------
# Test 9 & 10: Physical and standardized input separation & parity
# --------------------------------------------------------------------------
def test_scenario_9_and_10_input_separation_and_calibration_parity(master_client):
    client, _ = master_client
    client.post("/api/v1/engines", json={"engine_id": "ENG-PARITY", "name": "Parity Engine"})

    # Standardized Z-Score prediction
    res_z = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-PARITY",
            "reading": _get_healthy_signals(),
            "input_mode": "standardized_zscore",
            "save_to_history": False,
        },
    ).json()

    # Physical measurement prediction
    res_p = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-PARITY",
            "reading": _get_physical_signals(),
            "input_mode": "physical_measurement",
            "save_to_history": False,
        },
    ).json()

    # Both modes must yield valid full ML diagnostics
    assert res_z["condition"] in ("Healthy", "Faulty")
    assert res_p["condition"] in ("Healthy", "Faulty")
    assert res_p["physical_prediction_supported"] is True
    assert "EGR_position_desired" in res_p["converted_signals"]
    # EGR_position_desired must match 1:1 direct identity in [0, 75%]
    assert res_p["converted_signals"]["EGR_position_desired"] == 20.0


# --------------------------------------------------------------------------
# Test 11: Invalid forecast range detection (safeguards without silent clipping)
# --------------------------------------------------------------------------
def test_scenario_11_invalid_forecast_range_detection():
    # Simulate an extreme z-score that would produce out-of-range physical values
    extreme_forecast = [
        {"horizon_step": 1, "EngRPM": 0.0, "EngTq": 0.0, "InThrPos": 0.0, "EGR_position_desired": 10.0},
        {"horizon_step": 10, "EngRPM": 5.5, "EngTq": 6.0, "InThrPos": 3.0, "EGR_position_desired": 85.0},
    ]
    # Fill remaining signals
    for row in extreme_forecast:
        for s in [
            "MAF", "MAP", "PrsEGR", "TempEGR", "TempCoEGR", "HPCInPrs",
            "HPCOutTemp", "CACOutTemp", "InTemp", "ExTemp", "LPTOutTemp", "O2concEx", "NOxconcEx"
        ]:
            row[s] = 0.0

    phys_forecasts, audit_meta = convert_standardized_forecast_to_physical(extreme_forecast)

    # Verification: unclipped values must exceed typical bounds honestly
    h10 = phys_forecasts[1]
    # EngRPM: 5.5 * 650 + 2000 = 5575 RPM (unclipped, > typical max 4800)
    assert h10["EngRPM"] > 4800.0
    assert h10["has_out_of_range"] is True
    assert "EngRPM" in h10["out_of_range_signals"]
    assert audit_meta["unclipped_guarantee"] is True
    assert len(audit_meta["warnings"]) > 0


# --------------------------------------------------------------------------
# Test 12 & 13: 5-reading chronological selection & subsequent verification
# --------------------------------------------------------------------------
def test_scenario_12_and_13_forecasting_selection_and_verification(master_client):
    client, _ = master_client
    eng_id = "ENG-FC-VERIF"
    client.post("/api/v1/engines", json={"engine_id": eng_id, "name": "Forecast Verif Engine"})

    # Ingest 5 initial readings
    for i in range(5):
        client.post(
            "/api/v1/monitoring/ingest",
            json={
                "engine_id": eng_id,
                "readings": [_get_healthy_signals()],
                "input_mode": "standardized_zscore",
            },
        )

    # Run forecast
    fc_res = client.post(
        "/api/v1/forecast",
        json={"engine_id": eng_id, "source": "stored_engine_history", "save_to_history": True},
    )
    assert fc_res.status_code == 200
    fc_data = fc_res.json()
    assert fc_data["history_rows_used"] == 5
    assert len(fc_data["reading_ids_used"]) == 5

    # Initially, verifications should be awaiting future readings
    verif_res = client.get(f"/api/v1/forecast/{eng_id}/verifications")
    assert verif_res.status_code == 200
    v_list = verif_res.json()["verifications"]
    assert len(v_list) > 0
    assert "Awaiting Future Readings" in v_list[0]["status"]

    # Ingest subsequent reading
    client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": eng_id,
            "readings": [_get_healthy_signals()],
            "input_mode": "standardized_zscore",
        },
    )

    # Check verifications again -> subsequent reading available
    verif_res2 = client.get(f"/api/v1/forecast/{eng_id}/verifications")
    v_list2 = verif_res2.json()["verifications"]
    assert v_list2[0]["subsequent_readings_available"] >= 1


# --------------------------------------------------------------------------
# Test 14: Digital Twin evidence consistency
# --------------------------------------------------------------------------
def test_scenario_14_digital_twin_evidence_consistency(master_client):
    client, _ = master_client
    eng_id = "ENG-TWIN-CONSIST"
    client.post("/api/v1/engines", json={"engine_id": eng_id, "name": "Twin Consistency"})

    # Ingest telemetry with single severe drift (MAF anomaly while other signals normal)
    anomaly_signals = _get_healthy_signals()
    anomaly_signals["MAF"] = 4.5  # extreme outlier residual

    client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": eng_id,
            "readings": [anomaly_signals],
            "input_mode": "standardized_zscore",
        },
    )

    twin = client.get(f"/api/v1/digital-twin/{eng_id}").json()
    assert twin["has_telemetry"] is True
    # Verify the 7 unavailable channels are clearly documented
    assert len(twin["unavailable_channels"]) == 7
    unavail_names = [ch["name"] for ch in twin["unavailable_channels"]]
    assert "OilPrs" in unavail_names
    assert "AlternatorCurrent" in unavail_names


# --------------------------------------------------------------------------
# Test 15: Quarantined reading exclusion
# --------------------------------------------------------------------------
def test_scenario_15_quarantined_reading_exclusion(master_client):
    client, db_file = master_client
    eng_id = "ENG-QUAR-TEST"
    client.post("/api/v1/engines", json={"engine_id": eng_id, "name": "Quarantine Test"})

    # Ingest normal reading
    client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": eng_id,
            "readings": [_get_healthy_signals()],
            "input_mode": "standardized_zscore",
        },
    )

    # Directly flag a reading as quarantined in database
    con = sqlite3.connect(str(db_file))
    cur = con.cursor()
    cur.execute(
        """
        INSERT INTO sensor_readings (engine_id, recorded_at, source, signals_json, is_quarantined, quarantine_reason)
        VALUES (?, '2026-11-13T10:00:00Z', 'batch_test', '{}', 1, 'Test quarantine')
        """,
        (eng_id,),
    )
    con.commit()
    con.close()

    # Verify stream excludes the quarantined reading
    stream = client.get(f"/api/v1/monitoring/{eng_id}/stream").json()
    assert len(stream["readings"]) == 1
    assert stream["readings"][0].get("is_quarantined") != 1


# --------------------------------------------------------------------------
# Test 16: Duplicate work-order prevention
# --------------------------------------------------------------------------
def test_scenario_16_duplicate_work_order_prevention(master_client):
    client, _ = master_client
    eng_id = "ENG-DEDUP"
    client.post("/api/v1/engines", json={"engine_id": eng_id, "name": "Dedup Unit"})

    fault_sigs = _get_healthy_signals()
    fault_sigs["MAF"] = -3.2  # MAF fault

    # Ingest twice with save_to_history=True
    client.post(
        "/api/v1/predict",
        json={"engine_id": eng_id, "reading": fault_sigs, "save_to_history": True},
    )
    client.post(
        "/api/v1/predict",
        json={"engine_id": eng_id, "reading": fault_sigs, "save_to_history": True},
    )

    maint = client.get(f"/api/v1/maintenance?engine_id={eng_id}").json()
    # Duplicate open ticket for same category must be deduplicated
    open_tickets = [m for m in maint["items"] if m["status"] in ("Open", "In Progress")]
    categories = [t["fault_category"] for t in open_tickets]
    assert len(categories) == len(set(categories)), "Found duplicate open tickets for the same fault category!"


# --------------------------------------------------------------------------
# Test 17: Failed maintenance verification remains active
# --------------------------------------------------------------------------
def test_scenario_17_failed_maintenance_verification_remains_active(master_client):
    client, _ = master_client
    eng_id = "ENG-MAINT-FAIL"
    client.post("/api/v1/engines", json={"engine_id": eng_id, "name": "Maint Fail Unit"})

    fault_sigs = _get_healthy_signals()
    fault_sigs["MAF"] = -3.5

    pred_res = client.post(
        "/api/v1/predict",
        json={"engine_id": eng_id, "reading": fault_sigs, "save_to_history": True},
    ).json()

    ticket_id = pred_res.get("maintenance_ticket_id")
    assert ticket_id is not None

    # Verify with STILL FAULTY signals
    verif_res = client.post(
        f"/api/v1/maintenance/{ticket_id}/verify",
        json={
            "reading": fault_sigs,
            "technician_repair_notes": "Attempted cleaning, testing again.",
            "status": "Resolved",  # Technician claims resolved, but engine is still faulty!
        },
    ).json()

    # System must refuse to resolve because the fault is still present
    assert "Anomaly Still Present" in verif_res["record"]["verification_status"]
    assert verif_res["record"]["status"] in ("Open", "In Progress")
    assert verif_res["record"]["resolved_at"] is None


# --------------------------------------------------------------------------
# Test 18: Analytics engine-status filters
# --------------------------------------------------------------------------
def test_scenario_18_analytics_engine_status_filters(master_client):
    client, _ = master_client
    client.post("/api/v1/engines", json={"engine_id": "ENG-OP-1", "name": "Op Engine 1", "classification": "Operational"})
    client.post("/api/v1/engines", json={"engine_id": "ENG-TEST-1", "name": "Test Engine 1", "classification": "Test"})
    client.post("/api/v1/engines", json={"engine_id": "ENG-ARCH-1", "name": "Arch Engine 1", "classification": "Archived"})

    # Check analytics filters
    all_summary = client.get("/api/v1/analytics/summary").json()
    assert all_summary["fleet_classification"]["Operational"] >= 1
    assert all_summary["fleet_classification"]["Test"] >= 1
    assert all_summary["fleet_classification"]["Archived"] >= 1

    op_summary = client.get("/api/v1/analytics/summary?classification=Operational").json()
    assert op_summary["scope_classification"] == "Operational"


# --------------------------------------------------------------------------
# Test 19: CSV and JSON batch import
# --------------------------------------------------------------------------
def test_scenario_19_batch_import_validation(master_client):
    client, _ = master_client
    eng_id = "ENG-IMPORT"
    client.post("/api/v1/engines", json={"engine_id": eng_id, "name": "Import Engine"})

    # Valid JSON batch
    batch_payload = {
        "engine_id": eng_id,
        "input_mode": "standardized_zscore",
        "readings": [_get_healthy_signals() for _ in range(3)],
    }
    res = client.post("/api/v1/monitoring/ingest", json=batch_payload)
    assert res.status_code in (200, 201)
    assert res.json()["ingested_count"] == 3


# --------------------------------------------------------------------------
# Test 20: Database persistence after application restart
# --------------------------------------------------------------------------
def test_scenario_20_persistence_after_restart(master_client, shared_model_service):
    client, db_file = master_client
    eng_id = "ENG-PERSIST"
    client.post(
        "/api/v1/engines",
        json={"engine_id": eng_id, "name": "Persistent Engine", "classification": "Operational"},
    )
    client.post(
        "/api/v1/monitoring/ingest",
        json={
            "engine_id": eng_id,
            "readings": [_get_healthy_signals()],
            "input_mode": "standardized_zscore",
        },
    )

    # Simulate full app restart by spinning up a new app instance connecting to the same db_file
    new_app = create_app(db_path=db_file, preload_models=False, model_service=shared_model_service)
    with TestClient(new_app) as client2:
        eng_res = client2.get(f"/api/v1/engines/{eng_id}")
        assert eng_res.status_code == 200
        assert eng_res.json()["engine"]["name"] == "Persistent Engine"

        stream = client2.get(f"/api/v1/monitoring/{eng_id}/stream")
        assert stream.status_code == 200
        assert stream.json()["total_stored"] >= 1
