import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app
import seed.run_all as seeder

def test_platform_saas_workflow():
    seeder.main()
    with TestClient(app) as client:
        r = client.post("/api/accounts/login", json={"phone": "9000000001", "otp": "1234"})
        assert r.status_code == 200
        headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

        # 1. Custom field definition + upsert on learner
        cf = client.post("/api/platform/custom-fields", json={
            "entity_type": "learner",
            "field_key": "medical_note",
            "label": "Medical Note",
            "field_type": "text",
        }, headers=headers)
        assert cf.status_code == 200
        cv = client.put("/api/platform/custom-values/learner/1", json={"values": {"medical_note": "Wears glasses"}}, headers=headers)
        assert cv.status_code == 200
        assert cv.json()["medical_note"] == "Wears glasses"

        # 2. Enquiry follow-up + convert + workflow + extra classes
        enq = client.post("/api/learners/enquiries", json={"name": "SaaS Customer", "phone": "9800009999", "area": "Baner"})
        assert enq.status_code == 200
        enq_id = enq.json()["id"]

        fu = client.post(f"/api/learners/enquiries/{enq_id}/followups", json={
            "channel": "call",
            "outcome": "trial_booked",
            "notes": "Booked 7 AM trial",
            "new_status": "trial_booked",
        }, headers=headers)
        assert fu.status_code == 200

        lrn = client.post(f"/api/learners/enquiries/{enq_id}/convert", headers=headers).json()
        client.post(
            f"/api/learners/learners/{lrn['id']}/documents",
            data={"kind": "ll_copy"},
            files={"file": ("ll.pdf", b"%PDF-1.4\n", "application/pdf")},
            headers=headers,
        )
        courses = client.get("/api/learners/courses").json()
        enr = client.post("/api/learners/enrollments", json={"learner_id": lrn["id"], "course_id": courses[1]["id"], "plan": "full"}, headers=headers).json()
        before_total = enr["lessons_total"]

        extra = client.post(f"/api/learners/enrollments/{enr['id']}/extra-classes", json={"count": 3, "reason": "Highway practice"}, headers=headers)
        assert extra.status_code == 200
        assert extra.json()["lessons_total"] == before_total + 3
        assert extra.json()["extra_lessons_purchased"] == 3

        wf = client.get(f"/api/learners/learners/{lrn['id']}/workflow", headers=headers)
        assert wf.status_code == 200
        assert wf.json()["enrollment"]["extra_lessons_purchased"] == 3

        # 3. Priority waitlist ordering
        w1 = client.post("/api/platform/waitlist", json={
            "learner_id": lrn["id"],
            "preferred_date": str(date.today() + timedelta(days=2)),
            "priority_label": "normal",
        }, headers=headers)
        w2 = client.post("/api/platform/waitlist", json={
            "learner_id": lrn["id"],
            "preferred_date": str(date.today() + timedelta(days=2)),
            "priority_label": "rto_urgent",
        }, headers=headers)
        assert w1.status_code == 200 and w2.status_code == 200
        wl = client.get("/api/platform/waitlist", headers=headers).json()
        assert wl[0]["priority_score"] >= wl[-1]["priority_score"]

        # 4. Audit logs & error logging
        audit = client.get("/api/platform/audit", headers=headers)
        assert audit.status_code == 200
        assert any(a["action"] == "enrollment.extra_classes" for a in audit.json())

        missing = client.get("/api/learners/learners/999999", headers=headers)
        assert missing.status_code == 404
        errs = client.get("/api/platform/errors", headers=headers).json()
        assert any(e["status_code"] == 404 for e in errs)
