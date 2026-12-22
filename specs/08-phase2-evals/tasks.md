# Tasks: Phase 2 Rate Limits and Evals

- Plan: specs/08-phase2-evals/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (G15, G16, E1–E2): Write failing tests in `tests/test_phase2_evals.py` | Files: `tests/test_phase2_evals.py` | Done when: pytest runs and fails before `G15`/`G16` and `evals/phase2_evals.py` exist
- [x] 2 (G15, G16): Implement login brute-force and chat rate limits in `copilot/api.py` | Files: `copilot/api.py` | Done when: `G15` and `G16` tests pass
- [x] 3 (E1–E2): Implement `evals/phase2_evals.py` and generate `evals/phase2_results.md` | Files: `evals/phase2_evals.py`, `evals/phase2_results.md` | Done when: all tests in `tests/test_phase2_evals.py` pass
- [x] Last: run `python -m pytest`, update `README.md`, set `specs/08-phase2-evals/spec.md` status to `Done`, merge to `main`, and push | Done when: all tests are green on `main`
