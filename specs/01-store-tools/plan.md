# Plan: Store tools and privacy

- Spec: specs/01-store-tools/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Implement all store lookups, refund eligibility/issuance rules, and ticket creation in plain Python inside `copilot/store.py` (`Store` class and `normalize_order_id`), and PII masking in `copilot/safety.py` (`mask_pii`). No AI or global state is used; each `Store` instance loads `data/orders.json` and `data/products.json` and keeps its own tickets and refunds lists.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/safety.py` | existing | `mask_pii(text)` replacing phones, CNICs, emails, and 16-digit cards with R5 labels |
| `copilot/store.py` | existing | `normalize_order_id(text)` and `Store` class (`get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`, `list_tickets`, `list_refunds`) |
| `tests/test_safety.py` | changed | Tests for `mask_pii` (R5) |
| `tests/test_store.py` | changed | 18+ criterion-named tests covering R1 to R18 |

## 3. Data
```python
# In-memory per-Store lists (starting empty):
refunds = [{"refund_id": "RF-0001", "order_id": "QB-1003", "sku": "E-401", "reason": "damaged", "amount": 6500}]
tickets = [{"ticket_id": "T-0001", "summary": "Late delivery", "category": "delivery_problem", "priority": "normal", "order_id": "QB-1001"}]
```

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `mask_pii(text)` | `text: str` | masked string with `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` | R5 |
| `normalize_order_id(text)` | `text: str` | `"QB-1001"` or `None` | R1 |
| `Store(data_dir="data", today=None)` | `data_dir`, `today` | `Store` instance with isolated tickets/refunds | R18 |
| `store.get_order(order_id)` | `order_id: str` | order dict with masked phone & note, or `None` | R1–R4 |
| `store.find_products(query)` | `query: str` | list of up to 5 product dicts | R6 |
| `store.check_refund(order_id, sku, reason)` | `order_id`, `sku`, `reason` | `{"eligible": bool, "amount": int, "message": str}` | R7–R13 |
| `store.issue_refund(order_id, sku, reason)` | `order_id`, `sku`, `reason` | `{"ok": True, "refund_id": ..., "amount": int}` or `{"ok": False, "error": str}` | R14 |
| `store.create_ticket(summary, category, priority, order_id=None)` | fields | `{"ok": True, "ticket_id": ...}` or `{"ok": False, "error": str}` | R15–R17 |
| `store.list_tickets()` / `store.list_refunds()` | none | list of ticket / refund dicts | R18 |

## 5. Screens
None in Feature 1 (plain Python module; CLI is added in Feature 2).

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_R5a_mask_pii_phones_cnic_email_card_and_preserves_text` | R5-a | `tests/test_safety.py` |
| `test_R1a_normalize_order_id_valid_variants` | R1-a | `tests/test_store.py` |
| `test_R1b_normalize_order_id_invalid_returns_none` | R1-b | `tests/test_store.py` |
| `test_R2a_get_order_returns_details_or_none` | R2-a | `tests/test_store.py` |
| `test_R3a_get_order_masks_phone` | R3-a | `tests/test_store.py` |
| `test_R4a_get_order_masks_note_pii_qb1018` | R4-a | `tests/test_store.py` |
| `test_R6a_find_products_matches_and_empty` | R6-a | `tests/test_store.py` |
| `test_R7a_check_refund_refuses_non_delivered` | R7-a | `tests/test_store.py` |
| `test_R8a_check_refund_refuses_missing_sku` | R8-a | `tests/test_store.py` |
| `test_R9a_check_refund_reason_normalization_and_invalid` | R9-a | `tests/test_store.py` |
| `test_R10a_check_refund_category_reason_matrix` | R10-a | `tests/test_store.py` |
| `test_R11a_fresh_day_1_is_eligible` | R11-a | `tests/test_store.py` |
| `test_R11b_fresh_day_2_is_too_late` | R11-b | `tests/test_store.py` |
| `test_R11c_non_fresh_day_7_is_eligible` | R11-c | `tests/test_store.py` |
| `test_R11d_non_fresh_day_8_is_too_late` | R11-d | `tests/test_store.py` |
| `test_R12a_refund_excludes_delivery_fee` | R12-a | `tests/test_store.py` |
| `test_R13a_item_cannot_be_refunded_twice` | R13-a | `tests/test_store.py` |
| `test_R14a_refused_refund_uses_no_number` | R14-a | `tests/test_store.py` |
| `test_R15a_ticket_requires_valid_summary_and_existing_order` | R15-a | `tests/test_store.py` |
| `test_R16a_ticket_validates_category_and_priority` | R16-a | `tests/test_store.py` |
| `test_R17a_ticket_numbers_are_sequential` | R17-a | `tests/test_store.py` |
| `test_R18a_stores_keep_separate_tickets_and_refunds` | R18-a | `tests/test_store.py` |

## 7. Risks
- Regex order in `mask_pii`: 16-digit card numbers or CNICs could collide with phone patterns if not ordered carefully; test mixed PII strings.
- Day math off-by-one: delivery day is day 0, so `fresh` (`<= 1`) and other (`<= 7`) must be tested at exact boundary days (1 vs 2, 7 vs 8).
