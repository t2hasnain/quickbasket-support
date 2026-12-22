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
