"""Tests for TECH-REQUIREMENTS-PHASE-2.md contract aliases and SQLite Store."""

from __future__ import annotations

from pathlib import Path

from copilot.store import Store
from copilot.tickets import (
    MOVES,
    REASONS,
    STATUSES,
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)


def test_store_sqlite_db_path_persists_refunds_and_tickets(tmp_path: Path):
    db = tmp_path / "store.db"
    s1 = Store(data_dir="data", today="2026-12-21", db_path=db)
    ref = s1.issue_refund("QB-1001", "F-102", "damaged")
    assert ref["ok"] is True
    tkt = s1.create_ticket("Late order", "delivery_problem", "normal", order_id="QB-1001")
    assert tkt["ok"] is True

    s2 = Store(data_dir="data", today="2026-12-21", db_path=db)
    assert len(s2.list_refunds()) == 1
    assert len(s2.list_tickets()) == 1
    # Duplicate refund blocked after restart
    dup = s2.issue_refund("QB-1001", "F-102", "damaged")
    assert dup["ok"] is False


def test_tickets_phase2_contract_methods_and_handover(tmp_path: Path):
    assert "safety" in REASONS and REASONS["safety"] == "urgent"
    assert "waiting_on_customer" in STATUSES
    assert "resolved" in MOVES["open"]

    assert detect_handover("The kettle sparked and burned") == "safety"
    assert detect_handover("I will call my lawyer") == "legal"
    assert detect_handover("Let me talk to a human agent") == "asked_for_human"
    assert detect_handover("Where is my milk?") is None

    desk = TicketDesk(db_path=tmp_path / "desk.db")
    c1 = desk.create("C-101", "safety", "Kettle sparked", order_id="QB-1001")
    assert c1["ok"] is True and c1["existing"] is False
    c1_dup = desk.create("C-101", "safety", "Follow-up note", order_id="QB-1001")
    assert c1_dup["existing"] is True and c1_dup["ticket_id"] == c1["ticket_id"]

    assert desk.get(c1["ticket_id"]) is not None
    assert len(desk.for_customer("C-101")) == 1
    assert len(desk.open_tickets()) == 1
    assert desk.reply(c1["ticket_id"], "Sending replacement")["ok"] is True
    assert desk.set_status(c1["ticket_id"], "resolved")["ok"] is True
    assert desk.set_status(c1["ticket_id"], "in_progress")["ok"] is False


def test_approve_and_reject_refund_ticket_helpers(tmp_path: Path):
    store = Store(data_dir="data", today="2026-12-21", db_path=tmp_path / "app.db")
    desk = TicketDesk(db_path=tmp_path / "app.db")
    t1 = desk.create(
        "C-101",
        "refund_review",
        "Refund damaged milk",
        order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )
    res = approve_refund_ticket(desk, store, t1["ticket_id"])
    assert res["ok"] is True and res["amount"] == 520

    t2 = desk.create("C-103", "refund_review", "Refund kettle", order_id="QB-1003")
    rej = reject_refund_ticket(desk, t2["ticket_id"], "Changed mind not covered")
    assert rej["ok"] is True and desk.get(t2["ticket_id"])["status"] == "resolved"
