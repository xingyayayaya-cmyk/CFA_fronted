"""用户进度 / 错题本 接口。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.services.user_service import get_summary

router = APIRouter(prefix="/api/user", tags=["user"])


@router.get("/progress")
def progress(user_id: str = Query("default")):
    prog, wrong = get_summary(user_id)
    return {
        "user_id": user_id,
        "attempts": len(prog),
        "wrong_count": len(wrong),
        "progress": [p.model_dump() for p in prog],
        "wrong_book": [w.model_dump() for w in wrong],
    }
