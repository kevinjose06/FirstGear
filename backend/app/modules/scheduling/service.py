"""Scheduling business logic: conflict-free booking, balance, moves, cancels, replanning."""

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
import threading
from typing import Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.events import publish
from app.modules.fleet.models import Instructor, InstructorLeave, Vehicle, VehicleDowntime

from .config import (
    DEFAULT_EXTRA_LESSON_PRICE,
    DURATION_MIN,
    LATE_CANCEL_HOURS,
    MAX_LESSONS_PER_LEARNER_PER_DAY,
    OPERATING_END_HOUR,
    OPERATING_START_HOUR,
    PICKUP_BUFFER_MIN,
    REPLAN_WINDOW_HOURS,
    SLOT_GRID_MIN,
)
from .logic import (
    Interval,
    distance_pickup_buffer_min,
    exceeds_daily_lesson_limit,
    free_starts,
    is_late_cancel,
    lesson_block,
    overlaps,
    rank_pairs,
    shift_window,
)
from .models import Lesson

# Process-wide lock ensuring zero double-booking even under concurrent requests
BOOKING_LOCK = threading.Lock()


class SlotConflict(Exception):
    """Raised when an instructor, vehicle, or learner is already busy for a slot."""


class SchedulingError(Exception):
    """Raised for invalid scheduling operations (missing record, bad state, etc.)."""


def _naive(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _kind_to_vehicle_kind(kind: str, fallback: str = "car") -> str:
    if kind in ("scooter", "two_wheeler"):
        return "scooter"
    if kind in ("car", "refresher", "rto_test"):
        return "car"
    return fallback


def _get_enrollment_info(db: Session, enrollment_id: int) -> Optional[dict]:
    """Read enrollment via Dev 1's public service if present, else read-only SQL."""
    try:
        from app.modules.learners import service as learners_service

        fn = getattr(learners_service, "get_enrollment", None)
        if fn is not None:
            enr = fn(db, enrollment_id)
            if enr is not None:
                return {
                    "id": enr.id if not isinstance(enr, dict) else enr["id"],
                    "lessons_total": enr.lessons_total if not isinstance(enr, dict) else enr["lessons_total"],
                    "lessons_used": enr.lessons_used if not isinstance(enr, dict) else enr["lessons_used"],
                    "extra_lesson_price": float(
                        getattr(enr, "extra_lesson_price", DEFAULT_EXTRA_LESSON_PRICE)
                        if not isinstance(enr, dict)
                        else enr.get("extra_lesson_price", DEFAULT_EXTRA_LESSON_PRICE)
                    ),
                    "status": enr.status if not isinstance(enr, dict) else enr["status"],
                }
    except Exception:
        pass

    try:
        row = db.execute(
            text(
                """
                SELECT id, lessons_total, lessons_used, extra_lesson_price, status
                FROM enrollments
                WHERE id = :eid
                """
            ),
            {"eid": enrollment_id},
        ).mappings().first()
        if row:
            return {
                "id": row["id"],
                "lessons_total": int(row["lessons_total"] or 0),
                "lessons_used": int(row["lessons_used"] or 0),
                "extra_lesson_price": float(row["extra_lesson_price"] or DEFAULT_EXTRA_LESSON_PRICE),
                "status": row["status"],
            }
    except Exception:
        return None
    return None


def _get_learner_prefs(db: Session, learner_id: int) -> dict:
    """Read learner preferences safely (falls back to empty dict if table unavailable)."""
    try:
        from app.modules.learners import service as learners_service

        fn = getattr(learners_service, "get_learner", None)
        if fn is not None:
            lrn = fn(db, learner_id)
            if lrn is not None:
                return {
                    "vehicle_interest": getattr(lrn, "vehicle_interest", "car")
                    if not isinstance(lrn, dict)
                    else lrn.get("vehicle_interest", "car"),
                    "preferred_instructor_gender": getattr(lrn, "preferred_instructor_gender", None)
                    if not isinstance(lrn, dict)
                    else lrn.get("preferred_instructor_gender"),
                    "preferred_instructor_id": getattr(lrn, "preferred_instructor_id", None)
                    if not isinstance(lrn, dict)
                    else lrn.get("preferred_instructor_id"),
                }
    except Exception:
        pass

    try:
        row = db.execute(
            text(
                """
                SELECT vehicle_interest, preferred_instructor_gender, preferred_instructor_id
                FROM learners
                WHERE id = :lid
                """
            ),
            {"lid": learner_id},
        ).mappings().first()
        if row:
            return dict(row)
    except Exception:
        pass
    return {"vehicle_interest": "car"}


def _learner_history_hints(db: Session, learner_id: int) -> Tuple[Optional[int], Optional[int]]:
    """Return (usual_instructor_id, last_vehicle_id) for progress continuity."""
    last_lesson = (
        db.query(Lesson)
        .filter(Lesson.learner_id == learner_id, Lesson.status == "completed")
        .order_by(Lesson.start_at.desc())
        .first()
    )
    if not last_lesson:
        return None, None
    return last_lesson.instructor_id, last_lesson.vehicle_id


def _instructor_loads(db: Session, target_date: date) -> Dict[int, int]:
    day_start = datetime.combine(target_date, time.min)
    day_end = datetime.combine(target_date, time.max)
    rows = (
        db.query(Lesson.instructor_id)
        .filter(
            Lesson.status == "booked",
            Lesson.start_at >= day_start,
            Lesson.start_at <= day_end,
        )
        .all()
    )
    counts: Dict[int, int] = defaultdict(int)
    for (inst_id,) in rows:
        counts[inst_id] += 1
    return counts


def build_busy(db: Session, window_start: datetime, window_end: datetime) -> Dict[str, Dict[int, List[Interval]]]:
    """Load busy intervals for every instructor, vehicle, and learner in [window_start, window_end]."""
    busy_inst: Dict[int, List[Interval]] = defaultdict(list)
    busy_veh: Dict[int, List[Interval]] = defaultdict(list)
    busy_lrn: Dict[int, List[Interval]] = defaultdict(list)

    lessons = (
        db.query(Lesson)
        .filter(
            Lesson.status.in_(("booked", "completed")),
            Lesson.block_start_at < window_end,
            Lesson.end_at > window_start,
        )
        .all()
    )
    for l in lessons:
        interval = (_naive(l.block_start_at), _naive(l.end_at))
        busy_inst[l.instructor_id].append(interval)
        busy_veh[l.vehicle_id].append(interval)
        busy_lrn[l.learner_id].append((_naive(l.start_at), _naive(l.end_at)))

    d_from = window_start.date()
    d_to = window_end.date()

    leaves = (
        db.query(InstructorLeave)
        .filter(InstructorLeave.date_from <= d_to, InstructorLeave.date_to >= d_from)
        .all()
    )
    for lv in leaves:
        busy_inst[lv.instructor_id].append(
            (datetime.combine(lv.date_from, time.min), datetime.combine(lv.date_to, time.max))
        )

    downtimes = (
        db.query(VehicleDowntime)
        .filter(VehicleDowntime.date_from <= d_to, VehicleDowntime.date_to >= d_from)
        .all()
    )
    for dt in downtimes:
        busy_veh[dt.vehicle_id].append(
            (datetime.combine(dt.date_from, time.min), datetime.combine(dt.date_to, time.max))
        )

    return {"instructor": busy_inst, "vehicle": busy_veh, "learner": busy_lrn}


def _check_conflicts(
    db: Session,
    *,
    learner_id: int,
    instructor_id: int,
    vehicle_id: int,
    block_start: datetime,
    lesson_start: datetime,
    lesson_end: datetime,
    exclude_lesson_id: Optional[int] = None,
):
    """Raise SlotConflict if any of instructor, vehicle, or learner is unavailable."""
    inst = db.query(Instructor).filter(Instructor.id == instructor_id, Instructor.active.is_(True)).first()
    if not inst:
        raise SlotConflict(f"Instructor {instructor_id} is unavailable")

    veh = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.active.is_(True)).first()
    if not veh or veh.status != "available":
        raise SlotConflict(f"Vehicle {vehicle_id} is not available")

    day = lesson_start.date()
    leave_hit = (
        db.query(InstructorLeave)
        .filter(
            InstructorLeave.instructor_id == instructor_id,
            InstructorLeave.date_from <= day,
            InstructorLeave.date_to >= day,
        )
        .first()
    )
    if leave_hit:
        raise SlotConflict(f"Instructor {instructor_id} is on leave on {day}")

    dt_hit = (
        db.query(VehicleDowntime)
        .filter(
            VehicleDowntime.vehicle_id == vehicle_id,
            VehicleDowntime.date_from <= day,
            VehicleDowntime.date_to >= day,
        )
        .first()
    )
    if dt_hit:
        raise SlotConflict(f"Vehicle {vehicle_id} is in downtime on {day}")

    q = db.query(Lesson).filter(
        Lesson.status.in_(("booked", "completed")),
        Lesson.block_start_at < lesson_end,
        Lesson.end_at > block_start,
    )
    if exclude_lesson_id is not None:
        q = q.filter(Lesson.id != exclude_lesson_id)

    for existing in q.all():
        ex_b0, ex_b1 = _naive(existing.block_start_at), _naive(existing.end_at)
        if existing.instructor_id == instructor_id and overlaps(block_start, lesson_end, ex_b0, ex_b1):
            raise SlotConflict(f"Instructor {instructor_id} already booked for this slot")
        if existing.vehicle_id == vehicle_id and overlaps(block_start, lesson_end, ex_b0, ex_b1):
            raise SlotConflict(f"Vehicle {vehicle_id} already booked for this slot")
        if existing.learner_id == learner_id and overlaps(lesson_start, lesson_end, _naive(existing.start_at), ex_b1):
            raise SlotConflict(f"Learner {learner_id} already has a lesson at this time")


def get_balance(db: Session, enrollment_id: int) -> Optional[dict]:
    enr = _get_enrollment_info(db, enrollment_id)
    if not enr:
        return None
    booked = (
        db.query(Lesson)
        .filter(
            Lesson.enrollment_id == enrollment_id,
            Lesson.status == "booked",
            Lesson.is_extra.is_(False),
            Lesson.kind == "regular",
        )
        .count()
    )
    total = enr["lessons_total"]
    used = enr["lessons_used"]
    remaining = max(0, total - used - booked)
    return {
        "enrollment_id": enrollment_id,
        "lessons_total": total,
        "lessons_used": used,
        "lessons_booked": booked,
        "lessons_remaining": remaining,
        "extra_lesson_price": enr["extra_lesson_price"],
        "status": enr["status"],
    }


def _next_lesson_no(db: Session, learner_id: int) -> int:
    count = (
        db.query(Lesson)
        .filter(
            Lesson.learner_id == learner_id,
            Lesson.status.in_(("booked", "completed", "cancelled_late", "no_show")),
        )
        .count()
    )
    return count + 1


# --- Public cross-module functions (PRD Section 5.2) ---

def find_free_slots(
    db: Session,
    learner_id: int,
    target_date: date,
    kind: str = "car",
    pickup: bool = False,
    instructor_gender: Optional[str] = None,
) -> List[dict]:
    """Return free start times grouped by start with ranked (instructor, vehicle) options."""
    prefs = _get_learner_prefs(db, learner_id)
    if kind == "regular":
        vkind = _kind_to_vehicle_kind(prefs.get("vehicle_interest", "car"))
        duration = DURATION_MIN.get(vkind, 45)
    else:
        vkind = _kind_to_vehicle_kind(kind, fallback=prefs.get("vehicle_interest", "car"))
        duration = DURATION_MIN.get(kind, DURATION_MIN.get(vkind, 45))

    gender_filter = instructor_gender or prefs.get("preferred_instructor_gender")

    day_start = datetime.combine(target_date, time(hour=OPERATING_START_HOUR))
    day_end = datetime.combine(target_date, time(hour=OPERATING_END_HOUR))
    busy = build_busy(db, day_start, day_end)

    instructors = db.query(Instructor).filter(Instructor.active.is_(True)).all()
    qualified_instructors = [
        inst
        for inst in instructors
        if vkind in [s.strip() for s in (inst.skills or "").split(",")]
        and (not gender_filter or inst.gender == gender_filter)
    ]

    vehicles = db.query(Vehicle).filter(Vehicle.active.is_(True), Vehicle.kind == vkind, Vehicle.status == "available").all()
    if vkind == "car":
        vehicles = [v for v in vehicles if v.dual_control]

    usual_inst, last_veh = _learner_history_hints(db, learner_id)
    if usual_inst is None and prefs.get("preferred_instructor_id"):
        usual_inst = prefs["preferred_instructor_id"]
    loads = _instructor_loads(db, target_date)

    by_start: Dict[datetime, List[dict]] = defaultdict(list)

    for inst in qualified_instructors:
        w_start, w_end = shift_window(target_date, inst.shift)
        for veh in vehicles:
            combined_busy = (
                busy["instructor"].get(inst.id, [])
                + busy["vehicle"].get(veh.id, [])
                + busy["learner"].get(learner_id, [])
            )
            starts = free_starts(
                w_start,
                w_end,
                duration,
                combined_busy,
                step_min=SLOT_GRID_MIN,
                pickup=pickup,
                buffer_min=PICKUP_BUFFER_MIN,
            )
            for s in starts:
                by_start[s].append(
                    {
                        "instructor_id": inst.id,
                        "name": inst.name,
                        "gender": inst.gender,
                        "vehicle_id": veh.id,
                        "vehicle_label": veh.label,
                    }
                )

    out = []
    for s in sorted(by_start.keys()):
        # Keep best vehicle per instructor at this start time
        ranked = rank_pairs(by_start[s], usual_instructor_id=usual_inst, last_vehicle_id=last_veh, instructor_loads=loads)
        seen_inst = set()
        options = []
        for r in ranked:
            if r["instructor_id"] in seen_inst:
                continue
            seen_inst.add(r["instructor_id"])
            options.append(
                {
                    "id": r["instructor_id"],
                    "name": r["name"],
                    "gender": r["gender"],
                    "vehicle_id": r["vehicle_id"],
                    "vehicle_label": r["vehicle_label"],
                }
            )
        out.append(
            {
                "start": s,
                "end": s + timedelta(minutes=duration),
                "duration_min": duration,
                "instructors": options,
            }
        )
    return out


def reserve_slot(
    db: Session,
    *,
    learner_id: int,
    vehicle_id: int,
    instructor_id: int,
    start_at: datetime,
    end_at: datetime,
    kind: str = "rto_test",
    created_by: Optional[int] = None,
) -> int:
    """Reserve a specific slot (e.g., 90-min RTO test car). Returns lesson id or raises SlotConflict."""
    s = _naive(start_at)
    e = _naive(end_at)
    duration = int((e - s).total_seconds() // 60)

    with BOOKING_LOCK:
        _check_conflicts(
            db,
            learner_id=learner_id,
            instructor_id=instructor_id,
            vehicle_id=vehicle_id,
            block_start=s,
            lesson_start=s,
            lesson_end=e,
        )
        lesson = Lesson(
            learner_id=learner_id,
            enrollment_id=None,
            instructor_id=instructor_id,
            vehicle_id=vehicle_id,
            kind=kind,
            start_at=s,
            end_at=e,
            duration_min=duration,
            block_start_at=s,
            status="booked",
            is_extra=False,
            pickup=False,
            lesson_no=_next_lesson_no(db, learner_id),
            created_by=created_by,
        )
        db.add(lesson)
        db.commit()
        db.refresh(lesson)

    publish("lesson.booked", lesson_id=lesson.id, learner_id=learner_id)
    return lesson.id


# --- Core booking operations ---

def _learner_coords(db: Session, learner_id: int) -> Tuple[Optional[float], Optional[float]]:
    try:
        row = db.execute(
            text("SELECT lat, lng FROM learners WHERE id = :lid"),
            {"lid": learner_id},
        ).mappings().first()
        if row and row["lat"] is not None and row["lng"] is not None:
            return float(row["lat"]), float(row["lng"])
    except Exception:
        pass
    return None, None


def _compute_pickup_buffer(db: Session, learner_id: int, instructor_id: int, lesson_start: datetime) -> int:
    """Use Haversine distance from the instructor's previous lesson learner if coords exist."""
    lat2, lng2 = _learner_coords(db, learner_id)
    if lat2 is None or lng2 is None:
        return PICKUP_BUFFER_MIN

    prev = (
        db.query(Lesson)
        .filter(
            Lesson.instructor_id == instructor_id,
            Lesson.status.in_(("booked", "completed")),
            Lesson.end_at <= lesson_start,
            Lesson.end_at >= datetime.combine(lesson_start.date(), time.min),
        )
        .order_by(Lesson.end_at.desc())
        .first()
    )
    if not prev:
        return PICKUP_BUFFER_MIN
    lat1, lng1 = _learner_coords(db, prev.learner_id)
    return distance_pickup_buffer_min(lat1, lng1, lat2, lng2)


def book_lesson(
    db: Session,
    *,
    learner_id: int,
    enrollment_id: Optional[int],
    instructor_id: int,
    vehicle_id: int,
    kind: str,
    start_at: datetime,
    pickup: bool = False,
    pickup_address: Optional[str] = None,
    created_by: Optional[int] = None,
    enforce_daily_limit: bool = True,
) -> Lesson:
    s = _naive(start_at)
    veh = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not veh:
        raise SlotConflict(f"Vehicle {vehicle_id} not found")

    if kind == "regular":
        duration = DURATION_MIN.get(veh.kind, 45)
    else:
        duration = DURATION_MIN.get(kind, DURATION_MIN.get(veh.kind, 45))

    buffer_min = _compute_pickup_buffer(db, learner_id, instructor_id, s) if pickup else PICKUP_BUFFER_MIN
    b0, b1 = lesson_block(s, duration, pickup=pickup, buffer_min=buffer_min)

    with BOOKING_LOCK:
        if enforce_daily_limit and kind == "regular":
            day_start = datetime.combine(s.date(), time.min)
            day_end = datetime.combine(s.date(), time.max)
            same_day_starts = [
                row[0]
                for row in db.query(Lesson.start_at)
                .filter(
                    Lesson.learner_id == learner_id,
                    Lesson.kind == "regular",
                    Lesson.status.in_(("booked", "completed")),
                    Lesson.start_at >= day_start,
                    Lesson.start_at <= day_end,
                )
                .all()
            ]
            if exceeds_daily_lesson_limit(same_day_starts, s.date(), MAX_LESSONS_PER_LEARNER_PER_DAY):
                raise SlotConflict("Learner already has a regular lesson booked on this date")

        _check_conflicts(
            db,
            learner_id=learner_id,
            instructor_id=instructor_id,
            vehicle_id=vehicle_id,
            block_start=b0,
            lesson_start=s,
            lesson_end=b1,
        )

        is_extra = False
        if kind == "regular" and enrollment_id is not None:
            bal = get_balance(db, enrollment_id)
            if bal is not None and bal["lessons_remaining"] <= 0:
                is_extra = True

        lesson = Lesson(
            learner_id=learner_id,
            enrollment_id=enrollment_id,
            instructor_id=instructor_id,
            vehicle_id=vehicle_id,
            kind=kind,
            start_at=s,
            end_at=b1,
            duration_min=duration,
            block_start_at=b0,
            status="booked",
            is_extra=is_extra,
            pickup=pickup,
            pickup_address=pickup_address,
            lesson_no=_next_lesson_no(db, learner_id),
            created_by=created_by,
        )
        db.add(lesson)
        db.commit()
        db.refresh(lesson)

    publish("lesson.booked", lesson_id=lesson.id, learner_id=learner_id)
    return lesson


def cancel_lesson(
    db: Session,
    lesson_id: int,
    *,
    waive_late: bool = False,
    reason: Optional[str] = None,
    now: Optional[datetime] = None,
    allow_waive: bool = False,
) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise SchedulingError("Lesson not found")
    if lesson.status != "booked":
        raise SchedulingError(f"Cannot cancel lesson in status '{lesson.status}'")

    current_time = _naive(now) if now else _utcnow()
    late = is_late_cancel(current_time, _naive(lesson.start_at), hours=LATE_CANCEL_HOURS)
    effective_late = late and not (waive_late and allow_waive)

    lesson.status = "cancelled_late" if effective_late else "cancelled"
    lesson.cancelled_at = current_time
    lesson.cancel_reason = reason or ("late_cancel" if effective_late else "cancelled")
    db.commit()
    db.refresh(lesson)

    publish(
        "lesson.cancelled",
        lesson_id=lesson.id,
        learner_id=lesson.learner_id,
        enrollment_id=lesson.enrollment_id,
        late=effective_late,
        is_extra=lesson.is_extra,
        reason=lesson.cancel_reason,
    )
    return lesson


def move_lesson(
    db: Session,
    lesson_id: int,
    *,
    new_start_at: datetime,
    new_instructor_id: Optional[int] = None,
    new_vehicle_id: Optional[int] = None,
    reason: str = "learner_request",
) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise SchedulingError("Lesson not found")
    if lesson.status != "booked":
        raise SchedulingError(f"Cannot move lesson in status '{lesson.status}'")

    old_start = _naive(lesson.start_at)
    s = _naive(new_start_at)
    inst_id = new_instructor_id or lesson.instructor_id
    veh_id = new_vehicle_id or lesson.vehicle_id
    b0, b1 = lesson_block(s, lesson.duration_min, pickup=lesson.pickup, buffer_min=PICKUP_BUFFER_MIN)

    with BOOKING_LOCK:
        _check_conflicts(
            db,
            learner_id=lesson.learner_id,
            instructor_id=inst_id,
            vehicle_id=veh_id,
            block_start=b0,
            lesson_start=s,
            lesson_end=b1,
            exclude_lesson_id=lesson.id,
        )
        lesson.start_at = s
        lesson.end_at = b1
        lesson.block_start_at = b0
        lesson.instructor_id = inst_id
        lesson.vehicle_id = veh_id
        db.commit()
        db.refresh(lesson)

    publish(
        "lesson.moved",
        lesson_id=lesson.id,
        learner_id=lesson.learner_id,
        reason=reason,
        old_start_at=old_start.isoformat(),
    )
    return lesson


def complete_lesson(db: Session, lesson_id: int) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise SchedulingError("Lesson not found")
    if lesson.status != "booked":
        raise SchedulingError(f"Cannot complete lesson in status '{lesson.status}'")

    lesson.status = "completed"
    db.commit()
    db.refresh(lesson)

    publish(
        "lesson.completed",
        lesson_id=lesson.id,
        learner_id=lesson.learner_id,
        enrollment_id=lesson.enrollment_id,
        is_extra=lesson.is_extra,
        kind=lesson.kind,
    )
    return lesson


def mark_no_show(db: Session, lesson_id: int) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise SchedulingError("Lesson not found")
    if lesson.status != "booked":
        raise SchedulingError(f"Cannot mark no-show for lesson in status '{lesson.status}'")

    lesson.status = "no_show"
    db.commit()
    db.refresh(lesson)
    return lesson


def list_lessons(
    db: Session,
    *,
    learner_id: Optional[int] = None,
    instructor_id: Optional[int] = None,
    target_date: Optional[date] = None,
    status: Optional[str] = None,
) -> List[Lesson]:
    q = db.query(Lesson)
    if learner_id is not None:
        q = q.filter(Lesson.learner_id == learner_id)
    if instructor_id is not None:
        q = q.filter(Lesson.instructor_id == instructor_id)
    if status:
        q = q.filter(Lesson.status == status)
    if target_date is not None:
        d_start = datetime.combine(target_date, time.min)
        d_end = datetime.combine(target_date, time.max)
        q = q.filter(Lesson.start_at >= d_start, Lesson.start_at <= d_end)
    return q.order_by(Lesson.start_at.asc()).all()


def get_board(db: Session, target_date: date) -> dict:
    instructors = db.query(Instructor).filter(Instructor.active.is_(True)).order_by(Instructor.id.asc()).all()
    vehicles = db.query(Vehicle).filter(Vehicle.active.is_(True)).order_by(Vehicle.id.asc()).all()
    lessons = list_lessons(db, target_date=target_date)

    leave_ids = {
        r.instructor_id
        for r in db.query(InstructorLeave)
        .filter(InstructorLeave.date_from <= target_date, InstructorLeave.date_to >= target_date)
        .all()
    }
    downtime_ids = {
        r.vehicle_id
        for r in db.query(VehicleDowntime)
        .filter(VehicleDowntime.date_from <= target_date, VehicleDowntime.date_to >= target_date)
        .all()
    }

    return {
        "date": target_date,
        "instructors": [
            {
                "id": i.id,
                "name": i.name,
                "gender": i.gender,
                "shift": i.shift,
                "skills": i.skills,
                "on_leave": i.id in leave_ids,
            }
            for i in instructors
        ],
        "vehicles": [
            {
                "id": v.id,
                "label": v.label,
                "kind": v.kind,
                "status": "garage" if (v.id in downtime_ids and v.status == "available") else v.status,
            }
            for v in vehicles
        ],
        "lessons": lessons,
    }


def run_reminders(db: Session, now: Optional[datetime] = None) -> dict:
    """Publish `lesson.reminder_due` for booked lessons 20–28 hours ahead."""
    cur = _naive(now) if now else _utcnow()
    win_start = cur + timedelta(hours=20)
    win_end = cur + timedelta(hours=28)
    lessons = (
        db.query(Lesson)
        .filter(
            Lesson.status == "booked",
            Lesson.start_at >= win_start,
            Lesson.start_at <= win_end,
        )
        .all()
    )
    ids = []
    for l in lessons:
        publish("lesson.reminder_due", lesson_id=l.id, learner_id=l.learner_id)
        ids.append(l.id)
    return {"reminders_sent": len(ids), "lesson_ids": ids}


# --- 7 AM Rush Replanning (PRD Section 7.2 Step 4) ---

def _try_replan_lesson(db: Session, lesson: Lesson, reason: str) -> str:
    """Try to replan one affected booked lesson in priority order:
      1. Same slot, another vehicle of the same kind (same instructor)
      2. Same slot, another instructor (respecting gender preference & skill)
      3. Nearest free slot same day within ±2 hours
      4. Cancel without counting
    Returns one of: 'moved_vehicle', 'moved_instructor', 'moved_time', 'cancelled'.
    """
    veh = db.query(Vehicle).filter(Vehicle.id == lesson.vehicle_id).first()
    vkind = veh.kind if veh else "car"
    s = _naive(lesson.start_at)
    e = _naive(lesson.end_at)
    b0 = _naive(lesson.block_start_at)
    target_date = s.date()

    # 1. Same slot, another vehicle of same kind (keep same instructor)
    alt_vehicles = (
        db.query(Vehicle)
        .filter(
            Vehicle.active.is_(True),
            Vehicle.kind == vkind,
            Vehicle.status == "available",
            Vehicle.id != lesson.vehicle_id,
        )
        .all()
    )
    if vkind == "car":
        alt_vehicles = [v for v in alt_vehicles if v.dual_control]

    for av in alt_vehicles:
        try:
            with BOOKING_LOCK:
                _check_conflicts(
                    db,
                    learner_id=lesson.learner_id,
                    instructor_id=lesson.instructor_id,
                    vehicle_id=av.id,
                    block_start=b0,
                    lesson_start=s,
                    lesson_end=e,
                    exclude_lesson_id=lesson.id,
                )
                lesson.vehicle_id = av.id
                db.commit()
                db.refresh(lesson)
            publish(
                "lesson.moved",
                lesson_id=lesson.id,
                learner_id=lesson.learner_id,
                reason=reason,
                old_start_at=s.isoformat(),
            )
            return "moved_vehicle"
        except SlotConflict:
            continue

    # 2. Same slot, another instructor (respect learner gender preference & skill)
    prefs = _get_learner_prefs(db, lesson.learner_id)
    gender_pref = prefs.get("preferred_instructor_gender")
    alt_instructors = (
        db.query(Instructor)
        .filter(Instructor.active.is_(True), Instructor.id != lesson.instructor_id)
        .all()
    )
    alt_instructors = [
        i
        for i in alt_instructors
        if vkind in [sk.strip() for sk in (i.skills or "").split(",")]
        and (not gender_pref or i.gender == gender_pref)
    ]

    candidate_vehicles = [v for v in alt_vehicles]
    if veh and veh.status == "available" and veh.active:
        candidate_vehicles.insert(0, veh)

    for ai in alt_instructors:
        for cv in candidate_vehicles:
            try:
                with BOOKING_LOCK:
                    _check_conflicts(
                        db,
                        learner_id=lesson.learner_id,
                        instructor_id=ai.id,
                        vehicle_id=cv.id,
                        block_start=b0,
                        lesson_start=s,
                        lesson_end=e,
                        exclude_lesson_id=lesson.id,
                    )
                    lesson.instructor_id = ai.id
                    lesson.vehicle_id = cv.id
                    db.commit()
                    db.refresh(lesson)
                publish(
                    "lesson.moved",
                    lesson_id=lesson.id,
                    learner_id=lesson.learner_id,
                    reason=reason,
                    old_start_at=s.isoformat(),
                )
                return "moved_instructor"
            except SlotConflict:
                continue

    # 3. Nearest free slot same day within ±2 hours
    free = find_free_slots(
        db,
        learner_id=lesson.learner_id,
        target_date=target_date,
        kind=lesson.kind if lesson.kind != "regular" else vkind,
        pickup=lesson.pickup,
        instructor_gender=gender_pref,
    )
    candidates = [
        slot
        for slot in free
        if slot["instructors"]
        and abs((_naive(slot["start"]) - s).total_seconds()) <= REPLAN_WINDOW_HOURS * 3600
    ]
    candidates.sort(key=lambda slot: abs((_naive(slot["start"]) - s).total_seconds()))

    for slot in candidates:
        opt = slot["instructors"][0]
        ns = _naive(slot["start"])
        nb0, nb1 = lesson_block(ns, lesson.duration_min, pickup=lesson.pickup, buffer_min=PICKUP_BUFFER_MIN)
        try:
            with BOOKING_LOCK:
                _check_conflicts(
                    db,
                    learner_id=lesson.learner_id,
                    instructor_id=opt["id"],
                    vehicle_id=opt["vehicle_id"],
                    block_start=nb0,
                    lesson_start=ns,
                    lesson_end=nb1,
                    exclude_lesson_id=lesson.id,
                )
                lesson.start_at = ns
                lesson.end_at = nb1
                lesson.block_start_at = nb0
                lesson.instructor_id = opt["id"]
                lesson.vehicle_id = opt["vehicle_id"]
                db.commit()
                db.refresh(lesson)
            publish(
                "lesson.moved",
                lesson_id=lesson.id,
                learner_id=lesson.learner_id,
                reason=reason,
                old_start_at=s.isoformat(),
            )
            return "moved_time"
        except SlotConflict:
            continue

    # 4. Otherwise cancel WITHOUT counting
    lesson.status = "cancelled"
    lesson.cancelled_at = _utcnow()
    lesson.cancel_reason = f"replan_failed:{reason}"
    db.commit()
    db.refresh(lesson)
    publish(
        "lesson.cancelled",
        lesson_id=lesson.id,
        learner_id=lesson.learner_id,
        enrollment_id=lesson.enrollment_id,
        late=False,
        is_extra=lesson.is_extra,
        reason=lesson.cancel_reason,
    )
    return "cancelled"


def replan_for_vehicle(
    db: Session,
    vehicle_id: int,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    reason: str = "vehicle",
) -> dict:
    q = db.query(Lesson).filter(Lesson.vehicle_id == vehicle_id, Lesson.status == "booked")
    if date_from:
        q = q.filter(Lesson.start_at >= datetime.combine(date_from, time.min))
    else:
        q = q.filter(Lesson.start_at >= datetime.combine(date.today(), time.min))
    if date_to:
        q = q.filter(Lesson.start_at <= datetime.combine(date_to, time.max))

    affected = q.order_by(Lesson.start_at.asc()).all()
    counts = defaultdict(int)
    for lesson in affected:
        outcome = _try_replan_lesson(db, lesson, reason=reason)
        counts[outcome] += 1
    return {"affected": len(affected), "outcomes": dict(counts)}


def replan_for_instructor(
    db: Session,
    instructor_id: int,
    date_from: date,
    date_to: date,
    reason: str = "instructor",
) -> dict:
    affected = (
        db.query(Lesson)
        .filter(
            Lesson.instructor_id == instructor_id,
            Lesson.status == "booked",
            Lesson.start_at >= datetime.combine(date_from, time.min),
            Lesson.start_at <= datetime.combine(date_to, time.max),
        )
        .order_by(Lesson.start_at.asc())
        .all()
    )
    counts = defaultdict(int)
    for lesson in affected:
        outcome = _try_replan_lesson(db, lesson, reason=reason)
        counts[outcome] += 1
    return {"affected": len(affected), "outcomes": dict(counts)}
