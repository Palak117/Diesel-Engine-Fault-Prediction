"""SQLite persistence layer for AutoGuard AI V2.

Manages:
- Registered engines / Digital Twin profiles
- Time-ordered sensor readings (17 signals + optional ExPrs + auxiliary unsupported fields)
- ML predictions (binary condition, multiclass category, probabilities, residuals, latency)
- Predictive maintenance records (priority, recommended inspections, status workflow)
- Sensor forecast audit records
"""

from __future__ import annotations

import json
import math
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from backend.config import get_db_path


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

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

CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual',
    signals_json TEXT NOT NULL,
    exprs_provided INTEGER NOT NULL DEFAULT 0,
    exprs_value REAL,
    auxiliary_telemetry_json TEXT NOT NULL DEFAULT '{}',
    range_warnings_json TEXT NOT NULL DEFAULT '[]',
    input_mode TEXT NOT NULL DEFAULT 'standardized_zscore',
    raw_inputs_json TEXT NOT NULL DEFAULT '{}',
    converted_signals_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (engine_id) REFERENCES engines(engine_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_engine_time
    ON sensor_readings(engine_id, id DESC);

CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id TEXT NOT NULL,
    reading_id INTEGER,
    created_at TEXT NOT NULL,
    condition TEXT NOT NULL,
    fault_probability REAL NOT NULL,
    binary_confidence REAL NOT NULL,
    predicted_fault_category TEXT NOT NULL,
    multiclass_confidence REAL NOT NULL,
    class_probabilities_json TEXT NOT NULL,
    top_residuals_json TEXT NOT NULL,
    all_xs_residuals_json TEXT NOT NULL,
    op_residuals_json TEXT NOT NULL,
    health_residual_norm REAL NOT NULL,
    priority TEXT NOT NULL,
    range_warnings_json TEXT NOT NULL DEFAULT '[]',
    unsupported_inputs_json TEXT NOT NULL DEFAULT '[]',
    sensor_diagnostics_json TEXT NOT NULL DEFAULT '{}',
    input_mode TEXT NOT NULL DEFAULT 'standardized_zscore',
    temporal_context_rows INTEGER NOT NULL DEFAULT 1,
    latency_ms REAL NOT NULL,
    FOREIGN KEY (engine_id) REFERENCES engines(engine_id) ON DELETE CASCADE,
    FOREIGN KEY (reading_id) REFERENCES sensor_readings(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_predictions_engine_created
    ON predictions(engine_id, id DESC);

CREATE TABLE IF NOT EXISTS maintenance_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id TEXT NOT NULL,
    prediction_id INTEGER,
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
    verification_comparison_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (engine_id) REFERENCES engines(engine_id) ON DELETE CASCADE,
    FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_maintenance_engine_status
    ON maintenance_records(engine_id, status, id DESC);

CREATE TABLE IF NOT EXISTS forecasts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'stored_engine_history',
    history_rows_used INTEGER NOT NULL,
    input_timestamps_json TEXT NOT NULL DEFAULT '[]',
    reading_ids_json TEXT NOT NULL DEFAULT '[]',
    horizons_json TEXT NOT NULL,
    forecasts_json TEXT NOT NULL,
    projected_fault_risk_json TEXT NOT NULL,
    warnings_json TEXT NOT NULL DEFAULT '[]',
    FOREIGN KEY (engine_id) REFERENCES engines(engine_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sensor_diagnostic_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    mode TEXT NOT NULL,
    full_ml_prediction_ran INTEGER NOT NULL DEFAULT 0,
    abnormal_sensor_count INTEGER NOT NULL DEFAULT 0,
    watch_sensor_count INTEGER NOT NULL DEFAULT 0,
    normal_sensor_count INTEGER NOT NULL DEFAULT 0,
    not_provided_count INTEGER NOT NULL DEFAULT 0,
    result_json TEXT NOT NULL,
    FOREIGN KEY (engine_id) REFERENCES engines(engine_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS forecast_verifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id TEXT NOT NULL,
    forecast_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    evaluated_at TEXT NOT NULL,
    verified_horizons_json TEXT NOT NULL DEFAULT '[]',
    verification_details_json TEXT NOT NULL DEFAULT '{}',
    mean_mae REAL,
    mean_rmse REAL,
    status TEXT NOT NULL DEFAULT 'Verified',
    FOREIGN KEY (engine_id) REFERENCES engines(engine_id) ON DELETE CASCADE,
    FOREIGN KEY (forecast_id) REFERENCES forecasts(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_fc_verif_engine ON forecast_verifications(engine_id, id DESC);

CREATE TABLE IF NOT EXISTS engine_deletion_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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


POSTGRES_SCHEMA_SQL = """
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


def normalize_postgres_url(url: str) -> str:
    """Ensure standard postgresql:// prefix and strip unsupported channel_binding while preserving sslmode."""
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    parsed = urlparse(url)
    if parsed.query:
        q_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        filtered_pairs = [(k, v) for k, v in q_pairs if k != "channel_binding"]
        new_query = urlencode(filtered_pairs)
        parsed = parsed._replace(query=new_query)
    return urlunparse(parsed)


class DualAccessRow(dict):
    """Dictionary-like row supporting column key indexing and positional integer indexing."""

    def __init__(self, cols: list[str], values: tuple | list) -> None:
        super().__init__(zip(cols, values))
        self._values = tuple(values)

    def __getitem__(self, item: Any) -> Any:
        if isinstance(item, int):
            return self._values[item]
        return super().__getitem__(item)


class PostgresCursorWrapper:
    """Cursor wrapper simulating sqlite3.Cursor behavior for PostgreSQL."""

    def __init__(self, pg_cursor: Any, lastrowid: int | None = None) -> None:
        self._cur = pg_cursor
        self.lastrowid = lastrowid

    @property
    def description(self) -> Any:
        return self._cur.description

    @property
    def rowcount(self) -> int:
        return int(self._cur.rowcount or 0)

    def fetchone(self) -> DualAccessRow | None:
        row = self._cur.fetchone()
        if row is None:
            return None
        cols = [d[0] for d in self._cur.description]
        return DualAccessRow(cols, row)

    def fetchall(self) -> list[DualAccessRow]:
        rows = self._cur.fetchall()
        if not rows:
            return []
        cols = [d[0] for d in self._cur.description]
        return [DualAccessRow(cols, r) for r in rows]

    def __iter__(self) -> Iterator[DualAccessRow]:
        cols = [d[0] for d in self._cur.description]
        for r in self._cur:
            yield DualAccessRow(cols, r)


class PostgresConnectionWrapper:
    """Connection wrapper adapting SQLite-style queries to PostgreSQL."""

    def __init__(self, pg_conn: Any) -> None:
        self._conn = pg_conn
        self.row_factory = None

    def _adapt_sql(self, sql: str) -> tuple[str, bool]:
        s = sql.strip()
        if s.upper().startswith("PRAGMA"):
            return "", False
        parts = re.split(r"('[^']*')", s)
        for i in range(0, len(parts), 2):
            parts[i] = parts[i].replace("?", "%s")
        res = "".join(parts)
        if "INSERT OR IGNORE INTO engines" in res:
            res = res.replace("INSERT OR IGNORE INTO engines", "INSERT INTO engines")
            if "ON CONFLICT" not in res:
                res = res.rstrip(";") + " ON CONFLICT (engine_id) DO NOTHING"
        needs_id = False
        m = re.match(r"^\s*INSERT\s+INTO\s+([a-zA-Z0-9_]+)", res, re.IGNORECASE)
        if m:
            tbl = m.group(1).lower()
            if tbl in (
                "sensor_readings",
                "predictions",
                "maintenance_records",
                "forecasts",
                "sensor_diagnostic_runs",
                "forecast_verifications",
                "engine_deletion_audit",
            ):
                if "RETURNING" not in res.upper():
                    res = res.rstrip().rstrip(";") + " RETURNING id;"
                    needs_id = True
        return res, needs_id

    def execute(self, sql: str, params: tuple | list | None = None) -> PostgresCursorWrapper:
        adapted, needs_id = self._adapt_sql(sql)
        if not adapted:
            cur = self._conn.cursor()
            return PostgresCursorWrapper(cur)
        cur = self._conn.cursor()
        cur.execute(adapted, params or ())
        lastrowid = None
        if needs_id and cur.description:
            res = cur.fetchone()
            if res is not None:
                lastrowid = int(res[0])
        return PostgresCursorWrapper(cur, lastrowid=lastrowid)

    def executescript(self, sql_script: str) -> None:
        with self._conn.cursor() as cur:
            cur.execute(sql_script)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


class DatabaseManager:
    """Thread-safe persistence layer supporting SQLite and Managed PostgreSQL."""

    def __init__(self, db_path: Path | None = None, database_url: str | None = None) -> None:
        raw_url = (database_url or os.environ.get("DATABASE_URL") or "").strip()
        self.is_postgres = raw_url.startswith("postgres://") or raw_url.startswith("postgresql://")
        self._pg_pool: Any = None
        if self.is_postgres:
            self.database_url = normalize_postgres_url(raw_url)
            self.db_path = None
            self.init_db()
        else:
            self.database_url = None
            self.db_path = db_path or get_db_path()
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self.init_db()

    def _get_pg_pool(self) -> Any:
        if getattr(self, "_pg_pool", None) is None:
            from psycopg2.pool import ThreadedConnectionPool
            self._pg_pool = ThreadedConnectionPool(minconn=1, maxconn=25, dsn=self.database_url)
        return self._pg_pool

    def close(self) -> None:
        """Close PostgreSQL connection pool gracefully on shutdown."""
        if self.is_postgres and getattr(self, "_pg_pool", None) is not None:
            try:
                self._pg_pool.closeall()
            except Exception:
                pass
            self._pg_pool = None

    @contextmanager
    def connection(self) -> Iterator[Any]:
        if self.is_postgres:
            pool = self._get_pg_pool()
            conn = None
            for attempt in range(10):
                try:
                    conn = pool.getconn()
                    break
                except Exception as e:
                    if "connection pool exhausted" in str(e).lower() and attempt < 9:
                        time.sleep(0.05 * (1.5 ** attempt))
                        continue
                    raise
            wrapped = PostgresConnectionWrapper(conn)
            try:
                yield wrapped
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                if conn is not None:
                    try:
                        pool.putconn(conn)
                    except Exception:
                        pass
        else:
            conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA foreign_keys = ON")
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def init_db(self) -> None:
        if self.is_postgres:
            with self.connection() as conn:
                conn.executescript(POSTGRES_SCHEMA_SQL)
                now = utc_now_iso()
                conn.execute(
                    """
                    INSERT INTO engines (engine_id, name, engine_model, manufacturer, location, status, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT (engine_id) DO NOTHING
                    """,
                    (
                        "ENG-001",
                        "Primary Diesel Test Engine #1",
                        "Automotive Diesel Engine V2 (17-Signal RDE)",
                        "OEM Euro 6 Spec",
                        "Main Diagnostic Bay",
                        "Healthy",
                        "Default monitored engine created automatically.",
                        now,
                        now,
                    ),
                )
            return

        with self.connection() as conn:
            conn.executescript(SCHEMA_SQL)
            # Safe idempotent column migrations for existing SQLite files
            eng_cols = {r["name"] for r in conn.execute("PRAGMA table_info(engines)").fetchall()}
            if "manufacturer" not in eng_cols:
                conn.execute("ALTER TABLE engines ADD COLUMN manufacturer TEXT NOT NULL DEFAULT ''")
            if "classification" not in eng_cols:
                conn.execute("ALTER TABLE engines ADD COLUMN classification TEXT NOT NULL DEFAULT 'Operational'")

            pred_cols = {r["name"] for r in conn.execute("PRAGMA table_info(predictions)").fetchall()}
            if "sensor_diagnostics_json" not in pred_cols:
                conn.execute("ALTER TABLE predictions ADD COLUMN sensor_diagnostics_json TEXT NOT NULL DEFAULT '{}'")
            if "input_mode" not in pred_cols:
                conn.execute("ALTER TABLE predictions ADD COLUMN input_mode TEXT NOT NULL DEFAULT 'standardized_zscore'")

            sr_cols = {r["name"] for r in conn.execute("PRAGMA table_info(sensor_readings)").fetchall()}
            if "input_mode" not in sr_cols:
                conn.execute("ALTER TABLE sensor_readings ADD COLUMN input_mode TEXT NOT NULL DEFAULT 'standardized_zscore'")
            if "raw_inputs_json" not in sr_cols:
                conn.execute("ALTER TABLE sensor_readings ADD COLUMN raw_inputs_json TEXT NOT NULL DEFAULT '{}'")
            if "converted_signals_json" not in sr_cols:
                conn.execute("ALTER TABLE sensor_readings ADD COLUMN converted_signals_json TEXT NOT NULL DEFAULT '{}'")
            if "is_quarantined" not in sr_cols:
                conn.execute("ALTER TABLE sensor_readings ADD COLUMN is_quarantined INTEGER DEFAULT 0")
            if "quarantine_reason" not in sr_cols:
                conn.execute("ALTER TABLE sensor_readings ADD COLUMN quarantine_reason TEXT")

            # Safe auditable quarantine for known contaminated reading #451 (preserves record, signals, and identifiers)
            conn.execute(
                """
                UPDATE sensor_readings
                SET is_quarantined = 1,
                    quarantine_reason = 'Contaminated: Raw physical measurements (EngRPM 2921.9) ingested under standardized_zscore mode prior to Fix 2'
                WHERE id = 451 AND (is_quarantined IS NULL OR is_quarantined = 0)
                """
            )

            fc_cols = {r["name"] for r in conn.execute("PRAGMA table_info(forecasts)").fetchall()}
            if "source" not in fc_cols:
                conn.execute("ALTER TABLE forecasts ADD COLUMN source TEXT NOT NULL DEFAULT 'stored_engine_history'")
            if "input_timestamps_json" not in fc_cols:
                conn.execute("ALTER TABLE forecasts ADD COLUMN input_timestamps_json TEXT NOT NULL DEFAULT '[]'")
            if "reading_ids_json" not in fc_cols:
                conn.execute("ALTER TABLE forecasts ADD COLUMN reading_ids_json TEXT NOT NULL DEFAULT '[]'")

            m_cols = {r["name"] for r in conn.execute("PRAGMA table_info(maintenance_records)").fetchall()}
            if "verification_reading_id" not in m_cols:
                conn.execute("ALTER TABLE maintenance_records ADD COLUMN verification_reading_id INTEGER")
            if "verification_prediction_id" not in m_cols:
                conn.execute("ALTER TABLE maintenance_records ADD COLUMN verification_prediction_id INTEGER")
            if "verification_status" not in m_cols:
                conn.execute("ALTER TABLE maintenance_records ADD COLUMN verification_status TEXT NOT NULL DEFAULT 'Unverified'")
            if "verification_timestamp" not in m_cols:
                conn.execute("ALTER TABLE maintenance_records ADD COLUMN verification_timestamp TEXT")
            if "verification_comparison_json" not in m_cols:
                conn.execute("ALTER TABLE maintenance_records ADD COLUMN verification_comparison_json TEXT NOT NULL DEFAULT '{}'")

            # Safe duplicate work-order index: activate partial unique index if no legacy duplicate groups exist
            dup_open_groups = conn.execute(
                """
                SELECT count(*) FROM (
                    SELECT 1 FROM maintenance_records
                    WHERE status IN ('Open', 'In Progress')
                    GROUP BY engine_id, fault_category
                    HAVING count(*) > 1
                )
                """
            ).fetchone()[0]
            if dup_open_groups == 0:
                conn.execute(
                    """
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_open_work_orders
                    ON maintenance_records(engine_id, fault_category)
                    WHERE status IN ('Open', 'In Progress')
                    """
                )

            now = utc_now_iso()
            conn.execute(
                """
                INSERT OR IGNORE INTO engines (engine_id, name, engine_model, manufacturer, location, status, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "ENG-001",
                    "Primary Diesel Test Engine #1",
                    "Automotive Diesel Engine V2 (17-Signal RDE)",
                    "OEM Euro 6 Spec",
                    "Main Diagnostic Bay",
                    "Healthy",
                    "Default monitored engine created automatically.",
                    now,
                    now,
                ),
            )

    def ensure_engine(self, engine_id: str, name: str | None = None) -> dict[str, Any]:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            if row:
                return dict(row)
            active_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM engines WHERE classification = 'Operational'"
            ).fetchone()
            auto_cls = "Operational" if int(active_row["cnt"]) < 15 else "Test"
            now = utc_now_iso()
            conn.execute(
                """
                INSERT INTO engines (engine_id, name, engine_model, manufacturer, location, classification, status, notes, created_at, updated_at)
                VALUES (?, ?, ?, '', ?, ?, 'Healthy', ?, ?, ?)
                """,
                (
                    engine_id,
                    name or f"Engine {engine_id}",
                    "Automotive Diesel Engine V2 (17-Signal RDE)",
                    "Registered Telemetry Unit",
                    auto_cls,
                    "Auto-registered from incoming telemetry.",
                    now,
                    now,
                ),
            )
            created = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            return dict(created)

    def count_active_operational_engines(self) -> int:
        """Count currently registered operational engines (classification == 'Operational')."""
        with self.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM engines WHERE classification = 'Operational'"
            ).fetchone()
            return int(row["cnt"]) if row else 0

    def count_active_engines(self) -> int:
        """Count currently registered engines with classification != 'Archived'."""
        with self.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM engines WHERE classification != 'Archived'"
            ).fetchone()
            return int(row["cnt"]) if row else 0

    def register_engine(
        self,
        engine_id: str,
        name: str,
        engine_model: str,
        location: str,
        notes: str = "",
        manufacturer: str = "",
        classification: str = "Operational",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        valid_class = classification if classification in ("Operational", "Test", "Archived") else "Operational"
        with self.connection() as conn:
            existing = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            existing_class = existing["classification"] if existing else None

            # Automatic FIFO archival when registering or reactivating an Operational engine at 15-capacity
            if valid_class == "Operational" and existing_class != "Operational":
                active_op_cnt = int(conn.execute(
                    "SELECT COUNT(*) AS cnt FROM engines WHERE classification = 'Operational'"
                ).fetchone()["cnt"])

                if active_op_cnt >= 15:
                    # Find oldest eligible operational engine to archive (FIFO):
                    # Safeguard: Never automatically archive an engine with an open work order or repair
                    eligible = conn.execute(
                        """
                        SELECT e.engine_id FROM engines e
                        WHERE e.classification = 'Operational'
                          AND e.status != 'In Repair'
                          AND (SELECT COUNT(*) FROM maintenance_records m WHERE m.engine_id = e.engine_id AND m.status IN ('Open', 'In Progress')) = 0
                        ORDER BY e.created_at ASC
                        LIMIT 1
                        """
                    ).fetchone()

                    if eligible:
                        oldest_id = eligible["engine_id"]
                        conn.execute(
                            "UPDATE engines SET classification = 'Archived', updated_at = ? WHERE engine_id = ?",
                            (now, oldest_id),
                        )
                    else:
                        raise ValueError(
                            "Maximum limit of 15 active operational engines reached. "
                            "Cannot automatically archive oldest engine because all active operational engines have "
                            "open maintenance work orders or ongoing repairs. "
                            "Please resolve active work orders or manually archive an engine before registering a new one."
                        )

            if existing:
                conn.execute(
                    """
                    UPDATE engines SET name = ?, engine_model = ?, location = ?, notes = ?, manufacturer = ?, classification = ?, updated_at = ?
                    WHERE engine_id = ?
                    """,
                    (name, engine_model, location, notes, manufacturer, valid_class, now, engine_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO engines (engine_id, name, engine_model, manufacturer, location, classification, status, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'Healthy', ?, ?, ?)
                    """,
                    (engine_id, name, engine_model, manufacturer, location, valid_class, notes, now, now),
                )
            row = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            return dict(row)

    def update_engine(self, engine_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Update mutable engine metadata including name, model, manufacturer, location, notes, and classification."""
        allowed_fields = {"name", "engine_model", "manufacturer", "location", "notes", "classification"}
        filtered = {k: v for k, v in updates.items() if k in allowed_fields and v is not None}
        if not filtered:
            return self.get_engine(engine_id)

        if "classification" in filtered and filtered["classification"] not in ("Operational", "Test", "Archived"):
            filtered["classification"] = "Operational"

        with self.connection() as conn:
            existing = conn.execute("SELECT classification FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            if existing and existing["classification"] != "Operational" and filtered.get("classification") == "Operational":
                active_op_cnt = int(conn.execute(
                    "SELECT COUNT(*) AS cnt FROM engines WHERE classification = 'Operational'"
                ).fetchone()["cnt"])
                if active_op_cnt >= 15:
                    eligible = conn.execute(
                        """
                        SELECT e.engine_id FROM engines e
                        WHERE e.classification = 'Operational'
                          AND e.status != 'In Repair'
                          AND (SELECT COUNT(*) FROM maintenance_records m WHERE m.engine_id = e.engine_id AND m.status IN ('Open', 'In Progress')) = 0
                        ORDER BY e.created_at ASC
                        LIMIT 1
                        """
                    ).fetchone()
                    if eligible:
                        oldest_id = eligible["engine_id"]
                        now_arch = utc_now_iso()
                        conn.execute(
                            "UPDATE engines SET classification = 'Archived', updated_at = ? WHERE engine_id = ?",
                            (now_arch, oldest_id),
                        )
                    else:
                        raise ValueError(
                            "Maximum limit of 15 active operational engines reached. Cannot change classification to Operational while 15 engines are operational."
                        )

            filtered["updated_at"] = utc_now_iso()
            set_clauses = [f"{col} = ?" for col in filtered.keys()]
            values = list(filtered.values()) + [engine_id]
            conn.execute(
                f"UPDATE engines SET {', '.join(set_clauses)} WHERE engine_id = ?",
                values,
            )
            row = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            return dict(row) if row else None

    def list_engines(self) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT e.*,
                    (SELECT COUNT(*) FROM sensor_readings sr WHERE sr.engine_id = e.engine_id AND (sr.is_quarantined IS NULL OR sr.is_quarantined = 0)) AS reading_count,
                    (SELECT COUNT(*) FROM sensor_readings sr WHERE sr.engine_id = e.engine_id AND sr.is_quarantined = 1) AS quarantined_reading_count,
                    (SELECT COUNT(*) FROM predictions p WHERE p.engine_id = e.engine_id AND (p.reading_id IS NULL OR p.reading_id NOT IN (SELECT id FROM sensor_readings WHERE is_quarantined = 1))) AS prediction_count,
                    (SELECT COUNT(*) FROM maintenance_records m WHERE m.engine_id = e.engine_id AND m.status = 'Open') AS open_maintenance_count
                FROM engines e
                ORDER BY e.updated_at DESC
                """
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                cnt = int(d.get("reading_count") or 0)
                d["test_count"] = cnt
                d["max_tests_limit"] = 20
                d["test_limit_reached"] = cnt >= 20
                d["tests_remaining"] = max(0, 20 - cnt)
                out.append(d)
            return out

    def get_engine(self, engine_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT e.*,
                    (SELECT COUNT(*) FROM sensor_readings sr WHERE sr.engine_id = e.engine_id AND (sr.is_quarantined IS NULL OR sr.is_quarantined = 0)) AS reading_count,
                    (SELECT COUNT(*) FROM sensor_readings sr WHERE sr.engine_id = e.engine_id AND sr.is_quarantined = 1) AS quarantined_reading_count,
                    (SELECT COUNT(*) FROM predictions p WHERE p.engine_id = e.engine_id AND (p.reading_id IS NULL OR p.reading_id NOT IN (SELECT id FROM sensor_readings WHERE is_quarantined = 1))) AS prediction_count,
                    (SELECT COUNT(*) FROM maintenance_records m WHERE m.engine_id = e.engine_id AND m.status = 'Open') AS open_maintenance_count
                FROM engines e WHERE e.engine_id = ?
                """,
                (engine_id,),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            cnt = int(d.get("reading_count") or 0)
            d["test_count"] = cnt
            d["max_tests_limit"] = 20
            d["test_limit_reached"] = cnt >= 20
            d["tests_remaining"] = max(0, 20 - cnt)
            return d

    def archive_engine(self, engine_id: str) -> dict[str, Any]:
        """Mark an engine as Archived while strictly preserving all historical records."""
        with self.connection() as conn:
            existing = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            if not existing:
                raise ValueError(f"Engine '{engine_id}' not found.")
            now = utc_now_iso()
            conn.execute(
                "UPDATE engines SET classification = 'Archived', updated_at = ? WHERE engine_id = ?",
                (now, engine_id),
            )
            row = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            return dict(row)

    def reactivate_engine(self, engine_id: str) -> dict[str, Any]:
        """Reactivate an Archived engine back to Operational status if under 15-engine limit or via FIFO archival."""
        with self.connection() as conn:
            existing = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            if not existing:
                raise ValueError(f"Engine '{engine_id}' not found.")
            if existing["classification"] == "Operational":
                return dict(existing)
            active_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM engines WHERE classification = 'Operational'"
            ).fetchone()
            if int(active_row["cnt"]) >= 15:
                # FIFO archival of oldest eligible operational engine
                eligible = conn.execute(
                    """
                    SELECT e.engine_id FROM engines e
                    WHERE e.classification = 'Operational'
                      AND e.status != 'In Repair'
                      AND (SELECT COUNT(*) FROM maintenance_records m WHERE m.engine_id = e.engine_id AND m.status IN ('Open', 'In Progress')) = 0
                    ORDER BY e.created_at ASC
                    LIMIT 1
                    """
                ).fetchone()
                if eligible:
                    oldest_id = eligible["engine_id"]
                    now_arch = utc_now_iso()
                    conn.execute(
                        "UPDATE engines SET classification = 'Archived', updated_at = ? WHERE engine_id = ?",
                        (now_arch, oldest_id),
                    )
                else:
                    raise ValueError(
                        "Maximum limit of 15 active operational engines reached. Cannot reactivate engine while 15 operational engines are active."
                    )
            now = utc_now_iso()
            conn.execute(
                "UPDATE engines SET classification = 'Operational', updated_at = ? WHERE engine_id = ?",
                (now, engine_id),
            )
            row = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            return dict(row)

    def get_engine_deletion_summary(self, engine_id: str) -> dict[str, Any]:
        """Audit pre-deletion record counts before a permanent engine deletion."""
        with self.connection() as conn:
            engine = conn.execute("SELECT * FROM engines WHERE engine_id = ?", (engine_id,)).fetchone()
            if not engine:
                raise ValueError(f"Engine '{engine_id}' not found.")
            eng_dict = dict(engine)
            sr_cnt = conn.execute("SELECT COUNT(*) FROM sensor_readings WHERE engine_id = ?", (engine_id,)).fetchone()[0]
            pred_cnt = conn.execute("SELECT COUNT(*) FROM predictions WHERE engine_id = ?", (engine_id,)).fetchone()[0]
            fc_cnt = conn.execute("SELECT COUNT(*) FROM forecasts WHERE engine_id = ?", (engine_id,)).fetchone()[0]
            maint_cnt = conn.execute("SELECT COUNT(*) FROM maintenance_records WHERE engine_id = ?", (engine_id,)).fetchone()[0]
            diag_cnt = conn.execute("SELECT COUNT(*) FROM sensor_diagnostic_runs WHERE engine_id = ?", (engine_id,)).fetchone()[0]
            verif_cnt = conn.execute("SELECT COUNT(*) FROM forecast_verifications WHERE engine_id = ?", (engine_id,)).fetchone()[0]

            return {
                "engine_id": engine_id,
                "name": eng_dict["name"],
                "engine_model": eng_dict["engine_model"],
                "classification": eng_dict.get("classification", "Operational"),
                "status": eng_dict.get("status", "Healthy"),
                "created_at": eng_dict["created_at"],
                "counts": {
                    "sensor_readings": int(sr_cnt),
                    "predictions": int(pred_cnt),
                    "forecasts": int(fc_cnt),
                    "maintenance_records": int(maint_cnt),
                    "sensor_diagnostic_runs": int(diag_cnt),
                    "forecast_verifications": int(verif_cnt),
                },
                "total_associated_records": int(sr_cnt + pred_cnt + fc_cnt + maint_cnt + diag_cnt + verif_cnt),
                "can_delete": True,
                "warning": (
                    f"Permanent deletion cannot be undone. All {sr_cnt} telemetry readings, {pred_cnt} predictions, "
                    f"{fc_cnt} forecasts, and {maint_cnt} maintenance tickets associated strictly with '{engine_id}' "
                    "will be permanently purged from the database. Unrelated engines and fleet data remain untouched."
                ),
            }

    def delete_engine_permanently(
        self,
        engine_id: str,
        confirm_engine_id: str,
        reason: str = "Manual permanent deletion requested by operator with confirmation",
    ) -> dict[str, Any]:
        """Permanently delete an engine and all associated dependent records within a single transaction.

        Guarantees:
        - Exact confirmation matching required.
        - Deletion performed inside an atomic transaction.
        - Foreign key constraints respected and cascade verified.
        - Sensitive operational data permanently deleted while an audit record is logged.
        - Unrelated engines and their records are completely unaffected.
        """
        if not confirm_engine_id or confirm_engine_id.strip() != engine_id.strip():
            raise ValueError(
                f"Confirmation failed: Expected exact engine ID '{engine_id}', received '{confirm_engine_id}'."
            )

        summary = self.get_engine_deletion_summary(engine_id)
        now = utc_now_iso()

        with self.connection() as conn:
            # 1. Log audit record of the permanent deletion
            cur = conn.execute(
                """
                INSERT INTO engine_deletion_audit (
                    deleted_engine_id, engine_name, classification, deleted_at,
                    deleted_sensor_readings_count, deleted_predictions_count,
                    deleted_forecasts_count, deleted_maintenance_records_count,
                    deleted_diagnostic_runs_count, reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    engine_id,
                    summary["name"],
                    summary["classification"],
                    now,
                    summary["counts"]["sensor_readings"],
                    summary["counts"]["predictions"],
                    summary["counts"]["forecasts"],
                    summary["counts"]["maintenance_records"],
                    summary["counts"]["sensor_diagnostic_runs"],
                    reason or "Manual permanent deletion requested by operator with confirmation",
                ),
            )
            audit_id = int(cur.lastrowid)

            # 2. Explicitly delete dependent records in topological order (safe with/without CASCADE)
            conn.execute("DELETE FROM forecast_verifications WHERE engine_id = ?", (engine_id,))
            conn.execute("DELETE FROM forecasts WHERE engine_id = ?", (engine_id,))
            conn.execute("DELETE FROM maintenance_records WHERE engine_id = ?", (engine_id,))
            conn.execute("DELETE FROM predictions WHERE engine_id = ?", (engine_id,))
            conn.execute("DELETE FROM sensor_diagnostic_runs WHERE engine_id = ?", (engine_id,))
            conn.execute("DELETE FROM sensor_readings WHERE engine_id = ?", (engine_id,))
            conn.execute("DELETE FROM engines WHERE engine_id = ?", (engine_id,))

            # 3. Verify foreign key integrity
            fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
            if fk_violations:
                raise RuntimeError(f"Foreign key integrity violation detected following deletion of '{engine_id}': {fk_violations}")

        return {
            "success": True,
            "engine_id": engine_id,
            "deleted_counts": summary["counts"],
            "total_purged_records": summary["total_associated_records"],
            "audit_id": audit_id,
            "deleted_at": now,
            "message": f"Engine '{engine_id}' and {summary['total_associated_records']} associated record(s) permanently deleted.",
        }

    def insert_sensor_reading(
        self,
        engine_id: str,
        signals: dict[str, float],
        source: str = "manual",
        recorded_at: str | None = None,
        exprs_value: float | None = None,
        auxiliary_telemetry: dict[str, Any] | None = None,
        range_warnings: list[str] | None = None,
        input_mode: str = "standardized_zscore",
        raw_inputs: dict[str, Any] | None = None,
        converted_signals: dict[str, float] | None = None,
        is_quarantined: int = 0,
        quarantine_reason: str | None = None,
    ) -> int:
        self.ensure_engine(engine_id)
        ts = recorded_at or utc_now_iso()
        clean_raw = raw_inputs if raw_inputs is not None else signals
        clean_converted = converted_signals if converted_signals is not None else signals
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO sensor_readings (
                    engine_id, recorded_at, source, signals_json, exprs_provided,
                    exprs_value, auxiliary_telemetry_json, range_warnings_json,
                    input_mode, raw_inputs_json, converted_signals_json,
                    is_quarantined, quarantine_reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    engine_id,
                    ts,
                    source,
                    json.dumps(signals),
                    1 if exprs_value is not None else 0,
                    exprs_value,
                    json.dumps(auxiliary_telemetry or {}),
                    json.dumps(range_warnings or []),
                    input_mode,
                    json.dumps(clean_raw),
                    json.dumps(clean_converted),
                    int(is_quarantined),
                    quarantine_reason,
                ),
            )
            conn.execute("UPDATE engines SET updated_at = ? WHERE engine_id = ?", (utc_now_iso(), engine_id))
            return int(cur.lastrowid)

    def get_recent_readings(
        self,
        engine_id: str,
        limit: int = 25,
        input_mode: str | None = None,
        exclude_benchmark: bool = False,
    ) -> list[dict[str, Any]]:
        with self.connection() as conn:
            clauses = ["engine_id = ?", "(is_quarantined IS NULL OR is_quarantined = 0)"]
            params: list[Any] = [engine_id]
            if input_mode:
                clauses.append("input_mode = ?")
                params.append(input_mode)
            if exclude_benchmark:
                clauses.append("source NOT IN ('benchmark', 'test_preset', 'dataset_preset', 'preset_simulation')")
            params.append(limit)
            where_str = " AND ".join(clauses)
            rows = conn.execute(
                f"""
                SELECT * FROM (
                    SELECT * FROM sensor_readings
                    WHERE {where_str}
                    ORDER BY id DESC
                    LIMIT ?
                ) sub
                ORDER BY id ASC
                """,
                params,
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["signals"] = json.loads(d.pop("signals_json"))
                d["auxiliary_telemetry"] = json.loads(d.pop("auxiliary_telemetry_json"))
                d["range_warnings"] = json.loads(d.pop("range_warnings_json"))
                d["raw_inputs"] = json.loads(d.pop("raw_inputs_json", "{}") or "{}")
                d["converted_signals"] = json.loads(d.pop("converted_signals_json", "{}") or "{}")
                d["input_mode"] = d.get("input_mode", "standardized_zscore")
                d["is_quarantined"] = d.get("is_quarantined", 0)
                d["quarantine_reason"] = d.get("quarantine_reason")
                out.append(d)
            return out

    def insert_prediction_and_maintenance(
        self,
        engine_id: str,
        reading_id: int | None,
        pred_payload: dict[str, Any],
        maint_payload: dict[str, Any] | None,
    ) -> tuple[int, int | None]:
        now = utc_now_iso()
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO predictions (
                    engine_id, reading_id, created_at, condition, fault_probability,
                    binary_confidence, predicted_fault_category, multiclass_confidence,
                    class_probabilities_json, top_residuals_json, all_xs_residuals_json,
                    op_residuals_json, health_residual_norm, priority,
                    range_warnings_json, unsupported_inputs_json, sensor_diagnostics_json,
                    input_mode, temporal_context_rows, latency_ms
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    engine_id,
                    reading_id,
                    now,
                    pred_payload["condition"],
                    pred_payload["fault_probability"],
                    pred_payload["binary_confidence"],
                    pred_payload["predicted_fault_category"],
                    pred_payload["multiclass_confidence"],
                    json.dumps(pred_payload["class_probabilities"]),
                    json.dumps(pred_payload["top_sensor_residuals_z"]),
                    json.dumps(pred_payload["all_xs_residuals_z"]),
                    json.dumps(pred_payload["op_residuals_z"]),
                    pred_payload["health_residual_norm"],
                    pred_payload["priority"],
                    json.dumps(pred_payload["range_warnings"]),
                    json.dumps(pred_payload["ignored_unsupported_fields"]),
                    json.dumps(pred_payload.get("sensor_diagnostics", {})),
                    pred_payload.get("input_mode", "standardized_zscore"),
                    pred_payload["temporal_context_rows"],
                    pred_payload["latency_ms"],
                ),
            )
            prediction_id = int(cur.lastrowid)

            # Update engine latest status
            conn.execute(
                "UPDATE engines SET status = ?, updated_at = ? WHERE engine_id = ?",
                (
                    pred_payload["predicted_fault_category"]
                    if pred_payload["condition"] == "Faulty"
                    else "Healthy",
                    now,
                    engine_id,
                ),
            )

            maint_id: int | None = None
            if maint_payload is not None:
                # Deduplicate unresolved work orders for the same engine and fault category
                existing_ticket = conn.execute(
                    """
                    SELECT id, priority FROM maintenance_records
                    WHERE engine_id = ? AND fault_category = ? AND status IN ('Open', 'In Progress')
                    ORDER BY id DESC LIMIT 1
                    """,
                    (engine_id, maint_payload["suspected_fault"]),
                ).fetchone()

                if existing_ticket:
                    maint_id = int(existing_ticket["id"])
                    # Preserve highest priority (never downgrade an existing High/Critical ticket)
                    priority_rank = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
                    old_pri = existing_ticket["priority"]
                    incoming_pri = maint_payload.get("priority", "Low")
                    merged_pri = old_pri if priority_rank.get(old_pri, 0) >= priority_rank.get(incoming_pri, 0) else incoming_pri

                    conn.execute(
                        """
                        UPDATE maintenance_records
                        SET prediction_id = ?, updated_at = ?, priority = ?,
                            recommended_inspection = ?, suggested_actions_json = ?,
                            explanation = ?, relevant_sensors_json = ?
                        WHERE id = ?
                        """,
                        (
                            prediction_id,
                            now,
                            merged_pri,
                            maint_payload["recommended_inspection"],
                            json.dumps(maint_payload["suggested_actions"]),
                            maint_payload["explanation"],
                            json.dumps(maint_payload["relevant_sensors"]),
                            maint_id,
                        ),
                    )
                else:
                    mcur = conn.execute(
                        """
                        INSERT INTO maintenance_records (
                            engine_id, prediction_id, created_at, updated_at, fault_category,
                            priority, status, recommended_inspection, suggested_actions_json,
                            explanation, relevant_sensors_json, technician_notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, 'Open', ?, ?, ?, ?, '')
                        """,
                        (
                            engine_id,
                            prediction_id,
                            now,
                            now,
                            maint_payload["suspected_fault"],
                            maint_payload["priority"],
                            maint_payload["recommended_inspection"],
                            json.dumps(maint_payload["suggested_actions"]),
                            maint_payload["explanation"],
                            json.dumps(maint_payload["relevant_sensors"]),
                        ),
                    )
                    maint_id = int(mcur.lastrowid)

            return prediction_id, maint_id

    def list_predictions(
        self,
        engine_id: str | None = None,
        condition: str | None = None,
        fault_category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, list[dict[str, Any]]]:
        clauses = []
        params: list[Any] = []
        if engine_id:
            clauses.append("engine_id = ?")
            params.append(engine_id)
        if condition:
            clauses.append("condition = ?")
            params.append(condition)
        if fault_category:
            clauses.append("predicted_fault_category = ?")
            params.append(fault_category)

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        with self.connection() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS cnt FROM predictions {where}", params).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM predictions {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            items = [self._hydrate_prediction_row(dict(r)) for r in rows]
            return int(total), items

    def get_prediction(self, prediction_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM predictions WHERE id = ?", (prediction_id,)).fetchone()
            if not row:
                return None
            item = self._hydrate_prediction_row(dict(row))
            m_row = conn.execute(
                "SELECT * FROM maintenance_records WHERE prediction_id = ? ORDER BY id DESC LIMIT 1",
                (prediction_id,),
            ).fetchone()
            item["maintenance_record"] = self._hydrate_maintenance_row(dict(m_row)) if m_row else None
            return item

    def list_maintenance(
        self,
        engine_id: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, list[dict[str, Any]]]:
        clauses = []
        params: list[Any] = []
        if engine_id:
            clauses.append("engine_id = ?")
            params.append(engine_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if priority:
            clauses.append("priority = ?")
            params.append(priority)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        with self.connection() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS cnt FROM maintenance_records {where}", params).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM maintenance_records {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            return int(total), [self._hydrate_maintenance_row(dict(r)) for r in rows]

    def update_maintenance(
        self,
        record_id: int,
        status: str | None = None,
        technician_notes: str | None = None,
    ) -> dict[str, Any] | None:
        with self.connection() as conn:
            existing = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (record_id,)).fetchone()
            if not existing:
                return None
            new_status = status if status is not None else existing["status"]
            if new_status == "Resolved" and existing["verification_status"] != "Verified Restored":
                raise ValueError(
                    "Cannot mark work order Resolved without successful post-repair verification "
                    "(verification_status must be 'Verified Restored')."
                )
            new_notes = technician_notes if technician_notes is not None else existing["technician_notes"]
            now = utc_now_iso()
            resolved_at = (existing["resolved_at"] or now) if new_status in ("Resolved", "Dismissed") else None
            conn.execute(
                """
                UPDATE maintenance_records
                SET status = ?, technician_notes = ?, updated_at = ?, resolved_at = ?
                WHERE id = ?
                """,
                (new_status, new_notes, now, resolved_at, record_id),
            )
            updated = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (record_id,)).fetchone()
            return self._hydrate_maintenance_row(dict(updated))

    def get_maintenance_record(self, record_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (record_id,)).fetchone()
            return self._hydrate_maintenance_row(dict(row)) if row else None

    def record_maintenance_verification(
        self,
        record_id: int,
        verification_reading_id: int | None,
        verification_prediction_id: int | None,
        verification_status: str,
        verification_comparison: dict[str, Any],
        technician_notes: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any] | None:
        with self.connection() as conn:
            existing = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (record_id,)).fetchone()
            if not existing:
                return None
            now = utc_now_iso()
            if technician_notes and str(technician_notes).strip():
                if existing["technician_notes"] and existing["technician_notes"].strip():
                    new_notes = f"{existing['technician_notes'].strip()}\n[{now}] Verification note: {technician_notes.strip()}"
                else:
                    new_notes = technician_notes.strip()
            else:
                new_notes = existing["technician_notes"]

            new_status = status if status is not None else existing["status"]
            resolved_at = now if new_status in ("Resolved", "Dismissed") else None
            conn.execute(
                """
                UPDATE maintenance_records
                SET status = ?, technician_notes = ?, updated_at = ?, resolved_at = ?,
                    verification_reading_id = ?, verification_prediction_id = ?,
                    verification_status = ?, verification_timestamp = ?,
                    verification_comparison_json = ?
                WHERE id = ?
                """,
                (
                    new_status,
                    new_notes,
                    now,
                    resolved_at,
                    verification_reading_id,
                    verification_prediction_id,
                    verification_status,
                    now,
                    json.dumps(verification_comparison),
                    record_id,
                ),
            )
            updated = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (record_id,)).fetchone()
            return self._hydrate_maintenance_row(dict(updated))

    def insert_forecast(
        self,
        engine_id: str,
        history_rows_used: int,
        horizons: list[int],
        forecasts: list[dict[str, Any]],
        projected_fault_risk: dict[str, Any],
        warnings: list[str],
        source: str = "stored_engine_history",
        input_timestamps: list[str] | None = None,
        reading_ids: list[int] | None = None,
    ) -> int:
        self.ensure_engine(engine_id)
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO forecasts (
                    engine_id, created_at, source, history_rows_used, input_timestamps_json,
                    reading_ids_json, horizons_json, forecasts_json, projected_fault_risk_json, warnings_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    engine_id,
                    utc_now_iso(),
                    source,
                    history_rows_used,
                    json.dumps(input_timestamps or []),
                    json.dumps(reading_ids or []),
                    json.dumps(horizons),
                    json.dumps(forecasts),
                    json.dumps(projected_fault_risk),
                    json.dumps(warnings),
                ),
            )
            return int(cur.lastrowid)

    def list_forecasts(
        self,
        engine_id: str | None = None,
        limit: int = 30,
        offset: int = 0,
    ) -> tuple[int, list[dict[str, Any]]]:
        where = "WHERE engine_id = ?" if engine_id else ""
        params: list[Any] = [engine_id] if engine_id else []
        with self.connection() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS cnt FROM forecasts {where}", params).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM forecasts {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            items = []
            for r in rows:
                d = dict(r)
                d["input_timestamps"] = json.loads(d.pop("input_timestamps_json", "[]") or "[]")
                d["reading_ids_used"] = json.loads(d.pop("reading_ids_json", "[]") or "[]")
                d["horizons"] = json.loads(d.pop("horizons_json"))
                d["forecasts"] = json.loads(d.pop("forecasts_json"))
                d["projected_fault_risk"] = json.loads(d.pop("projected_fault_risk_json"))
                d["warnings"] = json.loads(d.pop("warnings_json"))
                items.append(d)
            return int(total), items

    def get_forecast_by_id(self, forecast_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM forecasts WHERE id = ?", (forecast_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["input_timestamps"] = json.loads(d.pop("input_timestamps_json", "[]") or "[]")
            d["reading_ids_used"] = json.loads(d.pop("reading_ids_json", "[]") or "[]")
            d["horizons"] = json.loads(d.pop("horizons_json"))
            d["forecasts"] = json.loads(d.pop("forecasts_json"))
            d["projected_fault_risk"] = json.loads(d.pop("projected_fault_risk_json"))
            d["warnings"] = json.loads(d.pop("warnings_json"))
            return d

    def delete_forecast(self, forecast_id: int, engine_id: str | None = None) -> bool:
        """Deletes a single saved forecast run. Does not delete sensor readings or affect other engines."""
        where = "WHERE id = ?"
        params: list[Any] = [forecast_id]
        if engine_id:
            where += " AND engine_id = ?"
            params.append(engine_id)
        with self.connection() as conn:
            # Explicitly remove child verification records for this forecast first
            conn.execute("DELETE FROM forecast_verifications WHERE forecast_id = ?", (forecast_id,))
            cur = conn.execute(f"DELETE FROM forecasts {where}", params)
            return cur.rowcount > 0

    def evaluate_and_record_forecast_verifications(self, engine_id: str) -> list[dict[str, Any]]:
        """Compare previously recorded forecasts against subsequent actual sensor readings for the same engine.

        For each forecast created at timestamp T, looks for readings recorded with created_at > T.
        For each horizon step h in [1, 3, 5, 10]:
        If at least h subsequent actual readings exist, the h-th reading (1-based) is compared against
        the h-step predicted sensor vector to calculate per-sensor absolute error, horizon MAE, and RMSE.
        Results are recorded in forecast_verifications and returned.
        """
        self.ensure_engine(engine_id)
        with self.connection() as conn:
            forecast_rows = conn.execute(
                "SELECT * FROM forecasts WHERE engine_id = ? ORDER BY id ASC",
                (engine_id,),
            ).fetchall()

            if not forecast_rows:
                return []

            reading_rows = conn.execute(
                "SELECT id, recorded_at, signals_json, raw_inputs_json, input_mode, source, is_quarantined FROM sensor_readings WHERE engine_id = ? ORDER BY id ASC",
                (engine_id,),
            ).fetchall()

            all_readings = [
                {
                    "id": r["id"],
                    "recorded_at": r["recorded_at"],
                    "signals": json.loads(r["signals_json"]),
                    "raw_inputs": json.loads(r["raw_inputs_json"] or "{}") if "raw_inputs_json" in r.keys() and r["raw_inputs_json"] else {},
                    "input_mode": r["input_mode"] if "input_mode" in r.keys() else "standardized_zscore",
                    "source": r["source"] if "source" in r.keys() else "manual",
                    "is_quarantined": r["is_quarantined"] if "is_quarantined" in r.keys() else 0,
                }
                for r in reading_rows
            ]

            results: list[dict[str, Any]] = []
            for fc in forecast_rows:
                fc_id = fc["id"]
                fc_created = fc["created_at"]
                forecasts_data = json.loads(fc["forecasts_json"])
                input_ts_list = json.loads(fc["input_timestamps_json"]) if fc["input_timestamps_json"] else []
                reading_ids_used = json.loads(fc["reading_ids_json"]) if "reading_ids_json" in fc.keys() and fc["reading_ids_json"] else []

                # Determine forecast scale mode (standardized z-score vs actual physical engineering units)
                fc_source = fc["source"] if "source" in fc.keys() else ""
                first_frame = forecasts_data[0] if forecasts_data else {}
                is_phys_fc = (
                    fc_source in ("stored_engine_physical_history", "submitted_demo_sequence_physical", "physical_measurement")
                    or any(float(first_frame.get(k, 0)) > 100 for k in ("EngRPM", "TempEGR", "ExTemp"))
                )
                expected_mode = "physical_measurement" if is_phys_fc else "standardized_zscore"

                # Filter candidate ground truth readings strictly to compatible scale mode and non-quarantined/non-benchmark
                valid_readings = [
                    r for r in all_readings
                    if (r.get("is_quarantined") != 1)
                    and r.get("source") not in ("benchmark", "test_preset", "dataset_preset", "preset_simulation")
                    and r.get("input_mode") == expected_mode
                ]

                # Find subsequent readings strictly after the forecast history window
                if reading_ids_used:
                    max_used_id = max(reading_ids_used)
                    subsequent = [r for r in valid_readings if r["id"] > max_used_id]
                elif input_ts_list:
                    cutoff_ts = max(input_ts_list)
                    used_ts_set = set(input_ts_list)
                    subsequent = [r for r in valid_readings if r["recorded_at"] > cutoff_ts]
                    if not subsequent:
                        max_used_id = max((r["id"] for r in valid_readings if r["recorded_at"] in used_ts_set), default=-1)
                        if max_used_id > 0:
                            subsequent = [r for r in valid_readings if r["id"] > max_used_id]
                else:
                    subsequent = [r for r in valid_readings if r["recorded_at"] > fc_created]
                    if not subsequent and len(valid_readings) > int(fc["history_rows_used"]):
                        subsequent = valid_readings[int(fc["history_rows_used"]):]

                fc_by_step = {
                    int(frame["horizon_step"]): frame
                    for frame in forecasts_data
                    if "horizon_step" in frame
                }

                # Check if forecast input sequence used any quarantined reading
                quarantined_used = [
                    rid for rid in reading_ids_used
                    if any(r["id"] == rid and r.get("is_quarantined") == 1 for r in all_readings)
                ]

                verified_horizons: list[int] = []
                verification_details: dict[str, Any] = {}
                mae_list: list[float] = []
                rmse_list: list[float] = []

                if quarantined_used:
                    mean_mae = None
                    mean_rmse = None
                    status = "Quarantined Forecast Input (Excluded from Verification)"
                    verification_details = {
                        "quarantined_note": (
                            f"Forecast was generated using quarantined sensor reading(s) {quarantined_used}; "
                            "strictly excluded from operational accuracy metrics to prevent benchmark distortion."
                        )
                    }
                else:
                    for step, pred_frame in sorted(fc_by_step.items()):
                        if len(subsequent) >= step:
                            actual_r = subsequent[step - 1]
                            # In physical mode, compare against physical engineering units; in z-score mode, against standardized z-scores
                            actual_sigs = (
                                actual_r["raw_inputs"]
                                if (is_phys_fc and actual_r.get("raw_inputs"))
                                else actual_r["signals"]
                            )
                            sensor_errors: dict[str, Any] = {}
                            abs_diffs: list[float] = []
                            sq_diffs: list[float] = []
                            for s_name, pred_val in pred_frame.items():
                                if s_name == "horizon_step":
                                    continue
                                if s_name in actual_sigs and actual_sigs[s_name] is not None:
                                    act_val = float(actual_sigs[s_name])
                                    pred_v = float(pred_val)
                                    diff = act_val - pred_v
                                    abs_diffs.append(abs(diff))
                                    sq_diffs.append(diff * diff)
                                    sensor_errors[s_name] = {
                                        "predicted": round(pred_v, 4),
                                        "actual": round(act_val, 4),
                                        "error": round(diff, 4),
                                        "abs_error": round(abs(diff), 4),
                                    }

                            if abs_diffs:
                                h_mae = round(float(sum(abs_diffs) / len(abs_diffs)), 4)
                                h_rmse = round(float(math.sqrt(sum(sq_diffs) / len(sq_diffs))), 4)
                                mae_list.append(h_mae)
                                rmse_list.append(h_rmse)
                                verified_horizons.append(step)
                                verification_details[str(step)] = {
                                    "horizon_step": step,
                                    "actual_reading_id": actual_r["id"],
                                    "actual_recorded_at": actual_r["recorded_at"],
                                    "mae": h_mae,
                                    "rmse": h_rmse,
                                    "sensor_count_evaluated": len(abs_diffs),
                                    "sensor_errors": sensor_errors,
                                }

                    if verified_horizons:
                        mean_mae = round(float(sum(mae_list) / len(mae_list)), 4)
                        mean_rmse = round(float(sum(rmse_list) / len(rmse_list)), 4)
                        status = "Verified"
                    else:
                        mean_mae = None
                        mean_rmse = None
                        status = f"Awaiting Future Readings (0 matching {expected_mode} subsequent reading(s) received)"

                now_iso = utc_now_iso()
                existing_verif = conn.execute(
                    "SELECT id FROM forecast_verifications WHERE forecast_id = ?",
                    (fc_id,),
                ).fetchone()

                if existing_verif:
                    conn.execute(
                        """
                        UPDATE forecast_verifications
                        SET evaluated_at = ?, verified_horizons_json = ?,
                            verification_details_json = ?, mean_mae = ?, mean_rmse = ?, status = ?
                        WHERE id = ?
                        """,
                        (
                            now_iso,
                            json.dumps(verified_horizons),
                            json.dumps(verification_details),
                            mean_mae,
                            mean_rmse,
                            status,
                            existing_verif["id"],
                        ),
                    )
                    v_id = existing_verif["id"]
                else:
                    cur = conn.execute(
                        """
                        INSERT INTO forecast_verifications (
                            engine_id, forecast_id, created_at, evaluated_at,
                            verified_horizons_json, verification_details_json,
                            mean_mae, mean_rmse, status
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            engine_id,
                            fc_id,
                            fc_created,
                            now_iso,
                            json.dumps(verified_horizons),
                            json.dumps(verification_details),
                            mean_mae,
                            mean_rmse,
                            status,
                        ),
                    )
                    v_id = cur.lastrowid

                results.append({
                    "id": v_id,
                    "engine_id": engine_id,
                    "forecast_id": fc_id,
                    "forecast_created_at": fc_created,
                    "evaluated_at": now_iso,
                    "verified_horizons": verified_horizons,
                    "verification_details": verification_details,
                    "mean_mae": mean_mae,
                    "mean_rmse": mean_rmse,
                    "status": status,
                    "subsequent_readings_available": len(subsequent),
                })

            return results

    def list_forecast_verifications(self, engine_id: str | None = None) -> list[dict[str, Any]]:
        where = "WHERE engine_id = ?" if engine_id else ""
        params: list[Any] = [engine_id] if engine_id else []
        with self.connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM forecast_verifications {where} ORDER BY id DESC",
                params,
            ).fetchall()
            items: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["verified_horizons"] = json.loads(d.pop("verified_horizons_json", "[]"))
                d["verification_details"] = json.loads(d.pop("verification_details_json", "{}"))
                items.append(d)
            return items

    def get_forecast_verification_by_id(self, verification_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM forecast_verifications WHERE id = ?", (verification_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["verified_horizons"] = json.loads(d.pop("verified_horizons_json", "[]"))
            d["verification_details"] = json.loads(d.pop("verification_details_json", "{}"))
            return d

    def delete_forecast_verification(self, verification_id: int, engine_id: str | None = None) -> bool:
        """Deletes a single forecast verification record. Does not affect original forecast runs or sensor readings."""
        where = "WHERE id = ?"
        params: list[Any] = [verification_id]
        if engine_id:
            where += " AND engine_id = ?"
            params.append(engine_id)
        with self.connection() as conn:
            cur = conn.execute(f"DELETE FROM forecast_verifications {where}", params)
            return cur.rowcount > 0

    def clear_engine_history(self, engine_id: str) -> int:
        """Clear all stored telemetry readings for a specific engine."""
        with self.connection() as conn:
            conn.execute("UPDATE predictions SET reading_id = NULL WHERE engine_id = ?", (engine_id,))
            cur = conn.execute("DELETE FROM sensor_readings WHERE engine_id = ?", (engine_id,))
            return cur.rowcount

    def insert_sensor_diagnostic_run(self, engine_id: str, diag_payload: dict[str, Any]) -> int:
        self.ensure_engine(engine_id)
        statuses = diag_payload.get("sensor_statuses", [])
        abn_c = sum(1 for s in statuses if s.get("status") == "Abnormal")
        watch_c = sum(1 for s in statuses if s.get("status") == "Watch")
        norm_c = sum(1 for s in statuses if s.get("status") == "Normal")
        np_c = sum(1 for s in statuses if s.get("status") == "Not Provided")
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO sensor_diagnostic_runs (
                    engine_id, created_at, mode, full_ml_prediction_ran,
                    abnormal_sensor_count, watch_sensor_count, normal_sensor_count,
                    not_provided_count, result_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    engine_id,
                    utc_now_iso(),
                    diag_payload.get("mode", "partial_operating_baseline_only"),
                    1 if diag_payload.get("full_ml_prediction_ran") else 0,
                    abn_c,
                    watch_c,
                    norm_c,
                    np_c,
                    json.dumps(diag_payload),
                ),
            )
            return int(cur.lastrowid)

    def list_sensor_diagnostic_runs(
        self,
        engine_id: str | None = None,
        limit: int = 30,
        offset: int = 0,
    ) -> tuple[int, list[dict[str, Any]]]:
        where = "WHERE engine_id = ?" if engine_id else ""
        params: list[Any] = [engine_id] if engine_id else []
        with self.connection() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS cnt FROM sensor_diagnostic_runs {where}", params).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM sensor_diagnostic_runs {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            items = []
            for r in rows:
                d = dict(r)
                d["full_ml_prediction_ran"] = bool(d["full_ml_prediction_ran"])
                d["result"] = json.loads(d.pop("result_json"))
                items.append(d)
            return int(total), items

    def get_forecast_by_id(self, forecast_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM forecasts WHERE id = ?", (forecast_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["input_timestamps"] = json.loads(d.pop("input_timestamps_json", "[]") or "[]")
            d["reading_ids_used"] = json.loads(d.pop("reading_ids_json", "[]") or "[]")
            d["horizons"] = json.loads(d.pop("horizons_json"))
            d["forecasts"] = json.loads(d.pop("forecasts_json"))
            d["projected_fault_risk"] = json.loads(d.pop("projected_fault_risk_json"))
            d["warnings"] = json.loads(d.pop("warnings_json"))
            return d

    def delete_forecast(self, forecast_id: int, engine_id: str | None = None) -> bool:
        """Deletes a single saved forecast run. Does not delete sensor readings or affect other engines."""
        where = "WHERE id = ?"
        params: list[Any] = [forecast_id]
        if engine_id:
            where += " AND engine_id = ?"
            params.append(engine_id)
        with self.connection() as conn:
            # Explicitly remove child verification records for this forecast first
            conn.execute("DELETE FROM forecast_verifications WHERE forecast_id = ?", (forecast_id,))
            cur = conn.execute(f"DELETE FROM forecasts {where}", params)
            return cur.rowcount > 0

    def count_sensor_readings(
        self,
        engine_id: str,
        input_mode: str | None = None,
        include_quarantined: bool = False,
    ) -> int:
        with self.connection() as conn:
            clauses = ["engine_id = ?"]
            params: list[Any] = [engine_id]
            if input_mode:
                clauses.append("input_mode = ?")
                params.append(input_mode)
            if not include_quarantined:
                clauses.append("(is_quarantined IS NULL OR is_quarantined = 0)")
            row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM sensor_readings WHERE {' AND '.join(clauses)}",
                params,
            ).fetchone()
            return int(row["cnt"])

    @staticmethod
    def audit_sensor_stream(readings: list[dict[str, Any]]) -> dict[str, Any]:
        """Audit stream provenance, timestamps, and duplicate/batch records honestly."""
        if not readings:
            return {
                "total_returned": 0,
                "hardware_connected": False,
                "monitoring_mode": "Stored / Manual / Batch Telemetry Monitoring (no physical ECU connection)",
                "source_breakdown": {},
                "duplicate_consecutive_vectors": 0,
                "same_second_timestamp_groups": 0,
                "warnings": [],
            }
        source_counts: dict[str, int] = {}
        sec_counts: dict[str, int] = {}
        dup_vecs = 0
        prev_sig = None
        for r in readings:
            src = str(r.get("source", "unknown"))
            source_counts[src] = source_counts.get(src, 0) + 1
            ts_sec = str(r.get("recorded_at", ""))[:19]
            sec_counts[ts_sec] = sec_counts.get(ts_sec, 0) + 1
            cur_sig = tuple((k, round(float(v), 6)) for k, v in sorted((r.get("signals") or {}).items()))
            if prev_sig is not None and cur_sig == prev_sig:
                dup_vecs += 1
            prev_sig = cur_sig

        clustered_secs = sum(1 for c in sec_counts.values() if c > 1)
        warnings = []
        if clustered_secs > 0:
            warnings.append(
                f"Found {clustered_secs} second-level timestamp bucket(s) with multiple readings inserted in the same second "
                "(expected for batch sequence imports or preset submissions; subsecond UTC timestamps are preserved)."
            )
        if dup_vecs > 0:
            warnings.append(
                f"Detected {dup_vecs} consecutive duplicate sensor vector(s) in the visible stream."
            )
        return {
            "total_returned": len(readings),
            "hardware_connected": False,
            "monitoring_mode": "Stored / Manual / Batch Telemetry Monitoring (no physical CAN/ECU connection)",
            "source_breakdown": source_counts,
            "duplicate_consecutive_vectors": dup_vecs,
            "same_second_timestamp_groups": clustered_secs,
            "warnings": warnings,
        }

    def get_analytics_summary(
        self,
        engine_id: str | None = None,
        classification: str | None = None,
    ) -> dict[str, Any]:
        """Aggregate analytics distinguishing operational, test, and archived engines.

        Quarantined sensor readings are strictly excluded from valid operational counts
        and residual aggregations, and reported separately for forensic auditing.
        """
        clauses: list[str] = []
        params: list[Any] = []

        if engine_id:
            clauses.append("e.engine_id = ?")
            params.append(engine_id)
        if classification and classification in ("Operational", "Test", "Archived"):
            clauses.append("e.classification = ?")
            params.append(classification)

        where_eng = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self.connection() as conn:
            # Engine counts breakdown
            classification_rows = conn.execute(
                "SELECT COALESCE(classification, 'Operational') AS cls, COUNT(*) AS cnt FROM engines GROUP BY cls"
            ).fetchall()
            fleet_classification = {
                "Operational": 0,
                "Test": 0,
                "Archived": 0,
            }
            for r in classification_rows:
                fleet_classification[r["cls"]] = int(r["cnt"])

            if where_eng:
                total_engines = conn.execute(f"SELECT COUNT(*) AS c FROM engines e {where_eng}", params).fetchone()["c"]
            else:
                total_engines = sum(fleet_classification.values())

            # Sensor readings: valid vs quarantined
            sr_where_base = ["(sr.is_quarantined IS NULL OR sr.is_quarantined = 0)"]
            sr_params: list[Any] = []
            if engine_id:
                sr_where_base.append("sr.engine_id = ?")
                sr_params.append(engine_id)
            if classification and classification in ("Operational", "Test", "Archived"):
                sr_where_base.append("sr.engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                sr_params.append(classification)

            total_valid_readings = conn.execute(
                f"SELECT COUNT(*) AS c FROM sensor_readings sr WHERE {' AND '.join(sr_where_base)}",
                sr_params,
            ).fetchone()["c"]

            # Quarantined readings count
            q_where = ["sr.is_quarantined = 1"]
            q_params: list[Any] = []
            if engine_id:
                q_where.append("sr.engine_id = ?")
                q_params.append(engine_id)
            if classification:
                q_where.append("sr.engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                q_params.append(classification)
            quarantined_readings = conn.execute(
                f"SELECT COUNT(*) AS c FROM sensor_readings sr WHERE {' AND '.join(q_where)}",
                q_params,
            ).fetchone()["c"]

            # Predictions filtering (strictly exclude predictions derived from quarantined readings)
            pred_where: list[str] = [
                "(p.reading_id IS NULL OR p.reading_id NOT IN (SELECT id FROM sensor_readings WHERE is_quarantined = 1))"
            ]
            pred_params: list[Any] = []
            if engine_id:
                pred_where.append("p.engine_id = ?")
                pred_params.append(engine_id)
            if classification and classification in ("Operational", "Test", "Archived"):
                pred_where.append("p.engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                pred_params.append(classification)

            pred_where_str = f"WHERE {' AND '.join(pred_where)}" if pred_where else ""

            # Count quarantined predictions separately for audit
            qp_where = ["p.reading_id IN (SELECT id FROM sensor_readings WHERE is_quarantined = 1)"]
            qp_params: list[Any] = []
            if engine_id:
                qp_where.append("p.engine_id = ?")
                qp_params.append(engine_id)
            if classification:
                qp_where.append("p.engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                qp_params.append(classification)
            quarantined_preds = conn.execute(
                f"SELECT COUNT(*) AS c FROM predictions p WHERE {' AND '.join(qp_where)}",
                qp_params,
            ).fetchone()["c"]

            total_preds = conn.execute(f"SELECT COUNT(*) AS c FROM predictions p {pred_where_str}", pred_params).fetchone()["c"]
            
            h_where = [*pred_where, "p.condition = 'Healthy'"]
            healthy_preds = conn.execute(
                f"SELECT COUNT(*) AS c FROM predictions p WHERE {' AND '.join(h_where)}",
                pred_params,
            ).fetchone()["c"]

            f_where = [*pred_where, "p.condition = 'Faulty'"]
            faulty_preds = conn.execute(
                f"SELECT COUNT(*) AS c FROM predictions p WHERE {' AND '.join(f_where)}",
                pred_params,
            ).fetchone()["c"]

            avg_res = conn.execute(
                f"SELECT COALESCE(AVG(p.health_residual_norm), 0.0) AS a FROM predictions p {pred_where_str}",
                pred_params,
            ).fetchone()["a"]

            avg_lat = conn.execute(
                f"SELECT COALESCE(AVG(p.latency_ms), 0.0) AS a FROM predictions p {pred_where_str}",
                pred_params,
            ).fetchone()["a"]

            # Diagnostic runs & forecasts
            diag_where: list[str] = []
            diag_params: list[Any] = []
            if engine_id:
                diag_where.append("engine_id = ?")
                diag_params.append(engine_id)
            if classification:
                diag_where.append("engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                diag_params.append(classification)
            diag_str = f"WHERE {' AND '.join(diag_where)}" if diag_where else ""
            total_diag_runs = conn.execute(f"SELECT COUNT(*) AS c FROM sensor_diagnostic_runs {diag_str}", diag_params).fetchone()["c"]

            fc_where: list[str] = []
            fc_params: list[Any] = []
            if engine_id:
                fc_where.append("engine_id = ?")
                fc_params.append(engine_id)
            if classification:
                fc_where.append("engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                fc_params.append(classification)
            fc_str = f"WHERE {' AND '.join(fc_where)}" if fc_where else ""
            total_forecasts = conn.execute(f"SELECT COUNT(*) AS c FROM forecasts {fc_str}", fc_params).fetchone()["c"]

            fault_dist_rows = conn.execute(
                f"SELECT p.predicted_fault_category, COUNT(*) AS cnt FROM predictions p {pred_where_str} GROUP BY p.predicted_fault_category ORDER BY cnt DESC",
                pred_params,
            ).fetchall()

            # Maintenance records
            maint_where: list[str] = []
            maint_params: list[Any] = []
            if engine_id:
                maint_where.append("engine_id = ?")
                maint_params.append(engine_id)
            if classification:
                maint_where.append("engine_id IN (SELECT engine_id FROM engines WHERE classification = ?)")
                maint_params.append(classification)
            maint_str = f"WHERE {' AND '.join(maint_where)}" if maint_where else ""

            maint_status_rows = conn.execute(
                f"SELECT status, COUNT(*) AS cnt FROM maintenance_records {maint_str} GROUP BY status",
                maint_params,
            ).fetchall()
            maint_prio_rows = conn.execute(
                f"SELECT priority, COUNT(*) AS cnt FROM maintenance_records {maint_str} GROUP BY priority",
                maint_params,
            ).fetchall()

            return {
                "scope_engine_id": engine_id or "ALL",
                "scope_classification": classification or "ALL",
                "total_engines": int(total_engines),
                "operational_engines": fleet_classification["Operational"],
                "test_engines": fleet_classification["Test"],
                "archived_engines": fleet_classification["Archived"],
                "total_sensor_readings": int(total_valid_readings),
                "quarantined_sensor_readings": int(quarantined_readings),
                "total_predictions": int(total_preds),
                "quarantined_predictions": int(quarantined_preds),
                "healthy_predictions": int(healthy_preds),
                "faulty_predictions": int(faulty_preds),
                "total_sensor_diagnostic_runs": int(total_diag_runs),
                "total_forecasts": int(total_forecasts),
                "fault_rate": round(float(faulty_preds / total_preds), 4) if total_preds > 0 else 0.0,
                "average_residual_norm": round(float(avg_res), 4),
                "average_inference_latency_ms": round(float(avg_lat), 2),
                "fleet_classification": fleet_classification,
                "fault_category_distribution": {r["predicted_fault_category"]: int(r["cnt"]) for r in fault_dist_rows},
                "maintenance_by_status": {r["status"]: int(r["cnt"]) for r in maint_status_rows},
                "maintenance_by_priority": {r["priority"]: int(r["cnt"]) for r in maint_prio_rows},
            }

    @staticmethod
    def _hydrate_prediction_row(d: dict[str, Any]) -> dict[str, Any]:
        d["class_probabilities"] = json.loads(d.pop("class_probabilities_json"))
        d["top_sensor_residuals_z"] = json.loads(d.pop("top_residuals_json"))
        d["all_xs_residuals_z"] = json.loads(d.pop("all_xs_residuals_json"))
        d["op_residuals_z"] = json.loads(d.pop("op_residuals_json"))
        d["range_warnings"] = json.loads(d.pop("range_warnings_json"))
        d["ignored_unsupported_fields"] = json.loads(d.pop("unsupported_inputs_json"))
        raw_sd = d.pop("sensor_diagnostics_json", "{}")
        d["sensor_diagnostics"] = json.loads(raw_sd) if raw_sd else {}
        return d

    @staticmethod
    def _hydrate_maintenance_row(d: dict[str, Any]) -> dict[str, Any]:
        d["suggested_actions"] = json.loads(d.pop("suggested_actions_json"))
        d["relevant_sensors"] = json.loads(d.pop("relevant_sensors_json"))
        raw_vc = d.pop("verification_comparison_json", "{}")
        d["verification_comparison"] = json.loads(raw_vc) if raw_vc else {}
        return d

