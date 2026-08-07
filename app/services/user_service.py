"""用户与进度服务（封装 db 层）。"""
from __future__ import annotations

from functools import lru_cache

from app.config import Settings, get_settings
from app.models import db as dbmod


@lru_cache
def get_engine(settings: Settings | None = None):
    s = settings or get_settings()
    return dbmod.init_db(s.db_path)


def record_attempt(level: int, topic: str, subtopic: str, is_correct: bool, user_id: str = "default") -> None:
    engine = get_engine()
    dbmod.record_progress(engine, user_id, level, topic, subtopic, is_correct)


def record_wrong(question_id: str, level: int, topic: str, subtopic: str,
                 user_answer: str, user_id: str = "default") -> None:
    engine = get_engine()
    dbmod.add_wrong(engine, user_id, question_id, level, topic, subtopic, user_answer)


def get_summary(user_id: str = "default"):
    engine = get_engine()
    progress = dbmod.get_progress(engine, user_id)
    wrong = dbmod.get_wrong_book(engine, user_id)
    return progress, wrong
