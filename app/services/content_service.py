"""内容生成服务：框架梳理 / 核心知识 / 考点速讲 / 导学包（框架 03 / 04 · 5 管线三）。

Mock 模式：基于知识库本地模板生成，保证离线可用、内容可溯源。
OpenAI 模式：调用 LLM 生成（provider.generate）。
"""
from __future__ import annotations

import random

from app.llm.provider import LLMProvider
from app.models.schemas import (
    FrameworkNode, FrameworkResponse, KnowledgeCard, QuickLecture, StudyGuide,
)
from app.services.knowledge_service import KnowledgeService

# 当知识库为空时的默认 CFA 学科大纲（中文，保证模块不空白）
DEFAULT_OUTLINE = {
    1: ["道德与专业准则", "定量方法", "经济学", "财务报表分析", "公司发行人", "权益投资",
        "固定收益", "衍生品", "另类投资", "投资组合管理"],
    2: ["定量方法", "经济学", "财务报表分析", "公司发行人", "权益投资", "固定收益",
        "衍生品", "另类投资", "投资组合管理"],
    3: ["投资组合管理", "财富规划", "风险管理", "另类投资", "衍生品", "道德与专业准则"],
}


class ContentService:
    def __init__(self, knowledge: KnowledgeService, provider: LLMProvider, settings):
        self.knowledge = knowledge
        self.provider = provider
        self.settings = settings

    async def framework(self, level: int) -> FrameworkResponse:
        tree = self.knowledge.topics_tree(level)
        if not tree:
            topics = DEFAULT_OUTLINE.get(level, DEFAULT_OUTLINE[1])
            node = FrameworkNode(name=f"CFA Level {level}", count=len(topics), children=[
                FrameworkNode(name=t, count=0, children=[]) for t in topics
            ])
            return FrameworkResponse(level=level, tree=node, generated_by="default-outline")

        children = [
            FrameworkNode(name=topic, count=len(subs), children=[
                FrameworkNode(name=sub, count=cnt, children=[]) for sub, cnt in subs.items()
            ])
            for topic, subs in tree.items()
        ]
        total = sum(c.count for ch in children for c in [])
        node = FrameworkNode(name=f"CFA Level {level}", count=len(self.knowledge.get_by_level(level)), children=children)
        return FrameworkResponse(level=level, tree=node, generated_by="knowledge")

    def core_knowledge(self, level: int, subtopic: str | None = None) -> list[KnowledgeCard]:
        cards = self.knowledge.cards(level=level, subtopic=subtopic)
        if cards:
            return cards
        # 无卡片时，由该 subtopic 的样本题合成一张简易卡片
        pool = self.knowledge.get_by_level(level)
        if subtopic:
            pool = [q for q in pool if q.subtopic == subtopic]
        out: list[KnowledgeCard] = []
        seen = set()
        for q in pool:
            if q.subtopic in seen:
                continue
            seen.add(q.subtopic)
            out.append(KnowledgeCard(
                id=f"MOCK-{q.id}", level=level, topic=q.topic, subtopic=q.subtopic,
                title=q.subtopic, summary=q.explanation or q.stem[:60],
                key_formulas=[], common_pitfalls=[], source_ref=q.id,
            ))
        return out

    async def quick_lecture(self, level: int, topic: str | None = None) -> QuickLecture:
        tree = self.knowledge.topics_tree(level)
        if not tree:
            topics = DEFAULT_OUTLINE.get(level, DEFAULT_OUTLINE[1])
            topic = topic or random.choice(topics)
            subtopic = "概述"
        else:
            if topic and topic in tree:
                subtopic = next(iter(tree[topic].keys()))
            else:
                topic = random.choice(list(tree.keys()))
                subtopic = next(iter(tree[topic].keys()))

        cards = self.knowledge.cards(level=level, subtopic=subtopic)
        formulas = cards[0].key_formulas if cards else []
        pitfalls = cards[0].common_pitfalls if cards else []

        if self.settings.llm_provider == "openai" and self.settings.llm_api_key:
            from app.llm import prompts
            md = await self.provider.generate(
                prompts.quick_lecture_prompt(level, topic, subtopic),
                system="你是 CFA 讲师，用简洁中文讲解考点。",
            )
            return QuickLecture(level=level, topic=topic, title=f"{topic} / {subtopic}", content_markdown=md, generated_by="llm")

        # Mock 模板
        lines = [
            f"## {topic} / {subtopic} · 3 分钟速讲",
            "",
            f"**定位**：CFA Level {level} 的「{topic}」板块下的重要考点。",
            "",
            "**核心定义**",
            f"- {subtopic}：结合真题训练理解其应用场景与计算口径。",
            "",
        ]
        if formulas:
            lines += ["**关键公式**"] + [f"- `{f}`" for f in formulas] + [""]
        if pitfalls:
            lines += ["**易错点**"] + [f"- {p}" for p in pitfalls] + [""]
        lines += [
            "**记忆口诀**",
            f"- 先抓「{subtopic}」的本质，再练真题中的变式。",
            "",
            "**一句话总结**",
            f"- 掌握 {subtopic}，就把 {topic} 的一块拼图补齐了。",
        ]
        return QuickLecture(level=level, topic=topic, title=f"{topic} / {subtopic}",
                            content_markdown="\n".join(lines), generated_by="mock")

    async def study_guide(self, level: int) -> StudyGuide:
        tree = self.knowledge.topics_tree(level)
        topics = list(tree.keys()) if tree else DEFAULT_OUTLINE.get(level, DEFAULT_OUTLINE[1])

        if self.settings.llm_provider == "openai" and self.settings.llm_api_key:
            from app.llm import prompts
            md = await self.provider.generate(
                prompts.study_guide_prompt(level, topics),
                system="你是 CFA 备考规划师。",
            )
            return StudyGuide(level=level, title=f"CFA Level {level} 导学包", content_markdown=md, generated_by="llm")

        weeks = max(4, min(6, len(topics)))
        per = max(1, round(len(topics) / weeks))
        lines = [
            f"# CFA Level {level} 导学包",
            "",
            "> 推荐路线：**框架梳理 → 百题精练 →（判分发现弱项）→ 核心知识 / 考点速讲 → 真题精做**。",
            "",
            "## 学习目标",
            f"- 系统覆盖 {len(topics)} 个学科，建立可回溯的知识地图。",
            "- 通过百题精练暴露薄弱点，针对性补强。",
            "",
            "## 周学习计划",
        ]
        for w in range(weeks):
            chunk = topics[w * per:(w + 1) * per]
            if not chunk:
                break
            lines.append(f"**第 {w + 1} 周**：" + "、".join(chunk) + f"（建议学时 {len(chunk) * 4}h）")
        lines += [
            "",
            "## 学习顺序建议",
            "1. 先用「框架梳理」建立学科→知识点地图。",
            "2. 进入「百题精练」按级别随机组卷刷题。",
            "3. 判分后根据弱项，去「核心知识 / 考点速讲」补概念。",
            "4. 最后在「真题」板块精做原题、加入错题本。",
        ]
        return StudyGuide(level=level, title=f"CFA Level {level} 导学包",
                          content_markdown="\n".join(lines), generated_by="mock")
