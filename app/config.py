"""应用配置（pydantic-settings）。所有密钥与路径走环境变量，不入库。"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "CFA 金融宝典"
    # 知识库目录：默认指向运行时 data/（由 ai/seed_mock_data.py 生成）。
    # 投喂真实资料后改为 Z_Technical Documentation/Report1.0/Database1.0 并运行 ai/ingest.py。
    knowledge_dir: str = str(BASE_DIR / "data")
    db_path: str = str(BASE_DIR / "data" / "cfa.db")

    # LLM 接入方式：mock（离线规则判分）| openai（兼容 Qwen/DeepSeek/GLM）
    llm_provider: str = "mock"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"

    embedding_model: str = "BAAI/bge-large-zh-v1.5"
    # 向量相似度辅助：默认关闭（需要 sentence-transformers/torch，较重）。
    # 投喂真实资料并安装依赖后设为 true 以启用答案语义相似度信号。
    use_embeddings: bool = False

    cors_origins: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
