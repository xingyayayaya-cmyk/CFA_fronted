"""判分服务单测（框架 05 · 工程约定：用 Mock LLM）。"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.llm.provider import MockLLMProvider  # noqa: E402
from app.models.schemas import Question  # noqa: E402
from app.services.grading_service import _objective_score, grade_one  # noqa: E402

PROVIDER = MockLLMProvider()


def _q(type_, answer, **kw):
    base = dict(id="X", level=1, topic="T", subtopic="S", type=type_, stem="?", options=None,
                answer=answer, answer_detail="d", explanation="e", difficulty=1, source="", tags=[])
    base.update(kw)
    return Question(**base)


def test_objective_single_correct():
    score, ok, mx = _objective_score("single_choice", "B", "B")
    assert ok and score == 1 and mx == 1


def test_objective_single_wrong():
    score, ok, mx = _objective_score("single_choice", "B", "C")
    assert (not ok) and score == 0


def test_objective_multiple_partial():
    score, ok, mx = _objective_score("multiple_choice", "ABD", "AB")
    assert not ok and 0 < score < mx  # 部分得分


def test_objective_multiple_exact():
    score, ok, mx = _objective_score("multiple_choice", "ABD", "ABD")
    assert ok and score == mx


def test_grade_single():
    q = _q("single_choice", "B", options=["A", "B", "C", "D"])
    r = asyncio.run(grade_one(q, "B", PROVIDER))
    assert r.is_correct and r.score == 1
    r2 = asyncio.run(grade_one(q, "A", PROVIDER))
    assert (not r2.is_correct) and r2.score == 0
    assert r2.suggestion  # Mock 给出改进建议


def test_grade_short_answer_mock():
    q = _q("short_answer", "An operating lease is off-balance-sheet; a finance lease capitalizes a right-of-use asset and lease liability.")
    # 覆盖部分标准要点
    ans = "operating lease is off balance sheet, finance lease capitalizes right-of-use asset and lease liability"
    r = asyncio.run(grade_one(q, ans, PROVIDER))
    assert r.max_score == 5
    assert 0 <= r.score <= 5
    assert r.analysis
