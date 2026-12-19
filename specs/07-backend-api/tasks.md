# Tasks: Backend API, Supabase Auth/RBAC, API Secret, Rate Limits & Commerce

- Plan: specs/07-backend-api/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (API, LIMIT, AUTH, CART, AUDIT): Install `fastapi`, `uvicorn`, `httpx`, update `requirements.txt`, and write 10 failing offline tests in `tests/test_api.py` | Files: `requirements.txt`, `tests/test_api.py` | Done when: pytest collects `tests/test_api.py` and fails before `backend/` modules exist
- [ ] 2 (API-2, API-3, LIMIT-1): Implement `backend/config.py` (reading `backend/.env`, `API_SECRET`/`API_SECERT`, Supabase & model settings) and `backend/security.py` (`X-API-Secret` constant-time check, security headers, and `SlidingWindowRateLimiter` for login/signup/chat/checkout) | Files: `backend/config.py`, `backend/security.py` | Done when: `test_API3a`, `test_LIMIT1a`, and `test_LIMIT1b` pass
- [ ] 3 (AUTH-1, AUTH-2): Implement `backend/schemas.py`, `backend/auth.py` (Supabase Auth verification + offline adapter, role & granular staff permission guards), and `backend/supabase_schema.sql` | Files: `backend/schemas.py`, `backend/auth.py`, `backend/supabase_schema.sql` | Done when: `test_AUTH1a` and `test_AUTH2a` pass
- [ ] 4 (CART, PROD, AUDIT, API-1): Implement `backend/service.py` and `backend/app.py` wiring Bonus 3 routes (`/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`) and full Customer/Staff/Admin endpoints | Files: `backend/service.py`, `backend/app.py`, `backend/__init__.py` | Done when: all 10 tests in `tests/test_api.py` and all 48 existing `copilot/` tests pass
- [ ] Last: run `python -m pytest`, verify zero secrets in git status, set `specs/07-backend-api/spec.md` status to `Done` | Done when: all tests are green
