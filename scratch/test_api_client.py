import sys, tempfile
from pathlib import Path

sys.path.insert(0, '.')
sys.path.insert(0, 'src')

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.services.model_service import ModelService

print('Loading ml...', flush=True)
ml = ModelService()
ml.load()
print('Creating app...', flush=True)
with tempfile.TemporaryDirectory() as td:
    db_file = Path(td) / 'test.db'
    app = create_app(db_path=db_file, preload_models=False, model_service=ml)
    print('Instantiating TestClient without with...', flush=True)
    tc = TestClient(app)
    print('Testing /api/v1/health...', flush=True)
    r = tc.get('/api/v1/health')
    print('Status:', r.status_code, r.json(), flush=True)
print('Done!', flush=True)
