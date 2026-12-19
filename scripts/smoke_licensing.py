"""Smoke tests for the licensing module (called by scripts/smoke.py)."""


def run(client):
    board = client.get("/api/licensing/board")
    assert board.status_code == 200, board.text
    data = board.json()
    assert "counts" in data and "columns" in data

    alerts = client.get("/api/licensing/alerts")
    assert alerts.status_code == 200, alerts.text
    assert "expiring" in alerts.json()
    print("smoke_licensing: OK")
