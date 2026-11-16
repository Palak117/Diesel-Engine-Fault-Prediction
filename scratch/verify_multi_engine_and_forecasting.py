import urllib.request
import urllib.error
import json
import sqlite3
from datetime import datetime, timezone

BASE_URL = "http://127.0.0.1:8000"

def post(endpoint, data):
    req = urllib.request.Request(
        f"{BASE_URL}{endpoint}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    return json.loads(urllib.request.urlopen(req).read().decode())

def get(endpoint):
    req = urllib.request.Request(f"{BASE_URL}{endpoint}")
    return json.loads(urllib.request.urlopen(req).read().decode())

def delete(endpoint):
    req = urllib.request.Request(f"{BASE_URL}{endpoint}", method="DELETE")
    return json.loads(urllib.request.urlopen(req).read().decode())

print("=" * 80)
print("MULTI-ENGINE WORKFLOW & STRICT ISOLATION ACCEPTANCE TEST")
print("=" * 80)

# Sample readings:
# Sample A (Healthy-like baseline)
reading_healthy = {
    "EngRPM": 1.546771, "EngTq": -0.86604, "TempEGR": 0.123744, "TempCoEGR": 1.1958,
    "PrsEGR": -0.513986, "EGR_position_desired": 35.50716, "MAF": -1.126005, "MAP": -0.640422,
    "HPCInPrs": -0.387859, "HPCOutTemp": 0.874329, "CACOutTemp": 0.782891, "InTemp": 1.801885,
    "InThrPos": 0.965097, "ExTemp": -0.362193, "LPTOutTemp": 1.114783, "O2concEx": 0.735191,
    "NOxconcEx": -0.572789
}

# Sample B (Faulty MAF-drift)
reading_maf_fault = {
    "EngRPM": 0.747153, "EngTq": -0.150168, "TempEGR": 0.002979, "TempCoEGR": 0.031926,
    "PrsEGR": 0.100864, "EGR_position_desired": 27.31102, "MAF": -2.90914, "MAP": -0.083754,
    "HPCInPrs": -0.104095, "HPCOutTemp": -0.189987, "CACOutTemp": 0.148803, "InTemp": 0.240302,
    "InThrPos": 0.497465, "ExTemp": -0.095686, "LPTOutTemp": 0.046293, "O2concEx": -0.220956,
    "NOxconcEx": -0.392289
}

# -------------------------------------------------------------------------
# 1. Multi-Engine Registration
# -------------------------------------------------------------------------
print("\n--- 1. Multi-Engine Registration & Session Lifecycle ---")
# Clear previous test data for clean slate
for eid in ["ENG-001", "ENG-002", "ENG-003"]:
    try:
        delete(f"/api/v1/monitoring/{eid}/readings")
    except urllib.error.HTTPError:
        pass

# Register ENG-001
e1 = post("/api/v1/engines", {
    "engine_id": "ENG-001",
    "name": "Fleet Engine Alpha",
    "engine_model": "Automotive Diesel Engine V2 (17-Signal RDE)",
    "location": "Diagnostic Bay 1",
    "manufacturer": "Cummins/OEM"
})
print(f"Registered ENG-001: {e1['engine']['name']} ({e1['engine']['engine_id']})")

# Register ENG-002
e2 = post("/api/v1/engines", {
    "engine_id": "ENG-002",
    "name": "Fleet Engine Beta",
    "engine_model": "Automotive Diesel Engine V2 (17-Signal RDE)",
    "location": "Dyno Cell 4",
    "manufacturer": "OEM Heavy Duty"
})
print(f"Registered ENG-002: {e2['engine']['name']} ({e2['engine']['engine_id']})")

# Register ENG-003 during same session without restarting
e3 = post("/api/v1/engines", {
    "engine_id": "ENG-003",
    "name": "Fleet Engine Gamma",
    "engine_model": "Automotive Diesel Engine V2 (17-Signal RDE)",
    "location": "Test Bay 3",
    "manufacturer": "OEM Spec Euro 6"
})
print(f"Registered ENG-003 (hot registration): {e3['engine']['name']} ({e3['engine']['engine_id']})")

# Verify all 3 engines exist in list
eng_list = get("/api/v1/engines")["engines"]
e_ids = [e["engine_id"] for e in eng_list]
assert "ENG-001" in e_ids and "ENG-002" in e_ids and "ENG-003" in e_ids
print(f"[PASS] All 3 engines actively listed in registry: {e_ids}")

# -------------------------------------------------------------------------
# 2. Saving Multiple Readings & Engine Isolation
# -------------------------------------------------------------------------
print("\n--- 2. Saving Multiple Readings & Strict Data Isolation ---")
# Submit 6 healthy readings to ENG-001
for i in range(6):
    r = dict(reading_healthy)
    r["EngRPM"] += i * 0.01  # small variation
    res = post("/api/v1/predict", {
        "engine_id": "ENG-001",
        "reading": r,
        "input_mode": "standardized_zscore",
        "use_history_context": True,
        "save_to_history": True,
        "source": "operational_test"
    })

# Submit 6 faulty readings to ENG-002
for i in range(6):
    r = dict(reading_maf_fault)
    r["MAF"] -= i * 0.05
    res = post("/api/v1/predict", {
        "engine_id": "ENG-002",
        "reading": r,
        "input_mode": "standardized_zscore",
        "use_history_context": True,
        "save_to_history": True,
        "source": "operational_test"
    })

# Check database counts per engine
conn = sqlite3.connect("data/autoguard_v2.db")
c1 = conn.execute("SELECT COUNT(*) FROM sensor_readings WHERE engine_id = 'ENG-001'").fetchone()[0]
c2 = conn.execute("SELECT COUNT(*) FROM sensor_readings WHERE engine_id = 'ENG-002'").fetchone()[0]
c3 = conn.execute("SELECT COUNT(*) FROM sensor_readings WHERE engine_id = 'ENG-003'").fetchone()[0]
print(f"Database Stored Readings -> ENG-001: {c1}, ENG-002: {c2}, ENG-003: {c3}")
assert c1 == 6, f"Expected 6 readings for ENG-001, got {c1}"
assert c2 == 6, f"Expected 6 readings for ENG-002, got {c2}"
assert c3 == 0, f"Expected 0 readings for ENG-003, got {c3}"
print("[PASS] Exact reading storage isolation verified in SQLite.")

# -------------------------------------------------------------------------
# 3. Stream & Digital Twin Refresh on Engine Switch
# -------------------------------------------------------------------------
print("\n--- 3. Engine Switching & State Refresh ---")
twin1 = get("/api/v1/digital-twin/ENG-001")
twin2 = get("/api/v1/digital-twin/ENG-002")

print(f"ENG-001 Twin Condition: {twin1['current_ml_state']['condition']} | Stored: {twin1['total_stored_readings']}")
print(f"ENG-002 Twin Condition: {twin2['current_ml_state']['condition']} | Stored: {twin2['total_stored_readings']}")
assert twin1["total_stored_readings"] == 6
assert twin2["total_stored_readings"] == 6
assert twin1["current_ml_state"]["condition"] == "Healthy"
assert twin2["current_ml_state"]["condition"] == "Faulty"
print("[PASS] Switching between ENG-001 and ENG-002 completely isolates digital twin states.")

# -------------------------------------------------------------------------
# 4. Strict Forecast Isolation & 5-Reading Forecast
# -------------------------------------------------------------------------
print("\n--- 4. Stored-History Forecasting & Cap Verification ---")
# Run forecast for ENG-001 (should use only ENG-001's 6 readings)
fc1 = post("/api/v1/forecast", {
    "engine_id": "ENG-001",
    "save_to_history": True
})
print(f"ENG-001 Forecast history rows used: {fc1['history_rows_used']}")
assert fc1["history_rows_used"] == 6

# Run 5-reading capped forecast for ENG-001
fc1_cap5 = post("/api/v1/forecast", {
    "engine_id": "ENG-001",
    "history_limit": 5,
    "save_to_history": False
})
print(f"ENG-001 5-Reading Capped Forecast history rows used: {fc1_cap5['history_rows_used']}")
assert fc1_cap5["history_rows_used"] == 5, f"Expected exactly 5 rows, got {fc1_cap5['history_rows_used']}"
print("[PASS] Forecast request strictly respects history_limit = 5 (never exceeds 5 previous readings).")

# Run forecast for ENG-003 (has 0 readings) -> should be rejected with 422
try:
    post("/api/v1/forecast", {"engine_id": "ENG-003"})
    raise AssertionError("ENG-003 should fail forecasting due to insufficient history!")
except urllib.error.HTTPError as e:
    assert e.code == 422
    err_body = json.loads(e.read().decode())
    print(f"[PASS] ENG-003 forecast correctly rejected with 422: '{err_body['detail']}'")

# -------------------------------------------------------------------------
# 5. Invalid Engine IDs Rejection
# -------------------------------------------------------------------------
print("\n--- 5. Invalid Engine ID Rejection ---")
# 1. Non-existent engine in GET /api/v1/engines/{engine_id} -> 404
try:
    get("/api/v1/engines/ENG-NONEXISTENT-999")
    raise AssertionError("Expected 404 for nonexistent engine!")
except urllib.error.HTTPError as e:
    assert e.code == 404
    print(f"[PASS] Nonexistent engine returned 404 Not Found.")

# 2. Malformed engine ID with invalid characters in predict -> 422
try:
    post("/api/v1/predict", {
        "engine_id": "ENG/INVALID/ID!",
        "reading": reading_healthy
    })
    raise AssertionError("Expected 422 for malformed engine ID!")
except urllib.error.HTTPError as e:
    assert e.code == 422
    print(f"[PASS] Malformed engine ID 'ENG/INVALID/ID!' returned 422 Unprocessable Entity.")

# 3. Empty engine ID -> 422
try:
    post("/api/v1/predict", {
        "engine_id": "",
        "reading": reading_healthy
    })
    raise AssertionError("Expected 422 for empty engine ID!")
except urllib.error.HTTPError as e:
    assert e.code == 422
    print(f"[PASS] Empty engine ID returned 422 Unprocessable Entity.")

# -------------------------------------------------------------------------
# 6. Historical Data Eligibility
# -------------------------------------------------------------------------
print("\n--- 6. Historical Data Eligibility & Benchmark Exclusion ---")
# Ingest 5 benchmark readings into ENG-003 with source="benchmark"
for i in range(5):
    post("/api/v1/predict", {
        "engine_id": "ENG-003",
        "reading": reading_healthy,
        "input_mode": "standardized_zscore",
        "save_to_history": True,
        "source": "benchmark"
    })

# Check that default forecast on ENG-003 excludes benchmark readings and still fails (<5 operational readings)
try:
    post("/api/v1/forecast", {
        "engine_id": "ENG-003",
        "include_benchmark": False
    })
    raise AssertionError("Forecast should exclude benchmark readings by default!")
except urllib.error.HTTPError as e:
    assert e.code == 422
    print(f"[PASS] Benchmark readings excluded by default: forecast rejected with 422.")

# Approved benchmark forecast succeeds when explicitly requested
fc3_approved = post("/api/v1/forecast", {
    "engine_id": "ENG-003",
    "include_benchmark": True
})
assert fc3_approved["history_rows_used"] == 5
print(f"[PASS] Approved benchmark readings allowed when include_benchmark=True ({fc3_approved['history_rows_used']} rows used).")

# Incompatible physical mode sequence rejected in forecasting
try:
    phys_reading = dict(reading_healthy)
    phys_reading["input_mode"] = "physical_measurement"
    post("/api/v1/forecast", {
        "engine_id": "ENG-001",
        "sequence": [phys_reading] * 5
    })
    raise AssertionError("Forecasting should reject physical_measurement mode!")
except urllib.error.HTTPError as e:
    assert e.code == 422
    err_body = json.loads(e.read().decode())
    print(f"[PASS] Incompatible physical measurement mode in forecasting rejected with 422: '{err_body['detail']}'")

# Invalid timestamp rejected in predict
try:
    bad_ts_reading = dict(reading_healthy)
    bad_ts_reading["recorded_at"] = "invalid-date-2026-99-99"
    post("/api/v1/predict", {
        "engine_id": "ENG-001",
        "reading": bad_ts_reading
    })
    raise AssertionError("Predict should reject invalid ISO timestamp!")
except urllib.error.HTTPError as e:
    assert e.code == 422
    print(f"[PASS] Invalid timestamp format rejected with 422.")

# -------------------------------------------------------------------------
# 7. Current Diagnosis Isolation & Repeatability
# -------------------------------------------------------------------------
print("\n--- 7. Current Diagnosis Isolation & Repeatability ---")
# Submit sample 1 with use_history_context = False twice
res_run1 = post("/api/v1/predict", {
    "engine_id": "ENG-001",
    "reading": reading_healthy,
    "use_history_context": False,
    "save_to_history": False
})

res_run2 = post("/api/v1/predict", {
    "engine_id": "ENG-002",  # Different engine ID!
    "reading": reading_healthy,
    "use_history_context": False,
    "save_to_history": False
})

# Verify identical predictions regardless of engine or stored history
assert res_run1["condition"] == res_run2["condition"] == "Healthy"
assert res_run1["fault_probability"] == res_run2["fault_probability"] == 0.0
assert res_run1["predicted_fault_category"] == res_run2["predicted_fault_category"] == "Healthy"
assert res_run1["health_residual_norm"] == res_run2["health_residual_norm"]
print(f"[PASS] Identical isolated inputs produce 100% deterministic, identical outputs across ENG-001 and ENG-002.")
print(f"       Run 1 (ENG-001): Condition={res_run1['condition']}, Prob={res_run1['fault_probability']}, Norm={res_run1['health_residual_norm']}")
print(f"       Run 2 (ENG-002): Condition={res_run2['condition']}, Prob={res_run2['fault_probability']}, Norm={res_run2['health_residual_norm']}")

print("\nALL MULTI-ENGINE AND ISOLATION VERIFICATION CHECKS PASSED.")
conn.close()
