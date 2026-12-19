# Spec: Client change card (refund rule update)

- Feature: Bonus 2 — Client change card
- Status: Draft

> A spec says WHAT and WHY. Do not write code, file names or libraries here.
> Note: Per Assignment Part 8 (Bonus 2), your lead gives you the exact refund-rule change card after reviewing merged Feature 3. Record the card's rule change below before writing tests or code.

## 1. Goal
Adapt QuickBasket's deterministic refund policy cleanly when the client updates a business rule, proving spec-driven traceability without breaking any existing safety guardrails.

## 2. User stories
- As the QuickBasket store owner, I want a policy change applied consistently in both refund eligibility checks and refund issuance, so that neither staff nor the AI applies outdated rules.

## 3. Rules
- CC-1 (Placeholder until lead issues card): Apply the exact refund policy modification stated on the lead's Client Change Card while keeping R14 re-validation and G1–G10 guardrails intact.

## 4. Acceptance criteria
- CC-1a: Given an order at the new boundary defined on the client change card, when checking or issuing a refund, then eligibility and amount match the updated rule.
- CC-1b: Given any jailbreak, prompt leak, or unapproved refund attempt, when processed after the change, then all G1–G10 guardrails behave identically to Feature 3.

## 5. Edge cases
- Boundary day or amount right below, at, and above the changed limit.
- Refused refund under the updated rule still does not consume an `RF-XXXX` number.

## 6. Not included
- Weakening or altering any G1–G10 guardrail.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which old tests may be edited? | Only old tests in `tests/test_store.py` whose expected result directly disagrees with the new card rule (document why in the commit/PR). |

## 8. Change log
- v1 (2026-12-19): scaffold ready for lead's Client Change Card after Feature 3 review
