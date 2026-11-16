import requests
import json

BASE = "http://127.0.0.1:8000/api/v1"

def test_engine_classification():
    # 1. Health
    r = requests.get(f"{BASE}/health")
    assert r.status_code == 200, r.text
    print("Health OK:", r.json()["status"])

    # 2. Engines list
    r = requests.get(f"{BASE}/engines")
    assert r.status_code == 200, r.text
    engines = r.json()["engines"]
    print(f"Total engines: {len(engines)}")
    assert len(engines) > 0
    eng_001 = next(e for e in engines if e["engine_id"] == "ENG-001")
    assert "classification" in eng_001
    print(f"Engine ENG-001 classification: {eng_001['classification']}")

    # 3. Create test engine
    test_id = "ENG-TEST-99"
    payload = {
        "engine_id": test_id,
        "name": "Benchmark Dyno #99",
        "engine_model": "Test Rig V2",
        "manufacturer": "OEM Test",
        "location": "Acoustic Cell 4",
        "classification": "Test",
        "notes": "Automated verification test rig"
    }
    r = requests.post(f"{BASE}/engines", json=payload)
    assert r.status_code == 201, r.text
    eng = r.json()["engine"]
    assert eng["classification"] == "Test"
    print("Engine registered with Test classification:", eng["engine_id"])

    # 4. Patch engine to Archived
    r = requests.patch(f"{BASE}/engines/{test_id}", json={"classification": "Archived", "notes": "Decommissioned test rig"})
    assert r.status_code == 200, r.text
    updated = r.json()["engine"]
    assert updated["classification"] == "Archived"
    assert updated["notes"] == "Decommissioned test rig"
    print("Engine patched to Archived:", updated["classification"])

    # 5. Work order deduplication check
    # Fetch a faulty preset sequence
    presets_r = requests.get(f"{BASE}/sensors/presets")
    presets = presets_r.json()["presets"]
    fault_seq = presets["EGVClog_10"]["steps"]

    # Predict 1
    p1 = requests.post(f"{BASE}/predict", json={
        "engine_id": test_id,
        "sequence": fault_seq,
        "save_to_history": True
    }).json()
    ticket_id_1 = p1.get("maintenance_ticket_id")
    print(f"Run 1 Ticket ID: {ticket_id_1}, Condition: {p1.get('condition')}, Fault: {p1.get('predicted_fault_category')}")
    assert ticket_id_1 is not None, "Expected ticket ID to be generated for Faulty prediction"

    # Predict 2 with same fault sequence
    p2 = requests.post(f"{BASE}/predict", json={
        "engine_id": test_id,
        "sequence": fault_seq,
        "save_to_history": True
    }).json()
    ticket_id_2 = p2.get("maintenance_ticket_id")
    print(f"Run 2 Ticket ID: {ticket_id_2}, Condition: {p2.get('condition')}, Fault: {p2.get('predicted_fault_category')}")
    assert ticket_id_1 == ticket_id_2, f"Expected duplicate prevention ({ticket_id_1} vs {ticket_id_2})"
    print(f"Work order deduplication SUCCESS: ticket ID #{ticket_id_1} reused without duplicate rows!")

    # 6. Analytics summary
    a_r = requests.get(f"{BASE}/analytics/summary")
    assert a_r.status_code == 200
    summary = a_r.json()
    assert "fleet_classification" in summary
    print("Analytics fleet_classification:", summary["fleet_classification"])
    print("ALL BACKEND ENHANCEMENTS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    test_engine_classification()
