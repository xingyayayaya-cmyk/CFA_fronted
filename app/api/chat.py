"""AI 助教对话接口。

POST /api/chat       多轮对话（消息体含 message 与可选 history）
GET  /api/chat/mode  返回当前对话模式：llm（大模型）/ local（本地检索）
"""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.chat_service import get_chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatMessage(BaseModel):
    role: str = "user"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


@router.get("/mode")
def chat_mode():
    return {"mode": get_chat_service().mode}


@router.post("")
async def chat(req: ChatRequest):
    history = [{"role": m.role, "content": m.content} for m in req.history]
    return await get_chat_service().ask(req.message, history)
