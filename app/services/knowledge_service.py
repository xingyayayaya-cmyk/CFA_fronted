"""知识库服务：加载 Database1.0 结构化题库（运行时指向 data/），提供检索/聚合。

框架 02：所有记录带 level 字段，组题与判分强制按 level 过滤（分级隔离）。
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from app.config import Settings, get_settings
from app.models.schemas import KnowledgeCard, Question


class KnowledgeService:
    def __init__(self, knowledge_dir: str):
        self.knowledge_dir = Path(knowledge_dir)
        self._questions: dict[int, list[Question]] = {}
        self._cards: list[KnowledgeCard] = []
        self._load()

    def _load(self) -> None:
        qdir = self.knowledge_dir / "questions"
        for level in (1, 2, 3):
            path = qdir / f"level{level}.jsonl"
            rows: list[Question] = []
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line:
                        rows.append(Question(**json.loads(line)))
            self._questions[level] = rows

        cards_path = self.knowledge_dir / "knowledge" / "core_cards.json"
        if cards_path.exists():
            raw_cards = json.loads(cards_path.read_text(encoding="utf-8"))
            self._cards = []
            for i, c in enumerate(raw_cards):
                c.setdefault("id", f"K{i:04d}")
                c.setdefault("level", 0)          # 0 表示不限定级别（通用卡片）
                c.setdefault("topic", "")
                c.setdefault("subtopic", "")
                self._cards.append(KnowledgeCard(**c))

    # ---- 读取 ----
    def get_by_level(self, level: int, topic: str | None = None,
                     types: list[str] | None = None) -> list[Question]:
        rows = self._questions.get(level, [])
        if topic:
            rows = [q for q in rows if q.topic == topic]
        if types:
            rows = [q for q in rows if q.type in types]
        return rows

    def get_by_id(self, question_id: str) -> Question | None:
        for level in (1, 2, 3):
            for q in self._questions[level]:
                if q.id == question_id:
                    return q
        return None

    def search(self, level: int, query: str, topic: str | None = None,
               limit: int = 50) -> list[Question]:
        q = query.lower()
        rows = self.get_by_level(level, topic=topic)
        out = []
        for item in rows:
            hay = (item.stem + " " + item.subtopic + " " + item.topic + " " +
                   " ".join(item.tags)).lower()
            if q in hay:
                out.append(item)
            if len(out) >= limit:
                break
        return out

    def topics_tree(self, level: int) -> dict[str, dict]:
        """返回 {topic: {subtopic: count}} 聚合。"""
        tree: dict[str, dict] = {}
        for q in self._questions.get(level, []):
            tree.setdefault(q.topic, {})
            tree[q.topic][q.subtopic] = tree[q.topic].get(q.subtopic, 0) + 1
        return tree

    def all_topics(self, level: int) -> list[str]:
        return list(self.topics_tree(level).keys())

    def cards(self, level: int | None = None, subtopic: str | None = None) -> list[KnowledgeCard]:
        rows = self._cards
        if level is not None:
            rows = [c for c in rows if c.level == level or c.level == 0]
        if subtopic:
            rows = [c for c in rows if c.subtopic == subtopic]
        return rows

    def count(self, level: int) -> int:
        return len(self._questions.get(level, []))

    def search_knowledge(self, query: str, limit: int = 6) -> list[dict]:
        """跨「知识点卡片 + 题库」做关键词/字符重叠检索，供 AI 助教做本地增强。

        返回 [{kind, title, subtopic, topic, snippet, level}]。
        """
        q = (query or "").lower()
        tokens = set(re.findall(r"[a-z]{2,}", q)) | set(re.findall(r"[一-鿿]", q))
        if not tokens:
            return []
        scored: list[tuple[int, dict]] = []

        for c in self._cards:
            hay = (c.title + " " + c.summary + " " + (c.subtopic or "") + " " +
                   (c.topic or "")).lower()
            score = sum(1 for t in tokens if t in hay)
            if score:
                scored.append((score, {
                    "kind": "card", "title": c.title, "subtopic": c.subtopic or "",
                    "topic": c.topic or "", "snippet": (c.summary or "")[:240],
                    "level": c.level,
                }))

        for level in (1, 2, 3):
            for item in self._questions[level]:
                hay = (item.stem + " " + item.subtopic + " " + item.topic + " " +
                       " ".join(item.tags)).lower()
                score = sum(1 for t in tokens if t in hay)
                if score:
                    scored.append((score, {
                        "kind": "question",
                        "title": f"[{item.topic} / {item.subtopic}] 题目",
                        "subtopic": item.subtopic, "topic": item.topic,
                        "snippet": (item.stem or "")[:200], "level": level,
                    }))

        scored.sort(key=lambda x: -x[0])
        return [s for _, s in scored[:limit]]


@lru_cache
def get_knowledge_service(settings: Settings | None = None) -> KnowledgeService:
    s = settings or get_settings()
    return KnowledgeService(s.knowledge_dir)
