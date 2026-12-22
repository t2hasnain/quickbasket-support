# Tasks: Customer agent and backend

- Plan: specs/05-customer-agent/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (A1–A12): Write 10 failing offline tests in `tests/test_customer_agent.py` using `FakeToolChatModel` and FastAPI `TestClient` | Files: `tests/test_customer_agent.py` | Done when: pytest runs and fails before `copilot/customer_agent.py` and `copilot/api.py` exist
- [x] 2 (A1, A3–A7, A11): Implement `load_customers`, `check_login`, `CustomerContext`, `CUSTOMER_TOOL_NAMES`, `build_customer_agent`, and `chat_once` in `copilot/customer_agent.py` | Files: `copilot/customer_agent.py` | Done when: agent tests in `tests/test_customer_agent.py` pass
- [x] 3 (A1–A2, A8–A12): Implement `create_app()` in `copilot/api.py` (`/api/health`, `/api/login`, `/api/logout`, `/api/chat`, `/api/tickets`) | Files: `copilot/api.py` | Done when: all 10 tests in `tests/test_customer_agent.py` pass
- [x] Last: run `python -m pytest`, set `specs/05-customer-agent/spec.md` status to `Done` | Done when: all tests are green
