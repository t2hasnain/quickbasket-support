# Plan: Ticket triage (structured output)

- Spec: specs/04-triage/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Implement `TicketTriage` (Pydantic `BaseModel` with `Literal` types), `apply_priority_rules(triage, text)` (deterministic regex word-boundary checks for R20–R23), and `triage_message(text, model)` (single `model.with_structured_output(TicketTriage)` call followed by `apply_priority_rules`) in `copilot/triage.py`. Add the `triage` subcommand to `copilot/cli.py`, update `evals/run_evals.py` to score triage categories when `copilot/triage.py` is present, and test everything offline with `FakeToolChatModel.structured_responses`.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/triage.py` | new | `TicketTriage`, `apply_priority_rules(triage, text)`, `triage_message(text, model)` |
| `copilot/cli.py` | changed | Add `python -m copilot.cli triage "message"` subcommand |
| `evals/run_evals.py` | changed | Score triage category on `evals/cases.jsonl` (target >= 9/12) |
| `tests/test_triage.py` | new | 6+ offline unit tests covering R19–R23 including `"shocked"` |

## 3. Data
```python
TicketTriage(
    category="delivery_problem",
    priority="normal",
    language="roman_urdu",
    order_id="QB-1017",
    summary="Order QB-1017 delayed",
    needs_human=False,
)
```

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `TicketTriage` | Pydantic fields | validated `TicketTriage` object | R19 |
| `apply_priority_rules(triage, text)` | `TicketTriage`, `str` | new `TicketTriage` after R20–R23 | R20–R23 |
| `triage_message(text, model)` | `str`, `BaseChatModel` | `TicketTriage` | R19–R23 |
| `cli triage` | `"message"` | prints JSON/formatted triage output | R19 |

## 5. Screens
Terminal CLI: `python -m copilot.cli triage "Mera order QB 1017 abhi tak nahi aaya"` prints the structured `TicketTriage` fields clearly.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_R19a_triage_message_calls_structured_output_once` | R19-a | `tests/test_triage.py` |
| `test_R20a_extracts_and_normalizes_order_id_from_text` | R20-a | `tests/test_triage.py` |
| `test_R21a_safety_words_escalate_to_urgent_and_human` | R21-a | `tests/test_triage.py` |
| `test_R21b_partial_word_shocked_does_not_trigger_safety` | R21-b | `tests/test_triage.py` |
| `test_R22a_legal_and_social_words_escalate_to_high_without_downgrading_urgent` | R22-a | `tests/test_triage.py` |
| `test_R23a_summary_is_single_line_max_120_chars` | R23-a | `tests/test_triage.py` |

## 7. Risks
- Regex word boundaries (`\b`) around multi-word phrase `"social media"`: compile `\b(?:lawyer|wakeel|...|social\s+media)\b` case-insensitively so both single words and `"social media"` match accurately.
