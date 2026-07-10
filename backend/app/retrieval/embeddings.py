from __future__ import annotations

import logging
from typing import Protocol

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingBackend(Protocol):
    def encode_texts(self, texts: list[str]) -> list[list[float]]: ...

    def encode_query(self, query: str) -> list[float]: ...


class SentenceTransformerEmbeddingService:
    def __init__(self) -> None:
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", settings.embedding_model)
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    def encode_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._get_model()
        vectors = model.encode(
            texts,
            batch_size=settings.embedding_batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [vector.tolist() for vector in vectors]

    def encode_query(self, query: str) -> list[float]:
        return self.encode_texts([query])[0]


embedding_service: EmbeddingBackend = SentenceTransformerEmbeddingService()
