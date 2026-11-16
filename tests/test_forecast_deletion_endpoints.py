import json
import pytest
from starlette.testclient import TestClient
from backend.main import create_app
from backend.database import DatabaseManager


from backend.services.model_service import ModelService

@pytest.fixture(scope="module")
def shared_ml():
    ml = ModelService()
    ml.load()
    return ml

@pytest.fixture
def client(tmp_path, shared_ml):
    db_file = tmp_path / "test_forecast_del.db"
    app = create_app(db_path=db_file, preload_models=False, model_service=shared_ml)
    db = DatabaseManager(db_file)
    return TestClient(app), db


def test_delete_forecast_record_endpoint(client):
    test_client, db = client
    # Insert test engine and forecast
    engine_id = "ENG-TEST-01"
    db.ensure_engine(engine_id)
    fc_id = db.insert_forecast(
        engine_id=engine_id,
        history_rows_used=5,
        horizons=[1, 3, 5, 10],
        forecasts={"1": {"MAP": 100.0}},
        projected_fault_risk={"1": 0.05},
        warnings=[],
        source="test",
    )
    assert fc_id > 0

    # 1. Non-existent returns 404
    res_404 = test_client.delete("/api/v1/forecast/999999")
    assert res_404.status_code == 404

    # 2. Mismatched engine returns 400
    res_400 = test_client.delete(f"/api/v1/forecast/{fc_id}?engine_id=ENG-WRONG")
    assert res_400.status_code == 400

    # 3. Successful deletion
    res_del = test_client.delete(f"/api/v1/forecast/{fc_id}?engine_id={engine_id}")
    assert res_del.status_code == 200
    payload = res_del.json()
    assert payload["status"] == "deleted"
    assert payload["forecast_id"] == fc_id

    # 4. Verify no longer exists
    assert db.get_forecast_by_id(fc_id) is None


def test_delete_forecast_verification_record_endpoint(client):
    test_client, db = client
    engine_id = "ENG-TEST-02"
    db.ensure_engine(engine_id)
    fc_id = db.insert_forecast(
        engine_id=engine_id,
        history_rows_used=5,
        horizons=[1, 3, 5, 10],
        forecasts={"1": {"MAP": 100.0}},
        projected_fault_risk={"1": 0.05},
        warnings=[],
        source="test",
    )
    # Insert a verification record
    with db.connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO forecast_verifications (
                engine_id, forecast_id, created_at, evaluated_at,
                verified_horizons_json, verification_details_json,
                mean_mae, mean_rmse, status
            )
            VALUES (?, ?, '2026-01-01T00:00:00', '2026-01-01T01:00:00', '[]', '{}', 0.12, 0.18, 'Verified (4 horizons)')
            """,
            (engine_id, fc_id),
        )
        verif_id = cur.lastrowid

    assert verif_id > 0

    # 1. Non-existent returns 404
    res_404 = test_client.delete("/api/v1/forecast/verifications/999999")
    assert res_404.status_code == 404

    # 2. Mismatched engine returns 400
    res_400 = test_client.delete(f"/api/v1/forecast/verifications/{verif_id}?engine_id=ENG-WRONG")
    assert res_400.status_code == 400

    # 3. Successful verification deletion
    res_del = test_client.delete(f"/api/v1/forecast/verifications/{verif_id}?engine_id={engine_id}")
    assert res_del.status_code == 200
    payload = res_del.json()
    assert payload["status"] == "deleted"
    assert payload["verification_id"] == verif_id

    # 4. Verify verification deleted but parent forecast remains intact
    assert db.get_forecast_verification_by_id(verif_id) is None
    assert db.get_forecast_by_id(fc_id) is not None
