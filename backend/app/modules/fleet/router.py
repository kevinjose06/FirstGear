"""FastAPI router for the fleet module (prefix: /api/fleet)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_roles

from . import service
from .schemas import (
    BreakdownCreate,
    BreakdownOut,
    BreakdownStatOut,
    BreakdownUpdate,
    FineCreate,
    FineOut,
    FineUpdate,
    InstructorCreate,
    InstructorLeaveCreate,
    InstructorLeaveOut,
    InstructorOut,
    InstructorUpdate,
    VehicleCreate,
    VehicleDowntimeCreate,
    VehicleDowntimeOut,
    VehicleOut,
    VehicleUpdate,
)

router = APIRouter()


# --- Instructors ---

@router.get("/instructors", response_model=List[InstructorOut])
def get_instructors(
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    return service.list_instructors(db, active_only=active_only)


@router.post("/instructors", response_model=InstructorOut, status_code=201)
def create_instructor(
    payload: InstructorCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.create_instructor(db, payload)


@router.patch("/instructors/{instructor_id}", response_model=InstructorOut)
def update_instructor(
    instructor_id: int,
    payload: InstructorUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    inst = service.update_instructor(db, instructor_id, payload)
    if not inst:
        raise HTTPException(status_code=404, detail="Instructor not found")
    return inst


@router.post("/instructors/{instructor_id}/leave", response_model=InstructorLeaveOut, status_code=201)
def add_instructor_leave(
    instructor_id: int,
    payload: InstructorLeaveCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    leave = service.create_instructor_leave(db, instructor_id, payload)
    if not leave:
        raise HTTPException(status_code=404, detail="Instructor not found")
    return leave


# --- Vehicles ---

@router.get("/vehicles", response_model=List[VehicleOut])
def get_vehicles(
    kind: Optional[str] = Query(None),
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    return service.list_vehicles(db, kind=kind, active_only=active_only)


@router.post("/vehicles", response_model=VehicleOut, status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.create_vehicle(db, payload)


@router.patch("/vehicles/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    veh = service.update_vehicle(db, vehicle_id, payload)
    if not veh:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return veh


@router.post("/vehicles/{vehicle_id}/downtime", response_model=VehicleDowntimeOut, status_code=201)
def add_vehicle_downtime(
    vehicle_id: int,
    payload: VehicleDowntimeCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    dt = service.create_vehicle_downtime(db, vehicle_id, payload)
    if not dt:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return dt


# --- Breakdowns ---

@router.get("/breakdowns", response_model=List[BreakdownOut])
def get_breakdowns(
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return service.list_breakdowns(db, status=status)


@router.get("/breakdowns/stats", response_model=List[BreakdownStatOut])
def get_breakdown_stats(db: Session = Depends(get_db)):
    return service.get_breakdown_stats(db)


@router.post("/breakdowns", response_model=BreakdownOut, status_code=201)
def report_breakdown(
    payload: BreakdownCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("instructor", "staff", "owner")),
):
    user_id = getattr(user, "id", None) if not isinstance(user, dict) else user.get("id")
    bd = service.report_breakdown(db, payload, reported_by=user_id)
    if not bd:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return bd


@router.patch("/breakdowns/{breakdown_id}", response_model=BreakdownOut)
def update_breakdown(
    breakdown_id: int,
    payload: BreakdownUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    bd = service.update_breakdown(db, breakdown_id, payload)
    if not bd:
        raise HTTPException(status_code=404, detail="Breakdown not found")
    return bd


# --- Fines ---

@router.get("/fines", response_model=List[FineOut])
def get_fines(
    status: Optional[str] = Query(None),
    vehicle_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    return service.list_fines(db, status=status, vehicle_id=vehicle_id)


@router.post("/fines", response_model=FineOut, status_code=201)
def create_fine(
    payload: FineCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    fine = service.create_fine(db, payload)
    if not fine:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return fine


@router.post("/fines/{fine_id}/trace", response_model=FineOut)
def trace_fine(
    fine_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    fine = service.trace_fine(db, fine_id)
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    return fine


@router.patch("/fines/{fine_id}", response_model=FineOut)
def update_fine(
    fine_id: int,
    payload: FineUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    fine = service.update_fine(db, fine_id, payload)
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    return fine
