"""HTTP API endpoints for the vehiclecare module."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_roles

from . import service
from .schemas import FuelLogCreate, ServiceRecordCreate, VehicleDocumentCreate

router = APIRouter()


@router.get("/documents")
def list_documents(
    vehicle_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.list_documents(db, vehicle_id=vehicle_id)


@router.post("/documents")
def create_document(
    body: VehicleDocumentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.create_document(db, body)


@router.get("/due")
def get_due(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.get_due(db, days=days)


@router.get("/services")
def list_services(
    vehicle_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    q = db.query(service.ServiceRecord)
    if vehicle_id is not None:
        q = q.filter(service.ServiceRecord.vehicle_id == vehicle_id)
    return q.order_by(service.ServiceRecord.done_on.desc()).all()


@router.post("/services")
def create_service(
    body: ServiceRecordCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.create_service(db, body)


@router.get("/fuel")
def list_fuel_logs(
    vehicle_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner", "instructor")),
):
    q = db.query(service.FuelLog)
    if vehicle_id is not None:
        q = q.filter(service.FuelLog.vehicle_id == vehicle_id)
    return q.order_by(service.FuelLog.filled_at.desc()).all()


@router.post("/fuel")
def create_fuel_log(
    body: FuelLogCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner", "instructor")),
):
    return service.create_fuel_log(db, body)


@router.get("/vehicles/{vehicle_id}/summary")
def get_vehicle_summary(
    vehicle_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.get_vehicle_summary(db, vehicle_id)


@router.get("/costs")
def get_costs(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.get_costs(db, from_date=from_date, to_date=to_date)


@router.post("/run-checks")
def run_checks(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return service.run_expiry_checks(db)
