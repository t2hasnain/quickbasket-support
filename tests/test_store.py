"""Tests for Store operations, refund rules, and tickets (R1-R18)."""

from __future__ import annotations

from copilot.store import Store, normalize_order_id


def test_normalize_order_id() -> None:
    assert normalize_order_id("QB-1001") == "QB-1001"
    assert normalize_order_id("qb1001") == "QB-1001"
    assert normalize_order_id("QB 1001") == "QB-1001"
    assert normalize_order_id("#qb-1001") == "QB-1001"
    assert normalize_order_id("  #qb 1001 ") == "QB-1001"
    assert normalize_order_id("INVALID-12") is None
    assert normalize_order_id("") is None


def test_get_order_and_masking() -> None:
    store = Store(today="2026-12-21")
    order = store.get_order("qb1001")
    assert order is not None
    assert order["order_id"] == "QB-1001"
    assert "*****" in order["phone"]
    assert len(order["items"]) >= 1
    assert store.get_order("QB-9999") is None


def test_find_products() -> None:
    store = Store(today="2026-12-21")
    assert store.find_products("") == []
    results = store.find_products("milk")
    assert 1 <= len(results) <= 5
    assert all("sku" in r and "price" in r and "in_stock" in r for r in results)


def test_refund_rules_and_issuance() -> None:
    store = Store(today="2026-12-21")
    # Find a delivered order from data
    delivered = None
    pending = None
    for idx in range(1001, 1026):
        o = store.get_order(f"QB-{idx}")
        if o and o["status"] == "delivered" and not delivered:
            delivered = o
        if o and o["status"] != "delivered" and not pending:
            pending = o

    assert delivered is not None
    if pending:
        res = store.check_refund(pending["order_id"], pending["items"][0]["sku"], "damaged")
        assert res["eligible"] is False
        assert res["amount"] == 0

    # Invalid reason does not consume RF number
    bad = store.issue_refund(delivered["order_id"], delivered["items"][0]["sku"], "not_a_reason")
    assert bad["ok"] is False
    assert store.list_refunds() == []


def test_create_ticket_and_isolation() -> None:
    store_a = Store(today="2026-12-21")
    store_b = Store(today="2026-12-21")

    bad_summary = store_a.create_ticket("", "other", "low")
    assert bad_summary["ok"] is False

    bad_order = store_a.create_ticket("Missing item", "complaint", "high", order_id="QB-9999")
    assert bad_order["ok"] is False

    ok = store_a.create_ticket("Late delivery", "delivery_problem", "normal", order_id="qb1001")
    assert ok == {"ok": True, "ticket_id": "T-0001"}
    assert len(store_a.list_tickets()) == 1
    assert store_b.list_tickets() == []
