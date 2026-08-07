"""CFA 金融宝典 · FastAPI 入口。

挂载四大路由（组题/判分/知识库/内容/用户），并把 frontend/ 作为静态资源托管。
启动：uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api import chat, content, knowledge, quiz, user
from app.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0", description="CFA 金融宝典 · 组题/判分/内容生成 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(quiz.router)
app.include_router(knowledge.router)
app.include_router(content.router)
app.include_router(user.router)
app.include_router(chat.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name, "llm_provider": settings.llm_provider}


@app.get("/")
def root():
    return RedirectResponse(url="/launch.html")


FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
