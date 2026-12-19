# Tasks: Tracing (LangSmith) and GitHub test check (S8)

- Plan: specs/06-ci-and-tracing/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (S8): Write test checking `.github/workflows/tests.yml` exists and runs pytest without secrets | Files: `tests/test_setup.py` | Done when: test fails before workflow file is added
- [x] 2 (S8): Create `.github/workflows/tests.yml` running `python -m pytest -v` on push and pull_request | Files: `.github/workflows/tests.yml` | Done when: local pytest passes and GitHub Actions turns green on push
- [ ] 3 (TR-1, TR-2): Optional local LangSmith screenshots — set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env` (never committed), run 1 blocked attack + 1 refund chat | Files: `.env` (local only) | Done when: both trace screenshots are captured
- [x] Last: run `python -m pytest`, set `specs/06-ci-and-tracing/spec.md` status to `Done` | Done when: all tests are green
