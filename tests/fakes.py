"""Offline fake chat model for unit and integration tests (S6)."""

from __future__ import annotations

from typing import Any, Iterator

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda


def fake_embeddings():
    """Return deterministic embeddings for offline retrieval tests."""
    from langchain_core.embeddings import DeterministicFakeEmbedding

    return DeterministicFakeEmbedding(size=64)


class FakeToolChatModel(BaseChatModel):
    """Deterministic fake chat model that scripts text or tool-call replies."""

    responses: list[Any]
    structured_responses: list[Any] = []
    calls: list[list[BaseMessage]] = []
    bound_tools: list[Any] = []
    _index: int = 0
    _structured_index: int = 0

    @property
    def _llm_type(self) -> str:
        return "fake-tool-chat-model"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.calls.append(list(messages))
        if self._index < len(self.responses):
            item = self.responses[self._index]
            self._index += 1
        else:
            item = AIMessage(content="(no more scripted responses)")

        msg = item if isinstance(item, AIMessage) else AIMessage(content=str(item))
        return ChatResult(generations=[ChatGeneration(message=msg)])

    def bind_tools(
        self,
        tools: Any,
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> FakeToolChatModel:
        self.bound_tools = list(tools)
        return self

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        def _run(input_val: Any) -> Any:
            self.calls.append(
                list(input_val) if isinstance(input_val, list) else [input_val]
            )
            if self._structured_index < len(self.structured_responses):
                res = self.structured_responses[self._structured_index]
                self._structured_index += 1
                return res
            raise ValueError("No more scripted structured responses.")

        return RunnableLambda(_run)


class _FakeCollections:
    def __init__(self, owner: "FakeWeaviateClient") -> None:
        self._owner = owner

    def exists(self, name: str) -> bool:
        return name in self._owner._store

    def delete(self, name: str) -> None:
        self._owner._store.pop(name, None)


class FakeWeaviateClient:
    """In-memory fake Weaviate client for offline knowledge base tests."""

    is_fake: bool = True

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self._store: dict[str, list[tuple[Any, list[float]]]] = {}
        self.collections = _FakeCollections(self)

    def is_ready(self) -> bool:
        return not self.should_fail

    def close(self) -> None:
        return None

    def upsert_chunks(
        self, collection: str, docs: list[Any], vectors: list[list[float]]
    ) -> None:
        if self.should_fail:
            raise RuntimeError("Simulated Weaviate connection failure")
        self._store[collection] = list(zip(docs, vectors))

    def similarity_search_with_scores(
        self, collection: str, query_vector: list[float], k: int = 3
    ) -> list[tuple[Any, float]]:
        if self.should_fail:
            raise RuntimeError("Simulated Weaviate connection failure")
        items = self._store.get(collection, [])
        if not items:
            return []

        def _cosine(a: list[float], b: list[float]) -> float:
            dot = sum(x * y for x, y in zip(a, b))
            na = sum(x * x for x in a) ** 0.5
            nb = sum(y * y for y in b) ** 0.5
            if na == 0.0 or nb == 0.0:
                return 0.0
            return dot / (na * nb)

        scored = [(doc, _cosine(query_vector, vec)) for doc, vec in items]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:k]
