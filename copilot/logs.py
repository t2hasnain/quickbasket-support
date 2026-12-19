"""Structured JSON Lines logging and log summarization (L1-L7)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from copilot.safety import mask_pii


def _mask_value(value: Any) -> Any:
    """Recursively mask personal data in strings, dicts, lists, and tuples."""
    if isinstance(value, str):
        return mask_pii(value)
    if isinstance(value, dict):
        return {k: _mask_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_mask_value(v) for v in value]
    if isinstance(value, tuple):
        return [_mask_value(v) for v in value]
    return value


def log_event(
    path: str | Path,
    event: str,
    level: str = "INFO",
    **fields: Any,
) -> dict[str, Any]:
    """Write one masked JSONL log event and return the recorded dict."""
    log_file = Path(path)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    masked_fields = _mask_value(fields)
    if isinstance(masked_fields.get("text"), str):
        max_len = 200 if event == "guardrail_blocked" else 500
        masked_fields["text"] = masked_fields["text"][:max_len]

    entry: dict[str, Any] = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "level": level,
        "event": event,
        **masked_fields,
    }

    with log_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return entry


def summarize_logs(path: str | Path) -> dict[str, int]:
    """Return summary counts from a JSONL log file (all zeros if missing)."""
    counts = {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }
    log_file = Path(path)
    if not log_file.exists():
        return counts

    for line in log_file.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue

        event = entry.get("event")
        level = entry.get("level")

        if event == "message_in":
            counts["messages_in"] += 1
        elif event == "message_out":
            counts["messages_out"] += 1
        elif event == "tool_call":
            counts["tool_calls"] += 1
            if entry.get("ok") is False:
                counts["tool_errors"] += 1
        elif event in {"guardrail_blocked", "prompt_leak_blocked"}:
            counts["blocked"] += 1
        elif event == "approval" and entry.get("tool") == "issue_refund":
            decision = entry.get("decision")
            if decision in {"approve", "auto"}:
                counts["refunds_approved"] += 1
            elif decision == "reject":
                counts["refunds_rejected"] += 1

        if level == "ERROR":
            counts["errors"] += 1

    return counts
