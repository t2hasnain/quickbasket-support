# Plan: Phase 2 Rate Limits and Evals

- Spec: specs/08-phase2-evals/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add sliding-window rate limiting (`G15`, `G16`) to `copilot/api.py` (reusing `backend.security.SlidingWindowRateLimiter` or a lightweight self-contained sliding window in `copilot/api.py`), and implement `evals/phase2_evals.py` to run offline (or live) Phase 2 evals across RAG, customer isolation, and `TicketDesk` auto-refunds, writing `evals/phase2_results.md`.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/api.py` | changed | Add `G15` (`/api/login` 5 failed / 15m -> `429`) and `G16` (`/api/chat` 20 / 60s -> `429`) |
| `evals/phase2_evals.py` | new | Phase 2 eval suite + `evals/phase2_results.md` generator |
| `tests/test_phase2_evals.py` | new | Tests for `G15`, `G16`, and `run_phase2_evals` |
