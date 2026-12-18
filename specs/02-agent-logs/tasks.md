# Tasks: Support chat agent and logs

- Plan: specs/02-agent-logs/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (S6, S7, L1–L8): Create `tests/fakes.py` and write failing tests in `tests/test_logs.py`, `tests/test_agent.py`, and `tests/test_setup.py` | Files: `tests/fakes.py`, `tests/test_logs.py`, `tests/test_agent.py`, `tests/test_setup.py` | Done when: tests run and fail before Feature 2 code exists
- [ ] 2 (L1–L7): Implement `log_event()` and `summarize_logs()` in `copilot/logs.py` | Files: `copilot/logs.py` | Done when: `tests/test_logs.py` passes
- [ ] 3 (R24–R26, R28–R29, L5): Implement `TOOL_NAMES`, 5 tools, system prompt, logging/error middleware, and `build_agent()` in `copilot/agent.py` | Files: `copilot/agent.py` | Done when: `tests/test_agent.py` and `tests/test_setup.py` pass
- [ ] 4 (R27, L8): Implement `chat` and `logs` commands in `copilot/cli.py` | Files: `copilot/cli.py` | Done when: `test_L8a` passes and `python -m copilot.cli chat` / `logs` work by hand
- [ ] Last: run `python -m pytest`, set `specs/02-agent-logs/spec.md` status to `Done` | Done when: all tests are green
