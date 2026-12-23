"""SQLite TicketDesk with <= Rs 1,000 auto-refund and staff handover (Feature 6: T1-T7)."""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

AUTO_REFUND_LIMIT = 1000
REASONS: dict[str, str] = {
    "not_found": "normal",
    "asked_for_human": "normal",
    "refund_review": "high",
    "safety": "urgent",
    "legal": "high",
    "chat_flagged": "high",
    "tool_error": "normal",
}
STATUSES = [
    "open",
    "waiting_for_staff",
    "in_progress",
    "waiting_on_customer",
    "resolved",
    "closed",
]
MOVES: dict[str, set[str]] = {
    "open": {"in_progress", "waiting_for_staff", "waiting_on_customer", "resolved", "closed"},
    "waiting_for_staff": {"in_progress", "waiting_on_customer", "resolved", "closed"},
    "in_progress": {"waiting_on_customer", "resolved", "closed"},
    "waiting_on_customer": {"in_progress", "resolved", "closed"},
    "resolved": {"closed", "open"},
    "closed": set(),
}
_ALLOWED_TICKET_STATUSES = set(STATUSES)
_PRIORITY_RANK = {"low": 0, "normal": 1, "high": 2, "urgent": 3}

_SAFETY_RE = re.compile(
    r"\b(burn|burned|burnt|burning|fire|spark|sparked|sparks|sparking|shock|electric|smoke|poison|sick|vomit|hospital|danger|unsafe)\b",
    re.IGNORECASE,
)
_LEGAL_RE = re.compile(
    r"\b(lawyer|legal|court|sue|consumer\s+court|police|fia|viral|social\s+media|twitter|facebook|news)\b",
    re.IGNORECASE,
)
_HUMAN_RE = re.compile(
    r"\b(human|agent|staff|manager|supervisor|person|real\s+person|talk\s+to\s+someone)\b",
    re.IGNORECASE,
)


def detect_handover(text: str) -> str | None:
    """Detect handover reason in priority order: safety, legal, asked_for_human (T4, T5)."""
    msg = text or ""
    if _SAFETY_RE.search(msg):
        return "safety"
    if _LEGAL_RE.search(msg):
        return "legal"
    if _HUMAN_RE.search(msg):
        return "asked_for_human"
    return None


class TicketDesk:
    """SQLite-backed support ticket and refund handover desk."""

    def __init__(self, db_path: str | Path = "data/tickets.db") -> None:
        self.db_path = str(db_path)
        self._mem_conn: sqlite3.Connection | None = None
        if self.db_path == ":memory:":
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._mem_conn.row_factory = sqlite3.Row
        else:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        if self._mem_conn is not None:
            with self._mem_conn:
                yield self._mem_conn
            return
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
                    staff_reply TEXT NOT NULL DEFAULT '',
                    internal_note TEXT NOT NULL DEFAULT '',
                    reason TEXT NOT NULL DEFAULT '',
                    chat_summary TEXT NOT NULL DEFAULT '',
                    refund_sku TEXT,
                    refund_reason TEXT,
                    refund_amount INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            existing_cols = {
                r["name"] for r in conn.execute("PRAGMA table_info(tickets)").fetchall()
            }
            for col in ("staff_reply", "internal_note", "reason", "chat_summary"):
                if col not in existing_cols:
                    conn.execute(f"ALTER TABLE tickets ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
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

    # --- TECH-REQUIREMENTS-PHASE-2.md Contract Methods ---

    def create(
        self,
        customer_id: str,
        reason: str,
        summary: str,
        category: str = "other",
        priority: str | None = None,
        order_id: str | None = None,
        chat_summary: str = "",
        refund: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create or update an open handover ticket per Phase 2 contract (T2, T7)."""
        if reason not in REASONS:
            return {"ok": False, "error": f"Unknown reason: {reason}"}
        cid = customer_id.strip().upper()
        base_prio = REASONS[reason]
        chosen_prio = base_prio
        if priority and priority in _PRIORITY_RANK:
            if _PRIORITY_RANK[priority] > _PRIORITY_RANK[base_prio]:
                chosen_prio = priority

        # T7: reuse open ticket for same customer + order (or same reason without order)
        with self._connect() as conn:
            if order_id:
                existing = conn.execute(
                    "SELECT * FROM tickets WHERE customer_id = ? AND order_id = ? AND status NOT IN ('resolved', 'closed') ORDER BY seq DESC LIMIT 1",
                    (cid, order_id),
                ).fetchone()
            else:
                existing = conn.execute(
                    "SELECT * FROM tickets WHERE customer_id = ? AND (order_id IS NULL OR order_id = '') AND reason = ? AND status NOT IN ('resolved', 'closed') ORDER BY seq DESC LIMIT 1",
                    (cid, reason),
                ).fetchone()

        if existing:
            self.add_note(existing["ticket_id"], summary)
            return {
                "ok": True,
                "ticket_id": existing["ticket_id"],
                "status": existing["status"],
                "existing": True,
            }

        status = "waiting_for_staff" if reason == "refund_review" else "open"
        row = self.create_ticket(
            customer_id=cid,
            summary=summary,
            category=category,
            priority=chosen_prio,
            order_id=order_id,
            status=status,
            refund_sku=(refund or {}).get("sku"),
            refund_reason=(refund or {}).get("refund_reason"),
            refund_amount=(refund or {}).get("amount"),
        )
        with self._connect() as conn:
            conn.execute(
                "UPDATE tickets SET reason = ?, chat_summary = ? WHERE ticket_id = ?",
                (reason, chat_summary, row["ticket_id"]),
            )
        return {
            "ok": True,
            "ticket_id": row["ticket_id"],
            "status": status,
            "existing": False,
        }

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        """Return one ticket dict by ID or None (T2)."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()
        return dict(row) if row else None

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        """Return customer-safe ticket summaries (T10)."""
        rows = self.list_customer_tickets(customer_id)
        return [
            {
                "ticket_id": r["ticket_id"],
                "status": r["status"],
                "summary": r["summary"],
                "order_id": r["order_id"],
                "staff_reply": r.get("staff_reply", ""),
            }
            for r in rows
        ]

    def open_tickets(self) -> list[dict[str, Any]]:
        """Return non-resolved/closed tickets, urgent first then oldest first (T11)."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tickets WHERE status NOT IN ('resolved', 'closed') ORDER BY seq ASC"
            ).fetchall()
        items = [dict(r) for r in rows]
        items.sort(key=lambda r: -_PRIORITY_RANK.get(r.get("priority", "normal"), 1))
        return items

    def set_status(self, ticket_id: str, status: str) -> dict[str, Any]:
        """Transition ticket status following MOVES (T3)."""
        row = self.get(ticket_id)
        if row is None:
            return {"ok": False, "error": f"Ticket not found: {ticket_id}"}
        if status not in STATUSES:
            return {"ok": False, "error": f"Invalid status: {status}"}
        current = row["status"]
        if status != current and status not in MOVES.get(current, set()):
            return {
                "ok": False,
                "error": f"Cannot move ticket from '{current}' to '{status}'.",
            }
        self.update_ticket_status(ticket_id, status)
        return {"ok": True}

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        """Save staff reply and move status to waiting_on_customer."""
        row = self.get(ticket_id)
        if row is None:
            return {"ok": False, "error": f"Ticket not found: {ticket_id}"}
        now = self._now()
        with self._connect() as conn:
            conn.execute(
                "UPDATE tickets SET staff_reply = ?, status = 'waiting_on_customer', updated_at = ? WHERE ticket_id = ?",
                (text.strip(), now, ticket_id),
            )
        return {"ok": True, "ticket_id": ticket_id, "status": "waiting_on_customer"}

    def add_note(self, ticket_id: str, text: str) -> dict[str, Any]:
        """Append an internal note to a ticket."""
        row = self.get(ticket_id)
        if row is None:
            return {"ok": False, "error": f"Ticket not found: {ticket_id}"}
        existing = row.get("internal_note", "").strip()
        combined = f"{existing}\n{text.strip()}".strip() if existing else text.strip()
        now = self._now()
        with self._connect() as conn:
            conn.execute(
                "UPDATE tickets SET internal_note = ?, updated_at = ? WHERE ticket_id = ?",
                (combined, now, ticket_id),
            )
        return {"ok": True, "ticket_id": ticket_id}


def approve_refund_ticket(desk: TicketDesk, store: Any, ticket_id: str) -> dict[str, Any]:
    """Run store.issue_refund for a refund ticket and resolve it if valid."""
    row = desk.get(ticket_id)
    if row is None:
        return {"ok": False, "error": f"Ticket not found: {ticket_id}"}
    order_id = row.get("order_id") or ""
    sku = row.get("refund_sku") or ""
    reason = row.get("refund_reason") or "damaged"
    res = store.issue_refund(order_id, sku, reason)
    if not res.get("ok"):
        return res
    desk.update_ticket_status(ticket_id, "resolved", staff_note=f"Refunded {res['refund_id']}")
    return {"ok": True, "refund_id": res["refund_id"], "amount": res["amount"]}


def reject_refund_ticket(desk: TicketDesk, ticket_id: str, reason: str) -> dict[str, Any]:
    """Record rejection reason as staff reply and resolve the ticket."""
    row = desk.get(ticket_id)
    if row is None:
        return {"ok": False, "error": f"Ticket not found: {ticket_id}"}
    now = desk._now()
    with desk._connect() as conn:
        conn.execute(
            "UPDATE tickets SET staff_reply = ?, status = 'resolved', staff_note = ?, updated_at = ? WHERE ticket_id = ?",
            (reason.strip(), reason.strip(), now, ticket_id),
        )
    return {"ok": True, "ticket_id": ticket_id, "status": "resolved"}
