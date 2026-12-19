# Plan: QuickBasket Web Frontend (Customer Store, Staff Desk & Admin Panel)

- Spec: specs/08-frontend-app/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Build a clean, modular React + TypeScript + Vite application inside `frontend/` styled with semantic CSS variables implementing `BRANDING.md` (`tokens.css` — zero generic UI-kit bloat, zero Tailwind gradient slop). Organize code by domain (`auth`, `storefront`, `staff`, `admin`, `shared`) talking to the FastAPI backend via a typed API client (`frontend/src/api/client.ts`). Configure Vite `/api` proxy in development and optional static serving from FastAPI for single-port desk demos.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `frontend/package.json` & `vite.config.ts` | new | React + TypeScript + Vite + Lucide icons setup and `/api` proxy to FastAPI |
| `frontend/src/styles/tokens.css` | new | Exact `BRANDING.md` color, typography, tabular-num, badge, table, and layout CSS tokens |
| `frontend/src/api/client.ts` | new | Typed REST client with bearer token header, 401/403 handling, and zero client secrets |
| `frontend/src/context/AuthContext.tsx` | new | Current user, role (`customer`/`staff`/`admin`), permissions, login/signup/logout |
| `frontend/src/pages/LoginSignupPage.tsx` | new | Clean Customer Signup & Role-Aware Login screen |
| `frontend/src/pages/CustomerStorePage.tsx` | new | Storefront catalog, search, category pills, free-delivery bar, and slide-over Cart/Checkout drawer |
| `frontend/src/pages/CustomerOrdersAndChatPage.tsx` | new | Customer `My Orders`, refund window indicators, and QuickBasket AI Copilot chat (`new` thread, HITL status) |
| `frontend/src/pages/StaffDeskPage.tsx` | new | Permission-gated Staff Console: HITL Refund Approvals, Tickets & AI Triage, Order Status, Stock toggle |
| `frontend/src/pages/AdminPanelPage.tsx` | new | Admin Console: Add/Edit Staff & Permissions, Product Catalog CRUD, Masked Customers, Settings, Staff Audit & Guardrail Logs |

## 3. Data
```typescript
interface AuthSession {
  token: string;
  user: {
    user_id: string;
    name: string;
    email: string;
    role: "customer" | "staff" | "admin";
    permissions: {
      can_approve_refunds: boolean;
      can_manage_orders: boolean;
      can_manage_tickets: boolean;
      can_manage_products: boolean;
    };
  };
}
```

## 4. Functions & Views
| Module / Component | Input | Output | Rules |
|---|---|---|---|
| `LoginSignupPage` | email/password or signup fields | stores session & routes by role | UI-1, UI-3 |
| `CustomerStorePage` + `CartDrawer` | search/category, cart mutations, checkout | live product grid, `Rs 5,000` free-delivery math, `QB-XXXX` order | UI-1, UI-4 |
| `CopilotChatPanel` | `thread_id`, message | tool activity chips, final reply, or `"Waiting for Staff Approval"` state | UI-2, UI-4 |
| `StaffDeskPage` | pending refunds, orders, tickets, triage input | `POST /approve` with reason, order status updates, `TicketTriage` card | UI-5 |
| `AdminPanelPage` | staff form, product CRUD form, audit filter, settings | staff RBAC updates, catalog updates, audit & `L7` telemetry tables | UI-6 |

## 5. Screens
1. **Auth (`/login`, `/signup`):** Split or centered crisp card on warm alabaster (`#FAF9F6`) with QuickBasket Karachi wordmark, inline validation, and demo quick-fill buttons for live desk evaluation.
2. **Customer Shell (`/`, `/orders`, `/support`):** Retail top header (`Karachi 9AM–9PM`, free-delivery bar, Cart button), responsive 4-column grocery grid, right slide-over Cart & Checkout drawer, Orders timeline, and Copilot Support Chat.
3. **Staff Operational Shell (`/staff`):** Neutral stone background (`#F4F5F4`), compact left rail, live counter badge on `Pending Refunds`, side-by-side HITL approval cards, Ticket Triage inspector, and Order table.
4. **Admin Operational Shell (`/admin`):** Compact left rail with `Team & Roles`, `Products CRUD`, `Orders & Customers`, `Audit & AI Safety Logs`, and `Store Settings`.

## 6. Test plan
| Test / Check | Checks criterion | Where |
|---|---|---|
| `npm run build` (`tsc --noEmit` + Vite production build) | UI-1a, UI-2a | `frontend/` build check |
| `test_frontend_bundle_contains_no_api_keys` | UI-2a | `tests/test_api.py` |
| End-to-end role flow verification (Customer signup → Cart → Checkout → Refund Chat → Staff HITL Approve → Admin Audit Log) | UI-3a, UI-4a, UI-5a, UI-6a | Browser / API integration check |

## 7. Risks
- **CORS / Proxy mismatch in local dev:** Configure Vite dev server proxy (`/api` → `http://127.0.0.1:8000`) and FastAPI `CORSMiddleware` for `localhost:5173` so API calls work seamlessly without hardcoded ports.
- **Visual drift into generic SaaS look:** Enforce `tokens.css` variables from `BRANDING.md` in Task 1 before building any page components.
