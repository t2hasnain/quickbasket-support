"""Terminal CLI for QuickBasket Support Copilot chat, approvals, and logs (R27, G8, L6, L8)."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.types import Command

from copilot.agent import build_agent
from copilot.config import get_embeddings, get_model, get_vector_client
from copilot.knowledge import build_index
from copilot.logs import log_event, summarize_logs
from copilot.store import Store
from copilot.triage import triage_message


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


def _stream_until_done_or_interrupt(
    agent: Any,
    payload: Any,
    thread_id: str,
) -> tuple[str, list[Any]]:
    """Stream agent updates, printing tool steps, returning (final_reply, interrupts)."""
    final_reply = ""
    interrupts: list[Any] = []
    for chunk in agent.stream(
        payload,
        config={"configurable": {"thread_id": thread_id}},
        stream_mode="updates",
    ):
        if "__interrupt__" in chunk:
            interrupts.extend(chunk["__interrupt__"])
            continue
        for node_update in chunk.values():
            if not isinstance(node_update, dict):
                continue
            for msg in node_update.get("messages", []):
                if isinstance(msg, AIMessage):
                    for tc in getattr(msg, "tool_calls", []) or []:
                        print(f"...using {tc.get('name')}")
                    if msg.content:
                        final_reply = str(msg.content)
    return final_reply, interrupts


def _prompt_staff_decisions(
    interrupts: list[Any],
    thread_id: str,
    log_path: str | Path,
) -> list[dict[str, Any]]:
    """Prompt staff to approve or reject pending issue_refund requests and log decisions (G8, L6)."""
    decisions: list[dict[str, Any]] = []
    for intr in interrupts:
        value = getattr(intr, "value", intr)
        actions = value.get("action_requests", []) if isinstance(value, dict) else []
        for req in actions:
            tool_name = req.get("name", "issue_refund")
            args = req.get("args", {})
            print(f"\n[STAFF APPROVAL REQUIRED] {tool_name}: {json.dumps(args)}")
            while True:
                choice = input("Approve refund? (approve/reject): ").strip().lower()
                if choice in {"approve", "reject"}:
                    break
                print("Please enter 'approve' or 'reject'.")
            reason = input("Reason: ").strip() or ("Approved by staff" if choice == "approve" else "Rejected by staff")

            log_event(
                log_path,
                "approval",
                level="INFO",
                thread_id=thread_id,
                tool=tool_name,
                decision=choice,
                reason=reason,
            )
            if choice == "approve":
                decisions.append({"type": "approve"})
            else:
                decisions.append({"type": "reject", "message": reason})
    return decisions


def run_chat(log_path: str | Path = "logs/copilot.jsonl") -> None:
    """Run the interactive terminal support chat (R27, G8)."""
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

        payload: Any = {"messages": [{"role": "user", "content": user_text}]}
        final_reply = ""
        while True:
            reply, interrupts = _stream_until_done_or_interrupt(agent, payload, thread_id)
            if reply:
                final_reply = reply
            if not interrupts:
                break
            decisions = _prompt_staff_decisions(interrupts, thread_id, log_path)
            payload = Command(resume={"decisions": decisions})

        if final_reply:
            print(f"\nCopilot: {final_reply}")


def main(argv: list[str] | None = None) -> None:
    """CLI entry point supporting `chat`, `logs`, and `triage`."""
    parser = argparse.ArgumentParser(prog="copilot.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    chat_p = sub.add_parser("chat", help="Start interactive support chat")
    chat_p.add_argument("--log-path", default="logs/copilot.jsonl")

    logs_p = sub.add_parser("logs", help="Show log summary or recent lines")
    logs_p.add_argument("--last", type=int, default=None, help="Show last N log lines")
    logs_p.add_argument("--log-path", default="logs/copilot.jsonl")

    triage_p = sub.add_parser("triage", help="Classify one message using structured output (R19-R23)")
    triage_p.add_argument("message", help="Customer message to triage")

    rebuild_p = sub.add_parser("rebuild-index", help="Index help center markdown pages into Weaviate (K3, K4)")
    rebuild_p.add_argument("--folder", default="data/help", help="Folder containing help markdown pages")
    rebuild_p.add_argument("--collection", default=None, help="Target Weaviate collection name")

    args = parser.parse_args(argv)
    if args.command == "chat":
        run_chat(log_path=args.log_path)
    elif args.command == "logs":
        if args.last is not None:
            print(format_last_logs(log_path=args.log_path, last=args.last))
        else:
            print(format_log_summary(log_path=args.log_path))
    elif args.command == "triage":
        model = get_model()
        res = triage_message(args.message, model)
        print(json.dumps(res.model_dump(), indent=2, ensure_ascii=False))
    elif args.command == "rebuild-index":
        client = get_vector_client()
        try:
            stats = build_index(
                client,
                get_embeddings(),
                collection=args.collection,
                folder=args.folder,
            )
            print(
                f"Indexed {stats['pages']} help pages ({stats['chunks']} chunks)."
            )
        finally:
            client.close()


if __name__ == "__main__":
    main()
