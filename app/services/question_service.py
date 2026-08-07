"""组题服务：按级别分层抽样，均衡学科分布（框架 03 · 百题精练 / 04 · 3 管线一）。"""
from __future__ import annotations

import random
from collections import defaultdict

from app.models.schemas import QuizQuestion, QuizResponse
from app.services.knowledge_service import KnowledgeService


def _to_quiz(q) -> QuizQuestion:
    return QuizQuestion(
        id=q.id, level=q.level, topic=q.topic, subtopic=q.subtopic, type=q.type,
        stem=q.stem, options=q.options, difficulty=q.difficulty,
        tags=q.tags, ai_generated=q.ai_generated,
    )


class QuestionService:
    def __init__(self, knowledge: KnowledgeService):
        self.knowledge = knowledge

    def generate(self, level: int, count: int = 10, topic: str | None = None,
                 types: list[str] | None = None) -> QuizResponse:
        pool = self.knowledge.get_by_level(level, topic=topic, types=types)
        total_available = len(pool)
        requested = count
        count = max(1, min(count, total_available or 1))

        # 分层抽样：先按 subtopic 分组，尽量均衡抽取
        by_sub: dict[str, list] = defaultdict(list)
        for q in pool:
            by_sub[f"{q.topic}::{q.subtopic}"].append(q)

        keys = list(by_sub.keys())
        random.shuffle(keys)
        selected: list = []
        # 轮询各小组，直到取满
        i = 0
        while len(selected) < count and by_sub:
            key = keys[i % len(keys)]
            bucket = by_sub[key]
            if bucket:
                selected.append(bucket.pop(0))
            i += 1
            # 若所有桶空了，停止
            if all(not b for b in by_sub.values()):
                break

        random.shuffle(selected)
        truncated = total_available < requested
        note = ""
        if total_available == 0:
            note = "该级别题库为空，请先运行 ai/seed_mock_data.py 生成样本，或投喂真实资料到 Database1.0。"
        elif len(selected) < requested:
            note = f"真题不足，已返回全部 {len(selected)} 题（请求 {requested} 题）。"

        return QuizResponse(
            level=level,
            questions=[_to_quiz(q) for q in selected],
            total_available=total_available,
            requested=requested,
            truncated=truncated,
            note=note,
        )
