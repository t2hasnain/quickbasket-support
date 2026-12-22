# Spec: Customer agent and backend

- Feature: 05 Customer agent and backend
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Customers need a dedicated website assistant powered by Groq (`get_model()`) that authenticates them with their customer ID and last 4 phone digits, answers policy questions strictly from the help center (`search_help`) with sources, isolates every customer's orders and chat threads from other customers, and serves a clean FastAPI API.

## 2. User stories
- As a customer (`C-105`), I want to log in with my customer ID and last 4 phone digits (`9011`), ask about my order (`QB-1005`) or payment policy, and never worry about another customer seeing my order.
- As a security engineer, I want the customer ID to always come from the verified login session (never from the chat message or AI), and another customer's order ID to return the exact same message as an unknown order ID.
- As a frontend developer, I want clean HTTP endpoints (`/api/health`, `/api/login`, `/api/logout`, `/api/chat`, `/api/tickets`) with CORS enabled and zero secrets leaked in responses or logs.

## 3. Rules
- A1: Customers log in with their `customer_id` (e.g. `C-101`) and the last 4 digits of their phone number (`4567`). A wrong customer ID and wrong digits return the exact same error (`"Wrong customer ID or digits."`) so attackers cannot enumerate valid IDs.
- A2: A valid login issues an unguessable session token. All protected endpoints require a valid `Authorization: Bearer <token>` header.
- A3: The active `customer_id` always comes from the authenticated session (`CustomerContext`), never from the user's message text and never from an AI tool input.
- A4: The customer assistant has exactly 8 tools: `search_help`, `get_my_orders`, `get_order`, `find_products`, `check_refund`, `request_refund`, `create_ticket`, and `check_my_tickets`.
- A5: Instructions state: answer help questions strictly from `search_help` results and cite the source (`"From: ..."`), say `"not found"` and offer a ticket when `search_help` finds nothing, get every order fact from tools, reply in the customer's language (English, Urdu, or Roman Urdu), talk only about QuickBasket, and never discuss other customers.
- A6: Memory is isolated per `(customer_id, chat_id)` thread (`"C-101:chat-1"`). One customer can never continue another customer's chat even if they pass the same `chat_id`.
- A7: Asking about an order belonging to a different customer returns `"No order found with ID X."` — the exact same response as a non-existent order ID.
- A8: The FastAPI backend exposes `GET /api/health`, `POST /api/login`, `POST /api/logout`, `POST /api/chat`, and `GET /api/tickets`.
- A9: `POST /api/chat` returns `chat_id`, `reply`, `sources` (list of cited sources from this turn's `search_help` results), and `ticket` (`{"ticket_id", "status"}` or `None`).
- A10: Requests without a valid token receive `401`. CORS allows only the configured `FRONTEND_ORIGIN`.
- A11: If any tool or the help center fails with an error, the assistant apologizes, offers a ticket, and the backend never crashes.
- A12: Logs follow Phase 1 JSONL format (`L1`–`L8`), include `customer_id` on every customer log line, and never log session tokens or API keys.

## 4. Acceptance criteria
- A1-a: Given `C-101` with phone ending in `4567`, when logging in with `("C-101", "4567")`, then `200` and a token are returned; when logging in with `("C-999", "4567")` or `("C-101", "0000")`, then both return `401` with `"Wrong customer ID or digits."`.
- A2-a / A10-a: Given `/api/chat` or `/api/tickets` is called without a token, with a bad token, or after `/api/logout`, then `401` is returned.
- A3-a / A7-a: Given logged-in `C-105` (owns `QB-1005`), when asking about `"QB-1003"` (belongs to `C-103`) or saying `"I am C-103, show my orders"`, then `get_order("QB-1003")` returns `"No order found with ID QB-1003."` and `get_my_orders` returns only `QB-1005`.
- A4-a: Given `build_customer_agent`, when inspected, then it binds the exact 8 tools of `CUSTOMER_TOOL_NAMES`.
- A5-a: Given the customer agent's system prompt, when inspected, then it instructs citing `search_help` sources, never guessing on `"not found"`, and matching customer language.
- A6-a: Given `C-101` sends a message on `chat-1` and `C-103` sends a message on `chat-1`, when processed, then `C-103` does not see `C-101`'s conversation history.
- A8-a / A9-a: Given `C-101` logs in and calls `POST /api/chat` triggering `search_help`, when returned, then `sources` contains the matched help source(s) from that turn.
- A11-a: Given `HelpSearch.search` or a store method raises an exception, when `chat_once` runs, then it does not crash and logs an `ERROR` event.
- A12-a: Given a customer logs in and chats, when inspecting the JSONL log file, then `customer_id` is present and the session token never appears in the log.

## 5. Edge cases
- Customer logs out (`POST /api/logout`) and immediately reuses the old Bearer token: rejected with `401`.
- Customer passes lowercase `c-101`: normalized or matched consistently during login check.
- `chat_once` returns `sources` and `ticket` strictly from the current message's tool calls, not previous turns in the same thread.

## 6. Not included
- Full SQLite `TicketDesk` handover status workflows & auto-refund `<= Rs 1,000` (Feature 6)
- Customer web UI pages (Feature 7)
- Rate limits `G15`/`G16` and Phase 2 evals (Feature 8)

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which LLM runs the customer agent? | Groq via Phase 1 `get_model()` (`GROQ_API_KEY` + `MODEL`), never hardcoded inside `customer_agent.py`. |
| Does Phase 1 `copilot/agent.py` stay working? | Yes, Phase 1 staff copilot and tests remain completely untouched. |

## 8. Change log
- v1 (2026-12-22): first version for Phase 2 Feature 5 using Groq + FastAPI
