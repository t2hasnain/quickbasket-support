"""Terminal CLI for QuickBasket Support Copilot chat and logs (R27, L8)."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage

from copilot.agent import build_agent
from copilot.config import get_model
from copilot.logs import summarize_logs
from copilot.store import Store


def format_log_summary(log_path: str | Path = "logs/copilot.jsonl") -> str:
    """Return a human-readable summary of the JSONL log counters (L7, L8)."""
    summary = summarize_logs(log_path)
    lines = ["=== QuickBasket Log Summary ==="]
    for key, value in summary.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def format_last_logs(
    log_path: str | Path = "logs/copilot.jsonl",
    last: int = 20,
) -> str:
    """Return the last N log entries in a readable single-line format (L8)."""
    path = Path(log_path)
    if not path.exists():
        return "No logs found."

    raw_lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not raw_lines:
        return "No logs found."

    formatted: list[str] = []
    for raw in raw_lines[-last:]:
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            formatted.append(raw)
            continue
        ts = entry.get("time", "")
        lvl = entry.get("level", "")
        evt = entry.get("event", "")
        tid = entry.get("thread_id", "-")
        extras = {
            k: v
            for k, v in entry.items()
            if k not in {"time", "level", "event", "thread_id"}
        }
        formatted.append(f"[{ts}] {lvl} {evt} (thread={tid}) {json.dumps(extras, ensure_ascii=False)}")
    return "\n".join(formatted)


def run_chat(log_path: str | Path = "logs/copilot.jsonl") -> None:
    """Run the interactive terminal support chat (R27)."""
    model = get_model()
    store = Store()
    agent = build_agent(model, store, log_path=log_path)
    thread_id = uuid.uuid4().hex[:8]
    print(f"QuickBasket Support Copilot (chat={thread_id}). Type 'new' for a fresh chat, 'exit' to quit.")

    while True:
        try:
            user_text = input("\nCustomer: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if user_text.lower() == "exit":
            print("Goodbye.")
            break
        if user_text.lower() == "new":
            thread_id = uuid.uuid4().hex[:8]
            print(f"Started new chat (chat={thread_id}).")
            continue

        final_reply = ""
        for chunk in agent.stream(
            {"messages": [{"role": "user", "content": user_text}]},
            config={"configurable": {"thread_id": thread_id}},
            stream_mode="updates",
        ):
            for node_update in chunk.values():
                if not isinstance(node_update, dict):
                    continue
                for msg in node_update.get("messages", []):
                    if isinstance(msg, AIMessage):
                        for tc in getattr(msg, "tool_calls", []) or []:
                            print(f"...using {tc.get('name')}")
                        if msg.content:
                            final_reply = str(msg.content)

        if final_reply:
            print(f"\nCopilot: {final_reply}")


def main(argv: list[str] | None = None) -> None:
    """CLI entry point supporting `chat` and `logs`."""
    parser = argparse.ArgumentParser(prog="copilot.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    chat_p = sub.add_parser("chat", help="Start interactive support chat")
    chat_p.add_argument("--log-path", default="logs/copilot.jsonl")

    logs_p = sub.add_parser("logs", help="Show log summary or recent lines")
    logs_p.add_argument("--last", type=int, default=None, help="Show last N log lines")
    logs_p.add_argument("--log-path", default="logs/copilot.jsonl")

    args = parser.parse_args(argv)
    if args.command == "chat":
        run_chat(log_path=args.log_path)
    elif args.command == "logs":
        if args.last is not None:
            print(format_last_logs(log_path=args.log_path, last=args.last))
        else:
            print(format_log_summary(log_path=args.log_path))


if __name__ == "__main__":
    main()
