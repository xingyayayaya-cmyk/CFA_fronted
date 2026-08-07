"""判分服务：客观题确定性比对 + 主观题 LLM 语义判分（框架 04 · 4 管线二）。

设计原则（框架 04 · 5.1）：
- 客观题（单/多/计算）：系统确定性比对答案键，分数权威、稳定。
- 主观/简答：LLM 语义判分 + （可选）向量相似度辅助信号。
"""
from __future__ import annotations

import re
from collections import defaultdict

from app.llm.provider import LLMProvider
from app.models.schemas import (
    GradeRequest, GradeResponse, GradeSummary, GradingResult, WeakTopic,
)

POINTS = {
    "single_choice": 1,
    "multiple_choice": 2,
    "calculation": 2,
    "short_answer": 5,
}


def _letters(s: str) -> list[str]:
    return sorted(re.sub(r"[^A-Za-z]", "", (s or "").upper()))


def _objective_score(qtype: str, answer: str, user_answer: str) -> tuple[float, bool, int]:
    """返回 (score, is_correct, max_score)。"""
    max_score = POINTS.get(qtype, 1)
    a = _letters(answer)
    u = _letters(user_answer)
    if qtype == "multiple_choice":
        set_a, set_u = set(a), set(u)
        if set_a == set_u:
            return float(max_score), True, max_score
        matched = len(set_a & set_u)
        wrong = len(set_u - set_a)
        denom = max(len(set_a), 1)
        score = max(0.0, round(max_score * (matched - wrong) / denom, 1))
        return score, score >= max_score, max_score
    # single / calculation：精确比对字母
    correct = a == u and len(a) >= 1
    return (float(max_score) if correct else 0.0), correct, max_score


async def grade_one(q, user_answer: str, provider: LLMProvider, use_embeddings: bool = False) -> GradingResult:
    qtype = q.type
    max_score = POINTS.get(qtype, 1)

    if qtype in ("single_choice", "multiple_choice", "calculation"):
        score, is_correct, _ = _objective_score(qtype, q.answer, user_answer)
        analysis_obj = await provider.analyze_objective(q.model_dump(), user_answer, is_correct, max_score, score)
        return GradingResult(
            question_id=q.id, topic=q.topic, subtopic=q.subtopic, type=qtype,
            user_answer=user_answer, correct_answer=q.answer, max_score=max_score,
            score=score, is_correct=is_correct,
            key_points=analysis_obj.get("key_points", []),
            missed_points=analysis_obj.get("missed_points", []),
            analysis=analysis_obj.get("analysis", ""),
            suggestion=analysis_obj.get("suggestion", ""),
            weak_knowledge=analysis_obj.get("weak_knowledge", []),
        )
    else:  # short_answer
        g = await provider.grade_short_answer(q.model_dump(), user_answer, max_score)
        return GradingResult(
            question_id=q.id, topic=q.topic, subtopic=q.subtopic, type=qtype,
            user_answer=user_answer, correct_answer=q.answer, max_score=max_score,
            score=g.get("score", 0.0), is_correct=g.get("is_correct", False),
            key_points=g.get("key_points", []),
            missed_points=g.get("missed_points", []),
            analysis=g.get("analysis", ""),
            suggestion=g.get("suggestion", ""),
            weak_knowledge=g.get("weak_knowledge", []),
        )


def _build_summary(results: list[GradingResult], level: int) -> GradeSummary:
    total_score = sum(r.score for r in results)
    total_max = sum(r.max_score for r in results)
    accuracy = (total_score / total_max) if total_max else 0.0

    obj = [r for r in results if r.type != "short_answer"]
    sub = [r for r in results if r.type == "short_answer"]
    obj_acc = (sum(r.score for r in obj) / sum(r.max_score for r in obj)) if obj else None
    sub_acc = (sum(r.score for r in sub) / sum(r.max_score for r in sub)) if sub else None

    # 弱项聚类：按 subtopic 汇总错漏
    agg = defaultdict(lambda: {"missed": 0, "total": 0, "topic": ""})
    for r in results:
        key = f"{r.topic}::{r.subtopic}"
        agg[key]["total"] += 1
        agg[key]["topic"] = r.topic
        if not r.is_correct:
            agg[key]["missed"] += 1
    weak: list[WeakTopic] = []
    for key, v in agg.items():
        if v["missed"] > 0:
            topic, subtopic = key.split("::", 1)
            weak.append(WeakTopic(
                topic=topic, subtopic=subtopic, missed=v["missed"],
                accuracy=1 - v["missed"] / v["total"],
            ))
    weak.sort(key=lambda w: w.missed, reverse=True)

    return GradeSummary(
        total_score=round(total_score, 2), total_max=total_max,
        accuracy=round(accuracy, 4),
        objective_accuracy=(round(obj_acc, 4) if obj_acc is not None else None),
        subjective_accuracy=(round(sub_acc, 4) if sub_acc is not None else None),
        weak_topics=weak,
    )


class GradingService:
    def __init__(self, knowledge, provider: LLMProvider, use_embeddings: bool = False):
        self.knowledge = knowledge
        self.provider = provider
        self.use_embeddings = use_embeddings

    async def grade(self, req: GradeRequest) -> GradeResponse:
        results: list[GradingResult] = []
        missing = []
        for sub in req.submissions:
            q = self.knowledge.get_by_id(sub.question_id)
            if q is None:
                missing.append(sub.question_id)
                continue
            results.append(await grade_one(q, sub.user_answer, self.provider, self.use_embeddings))
        summary = _build_summary(results, req.level)
        if missing:
            summary.note = f"未找到题目：{', '.join(missing)}"  # type: ignore[attr-defined]
        return GradeResponse(level=req.level, results=results, summary=summary)
