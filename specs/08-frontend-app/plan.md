# Plan: QuickBasket Next.js Frontend (Customer Store, Staff Desk & Admin Panel)

- Spec: specs/08-frontend-app/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Build inside the existing **Next.js 16.5 App Router** project at `frontend/my-app` (React 19, TypeScript, Tailwind CSS v4). Configure `app/globals.css` with exact `BRANDING.md` design tokens (`--qb-primary: #14532D`, `--qb-accent: #D97706`, `--qb-bg: #FAF9F6`, `--qb-bg-ops: #F4F5F4`, fonts, and `tabular-nums`). Use `@supabase/supabase-js` on the client with `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` only, and route all FastAPI calls through a Next.js server Route Handler (`app/api/qb/[...path]/route.ts`) that reads server-only `BACKEND_URL` and `API_SECRET` (or `API_SECERT`), attaches `X-API-Secret`, forwards `Authorization: Bearer <token>` and `X-Forwarded-For`, and relays `429 Retry-After` headers for clean rate-limit banners.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `frontend/my-app/.env.example` | new | Documents `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, and server-only `BACKEND_URL` + `API_SECRET` |
| `frontend/my-app/package.json` | changed | Add `@supabase/supabase-js` and `lucide-react` to existing Next.js 16.5 setup |
| `frontend/my-app/app/globals.css` & `app/layout.tsx` | changed | Apply `BRANDING.md` CSS tokens, `Plus Jakarta Sans` / `Inter` / `JetBrains Mono` Google fonts, and `AuthProvider` |
| `frontend/my-app/app/api/qb/[...path]/route.ts` | new | Server-only BFF proxy attaching `X-API-Secret` (`API_SECRET` / `API_SECERT`) and forwarding user JWT + client IP to FastAPI |
| `frontend/my-app/lib/supabase.ts` & `lib/api.ts` | new | Browser Supabase client (`NEXT_PUBLIC_*` only) + typed `/api/qb/*` fetcher with `429 Retry-After` parsing |
| `frontend/my-app/context/AuthContext.tsx` | new | Session, role (`customer` / `staff` / `admin`), permissions, login/signup/logout state |
| `frontend/my-app/app/login/page.tsx` & `app/signup/page.tsx` | new | Role-aware Login & Customer Signup pages with inline validation and rate-limit cooldown banner |
| `frontend/my-app/app/page.tsx` & `components/CartDrawer.tsx` | changed / new | Customer Storefront catalog, search, category pills, `Rs 5,000` free-delivery progress, and Cart/Checkout drawer |
| `frontend/my-app/app/orders/page.tsx` & `app/support/page.tsx` | new | Customer `My Orders`, refund eligibility/status badges, and QuickBasket AI Support Copilot chat |
| `frontend/my-app/app/staff/page.tsx` | new | Permission-gated Staff Operations Desk (HITL Refund Approve/Reject, Tickets & AI Triage, Orders, Stock) |
| `frontend/my-app/app/admin/page.tsx` | new | Admin Control Panel (Add/Edit Staff & Permissions, Product CRUD, Masked Customers, Settings, Staff Audit & Guardrail Logs) |

## 3. Data
```typescript
// Browser -> Next.js BFF (/api/qb/...) -> FastAPI (with X-API-Secret + Bearer JWT)
interface ApiError {
  status: number;
  message: string;
  retryAfterSeconds?: number; // populated on 429 Too Many Requests
}
```

## 4. Routes & Modules
| Next.js Route | Role | What it renders / does | Rules |
|---|---|---|---|
| `/api/qb/[...path]` (Server Route Handler) | Server-only | Reads `API_SECRET`/`API_SECERT`, calls FastAPI with `X-API-Secret` + user JWT | UI-2 |
| `/login`, `/signup` | Public | Supabase-backed auth forms, rate-limit countdown (`429`), role redirect | UI-1, UI-3 |
| `/`, `/orders`, `/support` | Public browse / `customer` | Storefront grid, `CartDrawer` (`Rs 5,000` rule, idempotent checkout), Orders & Copilot chat | UI-1, UI-4 |
| `/staff` | `staff`, `admin` | Permission-gated HITL Refund Approvals, Ticket Triage, Order Status, Stock | UI-5 |
| `/admin` | `admin` | Staff RBAC manager, Product Catalog CRUD, Customers, Settings, Staff Audit & Guardrail Logs | UI-6 |

## 5. Screens
1. **Login & Signup (`/login`, `/signup`):** Warm alabaster (`#FAF9F6`), QuickBasket Karachi header, inline field errors, and rate-limit cooldown alert when `429` triggers.
2. **Customer Storefront, Cart, Orders & Copilot (`/`, `/orders`, `/support`):** Category tabs, SKU/name search, free-delivery bar, slide-over Cart/Checkout drawer, Order history with refund status, and AI Copilot chat with tool chips & HITL hold notice.
3. **Staff Desk (`/staff`):** Neutral stone (`#F4F5F4`), compact sidebar, live `Pending Refunds` badge, Approve/Reject + mandatory reason cards, Ticket Triage classifier, and Order status table.
4. **Admin Control Panel (`/admin`):** Dedicated tabs for `Staff & Roles` (add employee + permission toggles), `Catalog CRUD`, `Customers`, `Staff Audit & Copilot Logs`, and `Settings`.

## 6. Test plan
| Check | Checks criterion | Where |
|---|---|---|
| `npm run build` inside `frontend/my-app` | UI-1a, UI-2a | Next.js TypeScript & production bundle check |
| Bundle secret scan (`API_SECRET` / `GROQ_API_KEY` / `SERVICE_ROLE` absent in `.next/static`) | UI-2a | `tests/test_api.py` / build check |
| BFF proxy + Rate-limit `429` + Role flow (`customer` → `staff` HITL → `admin` audit) | UI-3a, UI-4a, UI-5a, UI-6a | Full-stack verification |

## 7. Risks
- **Accidental `NEXT_PUBLIC_` prefix on `API_SECRET`:** Never use `NEXT_PUBLIC_API_SECRET`; keep `API_SECRET` / `API_SECERT` strictly server-side inside `app/api/qb/[...path]/route.ts`.
- **Next.js 16 async `params` in dynamic route handlers:** In Next.js 15/16, `context.params` in `app/api/qb/[...path]/route.ts` is a `Promise<{ path: string[] }>` — always `await context.params`.
