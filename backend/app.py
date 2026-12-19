"""FastAPI application factory for QuickBasket Copilot, Auth/RBAC, Cart, Staff & Admin API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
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
from copilot.config import get_model
from copilot.logs import log_event, summarize_logs
from copilot.store import Store
from copilot.triage import triage_message


def _extract_agent_turn(result: dict[str, Any]) -> tuple[str, list[dict[str, Any]], list[str]]:
    """Extract final reply, pending HITL refund actions, and tools used from an agent run."""
    final_reply = ""
    tools_used: list[str] = []
    for msg in result.get("messages", []):
        if isinstance(msg, AIMessage):
            for tc in getattr(msg, "tool_calls", []) or []:
                name = tc.get("name")
                if name:
                    tools_used.append(str(name))
            if msg.content:
                final_reply = str(msg.content)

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
    return final_reply, pending, tools_used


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

    # Lazy agent holder so importing backend.app never requires an LLM key until /chat or /triage runs
    agent_holder: dict[str, Any] = {"model": model, "agent": None}
    pending_refunds_by_thread: dict[str, dict[str, Any]] = {}

    def _get_model_and_agent() -> tuple[BaseChatModel, Any]:
        if agent_holder["model"] is None:
            agent_holder["model"] = get_model()
        if agent_holder["agent"] is None:
            agent_holder["agent"] = build_agent(
                agent_holder["model"],
                active_store,
                log_path=str(resolved_log_path),
            )
        return agent_holder["model"], agent_holder["agent"]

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

        _, agent = _get_model_and_agent()
        result = agent.invoke(
            {"messages": [{"role": "user", "content": req.message}]},
            config={"configurable": {"thread_id": req.thread_id}},
        )
        reply, pending, tools_used = _extract_agent_turn(result)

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
            }

        return {
            "thread_id": req.thread_id,
            "status": "completed",
            "reply": reply,
            "pending_refunds": [],
            "tools_used": tools_used,
        }

    @app.post("/approve", dependencies=[Depends(require_secret)])
    def approve_endpoint(
        req: ApproveRequest,
        actor: dict[str, Any] = Depends(require_perm("can_approve_refunds")),
    ) -> dict[str, Any]:
        _, agent = _get_model_and_agent()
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
        reply, still_pending, tools_used = _extract_agent_turn(result)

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
        return {"tickets": active_store.list_tickets()}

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
        llm, _ = _get_model_and_agent()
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
