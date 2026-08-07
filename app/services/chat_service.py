"""AI 助教聊天服务：基于本地知识库检索 + 可选大模型。

- 配置了真实 LLM（LLM_PROVIDER=openai 且有密钥）：转为真人级中文对话，并用地资料库做 RAG 增强。
- 离线（mock）：做检索增强的中文答疑，把资料库里匹配到的内容整理成可读回答，并提示用户如何升级。
"""
from __future__ import annotations

from functools import lru_cache

from app.config import Settings, get_settings
from app.llm.provider import LLMProvider, get_provider, OPENAI_COMPATIBLE_PROVIDERS
from app.services.knowledge_service import KnowledgeService, get_knowledge_service

SYSTEM_TUTOR = """你是一个通用的中文 AI 助手，能力全面，就像常见的通用大模型一样：
- 可以回答任何领域的问题——学习备考、写作、编程、翻译、生活常识、头脑风暴、闲聊等都可以。
- 用自然、清晰、专业的中文回答；用户使用中文时用中文回复，用户用其他语言时可用对应语言。
- 遇到金融 / 投资 / CFA 等相关问题时，可以给出专业、准确的中文讲解，必要时附带公式与示例。
- 不知道或不确定的内容要诚实说明，不要编造；保持友好、有帮助的语气。
- 不要自我设限为「只能聊 CFA」，用户问什么就自然地回答什么。"""


class ChatService:
    def __init__(self, provider: LLMProvider, knowledge: KnowledgeService, settings: Settings):
        self.provider = provider
        self.knowledge = knowledge
        self.settings = settings

    @property
    def mode(self) -> str:
        if self.settings.llm_provider in OPENAI_COMPATIBLE_PROVIDERS and self.settings.llm_api_key:
            return "llm"
        return "local"

    def _retrieve(self, query: str, limit: int = 6) -> list[dict]:
        return self.knowledge.search_knowledge(query, limit=limit)

    def _format_context(self, snippets: list[dict]) -> str:
        if not snippets:
            return ""
        parts = []
        for s in snippets:
            title = s.get("title") or s.get("topic", "")
            body = s.get("snippet", "")
            parts.append(f"- [{title}] {body}")
        return "\n".join(parts)

    def _compose_local(self, message: str, snippets: list[dict]) -> str:
        msg = f"【本地检索模式】关于「{message}」，我从你的 CFA 资料库中找到以下相关内容：\n\n"
        if not snippets:
            msg += ("暂未匹配到相关知识点。你可以：\n"
                    "- 换个关键词（如「WACC」「duration」「公司治理 / corporate governance」）；\n"
                    "- 去「框架梳理 / 核心知识」浏览对应模块；\n"
                    "- 在 .env 配置 LLM_API_KEY 后开启真人级 AI 答疑。")
            return msg
        for s in snippets[:5]:
            title = s.get("title") or s.get("topic", "")
            sub = s.get("subtopic", "")
            body = s.get("snippet", "")
            msg += f"▸ **{title}**{(' / ' + sub) if sub else ''}\n{body}\n\n"
        msg += ("提示：当前为离线模式，内容直接来自资料库原文。配置大模型密钥后，"
                "我可以用自然语言详细讲解、举例并推导公式。")
        return msg

    async def ask(self, message: str, history: list[dict]) -> dict:
        mode = self.mode
        if mode == "llm":
            # 通用 AI：直接调用大模型，不强制注入 CFA 知识库，像正常 AI 一样自由作答
            msgs = list(history) + [{"role": "user", "content": message}]
            reply = await self.provider.chat(msgs, system=SYSTEM_TUTOR)
            sources = []
        else:
            # 离线兜底：用本地知识库做检索增强的中文答疑
            snippets = self._retrieve(message, limit=6)
            reply = self._compose_local(message, snippets)
            sources = [
                {"title": s.get("title") or s.get("topic", ""),
                 "subtopic": s.get("subtopic", ""), "kind": s.get("kind", "")}
                for s in snippets[:4]
            ]
        return {"reply": reply, "sources": sources, "mode": mode}


@lru_cache
def get_chat_service(settings: Settings | None = None) -> ChatService:
    s = settings or get_settings()
    return ChatService(get_provider(), get_knowledge_service(), s)
