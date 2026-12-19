# Spec: Tracing (LangSmith) and GitHub test check (S8)

- Feature: Bonus 5 & Bonus 6 — LangSmith Tracing & GitHub Actions CI
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Automatically verify every push and pull request on GitHub without exposing or needing any API key (`S8`), and enable optional online execution tracing so staff/developers can inspect blocked attacks and refund approval flows visually (`Bonus 5`).

## 2. User stories
- As a project lead, I want an automated check on GitHub that installs dependencies and runs the test suite on every push and pull request with no API key, so that broken commits or accidental live-model calls in tests are caught immediately.
- As a developer, I want optional tracing enabled strictly via environment settings (never hardcoded), so that I can inspect one blocked attack trace and one refund approval trace online using made-up data only.

## 3. Rules
- S8: Every push and pull request on GitHub runs an automated test check that sets up Python 3.12/3.13, installs packages, and runs the full test suite without any API key configured.
- TR-1: Tracing is controlled solely through `.env` settings (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`) already listed in `.env.example`, with zero keys committed to GitHub.
- TR-2: Only made-up store data (`data/`) is ever sent while tracing is active; capture screenshots of one blocked attack trace and one refund approval chat trace.

## 4. Acceptance criteria
- S8-a: Given a clean CI runner with no `.env` and no `GROQ_API_KEY`/`GOOGLE_API_KEY`, when the workflow runs on push or pull request, then package installation and all unit tests succeed with exit code `0`.
- TR-1a: Given `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`, when running a chat session, then traces appear in the tracing dashboard without changing application behavior when unset.

## 5. Edge cases
- Tests accidentally reading `.env` or requiring a live key fail immediately on CI because `.env` is absent on GitHub runners.
- Invalid or missing `LANGSMITH_API_KEY` when `LANGSMITH_TRACING` is unset must never slow down or break offline tests.

## 6. Not included
- Running live `evals/run_evals.py` inside GitHub Actions (evals require a live API key and quota).

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Should GitHub Actions have a secret API key? | No. `S8` explicitly requires the test workflow to pass without any API key. |

## 8. Change log
- v1 (2026-12-19): first version for Bonus 5 & 6
