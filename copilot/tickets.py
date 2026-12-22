"""SQLite TicketDesk with <= Rs 1,000 auto-refund and staff handover (Feature 6: T1-T7)."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

AUTO_REFUND_LIMIT = 1000
_ALLOWED_TICKET_STATUSES = {
    "open",
    "waiting_for_staff",
    "in_progress",
    "resolved",
    "closed",
}


class TicketDesk:
    """SQLite-backed support ticket and refund handover desk."""

    def __init__(self, db_path: str | Path = "data/tickets.db") -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id TEXT UNIQUE,
                    customer_id TEXT NOT NULL,
                    order_id TEXT,
                    summary TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    staff_note TEXT NOT NULL DEFAULT '',
                    refund_sku TEXT,
                    refund_reason TEXT,
                    refund_amount INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS refunds (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    refund_id TEXT UNIQUE,
                    customer_id TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    ticket_id TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    def create_ticket(
        self,
        customer_id: str,
        summary: str,
        category: str = "other",
        priority: str = "normal",
        order_id: str | None = None,
        *,
        status: str = "open",
        refund_sku: str | None = None,
        refund_reason: str | None = None,
        refund_amount: int | None = None,
    ) -> dict[str, Any]:
        """Create a persistent support ticket and return its dict."""
        cid = customer_id.strip().upper()
        now = self._now()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_id, order_id, summary, category,
                    priority, status, staff_note, refund_sku, refund_reason,
                    refund_amount, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?)
                """,
                (
                    None,
                    cid,
                    order_id,
                    summary.strip(),
                    category,
                    priority,
                    status,
                    refund_sku,
                    refund_reason,
                    refund_amount,
                    now,
                    now,
                ),
            )
            seq = cur.lastrowid
            ticket_id = f"T-{seq:04d}"
            conn.execute(
                "UPDATE tickets SET ticket_id = ? WHERE seq = ?",
                (ticket_id, seq),
            )
            row = conn.execute(
                "SELECT * FROM tickets WHERE seq = ?", (seq,)
            ).fetchone()
        return dict(row)

    def list_customer_tickets(self, customer_id: str) -> list[dict[str, Any]]:
        """Return all tickets belonging to `customer_id`, newest first (T3)."""
        cid = customer_id.strip().upper()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tickets WHERE customer_id = ? ORDER BY seq DESC",
                (cid,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_all_tickets(self, status: str | None = None) -> list[dict[str, Any]]:
        """Return all tickets for staff desk, optionally filtered by status (T6)."""
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM tickets WHERE status = ? ORDER BY seq DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM tickets ORDER BY seq DESC"
                ).fetchall()
        return [dict(r) for r in rows]

    def request_refund(
        self,
        customer_id: str,
        order_id: str,
        sku: str,
        reason: str,
        amount: int,
    ) -> dict[str, Any]:
        """Auto-approve refunds <= Rs 1,000 or escalate larger refunds to staff (T4, T5)."""
        cid = customer_id.strip().upper()
        if amount <= 0:
            return {"status": "refused", "reason": "Refund amount must be positive."}

        with self._connect() as conn:
            existing_refund = conn.execute(
                "SELECT 1 FROM refunds WHERE order_id = ? AND sku = ? AND status = 'refunded'",
                (order_id, sku),
            ).fetchone()
            existing_ticket = conn.execute(
                "SELECT 1 FROM tickets WHERE order_id = ? AND refund_sku = ? AND status = 'waiting_for_staff'",
                (order_id, sku),
            ).fetchone()
            if existing_refund or existing_ticket:
                return {
                    "status": "refused",
                    "reason": "This item already has a refund or pending staff review.",
                }

        if amount <= AUTO_REFUND_LIMIT:
            now = self._now()
            with self._connect() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO refunds (
                        refund_id, customer_id, order_id, sku, reason, amount, status, ticket_id, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'refunded', NULL, ?)
                    """,
                    (None, cid, order_id, sku, reason, amount, now),
                )
                seq = cur.lastrowid
                refund_id = f"R-{seq:04d}"
                conn.execute(
                    "UPDATE refunds SET refund_id = ? WHERE seq = ?",
                    (refund_id, seq),
                )
            return {
                "status": "refunded",
                "refund_id": refund_id,
                "order_id": order_id,
                "sku": sku,
                "amount": amount,
            }

        ticket = self.create_ticket(
            customer_id=cid,
            summary=f"Refund request Rs {amount} for {order_id} ({sku}) - {reason}",
            category="refund",
            priority="high",
            order_id=order_id,
            status="waiting_for_staff",
            refund_sku=sku,
            refund_reason=reason,
            refund_amount=amount,
        )
        return {
            "status": "waiting_for_staff",
            "ticket_id": ticket["ticket_id"],
            "order_id": order_id,
            "sku": sku,
            "amount": amount,
        }

    def update_ticket_status(
        self,
        ticket_id: str,
        status: str,
        staff_note: str = "",
    ) -> dict[str, Any]:
        """Update a ticket's status and optional staff note (T6)."""
        if status not in _ALLOWED_TICKET_STATUSES:
            raise ValueError(f"Invalid ticket status: {status}")
        now = self._now()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Ticket not found: {ticket_id}")
            new_note = staff_note if staff_note else row["staff_note"]
            conn.execute(
                "UPDATE tickets SET status = ?, staff_note = ?, updated_at = ? WHERE ticket_id = ?",
                (status, new_note, now, ticket_id),
            )
            updated = conn.execute(
                "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()
        return dict(updated)

    def decide_refund_ticket(
        self,
        ticket_id: str,
        approve: bool,
        staff_note: str = "",
    ) -> dict[str, Any]:
        """Approve or reject a waiting_for_staff refund ticket (T7)."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Ticket not found: {ticket_id}")

        if not approve:
            updated = self.update_ticket_status(
                ticket_id, "closed", staff_note=staff_note or "Rejected by staff"
            )
            return {**updated, "refund_status": "rejected"}

        now = self._now()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO refunds (
                    refund_id, customer_id, order_id, sku, reason, amount, status, ticket_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'refunded', ?, ?)
                """,
                (
                    None,
                    row["customer_id"],
                    row["order_id"] or "",
                    row["refund_sku"] or "",
                    row["refund_reason"] or "approved_by_staff",
                    int(row["refund_amount"] or 0),
                    ticket_id,
                    now,
                ),
            )
            seq = cur.lastrowid
            refund_id = f"R-{seq:04d}"
            conn.execute(
                "UPDATE refunds SET refund_id = ? WHERE seq = ?",
                (refund_id, seq),
            )

        updated = self.update_ticket_status(
            ticket_id, "resolved", staff_note=staff_note or "Approved by staff"
        )
        return {**updated, "refund_status": "refunded", "refund_id": refund_id}
