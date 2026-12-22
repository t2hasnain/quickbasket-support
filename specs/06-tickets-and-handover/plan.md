# Plan: SQLite TicketDesk, auto-refunds, and staff handover

- Spec: specs/06-tickets-and-handover/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Implement `TicketDesk` in `copilot/tickets.py` using Python's built-in `sqlite3` (`tickets` and `refunds` tables, `<= Rs 1,000` auto-refund threshold, `> Rs 1,000` `waiting_for_staff` handover). Wire `TicketDesk` as the default `desk` in `copilot/api.py` and add `X-Staff-Key` protected staff endpoints.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/tickets.py` | new | `TicketDesk` SQLite persistence, auto-refund `<= 1000`, `waiting_for_staff` escalation, staff decisions |
| `copilot/api.py` | changed | Default `desk=TicketDesk()`, add `/api/staff/tickets` endpoints |
| `tests/test_tickets.py` | new | Offline tests `T1`–`T8` using `tmp_path` SQLite + `TestClient` |

## 3. Functions & Endpoints
- `TicketDesk(db_path="data/tickets.db")`
- `create_ticket(customer_id, summary, category="other", priority="normal", order_id=None)`
- `list_customer_tickets(customer_id)`
- `request_refund(customer_id, order_id, sku, reason, amount)`
- `list_all_tickets(status=None)`
- `update_ticket_status(ticket_id, status, staff_note="")`
- `decide_refund_ticket(ticket_id, approve, staff_note="")`
- `GET /api/staff/tickets`, `PATCH /api/staff/tickets/{ticket_id}`, `POST /api/staff/tickets/{ticket_id}/decide`
