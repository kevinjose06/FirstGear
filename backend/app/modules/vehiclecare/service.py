"""Service layer for vehicle documents, services, fuel logs, and cost summaries."""

from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.events import publish

from . import logic
from .config import DEFAULT_DUE_DAYS
from .models import FuelLog, ServiceRecord, VehicleDocument
from .schemas import FuelLogCreate, ServiceRecordCreate, VehicleDocumentCreate


def _vehicles_map(db: Session) -> dict[int, dict]:
    try:
        rows = db.execute(
            text("SELECT id, label, reg_no, kind, model, status, odometer FROM vehicles")
        ).all()
        return {
            int(r[0]): {
                "id": int(r[0]),
                "label": r[1],
                "reg_no": r[2],
                "kind": r[3],
                "model": r[4],
                "status": r[5],
                "odometer": int(r[6] or 0),
            }
            for r in rows
        }
    except Exception:
        return {}


def _breakdown_counts(db: Session) -> dict[int, int]:
    try:
        rows = db.execute(
            text("SELECT vehicle_id, COUNT(*) FROM breakdowns GROUP BY vehicle_id")
        ).all()
        return {int(r[0]): int(r[1]) for r in rows}
    except Exception:
        return {}


def list_documents(db: Session, vehicle_id: int | None = None) -> list[dict]:
    q = db.query(VehicleDocument)
    if vehicle_id is not None:
        q = q.filter(VehicleDocument.vehicle_id == vehicle_id)
    docs = q.order_by(VehicleDocument.expires_on.asc()).all()
    vmap = _vehicles_map(db)
    today = date.today()
    out = []
    for d in docs:
        days = logic.days_until_expiry(d.expires_on, today)
        v = vmap.get(d.vehicle_id, {})
        out.append(
            {
                "id": d.id,
                "vehicle_id": d.vehicle_id,
                "vehicle_label": v.get("label", f"Vehicle #{d.vehicle_id}"),
                "kind": d.kind,
                "number": d.number,
                "issued_on": d.issued_on,
                "expires_on": d.expires_on,
                "cost": d.cost,
                "file_path": d.file_path,
                "days_left": days,
                "alert_level": logic.doc_alert_level(days),
            }
        )
    return out


def create_document(db: Session, body: VehicleDocumentCreate) -> VehicleDocument:
    doc = VehicleDocument(
        vehicle_id=body.vehicle_id,
        kind=body.kind,
        number=body.number,
        issued_on=body.issued_on,
        expires_on=body.expires_on,
        cost=body.cost,
        file_path=body.file_path,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def create_service(db: Session, body: ServiceRecordCreate) -> ServiceRecord:
    rec = ServiceRecord(
        vehicle_id=body.vehicle_id,
        kind=body.kind,
        done_on=body.done_on or date.today(),
        odometer=body.odometer,
        cost=body.cost,
        next_due_on=body.next_due_on,
        next_due_odometer=body.next_due_odometer,
        notes=body.notes,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def create_fuel_log(db: Session, body: FuelLogCreate) -> FuelLog:
    log = FuelLog(
        vehicle_id=body.vehicle_id,
        litres=body.litres,
        amount=body.amount,
        odometer=body.odometer,
        filled_at=body.filled_at or datetime.utcnow(),
        filled_by_instructor_id=body.filled_by_instructor_id,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_due(db: Session, days: int = DEFAULT_DUE_DAYS) -> dict:
    docs = [d for d in list_documents(db) if d["days_left"] <= days]
    vmap = _vehicles_map(db)
    today = date.today()

    latest_service_by_vehicle: dict[int, ServiceRecord] = {}
    for rec in db.query(ServiceRecord).order_by(ServiceRecord.done_on.desc(), ServiceRecord.id.desc()).all():
        latest_service_by_vehicle.setdefault(rec.vehicle_id, rec)

    services_due = []
    for vid, rec in latest_service_by_vehicle.items():
        v = vmap.get(vid, {})
        odom = int(v.get("odometer", 0))
        if logic.is_service_due(today, odom, rec.next_due_on, rec.next_due_odometer, days_ahead=days):
            services_due.append(
                {
                    "vehicle_id": vid,
                    "vehicle_label": v.get("label", f"Vehicle #{vid}"),
                    "kind": rec.kind,
                    "next_due_on": rec.next_due_on,
                    "next_due_odometer": rec.next_due_odometer,
                    "current_odometer": odom,
                }
            )

    return {"documents": docs, "services": services_due}


def get_vehicle_summary(db: Session, vehicle_id: int) -> dict:
    vmap = _vehicles_map(db)
    bmap = _breakdown_counts(db)
    docs = list_documents(db, vehicle_id=vehicle_id)
    services = (
        db.query(ServiceRecord)
        .filter(ServiceRecord.vehicle_id == vehicle_id)
        .order_by(ServiceRecord.done_on.desc(), ServiceRecord.id.desc())
        .all()
    )
    fuel_logs = (
        db.query(FuelLog)
        .filter(FuelLog.vehicle_id == vehicle_id)
        .order_by(FuelLog.filled_at.desc(), FuelLog.id.desc())
        .all()
    )
    costs = logic.summarize_vehicle_costs(
        services=[{"cost": s.cost} for s in services],
        fuel_logs=[{"amount": f.amount} for f in fuel_logs],
        documents=[{"cost": d["cost"]} for d in docs],
    )
    vehicle = vmap.get(vehicle_id, {"id": vehicle_id, "label": f"Vehicle #{vehicle_id}"})
    return {
        "vehicle": vehicle,
        "breakdowns_count": bmap.get(vehicle_id, 0),
        "costs": costs,
        "documents": docs,
        "services": services,
        "fuel_logs": fuel_logs,
    }


def get_costs(db: Session, from_date: date | None = None, to_date: date | None = None) -> list[dict]:
    vmap = _vehicles_map(db)
    bmap = _breakdown_counts(db)

    sq = db.query(ServiceRecord)
    fq = db.query(FuelLog)
    dq = db.query(VehicleDocument)

    if from_date:
        sq = sq.filter(ServiceRecord.done_on >= from_date)
        fq = fq.filter(FuelLog.filled_at >= datetime.combine(from_date, datetime.min.time()))
        dq = dq.filter(VehicleDocument.issued_on >= from_date)
    if to_date:
        sq = sq.filter(ServiceRecord.done_on <= to_date)
        fq = fq.filter(FuelLog.filled_at <= datetime.combine(to_date, datetime.max.time()))
        dq = dq.filter(VehicleDocument.issued_on <= to_date)

    services_by_v: dict[int, list[dict]] = {}
    for s in sq.all():
        services_by_v.setdefault(s.vehicle_id, []).append({"cost": s.cost})

    fuel_by_v: dict[int, list[dict]] = {}
    for f in fq.all():
        fuel_by_v.setdefault(f.vehicle_id, []).append({"amount": f.amount})

    docs_by_v: dict[int, list[dict]] = {}
    for d in dq.all():
        docs_by_v.setdefault(d.vehicle_id, []).append({"cost": d.cost})

    all_vids = sorted(set(vmap.keys()) | set(services_by_v.keys()) | set(fuel_by_v.keys()) | set(docs_by_v.keys()))
    out = []
    for vid in all_vids:
        v = vmap.get(vid, {"id": vid, "label": f"Vehicle #{vid}", "kind": "car"})
        costs = logic.summarize_vehicle_costs(
            services_by_v.get(vid, []),
            fuel_by_v.get(vid, []),
            docs_by_v.get(vid, []),
        )
        out.append(
            {
                "vehicle_id": vid,
                "label": v.get("label"),
                "kind": v.get("kind"),
                "breakdowns_count": bmap.get(vid, 0),
                **costs,
            }
        )
    return out


def run_expiry_checks(db: Session) -> dict[str, int]:
    due = get_due(db, days=30)
    doc_alerts = 0
    service_alerts = 0
    for d in due["documents"]:
        doc_alerts += 1
        publish(
            "vehicle.document_expiring",
            vehicle_id=d["vehicle_id"],
            doc_id=d["id"],
            days_left=d["days_left"],
        )
    for s in due["services"]:
        service_alerts += 1
        publish("vehicle.service_due", vehicle_id=s["vehicle_id"], kind=s["kind"])
    return {"doc_alerts": doc_alerts, "service_alerts": service_alerts}
