"""Setup tests for configuration, data loading, and fake model agent (S7)."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import AIMessage

from copilot.agent import build_agent
from copilot.config import store_today
from copilot.store import Store
from tests.fakes import FakeToolChatModel


def test_data_files_load() -> None:
    data_dir = Path("data")
    orders = json.loads((data_dir / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((data_dir / "products.json").read_text(encoding="utf-8"))
    assert len(orders) == 25
    assert len(products) == 20


def test_store_today_from_env(monkeypatch) -> None:
    monkeypatch.setenv("STORE_TODAY", "2026-12-21")
    assert store_today() == "2026-12-21"


def test_fake_model_in_agent_calls_one_tool(tmp_path: Path) -> None:
    fake = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "get_order",
                        "args": {"order_id": "qb1001"},
                        "id": "call_1",
                    }
                ],
            ),
            AIMessage(content="Order QB-1001 was delivered."),
        ]
    )
    store = Store(today="2026-12-21")
    agent = build_agent(fake, store, log_path=str(tmp_path / "copilot.jsonl"))
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Where is qb1001?"}]},
        config={"configurable": {"thread_id": "setup-test"}},
    )
    assert len(fake.calls) == 2
    assert "QB-1001" in result["messages"][-1].content


def test_ci_workflow_yaml_exists_and_has_no_secrets() -> None:
    wf = Path(".github/workflows/tests.yml")
    assert wf.exists()
    text = wf.read_text(encoding="utf-8")
    assert "pytest" in text
    assert "secrets." not in text
    assert "AIza" not in text
    assert "gsk_" not in text
