from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import require_roles
from app.modules.messaging import service
from app.modules.messaging.schemas import NotificationOut, SimulatorSendRequest

router = APIRouter()

@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(learner_id: int | None = None, db: Session = Depends(get_db)):
    return service.list_notifications(db, learner_id)

@router.get("/thread/{phone}", response_model=list[NotificationOut])
def get_thread(phone: str, db: Session = Depends(get_db)):
    return service.get_thread(db, phone)

@router.post("/simulator/send", response_model=list[NotificationOut])
def simulator_send(payload: SimulatorSendRequest, db: Session = Depends(get_db)):
    return service.simulator_send(db, payload.phone, payload.text)

@router.get("/alerts", response_model=list[NotificationOut])
def get_alerts(db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.get_alerts(db)

@router.patch("/alerts/{notif_id}/read", response_model=NotificationOut)
def mark_read(notif_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    notif = service.mark_alert_read(db, notif_id)
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    return notif

@router.get("/phones")
def list_phones(db: Session = Depends(get_db)):
    return service.list_simulator_phones(db)
