import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.modules.learners.models import Enquiry, Learner
from app.modules.messaging.models import Notification
from app.modules.messaging.templates import TEMPLATES, render

def notify(
    db: Session,
    *,
    learner_id: int | None = None,
    target: str = "learner",
    template_key: str,
    severity: str = "info",
    phone: str | None = None,
    user_id: int | None = None,
    **params,
) -> Notification:
    if template_key in TEMPLATES:
        body = render(template_key, **params)
    else:
        body = params.get("body", template_key)

    resolved_phone = phone
    if not resolved_phone and learner_id:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if learner:
            resolved_phone = learner.parent_phone if target == "parent" and learner.parent_phone else learner.phone

    notif = Notification(
        learner_id=learner_id,
        user_id=user_id,
        target=target,
        phone=resolved_phone,
        template_key=template_key,
        params_json=json.dumps(params, default=str),
        body=body,
        direction="out",
        severity=severity,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif

def list_notifications(db: Session, learner_id: int | None = None) -> list[Notification]:
    q = db.query(Notification)
    if learner_id is not None:
        q = q.filter(Notification.learner_id == learner_id)
    return q.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(200).all()

def get_thread(db: Session, phone: str) -> list[Notification]:
    return (
        db.query(Notification)
        .filter(Notification.phone == phone.strip())
        .order_by(Notification.created_at.asc(), Notification.id.asc())
        .all()
    )

def simulator_send(db: Session, phone: str, text: str) -> list[Notification]:
    clean_phone = phone.strip()
    clean_text = text.strip()
    learner = db.query(Learner).filter(Learner.phone == clean_phone).first()

    inbound = Notification(
        learner_id=learner.id if learner else None,
        target="staff",
        phone=clean_phone,
        template_key="inbound",
        params_json=json.dumps({"text": clean_text}),
        body=clean_text,
        direction="in",
        severity="info",
    )
    db.add(inbound)
    db.commit()
    db.refresh(inbound)

    results = [inbound]
    upper = clean_text.upper()

    if upper == "YES":
        enq = db.query(Enquiry).filter(Enquiry.phone == clean_phone).order_by(Enquiry.id.desc()).first()
        if enq and enq.status == "new":
            enq.status = "contacted"
            db.commit()
        reply = notify(
            db,
            learner_id=learner.id if learner else None,
            target="learner",
            phone=clean_phone,
            template_key="inbound_reply",
            body="Awesome! Our coordinator will confirm your trial slot shortly.",
        )
        results.append(reply)
    elif upper == "CANCEL":
        reply = notify(
            db,
            learner_id=learner.id if learner else None,
            target="learner",
            phone=clean_phone,
            template_key="inbound_reply",
            body="Got it. Please open the portal or call staff to cancel your upcoming lesson (free up to 3h before).",
        )
        results.append(reply)
    else:
        reply = notify(
            db,
            learner_id=learner.id if learner else None,
            target="learner",
            phone=clean_phone,
            template_key="inbound_reply",
            body="Thanks for your message! A FirstGear coordinator has been notified.",
        )
        results.append(reply)

    return results

def get_alerts(db: Session) -> list[Notification]:
    return (
        db.query(Notification)
        .filter(Notification.target.in_(["staff", "owner"]), Notification.direction == "out")
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(50)
        .all()
    )

def mark_alert_read(db: Session, notif_id: int) -> Notification | None:
    notif = db.query(Notification).filter(Notification.id == notif_id).first()
    if notif:
        notif.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notif)
    return notif

def list_simulator_phones(db: Session) -> list[dict]:
    learners = db.query(Learner).order_by(Learner.id).limit(30).all()
    seen = set()
    items = []
    for l in learners:
        if l.phone not in seen:
            seen.add(l.phone)
            items.append({"phone": l.phone, "name": l.name, "code": l.code, "learner_id": l.id})
    for e in db.query(Enquiry).order_by(Enquiry.id.desc()).limit(20).all():
        if e.phone not in seen:
            seen.add(e.phone)
            items.append({"phone": e.phone, "name": e.name, "code": "ENQ", "learner_id": e.learner_id})
    return items
