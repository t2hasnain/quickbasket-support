# Spec: Backend API, Auth/RBAC, Cart & Admin Operations

- Feature: Bonus 3 + Additional — FastAPI Backend, Auth, Cart/Checkout, Staff Roles & Admin Audit
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Expose QuickBasket's AI Support Copilot, HITL refund approvals, and structured logs over a secure HTTP API (Bonus 3), extended with real customer authentication, shopping cart and checkout, product management, role-based employee permissions (`staff` vs `admin`), and an immutable staff action audit log — without altering any core copilot contract interfaces.

## 2. User stories
- As a customer, I want to sign up, log in, add in-stock products to my cart, place an order (`QB-XXXX`), track my orders, request refunds, and chat with the AI Support Copilot without ever seeing an API key.
- As a staff member, I want to log into my employee account and perform only the actions permitted by my assigned role (approving/rejecting pending refunds with a reason, updating order delivery statuses, triaging/resolving tickets, or updating product stock).
- As an admin, I want full control to add/edit/deactivate staff accounts and their granular permissions, add/edit products in the catalog, inspect customers (with masked PII), configure store settings, and audit every action taken by any staff member.

## 3. Rules
- API-1 (Bonus 3 Contract): Provide `POST /chat` (`thread_id`, `message` → reply or pending refund interrupt), `POST /approve` (`thread_id`, `decision`, `reason` → resumes chat and logs decision), `GET /tickets`, `GET /refunds`, and `GET /logs/summary` enforcing all `G1`–`G10` guardrails and `L1`–`L7` logging.
- API-2 (Secret Isolation): The LLM API key lives strictly on the backend server environment and is never returned in any response, error payload, or log.
- AUTH-1 (Accounts & Roles): Every user has one primary role: `customer`, `staff`, or `admin`, with hashed passwords and signed bearer tokens. Customers can self-register (`signup`); `staff` accounts can only be created or modified by an `admin`; suspended accounts cannot log in or call protected endpoints.
- AUTH-2 (Granular Staff Permissions): Each `staff` account carries explicit boolean permissions (`can_approve_refunds`, `can_manage_orders`, `can_manage_tickets`, `can_manage_products`). Attempting an action without the corresponding permission (and without `admin` role) is refused (`403`).
- CART-1 (Cart & Stock Validation): Customers maintain an authenticated shopping cart. Only existing, `in_stock` products with quantity `>= 1` can be added. Cart totals compute line totals, subtotal, delivery fee (`Rs 0` when subtotal `>= Rs 5,000`, otherwise `Rs 150` per store policy), and grand total.
- CART-2 (Checkout to Order): Checking out a non-empty cart creates a new order with a sequential `QB-XXXX` ID (`status="placed"`, `placed_on=today`), masks any PII when read (`R3`–`R5`), clears the customer's cart, and scopes `GET /my/orders` so customers only see their own orders.
- PROD-1 (Catalog Management): Anyone can browse products (`GET /products` with category/query filtering). Only `admin` or `staff` with `can_manage_products` can add a new product (unique SKU, valid R10 category, positive integer price, stock boolean) or edit existing product price/stock.
- AUDIT-1 (Staff & Admin Audit Log): Every state-changing action by `staff` or `admin` (refund approval/rejection, order status change, product add/update, staff creation/role change, settings update) appends an audit entry recording timestamp, actor ID/email/role, action type, target ID, and PII-masked details. Only `admin` can view the full staff audit log and store settings.

## 4. Acceptance criteria
- API-1a: Given `POST /chat` with a jailbreak message, when called, then the model receives 0 calls, the G3 blocked reply is returned, and `guardrail_blocked` is logged.
- API-1b: Given `POST /chat` triggers `issue_refund` on `QB-1003` (`E-401`), when called, then the response indicates `status="pending_approval"` with the refund details and no refund is issued yet; when `POST /approve` is called with `decision="approve"`, then `RF-0001` is recorded, `approval` is logged, and the resumed reply is returned.
- AUTH-1a: Given a new customer signs up and logs in, when calling `GET /auth/me`, then their profile (`role="customer"`) is returned; when calling `/admin/staff`, then `403` is returned.
- AUTH-2a: Given a `staff` user with `can_approve_refunds=False` and `can_manage_products=False`, when calling `POST /approve` or `POST /admin/products`, then `403` is returned and nothing changes; when `admin` grants `can_manage_products=True`, then product updates succeed.
- CART-1a: Given a customer adds `2 × F-102` (`Rs 260`) to cart, when fetching `GET /cart`, then subtotal is `520`, delivery fee is `150`, and total is `670`; when adding `1 × E-401` (`Rs 6,500`), then delivery fee becomes `0`.
- CART-1b: Given out-of-stock SKU `F-104`, when a customer tries to add it to cart, then it is refused with `400`.
- CART-2a: Given a customer checks out a non-empty cart with area `"Clifton"` and note `"Call 0333-1112233"`, when `POST /orders/checkout` succeeds, then a `QB-XXXX` order is created, the cart becomes empty, and reading the order masks the phone and note (`[PHONE]`).
- PROD-1a: Given an `admin` creates product `G-299` (`"Organic Honey (500g)"`, `grocery`, `Rs 1200`, `in_stock=True`), when customers search `"honey"`, then `G-299` appears in catalog and copilot product search.
- AUDIT-1a: Given a `staff` member approves a refund and an `admin` creates a new staff user, when `admin` requests `GET /admin/audit-logs`, then both actions appear in chronological order with actor email, role, action name, and target ID.

## 5. Edge cases
- Suspended staff token used mid-session: immediately rejected (`403`) on the next API request.
- Checking out an empty cart or a cart whose item just went out of stock before checkout: refused cleanly without creating an order ID.
- Duplicate email on signup or duplicate SKU on product creation: refused with `409` conflict.

## 6. Not included
- Real third-party payment gateway charges (QuickBasket policy is Cash on Delivery / Card on Delivery).
- SMS or WhatsApp webhook delivery.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Will adding FastAPI break the lead's hidden tests on `copilot/`? | No — keep FastAPI in `backend/` and keep `copilot/` signatures unchanged. |
| Can a customer approve their own refund via `POST /approve`? | In authenticated mode, only `admin` or `staff` with `can_approve_refunds` can approve refunds (while test-client factory allows Bonus 3 contract testing cleanly). |

## 8. Change log
- v1 (2026-12-19): first version combining Bonus 3 FastAPI contract + Auth/RBAC, Cart/Checkout, Catalog CRUD, and Admin Audit Log
