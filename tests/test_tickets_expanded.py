"""Expanded TicketDesk tests to satisfy >= 12 ticket test cases (T1-T12)."""

from __future__ import annotations

from pathlib import Path

from copilot.store import Store
from copilot.tickets import (
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)


def test_T1_in_memory_ticket_desk_works_across_calls():
    desk = TicketDesk(":memory:")
    t = desk.create("C-101", "not_found", "Cannot find delivery rule")
    assert t["ok"] is True
    assert desk.get(t["ticket_id"]) is not None
    assert len(desk.for_customer("C-101")) == 1


def test_T4_detect_handover_priority_safety_over_legal_over_human():
    assert detect_handover("This burnt me and I will call my lawyer and a human") == "safety"
    assert detect_handover("I will sue in consumer court, let me speak to a manager") == "legal"
    assert detect_handover("Let me talk to a real person") == "asked_for_human"
    assert detect_handover("How much is milk?") is None


def test_T7_duplicate_open_ticket_reused_with_note():
    desk = TicketDesk(":memory:")
    first = desk.create("C-101", "asked_for_human", "First message", order_id="QB-1001")
    second = desk.create("C-101", "asked_for_human", "Second message", order_id="QB-1001")
    assert first["existing"] is False
    assert second["existing"] is True
    assert second["ticket_id"] == first["ticket_id"]
    full = desk.get(first["ticket_id"])
    assert "Second message" in full["internal_note"]


def test_T11_open_tickets_sorted_urgent_first_then_oldest():
    desk = TicketDesk(":memory:")
    t_norm = desk.create("C-101", "not_found", "Normal 1")
    t_urg = desk.create("C-102", "safety", "Urgent safety")
    t_high = desk.create("C-103", "legal", "High legal")
    ordered = [t["ticket_id"] for t in desk.open_tickets()]
    assert ordered == [t_urg["ticket_id"], t_high["ticket_id"], t_norm["ticket_id"]]


def test_T3_T12_status_moves_reply_and_refund_approval(tmp_path: Path):
    db = tmp_path / "app.db"
    store = Store(data_dir="data", today="2026-12-21", db_path=db)
    desk = TicketDesk(db_path=db)

    t1 = desk.create(
        "C-101",
        "refund_review",
        "Refund milk",
        order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )
    assert desk.reply(t1["ticket_id"], "Checking now")["status"] == "waiting_on_customer"
    assert desk.set_status(t1["ticket_id"], "in_progress")["ok"] is True
    paid = approve_refund_ticket(desk, store, t1["ticket_id"])
    assert paid["ok"] is True

    # Closed ticket cannot move back to in_progress
    assert desk.set_status(t1["ticket_id"], "closed")["ok"] is True
    assert desk.set_status(t1["ticket_id"], "in_progress")["ok"] is False

    t2 = desk.create("C-103", "refund_review", "Refund kettle", order_id="QB-1003")
    rej = reject_refund_ticket(desk, t2["ticket_id"], "Outside policy")
    assert rej["ok"] is True
    assert desk.for_customer("C-103")[0]["staff_reply"] == "Outside policy"
