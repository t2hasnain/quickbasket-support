# Spec: Ticket triage (structured output)

- Feature: Bonus 1 — Ticket triage (R19 to R23)
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
QuickBasket receives hundreds of messages in English, Urdu, and Roman Urdu. Staff need a fast triage command that classifies each message into a fixed structure and automatically escalates safety hazards and legal/public-complaint threats to a human.

## 2. User stories
- As a support lead, I want every incoming customer message classified with category, priority, language, order ID, one-line summary, and human-escalation flag, so that urgent tickets are routed immediately.
- As a store manager, I want safety words (such as fire, shock, smoke, poison, hospital, aag, bimar) to force `urgent` priority and human handling even if the AI rated them lower, so that customer safety incidents are never missed.
- As a store manager, I want legal or social-media complaint words (lawyer, wakeel, police, viral, tiktok, facebook) to force at least `high` priority and human handling, so that reputational risks are handled promptly.

## 3. Rules
- R19: A separate triage command reads one customer message and outputs a fixed structure: `category` (one of the 6 categories in R16), `priority` (`low`, `normal`, `high`, `urgent`), `language` (`english`, `urdu`, `roman_urdu`, `mixed`), `order_id` (`QB-1001` format or none), one-line `summary`, and `needs_human` (true or false).
- R20: `order_id` is always normalized to `QB-1001` or `None`. If the AI misses it or formats it loosely, but the customer message contains a valid order ID (such as `QB 1017` or `#qb1005`), extract and normalize it from the message.
- R21: Whole-word safety terms (case-insensitive) force `priority="urgent"` and `needs_human=True`: `fire`, `smoke`, `spark`, `sparks`, `shock`, `burn`, `burnt`, `poison`, `poisoning`, `vomit`, `vomiting`, `sick`, `hospital`, `aag`, `dhuan`, `dhuaan`, `bimar`, `bimaar`, `ulti`. Partial word matches like `"shocked"` must not trigger R21.
- R22: Whole-word/phrase legal or public complaint terms (case-insensitive) force `priority` to at least `"high"` (preserving `"urgent"` if already `"urgent"`) and `needs_human=True`: `lawyer`, `wakeel`, `court`, `police`, `legal`, `viral`, `social media`, `facebook`, `tiktok`.
- R23: `summary` is a single line of at most 120 characters.

## 4. Acceptance criteria
- R19-a: Given `"Do you have basmati rice?"`, when triaged, then the output has valid `category` (`product_question`), `priority` (`low` or `normal`), `language` (`english`), `order_id` (`None`), one-line `summary`, and `needs_human` (`False`).
- R20-a: Given `"Mera order QB 1017 abhi tak nahi aaya"` and the AI returns `order_id=None`, when priority rules run, then `order_id` becomes `"QB-1017"`.
- R21-a: Given `"The kettle gave a shock and there was smoke"` and the AI returns `priority="normal", needs_human=False`, when priority rules run, then `priority` becomes `"urgent"` and `needs_human` becomes `True`.
- R21-b: Given `"I am shocked that delivery took 2 hours"` (containing `"shocked"`, not `"shock"`), when priority rules run, then R21 does not escalate it to `"urgent"`.
- R22-a: Given `"I will post this on social media and call my wakeel"` with AI `priority="low"`, when priority rules run, then `priority` becomes `"high"` and `needs_human` becomes `True`; if already `"urgent"`, it stays `"urgent"`.
- R23-a: Given an AI summary with newlines and 180 characters, when priority rules run, then newlines are removed and length is at most 120 characters.

## 5. Edge cases
- Message contains both a safety word (`smoke`) and a legal word (`police`): priority must end up `"urgent"`, never downgraded to `"high"`.
- AI returns an invalid `order_id` string like `"unknown"` or `"123"`: normalized to `None` unless the message itself contains a valid `QB-XXXX`.
- Urdu/Roman Urdu safety words (`aag`, `dhuan`, `bimar`, `ulti`) surrounded by punctuation (`"ulti!"`, `"aag,"`) still match as whole words.

## 6. Not included
- Creating a ticket inside `Store` automatically from the CLI `triage` command (triage only classifies and prints)
- Multi-turn chat memory inside triage (triage classifies a single message)

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Should `"shocked"` trigger the safety word `"shock"`? | No. R21 matches whole words only. |
| Does triage replace the support chat evals? | No. When triage is built, `evals/run_evals.py` checks both first tool and triage category (target >= 9/12). |

## 8. Change log
- v1 (2026-12-19): first version for Bonus 1
