# Tasks: QuickBasket Web Frontend (Customer Store, Staff Desk & Admin Panel)

- Plan: specs/08-frontend-app/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (UI-1, UI-2): Scaffold `frontend/` (Vite + React + TypeScript + Lucide), create `tokens.css` from `BRANDING.md`, and add typed `api/client.ts` + `AuthContext.tsx` | Files: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/styles/tokens.css`, `frontend/src/api/client.ts`, `frontend/src/context/AuthContext.tsx` | Done when: `npm run build` compiles cleanly with zero secret references
- [ ] 2 (UI-3): Build `LoginSignupPage` and role-protected layout shells (Customer Retail Shell vs. Staff/Admin Operations Shell) | Files: `frontend/src/pages/LoginSignupPage.tsx`, `frontend/src/components/Shells.tsx`, `frontend/src/App.tsx` | Done when: login/signup routes `customer`, `staff`, and `admin` to their separate shells and blocks unauthorized routes
- [ ] 3 (UI-4): Build `CustomerStorePage`, `CartDrawer` (with Rs 5,000 free-delivery rule & checkout), `CustomerOrdersPage`, and `CopilotChatPanel` | Files: `frontend/src/pages/CustomerStorePage.tsx`, `frontend/src/components/CartDrawer.tsx`, `frontend/src/pages/CustomerOrdersAndChatPage.tsx` | Done when: customer can add items, checkout `QB-XXXX`, view orders, and trigger an AI Copilot refund request
- [ ] 4 (UI-5): Build permission-gated `StaffDeskPage` (HITL Refund Approve/Reject queue, Tickets & AI Triage inspector, Order Status & Stock controls) | Files: `frontend/src/pages/StaffDeskPage.tsx` | Done when: staff can approve/reject pending refunds with reason, triage messages, and restricted tabs honor staff permissions
- [ ] 5 (UI-6): Build `AdminPanelPage` (Staff creation & permission matrix, Product Catalog CRUD, Masked Customers, Store Settings, and Staff Audit + Copilot Safety Logs) | Files: `frontend/src/pages/AdminPanelPage.tsx` | Done when: admin can add staff/products and inspect live staff audit logs & guardrail counters
- [ ] Last: run `npm run build` and `python -m pytest`, verify zero API keys in bundle, set `specs/08-frontend-app/spec.md` status to `Done` | Done when: frontend builds with 0 errors and all backend/copilot tests are green
