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
