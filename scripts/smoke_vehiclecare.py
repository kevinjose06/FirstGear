"""Smoke tests for the vehiclecare module (called by scripts/smoke.py)."""


def run(client):
    due = client.get("/api/vehiclecare/due?days=30")
    assert due.status_code == 200, due.text
    assert "documents" in due.json()

    costs = client.get("/api/vehiclecare/costs")
    assert costs.status_code == 200, costs.text
    print("smoke_vehiclecare: OK")
