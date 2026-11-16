import json
import sqlite3
import hashlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np

DB_PATH = Path("data/autoguard_v2.db")
MODELS_DIR = Path("models")

def run_audit():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # 1. Forecast #24
    fc = conn.execute("SELECT * FROM forecasts WHERE id = 24").fetchone()
    if not fc:
        print("Forecast 24 not found!")
        return
    fc_dict = dict(fc)
    print("=== FORECAST 24 RAW ROW ===")
    for k in ["id", "engine_id", "created_at", "history_rows_used", "horizons_json", "source", "input_timestamps_json", "reading_ids_json"]:
        print(f"{k}: {fc_dict[k]}")

    reading_ids = json.loads(fc_dict["reading_ids_json"])
    print(f"\nAudit reading IDs: {reading_ids}")

    # 2. Inspect readings
    print("\n=== READINGS IN AUDIT ===")
    readings = []
    for rid in reading_ids:
        r = conn.execute("SELECT * FROM sensor_readings WHERE id = ?", (rid,)).fetchone()
        readings.append(dict(r))
        print(f"ID {r['id']}: engine={r['engine_id']}, ts={r['recorded_at']}, source={r['source']}, mode={r['input_mode']}")
        sigs = json.loads(r['signals_json'])
        print(f"   Signals count: {len(sigs)}, EngRPM={sigs.get('EngRPM')}, MAF={sigs.get('MAF')}, MAP={sigs.get('MAP')}")

    # Check reading 533 specifically
    r533 = conn.execute("SELECT * FROM sensor_readings WHERE id = 533").fetchone()
    if r533:
        r533_dict = dict(r533)
        print("\n=== READING 533 DETAILS ===")
        print(f"ID 533: engine={r533_dict['engine_id']}, ts={r533_dict['recorded_at']}, source={r533_dict['source']}, mode={r533_dict['input_mode']}")
        print(f"raw_inputs: {r533_dict['raw_inputs_json']}")
        print(f"converted_signals: {r533_dict['converted_signals_json']}")
    
    # Check all readings for engine-101 around that time
    print("\n=== ALL ENGINE-101 READINGS ORDERED BY ID ===")
    all_101 = conn.execute("SELECT id, recorded_at, source, input_mode FROM sensor_readings WHERE engine_id = 'engine-101' ORDER BY id ASC").fetchall()
    for row in all_101:
        print(f"ID {row['id']}: ts={row['recorded_at']}, source={row['source']}, mode={row['input_mode']}")

    # 3. Model Inspection
    print("\n=== FROZEN RIDGE MODEL INSPECTION ===")
    from backend.services.model_service import ModelService
    svc = ModelService()
    svc.ensure_loaded()
    forecaster = svc.forecaster
    print(f"Forecaster class: {type(forecaster)}")
    print(f"Horizons: {forecaster.horizons}")
    print(f"Signals (features): {forecaster.signal_names}")
    print(f"Metrics by horizon: {json.dumps(forecaster.metrics_by_horizon, indent=2)}")

    # 4. Predict using the 5 readings through ModelService
    seq_dicts = [json.loads(r['signals_json']) for r in readings]
    out = svc.forecast_with_projected_risk(seq_dicts)
    print("\n=== MODEL RE-RUN VERIFICATION ===")
    fc_saved = json.loads(fc_dict["forecasts_json"])
    print(f"Forecast #24 saved step 1 EngRPM: {fc_saved[0]['EngRPM']}")
    print(f"Re-run output step 1 EngRPM:       {out['forecasts'][0]['EngRPM']}")
    
    match = True
    for step_saved, step_calc in zip(fc_saved, out['forecasts']):
        for sig in forecaster.signal_names:
            diff = abs(step_saved[sig] - step_calc[sig])
            if diff > 1e-5:
                print(f"Mismatch at step {step_saved['horizon_step']} signal {sig}: saved={step_saved[sig]}, calc={step_calc[sig]}")
                match = False
    print(f"Bit-for-bit/precision match between saved and re-run: {match}")

    # Check finite and standardized values
    print("\n=== OUTPUT BOUNDS & STANDARDIZED UNITS ===")
    for step in fc_saved:
        h = step['horizon_step']
        vals = [step[s] for s in forecaster.signal_names]
        is_finite = all(np.isfinite(v) for v in vals)
        mean_v = np.mean(vals)
        std_v = np.std(vals)
        min_v = np.min(vals)
        max_v = np.max(vals)
        print(f"Horizon +{h}: finite={is_finite}, min={min_v:.3f}, max={max_v:.3f}, mean={mean_v:.3f}, std={std_v:.3f}")

    # Check projected risk classification
    print("\n=== PROJECTED FAULT RISK IN FORECAST 24 ===")
    proj_risk = json.loads(fc_dict["projected_fault_risk_json"])
    print(json.dumps(proj_risk, indent=2))

    # Check subsequent readings for engine-101
    print("\n=== SUBSEQUENT READINGS FOR ENGINE-101 (> 2026-11-13T13:40:20) ===")
    subsequent = conn.execute(
        "SELECT * FROM sensor_readings WHERE engine_id = 'engine-101' AND recorded_at > ? ORDER BY recorded_at ASC",
        (fc_dict["created_at"],)
    ).fetchall()
    print(f"Subsequent readings count: {len(subsequent)}")
    for s in subsequent:
        print(f"ID {s['id']}: ts={s['recorded_at']}, source={s['source']}, mode={s['input_mode']}")

    # 5. Check all 9 frozen artifact hashes
    print("\n=== 9 FROZEN ARTIFACT SHA256 HASHES ===")
    from tests.test_physical_mode_parity import FROZEN_HASHES
    all_hashes_match = True
    for rel_path, expected_hash in FROZEN_HASHES.items():
        p = Path(rel_path)
        if not p.exists():
            print(f"MISSING: {rel_path}")
            all_hashes_match = False
            continue
        actual_hash = hashlib.sha256(p.read_bytes()).hexdigest()
        is_match = (actual_hash == expected_hash)
        if not is_match:
            all_hashes_match = False
        print(f"{p.name:45s} | Match: {is_match} | {actual_hash}")
    print(f"All 9 frozen artifact hashes 100% matched: {all_hashes_match}")

if __name__ == "__main__":
    run_audit()
