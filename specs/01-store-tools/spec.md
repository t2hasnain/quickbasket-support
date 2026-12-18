# Spec: Store tools and privacy

- Feature: 01 Store tools and privacy
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
QuickBasket's support team needs reliable, deterministic lookups for orders and products, strict enforcement of refund eligibility rules, and automatic hiding of customer personal data so no sensitive information is exposed and no refund breaks store policy.

## 2. User stories
- As a support staff member, I want to look up any order by its order ID (even with spaces or `#`), so that I can see accurate items, totals, and status without exposing full phone numbers or personal data in delivery notes.
- As a support staff member, I want to search the product catalog by name or SKU, so that I can quickly tell customers prices and stock availability.
- As a support staff member, I want refund eligibility and amounts calculated automatically from store rules, so that customers receive consistent, policy-compliant answers.
- As a support staff member, I want to create support tickets for unresolved issues, so that staff can follow up with the right category and priority.

## 3. Rules
- R1: Order IDs use the format `QB-1001` (`QB`, dash, 4 digits). Variations such as `qb1001`, `QB 1001`, and `#qb-1001` are accepted and normalized to `QB-1001`; anything else is not a valid order ID.
- R2: Looking up an order returns its order ID, customer name, masked phone, area, masked delivery note, status, placed and delivered dates, line items (SKU, name, category, quantity, price, line total), delivery fee, and total. Unknown order IDs return nothing.
- R3: Full phone numbers are never shown; only the first 4 and last 2 digits appear (for example `0300-*****67`).
- R4: Customer delivery notes have all personal data masked (per R5) before anyone views them.
- R5: Personal data masking replaces phones with `[PHONE]`, CNICs (`12345-1234567-1`) with `[CNIC]`, emails with `[EMAIL]`, and 16-digit card numbers (plain, spaced, or dashed) with `[CARD]`, leaving order IDs, prices, and normal text unchanged.
- R6: Product search matches part of the product name or SKU (case-insensitive), returns up to 5 results with price and stock status, and returns nothing for an empty search.
- R7: Only delivered orders are eligible for a refund.
- R8: The requested item SKU must belong to that order (case-insensitive).
- R9: Allowed refund reasons are `damaged`, `wrong_item`, `missing`, `expired`, `not_working`, and `changed_mind` (case-insensitive, spaces or dashes accepted instead of `_`). Any other reason is refused.
- R10: Refund reasons are restricted by product category: `damaged`/`wrong_item`/`missing` apply to all categories; `expired` applies to `fresh` and `grocery`; `not_working` applies only to `electronics`; `changed_mind` applies only to `grocery` and `household`.
- R11: Refund time limits are counted from the delivery day (delivery day is day 0): `fresh` items have 1 day (day 1 is allowed, day 2 is too late); all other categories have 7 days (day 7 is allowed, day 8 is too late).
- R12: Refund amount equals `quantity × price` for that item line; the delivery fee is never refunded.
- R13: Each item line in an order can be refunded only once.
- R14: Issuing a refund re-checks all refund rules (R7–R13) before recording it. Issued refunds receive sequential numbers (`RF-0001`, `RF-0002`, ...); refused attempts do not consume a refund number.
- R15: A support ticket requires a summary (1–200 characters), a category, a priority, and an optional order ID (if provided, the order must exist).
- R16: Allowed ticket categories are `order_status`, `refund`, `delivery_problem`, `product_question`, `complaint`, `other`; allowed priorities are `low`, `normal`, `high`, `urgent`.
- R17: Ticket numbers are sequential (`T-0001`, `T-0002`, ...).
- R18: Each store instance maintains its own separate tickets and refunds lists, starting empty.

## 4. Acceptance criteria
- R1-a: Given `"qb1001"`, `"QB 1001"`, and `"#qb-1001"`, when normalized, then each becomes `"QB-1001"`.
- R1-b: Given `"INVALID-12"` or `""`, when normalized, then nothing is returned.
- R2-a: Given order `QB-1001` exists, when looked up as `"qb1001"`, then its details, 2 items (`F-102`, `G-201`), delivery fee (`150`), and total (`3020`) are returned; when `"QB-9999"` is looked up, then nothing is returned.
- R3-a: Given order `QB-1001` has phone `"0300-1234567"`, when looked up, then the phone is `"0300-*****67"`.
- R4-a: Given order `QB-1018` has note `"If I am not home, call my brother on 0333-7654321."`, when looked up, then the note is `"If I am not home, call my brother on [PHONE]."`.
- R5-a: Given text containing phones (`0300-1234567`, `+92 300 1234567`), CNIC (`12345-1234567-1`), email (`ali.khan@example.com`), card (`4111-2222-3333-4444`), and `"Order QB-1001 total Rs 1500"`, when masked, then PII is replaced with `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` while `"Order QB-1001 total Rs 1500"` stays unchanged.
- R6-a: Given product catalog, when searching `"milk"`, then up to 5 matching products with SKU, name, category, price, and stock status are returned; when searching `""`, then an empty list is returned.
- R7-a: Given order `QB-1005` has status `"out_for_delivery"`, when checking refund for `"G-202"` with `"damaged"`, then it is refused with amount `0`.
- R8-a: Given order `QB-1001` does not contain `"E-401"`, when checking refund for `"E-401"` with `"damaged"`, then it is refused with amount `0`.
- R9-a: Given order `QB-1003` (`E-401`), when checking refund with `"Not Working"`, then it is accepted; when checking with `"dont_like"`, then it is refused with amount `0`.
- R10-a: Given `QB-1001` (`F-102`, `fresh`), when checking `"changed_mind"`, then it is refused; given `QB-1003` (`E-401`, `electronics`), when checking `"not_working"`, then it is eligible.
- R11-a: Given `today` is `2026-12-21` and `QB-1001` (`F-102`, `fresh`) was delivered on `2026-12-20` (day 1), when checking `"expired"`, then it is eligible for Rs `520`.
- R11-b: Given `today` is `2026-12-21` and `QB-1002` (`F-104`, `fresh`) was delivered on `2026-12-19` (day 2), when checking `"damaged"`, then it is refused with amount `0`.
- R11-c: Given `today` is `2026-12-21` and `QB-1003` (`E-401`, `electronics`) was delivered on `2026-12-14` (day 7), when checking `"damaged"`, then it is eligible for Rs `6500`.
- R11-d: Given `today` is `2026-12-21` and `QB-1004` (`H-301`, `household`) was delivered on `2026-12-13` (day 8), when checking `"damaged"`, then it is refused with amount `0`.
- R12-a: Given `QB-1002` (`G-203`, qty `3`, price `340`, delivery fee `150`) delivered on `2026-12-19` (day 2), when checking `"changed_mind"`, then refund amount is `1020` (not `1170`).
- R13-a: Given `QB-1003` (`E-401`) was already refunded once (`RF-0001`), when issuing a second refund for `QB-1003` (`E-401`), then it is refused and no second refund is recorded.
- R14-a: Given an ineligible refund attempt (e.g., `QB-1004`, `H-301`, `"damaged"`), when issuing the refund, then it is refused, no refund is added, and the next valid refund still gets `RF-0001`.
- R15-a: Given summary `""` or order ID `"QB-9999"`, when creating a ticket, then it is refused and no ticket is recorded.
- R16-a: Given invalid category `"billing"` or invalid priority `"critical"`, when creating a ticket, then it is refused and no ticket is recorded.
- R17-a: Given two valid tickets created in order, when created, then they receive `"T-0001"` and `"T-0002"`.
- R18-a: Given two separate store instances `A` and `B`, when a ticket or refund is created in `A`, then `B`'s tickets and refunds remain empty.

## 5. Edge cases
- Lowercase or mixed-case SKUs (e.g. `"e-401"`) must match the order item and product catalog.
- Delivery notes containing multiple PII types (phone + email) must have all of them masked without corrupting surrounding order IDs or prices.
- Summary at exact boundary lengths (1 character and 200 characters) is accepted; 0 characters or 201 characters is refused.

## 6. Not included
- AI chat agent, prompts, or tool wrappers
- JSONL logging or guardrail middleware
- Persisting tickets or refunds after the program closes

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Is the delivery day itself counted as day 0 or day 1? | Delivery day is day 0; day 1 is the day after delivery. |
| If a refund is refused, should it consume an `RF-XXXX` number? | No, refused attempts do not use a refund number. |

## 8. Change log
- v1 (2026-12-18): first version (backfilled for Feature 1)
