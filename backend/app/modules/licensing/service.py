"""Service layer for licensing: cases, dates, test booking, results, fees, alerts."""

from datetime import date, datetime, time, timedelta

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.events import publish

from . import logic
from .config import STAGES, TEST_DURATION_MIN
from .models import LicenceCase, LicenceFee, TestAttempt
from .schemas import BookTestRequest, LicenceCasePatch, LicenceFeeCreate, TestResultRequest


def _learner_info(db: Session, learner_id: int) -> tuple[str | None, str | None]:
    try:
        row = db.execute(
            text("SELECT name, phone FROM learners WHERE id = :lid"),
            {"lid": learner_id},
        ).first()
        if row:
            return row[0], row[1]
    except Exception:
        pass
    return None, None


def _most_used_vehicle_id(db: Session, learner_id: int) -> int | None:
    try:
        row = db.execute(
            text(
                "SELECT vehicle_id, COUNT(*) AS cnt FROM lessons "
                "WHERE learner_id = :lid AND vehicle_id IS NOT NULL "
                "GROUP BY vehicle_id ORDER BY cnt DESC LIMIT 1"
            ),
            {"lid": learner_id},
        ).first()
        return int(row[0]) if row else None
    except Exception:
        return None


def _learner_course_code(db: Session, enrollment_id: int | None) -> str | None:
    if not enrollment_id:
        return None
    try:
        row = db.execute(
            text(
                "SELECT c.code FROM enrollments e JOIN courses c ON e.course_id = c.id "
                "WHERE e.id = :eid"
            ),
            {"eid": enrollment_id},
        ).first()
        return row[0] if row else None
    except Exception:
        return None


def _serialize_case(db: Session, case: LicenceCase, today: date | None = None) -> dict:
    today = today or date.today()
    name, phone = _learner_info(db, case.learner_id)
    d_left = logic.days_left(case.ll_expiry_date, today) if case.ll_expiry_date else None
    lvl = logic.alert_level(d_left) if d_left is not None else None
    return {
        "id": case.id,
        "learner_id": case.learner_id,
        "enrollment_id": case.enrollment_id,
        "stage": case.stage,
        "ll_number": case.ll_number,
        "ll_test_date": case.ll_test_date,
        "ll_issue_date": case.ll_issue_date,
        "ll_expiry_date": case.ll_expiry_date,
        "earliest_test_date": case.earliest_test_date,
        "rto_test_date": case.rto_test_date,
        "rto_test_slot": case.rto_test_slot,
        "test_vehicle_id": case.test_vehicle_id,
        "test_lesson_id": case.test_lesson_id,
        "attempt_no": case.attempt_no,
        "school_handles_paperwork": case.school_handles_paperwork,
        "notes": case.notes,
        "updated_at": case.updated_at,
        "learner_name": name,
        "learner_phone": phone,
        "days_left": d_left,
        "alert_level": lvl,
    }


def open_case_for_enrollment(
    db: Session,
    learner_id: int,
    enrollment_id: int | None,
    course_code: str | None = None,
    has_ll: bool = False,
    ll_number: str | None = None,
    ll_issue_date: date | None = None,
) -> LicenceCase | None:
    if course_code == "RF":
        return None

    existing = (
        db.query(LicenceCase)
        .filter(LicenceCase.learner_id == learner_id, LicenceCase.enrollment_id == enrollment_id)
        .first()
    )
    if existing:
        return existing

    stage = "documents_pending"
    earliest = None
    expiry = None
    if has_ll and ll_issue_date is not None:
        stage = "ll_issued"
        earliest = logic.earliest_test_date(ll_issue_date)
        expiry = logic.ll_expiry(ll_issue_date)
        auto = logic.compute_auto_stage(stage, ll_issue_date, date.today())
        if auto:
            stage = auto
    elif has_ll:
        stage = "documents_collected"

    case = LicenceCase(
        learner_id=learner_id,
        enrollment_id=enrollment_id,
        stage=stage,
        ll_number=ll_number,
        ll_issue_date=ll_issue_date,
        earliest_test_date=earliest,
        ll_expiry_date=expiry,
        updated_at=datetime.utcnow(),
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    publish("licence.stage_changed", case_id=case.id, learner_id=case.learner_id, stage=case.stage)
    return case


def list_cases(
    db: Session,
    stage: str | None = None,
    expiring_in: int | None = None,
    learner_id: int | None = None,
) -> list[dict]:
    q = db.query(LicenceCase)
    if stage:
        q = q.filter(LicenceCase.stage == stage)
    if learner_id is not None:
        q = q.filter(LicenceCase.learner_id == learner_id)
    cases = q.order_by(LicenceCase.updated_at.desc()).all()
    today = date.today()
    out = [_serialize_case(db, c, today) for c in cases]
    if expiring_in is not None:
        out = [
            c
            for c in out
            if c["days_left"] is not None
            and c["days_left"] <= expiring_in
            and c["stage"] not in ("test_passed", "ll_expired")
        ]
    return out


def get_case_detail(db: Session, case_id: int) -> dict:
    case = db.query(LicenceCase).filter(LicenceCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Licence case not found")
    data = _serialize_case(db, case)
    data["attempts"] = (
        db.query(TestAttempt)
        .filter(TestAttempt.case_id == case.id)
        .order_by(TestAttempt.attempt_no.desc())
        .all()
    )
    data["fees"] = (
        db.query(LicenceFee)
        .filter(LicenceFee.case_id == case.id)
        .order_by(LicenceFee.paid_on.desc())
        .all()
    )
    return data


def get_board(db: Session) -> dict:
    cases = list_cases(db)
    columns = {s: [] for s in STAGES}
    for c in cases:
        columns.setdefault(c["stage"], []).append(c)
    counts = {s: len(items) for s, items in columns.items()}
    return {"counts": counts, "columns": columns}


def update_case(db: Session, case_id: int, patch: LicenceCasePatch) -> dict:
    case = db.query(LicenceCase).filter(LicenceCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Licence case not found")

    prev_stage = case.stage
    if patch.ll_number is not None:
        case.ll_number = patch.ll_number
    if patch.ll_test_date is not None:
        case.ll_test_date = patch.ll_test_date
    if patch.school_handles_paperwork is not None:
        case.school_handles_paperwork = patch.school_handles_paperwork
    if patch.notes is not None:
        case.notes = patch.notes

    if patch.ll_issue_date is not None:
        case.ll_issue_date = patch.ll_issue_date
        case.earliest_test_date = logic.earliest_test_date(patch.ll_issue_date)
        case.ll_expiry_date = logic.ll_expiry(patch.ll_issue_date)
        if case.stage in ("documents_pending", "documents_collected", "ll_test_scheduled"):
            case.stage = "ll_issued"
        auto = logic.compute_auto_stage(case.stage, case.ll_issue_date, date.today())
        if auto:
            case.stage = auto

    if patch.stage is not None:
        if patch.stage not in STAGES:
            raise HTTPException(status_code=422, detail=f"Invalid stage: {patch.stage}")
        case.stage = patch.stage

    case.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(case)

    if case.stage != prev_stage:
        publish("licence.stage_changed", case_id=case.id, learner_id=case.learner_id, stage=case.stage)
    return _serialize_case(db, case)


def book_test(db: Session, case_id: int, req: BookTestRequest) -> dict:
    case = db.query(LicenceCase).filter(LicenceCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Licence case not found")
    if not case.ll_issue_date:
        raise HTTPException(status_code=409, detail="Learner's licence issue date is required before booking a test")

    today = date.today()
    if not logic.can_book_test(case.ll_issue_date, req.test_date, today):
        earliest = logic.earliest_test_date(case.ll_issue_date)
        expiry = logic.ll_expiry(case.ll_issue_date)
        raise HTTPException(
            status_code=409,
            detail=f"Test date must be between {earliest.isoformat()} and {expiry.isoformat()}",
        )

    # Check outstanding balance via billing contract (guarded with getattr)
    if not req.override_dues:
        try:
            from app.modules.billing import service as billing_svc

            outstanding_fn = getattr(billing_svc, "outstanding_for_learner", None)
            if callable(outstanding_fn):
                due = outstanding_fn(db, case.learner_id)
                if due and due > 0:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Outstanding balance ₹{due} due before test (staff may override)",
                    )
        except ImportError:
            pass

    vehicle_id = _most_used_vehicle_id(db, case.learner_id)
    test_lesson_id = None

    # Reserve test-day car via scheduling contract (guarded with getattr)
    if vehicle_id is not None:
        try:
            from app.modules.scheduling import service as sched_svc

            reserve_fn = getattr(sched_svc, "reserve_slot", None)
            if callable(reserve_fn):
                hh, mm = map(int, req.slot.split(":"))
                start_at = datetime.combine(req.test_date, time(hh, mm))
                end_at = start_at + timedelta(minutes=TEST_DURATION_MIN)
                test_lesson_id = reserve_fn(
                    db,
                    learner_id=case.learner_id,
                    vehicle_id=vehicle_id,
                    instructor_id=None,
                    start_at=start_at,
                    end_at=end_at,
                    kind="rto_test",
                )
        except ImportError:
            pass
        except Exception as exc:
            raise HTTPException(status_code=409, detail=f"Could not reserve test vehicle: {exc}") from exc

    case.rto_test_date = req.test_date
    case.rto_test_slot = req.slot
    case.test_vehicle_id = vehicle_id
    case.test_lesson_id = test_lesson_id
    case.stage = "test_booked"
    case.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(case)

    publish(
        "licence.test_booked",
        case_id=case.id,
        learner_id=case.learner_id,
        date=req.test_date.isoformat(),
        vehicle_id=vehicle_id,
    )
    publish("licence.stage_changed", case_id=case.id, learner_id=case.learner_id, stage="test_booked")
    return _serialize_case(db, case)


def record_result(db: Session, case_id: int, req: TestResultRequest) -> dict:
    case = db.query(LicenceCase).filter(LicenceCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Licence case not found")

    test_dt = case.rto_test_date or date.today()
    attempt = TestAttempt(
        case_id=case.id,
        attempt_no=case.attempt_no,
        test_date=test_dt,
        vehicle_id=case.test_vehicle_id,
        result=req.result,
        remarks=req.remarks,
    )
    db.add(attempt)

    if req.result == "pass":
        case.stage = "test_passed"
        course_code = _learner_course_code(db, case.enrollment_id)
        next_course = logic.next_course_suggestion(course_code)
        retest_date = None
    else:
        case.stage = "test_failed"
        case.attempt_no += 1
        next_course = None
        retest_date = logic.proposed_retest_date(test_dt)

    case.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(case)

    publish(
        "licence.test_result",
        case_id=case.id,
        learner_id=case.learner_id,
        result=req.result,
        attempt_no=attempt.attempt_no,
        next_course=next_course,
        retest_date=retest_date.isoformat() if retest_date else None,
    )
    publish("licence.stage_changed", case_id=case.id, learner_id=case.learner_id, stage=case.stage)

    out = _serialize_case(db, case)
    out["next_course"] = next_course
    out["proposed_retest_date"] = retest_date.isoformat() if retest_date else None
    return out


def record_fee(db: Session, case_id: int, req: LicenceFeeCreate) -> LicenceFee:
    case = db.query(LicenceCase).filter(LicenceCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Licence case not found")

    fee = LicenceFee(
        case_id=case.id,
        kind=req.kind,
        amount=req.amount,
        paid_on=req.paid_on or date.today(),
    )
    db.add(fee)
    db.commit()
    db.refresh(fee)

    publish(
        "licence.fee_recorded",
        case_id=case.id,
        learner_id=case.learner_id,
        kind=fee.kind,
        amount=fee.amount,
    )
    return fee


def get_alerts(db: Session) -> dict:
    cases = list_cases(db)
    expiring = [
        c
        for c in cases
        if c["days_left"] is not None
        and c["days_left"] <= 30
        and c["stage"] not in ("test_passed", "ll_expired")
    ]
    eligible = [c for c in cases if c["stage"] == "test_eligible"]
    docs_missing = [c for c in cases if c["stage"] == "documents_pending"]
    return {
        "expiring": sorted(expiring, key=lambda x: x["days_left"]),
        "eligible": eligible,
        "docs_missing": docs_missing,
    }


def run_daily_checks(db: Session) -> dict[str, int]:
    today = date.today()
    cases = db.query(LicenceCase).all()
    stage_updates = 0
    expiry_alerts = 0

    for case in cases:
        new_stage = logic.compute_auto_stage(case.stage, case.ll_issue_date, today)
        if new_stage and new_stage != case.stage:
            case.stage = new_stage
            case.updated_at = datetime.utcnow()
            db.commit()
            stage_updates += 1
            if new_stage == "test_eligible":
                publish("licence.test_eligible", case_id=case.id, learner_id=case.learner_id)
            publish("licence.stage_changed", case_id=case.id, learner_id=case.learner_id, stage=new_stage)

        if case.ll_expiry_date and case.stage not in ("test_passed", "ll_expired"):
            d_left = logic.days_left(case.ll_expiry_date, today)
            if 0 <= d_left <= 30:
                expiry_alerts += 1
                publish(
                    "licence.expiring",
                    case_id=case.id,
                    learner_id=case.learner_id,
                    days_left=d_left,
                )

    return {"stage_updates": stage_updates, "expiry_alerts": expiry_alerts}
