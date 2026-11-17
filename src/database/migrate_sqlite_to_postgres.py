"""AutoGuard AI V2 — SQLite to Managed PostgreSQL Migration Utility.

Migrates all 8 tables and exactly 653 operational records from local SQLite
(data/autoguard_v2.db) into a cloud PostgreSQL database (Neon or Supabase).
Preserves all primary keys, foreign keys, relationships, JSON fields, and timestamps.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    import psycopg2
    from psycopg2.extras import execute_batch
except ImportError:
    print("ERROR: psycopg2-binary is required for PostgreSQL migration. Run: pip install psycopg2-binary")
    sys.exit(1)


POSTGRES_SCHEMA_SQL = """
-- 1. Engines Table
CREATE TABLE IF NOT EXISTS engines (
    engine_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    engine_model TEXT NOT NULL DEFAULT 'Automotive Diesel Engine (RDE Twin)',
    manufacturer TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT 'Test Bench / Fleet',
    classification TEXT NOT NULL DEFAULT 'Operational',
    status TEXT NOT NULL DEFAULT 'Healthy',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 2. Sensor Readings Table
CREATE TABLE IF NOT EXISTS sensor_readings (
    id SERIAL PRIMARY KEY,
    engine_id TEXT NOT NULL REFERENCES engines(engine_id) ON DELETE CASCADE,
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual',
    signals_json TEXT NOT NULL,
    exprs_provided INTEGER NOT NULL DEFAULT 0,
    exprs_value DOUBLE PRECISION,
    auxiliary_telemetry_json TEXT NOT NULL DEFAULT '{}',
    range_warnings_json TEXT NOT NULL DEFAULT '[]',
    input_mode TEXT NOT NULL DEFAULT 'standardized_zscore',
    raw_inputs_json TEXT NOT NULL DEFAULT '{}',
    converted_signals_json TEXT NOT NULL DEFAULT '{}',
    is_quarantined INTEGER DEFAULT 0,
    quarantine_reason TEXT
);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_engine_time
    ON sensor_readings(engine_id, id DESC);

-- 3. Predictions Table
CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    engine_id TEXT NOT NULL REFERENCES engines(engine_id) ON DELETE CASCADE,
    reading_id INTEGER REFERENCES sensor_readings(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    condition TEXT NOT NULL,
    fault_probability DOUBLE PRECISION NOT NULL,
    binary_confidence DOUBLE PRECISION NOT NULL,
    predicted_fault_category TEXT NOT NULL,
    multiclass_confidence DOUBLE PRECISION NOT NULL,
    class_probabilities_json TEXT NOT NULL,
    top_residuals_json TEXT NOT NULL,
    all_xs_residuals_json TEXT NOT NULL,
    op_residuals_json TEXT NOT NULL,
    health_residual_norm DOUBLE PRECISION NOT NULL,
    priority TEXT NOT NULL,
    range_warnings_json TEXT NOT NULL DEFAULT '[]',
    unsupported_inputs_json TEXT NOT NULL DEFAULT '[]',
    temporal_context_rows INTEGER NOT NULL DEFAULT 1,
    latency_ms DOUBLE PRECISION NOT NULL,
    sensor_diagnostics_json TEXT NOT NULL DEFAULT '{}',
    input_mode TEXT NOT NULL DEFAULT 'standardized_zscore'
);

CREATE INDEX IF NOT EXISTS idx_predictions_engine_created
    ON predictions(engine_id, id DESC);

-- 4. Maintenance Records Table
CREATE TABLE IF NOT EXISTS maintenance_records (
    id SERIAL PRIMARY KEY,
    engine_id TEXT NOT NULL REFERENCES engines(engine_id) ON DELETE CASCADE,
    prediction_id INTEGER REFERENCES predictions(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    fault_category TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open',
    recommended_inspection TEXT NOT NULL,
    suggested_actions_json TEXT NOT NULL,
    explanation TEXT NOT NULL,
    relevant_sensors_json TEXT NOT NULL,
    technician_notes TEXT NOT NULL DEFAULT '',
    resolved_at TEXT,
    verification_reading_id INTEGER,
    verification_prediction_id INTEGER,
    verification_status TEXT NOT NULL DEFAULT 'Unverified',
    verification_timestamp TEXT,
    verification_comparison_json TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_maintenance_engine_status
    ON maintenance_records(engine_id, status, id DESC);

DROP INDEX IF EXISTS idx_unique_open_work_orders;

-- 5. Forecasts Table
CREATE TABLE IF NOT EXISTS forecasts (
    id SERIAL PRIMARY KEY,
    engine_id TEXT NOT NULL REFERENCES engines(engine_id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    history_rows_used INTEGER NOT NULL,
    horizons_json TEXT NOT NULL,
    forecasts_json TEXT NOT NULL,
    projected_fault_risk_json TEXT NOT NULL,
    warnings_json TEXT NOT NULL DEFAULT '[]',
    source TEXT NOT NULL DEFAULT 'stored_engine_history',
    input_timestamps_json TEXT NOT NULL DEFAULT '[]',
    reading_ids_json TEXT NOT NULL DEFAULT '[]'
);

-- 6. Sensor Diagnostic Runs Table
CREATE TABLE IF NOT EXISTS sensor_diagnostic_runs (
    id SERIAL PRIMARY KEY,
    engine_id TEXT NOT NULL REFERENCES engines(engine_id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    mode TEXT NOT NULL,
    full_ml_prediction_ran INTEGER NOT NULL DEFAULT 0,
    abnormal_sensor_count INTEGER NOT NULL DEFAULT 0,
    watch_sensor_count INTEGER NOT NULL DEFAULT 0,
    normal_sensor_count INTEGER NOT NULL DEFAULT 0,
    not_provided_count INTEGER NOT NULL DEFAULT 0,
    result_json TEXT NOT NULL
);

-- 7. Forecast Verifications Table
CREATE TABLE IF NOT EXISTS forecast_verifications (
    id SERIAL PRIMARY KEY,
    engine_id TEXT NOT NULL REFERENCES engines(engine_id) ON DELETE CASCADE,
    forecast_id INTEGER NOT NULL REFERENCES forecasts(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    evaluated_at TEXT NOT NULL,
    verified_horizons_json TEXT NOT NULL DEFAULT '[]',
    verification_details_json TEXT NOT NULL DEFAULT '{}',
    mean_mae DOUBLE PRECISION,
    mean_rmse DOUBLE PRECISION,
    status TEXT NOT NULL DEFAULT 'Verified'
);

CREATE INDEX IF NOT EXISTS idx_fc_verif_engine ON forecast_verifications(engine_id, id DESC);

-- 8. Engine Deletion Audit Table
CREATE TABLE IF NOT EXISTS engine_deletion_audit (
    id SERIAL PRIMARY KEY,
    deleted_engine_id TEXT NOT NULL,
    engine_name TEXT NOT NULL,
    classification TEXT NOT NULL,
    deleted_at TEXT NOT NULL,
    deleted_sensor_readings_count INTEGER NOT NULL,
    deleted_predictions_count INTEGER NOT NULL,
    deleted_forecasts_count INTEGER NOT NULL,
    deleted_maintenance_records_count INTEGER NOT NULL,
    deleted_diagnostic_runs_count INTEGER NOT NULL,
    reason TEXT NOT NULL DEFAULT 'Manual permanent deletion requested by operator with confirmation'
);

CREATE INDEX IF NOT EXISTS idx_engine_del_audit_time ON engine_deletion_audit(deleted_at DESC);
"""

TABLES_IN_ORDER = [
    "engines",
    "sensor_readings",
    "predictions",
    "maintenance_records",
    "forecasts",
    "sensor_diagnostic_runs",
    "forecast_verifications",
    "engine_deletion_audit",
]


def normalize_postgres_url(url: str) -> str:
    """Ensure standard postgresql:// prefix and strip unsupported channel_binding while preserving sslmode."""
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    parsed = urlparse(url)
    if parsed.query:
        q_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        # Filter out channel_binding parameter unsupported by psycopg2/libpq
        filtered_pairs = [(k, v) for k, v in q_pairs if k != "channel_binding"]
        new_query = urlencode(filtered_pairs)
        parsed = parsed._replace(query=new_query)
    return urlunparse(parsed)


def migrate_database(sqlite_path: Path, pg_url: str) -> dict[str, Any]:
    """Migrates all data from SQLite to PostgreSQL and verifies row counts."""
    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite database not found at {sqlite_path}")

    norm_url = normalize_postgres_url(pg_url)
    print(f"Connecting to SQLite: {sqlite_path}...")
    s_conn = sqlite3.connect(sqlite_path)
    s_conn.row_factory = sqlite3.Row

    print("Connecting to PostgreSQL...")
    p_conn = psycopg2.connect(norm_url)
    p_conn.autocommit = False

    stats: dict[str, dict[str, int]] = {}

    try:
        with p_conn.cursor() as cur:
            print("1. Creating PostgreSQL schema and dropping legacy unique index...")
            cur.execute(POSTGRES_SCHEMA_SQL)
            print("2. Clearing any partial/incomplete records from previous attempt...")
            tables_reversed = ", ".join(reversed(TABLES_IN_ORDER))
            cur.execute(f"TRUNCATE TABLE {tables_reversed} CASCADE;")
            p_conn.commit()
            print("   Schema verified and staging tables cleared successfully.")

        # Migrate each table in dependency order within a single atomic transaction
        for table in TABLES_IN_ORDER:
            # Read columns and rows from SQLite
            s_cur = s_conn.execute(f"SELECT * FROM {table}")
            cols = [desc[0] for desc in s_cur.description]
            rows = [tuple(r) for r in s_cur.fetchall()]
            sqlite_count = len(rows)

            print(f"3. Migrating {table}: {sqlite_count} rows...")

            if rows:
                col_names = ", ".join(cols)
                placeholders = ", ".join(["%s"] * len(cols))
                insert_sql = f"INSERT INTO {table} ({col_names}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"

                with p_conn.cursor() as cur:
                    execute_batch(cur, insert_sql, rows, page_size=100)

            # Verify PostgreSQL count
            with p_conn.cursor() as cur:
                cur.execute(f"SELECT count(*) FROM {table}")
                pg_count = cur.fetchone()[0]

            # Synchronize serial sequence if table has auto-increment id
            if table != "engines":
                with p_conn.cursor() as cur:
                    cur.execute(
                        f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), COALESCE((SELECT MAX(id) FROM {table}), 1));"
                    )

            stats[table] = {"sqlite": sqlite_count, "postgres": pg_count}
            print(f"   -> {table}: SQLite={sqlite_count} | Postgres={pg_count} | MATCH: {sqlite_count == pg_count}")
            assert sqlite_count == pg_count, f"Count mismatch on {table}: SQLite={sqlite_count} != Postgres={pg_count}"

        p_conn.commit()
        print("\nAll tables migrated and verified successfully!")
        return stats

    except Exception as e:
        p_conn.rollback()
        print(f"ERROR during migration: {e}")
        raise
    finally:
        s_conn.close()
        p_conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="AutoGuard AI V2 SQLite to PostgreSQL Migrator")
    parser.add_argument("--sqlite", type=Path, default=PROJECT_ROOT / "data" / "autoguard_v2.db", help="Path to SQLite DB")
    parser.add_argument("--postgres-url", type=str, default=os.environ.get("DATABASE_URL"), help="PostgreSQL Connection URL")
    args = parser.parse_args()

    pg_url = (args.postgres_url or os.environ.get("DATABASE_URL") or "").strip()
    if not pg_url:
        print("\nNo DATABASE_URL found in environment or arguments.")
        try:
            pg_url = getpass.getpass("Paste your Neon PostgreSQL connection string (input hidden): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nMigration cancelled by user.")
            sys.exit(1)

    if not pg_url:
        print("ERROR: PostgreSQL connection string cannot be empty.")
        sys.exit(1)

    print("=" * 60)
    print("AutoGuard AI V2 — SQLite to PostgreSQL Migration")
    print("=" * 60)
    stats = migrate_database(args.sqlite, pg_url)
    total_migrated = sum(s["postgres"] for s in stats.values())
    print("=" * 60)
    print(f"MIGRATION COMPLETE: {total_migrated} records verified in PostgreSQL.")
    print("=" * 60)


if __name__ == "__main__":
    main()
