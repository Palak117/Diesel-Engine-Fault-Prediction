"""Independent Unit and Integration Tests for AutoGuard AI V2 Input Modes:
1. Actual Physical Sensor Measurements (Engineering Units)
2. Standardized Z-Score Inputs (Model Native Scale)
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.database import DatabaseManager
from backend.main import create_app
from backend.services.model_service import ModelService
from backend.services.physical_units import (
    ACTIVE_SIGNALS,
    PHYSICAL_UNITS_CATALOG,
    build_physical_units_catalog,
    convert_and_audit_inputs,
)

REALISTIC_PHYSICAL_READING = {
    "EngRPM": 1850.0,
    "EngTq": 240.0,
    "InThrPos": 45.0,
    "EGR_position_desired": 35.0,
    "MAF": 68.5,
    "MAP": 210.0,
    "PrsEGR": 225.0,
    "TempEGR": 235.0,
    "TempCoEGR": 88.0,
    "HPCInPrs": 97.5,
    "HPCOutTemp": 120.0,
    "CACOutTemp": 42.0,
    "InTemp": 36.0,
    "ExTemp": 450.0,
    "LPTOutTemp": 330.0,
    "O2concEx": 7.2,
    "NOxconcEx": 185.0,
}

VALID_ZSCORE_READING = {
    "EngRPM": 0.15,
    "EngTq": 0.20,
    "InThrPos": 0.05,
    "EGR_position_desired": 25.0,
    "MAF": 0.10,
    "MAP": 0.12,
    "PrsEGR": 0.08,
    "TempEGR": 0.22,
    "TempCoEGR": -0.15,
    "HPCInPrs": 0.02,
    "HPCOutTemp": 0.11,
    "CACOutTemp": -0.04,
    "InTemp": 0.01,
    "ExTemp": 0.18,
    "LPTOutTemp": 0.09,
    "O2concEx": -0.08,
    "NOxconcEx": 0.14,
}


@pytest.fixture(scope="module")
def shared_ml():
    ml = ModelService()
    ml.load()
    return ml


@pytest.fixture
def client(tmp_path: Path, shared_ml: ModelService):
    test_db = tmp_path / "test_input_modes.db"
    app = create_app(db_path=test_db, preload_models=False, model_service=shared_ml)
    with TestClient(app) as tc:
        yield tc


def test_physical_units_catalog_structure(client: TestClient):
    """GET /api/v1/sensors/units returns verified conversion status per signal."""
    res = client.get("/api/v1/sensors/units")
    assert res.status_code == 200
    data = res.json()

    # Verify input modes listed
    modes = {m["mode"]: m for m in data["supported_input_modes"]}
    assert "standardized_zscore" in modes
    assert "physical_measurement" in modes
    assert modes["standardized_zscore"]["full_ml_prediction_supported"] is True
    assert modes["physical_measurement"]["full_ml_prediction_supported"] is True

    # Verify 17 signals
    signals = {s["name"]: s for s in data["signals"]}
    assert len(signals) == 17

    # Verify engineering units
    assert signals["EngRPM"]["engineering_unit"] == "RPM"
    assert signals["EngTq"]["engineering_unit"] == "Nm"
    assert signals["MAP"]["engineering_unit"] == "kPa"
    assert signals["TempEGR"]["engineering_unit"] == "°C"
    assert signals["MAF"]["engineering_unit"] == "g/s"
    assert signals["NOxconcEx"]["engineering_unit"] == "ppm"


def test_physical_mode_prediction_with_calibrated_ml(client: TestClient):
    """Submitting physical measurements performs calibrated conversion, runs ML, and records raw inputs."""
    res = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-PHYS-01",
            "input_mode": "physical_measurement",
            "reading": REALISTIC_PHYSICAL_READING,
            "save_to_history": True,
        },
    )
    assert res.status_code == 200
    out = res.json()

    # Confirms ML runs with full diagnostic parity
    assert out["input_mode"] == "physical_measurement"
    assert out["physical_prediction_supported"] is True
    assert out["condition"] in ("Healthy", "Faulty")
    assert out["fault_probability"] is not None
    assert out["predicted_fault_category"] is not None

    # Confirms physical measurements are stored in database
    rid = out["reading_id"]
    assert rid is not None

    recent_res = client.get("/api/v1/monitoring/ENG-PHYS-01/stream?limit=10")
    assert recent_res.status_code == 200
    readings = recent_res.json()["readings"]
    assert len(readings) == 1
    reading_row = readings[0]
    assert reading_row["input_mode"] == "physical_measurement"
    assert reading_row["raw_inputs"]["EngRPM"] == 1850.0
    assert "EGR_position_desired" in reading_row["converted_signals"]


def test_standardized_zscore_mode_prediction(client: TestClient):
    """Submitting standardized z-score inputs executes full supervised ML classification."""
    res = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-ZSC-01",
            "input_mode": "standardized_zscore",
            "reading": VALID_ZSCORE_READING,
            "save_to_history": True,
        },
    )
    assert res.status_code == 200
    out = res.json()

    assert out["input_mode"] == "standardized_zscore"
    assert out["physical_prediction_supported"] is True
    assert out["condition"] in ("Healthy", "Faulty")
    assert out["fault_probability"] is not None
    assert out["predicted_fault_category"] is not None
    assert out["prediction_id"] is not None


def test_modes_isolation_and_no_mixing(client: TestClient):
    """Physical and Z-Score readings must remain completely isolated without mixing."""
    # 1. Insert physical reading
    res_phys = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-ISO-01",
            "input_mode": "physical_measurement",
            "reading": REALISTIC_PHYSICAL_READING,
            "save_to_history": True,
        },
    )
    assert res_phys.status_code == 200
    assert res_phys.json()["input_mode"] == "physical_measurement"

    # 2. Insert standardized z-score reading for the same engine
    res_zsc = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-ISO-01",
            "input_mode": "standardized_zscore",
            "reading": VALID_ZSCORE_READING,
            "use_history_context": True,
            "save_to_history": True,
        },
    )
    assert res_zsc.status_code == 200
    out_z = res_zsc.json()
    assert out_z["input_mode"] == "standardized_zscore"
    assert out_z["condition"] in ("Healthy", "Faulty")

    # 3. Verify SQLite records show separate modes
    stream_res = client.get("/api/v1/monitoring/ENG-ISO-01/stream?limit=10")
    assert stream_res.status_code == 200
    items = stream_res.json()["readings"]
    assert len(items) == 2
    modes = [it["input_mode"] for it in items]
    assert modes == ["physical_measurement", "standardized_zscore"]


def test_physical_mode_sensor_diagnose_and_plausibility(client: TestClient):
    """POST /api/v1/sensors/diagnose in physical mode validates plausibility without running ML."""
    # Test plausible physical readings
    res = client.post(
        "/api/v1/sensors/diagnose",
        json={
            "engine_id": "ENG-DIAG-01",
            "input_mode": "physical_measurement",
            "reading": {
                "EngRPM": 1900.0,
                "MAP": 215.0,
                "EGR_position_desired": 40.0,
            },
        },
    )
    assert res.status_code == 200
    out = res.json()
    assert out["input_mode"] == "physical_measurement"
    assert out["full_ml_prediction_ran"] is False
    assert "EGR_position_desired" in out["converted_signals"]
    assert "EngRPM" in out["converted_signals"]
    assert "MAP" in out["converted_signals"]

    # Test extreme out-of-range physical value (e.g. 12000 RPM on a diesel engine)
    res_extreme = client.post(
        "/api/v1/sensors/diagnose",
        json={
            "engine_id": "ENG-DIAG-01",
            "input_mode": "physical_measurement",
            "reading": {
                "EngRPM": 12000.0,
                "EGR_position_desired": 30.0,
            },
        },
    )
    assert res_extreme.status_code == 200
    out_ext = res_extreme.json()
    assert out_ext["abnormal_sensor_count"] >= 1
    abn_names = [s["sensor_name"] for s in out_ext["abnormal_sensors"]]
    assert "EngRPM" in abn_names
