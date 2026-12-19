"""Pydantic schemas for the progress module."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    name: str
    critical: bool
    sort: int


class LessonNoteCreate(BaseModel):
    ratings: dict[int, int] = Field(default_factory=dict)
    practised: str = ""
    comment: str | None = None
    learner_id: int | None = None
    instructor_id: int | None = None

    @field_validator("ratings")
    @classmethod
    def check_rating_range(cls, value: dict[int, int]) -> dict[int, int]:
        for k, v in value.items():
            if not (1 <= int(v) <= 5):
                raise ValueError(f"Rating for skill {k} must be between 1 and 5")
        return {int(k): int(v) for k, v in value.items()}


class LessonNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lesson_id: int
    learner_id: int
    instructor_id: int
    ratings_json: dict
    practised_text: str
    comment: str | None = None
    created_at: datetime


class PracticeSubmitRequest(BaseModel):
    learner_id: int | None = None
    answers: dict[int, int]  # {question_id: selected_option_index}


class PracticeAttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    learner_id: int
    taken_at: datetime
    total: int
    correct: int
    score_pct: int
    passed: bool
    answers_json: dict


class QuestionCreate(BaseModel):
    category: str = "rules"
    text: str
    options: list[str] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0)
    explanation: str | None = None
