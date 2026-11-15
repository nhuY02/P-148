"""Embedding provider boundary for RAG content."""

from __future__ import annotations

import hashlib
import logging
import os

import numpy as np

from app.config import get_settings
from app.rag.normalization import normalized_tokens

EMBEDDING_DIM = 1536


class EmbeddingService:
    """Provides vector embeddings for texts with OpenAI or deterministic fallback."""

    def __init__(self, model: str = "text-embedding-3-small") -> None:
        self.model = model
        self.settings = get_settings()
        self.degraded = False

    def _fallback_embed(self, text: str) -> list[float]:
        """Generate deterministic normalized vector using hash-based projection."""
        vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
        words = normalized_tokens(text)
        if not words:
            vec[0] = 1.0
            return vec.tolist()

        for i, word in enumerate(words):
            # Generate multiple hash points per token for rich semantic dispersion
            h1 = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
            h2 = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16)

            idx1 = h1 % EMBEDDING_DIM
            idx2 = h2 % EMBEDDING_DIM

            vec[idx1] += 1.0 / (i + 1) ** 0.5
            vec[idx2] += 0.5 / (i + 1) ** 0.5

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def get_embedding(self, text: str) -> list[float]:
        """Get embedding vector for a single text."""
        api_key = os.getenv("OPENAI_API_KEY") or self.settings.openai_api_key
        base_url = os.getenv("OPENAI_BASE_URL") or self.settings.openai_base_url
        if not self.degraded and api_key and api_key.startswith("sk-") and len(api_key) > 20:
            try:
                from openai import OpenAI

                client_options = {"api_key": api_key, "timeout": 10, "max_retries": 0}
                if base_url:
                    client_options["base_url"] = base_url.rstrip("/")
                client = OpenAI(**client_options)
                response = client.embeddings.create(model=self.model, input=text)
                return response.data[0].embedding
            except Exception as exc:
                logging.getLogger(__name__).warning("embedding_fallback_used type=%s", type(exc).__name__)
        self.degraded = True
        logging.getLogger(__name__).info("embedding_mode=hash confidence=degraded")
        return self._fallback_embed(text)

    def get_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Get a corpus batch in one provider request, or use local fallback vectors."""
        api_key = os.getenv("OPENAI_API_KEY") or self.settings.openai_api_key
        base_url = os.getenv("OPENAI_BASE_URL") or self.settings.openai_base_url
        if not self.degraded and api_key and api_key.startswith("sk-") and len(api_key) > 20:
            try:
                from openai import OpenAI

                client_options = {"api_key": api_key, "timeout": 10, "max_retries": 0}
                if base_url:
                    client_options["base_url"] = base_url.rstrip("/")
                client = OpenAI(**client_options)
                response = client.embeddings.create(model=self.model, input=texts)
                ordered = sorted(response.data, key=lambda item: item.index)
                return [item.embedding for item in ordered]
            except Exception as exc:
                logging.getLogger(__name__).warning("embedding_fallback_used type=%s", type(exc).__name__)
        self.degraded = True
        logging.getLogger(__name__).info("embedding_mode=hash confidence=degraded")
        return [self._fallback_embed(text) for text in texts]


embedding_service = EmbeddingService()
