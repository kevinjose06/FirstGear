"""SQLAlchemy models owned by the progress module."""

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text

from app.core.db import Base


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String(16), nullable=False, index=True)  # car | scooter
    name = Column(String(64), nullable=False)
    critical = Column(Boolean, nullable=False, default=False)
    sort = Column(Integer, nullable=False, default=0)


class LessonNote(Base):
    __tablename__ = "lesson_notes"

    id = Column(Integer, primary_key=True, index=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False, index=True)
    learner_id = Column(Integer, ForeignKey("learners.id"), nullable=False, index=True)
    instructor_id = Column(Integer, ForeignKey("instructors.id"), nullable=False, index=True)
    ratings_json = Column(JSON, nullable=False, default=dict)  # {skill_id: 1..5}
    practised_text = Column(Text, nullable=False, default="")
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(32), nullable=False, index=True)  # signs | rules
    text = Column(Text, nullable=False)
    options_json = Column(JSON, nullable=False)
    correct_index = Column(Integer, nullable=False)
    explanation = Column(Text, nullable=True)


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"

    id = Column(Integer, primary_key=True, index=True)
    learner_id = Column(Integer, ForeignKey("learners.id"), nullable=False, index=True)
    taken_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    total = Column(Integer, nullable=False)
    correct = Column(Integer, nullable=False)
    score_pct = Column(Integer, nullable=False)
    passed = Column(Boolean, nullable=False)
    answers_json = Column(JSON, nullable=False, default=dict)
