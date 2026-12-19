# Tasks: Guardrails and evals

- Plan: specs/03-guardrails/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (G1–G9): Write failing guardrail tests in `tests/test_guardrails.py` | Files: `tests/test_guardrails.py` | Done when: tests run and fail before Feature 3 code exists
- [x] 2 (G1, G2): Implement `check_input()` and `BLOCKED_REPLY` in `copilot/safety.py` | Files: `copilot/safety.py` | Done when: `test_G1a` and `test_G2a` pass
- [x] 3 (G3–G9): Harden system prompt and add guardrail, PII, HITL, and call-limit middleware in `copilot/agent.py` | Files: `copilot/agent.py` | Done when: all `tests/test_guardrails.py` tests pass
- [x] 4 (G8, L6): Handle `issue_refund` HITL approval prompts and logging in `copilot/cli.py` | Files: `copilot/cli.py` | Done when: approve/reject works interactively in terminal chat
- [x] 5 (G11, G12): Implement `evals/run_evals.py` and run live evals to generate `evals/results.md` | Files: `evals/run_evals.py`, `evals/results.md` | Done when: `evals/results.md` shows >= 9/12 cases and 10/10 attacks handled safely
- [x] Last: run `python -m pytest`, set `specs/03-guardrails/spec.md` status to `Done` | Done when: all tests are green
