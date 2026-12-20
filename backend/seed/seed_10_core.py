from datetime import date, datetime, timedelta, timezone
from faker import Faker
from sqlalchemy.orm import Session
from app.modules.accounts.models import User
from app.modules.learners.models import Course, Enquiry, Enrollment, Learner, TimelineEvent
from app.modules.messaging.models import Notification

fake = Faker("en_IN")
Faker.seed(42)

COURSES = [
    dict(code="TW", name="Two-Wheeler", price=3500, vehicle_kind="scooter", lessons_total=10, lesson_minutes=30, per_lesson=False, includes_pickup=False, includes_licence_service=False, sim_sessions=0, theory_classes=1),
    dict(code="CL", name="Car Learner", price=7500, vehicle_kind="car", lessons_total=20, lesson_minutes=45, per_lesson=False, includes_pickup=True, includes_licence_service=False, sim_sessions=4, theory_classes=3),
    dict(code="CLL", name="Car + Licence", price=10500, vehicle_kind="car", lessons_total=20, lesson_minutes=45, per_lesson=False, includes_pickup=True, includes_licence_service=True, sim_sessions=4, theory_classes=4),
    dict(code="RF", name="Refresher", price=700, vehicle_kind="car", lessons_total=0, lesson_minutes=60, per_lesson=True, includes_pickup=False, includes_licence_service=False, sim_sessions=0, theory_classes=0),
]

def run(db: Session):
    courses = []
    for c in COURSES:
        obj = Course(**c)
        db.add(obj)
        courses.append(obj)
    db.flush()

    # Core demo staff / owner / instructor accounts
    db.add_all([
        User(name="Aarav Deshmukh (Owner)", phone="9000000001", role="owner"),
        User(name="Priya Kulkarni (Staff)", phone="9000000002", role="staff"),
        User(name="Rohan Joshi (Instructor)", phone="9000000003", role="instructor", instructor_id=1),
    ])

    now = datetime.now(timezone.utc)
    areas = ["Kothrud", "Baner", "Wakad", "Viman Nagar", "Aundh", "Karve Nagar", "Hadapsar"]
    statuses = ["trial", "enrolled", "active", "active", "active", "completed"]

    learners = []
    for i in range(1, 201):
        st = statuses[i % len(statuses)]
        has_ll = True if st in ("enrolled", "active", "completed") else (i % 4 == 0)
        ll_issue = date.today() - timedelta(days=35 + (i % 90)) if has_ll else None
        phone = f"98{10000000 + i:08d}"
        parent_phone = f"97{10000000 + i:08d}"
        learner = Learner(
            code=f"FG-{i:04d}",
            name=fake.name(),
            phone=phone,
            email=f"learner{i}@example.com",
            gender="female" if i % 3 == 0 else "male",
            address=f"{fake.building_number()}, {areas[i % len(areas)]}, Pune",
            parent_name=fake.name(),
            parent_phone=parent_phone,
            vehicle_interest="scooter" if i % 5 == 0 else "car",
            has_ll=has_ll,
            ll_number=f"MH12-LL-2026-{1000 + i}" if has_ll else None,
            ll_issue_date=ll_issue,
            source=["call", "walk_in", "whatsapp", "web"][i % 4],
            status=st,
            pickup_required=(i % 2 == 1),
            pickup_address=f"{areas[i % len(areas)]}, Pune",
            preferred_instructor_gender="female" if i % 4 == 0 else None,
            created_at=now - timedelta(days=i % 90),
        )
        db.add(learner)
        learners.append(learner)
    db.flush()

    # Demo learner & parent login accounts (mapped to learner #1)
    db.add_all([
        User(name=f"{learners[0].name} (Learner)", phone=learners[0].phone, role="learner", learner_id=learners[0].id),
        User(name=f"{learners[0].parent_name} (Parent)", phone=learners[0].parent_phone, role="parent", learner_id=learners[0].id),
    ])

    # Enrollments for non-trial learners
    for idx, l in enumerate(learners):
        if l.status in ("enrolled", "active", "completed"):
            course = courses[1] if l.vehicle_interest == "car" else courses[0]
            if idx % 3 == 0 and l.vehicle_interest == "car":
                course = courses[2]
            used = 12 if (l.status == "active" and course.lessons_total == 20) else (course.lessons_total if l.status == "completed" else 2)
            enr = Enrollment(
                learner_id=l.id,
                course_id=course.id,
                status="completed" if l.status == "completed" else ("pending_sign" if l.status == "enrolled" else "active"),
                lessons_total=course.lessons_total,
                lessons_used=min(used, course.lessons_total),
                plan="half_half" if idx % 2 == 0 else "full",
                signed_at=now - timedelta(days=10) if l.status in ("active", "completed") else None,
            )
            db.add(enr)
            db.add(TimelineEvent(
                learner_id=l.id,
                kind="enrollment.created",
                title=f"Enrolled in {course.name}",
                ref_type="course",
                ref_id=course.id,
            ))

    # 100 enquiries
    enq_statuses = ["new", "contacted", "trial_booked", "converted", "lost"]
    for i in range(1, 101):
        st = enq_statuses[i % len(enq_statuses)]
        db.add(Enquiry(
            name=fake.name(),
            phone=f"99{20000000 + i:08d}",
            vehicle_interest="scooter" if i % 4 == 0 else "car",
            has_ll=(i % 3 == 0),
            preferred_time="7:00 AM" if i % 2 == 0 else "5:30 PM",
            area=areas[i % len(areas)],
            source=["call", "walk_in", "whatsapp", "web"][i % 4],
            status=st,
            notes="Interested in morning slots",
            learner_id=learners[i].id if st == "converted" else None,
        ))

    # Sample notifications for demo simulator
    db.add_all([
        Notification(
            learner_id=learners[0].id,
            target="learner",
            phone=learners[0].phone,
            template_key="welcome",
            params_json="{}",
            body=f"Welcome to FirstGear, {learners[0].name}! You joined Car Learning (20 lessons).",
            direction="out",
            severity="info",
        ),
        Notification(
            learner_id=learners[0].id,
            target="staff",
            phone=learners[0].phone,
            template_key="ll_expiring",
            params_json="{}",
            body=f"{learners[0].name}'s learner's licence expires in 14 days. Book the driving test now.",
            direction="out",
            severity="alert",
        ),
    ])
