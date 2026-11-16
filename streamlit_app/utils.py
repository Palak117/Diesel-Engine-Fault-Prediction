"""Utility functions, database initialization, and model caching for Streamlit deployment."""

from __future__ import annotations

import sys
from pathlib import Path
import streamlit as st

# Configure system paths to allow direct import of backend and src
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from backend.services.model_service import ModelService
from backend.database import DatabaseManager, utc_now_iso
from backend.services.physical_units import (
    PHYSICAL_UNITS_CATALOG,
    DIESEL_PHYSICAL_CALIBRATION,
    convert_and_audit_inputs,
    convert_standardized_forecast_to_physical,
)
from backend.schemas import REQUIRED_SIGNALS


@st.cache_resource(show_spinner="Loading AutoGuard AI V2 Machine Learning Models...")
def get_model_service() -> ModelService:
    """Load and cache the three production ML models into memory."""
    ml = ModelService()
    ml.load()
    return ml


@st.cache_resource(show_spinner="Connecting to Automotive Database...")
def get_database_manager() -> DatabaseManager:
    """Initialize and cache the database manager.
    
    If running locally and autoguard_v2.db exists, it will be used.
    If running in Streamlit Cloud without the local DB, it auto-initializes
    an SQLite database and seeds default fleet engines for seamless evaluation.
    """
    local_prod_db = PROJECT_ROOT / "data" / "autoguard_v2.db"
    if local_prod_db.exists() and local_prod_db.stat().st_size > 0:
        db = DatabaseManager(db_path=local_prod_db)
    else:
        cloud_db = PROJECT_ROOT / "data" / "autoguard_streamlit.db"
        cloud_db.parent.mkdir(parents=True, exist_ok=True)
        db = DatabaseManager(db_path=cloud_db)
        seed_cloud_demo_data(db)
    return db


def seed_cloud_demo_data(db: DatabaseManager) -> None:
    """Seeds default engines and initial telemetry when running in a fresh cloud container."""
    engines = db.list_engines()
    if not engines:
        # Register main demonstration engine
        db.register_engine(
            engine_id="ENG-001",
            name="Fleet Engine Alpha (Heavy Duty Diesel)",
            engine_model="Euro-VI 3.0L Common Rail Diesel (RDE Twin)",
            manufacturer="AutoGuard Test Bench",
            location="Primary Test Cell #1",
            classification="Test",
            status="Healthy",
            notes="Primary baseline demonstration engine with calibrated telemetry stream."
        )
        db.register_engine(
            engine_id="ENG-002",
            name="Fleet Engine Beta (Commercial Hauler)",
            engine_model="Euro-VI 2.0L Turbo Diesel",
            manufacturer="Fleet Alpha",
            location="Field Operations",
            classification="Operational",
            status="Healthy",
            notes="Active operational transport vehicle."
        )

        # Seed initial baseline readings from sample sequences for ENG-001
        ml = get_model_service()
        if ml.sample_sequences and "Healthy" in ml.sample_sequences:
            healthy_seq = ml.sample_sequences["Healthy"]["steps"][:5]
            for i, step in enumerate(healthy_seq):
                reading_id = db.insert_sensor_reading(
                    engine_id="ENG-001",
                    signals=step,
                    source="cloud_baseline_seed",
                    input_mode="standardized_zscore",
                    raw_inputs=step,
                    converted_signals=step,
                )
                pred_res = ml.predict_with_context(
                    context_rows=healthy_seq[:i],
                    latest_signals=step,
                )
                db.insert_prediction_and_maintenance(
                    engine_id="ENG-001",
                    reading_id=reading_id,
                    pred_payload=pred_res,
                    maint_payload=None,
                )
