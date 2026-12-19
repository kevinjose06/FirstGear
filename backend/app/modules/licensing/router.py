"""HTTP API endpoints for the licensing module."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_roles

from . import service
from .schemas import BookTestRequest, LicenceCasePatch, LicenceFeeCreate, TestResultRequest

router = APIRouter()


@router.get("/cases")
def list_cases(
    stage: str | None = None,
    expiring_in: int | None = None,
    learner_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner", "learner", "parent")),
):
    return service.list_cases(db, stage=stage, expiring_in=expiring_in, learner_id=learner_id)


@router.get("/board")
def get_board(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.get_board(db)


@router.get("/alerts")
def get_alerts(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.get_alerts(db)


@router.get("/cases/{case_id}")
def get_case(
    case_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner", "learner", "parent")),
):
    return service.get_case_detail(db, case_id)


@router.patch("/cases/{case_id}")
def patch_case(
    case_id: int,
    body: LicenceCasePatch,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.update_case(db, case_id, body)


@router.post("/cases/{case_id}/book-test")
def book_test(
    case_id: int,
    body: BookTestRequest,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.book_test(db, case_id, body)


@router.post("/cases/{case_id}/result")
def record_result(
    case_id: int,
    body: TestResultRequest,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.record_result(db, case_id, body)


@router.post("/cases/{case_id}/fees")
def record_fee(
    case_id: int,
    body: LicenceFeeCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.record_fee(db, case_id, body)


@router.post("/run-checks")
def run_checks(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.run_daily_checks(db)
