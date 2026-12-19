import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app
from app.modules.learners.logic import compute_doc_checklist, compute_lessons_remaining, format_learner_code
from app.modules.messaging.templates import TEMPLATES, render
import seed.run_all as seeder

SAMPLE_PARAMS = {
    "enquiry_received": {"name": "Asha"},
    "trial_booked": {"name": "Asha", "date": "2026-12-20", "time": "07:00", "instructor": "Rohan", "pickup": "At school"},
    "welcome": {"name": "Asha", "course": "Car Learning", "lessons": 20, "form_link": "/enrollments/1/sign"},
    "lesson_booked": {"name": "Asha", "date": "2026-12-21", "time": "07:00", "instructor": "Rohan", "vehicle": "Car 7", "pickup": "Kothrud"},
    "lesson_reminder": {"name": "Asha", "time": "07:00", "instructor": "Rohan", "remaining": 19},
    "lesson_moved": {"name": "Asha", "reason": "breakdown", "new_date": "2026-12-21", "new_time": "08:00", "instructor": "Rohan", "vehicle": "Car 3", "link": "/my-lessons"},
    "lesson_cancelled": {"name": "Asha", "counted": "No lesson deducted."},
    "progress_update": {"name": "Asha", "lesson_no": 1, "practised": "Clutch control", "comment": "Smooth"},
    "test_ready": {"name": "Asha", "test_kind": "driving"},
    "ll_expiring": {"name": "Asha", "days_left": 15, "date": "2027-01-05"},
    "test_eligible": {"name": "Asha", "date": "2026-12-25"},
    "test_booked": {"date": "2026-12-28", "slot": "10:00", "vehicle": "Car 7"},
    "test_pass": {"name": "Asha", "review_link": "/review", "next_course": "Highway Refresher"},
    "test_fail": {"name": "Asha", "retest_date": "2027-01-05"},
    "invoice_issued": {"invoice_no": "FG-2026-0001", "total": 7500, "balance": 7500, "upi_link": "/bills/1"},
    "payment_received": {"name": "Asha", "amount": 3750, "invoice_no": "FG-2026-0001"},
    "payment_due_before_test": {"name": "Asha", "amount": 3750},
    "vehicle_breakdown": {"vehicle": "Car 7", "issue": "Clutch", "affected": 3},
    "vehicle_document_expiring": {"vehicle": "Car 7", "doc": "PUC", "days_left": 7},
    "vehicle_service_due": {"vehicle": "Car 7", "kind": "10k km"},
    "fine_traced": {"challan_no": "MH12-999", "vehicle": "Car 7", "instructor": "Rohan", "learner": "Asha"},
}

def test_all_templates_render():
    for key in TEMPLATES:
        text = render(key, **SAMPLE_PARAMS[key])
        assert isinstance(text, str) and len(text) > 5

def test_learners_logic():
    assert format_learner_code(7) == "FG-0007"
    chk = compute_doc_checklist({"id_proof"})
    assert chk["complete"] is False
    assert set(chk["missing"]) == {"address_proof", "photo"}
    assert compute_lessons_remaining(20, 12) == 8
    assert compute_lessons_remaining(0, 3, per_lesson=True) is None

def test_dev1_golden_path():
    seeder.main()
    with TestClient(app) as client:
        # 1. Login as staff
        r = client.post("/api/accounts/login", json={"phone": "9000000002", "otp": "1234"})
        assert r.status_code == 200
        headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

        # 2. Create enquiry -> triggers enquiry_received notification
        enq = client.post("/api/learners/enquiries", json={
            "name": "Test Learner",
            "phone": "9811223344",
            "vehicle_interest": "car",
            "source": "walk_in",
        })
        assert enq.status_code == 200
        enq_id = enq.json()["id"]

        # 3. Convert enquiry to learner
        conv = client.post(f"/api/learners/enquiries/{enq_id}/convert", headers=headers)
        assert conv.status_code == 200
        learner_id = conv.json()["id"]
        assert conv.json()["status"] == "trial"

        # 4. Search learner
        srch = client.get("/api/learners/learners/search?q=9811223344", headers=headers)
        assert srch.status_code == 200
        assert any(x["id"] == learner_id for x in srch.json())

        # 5. Upload document (including Learner's Licence required for enrollment)
        up = client.post(
            f"/api/learners/learners/{learner_id}/documents",
            data={"kind": "id_proof"},
            files={"file": ("id.png", b"\x89PNG\r\n\x1a\n", "image/png")},
            headers=headers,
        )
        assert up.status_code == 200
        up_ll = client.post(
            f"/api/learners/learners/{learner_id}/documents",
            data={"kind": "ll_copy"},
            files={"file": ("ll.pdf", b"%PDF-1.4\n", "application/pdf")},
            headers=headers,
        )
        assert up_ll.status_code == 200

        # 6. Create enrollment -> triggers welcome notification + timeline
        courses = client.get("/api/learners/courses").json()
        enr = client.post(
            "/api/learners/enrollments",
            json={"learner_id": learner_id, "course_id": courses[1]["id"], "plan": "full"},
            headers=headers,
        )
        assert enr.status_code == 200
        enr_id = enr.json()["id"]

        # 7. Sign enrollment
        sign = client.post(
            f"/api/learners/enrollments/{enr_id}/sign",
            files={"file": ("sig.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        )
        assert sign.status_code == 200
        assert sign.json()["status"] == "active"
        assert sign.json()["signed_at"] is not None

        # 8. Check simulator thread & send YES
        thread = client.get("/api/messaging/thread/9811223344").json()
        assert any(m["template_key"] == "welcome" for m in thread)
        sim = client.post("/api/messaging/simulator/send", json={"phone": "9811223344", "text": "YES"})
        assert sim.status_code == 200
        assert len(sim.json()) == 2
