# Plan: Client change card (refund rule update)

- Spec: specs/05-change-card/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Once the lead hands over the Client Change Card, update `specs/01-store-tools/spec.md` (with a `Change log` entry) and `specs/05-change-card/spec.md`, update/add criterion tests in `tests/test_store.py` first, then update `copilot/store.py` and `data/policies.md` (if policy text is shown to customers), verifying all 48+ tests including `tests/test_guardrails.py` stay green.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `specs/05-change-card/spec.md` | changed | Record exact rule from lead's card and set Status to `Checked` |
| `tests/test_store.py` | changed | Add new boundary tests; update only conflicting old test assertions with comments explaining why |
| `copilot/store.py` | changed | Update deterministic refund check logic in `Store.check_refund` |

## 3. Data
No schema changes; existing `orders.json` and `refunds` structures remain identical.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `Store.check_refund(order_id, sku, reason)` | `order_id`, `sku`, `reason` | updated eligibility/amount per change card | CC-1, R7–R14 |

## 5. Screens
None.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_CC1a_updated_refund_rule_boundaries` | CC-1a | `tests/test_store.py` |
| `tests/test_guardrails.py` (all 10 tests) | CC-1b | `tests/test_guardrails.py` |

## 7. Risks
- Changing `copilot/store.py` without updating `build_system_prompt` reference text if policies changed; check whether `CLIENT-BRIEF` / lead card asks to keep `data/` untouched (remember `data/` is read-only unless lead instructs otherwise, so append rule addendum in `build_system_prompt` if needed).
