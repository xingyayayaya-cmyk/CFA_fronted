"""知识库检索接口：学科树、知识点卡片。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.services.knowledge_service import get_knowledge_service

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/topics")
def topics_tree(level: int = Query(1, ge=1, le=3)):
    ks = get_knowledge_service()
    return {"level": level, "tree": ks.topics_tree(level), "total": ks.count(level)}


@router.get("/cards")
def knowledge_cards(level: int = Query(1, ge=1, le=3), subtopic: str | None = None):
    ks = get_knowledge_service()
    return [c.model_dump() for c in ks.cards(level=level, subtopic=subtopic)]
