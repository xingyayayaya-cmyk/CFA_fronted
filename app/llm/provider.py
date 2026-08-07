"""LLM Provider 抽象：Mock（离线规则判分）与 OpenAI 兼容（Qwen/DeepSeek/GLM）。

框架 04 · 7 要求：抽象 LLMProvider 接口，API 与本地实现可热切换。
默认使用 Mock，保证无密钥、无网络也能跑通「组题→判分」闭环。
"""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Optional

from app.config import Settings, get_settings

# 走 OpenAI 兼容接口的 provider 名称（DeepSeek / Qwen / GLM / Moonshot 等均兼容此协议）
OPENAI_COMPATIBLE_PROVIDERS = {"openai", "deepseek", "qwen", "glm", "moonshot", "doubao"}


def _tokenize(text: str) -> set[str]:
    text = (text or "").lower()
    en = re.findall(r"[a-z]{2,}", text)
    cjk = re.findall(r"[\u4e00-\u9fff]", text)
    return set(en + cjk)


async def _safe_json(text: str) -> dict:
    """从 LLM 输出中稳健地解析 JSON。"""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    return {}


class LLMProvider(ABC):
    # 客观题：分数已由系统确定性比对得出，LLM 仅生成解析/建议
    @abstractmethod
    async def analyze_objective(self, q: dict, user_answer: str, is_correct: bool,
                                max_score: int, score: float) -> dict: ...

    # 主观/简答：LLM 负责评分 + 解析
    @abstractmethod
    async def grade_short_answer(self, q: dict, user_answer: str, max_score: int) -> dict: ...

    # 通用内容生成（框架/速讲/导学）
    @abstractmethod
    async def generate(self, prompt: str, system: Optional[str] = None) -> str: ...

    # 多轮对话（AI 助教）：messages 为 [{role, content}] 历史
    @abstractmethod
    async def chat(self, messages: list[dict], system: Optional[str] = None) -> str: ...


class MockLLMProvider(LLMProvider):
    """离线规则版：用确定性比对 + 关键词覆盖启发式模拟 LLM 判分。"""

    async def analyze_objective(self, q, user_answer, is_correct, max_score, score) -> dict:
        if is_correct:
            return {
                "key_points": [q.get("subtopic", ""), "答案键匹配"],
                "missed_points": [],
                "analysis": f"回答正确（{score}/{max_score}）。{q.get('explanation') or ''}",
                "suggestion": "保持节奏，巩固该考点的同时可挑战更高难度题。",
                "weak_knowledge": [],
            }
        return {
            "key_points": [],
            "missed_points": [f"正确答案：{q.get('answer', '')}", q.get("subtopic", "")],
            "analysis": (
                f"回答错误（{score}/{max_score}）。正确答案：{q.get('answer', '')}。"
                f"{q.get('answer_detail') or q.get('explanation') or ''}"
            ),
            "suggestion": (
                f"建议回顾「{q.get('subtopic', '')}」相关概念，重点理解标准答案的推导逻辑，"
                "而非死记选项。"
            ),
            "weak_knowledge": [q.get("subtopic", "")],
        }

    async def grade_short_answer(self, q, user_answer, max_score) -> dict:
        std = " ".join([q.get("answer", ""), q.get("answer_detail", ""), q.get("explanation", "")])
        exp_tokens = _tokenize(std)
        user_tokens = _tokenize(user_answer)
        if not user_tokens:
            coverage = 0.0
        elif not exp_tokens:
            coverage = 1.0
        else:
            matched = exp_tokens & user_tokens
            coverage = len(matched) / len(exp_tokens)
        score = round(max_score * coverage, 1)
        is_correct = coverage >= 0.6
        key_points = sorted(matched)[:6]
        missed = sorted(exp_tokens - user_tokens)[:6]
        analysis = (
            f"你的作答覆盖了约 {int(coverage * 100)}% 的标准要点。"
            + ("" if is_correct else f" 标准答案要点：{q.get('answer', '')}")
        )
        suggestion = (
            "建议用「定义 + 关键公式 + 易错点」的结构化方式作答，覆盖标准答案的核心关键词。"
            if not is_correct else "结构清晰，继续保持；可补充示例提升完整度。"
        )
        return {
            "score": score,
            "is_correct": is_correct,
            "key_points": key_points,
            "missed_points": missed,
            "analysis": analysis,
            "suggestion": suggestion,
            "weak_knowledge": [q.get("subtopic", "")] if not is_correct else [],
        }

    async def generate(self, prompt, system=None) -> str:
        # Mock 模式下内容由 content_service 本地模板生成，不会走到这里
        return prompt

    async def chat(self, messages, system=None) -> str:
        last = messages[-1]["content"] if messages else ""
        return (f"（离线模式）关于「{last}」，当前未配置大模型密钥，我无法生成真人级讲解。"
                "请参考「核心知识 / 框架梳理」模块，或在 .env 配置 LLM_API_KEY 与 "
                "LLM_PROVIDER=openai 后开启 AI 答疑。")


class OpenAILLMProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(api_key=api_key or "EMPTY", base_url=base_url)
        self.model = model

    async def _chat_json(self, prompt: str, system: str) -> dict:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        return await _safe_json(resp.choices[0].message.content or "{}")

    async def analyze_objective(self, q, user_answer, is_correct, max_score, score) -> dict:
        from app.llm import prompts

        out = await self._chat_json(
            prompts.analyze_objective_prompt(q.get("level", 1), q, user_answer, is_correct, max_score, score),
            prompts.SYSTEM_GRADER,
        )
        out.setdefault("key_points", [])
        out.setdefault("missed_points", [])
        out.setdefault("analysis", "")
        out.setdefault("suggestion", "")
        out.setdefault("weak_knowledge", [])
        return out

    async def grade_short_answer(self, q, user_answer, max_score) -> dict:
        from app.llm import prompts

        out = await self._chat_json(
            prompts.grade_short_answer_prompt(q.get("level", 1), q, user_answer, max_score),
            prompts.SYSTEM_GRADER,
        )
        try:
            score = float(out.get("score", 0))
        except (TypeError, ValueError):
            score = 0.0
        score = max(0.0, min(max_score, score))
        return {
            "score": score,
            "is_correct": bool(out.get("is_correct", score >= max_score * 0.6)),
            "key_points": out.get("key_points", []),
            "missed_points": out.get("missed_points", []),
            "analysis": out.get("analysis", ""),
            "suggestion": out.get("suggestion", ""),
            "weak_knowledge": out.get("weak_knowledge", []),
        }

    async def generate(self, prompt, system=None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = await self.client.chat.completions.create(
            model=self.model, messages=messages, temperature=0.5
        )
        return resp.choices[0].message.content or ""

    async def chat(self, messages, system=None) -> str:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)
        resp = await self.client.chat.completions.create(
            model=self.model, messages=msgs, temperature=0.6
        )
        return resp.choices[0].message.content or ""


_PROVIDER: LLMProvider | None = None


def get_provider(settings: Settings | None = None) -> LLMProvider:
    global _PROVIDER
    if _PROVIDER is not None:
        return _PROVIDER
    s = settings or get_settings()
    if s.llm_provider in OPENAI_COMPATIBLE_PROVIDERS and s.llm_api_key:
        _PROVIDER = OpenAILLMProvider(s.llm_api_key, s.llm_base_url, s.llm_model)
    else:
        _PROVIDER = MockLLMProvider()
    return _PROVIDER
