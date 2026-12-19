"""Fleet business logic: instructors, vehicles, downtime, breakdowns, and fine tracing."""

from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy import case, func, text
from sqlalchemy.orm import Session

from app.core.events import publish

from .logic import find_lesson_for_offence
from .models import Breakdown, Fine, Instructor, InstructorLeave, Vehicle, VehicleDowntime
from .schemas import (
    BreakdownCreate,
    BreakdownUpdate,
    FineCreate,
    FineUpdate,
    InstructorCreate,
    InstructorLeaveCreate,
    InstructorUpdate,
    VehicleCreate,
    VehicleDowntimeCreate,
    VehicleUpdate,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# --- Instructors ---

def list_instructors(db: Session, active_only: bool = False) -> List[Instructor]:
    q = db.query(Instructor)
    if active_only:
        q = q.filter(Instructor.active.is_(True))
    return q.order_by(Instructor.id.asc()).all()


def create_instructor(db: Session, data: InstructorCreate) -> Instructor:
    inst = Instructor(**data.model_dump())
    db.add(inst)
    db.commit()
    db.refresh(inst)
    return inst


def update_instructor(db: Session, instructor_id: int, data: InstructorUpdate) -> Optional[Instructor]:
    inst = db.query(Instructor).filter(Instructor.id == instructor_id).first()
    if not inst:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(inst, k, v)
    db.commit()
    db.refresh(inst)
    return inst


def create_instructor_leave(
    db: Session, instructor_id: int, data: InstructorLeaveCreate
) -> Optional[InstructorLeave]:
    inst = db.query(Instructor).filter(Instructor.id == instructor_id).first()
    if not inst:
        return None
    leave = InstructorLeave(
        instructor_id=instructor_id,
        date_from=data.date_from,
        date_to=data.date_to,
        reason=data.reason,
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)

    publish(
        "instructor.unavailable",
        instructor_id=instructor_id,
        date_from=data.date_from.isoformat(),
        date_to=data.date_to.isoformat(),
        reason=data.reason or "leave",
    )
    return leave


# --- Vehicles ---

def list_vehicles(db: Session, kind: Optional[str] = None, active_only: bool = False) -> List[Vehicle]:
    q = db.query(Vehicle)
    if kind:
        q = q.filter(Vehicle.kind == kind)
    if active_only:
        q = q.filter(Vehicle.active.is_(True))
    vehicles = q.order_by(Vehicle.id.asc()).all()
    today = date.today()
    downtime_ids = {
        r.vehicle_id
        for r in db.query(VehicleDowntime)
        .filter(VehicleDowntime.date_from <= today, VehicleDowntime.date_to >= today)
        .all()
    }
    for v in vehicles:
        if v.id in downtime_ids and v.status == "available":
            v.status = "garage"
    return vehicles


def create_vehicle(db: Session, data: VehicleCreate) -> Vehicle:
    veh = Vehicle(**data.model_dump())
    db.add(veh)
    db.commit()
    db.refresh(veh)
    return veh


def update_vehicle(db: Session, vehicle_id: int, data: VehicleUpdate) -> Optional[Vehicle]:
    veh = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not veh:
        return None
    updates = data.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(veh, k, v)
    if updates.get("status") == "available":
        db.query(VehicleDowntime).filter(VehicleDowntime.vehicle_id == vehicle_id).delete()
    db.commit()
    db.refresh(veh)
    return veh


def create_vehicle_downtime(
    db: Session, vehicle_id: int, data: VehicleDowntimeCreate
) -> Optional[VehicleDowntime]:
    veh = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not veh:
        return None
    dt = VehicleDowntime(
        vehicle_id=vehicle_id,
        date_from=data.date_from,
        date_to=data.date_to,
        reason=data.reason,
    )
    db.add(dt)
    today = date.today()
    if data.date_from <= today <= data.date_to and veh.status == "available":
        veh.status = "garage"
    db.commit()
    db.refresh(dt)

    publish(
        "vehicle.downtime",
        vehicle_id=vehicle_id,
        date_from=data.date_from.isoformat(),
        date_to=data.date_to.isoformat(),
        reason=data.reason,
    )
    return dt


# --- Breakdowns ---

def list_breakdowns(db: Session, status: Optional[str] = None) -> List[Breakdown]:
    q = db.query(Breakdown)
    if status:
        q = q.filter(Breakdown.status == status)
    return q.order_by(Breakdown.reported_at.desc()).all()


def report_breakdown(
    db: Session, data: BreakdownCreate, reported_by: Optional[int] = None
) -> Optional[Breakdown]:
    veh = db.query(Vehicle).filter(Vehicle.id == data.vehicle_id).first()
    if not veh:
        return None
    bd = Breakdown(
        vehicle_id=data.vehicle_id,
        reported_by=reported_by,
        reported_at=data.reported_at or _utcnow(),
        description=data.description,
        status="open",
    )
    veh.status = "breakdown"
    db.add(bd)
    db.commit()
    db.refresh(bd)

    publish(
        "vehicle.breakdown",
        vehicle_id=data.vehicle_id,
        breakdown_id=bd.id,
        issue=data.description,
    )
    return bd


def update_breakdown(
    db: Session, breakdown_id: int, data: BreakdownUpdate
) -> Optional[Breakdown]:
    bd = db.query(Breakdown).filter(Breakdown.id == breakdown_id).first()
    if not bd:
        return None
    updates = data.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(bd, k, v)
    if updates.get("status") == "resolved":
        bd.resolved_at = _utcnow()
        other_open = (
            db.query(Breakdown)
            .filter(
                Breakdown.vehicle_id == bd.vehicle_id,
                Breakdown.id != bd.id,
                Breakdown.status == "open",
            )
            .count()
        )
        if other_open == 0:
            veh = db.query(Vehicle).filter(Vehicle.id == bd.vehicle_id).first()
            if veh and veh.status == "breakdown":
                veh.status = "available"
    db.commit()
    db.refresh(bd)
    return bd


def get_breakdown_stats(db: Session) -> List[dict]:
    rows = (
        db.query(
            Vehicle.id,
            Vehicle.label,
            Vehicle.kind,
            func.coalesce(func.sum(case((Breakdown.status == "open", 1), else_=0)), 0).label("open_count"),
            func.count(Breakdown.id).label("total_count"),
        )
        .outerjoin(Breakdown, Breakdown.vehicle_id == Vehicle.id)
        .group_by(Vehicle.id, Vehicle.label, Vehicle.kind)
        .order_by(func.count(Breakdown.id).desc(), Vehicle.id.asc())
        .all()
    )
    return [
        {
            "vehicle_id": r.id,
            "label": r.label,
            "kind": r.kind,
            "open_count": int(r.open_count),
            "total_count": int(r.total_count),
        }
        for r in rows
    ]


# --- Fines ---

def list_fines(db: Session, status: Optional[str] = None, vehicle_id: Optional[int] = None) -> List[Fine]:
    q = db.query(Fine)
    if status:
        q = q.filter(Fine.status == status)
    if vehicle_id:
        q = q.filter(Fine.vehicle_id == vehicle_id)
    return q.order_by(Fine.offence_at.desc()).all()


def create_fine(db: Session, data: FineCreate) -> Optional[Fine]:
    veh = db.query(Vehicle).filter(Vehicle.id == data.vehicle_id).first()
    if not veh:
        return None
    fine = Fine(**data.model_dump())
    db.add(fine)
    db.commit()
    db.refresh(fine)
    return fine


def update_fine(db: Session, fine_id: int, data: FineUpdate) -> Optional[Fine]:
    fine = db.query(Fine).filter(Fine.id == fine_id).first()
    if not fine:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(fine, k, v)
    db.commit()
    db.refresh(fine)
    return fine


def trace_fine(db: Session, fine_id: int) -> Optional[Fine]:
    """Read-only SELECT on `lessons` to trace a fine to the instructor and learner."""
    fine = db.query(Fine).filter(Fine.id == fine_id).first()
    if not fine:
        return None

    offence_at = fine.offence_at
    if isinstance(offence_at, datetime) and offence_at.tzinfo is not None:
        offence_at = offence_at.replace(tzinfo=None)

    rows = db.execute(
        text(
            """
            SELECT id, instructor_id, learner_id, block_start_at, end_at, status
            FROM lessons
            WHERE vehicle_id = :vid
            """
        ),
        {"vid": fine.vehicle_id},
    ).mappings().all()

    def _parse_dt(val):
        if isinstance(val, datetime):
            return val.replace(tzinfo=None)
        return datetime.fromisoformat(str(val)).replace(tzinfo=None)

    candidates = [
        {
            "id": r["id"],
            "instructor_id": r["instructor_id"],
            "learner_id": r["learner_id"],
            "block_start_at": _parse_dt(r["block_start_at"]),
            "end_at": _parse_dt(r["end_at"]),
            "status": r["status"],
        }
        for r in rows
    ]

    match = find_lesson_for_offence(candidates, offence_at)
    if match:
        fine.traced_instructor_id = match["instructor_id"]
        fine.traced_learner_id = match["learner_id"]
        fine.traced_lesson_id = match["id"]
        fine.trace_note = f"Matched lesson #{match['id']} ({match['status']})"
        db.commit()
        db.refresh(fine)

        publish(
            "fine.traced",
            fine_id=fine.id,
            instructor_id=match["instructor_id"],
            learner_id=match["learner_id"],
            challan_no=fine.challan_no,
            vehicle_id=fine.vehicle_id,
        )
    else:
        fine.traced_instructor_id = None
        fine.traced_learner_id = None
        fine.traced_lesson_id = None
        fine.trace_note = "no lesson found: unscheduled use"
        db.commit()
        db.refresh(fine)

    return fine
