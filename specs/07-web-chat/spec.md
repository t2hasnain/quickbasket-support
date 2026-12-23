# Spec: Customer Web Chat

- Feature: 07 Customer web chat
- Status: Done

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Customers need a dedicated web interface connected to the Phase 2 Customer API (`/api/login`, `/api/chat`, `/api/tickets`, `/api/logout`) where they can sign in with their customer ID and last 4 phone digits, ask policy/order/refund questions, see help citations and ticket updates, talk to a person, and view their tickets.

## 2. Rules
- W1: Customers sign in with `customer_id` and `last4` phone digits and store the Bearer token in the browser session.
- W2: Chat messages call `/api/chat` with `Authorization: Bearer <token>` and display the reply, cited `sources` (`From: ...`), and any `ticket` (`ticket_id`, `status`).
- W3: Controls include `My Tickets` (`/api/tickets`), `Talk to a person` (escalates via `/api/chat`), `New Chat`, and `Log out` (`/api/logout`).
- W4: Frontend lint (`eslint`) and production build (`next build`) pass with zero errors.
