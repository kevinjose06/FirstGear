from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import get_current_user, require_roles
from app.modules.platform import service
from app.modules.platform.schemas import (
    AuditLogOut,
    CustomFieldDefCreate,
    CustomFieldDefOut,
    CustomFieldValuesUpsert,
    ErrorLogOut,
    SettingOut,
    SettingUpdate,
    WaitlistCreate,
    WaitlistOut,
)

router = APIRouter()

@router.get("/audit", response_model=list[AuditLogOut])
def list_audit(
    entity_type: str | None = None,
    action: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    _=Depends(require_roles("staff", "owner")),
):
    return service.list_audit_logs(db, entity_type=entity_type, action=action, limit=limit)

@router.get("/custom-fields", response_model=list[CustomFieldDefOut])
def list_custom_fields(entity_type: str | None = None, db: Session = Depends(get_db), _=Depends(get_current_user)):
    return service.list_custom_fields(db, entity_type)

@router.post("/custom-fields", response_model=CustomFieldDefOut)
def create_custom_field(payload: CustomFieldDefCreate, db: Session = Depends(get_db), user=Depends(require_roles("owner", "staff"))):
    return service.create_custom_field(db, payload, actor=user)

@router.delete("/custom-fields/{field_id}")
def delete_custom_field(field_id: int, db: Session = Depends(get_db), user=Depends(require_roles("owner", "staff"))):
    service.delete_custom_field(db, field_id, actor=user)
    return {"ok": True}

@router.get("/custom-values/{entity_type}/{entity_id}")
def get_custom_values(entity_type: str, entity_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    return service.get_custom_values(db, entity_type, entity_id)

@router.put("/custom-values/{entity_type}/{entity_id}")
def put_custom_values(
    entity_type: str,
    entity_id: int,
    payload: CustomFieldValuesUpsert,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return service.upsert_custom_values(db, entity_type, entity_id, payload.values, actor=user)

@router.get("/waitlist", response_model=list[WaitlistOut])
def list_waitlist(status: str | None = None, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner"))):
    return service.list_waitlist(db, status)

@router.post("/waitlist", response_model=WaitlistOut)
def join_waitlist(payload: WaitlistCreate, db: Session = Depends(get_db), user=Depends(require_roles("staff", "owner", "learner"))):
    return service.join_waitlist(db, payload, actor=user)

@router.patch("/waitlist/{entry_id}/status", response_model=WaitlistOut)
def update_waitlist_status(entry_id: int, status: str, db: Session = Depends(get_db), user=Depends(require_roles("staff", "owner"))):
    return service.update_waitlist_status(db, entry_id, status, actor=user)

@router.get("/settings", response_model=list[SettingOut])
def list_settings(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return service.list_settings(db)

@router.put("/settings/{key}", response_model=SettingOut)
def update_setting(key: str, payload: SettingUpdate, db: Session = Depends(get_db), user=Depends(require_roles("owner", "staff"))):
    return service.upsert_setting(db, key, payload.value, payload.description, actor=user)

@router.get("/errors", response_model=list[ErrorLogOut])
def list_errors(unresolved_only: bool = False, db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.list_errors(db, unresolved_only)

@router.patch("/errors/{error_id}/resolve", response_model=ErrorLogOut)
def resolve_error(error_id: int, db: Session = Depends(get_db), user=Depends(require_roles("owner", "staff"))):
    return service.resolve_error(db, error_id, actor=user)
