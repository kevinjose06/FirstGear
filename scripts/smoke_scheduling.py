"""Smoke tests for the scheduling module (called by scripts/smoke.py)."""

from datetime import date, timedelta


def run(client, headers=None):
    hdr = headers or {}
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    r = client.get(
        "/api/scheduling/slots",
        params={"date": tomorrow, "kind": "car", "learner_id": 1},
        headers=hdr,
    )
    assert r.status_code == 200, f"GET /scheduling/slots failed: {r.status_code}"

    r = client.get("/api/scheduling/board", params={"date": tomorrow}, headers=hdr)
    assert r.status_code == 200, f"GET /scheduling/board failed: {r.status_code}"
    board = r.json()
    assert "instructors" in board and "vehicles" in board and "lessons" in board

    r = client.get("/api/scheduling/lessons", params={"date": tomorrow}, headers=hdr)
    assert r.status_code == 200, f"GET /scheduling/lessons failed: {r.status_code}"
    print(f"[smoke_scheduling] OK (board date={tomorrow}, {len(board['lessons'])} lessons)")
