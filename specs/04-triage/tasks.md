# Tasks: Ticket triage (structured output)

- Plan: specs/04-triage/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (R19–R23): Write 6 failing offline tests in `tests/test_triage.py` using `FakeToolChatModel` | Files: `tests/test_triage.py` | Done when: pytest runs and fails before `copilot/triage.py` exists
- [x] 2 (R19–R23): Implement `TicketTriage`, `apply_priority_rules`, and `triage_message` in `copilot/triage.py` | Files: `copilot/triage.py` | Done when: all 6 tests in `tests/test_triage.py` pass
- [x] 3 (R19): Add `triage` command to `copilot/cli.py` and triage scoring to `evals/run_evals.py` | Files: `copilot/cli.py`, `evals/run_evals.py` | Done when: `python -m copilot.cli triage "..."` works and all pytest tests pass
- [x] Last: run `python -m pytest`, set `specs/04-triage/spec.md` status to `Done` | Done when: all tests are green
