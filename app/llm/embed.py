"""Embedding 封装（sentence-transformers / bge-zh）。

框架 04 · 3.3 向量相似度辅助信号。默认关闭（use_embeddings=False），
因为依赖 torch / sentence-transformers 较重；投喂真实资料后启用。
lazy import，避免拖慢原型启动。
"""
from __future__ import annotations

import math

_SIM_UNSET = None


class Embedder:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def encode(self, text: str) -> list[float]:
        vec = self._load().encode(text, normalize_embeddings=True)
        return vec.tolist()

    @staticmethod
    def cosine(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)


_embedder: Embedder | None = None


def get_embedder(model_name: str) -> Embedder:
    global _embedder
    if _embedder is None or _embedder.model_name != model_name:
        _embedder = Embedder(model_name)
    return _embedder
