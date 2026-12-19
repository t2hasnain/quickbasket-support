# Spec: QuickBasket Next.js Frontend (Customer Store, Staff Desk & Admin Panel)

- Feature: Bonus 4 + Additional — Modern Multi-Role Next.js Web App (`frontend/my-app`, `BRANDING.md` compliant)
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Build QuickBasket's web interface inside the Next.js application (`frontend/my-app`) following `BRANDING.md` with zero AI slop — using Supabase public config in the browser, a secure server-side Next.js API proxy that signs requests to FastAPI with the shared API secret (never exposed to the browser), graceful rate-limit feedback (`429`), and three distinct workspaces for Customers (Storefront + Cart + Orders/Refunds + AI Copilot), Staff (permission-gated Operations Desk), and Admins (Employee RBAC, Catalog CRUD, Settings & Staff Audit Logs).

## 2. User stories
- As a security-conscious architect, I want the browser bundle to receive only the public Supabase URL and public anon key while the Next.js server attaches the shared API secret when calling FastAPI, so no secret API key or LLM key ever reaches browser DevTools.
- As a customer, I want to sign up or log in (with clear cooldown feedback if rate-limited), browse products, manage my cart with live `Rs 5,000` free-delivery progress, check out into a `QB-XXXX` order, view my orders and refund eligibility, and chat with the AI Support Copilot.
- As a staff member, I want a separate `/staff` operations desk showing only the tabs my assigned permissions allow — approving/rejecting waiting HITL refunds with a mandatory reason, updating order delivery status, triaging messages, or toggling stock.
- As an admin, I want a separate `/admin` control panel to create/suspend staff accounts, configure granular staff permissions, add/edit products, view masked customer info, adjust store settings, and audit every staff action alongside AI guardrail summaries.

## 3. Rules
- UI-1 (Brand & Anti-Slop Compliance): All pages in `frontend/my-app` adhere strictly to `BRANDING.md` (`#14532D` Deep Herb Green, `#D97706` Saffron, `#FAF9F6` / `#F4F5F4` surfaces, `Plus Jakarta Sans` + `Inter` + `JetBrains Mono`, `tabular-nums` for `Rs X,XXX`, crisp SVG icons, zero purple/neon gradients, zero glassmorphism blur, zero `alert()` popups).
- UI-2 (Environment & BFF Secret Boundary):
  - Browser-exposed env vars are strictly limited to `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`.
  - Server-only Next.js env vars (`BACKEND_URL` and `API_SECRET` / `API_SECERT`, never prefixed with `NEXT_PUBLIC_`) are read exclusively inside Next.js server Route Handlers to send `X-API-Secret` + the user's Bearer token to FastAPI.
  - Zero LLM keys (`GROQ_API_KEY` / `GOOGLE_API_KEY`) and zero `SUPABASE_SERVICE_ROLE_KEY` ever exist in `frontend/my-app`.
- UI-3 (Auth, Role Routing & Rate-Limit UX): Login and Signup validate inputs inline and surface `429 Too Many Requests` lockouts clearly with remaining wait time (`Retry-After`). Authenticated users route automatically by role (`customer` → `/`, `staff` → `/staff`, `admin` → `/admin`), blocking cross-role route access.
- UI-4 (Customer Storefront, Cart, Orders & Copilot): Out-of-stock items cannot be added; cart computes `Rs 150` delivery fee (`Rs 0` at `>= Rs 5,000`); checkout submits an idempotency key to prevent duplicate orders; `/orders` displays order status, policy windows, refund statuses, and integrates with the AI Support Copilot (`/support` or drawer).
- UI-5 (Permission-Gated Staff Desk `/staff`): Displays HITL Pending Refunds (Approve/Reject + mandatory reason), Tickets & AI Triage, Orders, and Stock — hiding or locking actions not granted in the staff user's permissions.
- UI-6 (Admin Control Panel `/admin`): Provides Team & Role Management (add employee, toggle granular permissions, activate/suspend), Product Catalog CRUD, Masked Customer Directory, Store Settings, Staff Action Audit Log, and Copilot Guardrail Summary.

## 4. Acceptance criteria
- UI-1a: Given any rendered screen in `frontend/my-app`, when inspected, then it matches `BRANDING.md` tokens and typography with zero purple/neon gradients and tabular `Rs` formatting.
- UI-2a: Given `next build` output in `frontend/my-app/.next/static`, when scanned, then `API_SECRET`, `API_SECERT`, `SUPABASE_SERVICE_ROLE_KEY`, and `GROQ_API_KEY` do not appear anywhere in client bundles, while server proxy calls succeed with `X-API-Secret`.
- UI-3a: Given 5 failed login attempts (or >3 signups/hr), when FastAPI returns `429` with `Retry-After`, then the Next.js form disables submission temporarily and displays a calm inline countdown banner.
- UI-4a: Given a customer logs in, adds items, checks out, and requests a refund in Copilot chat, then the new `QB-XXXX` order appears in `My Orders` and the chat displays a `"Waiting for Staff Approval"` status card.
- UI-5a: Given a logged-in `staff` user approves or rejects a pending refund with a reason in `/staff`, then the HITL queue updates, the customer chat resumes cleanly, and restricted tabs honor the staff member's permission flags.
- UI-6a: Given an `admin` creates a staff user and adds a new product in `/admin`, then the product appears on `/` immediately and both actions appear in `/admin` Staff Audit Logs.

## 5. Edge cases
- Double-clicking **Place Order** or **Approve Refund**: buttons disable immediately and send idempotency tokens so duplicate orders/approvals cannot fire.
- Urdu and Roman Urdu text in Copilot chat and Ticket Triage renders cleanly with `dir="auto"`.
- Missing or expired Supabase session during an open tab redirects cleanly to `/login` without crashing client state.

## 6. Not included
- Putting `SUPABASE_SERVICE_ROLE_KEY` or `GROQ_API_KEY` inside `frontend/my-app`.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which frontend framework is used? | Next.js 16 (App Router, React 19, TypeScript, Tailwind CSS v4) already installed in `frontend/my-app`. |
| How does the frontend send the API secret without leaking it to browsers? | Through a Next.js server Route Handler (`/api/qb/[...path]`) that reads server-only `API_SECRET` / `API_SECERT` and forwards requests to FastAPI. |

## 8. Change log
- v1 (2026-12-19): initial frontend spec
- v2 (2026-12-19): updated specifically for Next.js 16 (`frontend/my-app`), public Supabase client env (`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`), server-only `API_SECRET`/`API_SECERT` BFF proxy, and rate-limit (`429`) UX
