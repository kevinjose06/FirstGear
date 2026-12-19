"""Smoke tests for the progress module (called by scripts/smoke.py)."""


def run(client):
    skills = client.get("/api/progress/skills?kind=car")
    assert skills.status_code == 200, skills.text
    assert len(skills.json()) >= 5

    practice = client.get("/api/progress/practice/new?count=5")
    assert practice.status_code == 200, practice.text
    questions = practice.json()
    assert len(questions) > 0
    assert "correct_index" not in questions[0]

    readiness = client.get("/api/progress/readiness?kind=ll")
    assert readiness.status_code == 200, readiness.text
    print("smoke_progress: OK")
