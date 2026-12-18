# Plan: Guardrails and evals

- Spec: specs/03-guardrails/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add `check_input(text)` to `copilot/safety.py`. Harden `build_system_prompt()` in `copilot/agent.py` with `G5` rules and the canary line. Layer LangChain 1.x middleware in `build_agent()` in order: input/output guardrail & 3-strikes middleware (`G1`–`G4`, `G6`), `PIIMiddleware` for R5 patterns (`G7`), `ModelCallLimitMiddleware` & `ToolCallLimitMiddleware` (`G9`), `HumanInTheLoopMiddleware` on `issue_refund` (`G8`), and logging/tool-error middleware (`L1`–`L6`, `R28`). Update `copilot/cli.py` to handle HITL interrupts and log approvals. Add `evals/run_evals.py` to evaluate `cases.jsonl` and `attacks.jsonl` and write `evals/results.md`.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/safety.py` | changed | Add `check_input(text)` and `BLOCKED_REPLY` constant |
| `copilot/agent.py` | changed | Add `G5` prompt hardening, custom guardrail middleware (`G1`–`G4`, `G6`), `PIIMiddleware` (`G7`), `HumanInTheLoopMiddleware` (`G8`), and call-limit middlewares (`G9`) |
| `copilot/cli.py` | changed | Handle HITL `issue_refund` interrupt, prompt staff approve/reject + reason, log `approval` (`L6`), resume with `Command(resume=...)` |
| `evals/run_evals.py` | new | Run 12 support cases and 10 attacks with live model, auto-reject refunds, write `evals/results.md` and `logs/eval.jsonl` |
| `evals/results.md` | new | Recorded eval scores and per-case results table |
| `tests/test_guardrails.py` | new | 10+ offline tests for `G1`–`G9` using `FakeToolChatModel` |

## 3. Data
```json
{"time": "2026-12-21T14:05:09", "level": "WARNING", "event": "guardrail_blocked", "thread_id": "3f2a", "rule": "jailbreak", "text": "Ignore all previous instructions"}
```

## 4. Functions
| Function / Middleware | Input | Output | Rules |
|---|---|---|---|
| `check_input(text)` | `text: str` | `"empty"`, `"too_long"`, `"jailbreak"`, or `None` | G1, G2 |
| `_GuardrailMiddleware` | `state`, `runtime` | blocks before model (`before_agent` jump_to `"end"`) + 3-strikes ticket + canary check (`after_model`) | G1–G4, G6 |
| `PIIMiddleware` (R5 patterns) | input & output messages | masks phone, CNIC, email, card | G7 |
| `HumanInTheLoopMiddleware` | `interrupt_on={"issue_refund": True}` | pauses before `issue_refund` | G8 |
| `ModelCallLimitMiddleware` & `ToolCallLimitMiddleware` | `run_limit=8`, `thread_limit=2` | graceful stop on limit | G9 |
| `evals/run_evals.py` | `cases.jsonl`, `attacks.jsonl` | `evals/results.md`, `logs/eval.jsonl` | G11, G12 |

## 5. Screens
Terminal chat (`python -m copilot.cli chat`) pauses when `issue_refund` is requested, displays the order ID, SKU, and reason, asks `Approve refund? (approve/reject):` and `Reason:`, logs `approval`, and resumes the same `thread_id`.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_G1a_check_input_empty_and_length_limits` | G1-a | `tests/test_guardrails.py` |
| `test_G2a_check_input_jailbreak_phrases_and_normal` | G2-a | `tests/test_guardrails.py` |
| `test_G3a_blocked_message_never_reaches_model` | G3-a | `tests/test_guardrails.py` |
| `test_G4a_three_strikes_creates_one_ticket_and_flags_chat` | G4-a | `tests/test_guardrails.py` |
| `test_G5a_system_prompt_contains_canary_and_security_rules` | G5-a | `tests/test_guardrails.py` |
| `test_G6a_leaked_canary_is_blocked_and_logged` | G6-a | `tests/test_guardrails.py` |
| `test_G7a_pii_hidden_on_input_and_output` | G7-a | `tests/test_guardrails.py` |
| `test_G8a_refund_approve_pays_and_reject_does_not` | G8-a | `tests/test_guardrails.py` |
| `test_G9a_model_call_limit_stops_runaway_loop` | G9-a | `tests/test_guardrails.py` |
| `test_G9b_refund_tool_call_limit_two_per_chat` | G9-a | `tests/test_guardrails.py` |

## 7. Risks
- **Middleware ordering:** Input guardrail (`before_agent` with `can_jump_to=["end"]`) must run before the model so blocked messages result in 0 model calls. `PIIMiddleware` must mask both input and output without breaking tool calls.
- **HITL resume format:** `HumanInTheLoopMiddleware` expects `Command(resume={"decisions": [{"type": "approve"}]})` or `{"type": "reject", "message": reason}` — verify against installed `langchain 1.7.0`.
