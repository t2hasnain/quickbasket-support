"""Deterministic store operations, privacy masking, and refund/ticket rules."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Any, Iterator

from copilot.config import store_today
from copilot.safety import mask_pii

_ORDER_ID_RE = re.compile(r"^\s*#?\s*qb[-\s]?(\d{4})\s*$", re.IGNORECASE)

_ALLOWED_REASONS: dict[str, set[str]] = {
    "damaged": {"fresh", "grocery", "household", "electronics"},
    "wrong_item": {"fresh", "grocery", "household", "electronics"},
    "missing": {"fresh", "grocery", "household", "electronics"},
    "expired": {"fresh", "grocery"},
    "not_working": {"electronics"},
    "changed_mind": {"grocery", "household"},
}

_ALLOWED_CATEGORIES = {
    "order_status",
    "refund",
    "delivery_problem",
    "product_question",
    "complaint",
    "other",
}

_ALLOWED_PRIORITIES = {"low", "normal", "high", "urgent"}


def normalize_order_id(text: str) -> str | None:
    """Normalize order ID variations (e.g. 'qb1001', '#qb 1001') to 'QB-1001', or None."""
    if not isinstance(text, str):
        return None
    match = _ORDER_ID_RE.match(text)
    if not match:
        return None
    return f"QB-{match.group(1)}"


def _mask_phone(phone: str) -> str:
    """Mask phone number showing first 4 and last 2 digits, e.g. '0300-*****67'."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 6:
        return "[PHONE]"
    return f"{digits[:4]}-*****{digits[-2:]}"


def _normalize_reason(reason: str) -> str:
    """Normalize refund reason by lowercasing and replacing spaces/dashes with '_'."""
    return re.sub(r"[\s-]+", "_", (reason or "").strip().lower())


class Store:
    """In-memory QuickBasket store backed by JSON data files."""

    def __init__(
        self,
        data_dir: str | Path = "data",
        today: str | None = None,
        db_path: str | Path | None = None,
    ) -> None:
        self._data_dir = Path(data_dir)
        self._today = date.fromisoformat(today if today is not None else store_today())
        self._db_path = str(db_path) if db_path is not None else None

        orders_raw = json.loads(
            (self._data_dir / "orders.json").read_text(encoding="utf-8")
        )
        products_raw = json.loads(
            (self._data_dir / "products.json").read_text(encoding="utf-8")
        )

        self._orders: dict[str, dict[str, Any]] = {
            o["order_id"]: o for o in orders_raw
        }
        self._products: list[dict[str, Any]] = list(products_raw)
        self._products_by_sku: dict[str, dict[str, Any]] = {
            p["sku"].lower(): p for p in self._products
        }
        self._tickets: list[dict[str, Any]] = []
        self._refunds: list[dict[str, Any]] = []
        if self._db_path is not None:
            self._init_sqlite()

    @contextmanager
    def _sqlite_conn(self) -> Iterator[sqlite3.Connection]:
        assert self._db_path is not None
        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_sqlite(self) -> None:
        with self._sqlite_conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS store_tickets (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    order_id TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS store_refunds (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    refund_id TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    amount INTEGER NOT NULL
                )
                """
            )
            self._tickets = [
                {
                    "ticket_id": r["ticket_id"],
                    "summary": r["summary"],
                    "category": r["category"],
                    "priority": r["priority"],
                    "order_id": r["order_id"],
                }
                for r in conn.execute("SELECT * FROM store_tickets ORDER BY seq").fetchall()
            ]
            self._refunds = [
                {
                    "refund_id": r["refund_id"],
                    "order_id": r["order_id"],
                    "sku": r["sku"],
                    "reason": r["reason"],
                    "amount": r["amount"],
                }
                for r in conn.execute("SELECT * FROM store_refunds ORDER BY seq").fetchall()
            ]

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        """Look up an order by ID (any R1 format), returning masked PII."""
        norm_id = normalize_order_id(order_id)
        if not norm_id or norm_id not in self._orders:
            return None

        order = self._orders[norm_id]
        items = []
        for item in order.get("items", []):
            prod = self._products_by_sku.get(item["sku"].lower(), {})
            items.append(
                {
                    "sku": item["sku"],
                    "name": item.get("name", prod.get("name", "")),
                    "category": item.get("category", prod.get("category", "")),
                    "qty": item["qty"],
                    "price": item["price"],
                    "line_total": item["qty"] * item["price"],
                }
            )

        return {
            "order_id": order["order_id"],
            "customer_name": order["customer_name"],
            "phone": _mask_phone(order.get("phone", "")),
            "area": order["area"],
            "note": mask_pii(order.get("note", "")),
            "status": order["status"],
            "placed_on": order["placed_on"],
            "delivered_on": order.get("delivered_on"),
            "items": items,
            "delivery_fee": order["delivery_fee"],
            "total": order["total"],
        }

    def find_products(
        self,
        query: str,
        max_price: float | None = None,
    ) -> list[dict[str, Any]]:
        """Search products by partial name, SKU, or category tokens (case-insensitive, max 5)."""
        q = (query or "").strip().lower()
        if not q:
            return []

        tokens = [t for t in re.split(r"\s+", q) if t]
        matches: list[dict[str, Any]] = []
        for prod in self._products:
            if max_price is not None and prod["price"] > max_price:
                continue
            haystack = f"{prod['sku']} {prod['name']} {prod['category']}".lower()
            if q in haystack or (tokens and all(tok in haystack for tok in tokens)):
                matches.append(
                    {
                        "sku": prod["sku"],
                        "name": prod["name"],
                        "category": prod["category"],
                        "price": prod["price"],
                        "in_stock": prod["in_stock"],
                    }
                )
                if len(matches) == 5:
                    break
        return matches

    def check_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        """Check if an item line in an order is eligible for a refund (R7-R13)."""
        norm_id = normalize_order_id(order_id)
        if not norm_id or norm_id not in self._orders:
            return {"eligible": False, "amount": 0, "message": "Order not found."}

        order = self._orders[norm_id]
        if order.get("status") != "delivered":
            return {
                "eligible": False,
                "amount": 0,
                "message": "Only delivered orders can be refunded.",
            }

        target_sku = (sku or "").strip().lower()
        item = next(
            (i for i in order.get("items", []) if i["sku"].lower() == target_sku),
            None,
        )
        if not item:
            return {
                "eligible": False,
                "amount": 0,
                "message": "Item SKU not found in this order.",
            }

        norm_reason = _normalize_reason(reason)
        if norm_reason not in _ALLOWED_REASONS:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Invalid refund reason: {reason}.",
            }

        prod = self._products_by_sku.get(target_sku, {})
        category = item.get("category", prod.get("category", ""))
        if category not in _ALLOWED_REASONS[norm_reason]:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Reason '{norm_reason}' is not allowed for category '{category}'.",
            }

        delivered_on_str = order.get("delivered_on")
        if not delivered_on_str:
            return {
                "eligible": False,
                "amount": 0,
                "message": "Delivery date is missing.",
            }
        days_since = (self._today - date.fromisoformat(delivered_on_str)).days
        max_days = 1 if category == "fresh" else 7
        if days_since > max_days:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Refund window expired ({days_since} days since delivery; limit is {max_days}).",
            }

        already_refunded = any(
            r["order_id"] == norm_id and r["sku"].lower() == target_sku
            for r in self._refunds
        )
        if already_refunded:
            return {
                "eligible": False,
                "amount": 0,
                "message": "This item has already been refunded.",
            }

        amount = int(item["qty"] * item["price"])
        return {
            "eligible": True,
            "amount": amount,
            "message": f"Eligible for refund of Rs {amount}.",
        }

    def issue_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        """Re-check all refund rules and issue a refund if eligible (R14)."""
        check = self.check_refund(order_id, sku, reason)
        if not check["eligible"]:
            return {"ok": False, "error": check["message"]}

        norm_id = normalize_order_id(order_id)
        assert norm_id is not None
        order = self._orders[norm_id]
        target_sku = sku.strip().lower()
        item = next(i for i in order["items"] if i["sku"].lower() == target_sku)

        refund_id = f"RF-{len(self._refunds) + 1:04d}"
        amount = check["amount"]
        refund_row = {
            "refund_id": refund_id,
            "order_id": norm_id,
            "sku": item["sku"],
            "reason": _normalize_reason(reason),
            "amount": amount,
        }
        self._refunds.append(refund_row)
        if self._db_path is not None:
            with self._sqlite_conn() as conn:
                conn.execute(
                    "INSERT INTO store_refunds (refund_id, order_id, sku, reason, amount) VALUES (?, ?, ?, ?, ?)",
                    (refund_id, norm_id, item["sku"], refund_row["reason"], amount),
                )
        return {"ok": True, "refund_id": refund_id, "amount": amount}

    def create_ticket(
        self,
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a support ticket after validating fields (R15-R17)."""
        clean_summary = (summary or "").strip()
        if not (1 <= len(clean_summary) <= 200):
            return {
                "ok": False,
                "error": "Summary must be between 1 and 200 characters.",
            }

        if category not in _ALLOWED_CATEGORIES:
            return {"ok": False, "error": f"Invalid category: {category}."}

        if priority not in _ALLOWED_PRIORITIES:
            return {"ok": False, "error": f"Invalid priority: {priority}."}

        norm_order_id: str | None = None
        if order_id is not None:
            norm_order_id = normalize_order_id(order_id)
            if not norm_order_id or norm_order_id not in self._orders:
                return {"ok": False, "error": f"Order not found: {order_id}."}

        ticket_id = f"T-{len(self._tickets) + 1:04d}"
        ticket_row = {
            "ticket_id": ticket_id,
            "summary": clean_summary,
            "category": category,
            "priority": priority,
            "order_id": norm_order_id,
        }
        self._tickets.append(ticket_row)
        if self._db_path is not None:
            with self._sqlite_conn() as conn:
                conn.execute(
                    "INSERT INTO store_tickets (ticket_id, summary, category, priority, order_id) VALUES (?, ?, ?, ?, ?)",
                    (ticket_id, clean_summary, category, priority, norm_order_id),
                )
        return {"ok": True, "ticket_id": ticket_id}

    def list_tickets(self) -> list[dict[str, Any]]:
        """Return all tickets created in this store instance."""
        return list(self._tickets)

    def list_refunds(self) -> list[dict[str, Any]]:
        """Return all refunds issued in this store instance."""
        return list(self._refunds)
