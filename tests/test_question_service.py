"""组题服务单测（框架 05 · 工程约定：用 Mock LLM / 本地数据，不依赖外部）。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.knowledge_service import KnowledgeService
from app.services.question_service import QuestionService

# 确保样本数据存在
from ai.seed_mock_data import main as seed_main  # noqa: E402
seed_main()

KS = KnowledgeService(str(Path(__file__).resolve().parent.parent / "data"))


def test_generate_basic():
    svc = QuestionService(KS)
    resp = svc.generate(level=1, count=5)
    assert len(resp.questions) == 5
    assert all(q.level == 1 for q in resp.questions)
    # 下发题目不应含标准答案
    dump = resp.questions[0].model_dump()
    assert "answer" not in dump


def test_generate_truncated():
    svc = QuestionService(KS)
    resp = svc.generate(level=1, count=999)
    assert resp.truncated is True
    assert resp.requested == 999
    assert len(resp.questions) <= resp.total_available


def test_generate_topic_filter():
    svc = QuestionService(KS)
    resp = svc.generate(level=1, count=10, topic="Fixed Income")
    assert all(q.topic == "Fixed Income" for q in resp.questions)
