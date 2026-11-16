"""Automated verification test suite for the AutoGuard AI V2 Streamlit adaptation."""

from __future__ import annotations

import sys
import hashlib
from pathlib import Path
import pytest

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from streamlit_app.utils import get_model_service, get_database_manager
from backend.schemas import REQUIRED_SIGNALS
from backend.services.physical_units import convert_and_audit_inputs, DIESEL_PHYSICAL_CALIBRATION


class TestStreamlitAdaptation:
    def test_01_frozen_model_hashes_verified(self):
        """Verify all 4 production model artifact hashes remain strictly frozen."""
        expected = {
            "models/fault_classification/autoguard_binary_classifier_v2.joblib": "5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c",
            "models/fault_classification/autoguard_best_classifier_v2.joblib": "1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374",
            "models/forecasting/sensor_forecaster_v2.joblib": "dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e",
            "models/fault_classification/fault_label_encoder_v2.joblib": "62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d",
        }
        for path, exp_sha in expected.items():
            full_p = PROJECT_ROOT / path
            assert full_p.exists(), f"Model file missing: {path}"
            actual_sha = hashlib.sha256(full_p.read_bytes()).hexdigest()
            assert actual_sha == exp_sha, f"Hash mismatch on {path}!"

    def test_02_model_loading_and_attributes(self):
        """Verify all three production models load into memory."""
        ml = get_model_service()
        assert ml.loaded is True
        assert ml.binary_pipeline is not None
        assert ml.multiclass_pipeline is not None
        assert ml.forecaster is not None
        assert "Healthy" in ml.sample_sequences

    def test_03_binary_and_multiclass_prediction(self):
        """Verify binary and multiclass predictions work with expected outputs."""
        ml = get_model_service()
        seq = ml.sample_sequences["Healthy"]["steps"]
        res = ml.predict_with_context(context_rows=seq[:4], latest_signals=seq[4])
        
        assert res["condition"] == "Healthy"
        assert res["fault_probability"] == 0.0
        assert res["predicted_fault_category"] == "Healthy"
        assert 0.0 <= res["multiclass_confidence"] <= 1.0
        assert "health_residual_norm" in res
        assert res["health_residual_norm"] < 2.78

    def test_04_controlled_fault_prediction(self):
        """Verify binary classifier flags active fault presets."""
        ml = get_model_service()
        fault_seq = ml.sample_sequences["MAPLowDrift_70"]["steps"]
        res = ml.predict_with_context(context_rows=fault_seq[:4], latest_signals=fault_seq[4])
        
        assert res["condition"] == "Faulty"
        assert res["fault_probability"] > 0.8
        assert res["health_residual_norm"] > 2.5

    def test_05_physical_measurement_conversion_parity(self):
        """Verify physical unit conversion achieves parity with standardized z-scores."""
        phys_input = {
            "EngRPM": 2000.8, "EngTq": 179.8, "InThrPos": 85.02, "EGR_position_desired": 22.0,
            "MAF": 48.01, "MAP": 164.95, "PrsEGR": 175.04, "TempEGR": 279.84, "TempCoEGR": 95.07,
            "HPCInPrs": 98.0, "HPCOutTemp": 109.98, "CACOutTemp": 42.02, "InTemp": 45.0,
            "ExTemp": 419.82, "LPTOutTemp": 300.07, "O2concEx": 8.5, "NOxconcEx": 319.75
        }
        audit = convert_and_audit_inputs(raw_inputs=phys_input, input_mode="physical_measurement")
        assert len(audit["converted_signals"]) >= 6
        assert audit["can_run_full_ml"] is True
        # Check Z-scores are close to 0 (healthy baseline)
        assert abs(audit["converted_signals"]["EngRPM"]) < 0.1
        assert abs(audit["converted_signals"]["MAF"]) < 0.1

    def test_06_forecasting_four_horizons_and_validation(self):
        """Verify multi-horizon forecasting for +1, +3, +5, +10 steps and 5-reading validation."""
        ml = get_model_service()
        seq = ml.sample_sequences["Healthy"]["steps"][:5]
        
        # Test 5 readings
        fc = ml.forecast_with_projected_risk(seq_dicts=seq)
        assert fc["horizons"] == [1, 3, 5, 10]
        assert len(fc["forecasts"]) == 4
        assert "projected_fault_risk" in fc
        assert "horizon_5" in fc["projected_fault_risk"]
        assert "horizon_10" in fc["projected_fault_risk"]

    def test_07_database_initialization_and_seeding(self):
        """Verify database manager initializes and seeds properly."""
        db = get_database_manager()
        engines = db.list_engines()
        assert len(engines) >= 1
        eng_ids = [e["engine_id"] for e in engines]
        assert "ENG-001" in eng_ids

    def test_08_post_repair_verification_gate(self):
        """Verify work order cannot be resolved without post-repair test."""
        db = get_database_manager()
        # Find or create a ticket
        _, records = db.list_maintenance(engine_id="ENG-001", limit=1)
        if records:
            tid = records[0]["id"]
            # If verification_status is not 'Verified Restored', setting status=Resolved must raise ValueError
            if records[0]["verification_status"] != "Verified Restored":
                with pytest.raises(ValueError, match="Cannot mark work order Resolved"):
                    db.update_maintenance(record_id=tid, status="Resolved")

    def test_09_streamlit_component_imports(self):
        """Verify all Streamlit component modules import cleanly without errors."""
        from streamlit_app.components.diagnostic_workbench import render_diagnostic_workbench
        from streamlit_app.components.forecasting_view import render_forecasting_view
        from streamlit_app.components.digital_twin_view import render_digital_twin_view
        from streamlit_app.components.history_maintenance_view import render_history_maintenance_view
        from streamlit_app.components.analytics_audit_view import render_analytics_audit_view
        assert callable(render_diagnostic_workbench)
        assert callable(render_forecasting_view)
        assert callable(render_digital_twin_view)
        assert callable(render_history_maintenance_view)
        assert callable(render_analytics_audit_view)
