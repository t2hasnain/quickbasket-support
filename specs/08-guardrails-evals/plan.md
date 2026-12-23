# Plan: Phase 2 Guardrails and Evaluations

- Spec: specs/08-guardrails-evals/spec.md

## 1. Files
- `copilot/api.py`: `G15` (20/10m), `G16` (5/10m lock), deterministic `detect_handover` + `triage_message`
- `copilot/customer_agent.py`: `G13`, `G14`, `G17` (`thread_limit=2`), `for_customer` privacy
- `evals/run_phase2.py`: Full `E1`–`E3` runner writing `evals/results_phase2.md` and `logs/evals_phase2.jsonl`
- `tests/test_phase2_guardrails.py` & `tests/test_tickets_expanded.py`: 10+ guardrail tests and 12+ ticket tests
