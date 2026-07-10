from __future__ import annotations

import hashlib
import math
import re

from app.core.config import settings


class FakeEmbeddingService:
    """Deterministic lightweight embeddings for tests (no model download)."""

    _token_pattern = re.compile(r"[a-z0-9]+")

    def encode_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._vectorize(text) for text in texts]

    def encode_query(self, query: str) -> list[float]:
        return self._vectorize(query)

    def _vectorize(self, text: str) -> list[float]:
        vector = [0.0] * settings.embedding_dimension
        tokens = self._token_pattern.findall(text.lower())
        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % settings.embedding_dimension
            vector[index] += 1.0

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]
