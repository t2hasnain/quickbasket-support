# Spec: Backend API, Supabase Auth/RBAC, API Secret, Rate Limits & Commerce

- Feature: Bonus 3 + Additional — Secure FastAPI Backend, Supabase Integration, Shared API Secret, Rate Limits, Cart/Checkout & Admin Audit
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Expose QuickBasket's AI Support Copilot, HITL refund approvals, and structured logs over a hardened HTTP API (Bonus 3), backed by Supabase authentication/persistence, constant-time shared API-secret verification between the Next.js server and FastAPI, strict per-user and per-IP rate limits (login, signup, chat, checkout), shopping cart and checkout, role-based employee permissions (`staff` vs `admin`), and an immutable staff action audit log — while keeping all core `copilot/` contract tests running 100% offline.

## 2. User stories
- As a security engineer, I want backend secrets (Supabase service-role key, LLM API key, and shared API secret) kept strictly in `backend/.env`, verified on server-to-server requests, and protected by strict login, signup, and chat rate limits, so that brute-force attacks, bot signups, and direct unauthorized API abuse are blocked.
- As a customer, I want to sign up and log in securely via Supabase-backed auth, manage my shopping cart, check out into a `QB-XXXX` order, track my orders and refund statuses, and chat with the AI Support Copilot.
- As a staff member, I want to log into my employee account and execute only the actions allowed by my assigned role permissions (HITL refund approve/reject with reason, order status updates, ticket triage, or stock updates).
- As an admin, I want to add/edit/suspend staff accounts and permissions, add/edit catalog products, view masked customer records, update store settings, and inspect the complete Staff Action Audit Log.

## 3. Rules
- API-1 (Bonus 3 Contract): Provide `POST /chat` (`thread_id`, `message` → reply or pending refund interrupt), `POST /approve` (`thread_id`, `decision`, `reason` → resumes chat and logs decision), `GET /tickets`, `GET /refunds`, and `GET /logs/summary` enforcing all `G1`–`G10` guardrails and `L1`–`L7` logging.
- API-2 (Environment & Secret Isolation): `backend/.env` holds `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `API_SECRET` (also accepting `API_SECERT`), and LLM model keys (`GROQ_API_KEY`, `MODEL_NAME`, `STORE_TODAY`, `REQUESTS_PER_MINUTE`). None of these secrets are ever exposed in responses, errors, or logs.
- API-3 (Shared API Secret Handshake & Headers): Requests arriving from the Next.js server proxy must carry a valid `X-API-Secret` header verified in constant time against `backend/.env` (`API_SECRET` / `API_SECERT`), alongside strict CORS origin allowlisting and security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`).
- LIMIT-1 (Login, Signup & Endpoint Rate Limits):
  - **Login limit:** At most `5` failed login attempts within `15 minutes` per user email and per IP; exceeding returns `429 Too Many Requests` with `Retry-After` and records a security event.
  - **Signup limit:** At most `3` signups per `60 minutes` per IP, enforcing valid email format, Pakistani phone format, and minimum 8-character password.
  - **Chat & Triage limit:** At most `12` requests per minute per authenticated user (or IP) on `/chat` and `/staff/triage`, in addition to `G9` (`8` model calls/turn, `2` `issue_refund` calls/chat).
  - **Checkout & Mutation limit:** At most `5` checkouts per `10 minutes` per user, with idempotency protection against duplicate double-click submissions.
- AUTH-1 (Supabase Auth & Roles): Users authenticate via Supabase Auth JWTs (with an offline-compatible repository adapter for `pytest`) and hold one primary role: `customer`, `staff`, or `admin`. Customers can self-register; `staff` accounts can only be created or modified by an `admin`; suspended accounts are denied immediately (`403`).
- AUTH-2 (Granular Staff Permissions): Each `staff` account carries explicit boolean permissions (`can_approve_refunds`, `can_manage_orders`, `can_manage_tickets`, `can_manage_products`). Actions outside a staff user's granted permissions return `403`.
- CART-1 (Cart & Policy Math): Only existing, `in_stock` products (`qty >= 1`) can be added to a customer's cart. Delivery fee is `Rs 0` when subtotal `>= Rs 5,000`, otherwise `Rs 150`.
- CART-2 (Checkout to Order): Checkout creates a sequential `QB-XXXX` order (`status="placed"`, `placed_on=today`), clears the cart, masks PII (`R3`–`R5`) on every read, and restricts `/my/orders` to the authenticated customer.
- PROD-1 (Catalog CRUD): Anyone can browse `GET /products`; only `admin` or `staff` with `can_manage_products` can create/edit products.
- AUDIT-1 (Staff & Admin Audit Log): Every staff/admin mutation (refund approval/rejection, order status update, product add/edit, staff creation/permission update, settings update, login lockout) records timestamp, actor email/role, action, target ID, and PII-masked details. Only `admin` can read `/admin/audit-logs` and `/admin/settings`.

## 4. Acceptance criteria
- API-1a: Given `POST /chat` with a jailbreak message, when called with valid API secret, then 0 model calls occur, G3 reply is returned, and `guardrail_blocked` is logged.
- API-1b: Given `POST /chat` triggers `issue_refund` on `QB-1003` (`E-401`), when paused and approved via `POST /approve` by permitted staff/admin, then `RF-0001` is issued, `approval` is logged, and the resumed reply is returned.
- API-3a: Given `API_SECRET` (or `API_SECERT`) is configured on the backend, when a request omits `X-API-Secret` or sends a wrong secret, then `401 Unauthorized` is returned before reaching business logic, and security headers are present on every response.
- LIMIT-1a: Given 5 consecutive failed logins for the same email (or IP), when a 6th login attempt is sent within 15 minutes, then `429 Too Many Requests` with `Retry-After` is returned even if the password is correct during lockout.
- LIMIT-1b: Given 3 signups from the same IP within an hour (or >12 `/chat` messages in a minute from one user), when the next request arrives, then `429 Too Many Requests` is returned.
- AUTH-1a & AUTH-2a: Given a customer token or a `staff` user lacking `can_manage_products`, when calling `/admin/staff` or `POST /admin/products`, then `403` is returned; when `admin` enables `can_manage_products`, product edits succeed.
- CART-1a & CART-2a: Given a customer adds items to cart, checks out (`< Rs 5,000` → `Rs 150` fee; `>= Rs 5,000` → `Rs 0` fee), then a `QB-XXXX` order is created with masked PII and the cart resets to empty.
- PROD-1a & AUDIT-1a: Given an `admin` creates product `G-299` and a `staff` member approves a refund, then `G-299` appears in product search and both events appear in `GET /admin/audit-logs`.

## 5. Edge cases
- `backend/.env` uses `API_SECERT` spelling while `frontend/.env.local` uses `API_SECRET` (or `API_SECERT`): backend reads `os.getenv("API_SECRET") or os.getenv("API_SECERT")` so both work seamlessly.
- Offline CI / `pytest` runs (`S8`) where Supabase network and `.env` are absent: `create_app()` accepts an injected in-memory auth/storage adapter and `FakeToolChatModel` so 100% of unit/API tests run offline.
- Suspended staff member with an active Supabase JWT: backend checks live profile `active` status on every request and rejects suspended users immediately (`403`).

## 6. Not included
- Exposing `SUPABASE_SERVICE_ROLE_KEY`, `API_SECRET`, or `GROQ_API_KEY` to any browser client.
- Third-party card payment processing (Cash / Card on Delivery only).

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which keys go in `backend/.env` vs `frontend/my-app/.env.local`? | `backend/.env` holds `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_ANON_KEY`, `API_SECRET`/`API_SECERT`, and `GROQ_API_KEY`/`MODEL_NAME`. Frontend browser only ever sees `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` (while Next.js server routes read `API_SECRET`/`API_SECERT` server-side). |

## 8. Change log
- v1 (2026-12-19): initial FastAPI + RBAC + Cart + Audit spec
- v2 (2026-12-19): added Supabase env integration, server-to-server `API_SECRET`/`API_SECERT` verification, and per-user/IP rate limits for login, signup, chat, and checkout
