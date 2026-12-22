"""Offline tests for Feature 6: SQLite TicketDesk, auto-refunds, and staff handover (T1-T8)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.customer_agent import load_customers
from copilot.knowledge import HelpSearch, build_index
from copilot.store import Store
from copilot.tickets import TicketDesk
from tests.fakes import FakeToolChatModel, FakeWeaviateClient, fake_embeddings


def _make_search() -> HelpSearch:
    client = FakeWeaviateClient()
    emb = fake_embeddings()
    build_index(client, emb, collection="QuickBasketHelp", folder="data/help")
    return HelpSearch(client, emb, collection="QuickBasketHelp", min_score=0.0)


def test_T1_sqlite_persists_across_desk_restarts(tmp_path: Path):
    db = tmp_path / "tickets.db"
    desk1 = TicketDesk(db_path=db)
    created = desk1.create_ticket("C-101", "Missing milk", "delivery_problem", "normal", "QB-1001")
    assert created["ticket_id"] == "T-0001"
    assert created["status"] == "open"

    desk2 = TicketDesk(db_path=db)
    rows = desk2.list_customer_tickets("C-101")
    assert len(rows) == 1
    assert rows[0]["ticket_id"] == "T-0001"
    assert rows[0]["summary"] == "Missing milk"


def test_T2_T3_sequential_ids_and_customer_isolation(tmp_path: Path):
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    t1 = desk.create_ticket("C-101", "First issue", order_id="QB-1001")
    t2 = desk.create_ticket("C-103", "Second issue", order_id="QB-1003")
    assert t1["ticket_id"] == "T-0001"
    assert t2["ticket_id"] == "T-0002"

    c101 = desk.list_customer_tickets("C-101")
    assert [t["ticket_id"] for t in c101] == ["T-0001"]


def test_T4a_small_refund_up_to_1000_auto_approved(tmp_path: Path):
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    res = desk.request_refund("C-101", "QB-1001", "F-101", "damaged", 450)
    assert res["status"] == "refunded"
    assert res["amount"] == 450
    assert res["refund_id"].startswith("R-")
    assert desk.list_customer_tickets("C-101") == []


def test_T4b_large_refund_over_1000_escalates_to_staff_ticket(tmp_path: Path):
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    res = desk.request_refund("C-105", "QB-1005", "G-202", "damaged", 2900)
    assert res["status"] == "waiting_for_staff"
    assert res["ticket_id"] == "T-0001"

    tickets = desk.list_customer_tickets("C-105")
    assert len(tickets) == 1
    assert tickets[0]["status"] == "waiting_for_staff"
    assert tickets[0]["priority"] == "high"
    assert tickets[0]["category"] == "refund"


def test_T5_duplicate_refund_for_same_order_and_sku_refused(tmp_path: Path):
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    first = desk.request_refund("C-101", "QB-1001", "F-101", "damaged", 450)
    assert first["status"] == "refunded"

    second = desk.request_refund("C-101", "QB-1001", "F-101", "damaged", 450)
    assert second["status"] == "refused"


def test_T6_staff_list_and_status_update(tmp_path: Path):
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    t1 = desk.create_ticket("C-101", "Order late", "delivery_problem", "high", "QB-1001")
    desk.create_ticket("C-103", "Wrong item", "delivery_problem", "normal", "QB-1003")

    updated = desk.update_ticket_status(t1["ticket_id"], "resolved", staff_note="Rider dispatched")
    assert updated["status"] == "resolved"
    assert updated["staff_note"] == "Rider dispatched"

    open_rows = desk.list_all_tickets(status="open")
    assert len(open_rows) == 1
    assert open_rows[0]["customer_id"] == "C-103"

    with pytest.raises(ValueError):
        desk.update_ticket_status("T-9999", "resolved")


def test_T7_staff_decide_refund_approve_and_reject(tmp_path: Path):
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    esc1 = desk.request_refund("C-105", "QB-1005", "G-202", "damaged", 2900)
    esc2 = desk.request_refund("C-103", "QB-1003", "E-401", "not_working", 4500)

    approved = desk.decide_refund_ticket(esc1["ticket_id"], approve=True, staff_note="Photo verified")
    assert approved["status"] == "resolved"
    assert approved["refund_status"] == "refunded"

    rejected = desk.decide_refund_ticket(esc2["ticket_id"], approve=False, staff_note="Out of warranty")
    assert rejected["status"] == "closed"
    assert rejected["refund_status"] == "rejected"


def test_T8_api_uses_sqlite_desk_and_protects_staff_routes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("STAFF_API_KEY", "staff-secret-123")
    desk = TicketDesk(db_path=tmp_path / "tickets.db")
    desk.request_refund("C-105", "QB-1005", "G-202", "damaged", 2900)

    app = create_app(
        model=FakeToolChatModel(responses=["ok"]),
        store=Store(data_dir="data"),
        desk=desk,
        search=_make_search(),
        customers=load_customers("data/customers.json"),
        log_path=tmp_path / "api.jsonl",
    )
    client = TestClient(app)

    assert client.get("/api/staff/tickets").status_code == 401
    assert client.get("/api/staff/tickets", headers={"X-Staff-Key": "wrong"}).status_code == 401

    staff_headers = {"X-Staff-Key": "staff-secret-123"}
    list_res = client.get("/api/staff/tickets", headers=staff_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()["tickets"]) == 1

    decide_res = client.post(
        "/api/staff/tickets/T-0001/decide",
        headers=staff_headers,
        json={"approve": True, "staff_note": "Approved"},
    )
    assert decide_res.status_code == 200
    assert decide_res.json()["status"] == "resolved"
    assert decide_res.json()["refund_status"] == "refunded"
