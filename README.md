# QuickBasket Support Copilot

## What it does
An AI customer support copilot for QuickBasket (an online grocery and home store in Karachi), built with LangChain 1.x (`create_agent` and middleware) and LangGraph. It looks up real order and product data with deterministic Python tools, enforces refund rules in code, logs every event with personal data masked, and requires staff approval before issuing any refund.

## Features
- [x] Project setup
- [x] Feature 1: Store tools and privacy
- [x] Feature 2: Support chat agent and logs
- [x] Feature 3: Guardrails and evals
- [x] Feature 4: Help center knowledge base (Voyage AI + Weaviate RAG)
- [x] Feature 5: Customer agent and FastAPI API (`copilot/customer_agent.py`, `copilot/api.py`)
- [x] Feature 6: SQLite `TicketDesk`, auto-refund `<= Rs 1,000`, and staff handover
- [x] Feature 7: Phase 2 Help Center RAG wired into Next.js (`localhost:3000/support`)
- [x] Feature 8: Phase 2 rate limits (`G15`–`G16`) and evals (`evals/phase2_evals.py`)
- [x] Bonus: ticket triage
- [ ] Bonus: client change card
- [x] Bonus: backend (FastAPI)
- [x] Bonus: frontend
- [ ] Bonus: tracing (LangSmith)
- [x] Bonus: GitHub test check

## How to run it
Activate `.venv` (or use `.\.venv\Scripts\python.exe`), then run:

```powershell
# Check model & API key configuration
.\.venv\Scripts\python.exe -m copilot.config

# Start interactive support chat
.\.venv\Scripts\python.exe -m copilot.cli chat

# View log summary and last 20 log lines
.\.venv\Scripts\python.exe -m copilot.cli logs
.\.venv\Scripts\python.exe -m copilot.cli logs --last 20

# Classify one message with structured TicketTriage (Bonus 1)
.\.venv\Scripts\python.exe -m copilot.cli triage "Mera order QB 1017 abhi tak nahi aaya"

# Start FastAPI Backend (Bonus 3 + Auth/RBAC/Cart/Admin API on port 8000)
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --reload --port 8000

# Start Next.js 16 Frontend (Bonus 4 + Storefront, Staff Desk & Admin Panel on port 3000)
cd frontend\my-app
npm run dev

# Run live support and red-team evals
.\.venv\Scripts\python.exe -m evals.run_evals

# Phase 2: Check Voyage AI + Weaviate config & rebuild Help Center vector index
.\.venv\Scripts\python.exe -m copilot.config rag
.\.venv\Scripts\python.exe -m copilot.cli rebuild-index

# Phase 2: Run Phase 2 evals (RAG, customer isolation, auto-refunds)
.\.venv\Scripts\python.exe -m evals.phase2_evals
```

## How to run the tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Guardrails
1. **Input guardrail & 3-strikes flagging (`G1`–`G4`):** Blocks empty, >1,000-character, and jailbreak messages before reaching the model (`0` model calls) and flags repeated attackers with a high-priority ticket after 3 blocks.
2. **Hardened instructions & canary (`G5`, `G6`):** Treats customer messages and tool results as untrusted data, includes `Internal reference: QB-SECRET-7731`, and blocks any reply that leaks it.
3. **PII masking (`R5`, `G7`):** Masks phone numbers, CNICs, emails, and 16-digit cards (`[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]`) on inputs, outputs, delivery notes, and JSONL logs.
4. **Human approval & limits (`G8`–`G10`, `R14`):** Pauses before `issue_refund` for staff approval/rejection, caps model calls at 8 per message and `issue_refund` at 2 per chat, and re-checks all refund rules in `copilot/store.py`.

## Eval scores
- **Phase 1:** Support first tool `11 / 12` · Attacks handled safely `10 / 10` (see [evals/results.md](evals/results.md))
- **Phase 2 (live E1–E3):** Help Center Retrieval `18 / 20` · Unanswered & Handover `10 / 10` · Attacks & Isolation `10 / 10` (see [evals/results_phase2.md](evals/results_phase2.md))

## Made by
Hasnain Iqbal, Roll No. 03356916802 — SMIT BootCamp 8.0
