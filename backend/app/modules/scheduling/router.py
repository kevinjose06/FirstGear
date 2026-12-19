"""FastAPI router for the scheduling module (prefix: /api/scheduling)."""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_roles

from . import service
from .schemas import (
    BalanceOut,
    BoardOut,
    FreeSlotOut,
    LessonCancel,
    LessonCreate,
    LessonMove,
    LessonOut,
    ReminderRunOut,
)

router = APIRouter()


def _user_attr(user, key, default=None):
    if user is None:
        return default
    if isinstance(user, dict):
        return user.get(key, default)
    return getattr(user, key, default)


@router.get("/slots", response_model=List[FreeSlotOut])
def get_slots(
    date_: date = Query(..., alias="date"),
    kind: str = Query("car"),
    learner_id: int = Query(...),
    pickup: bool = Query(False),
    instructor_gender: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return service.find_free_slots(
        db,
        learner_id=learner_id,
        target_date=date_,
        kind=kind,
        pickup=pickup,
        instructor_gender=instructor_gender,
    )


@router.post("/lessons", response_model=LessonOut, status_code=201)
def create_lesson(
    payload: LessonCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("learner", "staff", "owner")),
):
    try:
        return service.book_lesson(
            db,
            learner_id=payload.learner_id,
            enrollment_id=payload.enrollment_id,
            instructor_id=payload.instructor_id,
            vehicle_id=payload.vehicle_id,
            kind=payload.kind,
            start_at=payload.start_at,
            pickup=payload.pickup,
            pickup_address=payload.pickup_address,
            created_by=_user_attr(user, "id"),
        )
    except service.SlotConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/lessons/{lesson_id}/move", response_model=LessonOut)
def move_lesson(
    lesson_id: int,
    payload: LessonMove,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("learner", "staff", "owner")),
):
    try:
        return service.move_lesson(
            db,
            lesson_id,
            new_start_at=payload.new_start_at,
            new_instructor_id=payload.new_instructor_id,
            new_vehicle_id=payload.new_vehicle_id,
            reason=payload.reason or "learner_request",
        )
    except service.SlotConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except service.SchedulingError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/lessons/{lesson_id}/cancel", response_model=LessonOut)
def cancel_lesson(
    lesson_id: int,
    payload: LessonCancel,
    db: Session = Depends(get_db),
    user=Depends(require_roles("learner", "staff", "owner")),
):
    role = _user_attr(user, "role")
    allow_waive = role in ("staff", "owner")
    try:
        return service.cancel_lesson(
            db,
            lesson_id,
            waive_late=payload.waive_late,
            reason=payload.reason,
            allow_waive=allow_waive,
        )
    except service.SchedulingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/lessons/{lesson_id}/complete", response_model=LessonOut)
def complete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("instructor", "staff", "owner")),
):
    try:
        return service.complete_lesson(db, lesson_id)
    except service.SchedulingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/lessons/{lesson_id}/no-show", response_model=LessonOut)
def no_show_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("instructor", "staff", "owner")),
):
    try:
        return service.mark_no_show(db, lesson_id)
    except service.SchedulingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/lessons", response_model=List[LessonOut])
def get_lessons(
    learner_id: Optional[int] = Query(None),
    instructor_id: Optional[int] = Query(None),
    date_: Optional[date] = Query(None, alias="date"),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return service.list_lessons(
        db,
        learner_id=learner_id,
        instructor_id=instructor_id,
        target_date=date_,
        status=status,
    )


@router.get("/board", response_model=BoardOut)
def get_board(
    date_: date = Query(..., alias="date"),
    db: Session = Depends(get_db),
):
    return service.get_board(db, date_)


@router.get("/instructor/today", response_model=List[LessonOut])
def instructor_today(
    instructor_id: Optional[int] = Query(None),
    date_: Optional[date] = Query(None, alias="date"),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    target_date = date_ or date.today()
    inst_id = instructor_id or _user_attr(user, "instructor_id")
    if not inst_id:
        role = _user_attr(user, "role")
        if role in ("staff", "owner"):
            return service.list_lessons(db, target_date=target_date)
        return []
    return service.list_lessons(db, instructor_id=inst_id, target_date=target_date)


@router.get("/balance/{enrollment_id}", response_model=BalanceOut)
def get_balance(enrollment_id: int, db: Session = Depends(get_db)):
    bal = service.get_balance(db, enrollment_id)
    if not bal:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return bal


@router.post("/run-reminders", response_model=ReminderRunOut)
def trigger_reminders(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.run_reminders(db)
