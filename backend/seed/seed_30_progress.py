"""Dev 3 seed data: skills, 30 LL practice questions, licence cases, notes, vehicle papers/services/fuel."""

from datetime import date, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.licensing import logic as lic_logic
from app.modules.licensing.models import LicenceCase, LicenceFee, TestAttempt
from app.modules.progress.models import LessonNote, PracticeAttempt, Question, Skill
from app.modules.vehiclecare.models import FuelLog, ServiceRecord, VehicleDocument

CAR_SKILLS = [
    ("Clutch control", False, 1),
    ("Steering", False, 2),
    ("Braking", True, 3),
    ("Gear shifting", False, 4),
    ("Reverse parking", True, 5),
    ("Parallel parking", True, 6),
    ("Hill start", True, 7),
    ("Lane discipline", False, 8),
    ("Junctions", True, 9),
    ("Roundabouts", False, 10),
    ("Traffic sense", False, 11),
]

SCOOTER_SKILLS = [
    ("Balance", True, 1),
    ("Braking", True, 2),
    ("Turning", False, 3),
    ("U-turn", False, 4),
    ("Traffic sense", True, 5),
]

QUESTIONS_30 = [
    {"category": "signs", "text": "What does an octagonal red sign with 'STOP' mean?",
     "options": ["Slow down and look", "Stop completely before the line", "Honk and pass", "Yield only to buses"],
     "correct_index": 1, "explanation": "A red octagon always requires a full stop before proceeding safely."},
    {"category": "signs", "text": "An inverted triangle with a red border indicates:",
     "options": ["Give Way", "No Entry", "School Ahead", "One Way"],
     "correct_index": 0, "explanation": "An inverted triangle is the mandatory Give Way / Yield sign."},
    {"category": "signs", "text": "A circular sign with a red border and a crossed-out horn means:",
     "options": ["Horn compulsory", "No horn / Silence zone", "Sound horn twice", "Railway crossing"],
     "correct_index": 1, "explanation": "A crossed horn in a red circle prohibits honking (hospital/school zones)."},
    {"category": "signs", "text": "A blue circular sign with a white arrow pointing straight means:",
     "options": ["No straight entry", "Compulsory ahead only", "One-way traffic ahead", "Dead end"],
     "correct_index": 1, "explanation": "Blue circular signs are mandatory; an upward arrow means compulsory ahead."},
    {"category": "signs", "text": "A triangular sign showing children with school bags warns of:",
     "options": ["Pedestrian crossing", "Playground only", "School ahead", "Cycle track"],
     "correct_index": 2, "explanation": "A red-bordered triangle with children warns drivers of a school zone ahead."},
    {"category": "signs", "text": "A circular sign with '50' inside a red border indicates:",
     "options": ["Minimum speed 50 km/h", "Maximum speed limit 50 km/h", "Distance 50 km", "Highway 50"],
     "correct_index": 1, "explanation": "Numbers in a red-bordered circle specify the maximum permitted speed."},
    {"category": "signs", "text": "A triangular sign with a bumpy road symbol warns of:",
     "options": ["Slippery road", "Speed breaker / rough road ahead", "Falling rocks", "Bridge ahead"],
     "correct_index": 1, "explanation": "This warning sign alerts drivers to a speed hump or uneven road surface."},
    {"category": "signs", "text": "A red circle with a horizontal white bar across the middle means:",
     "options": ["Stop", "No Entry", "No Parking", "Road Closed"],
     "correct_index": 1, "explanation": "A red circle with a horizontal white bar indicates No Entry for all vehicles."},
    {"category": "signs", "text": "A blue rectangular sign with a white 'P' means:",
     "options": ["Petrol pump", "Parking allowed", "Police station", "Pedestrian zone"],
     "correct_index": 1, "explanation": "Blue rectangular signs are informatory; 'P' marks an authorised parking area."},
    {"category": "signs", "text": "A triangular sign showing a train engine warns of:",
     "options": ["Metro station", "Unguarded railway crossing", "Guarded railway crossing", "Tramway"],
     "correct_index": 1, "explanation": "A train symbol without a gate denotes an unguarded level crossing ahead."},
    {"category": "signs", "text": "A red circle with a single diagonal slash over 'P' means:",
     "options": ["No Stopping", "No Parking", "Parking on left", "Paid parking"],
     "correct_index": 1, "explanation": "One diagonal slash over P means No Parking (brief pick-up/drop allowed)."},
    {"category": "signs", "text": "A red circle with an 'X' over a blue background means:",
     "options": ["No Parking", "No Stopping or Standing", "Crossroads", "Accident prone"],
     "correct_index": 1, "explanation": "A cross (X) inside a red circle prohibits stopping or standing at any time."},
    {"category": "signs", "text": "A triangular sign with a right-curving arrow warns of:",
     "options": ["Compulsory right turn", "Right-hand curve ahead", "U-turn ahead", "Slippery road"],
     "correct_index": 1, "explanation": "Warning triangles alert you to road geometry, such as a sharp right curve."},
    {"category": "signs", "text": "A circular sign with a red border and a U-turn arrow crossed out means:",
     "options": ["Compulsory U-turn", "U-turn prohibited", "Roundabout ahead", "Two-way traffic"],
     "correct_index": 1, "explanation": "A crossed U-turn symbol prohibits making a U-turn at that spot."},
    {"category": "signs", "text": "A triangular sign with a person on a zebra crossing warns of:",
     "options": ["School zone", "Pedestrian crossing ahead", "No pedestrians", "Bus stop"],
     "correct_index": 1, "explanation": "Slow down and prepare to yield to pedestrians at the crossing ahead."},
    {"category": "rules", "text": "What does a steady amber (yellow) traffic light mean?",
     "options": ["Speed up to cross", "Stop before the line unless unsafe to do so", "Turn left freely", "Proceed as normal"],
     "correct_index": 1, "explanation": "Amber signals that the light is about to turn red; stop safely before the line."},
    {"category": "rules", "text": "In India, overtaking is normally permitted from which side?",
     "options": ["Left side", "Right side", "Either side", "Shoulder of the road"],
     "correct_index": 1, "explanation": "On left-hand drive roads in India, overtake from the right unless the vehicle ahead is turning right."},
    {"category": "rules", "text": "What is the minimum validity of a newly issued Learner's Licence (LL) in India?",
     "options": ["1 month", "3 months", "6 months", "1 year"],
     "correct_index": 2, "explanation": "A Learner's Licence is valid for 6 months from the date of issue."},
    {"category": "rules", "text": "How many days after LL issue can you appear for the permanent driving test?",
     "options": ["7 days", "15 days", "30 days", "60 days"],
     "correct_index": 2, "explanation": "You must hold a Learner's Licence for at least 30 days before taking the driving test."},
    {"category": "rules", "text": "When an ambulance approaches with siren and flashing lights, you should:",
     "options": ["Maintain speed", "Move to the side and give free passage", "Follow closely behind it", "Stop in the middle lane"],
     "correct_index": 1, "explanation": "Emergency vehicles always have right of way; pull over safely."},
    {"category": "rules", "text": "A Learner's Licence holder driving a vehicle must display:",
     "options": ["Green 'L' sticker", "Red 'L' plate on front and rear", "Yellow 'L' on windscreen", "Nothing if accompanied"],
     "correct_index": 1, "explanation": "A red 'L' on a white background must be displayed visibly on front and rear."},
    {"category": "rules", "text": "What is the legal blood alcohol limit for driving in India?",
     "options": ["30 mg per 100 ml blood", "50 mg per 100 ml blood", "80 mg per 100 ml blood", "100 mg per 100 ml blood"],
     "correct_index": 0, "explanation": "Under Section 185 of the Motor Vehicles Act, exceeding 30 mg/100 ml is an offence."},
    {"category": "rules", "text": "At an uncontrolled roundabout, who has the right of way?",
     "options": ["Vehicles entering from the left", "Traffic already inside the roundabout from the right", "Larger vehicles", "Whoever honks first"],
     "correct_index": 1, "explanation": "Yield to traffic already circulating in the roundabout approaching from your right."},
    {"category": "rules", "text": "Which documents must be carried while driving?",
     "options": ["DL, RC, Insurance, PUC", "Only DL", "Only RC and Aadhaar", "Only Insurance"],
     "correct_index": 0, "explanation": "Driving Licence, Registration Certificate, valid Insurance, and PUC are mandatory."},
    {"category": "rules", "text": "While parking uphill on a road with a kerb, turn your front wheels:",
     "options": ["Away from the kerb", "Towards the kerb", "Straight ahead", "It does not matter"],
     "correct_index": 0, "explanation": "Turning wheels away from the kerb lets the kerb catch the tyre if the car rolls back."},
    {"category": "rules", "text": "A continuous single white/yellow line in the centre of the road means:",
     "options": ["Overtake freely", "Do not cross or overtake", "Parking zone", "Bus lane"],
     "correct_index": 1, "explanation": "A solid centre line prohibits crossing into the opposite lane to overtake."},
    {"category": "rules", "text": "Using a handheld mobile phone while driving is:",
     "options": ["Allowed at red lights", "Allowed under 20 km/h", "Prohibited and punishable", "Allowed on highways"],
     "correct_index": 2, "explanation": "Handheld phone use while driving is a punishable offence under the MV Act."},
    {"category": "rules", "text": "Before starting a car on an incline (hill start), you should:",
     "options": ["Release handbrake first", "Find the clutch biting point while holding handbrake", "Use neutral only", "Rev without clutch"],
     "correct_index": 1, "explanation": "Find the biting point with the handbrake engaged so the car does not roll backward."},
    {"category": "rules", "text": "On a two-wheeler, who is required to wear a helmet?",
     "options": ["Only the rider", "Rider and pillion (over 4 years)", "Only on highways", "Optional in city"],
     "correct_index": 1, "explanation": "Both the rider and pillion passenger must wear BIS-certified helmets."},
    {"category": "rules", "text": "What should you do before changing lanes?",
     "options": ["Honk only", "Check mirrors, blind spot, and use indicator", "Brake suddenly", "Flash headlights"],
     "correct_index": 1, "explanation": "Mirror-Signal-Manoeuvre (MSM) ensures safe lane changes."},
]


def seed(db: Session) -> None:
    """Populate Dev 3 tables idempotently."""
    # 1. Skills
    if db.query(Skill).count() == 0:
        for name, critical, sort in CAR_SKILLS:
            db.add(Skill(kind="car", name=name, critical=critical, sort=sort))
        for name, critical, sort in SCOOTER_SKILLS:
            db.add(Skill(kind="scooter", name=name, critical=critical, sort=sort))
        db.flush()

    # 2. 30 Practice Questions
    if db.query(Question).count() == 0:
        for q in QUESTIONS_30:
            db.add(
                Question(
                    category=q["category"],
                    text=q["text"],
                    options_json=q["options"],
                    correct_index=q["correct_index"],
                    explanation=q["explanation"],
                )
            )
        db.flush()

    # 3. Licence cases for seeded learners/enrollments
    today = date.today()
    if db.query(LicenceCase).count() == 0:
        try:
            enrollments = db.execute(
                text(
                    "SELECT e.id, e.learner_id, c.code, l.has_ll, l.ll_number "
                    "FROM enrollments e "
                    "JOIN courses c ON e.course_id = c.id "
                    "JOIN learners l ON e.learner_id = l.id "
                    "WHERE c.code != 'RF' ORDER BY e.id LIMIT 12"
                )
            ).all()
        except Exception:
            enrollments = []

        for idx, row in enumerate(enrollments):
            eid, lid, _code, _has_ll, ll_num = row
            if idx == 0:
                # Demo cast: LL expiring in 6 days (flagged red!)
                ll_issue = today - timedelta(days=177)
                expiry = today + timedelta(days=6)
                earliest = lic_logic.earliest_test_date(ll_issue)
                stage = "test_eligible"
            elif idx == 1:
                # Becoming eligible in 5 days
                ll_issue = today - timedelta(days=25)
                expiry = lic_logic.ll_expiry(ll_issue)
                earliest = lic_logic.earliest_test_date(ll_issue)
                stage = "ll_issued"
            elif idx in (2, 3):
                ll_issue = today - timedelta(days=45)
                expiry = lic_logic.ll_expiry(ll_issue)
                earliest = lic_logic.earliest_test_date(ll_issue)
                stage = "test_eligible"
            elif idx == 4:
                ll_issue = today - timedelta(days=60)
                expiry = lic_logic.ll_expiry(ll_issue)
                earliest = lic_logic.earliest_test_date(ll_issue)
                stage = "test_booked"
            elif idx == 5:
                ll_issue = today - timedelta(days=90)
                expiry = lic_logic.ll_expiry(ll_issue)
                earliest = lic_logic.earliest_test_date(ll_issue)
                stage = "test_passed"
            elif idx in (6, 7):
                ll_issue = None
                expiry = None
                earliest = None
                stage = "ll_test_scheduled"
            elif _has_ll and ll_num:
                ll_issue = today - timedelta(days=12)
                expiry = lic_logic.ll_expiry(ll_issue)
                earliest = lic_logic.earliest_test_date(ll_issue)
                stage = "ll_issued"
            else:
                ll_issue = None
                expiry = None
                earliest = None
                stage = "documents_pending"

            case = LicenceCase(
                learner_id=lid,
                enrollment_id=eid,
                stage=stage,
                ll_number=(ll_num or f"MH12-2026-00{100 + idx}") if stage not in ("documents_pending", "ll_test_scheduled") else None,
                ll_test_date=(today + timedelta(days=4)) if stage == "ll_test_scheduled" else None,
                ll_issue_date=ll_issue,
                ll_expiry_date=expiry,
                earliest_test_date=earliest,
                rto_test_date=(today + timedelta(days=3)) if stage == "test_booked" else None,
                rto_test_slot="09:00" if stage == "test_booked" else None,
                updated_at=datetime.utcnow(),
            )
            db.add(case)
            db.flush()

            if stage == "test_passed":
                db.add(
                    TestAttempt(
                        case_id=case.id,
                        attempt_no=1,
                        test_date=today - timedelta(days=5),
                        result="pass",
                        remarks="Clean parallel parking and hill start.",
                    )
                )
                db.add(LicenceFee(case_id=case.id, kind="ll_fee", amount=200, paid_on=today - timedelta(days=90)))
                db.add(LicenceFee(case_id=case.id, kind="test_fee", amount=350, paid_on=today - timedelta(days=10)))

    # 4. Lesson notes & practice attempts for completed lessons
    if db.query(LessonNote).count() == 0:
        car_skills = db.query(Skill).filter(Skill.kind == "car").all()
        try:
            completed = db.execute(
                text(
                    "SELECT id, learner_id, instructor_id FROM lessons "
                    "WHERE status = 'completed' ORDER BY id LIMIT 15"
                )
            ).all()
        except Exception:
            completed = []

        for idx, (lesson_id, learner_id, instructor_id) in enumerate(completed):
            ratings = {}
            for s in car_skills:
                base = 4 if idx % 3 == 0 else 3
                if s.name in ("Reverse parking", "Hill start") and idx % 2 == 1:
                    ratings[str(s.id)] = 2
                else:
                    ratings[str(s.id)] = min(5, base + (s.id % 2))
            db.add(
                LessonNote(
                    lesson_id=lesson_id,
                    learner_id=learner_id,
                    instructor_id=instructor_id,
                    ratings_json=ratings,
                    practised_text="Clutch bite point, reverse parking, and traffic junctions",
                    comment="Good mirror checks; keep practising hill starts smoothly.",
                    created_at=datetime.utcnow() - timedelta(days=max(0, 14 - idx)),
                )
            )

    if db.query(PracticeAttempt).count() == 0:
        try:
            lids = [r[0] for r in db.execute(text("SELECT id FROM learners ORDER BY id LIMIT 5")).all()]
        except Exception:
            lids = []
        for idx, lid in enumerate(lids):
            for attempt_idx, pct in enumerate((73, 87, 93) if idx < 2 else (53, 67)):
                db.add(
                    PracticeAttempt(
                        learner_id=lid,
                        taken_at=datetime.utcnow() - timedelta(days=3 - attempt_idx),
                        total=15,
                        correct=round(15 * pct / 100),
                        score_pct=pct,
                        passed=pct >= 60,
                        answers_json={},
                    )
                )

    # 5. Vehicle documents, service records, fuel logs
    if db.query(VehicleDocument).count() == 0:
        try:
            vehicles = db.execute(text("SELECT id, label, kind, odometer FROM vehicles ORDER BY id")).all()
        except Exception:
            vehicles = []

        scooter_flagged = False
        for vid, _label, kind, odom in vehicles:
            ins_days = 180
            if kind == "scooter" and not scooter_flagged:
                ins_days = 7  # Demo cast: scooter insurance expiring in 7 days!
                scooter_flagged = True
            db.add(
                VehicleDocument(
                    vehicle_id=vid,
                    kind="insurance",
                    number=f"INS-MH12-{1000 + vid}",
                    issued_on=today - timedelta(days=365 - ins_days),
                    expires_on=today + timedelta(days=ins_days),
                    cost=4200 if kind == "car" else 1450,
                )
            )
            db.add(
                VehicleDocument(
                    vehicle_id=vid,
                    kind="puc",
                    number=f"PUC-MH12-{2000 + vid}",
                    issued_on=today - timedelta(days=150),
                    expires_on=today + timedelta(days=25 if vid % 4 == 0 else 120),
                    cost=150,
                )
            )
            db.add(
                ServiceRecord(
                    vehicle_id=vid,
                    kind="periodic_service",
                    done_on=today - timedelta(days=45),
                    odometer=max(1000, int(odom or 12000) - 800),
                    cost=3200 if kind == "car" else 900,
                    next_due_on=today + timedelta(days=5 if vid % 5 == 0 else 45),
                    next_due_odometer=int(odom or 12000) + (300 if vid % 5 == 0 else 3000),
                    notes="Oil, filter, brake pad inspection",
                )
            )
            db.add(
                FuelLog(
                    vehicle_id=vid,
                    litres=28.5 if kind == "car" else 4.5,
                    amount=2950 if kind == "car" else 470,
                    odometer=int(odom or 12000),
                    filled_at=datetime.utcnow() - timedelta(days=3),
                )
            )

    db.commit()


def run(db: Session) -> None:
    """Alias for seed runners expecting run(db)."""
    seed(db)
