import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import require_roles
from app.modules.dashboard import service
from app.modules.dashboard.models import ShareSnapshot

router = APIRouter()

@router.get("/summary")
def summary(db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.get_owner_summary(db)

@router.get("/audit")
def audit_log(limit: int = 50, db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.get_audit_log(db, limit)

@router.post("/share")
def create_share(db: Session = Depends(get_db), _=Depends(require_roles("owner"))):
    snap = service.create_share_snapshot(db)
    return {"token": snap.token, "expires_at": snap.expires_at}

@router.get("/share/{token}")
def get_share(token: str, db: Session = Depends(get_db)):
    snap = db.query(ShareSnapshot).filter(ShareSnapshot.token == token).first()
    if not snap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found")
    return json.loads(snap.payload_json)
