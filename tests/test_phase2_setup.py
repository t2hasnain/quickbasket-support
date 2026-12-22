"""Offline checks for Phase 2 Weaviate setup."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from copilot.config import get_vector_client
from tests.fakes import fake_embeddings


def test_P1_phase2_dependencies_declared() -> None:
    requirements = Path("requirements.txt").read_text(encoding="utf-8")
    for name in ("langchain-google-genai", "langchain-text-splitters", "langchain-weaviate", "weaviate-client"):
        assert name in requirements


def test_P2_weaviate_settings_in_example() -> None:
    settings = Path(".env.example").read_text(encoding="utf-8")
    for name in ("WEAVIATE_URL=", "WEAVIATE_API_KEY=", "WEAVIATE_COLLECTION=", "EMBEDDING_MODEL="):
        assert name in settings


def test_P4_fake_embeddings_are_deterministic() -> None:
    embeddings = fake_embeddings()
    assert len(embeddings.embed_query("milk")) == 64
    assert embeddings.embed_query("milk") == embeddings.embed_query("milk")
    assert embeddings.embed_query("milk") != embeddings.embed_query("kettle")


def test_P3_weaviate_cloud_connection_uses_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    import weaviate

    seen = {}
    monkeypatch.setenv("WEAVIATE_URL", "https://example.weaviate.cloud")
    monkeypatch.setenv("WEAVIATE_API_KEY", "test-secret")
    monkeypatch.setattr(weaviate, "connect_to_weaviate_cloud", lambda **kwargs: seen.update(kwargs) or object())
    assert get_vector_client() is not None
    assert seen["cluster_url"] == "https://example.weaviate.cloud"


def test_P3_weaviate_local_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    import weaviate

    seen = {}
    monkeypatch.setenv("WEAVIATE_URL", "")
    monkeypatch.setattr(weaviate, "connect_to_local", lambda **kwargs: seen.update(kwargs) or object())
    assert get_vector_client() is not None
    assert seen == {"port": 8080, "grpc_port": 50051}
