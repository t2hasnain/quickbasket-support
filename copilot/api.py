"""Phase 2 FastAPI customer backend (A1-A2, A8-A12)."""

from __future__ import annotations

import os
import secrets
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


class LoginRequest(BaseModel):
    customer_id: str
    last4: str


class ChatRequest(BaseModel):
    chat_id: str = "default"
    message: str


def create_app(
    *,
    model: Any = None,
    store: Store | None = None,
    desk: Any = None,
    search: Any = None,
    customers: dict[str, dict[str, Any]] | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    frontend_origin: str | None = None,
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

    cust_map = customers if customers is not None else load_customers()
    store_obj = store if store is not None else Store()
    sessions: dict[str, str] = {}

    if search is None:
        vec_client = get_vector_client()
        search_obj = HelpSearch(vec_client, get_embeddings())
    else:
        search_obj = search

    model_obj = model if model is not None else get_model()
    agent = build_customer_agent(
        model=model_obj,
        store=store_obj,
        desk=desk,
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
        return {"ok": True}

    @app.post("/api/login")
    def login(body: LoginRequest) -> dict[str, Any]:
        if not check_login(cust_map, body.customer_id, body.last4):
            log_event(
                log_path,
                "login_failed",
                level="WARN",
                customer_id=(body.customer_id or "").strip().upper(),
            )
            raise HTTPException(status_code=401, detail="Wrong customer ID or digits.")

        cid = body.customer_id.strip().upper()
        token = secrets.token_urlsafe(32)
        sessions[token] = cid
        log_event(log_path, "login_ok", level="INFO", customer_id=cid)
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
        res = chat_once(agent, customer_id=cid, chat_id=body.chat_id, message=body.message)
        return {
            "chat_id": body.chat_id,
            "reply": res["reply"],
            "sources": res["sources"],
            "ticket": res["ticket"],
        }

    @app.get("/api/tickets")
    def tickets(auth: tuple[str, str] = Depends(_require_customer)) -> dict[str, Any]:
        cid, _ = auth
        rows = desk.list_customer_tickets(cid) if desk is not None else []
        return {"tickets": rows}

    return app
