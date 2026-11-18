"""Automated Diagnostic Parity Verification Suite for AutoGuard AI V2.

Verifies complete diagnostic and functional parity between:
1. Standardized Z-Score Mode
2. Actual Physical Measurement Mode
"""

import hashlib
import json
from pathlib import Path
import pytest
import requests
from fastapi.testclient import TestClient
from backend.main import app as fastapi_app

BASE_URL = "http://127.0.0.1:8000"
_inproc_client = TestClient(fastapi_app)


class _RequestsOrTestClient:
    """Uses live server if running, else in-process TestClient."""

    def post(self, url: str, **kwargs):
        try:
            return requests.post(url, timeout=0.3, **kwargs)
        except Exception:
            path = url.replace(BASE_URL, "")
            return _inproc_client.post(path, **kwargs)

    def get(self, url: str, **kwargs):
        try:
            return requests.get(url, timeout=0.3, **kwargs)
        except Exception:
            path = url.replace(BASE_URL, "")
            return _inproc_client.get(path, **kwargs)


http = _RequestsOrTestClient()

FROZEN_HASHES = {
    "models/fault_classification/autoguard_best_classifier_v2.joblib": "1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374",
    "models/fault_classification/autoguard_binary_classifier_v2.joblib": "5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c",
    "models/fault_classification/fault_label_encoder_v2.joblib": "62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d",
    "models/forecasting/sensor_forecaster_v2.joblib": "dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e",
    "artifacts/sample_sequences_v2.json": "e7c0bd630ec1f27131f56ad4ee185a8784918c7335e9aebf8a9248d1ea26c376",
    "artifacts/binary_fault_report_v2.json": "68a9f5c18ab7cef01e9eb20a5d9787a5e22f14e02a5179047733c3f7edc17749",
    "artifacts/fault_classification_metrics_v2.json": "1a86c3a82a589354e66f2f0f8a06c16fb86a726ef7658e01ead6118bc6da1e83",
    "artifacts/sensor_forecasting_metrics_v2.json": "f893253922f32b84e9bb01a739745df502fa653ee5f62a6a92d13e2c72dbc46c",
    "artifacts/recording_split_manifest_v2.csv": "2f8807690f40ecc5527bb941e4ab6414a4c08dcf54d3f2f38474953162d11b6b",
}

ROW_530100_Z = {
    "EngRPM": 0.9542, "EngTq": 3.3878, "InThrPos": -1.8247, "EGR_position_desired": 11.0101,
    "MAF": 2.0989, "MAP": 2.752, "PrsEGR": 2.406, "TempEGR": 1.3787, "TempCoEGR": -0.248,
    "HPCInPrs": 2.6085, "HPCOutTemp": 1.9605, "CACOutTemp": 1.0262, "InTemp": -0.5239,
    "ExTemp": 2.1703, "LPTOutTemp": 1.0059, "O2concEx": -0.9723, "NOxconcEx": 5.0744
}

ROW_530100_PHYSICAL = {
    "EngRPM": 2620.2, "EngTq": 501.8, "InThrPos": 57.63, "EGR_position_desired": 11.01,
    "MAF": 102.6, "MAP": 280.6, "PrsEGR": 283.3, "TempEGR": 397.2, "TempCoEGR": 87.6,
    "HPCInPrs": 104.52, "HPCOutTemp": 178.6, "CACOutTemp": 54.3, "InTemp": 37.7,
    "ExTemp": 658.7, "LPTOutTemp": 380.5, "O2concEx": 5.39, "NOxconcEx": 1030.4
}

ROW_700500_Z = {
    "EngRPM": 0.0012, "EngTq": -0.0023, "InThrPos": 0.0015, "EGR_position_desired": 22.0,
    "MAF": 0.0005, "MAP": -0.0011, "PrsEGR": 0.0008, "TempEGR": -0.0019, "TempCoEGR": 0.0022,
    "HPCInPrs": 0.0001, "HPCOutTemp": -0.0007, "CACOutTemp": 0.0014, "InTemp": 0.0003,
    "ExTemp": -0.0016, "LPTOutTemp": 0.0009, "O2concEx": 0.0002, "NOxconcEx": -0.0018
}

ROW_700500_PHYSICAL = {
    "EngRPM": 2000.8, "EngTq": 179.8, "InThrPos": 85.02, "EGR_position_desired": 22.0,
    "MAF": 48.01, "MAP": 164.95, "PrsEGR": 175.04, "TempEGR": 279.84, "TempCoEGR": 95.07,
    "HPCInPrs": 98.0, "HPCOutTemp": 109.98, "CACOutTemp": 42.02, "InTemp": 45.0,
    "ExTemp": 419.82, "LPTOutTemp": 300.07, "O2concEx": 8.5, "NOxconcEx": 319.75
}


def test_frozen_artifact_hashes_untouched():
    """Verify that none of the 9 frozen model artifacts or split manifests were altered."""
    for rel_path, expected_hash in FROZEN_HASHES.items():
        p = Path(rel_path)
        assert p.exists(), f"Missing artifact: {rel_path}"
        actual_hash = hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual_hash == expected_hash, f"Hash mismatch for {rel_path}: {actual_hash} != {expected_hash}"


def test_row_530100_faulty_diagnostic_parity():
    """Verify Row 530100 produces 100% matching diagnostic results across both modes."""
    # 1. Standardized Z-Score mode
    req_z = {
        "engine_id": "ENG-PARITY-TEST",
        "input_mode": "standardized_zscore",
        "reading": ROW_530100_Z,
        "use_history_context": False,
        "save_to_history": False,
    }
    res_z = http.post(f"{BASE_URL}/api/v1/predict", json=req_z).json()

    # 2. Actual Physical Measurement mode
    req_p = {
        "engine_id": "ENG-PARITY-TEST",
        "input_mode": "physical_measurement",
        "reading": ROW_530100_PHYSICAL,
        "use_history_context": False,
        "save_to_history": False,
    }
    res_p = http.post(f"{BASE_URL}/api/v1/predict", json=req_p).json()

    # Assert Parity
    assert res_z["condition"] == "Faulty"
    assert res_p["condition"] == "Faulty"

    assert res_z["predicted_fault_category"] == "MAFLowDrift_70"
    assert res_p["predicted_fault_category"] == "MAFLowDrift_70"

    assert abs(res_z["fault_probability"] - res_p["fault_probability"]) < 1e-4
    assert abs(res_z["multiclass_confidence"] - res_p["multiclass_confidence"]) < 1e-4

    # Subsystem Health Parity
    sub_z = {s["subsystem_id"]: s for s in res_z["component_health"]}
    sub_p = {s["subsystem_id"]: s for s in res_p["component_health"]}
    assert sub_z["intake_maf_subsystem"]["status"] == "Abnormal"
    assert sub_p["intake_maf_subsystem"]["status"] == "Abnormal"
    assert abs(sub_z["intake_maf_subsystem"]["health_score"] - sub_p["intake_maf_subsystem"]["health_score"]) < 1.0

    # Sensor Statuses Parity
    abn_z = [s["sensor_name"] for s in res_z["sensor_diagnostics"]["abnormal_sensors"]]
    abn_p = [s["sensor_name"] for s in res_p["sensor_diagnostics"]["abnormal_sensors"]]
    assert "MAF" in abn_z
    assert "MAF" in abn_p

    # Physical mode dual-display metadata verification
    maf_p = next(s for s in res_p["sensor_diagnostics"]["sensor_statuses"] if s["sensor_name"] == "MAF")
    assert maf_p["physical_reading"] == 102.6
    assert maf_p["engineering_unit"] == "g/s"
    assert maf_p["status"] == "Abnormal"
    assert maf_p["physical_plausibility"] == "Plausible"
    assert abs(maf_p["measured_deviation"]["cross_sensor_residual_z"] - (-10.24)) < 0.1


def test_row_700500_healthy_diagnostic_parity():
    """Verify Row 700500 produces Healthy results across both modes."""
    req_z = {
        "engine_id": "ENG-PARITY-TEST",
        "input_mode": "standardized_zscore",
        "reading": ROW_700500_Z,
        "use_history_context": False,
        "save_to_history": False,
    }
    res_z = http.post(f"{BASE_URL}/api/v1/predict", json=req_z).json()

    req_p = {
        "engine_id": "ENG-PARITY-TEST",
        "input_mode": "physical_measurement",
        "reading": ROW_700500_PHYSICAL,
        "use_history_context": False,
        "save_to_history": False,
    }
    res_p = http.post(f"{BASE_URL}/api/v1/predict", json=req_p).json()

    assert res_z["condition"] == "Healthy"
    assert res_p["condition"] == "Healthy"
    assert res_z["fault_probability"] < 0.01
    assert res_p["fault_probability"] < 0.01
    assert res_z["predicted_fault_category"] == "Healthy"
    assert res_p["predicted_fault_category"] == "Healthy"
    assert len(res_z["sensor_diagnostics"]["abnormal_sensors"]) == 0
    assert len(res_p["sensor_diagnostics"]["abnormal_sensors"]) == 0

    for s in res_p["component_health"]:
        assert s["health_score"] == 100
        assert s["status"] == "Normal"


def test_physical_input_validation_and_safeguards():
    """Verify that invalid inputs are handled safely and trigger appropriate warnings."""
    # Invalid non-numeric input rejected cleanly
    bad_req = {
        "engine_id": "ENG-SAFE",
        "input_mode": "physical_measurement",
        "reading": {**ROW_700500_PHYSICAL, "EngRPM": "invalid-rpm"},
    }
    res_bad = http.post(f"{BASE_URL}/api/v1/predict", json=bad_req)
    assert res_bad.status_code == 422

    # Physical out-of-range value (e.g. 9500 RPM) triggers range warning but executes safely
    oor_req = {
        "engine_id": "ENG-SAFE",
        "input_mode": "physical_measurement",
        "reading": {**ROW_700500_PHYSICAL, "EngRPM": 9500.0},
        "use_history_context": False,
        "save_to_history": False,
    }
    res_oor = http.post(f"{BASE_URL}/api/v1/predict", json=oor_req).json()
    assert len(res_oor["range_warnings"]) > 0
    assert any("EngRPM" in w for w in res_oor["range_warnings"])


def test_work_order_integration_physical_mode():
    """Verify that a faulty physical diagnosis generates an actionable maintenance ticket with physical units."""
    import uuid
    test_eng_id = f"ENG-WO-{uuid.uuid4().hex[:6].upper()}"
    req = {
        "engine_id": test_eng_id,
        "input_mode": "physical_measurement",
        "reading": ROW_530100_PHYSICAL,
        "use_history_context": False,
        "save_to_history": True,
    }
    res = http.post(f"{BASE_URL}/api/v1/predict", json=req).json()
    ticket_id = res.get("maintenance_ticket_id")
    assert ticket_id is not None, f"Expected maintenance ticket to be generated for MAFLowDrift_70, got: {res}"

    # Verify ticket is accessible via maintenance API
    maint_res = http.get(f"{BASE_URL}/api/v1/maintenance?engine_id={test_eng_id}").json()
    assert maint_res["total"] >= 1
    ticket = next((t for t in maint_res["items"] if t["id"] == ticket_id), None)
    assert ticket is not None
    assert ticket["status"] == "Open"
    assert "MAFLowDrift" in ticket["fault_category"]
    assert ticket["priority"] in ("High", "Critical")

    # Verify physical readings are stored directly within relevant_sensors
    maf_rs = next(rs for rs in ticket["relevant_sensors"] if rs["sensor"] == "MAF")
    assert maf_rs["physical_reading"] == 102.6
    assert maf_rs["engineering_unit"] == "g/s"
    assert maf_rs["converted_zscore"] == 2.1
