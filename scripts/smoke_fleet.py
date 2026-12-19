"""Smoke tests for the fleet module (called by scripts/smoke.py)."""


def run(client, headers=None):
    hdr = headers or {}
    r = client.get("/api/fleet/instructors", headers=hdr)
    assert r.status_code == 200, f"GET /fleet/instructors failed: {r.status_code}"
    instructors = r.json()
    assert len(instructors) >= 1, "Expected seeded instructors"

    r = client.get("/api/fleet/vehicles", headers=hdr)
    assert r.status_code == 200, f"GET /fleet/vehicles failed: {r.status_code}"
    vehicles = r.json()
    assert len(vehicles) >= 1, "Expected seeded vehicles"

    r = client.get("/api/fleet/breakdowns/stats", headers=hdr)
    assert r.status_code == 200, f"GET /fleet/breakdowns/stats failed: {r.status_code}"

    r = client.get("/api/fleet/fines", headers=hdr)
    assert r.status_code == 200, f"GET /fleet/fines failed: {r.status_code}"
    print(f"[smoke_fleet] OK ({len(instructors)} instructors, {len(vehicles)} vehicles)")
