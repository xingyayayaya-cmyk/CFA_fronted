"""内容生成接口：框架梳理 / 核心知识 / 考点速讲 / 导学包。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.config import get_settings
from app.llm.provider import get_provider
from app.services.content_service import ContentService
from app.services.knowledge_service import get_knowledge_service

router = APIRouter(prefix="/api/content", tags=["content"])


def _svc():
    settings = get_settings()
    ks = get_knowledge_service()
    provider = get_provider(settings)
    return ContentService(ks, provider, settings)


@router.get("/framework")
async def framework(level: int = Query(1, ge=1, le=3)):
    return await _svc().framework(level)


@router.get("/core")
async def core(level: int = Query(1, ge=1, le=3), subtopic: str | None = None):
    return [c.model_dump() for c in _svc().core_knowledge(level, subtopic)]


@router.get("/quick")
async def quick(level: int = Query(1, ge=1, le=3), topic: str | None = None):
    return await _svc().quick_lecture(level, topic)


@router.get("/guide")
async def guide(level: int = Query(1, ge=1, le=3)):
    return await _svc().study_guide(level)
