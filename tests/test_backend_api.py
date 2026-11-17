"""Comprehensive verification suite for AutoGuard AI V2 Backend."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import create_app
from backend.services.model_service import ModelService


@pytest.fixture(scope="module")
def shared_ml() -> ModelService:
    ml = ModelService()
    ml.load()
    return ml


@pytest.fixture()
def client(tmp_path: Path, shared_ml: ModelService) -> TestClient:
    db_file = tmp_path / "test_autoguard_v2.db"
    app = create_app(db_path=db_file, preload_models=False, model_service=shared_ml)
    with TestClient(app) as tc:
        yield tc


@pytest.fixture(scope="module")
def sample_presets() -> dict:
    path = ROOT / "artifacts" / "sample_sequences_v2.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_health_schema_and_presets(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["models_loaded"] == {
        "binary_classifier_v2": True,
        "multiclass_classifier_v2": True,
        "sensor_forecaster_v2": True,
    }

    schema_resp = client.get("/api/v1/sensors/schema")
    assert schema_resp.status_code == 200
    schema = schema_resp.json()
    req_names = {s["name"] for s in schema["required_signals"]}
    assert len(req_names) == 17
    assert "EngRPM" in req_names
    assert "ExTemp" in req_names
    assert "ExPrs" not in req_names
    opt_names = {s["name"] for s in schema["optional_parameters"]}
    assert "ExPrs" in opt_names
    unsup_names = {s["name"] for s in schema["unsupported_parameters"]}
    for expected in ("CHT", "FuelFlow", "OilTemp", "OilPrs", "Vibration", "BatteryVoltage", "AlternatorCurrent"):
        assert expected in unsup_names

    presets_resp = client.get("/api/v1/sensors/presets")
    assert presets_resp.status_code == 200
    assert len(presets_resp.json()["classes_available"]) == 10


def test_real_inputs_produce_distinct_ml_predictions(client: TestClient, sample_presets: dict) -> None:
    # 1. Healthy sequence -> Healthy prediction, Low priority, no open maintenance ticket
    healthy_seq = sample_presets["Healthy"]["steps"][:12]
    r_h = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-H", "sequence": healthy_seq, "include_forecast": True},
    )
    assert r_h.status_code == 200
    dh = r_h.json()
    assert dh["condition"] == "Healthy"
    assert dh["predicted_fault_category"] == "Healthy"
    assert dh["priority"] == "Low"
    assert dh["maintenance_ticket_id"] is None
    assert dh["temporal_context_rows"] == 12
    assert dh["forecast"]["supported"] is True
    assert dh["rul"]["supported"] is False
    assert dh["rul"]["rul_value"] is None

    # 2. MAFLowDrift_70 sequence -> Faulty + MAFLowDrift_70 + maintenance ticket created
    maf_seq = sample_presets["MAFLowDrift_70"]["steps"][:12]
    r_maf = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-MAF", "sequence": maf_seq},
    )
    assert r_maf.status_code == 200
    dmaf = r_maf.json()
    assert dmaf["condition"] == "Faulty"
    assert dmaf["predicted_fault_category"] == "MAFLowDrift_70"
    assert dmaf["fault_probability"] > 0.8
    assert dmaf["priority"] in ("High", "Critical")
    assert dmaf["maintenance_ticket_id"] is not None
    assert "MAF" in dmaf["top_sensor_residuals_z"]
    assert abs(sum(dmaf["class_probabilities"].values()) - 1.0) < 1e-3

    # 3. MAPLowDrift_70 sequence -> Faulty + MAPLowDrift_70 + MAP in top residuals
    map_seq = sample_presets["MAPLowDrift_70"]["steps"][:12]
    r_map = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-MAP", "sequence": map_seq},
    )
    assert r_map.status_code == 200
    dmap = r_map.json()
    assert dmap["condition"] == "Faulty"
    assert dmap["predicted_fault_category"] == "MAPLowDrift_70"
    assert "MAP" in dmap["top_sensor_residuals_z"]

    # 4. EGVClog_10 sequence -> Faulty + EGVClog_10
    egv_seq = sample_presets["EGVClog_10"]["steps"][:12]
    r_egv = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-EGV", "sequence": egv_seq},
    )
    assert r_egv.status_code == 200
    degv = r_egv.json()
    assert degv["condition"] == "Faulty"
    assert degv["predicted_fault_category"] == "EGVClog_10"


def test_unsupported_fields_exprs_alias_and_validation(client: TestClient, sample_presets: dict) -> None:
    row = dict(sample_presets["Healthy"]["steps"][0])
    # Replace PrsEGR with optional ExPrs alias + add unsupported UI signals
    row["ExPrs"] = row.pop("PrsEGR")
    row["CHT"] = 212.5
    row["OilPrs"] = 45.2
    row["Vibration"] = 0.75
    row["BatteryVoltage"] = 12.7
    row["AlternatorCurrent"] = 62.0

    r = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-ALIAS", "reading": row, "include_forecast": True},
    )
    assert r.status_code == 200
    d = r.json()
    for k in ("CHT", "OilPrs", "Vibration", "BatteryVoltage", "AlternatorCurrent"):
        assert k in d["ignored_unsupported_fields"]
    # Single reading cannot trigger time-series forecast
    assert d["forecast"]["supported"] is False

    # Out-of-range RPM triggers explicit training-bounds warning
    oor_row = dict(sample_presets["Healthy"]["steps"][0])
    oor_row["EngRPM"] = 3500.0
    r_oor = client.post("/api/v1/predict", json={"engine_id": "ENG-OOR", "reading": oor_row})
    assert r_oor.status_code == 200
    assert any("EngRPM outside training range" in w for w in r_oor.json()["range_warnings"])

    # Invalid NaN string rejected cleanly
    bad_row = dict(sample_presets["Healthy"]["steps"][0])
    bad_row["MAF"] = "not-a-number"
    r_bad = client.post("/api/v1/predict", json={"engine_id": "ENG-BAD", "reading": bad_row})
    assert r_bad.status_code == 422


def test_forecasting_requirements_and_execution(client: TestClient, sample_presets: dict) -> None:
    req_resp = client.get("/api/v1/forecast/requirements")
    assert req_resp.status_code == 200
    assert req_resp.json()["supported"] is True
    assert req_resp.json()["supported_horizons"] == [1, 3, 5, 10]

    # Too short sequence (<5 steps) rejected cleanly
    short_seq = sample_presets["Healthy"]["steps"][:3]
    r_short = client.post("/api/v1/forecast", json={"engine_id": "ENG-FC-SHORT", "sequence": short_seq})
    assert r_short.status_code == 422

    # Valid 15-step sequence succeeds and returns multi-horizon forecasts + projected fault risk
    good_seq = sample_presets["MAFLowDrift_70"]["steps"][:15]
    r_ok = client.post("/api/v1/forecast", json={"engine_id": "ENG-FC-OK", "sequence": good_seq})
    assert r_ok.status_code == 200
    df_out = r_ok.json()
    assert df_out["horizons"] == [1, 3, 5, 10]
    assert len(df_out["forecasts"]) == 4
    assert "horizon_5" in df_out["projected_fault_risk"]
    assert "horizon_10" in df_out["projected_fault_risk"]


def test_rul_never_fabricates_values(client: TestClient, sample_presets: dict) -> None:
    r_get = client.get("/api/v1/rul")
    assert r_get.status_code == 200
    assert r_get.json()["supported"] is False
    assert r_get.json()["rul_value"] is None
    assert r_get.json()["status"] == "UNSUPPORTED_INSUFFICIENT_DATA"

    r_post = client.post(
        "/api/v1/rul",
        json={"engine_id": "ENG-RUL", "reading": sample_presets["EGVClog_10"]["steps"][0]},
    )
    assert r_post.status_code == 200
    body = r_post.json()
    assert body["supported"] is False
    assert body["rul_value"] is None
    assert body["instantaneous_anomaly_indicator"]["health_residual_norm"] > 0.0


def test_end_to_end_monitoring_digital_twin_maintenance_and_analytics(
    client: TestClient, sample_presets: dict
) -> None:
    # Register engine
    r_eng = client.post(
        "/api/v1/engines",
        json={
            "engine_id": "ENG-FLEET-42",
            "name": "Fleet Diesel Rig #42",
            "location": "Dyno Cell B",
        },
    )
    assert r_eng.status_code == 201

    # Ingest 15 MAPLowDrift_70 steps and trigger prediction on latest
    steps = sample_presets["MAPLowDrift_70"]["steps"][:15]
    r_ing = client.post(
        "/api/v1/monitoring/ingest",
        json={"engine_id": "ENG-FLEET-42", "readings": steps, "run_prediction_on_latest": True},
    )
    assert r_ing.status_code == 200
    ing_data = r_ing.json()
    assert ing_data["ingested_count"] == 15
    assert ing_data["latest_prediction"]["condition"] == "Faulty"
    pred_id = ing_data["latest_prediction"]["prediction_id"]
    maint_id = ing_data["latest_prediction"]["maintenance_ticket_id"]
    assert maint_id is not None

    # Stream retrieval
    r_stream = client.get("/api/v1/monitoring/ENG-FLEET-42/stream?limit=20")
    assert r_stream.status_code == 200
    assert r_stream.json()["count"] == 15

    # Digital Twin check
    r_twin = client.get("/api/v1/digital-twin/ENG-FLEET-42")
    assert r_twin.status_code == 200
    twin = r_twin.json()
    assert twin["has_telemetry"] is True
    assert len(twin["subsystems"]) == 4
    boost_sub = next(s for s in twin["subsystems"] if s["subsystem_id"] == "boost_map_subsystem")
    assert boost_sub["status"] in ("Watch", "Abnormal")
    exh_sub = next(s for s in twin["subsystems"] if s["subsystem_id"] == "exhaust_subsystem")
    assert exh_sub["status"] in ("Normal", "Watch")  # Not blindly marked Abnormal when its sensors aren't abnormal

    # Stored history forecast using ingested telemetry (strictly 5 previous readings)
    r_fc = client.post("/api/v1/forecast", json={"engine_id": "ENG-FLEET-42"})
    assert r_fc.status_code == 200
    assert r_fc.json()["source"] == "stored_engine_history"
    assert r_fc.json()["history_rows_used"] == 5

    # Prediction history & detail
    r_hist = client.get("/api/v1/predictions/history?engine_id=ENG-FLEET-42")
    assert r_hist.status_code == 200
    assert r_hist.json()["total"] == 1
    r_det = client.get(f"/api/v1/predictions/{pred_id}")
    assert r_det.status_code == 200
    assert r_det.json()["maintenance_record"]["id"] == maint_id

    # Maintenance update workflow (unverified close blocked; verification required to resolve)
    r_patch_blocked = client.patch(
        f"/api/v1/maintenance/{maint_id}",
        json={"status": "Resolved", "technician_notes": "Attempt unverified close."},
    )
    assert r_patch_blocked.status_code == 400
    assert "verification_status must be 'Verified Restored'" in r_patch_blocked.json()["detail"]

    healthy_reading = sample_presets["Healthy"]["steps"][0]
    r_verify = client.post(
        f"/api/v1/maintenance/{maint_id}/verify",
        json={
            "reading": healthy_reading,
            "technician_repair_notes": "Replaced faulty MAP sensor and pressure-tested CAC.",
            "status": "Resolved",
        },
    )
    assert r_verify.status_code == 200
    assert r_verify.json()["record"]["status"] == "Resolved"
    assert r_verify.json()["record"]["resolved_at"] is not None

    # Analytics summary & engine diagnostic report (includes initial fault prediction + verification prediction)
    r_sum = client.get("/api/v1/analytics/summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["total_predictions"] == 2
    assert r_sum.json()["maintenance_by_status"]["Resolved"] == 1

    r_rep = client.get("/api/v1/analytics/report/ENG-FLEET-42")
    assert r_rep.status_code == 200
    assert r_rep.json()["prediction_stats"]["total_predictions"] == 2

    r_metrics = client.get("/api/v1/models/metrics")
    assert r_metrics.status_code == 200
    assert "binary_v2" in r_metrics.json()
    assert "forecasting_v2" in r_metrics.json()


def test_all_ten_presets_and_maintenance_safety_regressions(
    client: TestClient, sample_presets: dict
) -> None:
    """Verify all 10 classes + manual synthetic readings + conflict/evidence safety rules."""
    # 1. All 9 fault presets + Healthy through public /predict
    for cls_name, payload in sample_presets.items():
        seq = payload["steps"][:15]
        r = client.post("/api/v1/predict", json={"engine_id": f"REG-{cls_name}", "sequence": seq})
        assert r.status_code == 200
        d = r.json()
        assert d["temporal_context_rows"] == 15
        if cls_name == "Healthy":
            assert d["condition"] == "Healthy"
            assert d["priority"] == "Low"
        else:
            assert d["condition"] == "Faulty"
            assert d["priority"] in ("Medium", "High", "Critical")
            assert d["maintenance_ticket_id"] is not None

    # 2. Manual handcrafted baseline vs manual MAF/MAP perturbations (not preset copies)
    cruising = {
        "TempEGR": 0.45, "HPCInPrs": 0.35, "EngRPM": 0.60, "CACOutTemp": 0.30,
        "MAF": 0.55, "EngTq": 0.50, "O2concEx": -0.35, "TempCoEGR": 0.40,
        "ExTemp": 0.50, "InThrPos": 0.50, "NOxconcEx": 0.40, "PrsEGR": 0.45,
        "HPCOutTemp": 0.45, "InTemp": 0.25, "LPTOutTemp": 0.45, "MAP": 0.55,
        "EGR_position_desired": 30.0,
    }
    r_base = client.post(
        "/api/v1/predict",
        json={"engine_id": "MAN-BASE", "reading": cruising, "use_history_context": False},
    )
    assert r_base.status_code == 200
    assert r_base.json()["condition"] == "Healthy"
    # Single-snapshot warning must be surfaced in evidence_warnings
    assert any("1 sequential reading" in w for w in r_base.json()["maintenance"]["evidence_warnings"])

    maf_drop = dict(cruising, MAF=-1.80, O2concEx=0.85)
    r_maf = client.post(
        "/api/v1/predict",
        json={"engine_id": "MAN-MAF", "reading": maf_drop, "use_history_context": False},
    )
    assert r_maf.status_code == 200
    assert r_maf.json()["condition"] == "Faulty"
    assert "MAF" in r_maf.json()["top_sensor_residuals_z"]
    assert "maf" in r_maf.json()["maintenance"]["recommended_inspection"].lower()

    map_drop = dict(cruising, MAP=-1.85, HPCInPrs=0.40)
    r_map = client.post(
        "/api/v1/predict",
        json={"engine_id": "MAN-MAP", "reading": map_drop, "use_history_context": False},
    )
    assert r_map.status_code == 200
    assert r_map.json()["condition"] == "Faulty"
    assert "MAP" in r_map.json()["top_sensor_residuals_z"]
    assert "map" in r_map.json()["maintenance"]["recommended_inspection"].lower()

    # 3. Direct unit-test regression on reverse conflict (Binary Healthy vs MC EGVClog_10):
    # Must NEVER assign Critical priority.
    from backend.services.maintenance_engine import build_maintenance_recommendation

    rev = build_maintenance_recommendation(
        condition="Healthy",
        fault_probability=0.0009,
        predicted_fault_category="EGVClog_10",
        multiclass_confidence=0.96,
        signal_values=cruising,
        xs_residuals={"TempEGR": 1.8, "MAF": 0.4},
        op_residuals={"TempEGR": 1.1},
        health_residual_norm=1.2,
        range_warnings=[],
        temporal_context_rows=15,
    )
    assert rev["priority"] == "Low"
    assert "unconfirmed" in rev["suspected_fault"].lower()
    assert any("Model disagreement" in w for w in rev["evidence_warnings"])

    # 4. Out-of-range forecast warning check + out-of-range Critical block check
    oor_seq = [dict(sample_presets["Healthy"]["steps"][0], EngRPM=2400.0) for _ in range(10)]
    r_fc_oor = client.post("/api/v1/forecast", json={"engine_id": "OOR-FC", "sequence": oor_seq})
    assert r_fc_oor.status_code == 200
    assert any("EngRPM outside training range" in w for w in r_fc_oor.json()["warnings"])

    r_oor_pred = client.post(
        "/api/v1/predict",
        json={"engine_id": "OOR-GUARD", "reading": oor_seq[0], "use_history_context": False},
    )
    assert r_oor_pred.status_code == 200
    assert r_oor_pred.json()["priority"] != "Critical"
    assert any("Out-of-training-range" in w for w in r_oor_pred.json()["maintenance"]["evidence_warnings"])


def test_sensor_level_predictive_maintenance(client: TestClient, sample_presets: dict) -> None:
    """Verify automatic Sensor-Level Predictive Maintenance across real, manual, and partial inputs."""
    # 1. Capabilities catalog check
    cap = client.get("/api/v1/sensors/capabilities")
    assert cap.status_code == 200
    cb = cap.json()
    assert len(cb["reliable_primary_sensors"]) == 10
    assert len(cb["contextual_secondary_sensors"]) == 5
    assert len(cb["operating_reference_inputs"]) == 2
    assert len(cb["unsupported_sensors"]) == 7

    # 2. Healthy sequence: must NOT force abnormal sensors
    r_h = client.post(
        "/api/v1/predict",
        json={"engine_id": "SENS-H", "sequence": sample_presets["Healthy"]["steps"][:15]},
    )
    assert r_h.status_code == 200
    sd_h = r_h.json()["sensor_diagnostics"]
    assert sd_h["abnormal_sensor_count"] == 0
    assert sd_h["optional_alias_status"]["actual_reading"] == "Not Provided"
    assert all(u["actual_reading"] == "Not Provided" for u in sd_h["unsupported_sensors_status"])

    # 3. MAPLowDrift_70 sequence: isolates MAP with all 9 required fields + deduplicated secondary sensors
    r_map = client.post(
        "/api/v1/predict",
        json={"engine_id": "SENS-MAP", "sequence": sample_presets["MAPLowDrift_70"]["steps"][:15]},
    )
    assert r_map.status_code == 200
    sd_map = r_map.json()["sensor_diagnostics"]
    assert sd_map["abnormal_sensor_count"] >= 1
    map_entry = next(s for s in sd_map["abnormal_sensors"] if s["sensor_name"] == "MAP")
    assert map_entry["role_in_diagnosis"] == "primary_fault_driver"
    assert map_entry["maintenance_priority"] == "Critical"
    assert "cross_sensor_expected" in map_entry["expected_healthy_baseline"]
    assert "cross_sensor_residual_z" in map_entry["measured_deviation"]
    assert len(map_entry["possible_causes"]) >= 1
    assert len(map_entry["recommended_inspection"]) >= 1
    assert len(map_entry["suggested_actions"]) >= 1

    # Coupled downstream sensors should be flagged secondary (never falsely marked primary Critical)
    coupled = [s for s in sd_map["abnormal_sensors"] if s["role_in_diagnosis"] == "coupled_downstream_effect"]
    for c_entry in coupled:
        assert c_entry["maintenance_priority"] in ("Low", "Medium")
        assert "do not replace" in " ".join(c_entry["suggested_actions"]).lower()

    # 4. Partial submission via /api/v1/sensors/diagnose with Not Provided sensors (never fabricated)
    partial_payload = {
        "EngRPM": 0.60,
        "EngTq": 0.50,
        "MAP": -2.20,
        "OilPrs": 40.0,  # unsupported UI reading
    }
    r_part = client.post(
        "/api/v1/sensors/diagnose",
        json={"engine_id": "SENS-PARTIAL", "reading": partial_payload, "use_history_context": False},
    )
    assert r_part.status_code == 200
    dp = r_part.json()
    assert dp["mode"] == "partial_operating_baseline_only"
    assert dp["full_ml_prediction_ran"] is False
    assert "MAF" in dp["missing_required_signals"]
    maf_rep = next(s for s in dp["sensor_reports"] if s["sensor_name"] == "MAF")
    assert maf_rep["actual_reading"] == "Not Provided"
    assert maf_rep["status"] == "Not Provided"
    oil_rep = next(s for s in dp["unsupported_sensors_status"] if s["sensor_name"] == "OilPrs")
    assert oil_rep["actual_reading"] == 40.0
    assert oil_rep["status"] == "Unsupported"

    # 5. Partial submission missing EngRPM/EngTq: cannot compute operating baseline without fabricating
    r_no_op = client.post(
        "/api/v1/sensors/diagnose",
        json={"engine_id": "SENS-NOOP", "reading": {"MAP": -2.0}, "use_history_context": False},
    )
    assert r_no_op.status_code == 200
    map_no_op = next(s for s in r_no_op.json()["sensor_reports"] if s["sensor_name"] == "MAP")
    assert "Operating Context Missing" in map_no_op["status"]
    map_st_noop = next(s for s in r_no_op.json()["sensor_statuses"] if s["sensor_name"] == "MAP")
    assert map_st_noop["status"] == "Cannot Evaluate"

    # 6. Full sensor_statuses coverage (17 entries), stream_audit, forecast history & separated analytics
    assert len(sd_map["sensor_statuses"]) == 17
    assert any(s["status"] == "Abnormal" for s in sd_map["sensor_statuses"])
    assert any(s["status"] == "Normal" for s in sd_map["sensor_statuses"])

    r_diag_hist = client.get("/api/v1/sensors/diagnostics/history?engine_id=SENS-PARTIAL")
    assert r_diag_hist.status_code == 200 and r_diag_hist.json()["total"] >= 1

    r_stream = client.get("/api/v1/monitoring/SENS-MAP/stream")
    assert r_stream.status_code == 200 and "stream_audit" in r_stream.json()

    r_sum_eng = client.get("/api/v1/analytics/summary?engine_id=SENS-PARTIAL")
    assert r_sum_eng.status_code == 200
    assert r_sum_eng.json()["total_predictions"] == 0
    assert r_sum_eng.json()["total_sensor_diagnostic_runs"] >= 1


def test_four_workflow_enhancements_and_scenarios(client: TestClient, sample_presets: dict) -> None:
    """Validate all four workflow enhancements and 11 testing scenarios."""
    from backend.services.model_service import ModelService

    # -------------------------------------------------------------------------
    # Scenario 1: Healthy engine with normal sensor evidence
    # -------------------------------------------------------------------------
    h_seq = sample_presets["Healthy"]["steps"][:15]
    r_h = client.post("/api/v1/predict", json={"engine_id": "SCEN-HEALTHY", "sequence": h_seq})
    assert r_h.status_code == 200
    dh = r_h.json()
    assert dh["condition"] == "Healthy"
    assert dh["predicted_fault_category"] == "Healthy"
    assert dh["fault_probability"] < 0.20
    assert dh["priority"] == "Low"
    assert dh["maintenance_ticket_id"] is None

    # Component health: all 4 subsystems, zero Abnormal sensors
    assert len(dh["component_health"]) == 4
    for comp in dh["component_health"]:
        assert comp["status"] in ("Normal", "Watch")
        assert len(comp["abnormal_sensors_in_subsystem"]) == 0
        assert comp["health_score"] >= 60.0

    # Evidence consistency
    fec_h = dh["fault_evidence_consistency"]
    assert fec_h["consistency_status"] == "Consistent"
    assert fec_h["insufficient_category_evidence"] is False
    assert len(fec_h["supporting_evidence"]) >= 1
    assert len(fec_h["conflicting_evidence"]) == 0

    # Structured maintenance fields
    m_h = dh["maintenance"]
    assert m_h["fault_confirmation_status"] in ("Healthy Baseline (No Fault Detected)", "Suspected Outlier (Watch Advisory)")
    assert "routine" in m_h["what_to_inspect"].lower() or "inspect" in m_h["what_to_inspect"].lower()
    assert len(m_h["inspection_order"]) >= 1
    assert "Never replace physical components solely" in m_h["no_replacement_rule"]

    # Also verify pure healthy baseline (step 0, low residuals < 3.5z)
    r_step0 = client.post("/api/v1/predict", json={"engine_id": "SCEN-STEP0", "reading": h_seq[0]})
    assert r_step0.status_code == 200
    m_step0 = r_step0.json()["maintenance"]
    assert m_step0["fault_confirmation_status"] == "Healthy Baseline (No Fault Detected)"

    # -------------------------------------------------------------------------
    # Scenario 2: Healthy classification with multiple Watch sensors
    # -------------------------------------------------------------------------
    # The real drive-cycle Healthy sequence has multiple Watch sensors due to transient dynamics
    watch_sensors = [s["sensor_name"] for s in dh["sensor_diagnostics"]["sensor_statuses"] if s["status"] == "Watch"]
    assert len(watch_sensors) >= 2, f"Expected multiple Watch sensors, got {watch_sensors}"
    assert dh["condition"] == "Healthy"
    assert dh["priority"] in ("Low", "Medium")
    assert any("Watch channel(s)" in s for s in dh["fault_evidence_consistency"]["supporting_evidence"])

    # -------------------------------------------------------------------------
    # Scenario 3: Faulty classification with no Abnormal sensor findings
    # -------------------------------------------------------------------------
    # When binary flags Faulty but 0 sensors exceed p99, evidence consistency must flag Conflicting/Subtle
    subtle_reading = dict(h_seq[-1])
    # Slight shifts on several channels that collectively trigger binary threshold but individually stay below p99
    subtle_res = client.app.state.ml._build_fault_evidence_consistency(
        condition="Faulty",
        p_fault=0.88,
        threshold=0.74,
        mc_label="EGVClog_30",
        mc_conf=0.62,
        res_norm=1.9,
        sensor_diagnostics={"sensor_statuses": [{"sensor_name": s, "status": "Normal"} for s in [
            "EngRPM", "EngTq", "TempEGR", "TempCoEGR", "PrsEGR", "EGR_position_desired",
            "MAF", "MAP", "HPCInPrs", "HPCOutTemp", "CACOutTemp", "InTemp", "InThrPos",
            "ExTemp", "LPTOutTemp", "O2concEx", "NOxconcEx"
        ]]},
        xs_residuals={"TempEGR": 1.2, "PrsEGR": 1.1},
        range_warnings=[],
    )
    assert subtle_res["consistency_status"] == "Conflicting Evidence"
    assert any("ZERO individual sensors" in c for c in subtle_res["conflicting_evidence"])

    # -------------------------------------------------------------------------
    # Scenario 4: Each of the nine fault categories
    # -------------------------------------------------------------------------
    fault_categories = [
        "EGVClog_10", "EGVClog_20", "EGVClog_30",
        "MAFLowDrift_70", "MAFLowDrift_80", "MAFLowDrift_90",
        "MAPLowDrift_70", "MAPLowDrift_80", "MAPLowDrift_90",
    ]
    for f_cat in fault_categories:
        seq = sample_presets[f_cat]["steps"][:15]
        r_f = client.post("/api/v1/predict", json={"engine_id": f"SCEN-{f_cat}", "sequence": seq})
        assert r_f.status_code == 200
        df = r_f.json()
        assert df["condition"] == "Faulty", f"Failed for {f_cat}"
        assert df["predicted_fault_category"] == f_cat
        assert df["priority"] in ("Medium", "High", "Critical")

        # Component health
        assert len(df["component_health"]) == 4
        sub_id = "egr_subsystem" if "EGVClog" in f_cat else ("intake_maf_subsystem" if "MAFLowDrift" in f_cat else "boost_map_subsystem")
        comp_target = next(c for c in df["component_health"] if c["subsystem_id"] == sub_id)
        assert comp_target["status"] in ("Normal", "Watch", "Abnormal")
        # Severe fault categories must be diagnosed as Abnormal
        if f_cat in ("EGVClog_10", "MAFLowDrift_70", "MAPLowDrift_70"):
            assert comp_target["status"] == "Abnormal", f"{f_cat} should be Abnormal"

        # Structured recommendations
        m = df["maintenance"]
        assert m["fault_confirmation_status"] != ""
        assert len(m["what_to_inspect"]) > 5
        assert len(m["why_inspect"]) > 5
        assert len(m["inspection_order"]) >= 2
        assert "Never replace physical components" in m["no_replacement_rule"]

    # -------------------------------------------------------------------------
    # Scenario 5: Multiclass prediction conflicting with sensor evidence
    # -------------------------------------------------------------------------
    # e.g., Multiclass says EGVClog_10, but EGR sensors are normal while MAP is abnormal
    conflict_eval = client.app.state.ml._build_fault_evidence_consistency(
        condition="Faulty",
        p_fault=0.92,
        threshold=0.74,
        mc_label="EGVClog_10",
        mc_conf=0.78,
        res_norm=4.5,
        sensor_diagnostics={
            "sensor_statuses": [
                {"sensor_name": "MAP", "status": "Abnormal"},
                {"sensor_name": "TempEGR", "status": "Normal"},
                {"sensor_name": "TempCoEGR", "status": "Normal"},
                {"sensor_name": "PrsEGR", "status": "Normal"},
            ]
        },
        xs_residuals={"MAP": -4.2, "TempEGR": 0.1},
        range_warnings=[],
    )
    assert conflict_eval["consistency_status"] == "Conflicting Evidence"
    assert "Conflicting" in conflict_eval["effective_fault_display"]
    assert any("Conflicting sensor evidence" in conflict_eval["evidence_summary"] for _ in [1])

    # -------------------------------------------------------------------------
    # Scenario 6: Missing sensor readings
    # -------------------------------------------------------------------------
    r_partial = client.post(
        "/api/v1/sensors/diagnose",
        json={"engine_id": "SCEN-PARTIAL", "reading": {"EngRPM": 0.25, "EngTq": 0.35, "MAP": -2.4}},
    )
    assert r_partial.status_code == 200
    d_part = r_partial.json()
    assert d_part["full_ml_prediction_ran"] is False
    assert len(d_part["missing_required_signals"]) == 14
    for rep in d_part["sensor_reports"]:
        if rep["sensor_name"] not in ("EngRPM", "EngTq", "MAP"):
            assert rep["actual_reading"] == "Not Provided"
            assert rep["status"] == "Not Provided"

    # -------------------------------------------------------------------------
    # Scenario 7: Multiple sensor findings across different components
    # -------------------------------------------------------------------------
    map_seq = sample_presets["MAPLowDrift_70"]["steps"][:15]
    r_multi = client.post("/api/v1/predict", json={"engine_id": "SCEN-MULTI", "sequence": map_seq})
    assert r_multi.status_code == 200
    d_multi = r_multi.json()
    boost_comp = next(c for c in d_multi["component_health"] if c["subsystem_id"] == "boost_map_subsystem")
    exh_comp = next(c for c in d_multi["component_health"] if c["subsystem_id"] == "exhaust_subsystem")
    assert boost_comp["status"] == "Abnormal"
    # Exhaust subsystem has no primary defect so stays Normal or Watch
    assert exh_comp["status"] in ("Normal", "Watch")

    # -------------------------------------------------------------------------
    # Scenario 8: Work-order creation and completion without auto-clearing engine
    # -------------------------------------------------------------------------
    client.post("/api/v1/engines", json={"engine_id": "ENG-WO-TEST", "name": "Work Order Test Unit", "location": "Bay 3"})
    r_fault = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-WO-TEST", "sequence": map_seq, "save_to_history": True},
    )
    assert r_fault.status_code == 200
    df_wo = r_fault.json()
    wo_id = df_wo["maintenance_ticket_id"]
    assert wo_id is not None

    # Check engine is currently Faulty in engines table
    eng_before = client.get("/api/v1/engines/ENG-WO-TEST").json()["engine"]
    assert eng_before["status"] == "MAPLowDrift_70"

    # Attempt to update ticket status to Resolved (without verification re-test) -> must be blocked
    r_patch_blocked = client.patch(
        f"/api/v1/maintenance/{wo_id}",
        json={"status": "Resolved", "technician_notes": "Mechanic inspected boost pipe and tightened clamp."},
    )
    assert r_patch_blocked.status_code == 400
    assert "verification_status must be 'Verified Restored'" in r_patch_blocked.json()["detail"]

    # Technician updates notes and status to In Progress (allowed)
    r_patch = client.patch(
        f"/api/v1/maintenance/{wo_id}",
        json={"status": "In Progress", "technician_notes": "Mechanic inspected boost pipe and tightened clamp."},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["record"]["status"] == "In Progress"

    # CRITICAL VERIFICATION: Modifying ticket must NOT auto-set engine to Healthy!
    eng_after_patch = client.get("/api/v1/engines/ENG-WO-TEST").json()["engine"]
    assert eng_after_patch["status"] == "MAPLowDrift_70", "Ticket edits must NEVER automatically change engine status to Healthy!"

    # -------------------------------------------------------------------------
    # Scenario 9 & 10: Post-maintenance retest and Before-and-After comparison
    # -------------------------------------------------------------------------
    # Submit fresh 17-signal Healthy post-repair reading for verification (residual norm < 2.78)
    fresh_healthy_reading = dict(h_seq[0])
    r_verify_ok = client.post(
        f"/api/v1/maintenance/{wo_id}/verify",
        json={
            "reading": fresh_healthy_reading,
            "technician_repair_notes": "Post-repair dynamometer re-test confirms zero boost leakage and healthy airflow.",
            "status": "Resolved",
        },
    )
    assert r_verify_ok.status_code == 200
    v_data = r_verify_ok.json()
    assert v_data["record"]["verification_status"] == "Verified Restored"
    assert v_data["record"]["verification_reading_id"] is not None
    assert v_data["record"]["verification_prediction_id"] is not None

    # Verify side-by-side Before/After comparison object
    comp = v_data["comparison"]
    assert comp["record_id"] == wo_id
    assert comp["verification_verdict"] == "Verified Restored"
    assert comp["before_repair"]["condition"] == "Faulty"
    assert comp["before_repair"]["fault_category"] == "MAPLowDrift_70"
    assert comp["after_repair"]["condition"] == "Healthy"
    assert comp["after_repair"]["fault_category"] == "Healthy"
    assert comp["residual_norm_delta"] > 0, "Residual norm should have dropped after repair"

    # Now and ONLY now: engine status in engines table updated to Healthy by fresh verified prediction
    eng_verified = client.get("/api/v1/engines/ENG-WO-TEST").json()["engine"]
    assert eng_verified["status"] == "Healthy"

    # Also test verification retest with STILL FAULTY readings
    client.post("/api/v1/engines", json={"engine_id": "ENG-WO-RETEST", "name": "Work Order Retest Unit", "location": "Bay 4"})
    r_fault2 = client.post(
        "/api/v1/predict",
        json={"engine_id": "ENG-WO-RETEST", "sequence": map_seq, "save_to_history": True},
    )
    wo_id2 = r_fault2.json()["maintenance_ticket_id"]
    r_verify_fail = client.post(
        f"/api/v1/maintenance/{wo_id2}/verify",
        json={
            "reading": dict(map_seq[-1]),
            "technician_repair_notes": "Attempted repair but manifold leak was still present.",
            "status": "In Progress",
        },
    )
    assert r_verify_fail.status_code == 200
    v_fail_data = r_verify_fail.json()
    assert "Verification Failed" in v_fail_data["record"]["verification_status"]
    assert v_fail_data["comparison"]["after_repair"]["condition"] == "Faulty"
    eng_still_faulty = client.get("/api/v1/engines/ENG-WO-RETEST").json()["engine"]
    assert eng_still_faulty["status"] == "MAPLowDrift_70"

    # -------------------------------------------------------------------------
    # Scenario 11: Frozen artifacts & models untouched
    # -------------------------------------------------------------------------
    for model_file in [
        ROOT / "models" / "fault_classification" / "autoguard_binary_classifier_v2.joblib",
        ROOT / "models" / "fault_classification" / "autoguard_best_classifier_v2.joblib",
        ROOT / "models" / "forecasting" / "sensor_forecaster_v2.joblib",
        ROOT / "models" / "fault_classification" / "fault_label_encoder_v2.joblib",
    ]:
        assert model_file.exists(), f"Model file missing: {model_file}"
        assert model_file.stat().st_size > 500


def test_forecast_verification_against_subsequent_actual_readings(
    client: TestClient, sample_presets: dict
) -> None:
    """Verify forecast verification against subsequent actual readings for the same engine."""
    client.post(
        "/api/v1/engines",
        json={"engine_id": "ENG-VERIF-TEST", "name": "Verification Test Rig", "location": "Lab 1"},
    )
    healthy_steps = sample_presets["Healthy"]["steps"][:15]

    # 1. Ingest initial 10 steps with older timestamps
    initial_10 = []
    for idx, s in enumerate(healthy_steps[:10]):
        step_dict = dict(s)
        step_dict["recorded_at"] = f"2026-05-01T10:00:{idx:02d}Z"
        initial_10.append(step_dict)

    client.post(
        "/api/v1/monitoring/ingest",
        json={"engine_id": "ENG-VERIF-TEST", "readings": initial_10, "run_prediction_on_latest": False},
    )

    # 2. Trigger forecast and save to history
    r_fc = client.post(
        "/api/v1/forecast",
        json={"engine_id": "ENG-VERIF-TEST", "save_to_history": True},
    )
    assert r_fc.status_code == 200
    fc_data = r_fc.json()
    assert fc_data["source"] == "stored_engine_history"
    assert fc_data["forecast_id"] is not None

    # Check verifications before subsequent readings are ingested
    r_verif0 = client.get("/api/v1/forecast/ENG-VERIF-TEST/verifications")
    assert r_verif0.status_code == 200
    verif0_items = r_verif0.json()["verifications"]
    assert len(verif0_items) >= 1
    assert "Awaiting Future Readings" in verif0_items[0]["status"]

    # 3. Now ingest 4 subsequent readings with newer timestamps (after forecast created_at)
    subsequent_4 = []
    for idx, s in enumerate(healthy_steps[10:14]):
        step_dict = dict(s)
        step_dict["recorded_at"] = f"2026-05-01T12:00:{idx:02d}Z"
        subsequent_4.append(step_dict)

    client.post(
        "/api/v1/monitoring/ingest",
        json={"engine_id": "ENG-VERIF-TEST", "readings": subsequent_4, "run_prediction_on_latest": False},
    )

    # 4. Check verifications again - horizon 1 and horizon 3 must now be verified!
    r_verif1 = client.get("/api/v1/forecast/ENG-VERIF-TEST/verifications")
    assert r_verif1.status_code == 200
    verif1_items = r_verif1.json()["verifications"]
    assert len(verif1_items) >= 1
    v = verif1_items[0]
    assert v["status"] == "Verified"
    assert 1 in v["verified_horizons"]
    assert 3 in v["verified_horizons"]
    assert v["mean_mae"] is not None
    assert v["mean_rmse"] is not None
    assert "1" in v["verification_details"]
    assert "3" in v["verification_details"]
    h1 = v["verification_details"]["1"]
    assert "mae" in h1
    assert "rmse" in h1
    assert "sensor_errors" in h1
    assert "EngRPM" in h1["sensor_errors"]




