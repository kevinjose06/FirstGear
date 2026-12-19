def run(client):
    r = client.post("/api/accounts/login", json={"phone": "9000000002", "otp": "1234"})
    assert r.status_code == 200, r.text
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    enq = client.post("/api/learners/enquiries", json={
        "name": "Smoke Learner",
        "phone": "9876543210",
        "vehicle_interest": "car",
        "source": "walk_in",
    })
    assert enq.status_code == 200, enq.text
    enq_id = enq.json()["id"]

    conv = client.post(f"/api/learners/enquiries/{enq_id}/convert", headers=headers)
    assert conv.status_code == 200, conv.text
    learner_id = conv.json()["id"]

    courses = client.get("/api/learners/courses").json()
    enr = client.post(
        "/api/learners/enrollments",
        json={"learner_id": learner_id, "course_id": courses[1]["id"], "plan": "full"},
        headers=headers,
    )
    assert enr.status_code == 200, enr.text
    enr_id = enr.json()["id"]

    sign = client.post(
        f"/api/learners/enrollments/{enr_id}/sign",
        files={"file": ("sig.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert sign.status_code == 200, sign.text

    thread = client.get("/api/messaging/thread/9876543210").json()
    assert any(m["template_key"] == "welcome" for m in thread)
