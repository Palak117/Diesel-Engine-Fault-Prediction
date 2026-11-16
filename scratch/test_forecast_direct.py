import sys
import time
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.main import create_app
from backend.services.model_service import ModelService

print("Loading models...")
t0 = time.time()
ml = ModelService()
ml.load()
print(f"Loaded models in {time.time() - t0:.2f}s")

tmp_db = Path("data/test_tmp.db")
if tmp_db.exists():
    tmp_db.unlink()

app = create_app(db_path=tmp_db, preload_models=False, model_service=ml)

with TestClient(app) as tc:
    print("Testing /api/v1/forecast/requirements...")
    r = tc.get("/api/v1/forecast/requirements")
    print("Requirements status:", r.status_code)
    print("Requirements body:", r.json())

