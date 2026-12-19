# Plan: Backend API, Supabase Auth/RBAC, API Secret, Rate Limits & Commerce

- Spec: specs/07-backend-api/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Build `backend/` with `FastAPI` loading `backend/.env` (falling back to root `.env`). Enforce defense-in-depth middleware: security headers, strict CORS (`FRONTEND_ORIGIN`), constant-time `hmac.compare_digest` verification of `X-API-Secret` against `API_SECRET` / `API_SECERT`, and sliding-window rate limiters (`SlidingWindowRateLimiter`) for Login (`5 / 15m` per email+IP), Signup (`3 / 60m` per IP), Chat/Triage (`12 / 1m` per user+IP), and Checkout (`5 / 10m` per user). Use a clean `StorageAdapter` interface with two implementations: `SupabaseStorageAdapter` (using `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` via `httpx` REST/Auth APIs in production) and `InMemoryStorageAdapter` (for deterministic offline `pytest` `TestClient` tests with zero network calls).

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `backend/.env.example` | new | Documents `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `API_SECRET`/`API_SECERT`, `GROQ_API_KEY`, `MODEL_NAME` |
| `backend/config.py` | new | Loads `backend/.env`, resolves `API_SECRET` or `API_SECERT`, Supabase settings, CORS origin, and rate-limit thresholds |
| `backend/security.py` | new | Constant-time `X-API-Secret` dependency, security-headers middleware, and `SlidingWindowRateLimiter` (login/signup/chat/checkout limits + `Retry-After`) |
| `backend/auth.py` | new | Supabase JWT / token verification + offline test auth provider, role (`customer`, `staff`, `admin`) and granular staff permission dependencies |
| `backend/schemas.py` | new | Strict Pydantic v2 models (email/phone/password length bounds, SKU/price validation, idempotency keys) |
| `backend/service.py` | new | Commerce & RBAC service (Supabase REST persistence + `Store` sync for carts, `QB-XXXX` checkout, product CRUD, staff management, settings, and `mask_pii` staff audit log) |
| `backend/app.py` | new | `create_app(...)` wiring Bonus 3 endpoints (`/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`) and `/auth/*`, `/products`, `/cart/*`, `/orders/*`, `/staff/*`, `/admin/*` |
| `backend/supabase_schema.sql` | new | Ready-to-run SQL schema & RLS policies for Supabase (`profiles`, `products`, `carts`, `orders`, `staff_audit_logs`, `store_settings`) |
| `requirements.txt` | changed | Add `fastapi`, `uvicorn`, `httpx` |
| `tests/test_api.py` | new | Offline `TestClient` + `FakeToolChatModel` tests covering Bonus 3, `X-API-Secret`, login/signup/chat rate limits, RBAC, cart/checkout, and audit logs |

## 3. Data
```sql
-- backend/supabase_schema.sql (Supabase Postgres tables with RLS enabled)
-- profiles: id (uuid references auth.users), name, email, phone, area, role ('customer'|'staff'|'admin'), active (bool), permissions (jsonb)
-- products: sku (pk), name, category, price, in_stock
-- carts: user_id, sku, qty
-- orders: order_id ('QB-1026'), user_id, customer_name, phone, area, note, status, placed_on, delivered_on, items (jsonb), delivery_fee, total
-- staff_audit_logs: audit_id, created_at, actor_id, actor_email, actor_role, action, target_id, details (jsonb, PII-masked)
```

## 4. Functions & Endpoints
| Endpoint / Component | Input | Output | Rules |
|---|---|---|---|
| `verify_api_secret` | `X-API-Secret` header | passes or `401` (`hmac.compare_digest`) | API-2, API-3 |
| `SlidingWindowRateLimiter` | `(bucket, subject_key, limit, window_s)` | passes or `429` + `Retry-After` | LIMIT-1 |
| `POST /auth/signup`, `POST /auth/login`, `GET /auth/me` | credentials / Supabase JWT | `{token, user}` (rate-limited) | AUTH-1, LIMIT-1 |
| `POST /chat`, `POST /approve`, `GET /tickets`, `/refunds`, `/logs/summary` | Bonus 3 payloads | guarded replies, HITL approvals, L7 summary | API-1, LIMIT-1 |
| `GET /products`, `POST /admin/products`, `PATCH /admin/products/{sku}` | query / product body | catalog items synced with `Store` | PROD-1, AUTH-2 |
| `GET /cart`, `POST /cart/items`, `PATCH /cart/items/{sku}`, `DELETE /cart/items/{sku}` | SKU, qty | `{items, subtotal, delivery_fee, total}` | CART-1 |
| `POST /orders/checkout`, `GET /my/orders` | `{area, note, payment_method, idempotency_key}` | `QB-XXXX` order (rate-limited) | CART-2, LIMIT-1 |
| `GET /staff/orders`, `PATCH /staff/orders/{id}/status`, `POST /staff/triage` | status / message | updated order / `TicketTriage` | AUTH-2, AUDIT-1 |
| `GET/POST/PATCH /admin/staff`, `GET /admin/audit-logs`, `GET /admin/customers`, `GET/PATCH /admin/settings` | admin payloads | RBAC updates, masked customers, audit entries | AUTH-1, AUTH-2, AUDIT-1 |

## 5. Screens
JSON REST API consumed exclusively through Next.js server Route Handlers (`frontend/my-app/app/api/...`) using `X-API-Secret` + user Bearer token.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_API3a_missing_or_wrong_api_secret_returns_401_and_sets_security_headers` | API-3a | `tests/test_api.py` |
| `test_LIMIT1a_login_brute_force_locked_after_5_attempts` | LIMIT-1a | `tests/test_api.py` |
| `test_LIMIT1b_signup_and_chat_rate_limits_return_429` | LIMIT-1b | `tests/test_api.py` |
| `test_API1a_chat_blocks_jailbreak_with_zero_model_calls` | API-1a | `tests/test_api.py` |
| `test_API1b_chat_refund_interrupt_and_approve_or_reject` | API-1b | `tests/test_api.py` |
| `test_API1c_tickets_refunds_and_logs_summary_endpoints` | API-1 | `tests/test_api.py` |
| `test_AUTH1a_customer_signup_login_and_admin_route_forbidden` | AUTH-1a | `tests/test_api.py` |
| `test_AUTH2a_staff_granular_permissions_enforced_and_updatable` | AUTH-2a | `tests/test_api.py` |
| `test_CART1a_CART2a_cart_free_delivery_threshold_and_checkout_masks_pii` | CART-1a, CART-2a | `tests/test_api.py` |
| `test_PROD1a_AUDIT1a_admin_product_crud_and_staff_audit_log` | PROD-1a, AUDIT-1a | `tests/test_api.py` |

## 7. Risks
- **Env variable typo (`API_SECERT` vs `API_SECRET`) and (`MODEL_NAME` vs `MODEL`):** Resolve both spellings in `backend/config.py` so existing `backend/.env` works immediately without unexpected `401` or missing-model errors.
- **Offline CI (`S8`):** Keep Supabase network calls strictly inside `SupabaseStorageAdapter` (selected only when `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` are live and not running offline unit tests) so `pytest` always passes with zero internet and zero `.env`.
