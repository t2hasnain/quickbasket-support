"""Offline tests for Feature 8: Phase 2 rate limits (G15-G16) and evals (E1-E2)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.customer_agent import load_customers
from copilot.knowledge import HelpSearch, build_index
from copilot.store import Store
from copilot.tickets import TicketDesk
from evals.phase2_evals import run_phase2_evals
from tests.fakes import FakeToolChatModel, FakeWeaviateClient, fake_embeddings


def _make_search() -> HelpSearch:
    client = FakeWeaviateClient()
    emb = fake_embeddings()
    build_index(client, emb, collection="QuickBasketHelp", folder="data/help")
    return HelpSearch(client, emb, collection="QuickBasketHelp", min_score=0.0)


def test_G15_login_brute_force_returns_429_after_five_failures(tmp_path: Path):
    app = create_app(
        model=FakeToolChatModel(responses=["ok"]),
        store=Store(data_dir="data"),
        desk=TicketDesk(db_path=tmp_path / "tickets.db"),
        search=_make_search(),
        customers=load_customers("data/customers.json"),
        log_path=tmp_path / "api.jsonl",
    )
    client = TestClient(app)

    for _ in range(5):
        res = client.post("/api/login", json={"customer_id": "C-101", "last4": "0000"})
        assert res.status_code == 401

    locked = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    assert locked.status_code == 429

    # Different customer is not affected
    other = client.post("/api/login", json={"customer_id": "C-102", "last4": "5678"})
    assert other.status_code == 200


def test_G16_chat_rate_limit_returns_429_after_20_requests(tmp_path: Path):
    app = create_app(
        model=FakeToolChatModel(responses=[f"reply-{i}" for i in range(25)]),
        store=Store(data_dir="data"),
        desk=TicketDesk(db_path=tmp_path / "tickets.db"),
        search=_make_search(),
        customers=load_customers("data/customers.json"),
        log_path=tmp_path / "api.jsonl",
    )
    client = TestClient(app)
    token = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(20):
        res = client.post("/api/chat", headers=headers, json={"chat_id": "c1", "message": f"hi {i}"})
        assert res.status_code == 200

    limited = client.post("/api/chat", headers=headers, json={"chat_id": "c1", "message": "hi 20"})
    assert limited.status_code == 429


def test_E1_E2_phase2_evals_pass_offline_and_write_report(tmp_path: Path):
    out_file = tmp_path / "phase2_results.md"
    summary = run_phase2_evals(output_path=out_file)
    assert summary["rag_passed"] == summary["rag_total"]
    assert summary["isolation_passed"] == summary["isolation_total"]
    assert summary["refund_passed"] == summary["refund_total"]
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "Phase 2 Evaluation Results" in content
