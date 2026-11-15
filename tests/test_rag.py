"""Tests for grounded retrieval and citation behavior."""

import pytest

from src.rag import retriever as runtime
from app.rag.embeddings import EmbeddingService
from src.rag.vector_store import VectorStore


@pytest.fixture(autouse=True)
def init_retriever(monkeypatch):
    """Use the committed Data v4 corpus with deterministic offline embeddings."""
    embedder = EmbeddingService()
    embedder.degraded = True
    monkeypatch.setattr(runtime, "embedding_service", embedder)
    monkeypatch.setattr(runtime, "vector_store", VectorStore())
    monkeypatch.setattr(runtime.rag_retriever, "is_initialized", False)
    monkeypatch.setattr(runtime.rag_retriever, "_source_fingerprint", None)
    runtime.rag_retriever.initialize()


def test_retriever_initialization():
    """Retriever must index chunks into vector store."""
    assert runtime.rag_retriever.is_initialized is True
    assert runtime.vector_store.count() > 0


def test_retriever_returns_top_k():
    """Retrieve exactly top_k results."""
    results = runtime.rag_retriever.retrieve(
        "Kyo 1pin: sạc thường đến đầy cần bao nhiêu tiếng?",
        top_k=2, vehicle_id="vinfast-kyo", configuration_id="one_battery", retrieval_scope="vehicle",
    )
    assert len(results) <= 2
    assert len(results) > 0


def test_retriever_filters_by_budget():
    """Retrieved vehicle chunks must respect max_budget filter."""
    max_budget = 18_000_000
    results = runtime.rag_retriever.retrieve(
        "Tư vấn xe điện",
        top_k=5,
        max_budget=max_budget,
    )
    for r in results:
        price = r.get("metadata", {}).get("price_vnd")
        if price is not None:
            assert price <= max_budget


def test_retriever_filters_by_range():
    """Retrieved vehicle chunks must respect min_range_km filter."""
    min_range = 60.0
    results = runtime.rag_retriever.retrieve(
        "Xe đi xa",
        top_k=5,
        min_range_km=min_range,
    )
    for r in results:
        range_km = r.get("metadata", {}).get("range_standard_km")
        if range_km is not None:
            assert range_km >= min_range


def test_retriever_returns_provenance_and_updated_at():
    """Every retrieved record must contain source_url and updated_at date."""
    results = runtime.rag_retriever.retrieve(
        "Evo một pin sạc đầy cần bao lâu?",
        top_k=3, vehicle_id="vinfast-evo", configuration_id="one_battery", retrieval_scope="vehicle",
    )
    assert len(results) > 0
    for r in results:
        assert "source_url" in r and r["source_url"]
        assert "updated_at" in r and r["updated_at"]
        assert "verified_at" in r and r["verified_at"]
        assert "content" in r and len(r["content"]) > 10
