"""Controlled Verification Benchmark Tests for Phase 4 of AutoGuard AI V2.

Verifies:
- Test A: Genuine Healthy baseline
- Test B: Isolated MAF drift (MAF = -2.30)
- Test C: Isolated MAP drift (MAP = -2.40)
- Test D: Combined multi-fault scenario (MAF = -2.30, MAP = -2.40)

Guarantees:
- Peer cross-sensor propagation is decoupled.
- Unrelated sensors are NOT flagged as abnormal hardware failures.
- Primary fault drivers are isolated to the exact injected sensors.
- Subsystem health reflects primary defect locations rather than secondary peer feedback.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backend.main import create_app
from backend.services.model_service import ModelService


@pytest.fixture(scope="module")
def shared_ml() -> ModelService:
    ml = ModelService()
    ml.load()
    return ml


@pytest.fixture()
def client(tmp_path: Path, shared_ml: ModelService) -> TestClient:
    db_file = tmp_path / "test_controlled.db"
    app = create_app(db_path=db_file, preload_models=False, model_service=shared_ml)
    return TestClient(app)


@pytest.fixture(scope="module")
def sample_presets() -> dict:
    path = ROOT / "artifacts" / "sample_sequences_v2.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_scenario_a_genuine_healthy_baseline(client: TestClient, sample_presets: dict) -> None:
    """Test A: Genuine Healthy sequence from test split."""
    healthy_steps = sample_presets["Healthy"]["steps"][:15]
    resp = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-SCEN-A",
            "sequence": healthy_steps,
            "input_mode": "standardized_zscore",
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["condition"] == "Healthy"
    assert data["predicted_fault_category"] == "Healthy"
    assert data["fault_probability"] < 0.15
    assert data["priority"] == "Low"

    diag = data["sensor_diagnostics"]
    assert diag["abnormal_sensor_count"] == 0
    assert len(diag["abnormal_sensors"]) == 0
    assert len(diag["secondary_correlated_sensors"]) == 0
    assert diag["normal_sensors_count"] >= 8

    # All subsystems stay Healthy/Watch; none are Abnormal
    for sub in data["component_health"]:
        assert sub["status"] in ("Normal", "Watch")
        assert sub["health_score"] >= 60.0


def test_scenario_b_maf_only_drift(client: TestClient, sample_presets: dict) -> None:
    """Test B: MAF-only fault injection (-2.30 sigma drift)."""
    healthy_steps = [dict(s) for s in sample_presets["Healthy"]["steps"][:15]]
    healthy_steps[-1]["MAF"] = -2.30

    resp = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-SCEN-B",
            "sequence": healthy_steps,
            "input_mode": "standardized_zscore",
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["condition"] == "Faulty"
    assert data["fault_probability"] > 0.85
    assert data["predicted_fault_category"].startswith("MAFLowDrift")

    diag = data["sensor_diagnostics"]
    abn_names = [s["sensor_name"] for s in diag["abnormal_sensors"]]
    assert "MAF" in abn_names
    assert len(abn_names) == 1, f"Expected ONLY MAF as primary abnormal sensor, got: {abn_names}"

    # Secondary correlated signals are properly decoupled and not marked Abnormal
    sec_names = [s["sensor_name"] for s in diag["secondary_correlated_sensors"]]
    assert len(sec_names) >= 3
    assert "HPCInPrs" in sec_names or "InThrPos" in sec_names

    # Subsystems: Air Intake & MAF is Abnormal; others remain Normal or Watch
    sub_map = {s["subsystem_id"]: s for s in data["component_health"]}
    assert sub_map["intake_maf_subsystem"]["status"] == "Abnormal"
    assert sub_map["boost_map_subsystem"]["status"] in ("Normal", "Watch")
    assert sub_map["egr_subsystem"]["status"] in ("Normal", "Watch")
    assert sub_map["exhaust_subsystem"]["status"] in ("Normal", "Watch")


def test_scenario_c_map_only_drift(client: TestClient, sample_presets: dict) -> None:
    """Test C: MAP-only fault injection (-2.40 sigma drift)."""
    healthy_steps = [dict(s) for s in sample_presets["Healthy"]["steps"][:15]]
    healthy_steps[-1]["MAP"] = -2.40

    resp = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-SCEN-C",
            "sequence": healthy_steps,
            "input_mode": "standardized_zscore",
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["condition"] == "Faulty"
    assert data["fault_probability"] > 0.85
    assert data["predicted_fault_category"].startswith("MAPLowDrift")

    diag = data["sensor_diagnostics"]
    abn_names = [s["sensor_name"] for s in diag["abnormal_sensors"]]
    assert "MAP" in abn_names
    assert len(abn_names) == 1, f"Expected ONLY MAP as primary abnormal sensor, got: {abn_names}"

    # Secondary correlated signals are identified
    sec_names = [s["sensor_name"] for s in diag["secondary_correlated_sensors"]]
    assert len(sec_names) >= 4

    # Subsystems: Boost & MAP is Abnormal; other subsystems remain Normal or Watch
    sub_map = {s["subsystem_id"]: s for s in data["component_health"]}
    assert sub_map["boost_map_subsystem"]["status"] == "Abnormal"
    assert sub_map["intake_maf_subsystem"]["status"] in ("Normal", "Watch")
    assert sub_map["egr_subsystem"]["status"] in ("Normal", "Watch")
    assert sub_map["exhaust_subsystem"]["status"] in ("Normal", "Watch")


def test_scenario_d_combined_maf_and_map_drift(client: TestClient, sample_presets: dict) -> None:
    """Test D: Combined multi-fault scenario (MAF = -2.30, MAP = -2.40)."""
    healthy_steps = [dict(s) for s in sample_presets["Healthy"]["steps"][:15]]
    healthy_steps[-1]["MAF"] = -2.30
    healthy_steps[-1]["MAP"] = -2.40

    resp = client.post(
        "/api/v1/predict",
        json={
            "engine_id": "ENG-SCEN-D",
            "sequence": healthy_steps,
            "input_mode": "standardized_zscore",
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    # Binary supervised model flags Faulty with high probability
    assert data["condition"] == "Faulty"
    assert data["fault_probability"] > 0.90

    # Sensor diagnostics isolates exactly MAF and MAP as the primary abnormal sensors
    diag = data["sensor_diagnostics"]
    abn_names = [s["sensor_name"] for s in diag["abnormal_sensors"]]
    assert "MAF" in abn_names
    assert "MAP" in abn_names
    assert len(abn_names) == 2, f"Expected EXACTLY 2 primary abnormal sensors (MAF, MAP), got {len(abn_names)}: {abn_names}"

    # Secondary correlated signals are separated, preventing 9 false alarms
    sec_names = [s["sensor_name"] for s in diag["secondary_correlated_sensors"]]
    assert len(sec_names) >= 5

    # Subsystems: Only Air Intake and Turbocharger/Boost are Abnormal; EGR and Exhaust are not falsely condemned
    sub_map = {s["subsystem_id"]: s for s in data["component_health"]}
    assert sub_map["intake_maf_subsystem"]["status"] == "Abnormal"
    assert sub_map["boost_map_subsystem"]["status"] == "Abnormal"
    assert sub_map["egr_subsystem"]["status"] in ("Normal", "Watch")
    assert sub_map["exhaust_subsystem"]["status"] in ("Normal", "Watch")

    # Maintenance recommendations recognize the compound multi-sensor fault
    maint = data["maintenance"]
    assert "Compound" in maint["suspected_fault"] or "MAP" in maint["suspected_fault"]
    assert maint["priority"] in ("High", "Critical")
