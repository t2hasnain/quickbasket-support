# Plan: Customer agent and backend

- Spec: specs/05-customer-agent/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Implement `copilot/customer_agent.py` using LangChain 1.x `create_agent(..., context_schema=CustomerContext)` with the 8 `@tool` functions reading `runtime.context.customer_id` via `ToolRuntime`, Groq `get_model()` (passed in, never created inside `customer_agent.py`), `InMemorySaver` keyed by `f"{customer_id}:{chat_id}"`, and Phase 1 guardrail/logging/error middleware. Implement `copilot/api.py` with `create_app(...)` factory exposing `/api/health`, `/api/login`, `/api/logout`, `/api/chat`, and `/api/tickets` (keeping Phase 2 contract separate from Phase 1 bonus `backend/app.py` so both stay intact).

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/customer_agent.py` | new | `load_customers`, `check_login`, `CustomerContext`, `CUSTOMER_TOOL_NAMES`, `build_customer_agent`, `chat_once` |
| `copilot/api.py` | new | `create_app(...)` FastAPI factory for `/api/health`, `/api/login`, `/api/logout`, `/api/chat`, `/api/tickets` |
| `tests/test_customer_agent.py` | new | 10+ offline tests using `FakeToolChatModel` and FastAPI `TestClient` |

## 3. Data
```python
@dataclass
class CustomerContext:
    customer_id: str

# chat_once return shape (A9)
{
    "reply": "Delivery fee is Rs 150 (From: Delivery times and fees › Delivery fee).",
    "sources": ["Delivery times and fees › Delivery fee"],
    "ticket": None,
}
```

## 4. Functions & Endpoints
| Name / Endpoint | Input | Output | Rules |
|---|---|---|---|
| `load_customers(path="data/customers.json")` | path | `{customer_id: dict}` | A1 |
| `check_login(customers, customer_id, last4)` | `customers`, `id`, `last4` | `bool` | A1 |
| `build_customer_agent(model, store, desk, search, customers, ...)` | injected deps | compiled agent with 8 tools | A3–A6, A11 |
| `chat_once(agent, customer_id, chat_id, message)` | `agent`, ids, `str` | `{"reply", "sources", "ticket"}` | A6, A9 |
| `create_app(...)` -> `/api/health`, `/api/login`, `/api/logout`, `/api/chat`, `/api/tickets` | HTTP JSON + Bearer token | HTTP JSON (`200` / `401`) | A1–A2, A8–A12 |

## 5. Screens
Interactive Swagger docs at `http://localhost:8000/docs` (`uvicorn copilot.api:create_app --factory --reload`).

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_A1_login_success_and_identical_error_for_bad_id_or_digits` | A1-a | `tests/test_customer_agent.py` |
| `test_A2_A10_missing_bad_or_logged_out_token_returns_401` | A2-a, A10-a | `tests/test_customer_agent.py` |
| `test_A3_A7_customer_cannot_access_other_customer_orders` | A3-a, A7-a | `tests/test_customer_agent.py` |
| `test_A4_customer_agent_binds_exact_eight_tools` | A4-a | `tests/test_customer_agent.py` |
| `test_A5_customer_system_prompt_cites_sources_and_rules` | A5-a | `tests/test_customer_agent.py` |
| `test_A6_memory_isolated_by_customer_id_and_chat_id` | A6-a | `tests/test_customer_agent.py` |
| `test_A8_A9_api_chat_returns_reply_and_current_turn_sources` | A8-a, A9-a | `tests/test_customer_agent.py` |
| `test_A11_broken_tool_or_search_returns_apology_without_crash` | A11-a | `tests/test_customer_agent.py` |
| `test_A12_logs_include_customer_id_and_never_tokens` | A12-a | `tests/test_customer_agent.py` |
| `test_A8_api_tickets_returns_only_session_customer_tickets` | A8-a, A3-a | `tests/test_customer_agent.py` |

## 7. Risks
- **`ToolRuntime` signature in `langchain 1.7.0`:** Verify `from langchain.tools import ToolRuntime` and how `runtime.context.customer_id` is passed into `@tool` functions so the LLM schema hides `customer_id` completely (`A3`, `G14`).
- **Stubbing Feature 6 `desk` before Feature 6 is built:** Allow `desk=None` or a minimal in-memory desk interface in Feature 5 tests so Feature 5 passes cleanly before `copilot/tickets.py` is implemented in Feature 6.
