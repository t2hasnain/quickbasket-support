# Tasks: Store tools and privacy

- Plan: specs/01-store-tools/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (R1–R18): Fix `tests/test_safety.py` syntax error and write all 18+ criterion-named tests in `tests/test_store.py` | Files: `tests/test_safety.py`, `tests/test_store.py` | Done when: pytest collects all tests cleanly
- [x] 2 (R5): Implement `mask_pii(text)` in `copilot/safety.py` | Files: `copilot/safety.py` | Done when: `tests/test_safety.py` passes
- [x] 3 (R1–R6): Implement `normalize_order_id`, `Store.get_order`, and `Store.find_products` in `copilot/store.py` | Files: `copilot/store.py` | Done when: R1–R6 tests in `tests/test_store.py` pass
- [x] 4 (R7–R18): Implement `check_refund`, `issue_refund`, `create_ticket`, `list_tickets`, and `list_refunds` in `copilot/store.py` | Files: `copilot/store.py` | Done when: R7–R18 tests in `tests/test_store.py` pass
- [x] Last: run `python -m pytest`, verify `specs/01-store-tools/spec.md` status is `Checked` / `Done` | Done when: all tests are green
