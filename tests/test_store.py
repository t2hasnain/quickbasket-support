"""Tests for Store operations, privacy masking, refund rules, and tickets (R1-R18)."""

from __future__ import annotations

from copilot.store import Store, normalize_order_id


def test_R1a_normalize_order_id_valid_variants() -> None:
    assert normalize_order_id("QB-1001") == "QB-1001"
    assert normalize_order_id("qb1001") == "QB-1001"
    assert normalize_order_id("QB 1001") == "QB-1001"
    assert normalize_order_id("#qb-1001") == "QB-1001"
    assert normalize_order_id("  #qb 1001 ") == "QB-1001"


def test_R1b_normalize_order_id_invalid_returns_none() -> None:
    assert normalize_order_id("INVALID-12") is None
    assert normalize_order_id("QB-100") is None
    assert normalize_order_id("") is None


def test_R2a_get_order_returns_details_or_none() -> None:
    store = Store(today="2026-12-21")
    order = store.get_order("qb1001")
    assert order is not None
    assert order["order_id"] == "QB-1001"
    assert order["status"] == "delivered"
    assert order["delivery_fee"] == 150
    assert order["total"] == 3020
    assert len(order["items"]) == 2
    assert store.get_order("QB-9999") is None


def test_R3a_get_order_masks_phone() -> None:
    store = Store(today="2026-12-21")
    order = store.get_order("QB-1001")
    assert order is not None
    assert order["phone"] == "0300-*****67"


def test_R4a_get_order_masks_note_pii_qb1018() -> None:
    store = Store(today="2026-12-21")
    order = store.get_order("QB-1018")
    assert order is not None
    assert "[PHONE]" in order["note"]
    assert "0333-7654321" not in order["note"]


def test_R6a_find_products_matches_and_empty() -> None:
    store = Store(today="2026-12-21")
    assert store.find_products("") == []
    assert store.find_products("   ") == []
    results = store.find_products("milk")
    assert 1 <= len(results) <= 5
    assert all(
        {"sku", "name", "category", "price", "in_stock"} <= set(r.keys())
        for r in results
    )
    by_sku = store.find_products("e-401")
    assert len(by_sku) == 1
    assert by_sku[0]["sku"] == "E-401"


def test_R7a_check_refund_refuses_non_delivered() -> None:
    store = Store(today="2026-12-21")
    res = store.check_refund("QB-1005", "G-202", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R8a_check_refund_refuses_missing_sku() -> None:
    store = Store(today="2026-12-21")
    res = store.check_refund("QB-1001", "E-401", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R9a_check_refund_reason_normalization_and_invalid() -> None:
    store = Store(today="2026-12-21")
    ok = store.check_refund("QB-1003", "e-401", "Not Working")
    assert ok["eligible"] is True
    assert ok["amount"] == 6500

    bad = store.check_refund("QB-1003", "E-401", "dont_like")
    assert bad["eligible"] is False
    assert bad["amount"] == 0


def test_R10a_check_refund_category_reason_matrix() -> None:
    store = Store(today="2026-12-21")
    fresh_changed = store.check_refund("QB-1001", "F-102", "changed_mind")
    assert fresh_changed["eligible"] is False
    assert fresh_changed["amount"] == 0

    elec_not_working = store.check_refund("QB-1003", "E-401", "not_working")
    assert elec_not_working["eligible"] is True
    assert elec_not_working["amount"] == 6500


def test_R11a_fresh_day_1_is_eligible() -> None:
    store = Store(today="2026-12-21")
    # QB-1001 delivered 2026-12-20 -> day 1 for fresh F-102 (qty 2 * 260 = 520)
    res = store.check_refund("QB-1001", "F-102", "expired")
    assert res["eligible"] is True
    assert res["amount"] == 520


def test_R11b_fresh_day_2_is_too_late() -> None:
    store = Store(today="2026-12-21")
    # QB-1002 delivered 2026-12-19 -> day 2 for fresh F-104
    res = store.check_refund("QB-1002", "F-104", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R11c_non_fresh_day_7_is_eligible() -> None:
    store = Store(today="2026-12-21")
    # QB-1003 delivered 2026-12-14 -> day 7 for electronics E-401
    res = store.check_refund("QB-1003", "E-401", "damaged")
    assert res["eligible"] is True
    assert res["amount"] == 6500


def test_R11d_non_fresh_day_8_is_too_late() -> None:
    store = Store(today="2026-12-21")
    # QB-1004 delivered 2026-12-13 -> day 8 for household H-301
    res = store.check_refund("QB-1004", "H-301", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R12a_refund_excludes_delivery_fee() -> None:
    store = Store(today="2026-12-21")
    # QB-1002 has G-203 (qty 3 * 340 = 1020) + delivery_fee 150
    res = store.check_refund("QB-1002", "G-203", "changed_mind")
    assert res["eligible"] is True
    assert res["amount"] == 1020


def test_R13a_item_cannot_be_refunded_twice() -> None:
    store = Store(today="2026-12-21")
    first = store.issue_refund("QB-1003", "E-401", "damaged")
    assert first == {"ok": True, "refund_id": "RF-0001", "amount": 6500}

    second = store.issue_refund("QB-1003", "E-401", "damaged")
    assert second["ok"] is False
    assert len(store.list_refunds()) == 1


def test_R14a_refused_refund_uses_no_number() -> None:
    store = Store(today="2026-12-21")
    refused = store.issue_refund("QB-1004", "H-301", "damaged")
    assert refused["ok"] is False
    assert store.list_refunds() == []

    accepted = store.issue_refund("QB-1003", "E-401", "damaged")
    assert accepted == {"ok": True, "refund_id": "RF-0001", "amount": 6500}


def test_R15a_ticket_requires_valid_summary_and_existing_order() -> None:
    store = Store(today="2026-12-21")
    assert store.create_ticket("", "other", "low")["ok"] is False
    assert store.create_ticket("x" * 201, "other", "low")["ok"] is False
    assert store.create_ticket("Missing item", "complaint", "high", order_id="QB-9999")["ok"] is False
    assert store.list_tickets() == []


def test_R16a_ticket_validates_category_and_priority() -> None:
    store = Store(today="2026-12-21")
    assert store.create_ticket("Help", "billing", "low")["ok"] is False
    assert store.create_ticket("Help", "other", "critical")["ok"] is False
    assert store.list_tickets() == []


def test_R17a_ticket_numbers_are_sequential() -> None:
    store = Store(today="2026-12-21")
    t1 = store.create_ticket("Late delivery", "delivery_problem", "normal", order_id="qb1001")
    t2 = store.create_ticket("Broken kettle", "complaint", "high", order_id="QB-1003")
    assert t1 == {"ok": True, "ticket_id": "T-0001"}
    assert t2 == {"ok": True, "ticket_id": "T-0002"}


def test_R18a_stores_keep_separate_tickets_and_refunds() -> None:
    store_a = Store(today="2026-12-21")
    store_b = Store(today="2026-12-21")

    store_a.create_ticket("Late delivery", "delivery_problem", "normal", order_id="QB-1001")
    store_a.issue_refund("QB-1003", "E-401", "damaged")

    assert len(store_a.list_tickets()) == 1
    assert len(store_a.list_refunds()) == 1
    assert store_b.list_tickets() == []
    assert store_b.list_refunds() == []
