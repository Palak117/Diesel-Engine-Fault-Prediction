"""Tests for PostgreSQL database adapter and SQLite-to-PostgreSQL migration utility."""

import pytest
from backend.database import DualAccessRow, PostgresConnectionWrapper, POSTGRES_SCHEMA_SQL
from src.database.migrate_sqlite_to_postgres import TABLES_IN_ORDER, normalize_postgres_url


def test_dual_access_row():
    cols = ["id", "engine_id", "status"]
    vals = [101, "ENG-001", "Healthy"]
    row = DualAccessRow(cols, vals)

    # Test dict conversion
    d = dict(row)
    assert d == {"id": 101, "engine_id": "ENG-001", "status": "Healthy"}

    # Test key access
    assert row["id"] == 101
    assert row["engine_id"] == "ENG-001"
    assert row["status"] == "Healthy"

    # Test positional index access
    assert row[0] == 101
    assert row[1] == "ENG-001"
    assert row[2] == "Healthy"


def test_sql_adaptation():
    wrapper = PostgresConnectionWrapper(None)

    # 1. Placeholders
    sql1, needs_id1 = wrapper._adapt_sql("SELECT * FROM engines WHERE engine_id = ? AND classification = ?")
    assert sql1 == "SELECT * FROM engines WHERE engine_id = %s AND classification = %s"
    assert needs_id1 is False

    # 2. String with question mark should not be changed
    sql2, _ = wrapper._adapt_sql("SELECT * FROM engines WHERE notes = 'Is this valid?' AND status = ?")
    assert "%s" in sql2
    assert "'Is this valid?'" in sql2

    # 3. INSERT OR IGNORE translation
    sql3, _ = wrapper._adapt_sql("INSERT OR IGNORE INTO engines (engine_id, name) VALUES (?, ?);")
    assert "INSERT INTO engines" in sql3
    assert "ON CONFLICT (engine_id) DO NOTHING" in sql3

    # 4. INSERT into auto-increment table appending RETURNING id
    sql4, needs_id4 = wrapper._adapt_sql("INSERT INTO sensor_readings (engine_id, recorded_at) VALUES (?, ?)")
    assert needs_id4 is True
    assert "RETURNING id;" in sql4

    # 5. PRAGMA ignored
    sql5, _ = wrapper._adapt_sql("PRAGMA foreign_keys = ON")
    assert sql5 == ""


def test_postgres_schema_and_tables():
    assert len(TABLES_IN_ORDER) == 8
    for tbl in TABLES_IN_ORDER:
        assert f"CREATE TABLE IF NOT EXISTS {tbl}" in POSTGRES_SCHEMA_SQL
    # Verify the faulty partial unique index is not created and is explicitly dropped
    assert "CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_open_work_orders" not in POSTGRES_SCHEMA_SQL
    assert "DROP INDEX IF EXISTS idx_unique_open_work_orders" in POSTGRES_SCHEMA_SQL


def test_url_normalization():
    assert normalize_postgres_url("postgres://user:pass@host/db") == "postgresql://user:pass@host/db"
    assert normalize_postgres_url("postgresql://user:pass@host/db") == "postgresql://user:pass@host/db"
    
    # Test stripping channel_binding while preserving sslmode and credentials
    neon_url = "postgresql://neondb_owner:npg_secret123@ep-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    clean_url = normalize_postgres_url(neon_url)
    assert "channel_binding" not in clean_url
    assert "sslmode=require" in clean_url
    assert "neondb_owner:npg_secret123" in clean_url
    assert "ep-pooler.ap-southeast-1.aws.neon.tech/neondb" in clean_url

    # Test reverse parameter order
    neon_url2 = "postgres://neondb_owner:npg_secret123@ep-pooler.neon.tech/neondb?channel_binding=require&sslmode=require"
    clean_url2 = normalize_postgres_url(neon_url2)
    assert clean_url2.startswith("postgresql://")
    assert "channel_binding" not in clean_url2
    assert "sslmode=require" in clean_url2


def test_database_manager_postgres_selection_and_no_fallback(monkeypatch):
    import os
    import psycopg2
    from backend.database import DatabaseManager

    test_url = "postgresql://test_user:test_pass@ep-fake.neon.tech/neondb?sslmode=require"
    monkeypatch.setenv("DATABASE_URL", test_url)

    # Initialize manager with mock connect
    mgr = DatabaseManager.__new__(DatabaseManager)
    raw_url = os.environ.get("DATABASE_URL", "").strip()
    mgr.is_postgres = raw_url.startswith("postgres://") or raw_url.startswith("postgresql://")
    mgr.database_url = normalize_postgres_url(raw_url)
    mgr.db_path = None

    # Check adapter state
    assert mgr.is_postgres is True
    assert mgr.db_path is None
    assert mgr.database_url.startswith("postgresql://")

    # Verify that attempting connection to unreachable url raises psycopg2.Error and never touches sqlite
    with pytest.raises(psycopg2.Error):
        with mgr.connection() as conn:
            pass


def test_frozen_production_models_integrity():
    import hashlib
    from pathlib import Path

    frozen_models = {
        "models/fault_classification/autoguard_binary_classifier_v2.joblib": (
            "5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c"
        ),
        "models/fault_classification/autoguard_best_classifier_v2.joblib": (
            "1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374"
        ),
        "models/forecasting/sensor_forecaster_v2.joblib": (
            "dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e"
        ),
        "models/fault_classification/fault_label_encoder_v2.joblib": (
            "62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d"
        ),
    }

    for rel_path, expected_hash in frozen_models.items():
        p = Path(rel_path)
        assert p.exists(), f"Model file missing: {rel_path}"
        actual_hash = hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual_hash == expected_hash, f"Hash mismatch for {rel_path}: {actual_hash} != {expected_hash}"

