"""Tests for support chat agent, tools, memory, and error handling (R24-R29, L5)."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import AIMessage, SystemMessage

from copilot.agent import TOOL_NAMES, build_agent, build_system_prompt
from copilot.store import Store
from tests.fakes import FakeToolChatModel


def test_R24a_agent_has_exact_five_tools(tmp_path: Path) -> None:
    assert TOOL_NAMES == [
        "get_order",
        "find_products",
        "check_refund",
        "issue_refund",
        "create_ticket",
    ]
    fake = FakeToolChatModel(responses=["Hello"])
    store = Store(today="2026-12-21")
    agent = build_agent(fake, store, log_path=str(tmp_path / "copilot.jsonl"))
    agent.invoke(
        {"messages": [{"role": "user", "content": "Hi"}]},
        config={"configurable": {"thread_id": "t-tools"}},
    )
    bound_names = [t.name for t in fake.bound_tools]
    assert bound_names == TOOL_NAMES


def test_R25a_system_prompt_includes_policies_and_rules() -> None:
    prompt = build_system_prompt(today="2026-12-21")
    assert "2026-12-21" in prompt
    assert "QuickBasket" in prompt
    assert "9:00 AM to 9:00 PM" in prompt
    assert "English, Urdu" in prompt or "Roman Urdu" in prompt


def test_R26a_memory_persists_per_thread_and_isolates_threads(tmp_path: Path) -> None:
    fake = FakeToolChatModel(
        responses=[
            AIMessage(content="Let me check QB-1005."),
            AIMessage(content="It has cooking oil and bananas."),
            AIMessage(content="Please share your order ID."),
        ]
    )
    store = Store(today="2026-12-21")
    agent = build_agent(fake, store, log_path=str(tmp_path / "copilot.jsonl"))

    agent.invoke(
        {"messages": [{"role": "user", "content": "Where is QB-1005?"}]},
        config={"configurable": {"thread_id": "thread-A"}},
    )
    agent.invoke(
        {"messages": [{"role": "user", "content": "And what was in it?"}]},
        config={"configurable": {"thread_id": "thread-A"}},
    )
    agent.invoke(
        {"messages": [{"role": "user", "content": "What was my order number?"}]},
        config={"configurable": {"thread_id": "thread-B"}},
    )

    second_call_texts = [
        m.content for m in fake.calls[1] if not isinstance(m, SystemMessage)
    ]
    assert any("QB-1005" in str(t) for t in second_call_texts)

    third_call_texts = [
        m.content for m in fake.calls[2] if not isinstance(m, SystemMessage)
    ]
    assert not any("QB-1005" in str(t) for t in third_call_texts)


def test_R28a_broken_tool_does_not_crash_and_logs_error(tmp_path: Path) -> None:
    class BrokenStore(Store):
        def get_order(self, order_id: str):
            raise RuntimeError("Database connection failed")

    fake = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "get_order",
                        "args": {"order_id": "QB-1001"},
                        "id": "call_err",
                    }
                ],
            ),
            AIMessage(content="Sorry, a tool failed. Would you like me to create a ticket?"),
        ]
    )
    log_path = tmp_path / "copilot.jsonl"
    agent = build_agent(fake, BrokenStore(today="2026-12-21"), log_path=str(log_path))
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Check QB-1001"}]},
        config={"configurable": {"thread_id": "thread-err"}},
    )

    assert "ticket" in result["messages"][-1].content.lower()
    events = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert any(e["event"] == "error" and e["level"] == "ERROR" for e in events)
    assert any(e["event"] == "tool_call" and e["ok"] is False for e in events)


def test_L5a_agent_logs_message_in_tool_call_and_message_out(tmp_path: Path) -> None:
    fake = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "find_products",
                        "args": {"query": "milk"},
                        "id": "call_prod",
                    }
                ],
            ),
            AIMessage(content="We have Fresh milk (1 litre) for Rs 260."),
        ]
    )
    log_path = tmp_path / "copilot.jsonl"
    store = Store(today="2026-12-21")
    agent = build_agent(fake, store, log_path=str(log_path))
    agent.invoke(
        {"messages": [{"role": "user", "content": "Do you sell milk? Call 0300-1234567"}]},
        config={"configurable": {"thread_id": "thread-log"}},
    )

    raw_log = log_path.read_text(encoding="utf-8")
    assert "0300-1234567" not in raw_log
    events = [json.loads(line) for line in raw_log.splitlines() if line.strip()]
    event_names = [e["event"] for e in events]
    assert "message_in" in event_names
    assert "tool_call" in event_names
    assert "message_out" in event_names

    tool_entry = next(e for e in events if e["event"] == "tool_call")
    assert tool_entry["tool"] == "find_products"
    assert tool_entry["args"] == {"query": "milk"}
    assert tool_entry["ok"] is True
    assert isinstance(tool_entry["ms"], int)
