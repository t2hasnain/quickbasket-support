# Spec: SQLite TicketDesk, auto-refunds, and staff handover

- Feature: 06 Tickets and handover
- Status: Done

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Customer support tickets and refund requests must persist in SQLite across server restarts, automatically pay small eligible refunds (`<= Rs 1,000`), escalate larger refunds (`> Rs 1,000`) to `waiting_for_staff` handover tickets, and give staff endpoints to review, resolve, or reject escalated tickets.

## 2. User stories
- As a customer, I want small eligible refunds (`<= Rs 1,000`) approved automatically right away, and larger refunds (`> Rs 1,000`) turned into a tracked handover ticket so staff can review them.
- As a customer, I want my tickets to stay saved even if the backend restarts, and to see only my own tickets.
- As a support staff member, I want to view the ticket queue, update ticket statuses (`in_progress`, `resolved`, `closed`), and approve or reject `waiting_for_staff` refund tickets.

## 3. Rules
- T1: Tickets and refunds are stored in SQLite (`data/tickets.db` by default) and persist across restarts.
- T2: `create_ticket` assigns sequential IDs (`T-0001`, `T-0002`, ...) with initial status `"open"`.
- T3: `list_customer_tickets(customer_id)` returns only tickets belonging to `customer_id`, newest first.
- T4: `request_refund` auto-approves (`status="refunded"`) when `amount <= 1000`, and creates a `"waiting_for_staff"` handover ticket (`category="refund"`, `priority="high"`) when `amount > 1000`.
- T5: The same `(order_id, sku)` cannot be refunded or escalated twice (`status="refused"`).
- T6: Staff can list all tickets (optionally filtered by `status`) and update ticket status (`open`, `waiting_for_staff`, `in_progress`, `resolved`, `closed`) with an optional `staff_note`.
- T7: Staff can approve or reject a `waiting_for_staff` refund ticket: approving marks the ticket `"resolved"` and records the refund; rejecting marks the ticket `"closed"` with no refund.
- T8: Customer API (`create_app`) uses `TicketDesk` by default and exposes staff endpoints (`/api/staff/tickets`, `/api/staff/tickets/{ticket_id}`, `/api/staff/tickets/{ticket_id}/decide`) guarded by `X-Staff-Key` (`401` if missing/wrong).

## 4. Acceptance criteria
- T1-a: Given a ticket is created on one `TicketDesk(db_path)` instance, when a new `TicketDesk(db_path)` instance opens the same file, then the ticket is still present.
- T4-a: Given an eligible refund of `Rs 450`, when `request_refund` runs, then `status == "refunded"` and no staff ticket is needed.
- T4-b: Given an eligible refund of `Rs 2,900`, when `request_refund` runs, then `status == "waiting_for_staff"` and a `T-xxxx` handover ticket is created.
- T5-a: Given `(QB-1001, F-102)` was already refunded or escalated, when `request_refund` is called again for `(QB-1001, F-102)`, then `status == "refused"`.
- T7-a: Given a `waiting_for_staff` refund ticket, when staff approves it, then ticket status becomes `"resolved"` and a refund record is saved; when staff rejects it, then ticket status becomes `"closed"` and no refund record is saved.
- T8-a: Given `/api/staff/tickets` is called without or with wrong `X-Staff-Key`, then `401` is returned; with valid `X-Staff-Key`, all tickets are returned.

## 5. Edge cases
- Invalid ticket status or non-existent `ticket_id`: raises `ValueError` (mapped to `400`/`404` in API).
- `amount <= 0`: refused cleanly without creating a refund or ticket.
