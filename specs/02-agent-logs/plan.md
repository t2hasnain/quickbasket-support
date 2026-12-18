# Plan: Support chat agent and logs

- Spec: specs/02-agent-logs/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Build structured JSONL logging and log summarization in `copilot/logs.py` with recursive PII masking (`mask_pii`). Build `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` in `copilot/agent.py` using LangChain 1.x `create_agent`, 5 `@tool` wrappers around `Store`, a LangGraph `InMemorySaver` default checkpointer, and custom middleware for logging (`message_in`, `message_out`, `tool_call`, `error`) and safe tool-error handling (`R28`). Build the terminal interface (`chat`, `logs`, `logs --last N`) in `copilot/cli.py`. Build a deterministic `FakeToolChatModel` in `tests/fakes.py` so all tests run offline without `.env`.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/logs.py` | new | `log_event()`, `summarize_logs()`, recursive PII masking helper |
| `copilot/agent.py` | new | `TOOL_NAMES`, system prompt builder, 5 `@tool` functions, logging/error middleware, `build_agent()` |
| `copilot/cli.py` | new | Terminal `chat`, `logs`, and `logs --last N` commands |
| `tests/fakes.py` | new | Fake chat model supporting `bind_tools` and scripted text/tool-call responses |
| `tests/test_setup.py` | changed | Add 3rd setup test using `tests/fakes.py` inside `build_agent` (`S7`) |
| `tests/test_logs.py` | new | Tests for `log_event`, masking/truncation, and `summarize_logs` |
| `tests/test_agent.py` | new | Tests for 5 tools, memory per `thread_id`, system prompt, and `R28` broken tool handling |

## 3. Data
```json
{"time": "2026-12-21T14:05:09", "level": "INFO", "event": "tool_call", "thread_id": "t-1", "tool": "get_order", "args": {"order_id": "QB-1001"}, "ok": true, "ms": 4}
```

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `log_event(path, event, level="INFO", **fields)` | `path`, `event`, `level`, `**fields` | dict written as one JSON line | L1–L6 |
| `summarize_logs(path)` | `path` | dict with 8 exact counter keys | L7 |
| `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` | `model`, `store`, `checkpointer`, `log_path` | compiled LangChain agent (`create_agent`) | R24–R26, R28–R29 |
| `cli.main()` (`chat`, `logs`) | CLI args | interactive terminal chat or log output | R27, L8 |

## 5. Screens
Terminal CLI (`python -m copilot.cli chat`, `python -m copilot.cli logs`, `python -m copilot.cli logs --last 20`):
- `chat`: shows `...using <tool_name>` while tools run, prints final reply at end, supports `new` and `exit`.
- `logs`: prints the 8 summary counts (`L7`); `--last 20` prints the last 20 lines in readable form (`L8`).

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_fake_model_in_agent_calls_one_tool` | S7 | `tests/test_setup.py` |
| `test_L1a_log_event_writes_jsonl_and_creates_dir` | L1-a | `tests/test_logs.py` |
| `test_L2a_L3a_log_event_has_required_fields_and_levels` | L2-a, L3-a | `tests/test_logs.py` |
| `test_L4a_log_event_masks_pii_and_truncates_500_chars` | L4-a | `tests/test_logs.py` |
| `test_L6a_log_event_records_approval_fields` | L6-a | `tests/test_logs.py` |
| `test_L7a_summarize_logs_missing_and_populated` | L7-a | `tests/test_logs.py` |
| `test_R24a_agent_has_exact_five_tools` | R24-a | `tests/test_agent.py` |
| `test_R25a_system_prompt_includes_policies_and_rules` | R25-a | `tests/test_agent.py` |
| `test_R26a_memory_persists_per_thread_and_isolates_threads` | R26-a | `tests/test_agent.py` |
| `test_R28a_broken_tool_does_not_crash_and_logs_error` | R28-a | `tests/test_agent.py` |
| `test_L5a_agent_logs_message_in_tool_call_and_message_out` | L5-a, R29-a | `tests/test_agent.py` |
| `test_L8a_cli_logs_summary_and_last_n` | L8-a | `tests/test_logs.py` |

## 7. Risks
- **Middleware order:** Logging middleware must wrap tool calls (`wrap_tool_call`) and agent lifecycle (`before_agent`, `after_agent`) without interfering with LangChain's message state or tool error recovery (`R28`).
- **Fake model compatibility with `create_agent`:** `FakeToolChatModel` must subclass `BaseChatModel`, implement `_generate` and `bind_tools`, and return `AIMessage` with `tool_calls` formatted as `{"name": ..., "args": ..., "id": ...}` so LangGraph `ToolNode` executes the tools properly.
