# Tasks: SQLite TicketDesk, auto-refunds, and staff handover

- Plan: specs/06-tickets-and-handover/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (T1–T8): Write 8 failing offline tests in `tests/test_tickets.py` | Files: `tests/test_tickets.py` | Done when: pytest runs and fails before `copilot/tickets.py` exists
- [x] 2 (T1–T7): Implement `TicketDesk` in `copilot/tickets.py` | Files: `copilot/tickets.py` | Done when: `TicketDesk` tests pass
- [x] 3 (T8): Wire `TicketDesk` default + `/api/staff/tickets` endpoints in `copilot/api.py` | Files: `copilot/api.py` | Done when: all 8 tests in `tests/test_tickets.py` pass
- [x] Last: run `python -m pytest`, set `specs/06-tickets-and-handover/spec.md` status to `Done` | Done when: all tests are green
