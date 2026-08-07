"""SQLite 持久层（用户进度 / 错题本），SQLModel 实现。"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Engine, create_engine
from sqlmodel import Field, Session, SQLModel


class UserProgress(SQLModel, table=True):
    __tablename__ = "user_progress"

    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True, default="default")
    level: int = Field(index=True)
    topic: str = ""
    subtopic: str = ""
    attempts: int = 0
    correct: int = 0
    last_seen: str = ""


class WrongQuestion(SQLModel, table=True):
    __tablename__ = "wrong_question"

    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True, default="default")
    question_id: str = Field(index=True)
    level: int
    topic: str = ""
    subtopic: str = ""
    user_answer: str = ""
    created_at: str = ""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db(db_path: str) -> Engine:
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    return engine


def record_progress(engine, user_id: str, level: int, topic: str, subtopic: str, is_correct: bool) -> None:
    with Session(engine) as s:
        existing = s.query(UserProgress).filter_by(
            user_id=user_id, level=level, topic=topic, subtopic=subtopic
        ).first()
        if existing is None:
            existing = UserProgress(
                user_id=user_id, level=level, topic=topic, subtopic=subtopic,
                attempts=0, correct=0, last_seen=_now(),
            )
            s.add(existing)
        existing.attempts += 1
        if is_correct:
            existing.correct += 1
        existing.last_seen = _now()
        s.commit()


def add_wrong(engine, user_id: str, question_id: str, level: int, topic: str, subtopic: str, user_answer: str) -> None:
    with Session(engine) as s:
        s.add(WrongQuestion(
            user_id=user_id, question_id=question_id, level=level,
            topic=topic, subtopic=subtopic, user_answer=user_answer, created_at=_now(),
        ))
        s.commit()


def get_progress(engine, user_id: str) -> list[UserProgress]:
    with Session(engine) as s:
        return s.query(UserProgress).filter_by(user_id=user_id).all()


def get_wrong_book(engine, user_id: str) -> list[WrongQuestion]:
    with Session(engine) as s:
        return s.query(WrongQuestion).filter_by(user_id=user_id).all()
