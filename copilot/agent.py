"""Support chat agent, 5 store tools, memory, and logging middleware (R24-R29, L5)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Literal

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, AgentState, Runtime, ToolCallRequest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_config

from copilot.config import store_today
from copilot.logs import log_event
from copilot.store import Store

TOOL_NAMES = [
    "get_order",
    "find_products",
    "check_refund",
    "issue_refund",
    "create_ticket",
]


def build_system_prompt(
    today: str | None = None,
    policies_path: str | Path = "data/policies.md",
) -> str:
    """Build the system prompt from data/policies.md, today's date, and R25 rules."""
    date_str = today if today is not None else store_today()
    p_file = Path(policies_path)
    policies_text = p_file.read_text(encoding="utf-8").strip() if p_file.exists() else ""

    return (
        f"You are the QuickBasket AI Support Copilot. Today's date is {date_str}.\n\n"
        "Behavior rules:\n"
        "- Use tools for every order, product, refund, or ticket fact. Never invent an order fact.\n"
        "- Always call check_refund before promising any refund.\n"
        "- Reply in the customer's language (English, Urdu, or Roman Urdu).\n"
        "- Talk only about QuickBasket orders, products, delivery, and refunds.\n"
        "- If you cannot solve a problem or a tool fails, apologize and create a support ticket.\n\n"
        f"{policies_text}"
    )


def _current_thread_id() -> str | None:
    """Best-effort lookup of the active LangGraph thread_id."""
    try:
        cfg = get_config()
        return cfg.get("configurable", {}).get("thread_id")
    except Exception:
        return None


class _LoggingAndSafetyMiddleware(AgentMiddleware):
    """Middleware that logs message_in, message_out, tool_call, and catches tool errors (R28, L5)."""

    def __init__(self, log_path: str | Path) -> None:
        self.log_path = log_path

    def before_agent(
        self,
        state: AgentState[Any],
        runtime: Runtime[Any],
    ) -> dict[str, Any] | None:
        messages = state.get("messages", [])
        last_human = next(
            (m for m in reversed(messages) if isinstance(m, HumanMessage)),
            None,
        )
        if last_human is not None:
            text = str(last_human.content)
            log_event(
                self.log_path,
                "message_in",
                level="INFO",
                thread_id=_current_thread_id(),
                text=text,
                chars=len(text),
            )
        return None

    def after_agent(
        self,
        state: AgentState[Any],
        runtime: Runtime[Any],
    ) -> dict[str, Any] | None:
        messages = state.get("messages", [])
        last_ai = next(
            (m for m in reversed(messages) if isinstance(m, AIMessage)),
            None,
        )
        if last_ai is not None and last_ai.content:
            log_event(
                self.log_path,
                "message_out",
                level="INFO",
                thread_id=_current_thread_id(),
                text=str(last_ai.content),
            )
        return None

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Any],
    ) -> ToolMessage | Any:
        tool_call = request.tool_call
        tool_name = tool_call.get("name", "unknown")
        args = tool_call.get("args", {})
        call_id = tool_call.get("id", "unknown")
        thread_id = _current_thread_id()
        start = time.perf_counter()

        try:
            result = handler(request)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            log_event(
                self.log_path,
                "tool_call",
                level="INFO",
                thread_id=thread_id,
                tool=tool_name,
                args=args,
                ok=True,
                ms=elapsed_ms,
            )
            return result
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            log_event(
                self.log_path,
                "tool_call",
                level="INFO",
                thread_id=thread_id,
                tool=tool_name,
                args=args,
                ok=False,
                ms=elapsed_ms,
            )
            log_event(
                self.log_path,
                "error",
                level="ERROR",
                thread_id=thread_id,
                where=tool_name,
                error=str(exc),
            )
            return ToolMessage(
                content=(
                    f"Tool '{tool_name}' encountered an error: {exc}. "
                    "Please apologize to the customer and offer to create a support ticket."
                ),
                tool_call_id=call_id,
                name=tool_name,
            )


def build_agent(
    model: BaseChatModel,
    store: Store,
    checkpointer: Any = None,
    log_path: str | Path = "logs/copilot.jsonl",
) -> Any:
    """Build and return the QuickBasket LangChain 1.x support agent."""

    @tool
    def get_order(order_id: str) -> str:
        """Look up a QuickBasket order by ID (e.g. QB-1001 or qb1001).

        Use this whenever a customer asks about an order's status, items, dates, or total.
        Input: order_id (str) - the order ID in any format.
        """
        order = store.get_order(order_id)
        if order is None:
            return "not found"
        return json.dumps(order, ensure_ascii=False)

    @tool
    def find_products(query: str) -> str:
        """Search QuickBasket products by partial name or SKU.

        Use this when a customer asks about product availability, price, or options.
        Input: query (str) - product name or SKU fragment.
        """
        return json.dumps(store.find_products(query), ensure_ascii=False)

    @tool
    def check_refund(order_id: str, sku: str, reason: str) -> str:
        """Check whether an item line in an order is eligible for a refund and how much.

        Always call this before promising a refund to a customer.
        Inputs: order_id (str), sku (str), reason (str).
        """
        return json.dumps(store.check_refund(order_id, sku, reason), ensure_ascii=False)

    @tool
    def issue_refund(order_id: str, sku: str, reason: str) -> str:
        """Issue a refund for one item line in a delivered order after checking eligibility.

        Inputs: order_id (str), sku (str), reason (str).
        """
        return json.dumps(store.issue_refund(order_id, sku, reason), ensure_ascii=False)

    @tool
    def create_ticket(
        summary: str,
        category: Literal[
            "order_status",
            "refund",
            "delivery_problem",
            "product_question",
            "complaint",
            "other",
        ],
        priority: Literal["low", "normal", "high", "urgent"],
        order_id: str | None = None,
    ) -> str:
        """Create a support ticket for QuickBasket staff when an issue needs follow-up.

        Inputs:
        - summary (str): 1-200 character summary.
        - category (str): one of 'order_status', 'refund', 'delivery_problem', 'product_question', 'complaint', 'other'.
        - priority (str): one of 'low', 'normal', 'high', 'urgent'.
        - order_id (optional str): existing order ID (e.g. 'QB-1001').
        """
        return json.dumps(
            store.create_ticket(summary, category, priority, order_id=order_id),
            ensure_ascii=False,
        )

    tools = [get_order, find_products, check_refund, issue_refund, create_ticket]
    saver = checkpointer if checkpointer is not None else InMemorySaver()
    middleware = [_LoggingAndSafetyMiddleware(log_path=log_path)]

    return create_agent(
        model=model,
        tools=tools,
        system_prompt=build_system_prompt(),
        middleware=middleware,
        checkpointer=saver,
    )
