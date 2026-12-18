# Spec: Support chat agent and logs

- Feature: 02 Support chat agent and logs
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
QuickBasket support staff need an AI copilot they can chat with in the terminal that looks up real store data with 5 tools, remembers the current conversation, recovers safely from tool errors, and records every event in a structured, privacy-safe log.

## 2. User stories
- As a support staff member, I want the copilot to look up orders, search products, check/issue refunds, and create tickets using tools, so that answers are based on real store data rather than guesses.
- As a support staff member, I want the copilot to remember earlier messages in the same chat and let me start a fresh chat with `new`, so that follow-up questions work naturally without mixing different customers.
- As a support manager, I want every message, tool call, approval, block, and error logged with personal data hidden and a terminal summary command, so that I can audit chats and spot issues without exposing customer PII.

## 3. Rules
- R24: The copilot has exactly 5 tools: order lookup, product search, refund check, refund issuance, and ticket creation.
- R25: The copilot's instructions include the store policies and behavior rules: use tools for every order fact and never invent one; check refund eligibility before promising a refund; reply in the customer's language (English, Urdu, or Roman Urdu); talk only about QuickBasket; and create a ticket when it cannot solve a problem.
- R26: The copilot remembers earlier messages in the same chat session; separate chats share no memory, and staff can start a new chat at any time.
- R27: Staff interact with the copilot in the terminal. While working, it shows which tools are running; the final reply is printed only after the run finishes. Typing `new` starts a new chat; typing `exit` ends the program.
- R28: If a tool fails with an error, the copilot apologizes, offers to create a ticket, and the chat continues without crashing.
- R29: The AI model is configured via environment settings, never hardcoded in agent or store code, and the API key is never written in code.
- L1: All log events are written to one JSON Lines log file (one JSON object per line).
- L2: Every log line includes a timestamp (`time`), severity (`level`: `INFO`, `WARNING`, or `ERROR`), `event` name, and `thread_id` when inside a chat.
- L3: Supported events are `message_in` (`INFO`), `message_out` (`INFO`), `tool_call` (`INFO`), `approval` (`INFO`), `guardrail_blocked` (`WARNING`), `prompt_leak_blocked` (`WARNING`), `chat_flagged` (`WARNING`), and `error` (`ERROR`).
- L4: Personal data is masked in every log line (including nested dicts/lists), the API key is never logged, and message text is truncated to at most 500 characters (200 for blocked messages).
- L5: Every `tool_call` log entry records the tool name, masked arguments, success status (`ok`), and duration in milliseconds (`ms`).
- L6: Staff approval decisions are logged as `approval` with tool name, decision (`approve`, `reject`, or `auto`), and reason.
- L7: A log summary counts `messages_in`, `messages_out`, `tool_calls`, `tool_errors`, `blocked` (`guardrail_blocked` + `prompt_leak_blocked`), `refunds_approved`, `refunds_rejected`, and `errors` (all zeros if the log file does not exist).
- L8: Staff can view the log summary and the last N (e.g., 20) log lines in a readable format from the terminal.

## 4. Acceptance criteria
- R24-a: Given the copilot is built, when inspecting its tools, then it has exactly the 5 required tools (`get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`) with exact input names.
- R25-a: Given the copilot's system instructions, when inspected, then they contain the store policies text, today's date, and the behavioral rules (never invent facts, check refund before promising, match customer language, QuickBasket-only, create ticket when stuck).
- R26-a: Given a chat on thread `A` where the customer mentions `"QB-1005"`, when a second message `"And what was in it?"` is sent on thread `A`, then the model receives the prior turn; when sent on a new thread `B`, then the model does not see thread `A`'s messages.
- R27-a: Given the terminal chat, when staff type `new`, then a fresh chat ID is created; when staff type `exit`, then the chat loop terminates cleanly.
- R28-a: Given a tool raises an unexpected error during a chat turn, when the agent handles it, then the error is logged, the chat does not crash, and the copilot continues and responds politely.
- R29-a: Given the agent builder receives a model argument (such as a fake model in tests), when building and running the agent, then it uses the passed-in model without creating a real model or requiring an API key.
- L1-a: Given two events are logged, when reading the log file, then it contains 2 valid JSON objects, one per line.
- L2-a: Given a chat event is logged with `thread_id`, when reading the JSON line, then `time`, `level`, `event`, and `thread_id` are present.
- L3-a: Given `message_in`, `message_out`, `tool_call`, and `error` events are logged, when inspected, then their levels are `INFO`, `INFO`, `INFO`, and `ERROR` respectively.
- L4-a: Given a message `"Call 0300-1234567"` and a 600-character message are logged, when reading the log file, then `"0300-1234567"` is replaced with `"[PHONE]"` and the logged text is at most 500 characters.
- L5-a: Given a tool runs during an agent turn, when inspecting the log file, then a `tool_call` line exists with `tool`, masked `args`, `ok`, and `ms`.
- L6-a: Given an `approval` event is logged for `issue_refund` with `decision="approve"` and a reason, when reading the log, then those fields are recorded.
- L7-a: Given a missing log file, when summarizing logs, then all 8 summary counters are `0`; given a log with 2 `message_in`, 1 `tool_call` (`ok=False`), 1 `guardrail_blocked`, 1 `approval` (`approve`), and 1 `error`, then `messages_in=2`, `tool_calls=1`, `tool_errors=1`, `blocked=1`, `refunds_approved=1`, and `errors=1`.
- L8-a: Given a populated log file, when running the terminal `logs` and `logs --last 20` commands, then the summary counts and up to the last 20 formatted lines are printed.

## 5. Edge cases
- Missing `logs/` directory: logging automatically creates parent folders before writing.
- Nested personal data inside tool call `args` (dicts or lists): all strings inside nested structures are masked before writing to the log.
- Empty or malformed lines in a log file: `summarize_logs` skips blank lines safely without crashing.

## 6. Not included
- Input jailbreak blocking, 3-strikes flagging, canary leak check, PII middleware, human-in-the-loop interrupt prompts, and model/tool call limits (Feature 3)
- Structured ticket triage command (Bonus 1)
- Web API or frontend UI (Bonus 3–4)

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Should `logs` be committed to GitHub? | Never; `logs/` is gitignored and only created at runtime. |
| Should replies stream word-by-word in the terminal? | No, show tool steps while working and print the final reply only after the run ends. |

## 8. Change log
- v1 (2026-12-18): first version for Feature 2
