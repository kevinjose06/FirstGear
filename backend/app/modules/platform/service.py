import json
import re
from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.modules.platform.models import (
    AuditLog,
    CustomFieldDef,
    CustomFieldValue,
    ErrorLog,
    SlotWaitlist,
    SystemSetting,
)
from app.modules.platform.schemas import CustomFieldDefCreate, WaitlistCreate

PRIORITY_SCORES = {"normal": 10, "high": 50, "rto_urgent": 100}

def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    actor=None,
    before: dict | None = None,
    after: dict | None = None,
    reason: str | None = None,
) -> AuditLog:
    row = AuditLog(
        actor_user_id=getattr(actor, "id", None) if actor else None,
        actor_name=getattr(actor, "name", "System") if actor else "System",
        actor_role=getattr(actor, "role", "system") if actor else "system",
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_json=json.dumps(before, default=str) if before is not None else None,
        after_json=json.dumps(after, default=str) if after is not None else None,
        reason=reason,
    )
    db.add(row)
    db.flush()
    return row

def record_error(
    db: Session,
    *,
    path: str,
    method: str,
    status_code: int,
    error_type: str,
    message: str,
    user_id: int | None = None,
) -> ErrorLog:
    err = ErrorLog(
        path=path,
        method=method,
        status_code=status_code,
        error_type=error_type,
        message=message[:2000],
        user_id=user_id,
    )
    db.add(err)
    db.commit()
    db.refresh(err)
    return err

def list_audit_logs(
    db: Session,
    entity_type: str | None = None,
    action: str | None = None,
    limit: int = 100,
) -> list[AuditLog]:
    q = db.query(AuditLog)
    if entity_type:
        q = q.filter(AuditLog.entity_type == entity_type)
    if action:
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    return q.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()

def list_custom_fields(db: Session, entity_type: str | None = None) -> list[CustomFieldDef]:
    q = db.query(CustomFieldDef).filter(CustomFieldDef.active == True)
    if entity_type:
        q = q.filter(CustomFieldDef.entity_type == entity_type)
    return q.order_by(CustomFieldDef.entity_type, CustomFieldDef.id).all()

def create_custom_field(db: Session, data: CustomFieldDefCreate, actor=None) -> CustomFieldDef:
    clean_key = re.sub(r"[^a-z0-9_]+", "_", data.field_key.strip().lower()).strip("_")
    if not clean_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid field_key")
    existing = (
        db.query(CustomFieldDef)
        .filter(CustomFieldDef.entity_type == data.entity_type, CustomFieldDef.field_key == clean_key)
        .first()
    )
    if existing:
        existing.label = data.label
        existing.field_type = data.field_type
        existing.options_json = json.dumps(data.options)
        existing.required = data.required
        existing.active = True
        log_audit(db, action="custom_field.updated", entity_type="custom_field", entity_id=existing.id, actor=actor, after={"field_key": clean_key, "entity_type": data.entity_type})
        db.commit()
        db.refresh(existing)
        return existing

    field = CustomFieldDef(
        entity_type=data.entity_type,
        field_key=clean_key,
        label=data.label,
        field_type=data.field_type,
        options_json=json.dumps(data.options),
        required=data.required,
    )
    db.add(field)
    db.flush()
    log_audit(db, action="custom_field.created", entity_type="custom_field", entity_id=field.id, actor=actor, after={"field_key": clean_key, "entity_type": data.entity_type})
    db.commit()
    db.refresh(field)
    return field

def delete_custom_field(db: Session, field_id: int, actor=None):
    field = db.query(CustomFieldDef).filter(CustomFieldDef.id == field_id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Custom field not found")
    field.active = False
    log_audit(db, action="custom_field.disabled", entity_type="custom_field", entity_id=field.id, actor=actor)
    db.commit()

def get_custom_values(db: Session, entity_type: str, entity_id: int) -> dict[str, str]:
    rows = (
        db.query(CustomFieldValue)
        .filter(CustomFieldValue.entity_type == entity_type, CustomFieldValue.entity_id == entity_id)
        .all()
    )
    return {r.field_key: r.value for r in rows}

def upsert_custom_values(db: Session, entity_type: str, entity_id: int, values: dict[str, str], actor=None) -> dict[str, str]:
    before = get_custom_values(db, entity_type, entity_id)
    for k, v in values.items():
        row = (
            db.query(CustomFieldValue)
            .filter(
                CustomFieldValue.entity_type == entity_type,
                CustomFieldValue.entity_id == entity_id,
                CustomFieldValue.field_key == k,
            )
            .first()
        )
        if row:
            row.value = str(v)
            row.updated_at = datetime.now(timezone.utc)
        else:
            db.add(CustomFieldValue(entity_type=entity_type, entity_id=entity_id, field_key=k, value=str(v)))
    log_audit(db, action="custom_attributes.updated", entity_type=entity_type, entity_id=entity_id, actor=actor, before=before, after=values)
    db.commit()
    return get_custom_values(db, entity_type, entity_id)

def join_waitlist(db: Session, data: WaitlistCreate, actor=None) -> SlotWaitlist:
    score = PRIORITY_SCORES.get(data.priority_label, 10)
    entry = SlotWaitlist(
        learner_id=data.learner_id,
        enrollment_id=data.enrollment_id,
        preferred_date=data.preferred_date,
        preferred_slot=data.preferred_slot,
        vehicle_kind=data.vehicle_kind,
        instructor_gender=data.instructor_gender,
        pickup_required=data.pickup_required,
        priority_label=data.priority_label,
        priority_score=score,
        notes=data.notes,
    )
    db.add(entry)
    db.flush()
    log_audit(db, action="waitlist.joined", entity_type="waitlist", entity_id=entry.id, actor=actor, after={"learner_id": data.learner_id, "priority": data.priority_label})
    db.commit()
    db.refresh(entry)
    return entry

def list_waitlist(db: Session, status_filter: str | None = None) -> list[SlotWaitlist]:
    q = db.query(SlotWaitlist)
    if status_filter:
        q = q.filter(SlotWaitlist.status == status_filter)
    return q.order_by(SlotWaitlist.priority_score.desc(), SlotWaitlist.created_at.asc()).all()

def update_waitlist_status(db: Session, entry_id: int, new_status: str, actor=None) -> SlotWaitlist:
    entry = db.query(SlotWaitlist).filter(SlotWaitlist.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waitlist entry not found")
    old = entry.status
    entry.status = new_status
    log_audit(db, action="waitlist.status_changed", entity_type="waitlist", entity_id=entry.id, actor=actor, before={"status": old}, after={"status": new_status})
    db.commit()
    db.refresh(entry)
    return entry

def list_settings(db: Session) -> list[SystemSetting]:
    return db.query(SystemSetting).order_by(SystemSetting.key).all()

def upsert_setting(db: Session, key: str, value: str, description: str | None = None, actor=None) -> SystemSetting:
    s = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    old_val = s.value if s else None
    if s:
        s.value = value
        if description is not None:
            s.description = description
        s.updated_at = datetime.now(timezone.utc)
    else:
        s = SystemSetting(key=key, value=value, description=description)
        db.add(s)
    log_audit(db, action="setting.updated", entity_type="setting", actor=actor, before={"key": key, "value": old_val}, after={"key": key, "value": value})
    db.commit()
    db.refresh(s)
    return s

def list_errors(db: Session, unresolved_only: bool = False) -> list[ErrorLog]:
    q = db.query(ErrorLog)
    if unresolved_only:
        q = q.filter(ErrorLog.resolved == False)
    return q.order_by(ErrorLog.created_at.desc(), ErrorLog.id.desc()).limit(100).all()

def resolve_error(db: Session, error_id: int, actor=None) -> ErrorLog:
    err = db.query(ErrorLog).filter(ErrorLog.id == error_id).first()
    if not err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Error log not found")
    err.resolved = True
    log_audit(db, action="error.resolved", entity_type="error_log", entity_id=err.id, actor=actor)
    db.commit()
    db.refresh(err)
    return err
