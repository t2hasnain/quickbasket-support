"""Phase 2 FastAPI customer backend (A1-A2, A8-A12)."""

from __future__ import annotations

import hmac
import os
import secrets
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from copilot.config import get_embeddings, get_model, get_vector_client
from copilot.customer_agent import (
    build_customer_agent,
    chat_once,
    check_login,
    load_customers,
)
from copilot.knowledge import HelpSearch
from copilot.logs import log_event
from copilot.store import Store
from copilot.tickets import REASONS, TicketDesk, approve_refund_ticket, detect_handover
from copilot.triage import triage_message


class LoginRequest(BaseModel):
    customer_id: str
    last4: str


class ChatRequest(BaseModel):
    chat_id: str = "default"
    message: str


class StaffStatusRequest(BaseModel):
    status: str
    staff_note: str = ""


class StaffDecideRequest(BaseModel):
    approve: bool
    staff_note: str = ""


def create_app(
    *,
    model: Any = None,
    store: Store | None = None,
    desk: Any = None,
    search: Any = None,
    customers: dict[str, dict[str, Any]] | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    frontend_origin: str | None = None,
    max_messages: int | None = None,
) -> FastAPI:
    """Create the Phase 2 customer FastAPI application."""
    app = FastAPI(title="QuickBasket Customer Copilot API")

    origin = frontend_origin or os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    db_path = os.getenv("DB_PATH", "db/quickbasket.db").strip() or "db/quickbasket.db"
    cust_map = customers if customers is not None else load_customers()
    store_obj = store if store is not None else Store(db_path=db_path)
    desk_obj = desk if desk is not None else TicketDesk(db_path=db_path)
    msg_limit = max_messages if max_messages is not None else int(os.getenv("MAX_MESSAGES_PER_10_MIN", "20"))
    sessions: dict[str, str] = {}
    login_failures: dict[str, deque[float]] = defaultdict(deque)
    chat_hits: dict[str, deque[float]] = defaultdict(deque)

    def _prune(bucket: deque[float], window_s: float, now: float) -> None:
        cutoff = now - window_s
        while bucket and bucket[0] < cutoff:
            bucket.popleft()

    if search is None:
        vec_client = get_vector_client()
        search_obj = HelpSearch(vec_client, get_embeddings())
    else:
        search_obj = search

    model_obj = model if model is not None else get_model()
    agent = build_customer_agent(
        model=model_obj,
        store=store_obj,
        desk=desk_obj,
        search=search_obj,
        customers=cust_map,
        log_path=log_path,
    )

    def _require_customer(authorization: str | None = Header(default=None)) -> tuple[str, str]:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Not authenticated.")
        token = authorization[7:].strip()
        cid = sessions.get(token)
        if not cid:
            raise HTTPException(status_code=401, detail="Invalid or expired session.")
        return cid, token

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok"}

    @app.post("/api/login")
    def login(body: LoginRequest) -> dict[str, Any]:
        cid_key = (body.customer_id or "").strip().upper()
        now = time.monotonic()
        bucket = login_failures[cid_key]
        _prune(bucket, 600.0, now)
        if len(bucket) >= 5:
            log_event(log_path, "rate_limited", level="WARNING", customer_id=cid_key)
            raise HTTPException(
                status_code=429,
                detail="Too many failed login attempts. Try again in 10 minutes.",
            )

        if not check_login(cust_map, body.customer_id, body.last4):
            bucket.append(now)
            log_event(
                log_path,
                "login",
                level="WARNING",
                customer_id=cid_key,
                ok=False,
            )
            raise HTTPException(status_code=401, detail="Wrong customer ID or digits.")

        login_failures.pop(cid_key, None)
        cid = cid_key
        token = secrets.token_urlsafe(32)
        sessions[token] = cid
        log_event(log_path, "login", level="INFO", customer_id=cid, ok=True)
        return {
            "token": token,
            "customer_id": cid,
            "name": cust_map[cid].get("name", ""),
        }

    @app.post("/api/logout")
    def logout(auth: tuple[str, str] = Depends(_require_customer)) -> dict[str, Any]:
        cid, token = auth
        sessions.pop(token, None)
        log_event(log_path, "logout", level="INFO", customer_id=cid)
        return {"ok": True}

    @app.post("/api/chat")
    def chat(
        body: ChatRequest,
        auth: tuple[str, str] = Depends(_require_customer),
    ) -> dict[str, Any]:
        cid, _ = auth
        now = time.monotonic()
        bucket = chat_hits[cid]
        _prune(bucket, 600.0, now)
        if len(bucket) >= msg_limit:
            log_event(log_path, "rate_limited", level="WARNING", customer_id=cid)
            raise HTTPException(
                status_code=429,
                detail="Too many chat requests. Please wait a few minutes.",
            )
        bucket.append(now)

        handover_ticket: dict[str, Any] | None = None
        handover_reason = detect_handover(body.message)
        if handover_reason is not None:
            triage_cat = "complaint" if handover_reason in {"safety", "legal"} else "other"
            triage_prio = REASONS.get(handover_reason, "normal")
            triage_summary = body.message.strip()[:120] or f"Customer {handover_reason} handover"
            try:
                tri = triage_message(body.message, model_obj)
                triage_cat = tri.category
                triage_prio = tri.priority
                if tri.summary:
                    triage_summary = tri.summary
            except Exception:
                pass

            if hasattr(desk_obj, "create"):
                created = desk_obj.create(
                    customer_id=cid,
                    reason=handover_reason,
                    summary=triage_summary,
                    category=triage_cat,
                    priority=triage_prio,
                )
            else:
                created = desk_obj.create_ticket(
                    customer_id=cid,
                    summary=triage_summary,
                    category=triage_cat,
                    priority=triage_prio,
                )
            if created.get("ticket_id"):
                handover_ticket = {
                    "ticket_id": created["ticket_id"],
                    "status": created.get("status", "open"),
                }
                log_event(
                    log_path,
                    "escalated",
                    level="INFO",
                    customer_id=cid,
                    reason=handover_reason,
                    ticket_id=handover_ticket["ticket_id"],
                )

        res = chat_once(agent, customer_id=cid, chat_id=body.chat_id, message=body.message)
        reply = res["reply"]
        ticket = handover_ticket or res["ticket"]
        if handover_ticket is not None:
            suffix = f"Ticket {handover_ticket['ticket_id']} ({handover_ticket['status']}). Our team replies within 24 hours."
            if handover_ticket["ticket_id"] not in reply:
                reply = f"{reply}\n\n{suffix}".strip()

        return {
            "chat_id": body.chat_id,
            "reply": reply,
            "sources": res["sources"],
            "ticket": ticket,
        }

    @app.get("/api/tickets")
    def tickets(auth: tuple[str, str] = Depends(_require_customer)) -> dict[str, Any]:
        cid, _ = auth
        if hasattr(desk_obj, "for_customer"):
            return {"tickets": desk_obj.for_customer(cid)}
        return {"tickets": desk_obj.list_customer_tickets(cid)}

    def _require_staff(x_staff_key: str | None = Header(default=None)) -> None:
        expected = os.getenv("STAFF_API_KEY", "").strip()
        if not expected or not x_staff_key or not hmac.compare_digest(x_staff_key.strip(), expected):
            raise HTTPException(status_code=401, detail="Invalid or missing staff key.")

    @app.get("/api/staff/tickets")
    def staff_list_tickets(
        status: str | None = None,
        _: None = Depends(_require_staff),
    ) -> dict[str, Any]:
        return {"tickets": desk_obj.list_all_tickets(status=status)}

    @app.patch("/api/staff/tickets/{ticket_id}")
    def staff_update_ticket(
        ticket_id: str,
        body: StaffStatusRequest,
        _: None = Depends(_require_staff),
    ) -> dict[str, Any]:
        try:
            return desk_obj.update_ticket_status(ticket_id, body.status, staff_note=body.staff_note)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/staff/tickets/{ticket_id}/decide")
    def staff_decide_ticket(
        ticket_id: str,
        body: StaffDecideRequest,
        _: None = Depends(_require_staff),
    ) -> dict[str, Any]:
        try:
            return desk_obj.decide_refund_ticket(ticket_id, approve=body.approve, staff_note=body.staff_note)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app
