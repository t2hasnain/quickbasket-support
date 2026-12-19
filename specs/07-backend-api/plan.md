# Plan: Backend API, Auth/RBAC, Cart & Admin Operations

- Spec: specs/07-backend-api/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Create a clean `backend/` package powered by `FastAPI` using an app factory `create_app(model=None, store=None, log_path="logs/copilot.jsonl")` so offline tests inject `FakeToolChatModel` with zero real API calls. Layer `CommerceService` over `Store` to manage users (`customer`, `staff`, `admin` with PBKDF2-SHA256 password hashing and HMAC-SHA256 bearer tokens), per-customer carts, checkout into `Store`, catalog mutations, settings, and an append-only `StaffAuditLog` (masked via `mask_pii`).

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `backend/__init__.py` | new | Package marker |
| `backend/schemas.py` | new | Pydantic request/response schemas for Auth, Cart, Orders, Products, Chat/HITL, Staff, Audit, Settings |
| `backend/auth.py` | new | Password hashing (PBKDF2), signed token issue/verify, FastAPI role & permission dependencies |
| `backend/service.py` | new | Users, staff permissions, carts, checkout (`QB-XXXX`), product CRUD, settings, and staff audit log |
| `backend/app.py` | new | `create_app(...)` with Bonus 3 routes (`/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`) + `/auth/*`, `/products`, `/cart/*`, `/orders/*`, `/staff/*`, `/admin/*` |
| `requirements.txt` | changed | Add `fastapi`, `uvicorn`, `httpx` |
| `tests/test_api.py` | new | Offline FastAPI `TestClient` suite covering Bonus 3 endpoints, RBAC, cart/checkout, product CRUD, and audit logs |

## 3. Data
```python
# User & Staff Permissions
User = {
    "user_id": "U-0002",
    "name": "Sara Khan",
    "email": "sara@quickbasket.pk",
    "role": "staff",  # "customer" | "staff" | "admin"
    "active": True,
    "permissions": {
        "can_approve_refunds": True,
        "can_manage_orders": True,
        "can_manage_tickets": True,
        "can_manage_products": False,
    },
}

# Staff Audit Entry
AuditEntry = {
    "audit_id": "AUD-0001",
    "time": "2026-12-21T14:20:00",
    "actor_email": "sara@quickbasket.pk",
    "actor_role": "staff",
    "action": "refund.approve",
    "target_id": "thread-123",
    "details": {"decision": "approve", "reason": "Verified damaged kettle"},
}
```

## 4. Functions & Endpoints
| Endpoint | Input | Output | Rules |
|---|---|---|---|
| `POST /chat` | `{thread_id, message}` | `{thread_id, status, reply, pending_refunds}` | API-1, API-2, G1–G10 |
| `POST /approve` | `{thread_id, decision, reason}` | `{thread_id, status, reply}` | API-1, G8, L6, AUDIT-1 |
| `GET /tickets`, `/refunds`, `/logs/summary` | auth / query | lists & L7 summary | API-1 |
| `POST /auth/signup`, `/auth/login`, `GET /auth/me` | credentials / token | `{token, user}` | AUTH-1 |
| `GET /products`, `POST /admin/products`, `PATCH /admin/products/{sku}` | filter / product body | product list / item | PROD-1, AUTH-2 |
| `GET /cart`, `POST /cart/items`, `PATCH /cart/items/{sku}`, `DELETE /cart/items/{sku}` | SKU, qty | `{items, subtotal, delivery_fee, total}` | CART-1 |
| `POST /orders/checkout`, `GET /my/orders` | `{area, note, payment_method}` | created `QB-XXXX` order / customer orders | CART-2, R3–R5 |
| `GET /staff/orders`, `PATCH /staff/orders/{id}/status`, `POST /staff/triage` | status / message | updated order / `TicketTriage` | AUTH-2, AUDIT-1 |
| `GET /admin/staff`, `POST /admin/staff`, `PATCH /admin/staff/{id}` | staff payload | staff account & permissions | AUTH-1, AUTH-2, AUDIT-1 |
| `GET /admin/audit-logs`, `GET /admin/customers`, `GET/PATCH /admin/settings` | filters / settings | audit list, masked customers, settings | AUDIT-1 |

## 5. Screens
JSON REST API (+ automatic OpenAPI docs at `/docs` during development) consumed by the Frontend SPA (`specs/08-frontend-app/`).

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_API1a_chat_blocks_jailbreak_with_zero_model_calls` | API-1a | `tests/test_api.py` |
| `test_API1b_chat_refund_interrupt_and_approve_or_reject` | API-1b | `tests/test_api.py` |
| `test_API1c_tickets_refunds_and_logs_summary_endpoints` | API-1 | `tests/test_api.py` |
| `test_AUTH1a_customer_signup_login_and_admin_route_forbidden` | AUTH-1a | `tests/test_api.py` |
| `test_AUTH2a_staff_granular_permissions_enforced_and_updatable` | AUTH-2a | `tests/test_api.py` |
| `test_CART1a_cart_totals_and_free_delivery_threshold` | CART-1a | `tests/test_api.py` |
| `test_CART1b_out_of_stock_product_refused_in_cart` | CART-1b | `tests/test_api.py` |
| `test_CART2a_checkout_creates_order_masks_pii_and_clears_cart` | CART-2a | `tests/test_api.py` |
| `test_PROD1a_admin_adds_product_visible_in_catalog_and_store` | PROD-1a | `tests/test_api.py` |
| `test_AUDIT1a_staff_and_admin_actions_recorded_in_audit_log` | AUDIT-1a | `tests/test_api.py` |

## 7. Risks
- **Contract safety:** Never modify `Store.__init__` or the 8 contract methods on `Store` in incompatible ways; add any new helper methods cleanly or manage commerce state in `backend/service.py` referencing the shared `Store` instance so new orders/products immediately work inside AI Copilot tool calls!
- **HITL tracking across HTTP requests:** Store pending interrupt metadata keyed by `thread_id` in the app instance (never module globals) so `/staff/pending-refunds` and `POST /approve` display exact order/SKU/amount awaiting sign-off.
