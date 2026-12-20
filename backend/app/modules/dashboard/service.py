import json
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.modules.dashboard.models import ShareSnapshot

def _scalar(db: Session, sql: str, default=0):
    try:
        val = db.execute(text(sql)).scalar()
        return val if val is not None else default
    except Exception:
        return default

def _rows(db: Session, sql: str) -> list[dict]:
    try:
        return [dict(r) for r in db.execute(text(sql)).mappings().all()]
    except Exception:
        return []

def get_owner_summary(db: Session) -> dict:
    total_billed = _scalar(db, "SELECT COALESCE(SUM(total), 0) FROM invoices")
    total_collected = _scalar(db, "SELECT COALESCE(SUM(paid_amount), 0) FROM invoices")
    total_dues = max(0, total_billed - total_collected)

    enq_total = _scalar(db, "SELECT COUNT(*) FROM enquiries")
    enq_converted = _scalar(db, "SELECT COUNT(*) FROM enquiries WHERE status = 'converted'")
    conversion_pct = round((enq_converted / enq_total) * 100, 1) if enq_total else 0.0

    attempts_total = _scalar(db, "SELECT COUNT(*) FROM test_attempts WHERE attempt_no = 1")
    attempts_pass = _scalar(db, "SELECT COUNT(*) FROM test_attempts WHERE attempt_no = 1 AND result = 'pass'")
    first_pass_pct = round((attempts_pass / attempts_total) * 100, 1) if attempts_total else 0.0

    income_per_course = _rows(
        db,
        """
        SELECT c.code, c.name, COUNT(e.id) AS enrollments, COALESCE(SUM(i.total), 0) AS revenue
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN invoices i ON i.enrollment_id = e.id
        GROUP BY c.id, c.code, c.name
        ORDER BY revenue DESC
        """,
    )

    cost_per_car = _rows(
        db,
        """
        SELECT v.id, v.label, v.kind,
               COALESCE((SELECT SUM(f.amount) FROM fuel_logs f WHERE f.vehicle_id = v.id), 0) AS fuel_cost,
               COALESCE((SELECT SUM(s.cost) FROM service_records s WHERE s.vehicle_id = v.id), 0) AS service_cost
        FROM vehicles v
        ORDER BY v.id
        """,
    )

    return {
        "kpis": {
            "total_billed": total_billed,
            "total_collected": total_collected,
            "total_dues": total_dues,
            "enquiry_conversion_pct": conversion_pct,
            "first_attempt_pass_pct": first_pass_pct,
            "active_learners": _scalar(db, "SELECT COUNT(*) FROM learners WHERE status IN ('enrolled', 'active')"),
        },
        "income_per_course": income_per_course,
        "cost_per_car": cost_per_car,
    }

def get_audit_log(db: Session, limit: int = 50) -> list[dict]:
    return _rows(
        db,
        f"""
        SELECT t.id, t.at, t.kind, t.title, t.detail, l.code AS learner_code, l.name AS learner_name
        FROM timeline_events t
        LEFT JOIN learners l ON l.id = t.learner_id
        ORDER BY t.at DESC, t.id DESC
        LIMIT {int(limit)}
        """,
    )

def create_share_snapshot(db: Session) -> ShareSnapshot:
    summary = get_owner_summary(db)
    snap = ShareSnapshot(
        token=uuid.uuid4().hex[:16],
        payload_json=json.dumps(summary, default=str),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap
