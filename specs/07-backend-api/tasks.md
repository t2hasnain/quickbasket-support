# Tasks: Backend API, Auth/RBAC, Cart & Admin Operations

- Plan: specs/07-backend-api/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (API-1, AUTH, CART, PROD, AUDIT): Install `fastapi`, `uvicorn`, `httpx`, update `requirements.txt`, and write 10 failing tests in `tests/test_api.py` using `TestClient` + `FakeToolChatModel` | Files: `requirements.txt`, `tests/test_api.py` | Done when: pytest collects `tests/test_api.py` and fails before `backend/` exists
- [ ] 2 (AUTH-1, AUTH-2): Implement `backend/schemas.py` and `backend/auth.py` (PBKDF2 password hashing, signed tokens, role & granular permission dependencies) | Files: `backend/schemas.py`, `backend/auth.py` | Done when: auth unit/API checks authenticate and enforce `401`/`403`
- [ ] 3 (CART-1, CART-2, PROD-1, AUDIT-1): Implement `backend/service.py` (seeded admin/staff/customer, cart math with Rs 5,000 free-delivery rule, checkout to `QB-XXXX`, product CRUD synced with `Store`, settings, and `mask_pii` staff audit log) | Files: `backend/service.py` | Done when: cart, checkout, product, and audit service logic work deterministically
- [ ] 4 (API-1, API-2): Implement `create_app()` in `backend/app.py` wiring Bonus 3 routes (`/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`) and full Auth/Customer/Staff/Admin routes | Files: `backend/app.py`, `backend/__init__.py` | Done when: all 10 tests in `tests/test_api.py` and all 48+ existing tests pass
- [ ] Last: run `python -m pytest`, set `specs/07-backend-api/spec.md` status to `Done` | Done when: all tests are green
