"""Seed data for fleet & scheduling (Dev 2): 12 cars, 6 scooters, 10 instructors,
~1 month of past completed lessons (when learners/enrollments exist), and sample fines.

Designed to be called by backend/seed/run_all.py: `seed(db)` or `run()`.
Safe and idempotent if run multiple times.
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
import random

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.fleet.models import Breakdown, Fine, Instructor, Vehicle
from app.modules.scheduling.models import Lesson

CAR_MODELS = [
    "Maruti Alto K10",
    "Maruti Swift",
    "Maruti WagonR",
    "Hyundai i10 Nios",
    "Hyundai i20",
    "Tata Tiago",
]

SCOOTER_MODELS = [
    "Honda Activa 6G",
    "TVS Jupiter",
    "Suzuki Access 125",
]

INSTRUCTORS = [
    # (name, phone, gender, shift, skills)
    ("Priya Deshmukh", "9822001001", "female", "morning", "car,scooter"),
    ("Sneha Kulkarni", "9822001002", "female", "evening", "car,scooter"),
    ("Anjali Joshi", "9822001003", "female", "full", "scooter,car"),
    ("Kavita Pawar", "9822001004", "female", "morning", "car"),
    ("Rajesh Patil", "9822001005", "male", "full", "car"),
    ("Amit Shinde", "9822001006", "male", "morning", "car"),
    ("Vikram Jadhav", "9822001007", "male", "evening", "car"),
    ("Sandeep More", "9822001008", "male", "full", "car,scooter"),
    ("Nitin Gokhale", "9822001009", "male", "morning", "scooter,car"),
    ("Rohan Sawant", "9822001010", "male", "evening", "car"),
]


def _seed_vehicles(db: Session):
    if db.query(Vehicle).count() > 0:
        return db.query(Vehicle).order_by(Vehicle.id.asc()).all()

    vehicles = []
    for i in range(1, 61):
        vehicles.append(
            Vehicle(
                label=f"Car {i}",
                reg_no=f"MH12 FG {1000 + i}",
                kind="car",
                model=CAR_MODELS[(i - 1) % len(CAR_MODELS)],
                dual_control=True,
                status="available",
                odometer=18000 + i * 1200,
                active=True,
            )
        )
    for i in range(1, 41):
        vehicles.append(
            Vehicle(
                label=f"Scooter {i}",
                reg_no=f"MH12 FG {2000 + i}",
                kind="scooter",
                model=SCOOTER_MODELS[(i - 1) % len(SCOOTER_MODELS)],
                dual_control=False,
                status="available",
                odometer=5000 + i * 500,
                active=True,
            )
        )
    db.add_all(vehicles)
    db.commit()
    return db.query(Vehicle).order_by(Vehicle.id.asc()).all()


def _seed_instructors(db: Session):
    if db.query(Instructor).count() > 0:
        return db.query(Instructor).order_by(Instructor.id.asc()).all()

    rows = [
        Instructor(
            name=name,
            phone=phone,
            gender=gender,
            shift=shift,
            skills=skills,
            hourly_pay=Decimal("250.00"),
            active=True,
        )
        for name, phone, gender, shift, skills in INSTRUCTORS
    ]
    shifts = ("morning", "evening", "full")
    skill_opts = ("car", "car,scooter", "scooter,car")
    for i in range(11, 101):
        rows.append(
            Instructor(
                name=f"Instructor {i}",
                phone=f"982200{1000 + i}",
                gender="female" if i % 3 == 0 else "male",
                shift=shifts[i % 3],
                skills=skill_opts[i % 3],
                hourly_pay=Decimal("250.00"),
                active=True,
            )
        )
    db.add_all(rows)
    db.commit()
    return db.query(Instructor).order_by(Instructor.id.asc()).all()


def _seed_history_lessons_and_fines(db: Session, instructors, vehicles):
    if db.query(Lesson).count() > 0:
        return

    try:
        learners = db.execute(
            text("SELECT id, vehicle_interest, pickup_required, pickup_address FROM learners ORDER BY id")
        ).mappings().all()
    except Exception:
        learners = []

    if not learners:
        return

    try:
        enrollments = db.execute(
            text("SELECT id, learner_id FROM enrollments ORDER BY id")
        ).mappings().all()
        enr_by_learner = {}
        for e in enrollments:
            enr_by_learner.setdefault(e["learner_id"], e["id"])
    except Exception:
        enr_by_learner = {}

    cars = [v for v in vehicles if v.kind == "car"]
    scooters = [v for v in vehicles if v.kind == "scooter"]
    car_inst = [i for i in instructors if "car" in i.skills]
    scooter_inst = [i for i in instructors if "scooter" in i.skills]

    rng = random.Random(42)
    today = date.today()
    lessons = []
    lesson_counts = {}

    # Seed ~30 days of historical completed lessons without double-booking
    car7 = next((v for v in cars if v.label == "Car 7"), cars[0])
    demo_fine_lesson = None

    for day_offset in range(30, 0, -1):
        d = today - timedelta(days=day_offset)
        slot_times = [time(7, 45), time(9, 0), time(10, 30), time(14, 0), time(16, 0), time(17, 30)]
        for s_idx, t in enumerate(slot_times):
            start_at = datetime.combine(d, t)
            used_inst = set()
            used_veh = set()
            used_learner = set()

            # Schedule up to 4 concurrent lessons per slot
            for k in range(min(4, len(learners))):
                learner = learners[(day_offset * 7 + s_idx * 3 + k) % len(learners)]
                lid = learner["id"]
                if lid in used_learner:
                    continue

                is_scooter = learner["vehicle_interest"] == "scooter"
                inst_pool = scooter_inst if is_scooter else car_inst
                veh_pool = scooters if is_scooter else cars
                dur = 60

                inst = inst_pool[(day_offset + s_idx + k) % len(inst_pool)]
                veh = veh_pool[(day_offset + s_idx + k) % len(veh_pool)]
                if inst.id in used_inst or veh.id in used_veh:
                    continue

                # Force a predictable Car 7 lesson at 07:45 5 days ago for fine tracing demo
                if day_offset == 5 and t == time(7, 45) and k == 0 and not is_scooter:
                    veh = car7

                pickup = bool(learner["pickup_required"]) and rng.random() < 0.4
                block_start_at = start_at - timedelta(minutes=15) if pickup else start_at
                end_at = start_at + timedelta(minutes=dur)

                lesson_counts[lid] = lesson_counts.get(lid, 0) + 1
                lesson = Lesson(
                    learner_id=lid,
                    enrollment_id=enr_by_learner.get(lid),
                    instructor_id=inst.id,
                    vehicle_id=veh.id,
                    kind="regular",
                    start_at=start_at,
                    end_at=end_at,
                    duration_min=dur,
                    block_start_at=block_start_at,
                    status="completed",
                    is_extra=False,
                    pickup=pickup,
                    pickup_address=learner["pickup_address"] if pickup else None,
                    lesson_no=lesson_counts[lid],
                )
                lessons.append(lesson)
                used_inst.add(inst.id)
                used_veh.add(veh.id)
                used_learner.add(lid)

                if day_offset == 5 and t == time(7, 45) and veh.id == car7.id:
                    demo_fine_lesson = lesson

    # Seed a few upcoming lessons for today & tomorrow for the 7 AM rush demo
    tomorrow = today + timedelta(days=1)
    morning_slots = [time(7, 0), time(8, 0), time(9, 0)]
    for s_idx, t in enumerate(morning_slots):
        start_at = datetime.combine(tomorrow, t)
        veh = car7 if s_idx < 2 else cars[s_idx % len(cars)]
        inst = car_inst[s_idx % len(car_inst)]
        learner = learners[s_idx % len(learners)]
        lessons.append(
            Lesson(
                learner_id=learner["id"],
                enrollment_id=enr_by_learner.get(learner["id"]),
                instructor_id=inst.id,
                vehicle_id=veh.id,
                kind="regular",
                start_at=start_at,
                end_at=start_at + timedelta(minutes=60),
                duration_min=60,
                block_start_at=start_at,
                status="booked",
                is_extra=False,
                pickup=False,
                lesson_no=lesson_counts.get(learner["id"], 0) + 1,
            )
        )

    db.add_all(lessons)
    db.commit()

    # Sample fines (untraced initially so staff can click "Trace driver" in the demo)
    if db.query(Fine).count() == 0:
        if demo_fine_lesson is not None:
            offence_at = demo_fine_lesson.start_at + timedelta(minutes=27)  # e.g., 08:12 during 07:45-08:30
        else:
            offence_at = datetime.combine(today - timedelta(days=5), time(8, 12))
        db.add(
            Fine(
                vehicle_id=car7.id,
                challan_no="MH12-CH-2026-0071",
                amount=Decimal("1000.00"),
                offence="Red-light violation at FC Road signal",
                offence_at=offence_at,
                status="open",
            )
        )
        # An unscheduled-use fine (late night)
        db.add(
            Fine(
                vehicle_id=cars[2].id,
                challan_no="MH12-CH-2026-0099",
                amount=Decimal("500.00"),
                offence="No-parking zone near Deccan Gymkhana",
                offence_at=datetime.combine(today - timedelta(days=3), time(23, 15)),
                status="open",
            )
        )
        db.commit()

    # Sample historical resolved breakdown for Car 7 so stats show something
    if db.query(Breakdown).count() == 0:
        db.add(
            Breakdown(
                vehicle_id=car7.id,
                reported_at=datetime.combine(today - timedelta(days=12), time(6, 30)),
                description="Battery failed to crank during morning check",
                status="resolved",
                resolved_at=datetime.combine(today - timedelta(days=12), time(11, 0)),
            )
        )
        db.commit()


def seed(db: Session):
    vehicles = _seed_vehicles(db)
    instructors = _seed_instructors(db)
    _seed_history_lessons_and_fines(db, instructors, vehicles)
    print(f"[seed_20_fleet] Ready: {len(vehicles)} vehicles, {len(instructors)} instructors.")


def run():
    from app.core.db import SessionLocal

    with SessionLocal() as db:
        seed(db)


if __name__ == "__main__":
    run()
