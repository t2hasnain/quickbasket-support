"""FastAPI application factory for QuickBasket Copilot, Auth/RBAC, Cart, Staff & Admin API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.types import Command

from backend.auth import issue_token, verify_token
from backend.config import get_backend_settings
from backend.schemas import (
    ApproveRequest,
    AuthResponse,
    CartItemPatchRequest,
    CartItemRequest,
    ChatRequest,
    CheckoutRequest,
    LoginRequest,
    OrderStatusPatchRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    SignupRequest,
    StaffCreateRequest,
    StaffUpdateRequest,
    StoreSettingsModel,
    TriageRequest,
)
from backend.security import (
    SlidingWindowRateLimiter,
    extract_client_ip,
    verify_shared_secret,
)
from backend.service import CommerceService, SupabaseRestMirror
from copilot.agent import build_agent
from copilot.config import get_embeddings, get_model, get_vector_client
from copilot.knowledge import HelpSearch
from copilot.logs import log_event, summarize_logs
from copilot.store import Store, normalize_order_id
from copilot.triage import triage_message
from langgraph.checkpoint.memory import InMemorySaver


class ScopedStore:
    """Enforces non-bypassable Python RBAC and order ownership on AI Copilot tools."""

    def __init__(
        self,
        base: Store,
        order_owners: dict[str, str],
        user: dict[str, Any] | None,
        ticket_meta: dict[str, dict[str, Any]],
        commerce: CommerceService | None = None,
        limiter: SlidingWindowRateLimiter | None = None,
    ) -> None:
        self._base = base
        self._order_owners = order_owners
        self._user = user
        self._ticket_meta = ticket_meta
        self._commerce = commerce
        self._limiter = limiter

    @property
    def _role(self) -> str:
        return self._user["role"] if self._user else "guest"

    def _owns_order(self, order_id: str | None) -> bool:
        if not self._user:
            return False
        if self._role in {"staff", "admin"}:
            return True
        norm = normalize_order_id(order_id or "")
        if not norm:
            return False
        return self._order_owners.get(norm) == self._user["user_id"]

    def find_products(self, query: str) -> list[dict[str, Any]]:
        return self._base.find_products(query)

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        if self._role == "guest":
            return None
        if not self._owns_order(order_id):
            return None
        return self._base.get_order(order_id)

    def check_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        if self._role == "guest":
            return {
                "eligible": False,
                "amount": 0,
                "message": "Please sign in to check refund eligibility for an order.",
            }
        if not self._owns_order(order_id):
            return {
                "eligible": False,
                "amount": 0,
                "message": "Order not found. You can only check refunds for your own orders.",
            }
        return self._base.check_refund(order_id, sku, reason)

    def issue_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        if self._role == "guest":
            return {
                "ok": False,
                "error": "Please sign in to request a refund.",
            }
        if not self._owns_order(order_id):
            return {
                "ok": False,
                "error": "Order not found. You can only request refunds for your own orders.",
            }
        return self._base.issue_refund(order_id, sku, reason)

    def create_ticket(
        self,
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> dict[str, Any]:
        if self._role == "guest":
            return {
                "ok": False,
                "error": "Please sign in to create a support ticket.",
            }
        if order_id and not self._owns_order(order_id):
            return {
                "ok": False,
                "error": "You can only create a support ticket for your own orders.",
            }
        res = self._base.create_ticket(summary, category, priority, order_id=order_id)
        if res.get("ok") and self._user:
            self._ticket_meta[res["ticket_id"]] = {
                "status": "open",
                "created_by_id": self._user["user_id"],
                "created_by_email": self._user["email"],
                "created_by_role": self._user["role"],
                "resolved_by": None,
            }
        return res

    def list_tickets(self) -> list[dict[str, Any]]:
        return self._base.list_tickets()

    def list_refunds(self) -> list[dict[str, Any]]:
        return self._base.list_refunds()

    def view_cart(self) -> dict[str, Any]:
        if self._role == "guest" or not self._user:
            return {"ok": False, "error": "Please sign in to view your cart."}
        if not self._commerce:
            return {"ok": False, "error": "Cart service unavailable."}
        return {"ok": True, **self._commerce.get_cart(self._user["user_id"])}

    def add_to_cart(self, sku: str, qty: int = 1) -> dict[str, Any]:
        if self._role == "guest" or not self._user:
            return {"ok": False, "error": "Please sign in to add items to your cart."}
        if not self._commerce:
            return {"ok": False, "error": "Cart service unavailable."}
        if not (1 <= qty <= 20):
            return {"ok": False, "error": "Quantity must be between 1 and 20 per request."}
        try:
            if self._limiter:
                self._limiter.check_and_record(
                    "copilot_cart", self._user["user_id"], limit=30, window_s=60.0
                )
            resolved_sku = (sku or "").strip()
            if resolved_sku.lower() not in self._commerce.store._products_by_sku:
                found = [p for p in self._base.find_products(resolved_sku) if p.get("in_stock")]
                if len(found) == 1:
                    resolved_sku = found[0]["sku"]
            cart = self._commerce.add_to_cart(self._user["user_id"], resolved_sku, qty)
            return {"ok": True, "added_sku": resolved_sku, "cart": cart}
        except HTTPException as exc:
            return {"ok": False, "error": str(exc.detail)}

    def place_order(self, area: str, note: str = "") -> dict[str, Any]:
        if self._role == "guest" or not self._user:
            return {"ok": False, "error": "Please sign in to place an order."}
        if not self._commerce:
            return {"ok": False, "error": "Checkout service unavailable."}
        clean_area = (area or "").strip()
        if len(clean_area) < 2:
            return {"ok": False, "error": "Please provide your Karachi delivery area."}
        try:
            if self._limiter:
                self._limiter.check_and_record(
                    "checkout", self._user["user_id"], limit=5, window_s=600.0
                )
            order = self._commerce.checkout(
                self._user,
                CheckoutRequest(area=clean_area, note=(note or "").strip()),
            )
            return {"ok": True, "order": order}
        except HTTPException as exc:
            return {"ok": False, "error": str(exc.detail)}


def _extract_agent_turn(result: dict[str, Any]) -> tuple[str, list[dict[str, Any]], list[str]]:
    """Extract final reply, pending HITL refund actions, and tools used in the latest turn."""
    messages = result.get("messages", [])
    last_human_idx = -1
    for idx, msg in enumerate(messages):
        if isinstance(msg, HumanMessage):
            last_human_idx = idx
    turn_messages = messages[last_human_idx + 1 :] if last_human_idx >= 0 else messages

    final_reply = ""
    tools_used: list[str] = []
    sources: list[str] = []
    created_order: dict[str, Any] | None = None
    for msg in turn_messages:
        if isinstance(msg, AIMessage):
            for tc in getattr(msg, "tool_calls", []) or []:
                name = tc.get("name")
                if name and str(name) not in tools_used:
                    tools_used.append(str(name))
            if msg.content:
                final_reply = str(msg.content)
        elif isinstance(msg, ToolMessage) and msg.name == "search_help":
            try:
                import json as _json

                payload = _json.loads(str(msg.content))
                for item in payload.get("results", []):
                    src = item.get("source")
                    if src and src not in sources:
                        sources.append(src)
            except Exception:
                pass
        elif isinstance(msg, ToolMessage) and msg.name == "place_order":
            try:
                import json as _json

                payload = _json.loads(str(msg.content))
                if payload.get("ok") and isinstance(payload.get("order"), dict):
                    created_order = payload["order"]
            except Exception:
                pass

    pending: list[dict[str, Any]] = []
    for intr in result.get("__interrupt__", []) or []:
        val = getattr(intr, "value", intr)
        actions = val.get("action_requests", []) if isinstance(val, dict) else []
        for req in actions:
            pending.append(
                {
                    "tool": req.get("name", "issue_refund"),
                    "args": req.get("args", {}),
                }
            )
    return final_reply, pending, tools_used, sources, created_order


def create_app(
    model: BaseChatModel | None = None,
    store: Store | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    api_secret: str | None = None,
    use_supabase: bool | None = None,
) -> FastAPI:
    """Create a configured QuickBasket FastAPI application instance."""
    settings = get_backend_settings(api_secret_override=api_secret)
    active_store = store if store is not None else Store(today=settings.store_today)
    resolved_log_path = Path(log_path)
    limiter = SlidingWindowRateLimiter()

    enable_sb = (
        bool(settings.supabase_url and settings.supabase_service_role_key)
        and not bool(os.getenv("PYTEST_CURRENT_TEST"))
        if use_supabase is None
        else use_supabase
    )
    mirror = (
        SupabaseRestMirror(settings.supabase_url, settings.supabase_service_role_key)
        if (enable_sb and settings.supabase_url and settings.supabase_service_role_key)
        else None
    )
    commerce = CommerceService(store=active_store, mirror=mirror)

    # Shared checkpointer + per-user scoped agents so memory persists without leaking order access across roles
    shared_checkpointer = InMemorySaver()
    agent_holder: dict[str, Any] = {"model": model, "agents": {}, "search": None, "search_init": False}
    pending_refunds_by_thread: dict[str, dict[str, Any]] = {}
    ticket_meta: dict[str, dict[str, Any]] = {}

    def _get_help_search() -> Any:
        if agent_holder["search_init"]:
            return agent_holder["search"]
        agent_holder["search_init"] = True
        if os.getenv("PYTEST_CURRENT_TEST"):
            return None
        if os.getenv("WEAVIATE_URL", "").strip() and os.getenv("VOYAGE_API_KEY", "").strip():
            try:
                agent_holder["search"] = HelpSearch(get_vector_client(), get_embeddings())
            except Exception:
                agent_holder["search"] = None
        return agent_holder["search"]

    def _get_model_and_agent(user: dict[str, Any] | None = None) -> tuple[BaseChatModel, Any]:
        if agent_holder["model"] is None:
            agent_holder["model"] = get_model()
        if user is None:
            scope_key = "guest"
        elif user["role"] in {"staff", "admin"}:
            scope_key = f"staff:{user['user_id']}"
        else:
            scope_key = f"customer:{user['user_id']}"
        if scope_key not in agent_holder["agents"]:
            scoped = ScopedStore(
                base=active_store,
                order_owners=commerce._order_owners,
                user=user,
                ticket_meta=ticket_meta,
                commerce=commerce,
                limiter=limiter,
            )
            agent_holder["agents"][scope_key] = build_agent(
                agent_holder["model"],
                scoped,  # type: ignore[arg-type]
                checkpointer=shared_checkpointer,
                log_path=str(resolved_log_path),
                search=_get_help_search(),
                enable_cart_tools=True,
            )
        return agent_holder["model"], agent_holder["agents"][scope_key]

    app = FastAPI(title="QuickBasket Support & Commerce API", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin, "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Secret", "X-Forwarded-For"],
    )

    @app.middleware("http")
    async def _security_headers_middleware(request: Request, call_next: Any) -> Response:
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    def require_secret(x_api_secret: str | None = Header(default=None, alias="X-API-Secret")) -> None:
        verify_shared_secret(x_api_secret, settings.api_secret)

    def optional_user(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
        if not authorization or not authorization.lower().startswith("bearer "):
            return None
        raw_token = authorization.split(" ", 1)[1].strip()
        claims = verify_token(
            raw_token,
            signing_secret=settings.token_signing_secret,
            supabase_url=settings.supabase_url,
            supabase_key=settings.supabase_anon_key or settings.supabase_service_role_key,
            use_supabase=enable_sb,
        )
        return commerce.get_active_user(claims.get("sub", ""), claims.get("email", ""))

    def require_user(user: dict[str, Any] | None = Depends(optional_user)) -> dict[str, Any]:
        if user is None:
            raise HTTPException(status_code=401, detail="Authentication required.")
        return user

    def require_staff_or_admin(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        if user["role"] not in {"staff", "admin"}:
            raise HTTPException(status_code=403, detail="Staff or Admin role required.")
        return user

    def require_admin(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        if user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Admin role required.")
        return user

    def require_perm(perm_name: str):
        def _dep(user: dict[str, Any] = Depends(require_staff_or_admin)) -> dict[str, Any]:
            if user["role"] == "admin":
                return user
            if not user.get("permissions", {}).get(perm_name, False):
                raise HTTPException(
                    status_code=403,
                    detail=f"Missing required staff permission: {perm_name}.",
                )
            return user

        return _dep

    @app.get("/")
    def root() -> dict[str, Any]:
        return {"service": "QuickBasket Support & Commerce API", "ok": True}

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "store_today": settings.store_today}

    # --- Auth Endpoints (Rate-Limited) ---
    @app.post(
        "/auth/signup",
        response_model=AuthResponse,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_secret)],
    )
    def signup(req: SignupRequest, request: Request) -> AuthResponse:
        ip = extract_client_ip(request)
        limiter.check_and_record("signup", ip, limit=3, window_s=3600.0)
        user = commerce.signup_customer(req)
        token = issue_token(user["user_id"], user["email"], user["role"], settings.token_signing_secret)
        return AuthResponse(token=token, user=commerce.to_public_user(user))

    @app.post(
        "/auth/login",
        response_model=AuthResponse,
        dependencies=[Depends(require_secret)],
    )
    def login(req: LoginRequest, request: Request) -> AuthResponse:
        ip = extract_client_ip(request)
        email_key = req.email.strip().lower()
        limiter.check("login", f"email:{email_key}", limit=5, window_s=900.0)
        limiter.check("login", f"ip:{ip}", limit=10, window_s=900.0)

        user = commerce.authenticate(req.email, req.password)
        if user is None:
            limiter.record("login", f"email:{email_key}", window_s=900.0)
            limiter.record("login", f"ip:{ip}", window_s=900.0)
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        limiter.clear("login", f"email:{email_key}")
        token = issue_token(user["user_id"], user["email"], user["role"], settings.token_signing_secret)
        return AuthResponse(token=token, user=commerce.to_public_user(user))

    @app.get("/auth/me", dependencies=[Depends(require_secret)])
    def auth_me(user: dict[str, Any] = Depends(require_user)) -> Any:
        return commerce.to_public_user(user)

    # --- Public / Storefront Catalog & Settings ---
    @app.get("/products", dependencies=[Depends(require_secret)])
    def get_products(category: str | None = None, q: str | None = None) -> dict[str, Any]:
        return {
            "products": commerce.list_products(category=category, q=q),
            "settings": commerce.get_settings().model_dump(),
        }

    # --- Customer Cart & Checkout ---
    @app.get("/cart", dependencies=[Depends(require_secret)])
    def get_cart(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        return commerce.get_cart(user["user_id"])

    @app.post("/cart/items", dependencies=[Depends(require_secret)])
    def add_cart_item(req: CartItemRequest, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        return commerce.add_to_cart(user["user_id"], req.sku, req.qty)

    @app.patch("/cart/items/{sku}", dependencies=[Depends(require_secret)])
    def patch_cart_item(
        sku: str,
        req: CartItemPatchRequest,
        user: dict[str, Any] = Depends(require_user),
    ) -> dict[str, Any]:
        return commerce.set_cart_item_qty(user["user_id"], sku, req.qty)

    @app.delete("/cart/items/{sku}", dependencies=[Depends(require_secret)])
    def delete_cart_item(sku: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        return commerce.set_cart_item_qty(user["user_id"], sku, 0)

    @app.delete("/cart", dependencies=[Depends(require_secret)])
    def empty_cart(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        return commerce.clear_cart(user["user_id"])

    @app.post(
        "/orders/checkout",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_secret)],
    )
    def checkout(req: CheckoutRequest, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        limiter.check_and_record("checkout", user["user_id"], limit=5, window_s=600.0)
        return commerce.checkout(user, req)

    @app.get("/my/orders", dependencies=[Depends(require_secret)])
    def my_orders(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
        return {"orders": commerce.list_customer_orders(user["user_id"])}

    # --- Bonus 3 Copilot Chat, HITL Approve, Tickets, Refunds & Logs ---
    @app.post("/chat", dependencies=[Depends(require_secret)])
    def chat_endpoint(
        req: ChatRequest,
        request: Request,
        user: dict[str, Any] | None = Depends(optional_user),
    ) -> dict[str, Any]:
        subject = user["user_id"] if user else f"ip:{extract_client_ip(request)}"
        limiter.check_and_record("chat", subject, limit=12, window_s=60.0)

        _, agent = _get_model_and_agent(user)
        cfg = {"configurable": {"thread_id": req.thread_id}}

        input_messages: list[dict[str, str]] = []
        if req.history:
            try:
                existing_state = agent.get_state(cfg)
                has_prior = bool(existing_state and existing_state.values.get("messages"))
            except Exception:
                has_prior = False
            if not has_prior:
                for turn in req.history[-20:]:
                    if turn.content.strip():
                        input_messages.append({"role": turn.role, "content": turn.content})

        input_messages.append({"role": "user", "content": req.message})
        result = agent.invoke(
            {"messages": input_messages},
            config=cfg,
        )
        reply, pending, tools_used, sources, created_order = _extract_agent_turn(result)

        if pending:
            pending_refunds_by_thread[req.thread_id] = {
                "thread_id": req.thread_id,
                "customer_email": user["email"] if user else "guest",
                "requests": pending,
            }
            return {
                "thread_id": req.thread_id,
                "status": "pending_approval",
                "reply": reply or "Your refund request has been submitted and is waiting for staff approval.",
                "pending_refunds": pending,
                "tools_used": tools_used,
                "sources": sources,
                "created_order": created_order,
            }

        return {
            "thread_id": req.thread_id,
            "status": "completed",
            "reply": reply,
            "pending_refunds": [],
            "tools_used": tools_used,
            "sources": sources,
            "created_order": created_order,
        }

    @app.post("/approve", dependencies=[Depends(require_secret)])
    def approve_endpoint(
        req: ApproveRequest,
        actor: dict[str, Any] = Depends(require_perm("can_approve_refunds")),
    ) -> dict[str, Any]:
        _, agent = _get_model_and_agent(actor)
        reason = req.reason.strip() or (
            "Approved by staff" if req.decision == "approve" else "Rejected by staff"
        )
        pending_info = pending_refunds_by_thread.pop(req.thread_id, None)
        count = max(1, len(pending_info["requests"])) if pending_info else 1

        for _ in range(count):
            log_event(
                resolved_log_path,
                "approval",
                level="INFO",
                thread_id=req.thread_id,
                tool="issue_refund",
                decision=req.decision,
                reason=reason,
            )

        decisions = [
            {"type": "approve"} if req.decision == "approve" else {"type": "reject", "message": reason}
            for _ in range(count)
        ]
        result = agent.invoke(
            Command(resume={"decisions": decisions}),
            config={"configurable": {"thread_id": req.thread_id}},
        )
        reply, still_pending, tools_used, _, _ = _extract_agent_turn(result)

        commerce.record_audit(
            actor,
            f"refund.{req.decision}",
            req.thread_id,
            {"decision": req.decision, "reason": reason},
        )

        if still_pending:
            pending_refunds_by_thread[req.thread_id] = {
                "thread_id": req.thread_id,
                "customer_email": pending_info["customer_email"] if pending_info else "guest",
                "requests": still_pending,
            }

        return {
            "thread_id": req.thread_id,
            "status": "pending_approval" if still_pending else "completed",
            "reply": reply,
            "pending_refunds": still_pending,
            "tools_used": tools_used,
        }

    @app.get("/tickets", dependencies=[Depends(require_secret)])
    def get_tickets(
        _: dict[str, Any] = Depends(require_perm("can_manage_tickets")),
    ) -> dict[str, Any]:
        enriched = []
        for t in active_store.list_tickets():
            meta = ticket_meta.get(t["ticket_id"], {})
            enriched.append(
                {
                    **t,
                    "status": meta.get("status", "open"),
                    "created_by_email": meta.get("created_by_email", "copilot"),
                    "resolved_by": meta.get("resolved_by"),
                }
            )
        return {"tickets": enriched}

    @app.patch("/tickets/{ticket_id}/resolve", dependencies=[Depends(require_secret)])
    def resolve_ticket(
        ticket_id: str,
        actor: dict[str, Any] = Depends(require_perm("can_manage_tickets")),
    ) -> dict[str, Any]:
        exists = any(t["ticket_id"] == ticket_id for t in active_store.list_tickets())
        if not exists:
            raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found.")
        meta = ticket_meta.setdefault(ticket_id, {})
        meta["status"] = "solved"
        meta["resolved_by"] = actor["email"]
        commerce.record_audit(
            actor,
            "ticket.resolve",
            ticket_id,
            {"status": "solved"},
        )
        return {"ok": True, "ticket_id": ticket_id, "status": "solved", "resolved_by": actor["email"]}

    @app.get("/refunds", dependencies=[Depends(require_secret)])
    def get_refunds(
        _: dict[str, Any] = Depends(require_staff_or_admin),
    ) -> dict[str, Any]:
        return {"refunds": active_store.list_refunds()}

    @app.get("/logs/summary", dependencies=[Depends(require_secret)])
    def get_logs_summary(
        _: dict[str, Any] = Depends(require_staff_or_admin),
    ) -> dict[str, Any]:
        return summarize_logs(resolved_log_path)

    # --- Staff Operations Endpoints ---
    @app.get("/staff/pending-refunds", dependencies=[Depends(require_secret)])
    def list_pending_refunds(
        _: dict[str, Any] = Depends(require_perm("can_approve_refunds")),
    ) -> dict[str, Any]:
        return {"pending": list(pending_refunds_by_thread.values())}

    @app.get("/staff/orders", dependencies=[Depends(require_secret)])
    def list_staff_orders(
        _: dict[str, Any] = Depends(require_perm("can_manage_orders")),
    ) -> dict[str, Any]:
        return {"orders": commerce.list_all_orders()}

    @app.patch("/staff/orders/{order_id}/status", dependencies=[Depends(require_secret)])
    def patch_order_status(
        order_id: str,
        req: OrderStatusPatchRequest,
        actor: dict[str, Any] = Depends(require_perm("can_manage_orders")),
    ) -> dict[str, Any]:
        return commerce.update_order_status(order_id, req.status, actor)

    @app.post("/staff/triage", dependencies=[Depends(require_secret)])
    def staff_triage(
        req: TriageRequest,
        actor: dict[str, Any] = Depends(require_perm("can_manage_tickets")),
    ) -> dict[str, Any]:
        limiter.check_and_record("chat", actor["user_id"], limit=12, window_s=60.0)
        llm, _ = _get_model_and_agent(actor)
        res = triage_message(req.message, llm)
        return res.model_dump()

    # --- Admin & Permission-Gated Catalog / RBAC / Audit Endpoints ---
    @app.post(
        "/admin/products",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_secret)],
    )
    def admin_create_product(
        req: ProductCreateRequest,
        actor: dict[str, Any] = Depends(require_perm("can_manage_products")),
    ) -> dict[str, Any]:
        return commerce.create_product(req, actor)

    @app.patch("/admin/products/{sku}", dependencies=[Depends(require_secret)])
    def admin_update_product(
        sku: str,
        req: ProductUpdateRequest,
        actor: dict[str, Any] = Depends(require_perm("can_manage_products")),
    ) -> dict[str, Any]:
        return commerce.update_product(sku, req, actor)

    @app.get("/admin/staff", dependencies=[Depends(require_secret)])
    def admin_list_staff(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
        return {"staff": [s.model_dump() for s in commerce.list_staff()]}

    @app.post(
        "/admin/staff",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_secret)],
    )
    def admin_create_staff(
        req: StaffCreateRequest,
        actor: dict[str, Any] = Depends(require_admin),
    ) -> Any:
        return commerce.create_staff(req, actor)

    @app.patch("/admin/staff/{user_id}", dependencies=[Depends(require_secret)])
    def admin_update_staff(
        user_id: str,
        req: StaffUpdateRequest,
        actor: dict[str, Any] = Depends(require_admin),
    ) -> Any:
        return commerce.update_staff(user_id, req, actor)

    @app.get("/admin/customers", dependencies=[Depends(require_secret)])
    def admin_list_customers(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
        return {"customers": commerce.list_customers()}

    @app.get("/admin/audit-logs", dependencies=[Depends(require_secret)])
    def admin_audit_logs(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
        return {"logs": commerce.list_audit_logs()}

    @app.get("/admin/settings", dependencies=[Depends(require_secret)])
    def admin_get_settings(_: dict[str, Any] = Depends(require_admin)) -> Any:
        return commerce.get_settings()

    @app.patch("/admin/settings", dependencies=[Depends(require_secret)])
    def admin_patch_settings(
        req: StoreSettingsModel,
        actor: dict[str, Any] = Depends(require_admin),
    ) -> Any:
        return commerce.update_settings(req, actor)

    return app


app = create_app()
