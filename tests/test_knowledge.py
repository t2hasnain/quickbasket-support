"""Offline tests for Feature 4: Help center knowledge base (K1-K8)."""

from __future__ import annotations

from pathlib import Path

from langchain_core.embeddings import Embeddings

from copilot.knowledge import HelpSearch, build_index, load_help_pages, split_pages
from tests.fakes import FakeWeaviateClient, fake_embeddings


class _KeywordEmbeddings(Embeddings):
    """Deterministic offline embeddings that give high cosine similarity for shared terms."""

    _TERMS = (
        "delivery",
        "fee",
        "free",
        "refund",
        "damage",
        "milk",
        "cancel",
        "payment",
        "jazzcash",
        "easypaisa",
        "order",
        "hour",
        "window",
        "karachi",
    )

    def _encode(self, text: str) -> list[float]:
        lowered = text.lower()
        return [1.0 if term in lowered else 0.0 for term in self._TERMS]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._encode(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._encode(text)


def test_K1_load_help_pages():
    pages = load_help_pages(Path("data/help"))
    assert len(pages) == 20
    for doc in pages:
        assert doc.metadata["file"].endswith(".md")
        assert doc.metadata["title"]
        assert doc.page_content.strip()


def test_K2_split_pages_respects_max_chars_and_metadata():
    pages = load_help_pages(Path("data/help"))
    chunks = split_pages(pages, max_chars=800)
    assert len(chunks) >= len(pages)
    for chunk in chunks:
        assert len(chunk.page_content) <= 800
        assert chunk.metadata["file"].endswith(".md")
        assert chunk.metadata["title"]
        assert "heading" in chunk.metadata
        assert chunk.metadata["source"].startswith(chunk.metadata["title"])


def test_K3_build_index_populates_fake_weaviate():
    client = FakeWeaviateClient()
    stats = build_index(
        client,
        fake_embeddings(),
        collection="QuickBasketHelp",
        folder=Path("data/help"),
    )
    assert stats["pages"] == 20
    assert stats["chunks"] >= 20
    assert client.collections.exists("QuickBasketHelp")


def test_K4_build_index_replaces_existing_without_duplicates():
    client = FakeWeaviateClient()
    emb = fake_embeddings()
    first = build_index(client, emb, collection="QuickBasketHelp", folder="data/help")
    second = build_index(client, emb, collection="QuickBasketHelp", folder="data/help")
    assert first == second
    assert len(client._store["QuickBasketHelp"]) == second["chunks"]


def test_K5_help_search_returns_top_three_sorted():
    client = FakeWeaviateClient()
    emb = _KeywordEmbeddings()
    build_index(client, emb, collection="QuickBasketHelp", folder="data/help")

    searcher = HelpSearch(client, emb, collection="QuickBasketHelp", min_score=0.6)
    res = searcher.search("delivery fee karachi")
    assert res["found"] is True
    assert res["error"] is None
    assert 1 <= len(res["results"]) <= 3
    scores = [item["score"] for item in res["results"]]
    assert scores == sorted(scores, reverse=True)
    for item in res["results"]:
        assert item["text"]
        assert item["source"]
        assert item["file"].endswith(".md")
        assert item["score"] >= 0.6


def test_K6_help_search_below_min_score_returns_not_found():
    client = FakeWeaviateClient()
    emb = _KeywordEmbeddings()
    build_index(client, emb, collection="QuickBasketHelp", folder="data/help")

    searcher = HelpSearch(client, emb, collection="QuickBasketHelp", min_score=0.6)
    res = searcher.search("quantum astrophysics mars rover")
    assert res["found"] is False
    assert res["results"] == []
    assert res["error"] is None


def test_K7_help_search_empty_query_returns_not_found():
    client = FakeWeaviateClient(should_fail=True)
    searcher = HelpSearch(client, fake_embeddings(), collection="QuickBasketHelp")
    res = searcher.search("   ")
    assert res == {"found": False, "results": [], "error": None}


def test_K8_help_search_handles_client_error_gracefully():
    client = FakeWeaviateClient(should_fail=True)
    searcher = HelpSearch(client, fake_embeddings(), collection="QuickBasketHelp")
    res = searcher.search("delivery fee")
    assert res["found"] is False
    assert res["results"] == []
    assert res["error"] is not None
    assert "Simulated Weaviate connection failure" in res["error"]
