"""Service layer for progress tracking, skill matrices, practice tests, and readiness."""

import random
from datetime import date, datetime
from typing import Literal

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.events import publish

from . import logic
from .config import PRACTICE_QUESTION_COUNT
from .models import LessonNote, PracticeAttempt, Question, Skill
from .schemas import LessonNoteCreate


def list_skills(db: Session, kind: str | None = None) -> list[Skill]:
    q = db.query(Skill)
    if kind:
        q = q.filter(Skill.kind == kind)
    return q.order_by(Skill.kind, Skill.sort, Skill.id).all()


def _lesson_context(db: Session, lesson_id: int) -> tuple[int | None, int | None]:
    try:
        row = db.execute(
            text("SELECT learner_id, instructor_id FROM lessons WHERE id = :lid"),
            {"lid": lesson_id},
        ).first()
        if row:
            return int(row[0]), int(row[1])
    except Exception:
        pass
    return None, None


def _learner_meta(db: Session, learner_id: int) -> dict:
    info = {"name": None, "vehicle_interest": "car", "lessons_done": 0, "ll_ok": False}
    try:
        row = db.execute(
            text("SELECT name, vehicle_interest FROM learners WHERE id = :lid"),
            {"lid": learner_id},
        ).first()
        if row:
            info["name"] = row[0]
            if row[1]:
                info["vehicle_interest"] = row[1]
    except Exception:
        pass

    try:
        cnt = db.execute(
            text("SELECT COUNT(*) FROM lessons WHERE learner_id = :lid AND status = 'completed'"),
            {"lid": learner_id},
        ).scalar()
        info["lessons_done"] = int(cnt or 0)
    except Exception:
        pass

    try:
        lrow = db.execute(
            text(
                "SELECT stage, earliest_test_date, ll_expiry_date FROM licence_cases "
                "WHERE learner_id = :lid ORDER BY id DESC LIMIT 1"
            ),
            {"lid": learner_id},
        ).first()
        if lrow:
            stage, earliest, expiry = lrow
            today = date.today()
            if stage in ("test_eligible", "test_booked", "test_failed"):
                info["ll_ok"] = True
            elif stage == "ll_issued" and earliest and expiry and earliest <= today <= expiry:
                info["ll_ok"] = True
    except Exception:
        pass

    return info


def submit_note(
    db: Session,
    lesson_id: int,
    body: LessonNoteCreate,
    current_instructor_id: int | None = None,
) -> LessonNote:
    lesson_learner_id, lesson_instructor_id = _lesson_context(db, lesson_id)
    learner_id = body.learner_id or lesson_learner_id
    instructor_id = current_instructor_id or body.instructor_id or lesson_instructor_id

    if not learner_id or not instructor_id:
        raise HTTPException(status_code=404, detail="Lesson or learner/instructor context not found")

    note = LessonNote(
        lesson_id=lesson_id,
        learner_id=learner_id,
        instructor_id=instructor_id,
        ratings_json={str(k): int(v) for k, v in body.ratings.items()},
        practised_text=body.practised,
        comment=body.comment,
        created_at=datetime.utcnow(),
    )
    db.add(note)
    db.commit()
    db.refresh(note)

    publish("note.submitted", note_id=note.id, lesson_id=lesson_id, learner_id=learner_id)

    progress = get_learner_progress(db, learner_id)
    if progress["ready_for_driving"]:
        publish("learner.test_ready", learner_id=learner_id, test_kind="driving")

    return note


def get_learner_progress(db: Session, learner_id: int) -> dict:
    meta = _learner_meta(db, learner_id)
    kind = "scooter" if meta["vehicle_interest"] == "scooter" else "car"

    skills = list_skills(db, kind=kind)
    notes_rows = (
        db.query(LessonNote)
        .filter(LessonNote.learner_id == learner_id)
        .order_by(LessonNote.created_at.asc(), LessonNote.id.asc())
        .all()
    )
    notes_dicts = [{"ratings": n.ratings_json} for n in notes_rows]

    latest = logic.latest_ratings(notes_dicts)
    last_3 = logic.last_n_ratings(notes_dicts, 3)

    skill_matrix = []
    critical_ids = []
    for s in skills:
        if s.critical:
            critical_ids.append(s.id)
        history = last_3.get(s.id, [])
        skill_matrix.append(
            {
                "skill_id": s.id,
                "name": s.name,
                "critical": s.critical,
                "latest_rating": latest.get(s.id),
                "last_three": history,
                "trend": logic.skill_trend(history),
            }
        )

    attempts = (
        db.query(PracticeAttempt)
        .filter(PracticeAttempt.learner_id == learner_id)
        .order_by(PracticeAttempt.taken_at.asc(), PracticeAttempt.id.asc())
        .all()
    )
    scores = [a.score_pct for a in attempts]
    ll_ready = logic.ready_for_ll(scores)
    driving_ready = logic.ready_for_driving(
        lessons_done=meta["lessons_done"],
        ratings=latest,
        critical_ids=critical_ids,
        ll_ok=meta["ll_ok"],
    )

    return {
        "learner_id": learner_id,
        "learner_name": meta["name"],
        "vehicle_kind": kind,
        "lessons_done": meta["lessons_done"],
        "ll_ok": meta["ll_ok"],
        "ready_for_ll": ll_ready,
        "ready_for_driving": driving_ready,
        "skills": skill_matrix,
        "notes": [
            {
                "id": n.id,
                "lesson_id": n.lesson_id,
                "instructor_id": n.instructor_id,
                "ratings": n.ratings_json,
                "practised": n.practised_text,
                "comment": n.comment,
                "created_at": n.created_at,
            }
            for n in reversed(notes_rows)
        ],
        "practice_attempts": [
            {
                "id": a.id,
                "taken_at": a.taken_at,
                "total": a.total,
                "correct": a.correct,
                "score_pct": a.score_pct,
                "passed": a.passed,
            }
            for a in reversed(attempts)
        ],
    }


def new_practice_test(db: Session, count: int = PRACTICE_QUESTION_COUNT) -> list[dict]:
    all_questions = db.query(Question).all()
    if not all_questions:
        return []
    sample = random.sample(all_questions, min(count, len(all_questions)))
    return [
        {
            "id": q.id,
            "category": q.category,
            "text": q.text,
            "options": q.options_json,
        }
        for q in sample
    ]


def submit_practice_test(db: Session, learner_id: int, answers: dict[int, int]) -> dict:
    q_ids = [int(qid) for qid in answers.keys()]
    if not q_ids:
        raise HTTPException(status_code=422, detail="No answers submitted")

    questions = db.query(Question).filter(Question.id.in_(q_ids)).all()
    q_map = {q.id: q for q in questions}

    correct_count = 0
    review = []
    for qid in q_ids:
        q = q_map.get(qid)
        if not q:
            continue
        selected = int(answers[qid])
        is_correct = selected == q.correct_index
        if is_correct:
            correct_count += 1
        review.append(
            {
                "question_id": q.id,
                "text": q.text,
                "options": q.options_json,
                "selected_index": selected,
                "correct_index": q.correct_index,
                "is_correct": is_correct,
                "explanation": q.explanation,
            }
        )

    total = len(review)
    pct = logic.score(correct_count, total)
    passed = logic.passed_practice(pct)

    attempt = PracticeAttempt(
        learner_id=learner_id,
        taken_at=datetime.utcnow(),
        total=total,
        correct=correct_count,
        score_pct=pct,
        passed=passed,
        answers_json={str(k): int(v) for k, v in answers.items()},
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    recent_scores = [
        a.score_pct
        for a in db.query(PracticeAttempt)
        .filter(PracticeAttempt.learner_id == learner_id)
        .order_by(PracticeAttempt.taken_at.asc(), PracticeAttempt.id.asc())
        .all()
    ]
    ll_ready = logic.ready_for_ll(recent_scores)
    if ll_ready:
        publish("learner.test_ready", learner_id=learner_id, test_kind="ll")

    return {
        "attempt": {
            "id": attempt.id,
            "learner_id": attempt.learner_id,
            "taken_at": attempt.taken_at,
            "total": attempt.total,
            "correct": attempt.correct,
            "score_pct": attempt.score_pct,
            "passed": attempt.passed,
        },
        "ready_for_ll": ll_ready,
        "review": review,
    }


def list_attempts(db: Session, learner_id: int) -> list[PracticeAttempt]:
    return (
        db.query(PracticeAttempt)
        .filter(PracticeAttempt.learner_id == learner_id)
        .order_by(PracticeAttempt.taken_at.desc(), PracticeAttempt.id.desc())
        .all()
    )


def get_readiness_list(db: Session, kind: Literal["ll", "driving"]) -> list[dict]:
    learner_ids: set[int] = set()
    try:
        rows = db.execute(text("SELECT id FROM learners WHERE status IN ('trial', 'enrolled', 'active')")).all()
        learner_ids.update(int(r[0]) for r in rows)
    except Exception:
        learner_ids.update(r[0] for r in db.query(LessonNote.learner_id).distinct().all())
        learner_ids.update(r[0] for r in db.query(PracticeAttempt.learner_id).distinct().all())

    ready = []
    for lid in sorted(learner_ids):
        prog = get_learner_progress(db, lid)
        if kind == "ll" and prog["ready_for_ll"]:
            ready.append(
                {
                    "learner_id": lid,
                    "learner_name": prog["learner_name"],
                    "last_scores": [a["score_pct"] for a in prog["practice_attempts"][:2]],
                }
            )
        elif kind == "driving" and prog["ready_for_driving"]:
            ready.append(
                {
                    "learner_id": lid,
                    "learner_name": prog["learner_name"],
                    "lessons_done": prog["lessons_done"],
                    "vehicle_kind": prog["vehicle_kind"],
                }
            )
    return ready
