"""HTTP API endpoints for the progress module."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_roles

from . import models, service
from .schemas import LessonNoteCreate, PracticeSubmitRequest, QuestionCreate

router = APIRouter()


@router.get("/skills")
def get_skills(
    kind: str | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("instructor", "staff", "owner", "learner", "parent")),
):
    return service.list_skills(db, kind=kind)


@router.post("/lessons/{lesson_id}/note")
def create_lesson_note(
    lesson_id: int,
    body: LessonNoteCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("instructor", "staff", "owner")),
):
    instructor_id = getattr(user, "instructor_id", None)
    return service.submit_note(db, lesson_id, body, current_instructor_id=instructor_id)


@router.get("/learners/{learner_id}/progress")
def get_learner_progress(
    learner_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("instructor", "staff", "owner", "learner", "parent")),
):
    return service.get_learner_progress(db, learner_id)


@router.get("/practice/new")
def get_new_practice_test(
    count: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("learner", "parent", "staff", "owner")),
):
    return service.new_practice_test(db, count=count)


@router.post("/practice/submit")
def submit_practice_test(
    body: PracticeSubmitRequest,
    db: Session = Depends(get_db),
    user=Depends(require_roles("learner", "staff", "owner")),
):
    learner_id = body.learner_id or getattr(user, "learner_id", None)
    if not learner_id:
        raise HTTPException(status_code=422, detail="learner_id is required")
    return service.submit_practice_test(db, learner_id, body.answers)


@router.get("/practice/attempts")
def get_practice_attempts(
    learner_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("learner", "parent", "staff", "owner")),
):
    return service.list_attempts(db, learner_id)


@router.get("/readiness")
def get_readiness(
    kind: Literal["ll", "driving"] = "driving",
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner", "instructor")),
):
    return service.get_readiness_list(db, kind=kind)


@router.get("/questions")
def list_questions(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    return db.query(models.Question).order_by(models.Question.id.desc()).all()


@router.post("/questions")
def create_question(
    body: QuestionCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("staff", "owner")),
):
    q = models.Question(
        category=body.category,
        text=body.text,
        options_json=body.options,
        correct_index=body.correct_index,
        explanation=body.explanation,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return q
