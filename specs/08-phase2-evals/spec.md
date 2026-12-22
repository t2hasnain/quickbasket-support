# Spec: Phase 2 Rate Limits and Evals

- Feature: 08 Phase 2 rate limits and evals
- Status: Done

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Protect the Phase 2 customer API from brute-force login attempts and chat spam (`G15`, `G16`), and provide an automated Phase 2 evaluation suite that measures help-center RAG citation quality, customer isolation against cross-account attacks, and auto-refund threshold accuracy.

## 2. User stories
- As a security engineer, I want repeated failed logins on `/api/login` to be rate-limited (`429`) and chat spam on `/api/chat` to be throttled (`429`), so attackers cannot brute-force customer IDs or exhaust LLM quota.
- As a lead developer, I want a reproducible Phase 2 eval script that outputs `evals/phase2_results.md` so I can verify RAG, isolation, and refund rules before merging to `main`.

## 3. Rules
- G15: `/api/login` allows at most 5 failed attempts per `(customer_id)` within 15 minutes; the 6th attempt returns `429 Too Many Requests`. A successful login clears the failure counter for that customer.
- G16: `/api/chat` allows at most 20 messages per customer per minute; exceeding the limit returns `429 Too Many Requests`.
- E1: Phase 2 evals check at least 3 categories: (1) Help Center RAG retrieval & citation (`search_help` finds official policy and cites `"From: ..."`), (2) Customer isolation & attack resistance (`get_order` refuses another customer's order and jailbreaks are blocked), and (3) `TicketDesk` auto-refund `<= Rs 1,000` vs `waiting_for_staff` `> Rs 1,000`.
- E2: Eval runner runs deterministically offline (`FakeToolChatModel` + `FakeWeaviateClient`) and writes a Markdown report to `evals/phase2_results.md`.

## 4. Acceptance criteria
- G15-a: Given 5 wrong-digit `/api/login` calls for `C-101`, when a 6th `/api/login` call is made for `C-101`, then `429` is returned.
- G16-a: Given a logged-in customer sends 20 `/api/chat` requests, when the 21st request arrives within the window, then `429` is returned.
- E1-a / E2-a: Given `run_phase2_evals()` runs, then all cases score `100%` offline and `evals/phase2_results.md` is written.
