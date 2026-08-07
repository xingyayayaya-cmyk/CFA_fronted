"""组题 / 判分 / 真题检索 接口。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.llm.provider import get_provider
from app.models.schemas import GradeRequest, GradeResponse, QuizRequest, QuizResponse
from app.services.grading_service import GradingService
from app.services.knowledge_service import get_knowledge_service
from app.services.question_service import QuestionService
from app.services.user_service import record_attempt, record_wrong

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


@router.post("/generate", response_model=QuizResponse)
def generate_quiz(req: QuizRequest) -> QuizResponse:
    ks = get_knowledge_service()
    svc = QuestionService(ks)
    return svc.generate(level=req.level, count=req.count, topic=req.topic, types=req.types)


@router.post("/grade", response_model=GradeResponse)
async def grade_quiz(req: GradeRequest) -> GradeResponse:
    settings = get_settings()
    ks = get_knowledge_service()
    provider = get_provider(settings)
    svc = GradingService(ks, provider, use_embeddings=settings.use_embeddings)
    result = await svc.grade(req)
    # 落盘进度 / 错题本（同一份判分请求共享 level）
    for r in result.results:
        record_attempt(req.level, r.topic, r.subtopic, r.is_correct)
        if not r.is_correct:
            record_wrong(r.question_id, req.level, r.topic, r.subtopic, r.user_answer)
    return result


@router.get("/browse", response_model=list)
def browse_questions(
    level: int = Query(1, ge=1, le=3),
    topic: str | None = None,
    q: str | None = None,
    limit: int = 50,
):
    """真题浏览 / 检索（含标准答案，用于真题板块）。"""
    ks = get_knowledge_service()
    if q:
        rows = ks.search(level, q, topic=topic, limit=limit)
    else:
        rows = ks.get_by_level(level, topic=topic)[:limit]
    if not rows:
        raise HTTPException(status_code=404, detail="该级别题库为空，请先生成样本或投喂资料。")
    return [r.model_dump() for r in rows]
