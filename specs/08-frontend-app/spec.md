# Spec: QuickBasket Web Frontend (Customer Store, Staff Desk & Admin Panel)

- Feature: Bonus 4 + Additional — Modern Multi-Role Web Frontend (`BRANDING.md` compliant)
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Deliver a fast, professional, zero-AI-slop web application aligned strictly with `BRANDING.md` that gives QuickBasket three distinct, role-appropriate workspaces — a warm Customer Storefront with Cart/Checkout/Orders/Support Chat, a permission-gated Staff Operations Desk with HITL refund approvals and ticket triage, and a full Admin Control Panel for employee management, catalog CRUD, settings, and staff audit logs — talking exclusively to the backend so no LLM API key ever reaches the browser.

## 2. User stories
- As a customer, I want to sign up or log in, browse and search groceries by category, build a cart with live free-delivery progress (`>= Rs 5,000`), check out with Cash/Card on Delivery, track my orders and refund statuses, and chat with the QuickBasket AI Copilot in a clean interface.
- As a staff member, I want a focused operations desk that shows only the modules my role permits — letting me review and approve/reject waiting refunds with a reason, update order statuses, triage English/Urdu/Roman Urdu messages, and adjust product stock.
- As an admin, I want a dedicated control panel to add or suspend staff accounts, toggle individual staff permissions, add/edit catalog products, view masked customer records, update store settings, and inspect both the Staff Action Audit Log and AI Copilot guardrail metrics.

## 3. Rules
- UI-1 (Brand & Anti-Slop Compliance): Every screen follows `BRANDING.md` — Deep Herb Green (`#14532D`), Warm Saffron (`#D97706`), alabaster/stone surfaces (`#FAF9F6` / `#F4F5F4`), tabular `Rs X,XXX` numerals, monospace IDs (`QB-1001`, `RF-0001`, `T-0001`), crisp SVG icons, and zero purple/neon gradients, glassmorphism blur, or browser `alert()` popups.
- UI-2 (Zero Browser Secrets): The frontend communicates only with the backend REST API; no LLM API key or secret environment variable is bundled or sent to the browser.
- UI-3 (Authentication & Role Routing): Unauthenticated users can browse the catalog and access Login / Customer Signup; signing in routes `customer` to `/`, `staff` to `/staff`, and `admin` to `/admin`, blocking unauthorized route access cleanly.
- UI-4 (Customer Cart, Checkout & Refund UX): Out-of-stock products cannot be added to cart; cart displays itemized quantities, subtotal, `Rs 150` delivery fee (waived at `>= Rs 5,000`), Karachi area selection, and delivery note; customer order view shows per-item refund eligibility hints and launches or tracks refund requests and AI Copilot chats.
- UI-5 (Permission-Aware Staff Desk): `/staff` displays Pending HITL Refunds (requiring explicit `approve` or `reject` + reason), Tickets & AI Triage, Order Status management, and Catalog Stock — hiding or disabling actions when the logged-in staff user lacks the corresponding permission.
- UI-6 (Admin Control Panel): `/admin` provides Staff Management (add employee, edit granular permissions, activate/suspend), full Product CRUD (create new SKU, edit price/category/stock), Masked Customer Directory, Store Settings, Staff Action Audit Log, and Copilot Guardrail Log Summary.

## 4. Acceptance criteria
- UI-1a: Given any page in the frontend, when inspected, then styling uses `BRANDING.md` CSS tokens (`#14532D`, `#FAF9F6`, `tabular-nums`, `Rs` formatting) with zero purple/neon gradients and zero raw JSON dumps.
- UI-2a: Given the built frontend assets and browser network requests, when inspected, then no `GROQ_API_KEY` or `GOOGLE_API_KEY` exists anywhere in client code or responses.
- UI-3a: Given a customer signs up and logs in, when navigating to `/admin` or `/staff`, then access is blocked and redirected; when logging in as `staff` or `admin`, then the respective operational workspace loads immediately.
- UI-4a: Given a customer adds items to cart, checks out, and opens `My Orders`, then the new `QB-XXXX` order appears with accurate delivery fee math, and requesting a refund via Copilot chat pauses with a clear `"Waiting for Staff Approval"` card.
- UI-5a: Given a pending refund in `/staff`, when a permitted staff member enters a reason and clicks **Approve** (or **Reject**), then the refund queue updates immediately, the customer chat receives the resumed reply, and unpermitted modules are locked for restricted staff roles.
- UI-6a: Given an `admin` adds a new staff member with custom permissions and adds a new product in `/admin`, then the new product immediately appears on the Customer Storefront, the new staff member can log into `/staff`, and both actions appear in `/admin/logs` (Staff Audit Log).

## 5. Edge cases
- Expired or revoked token (e.g., admin suspends a staff member while logged in): next action cleanly clears session and redirects to `/login` with an inline notice.
- Long Urdu / Roman Urdu messages in Copilot chat and Ticket Triage: wrap cleanly with proper UTF-8 font fallback and `dir="auto"` text alignment.
- Empty states (empty cart, zero pending refunds, zero search matches): show concise, actionable empty states rather than blank white boxes.

## 6. Not included
- Native mobile iOS/Android apps (responsive desktop + mobile web is included).
- External third-party OAuth providers (uses self-contained email/password auth against the FastAPI backend).

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Should Customer, Staff, and Admin share one cluttered sidebar? | No. Customers get a clean retail header + cart drawer; Staff and Admin get a high-density operational shell tailored to their role. |

## 8. Change log
- v1 (2026-12-19): first version combining Bonus 4 Frontend + Customer Cart/Checkout/Orders, Staff Desk, and Admin Panel per `BRANDING.md`
