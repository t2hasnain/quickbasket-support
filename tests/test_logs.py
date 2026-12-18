"""Tests for JSONL logging, PII masking, log summary, and CLI logs (L1-L8)."""

from __future__ import annotations

import json
from pathlib import Path

from copilot.cli import format_last_logs, format_log_summary
from copilot.logs import log_event, summarize_logs


def test_L1a_log_event_writes_jsonl_and_creates_dir(tmp_path: Path) -> None:
    log_path = tmp_path / "nested" / "copilot.jsonl"
    log_event(log_path, "message_in", thread_id="t-1", text="Hello", chars=5)
    log_event(log_path, "message_out", thread_id="t-1", text="Hi there")

    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["event"] == "message_in"
    assert json.loads(lines[1])["event"] == "message_out"


def test_L2a_L3a_log_event_has_required_fields_and_levels(tmp_path: Path) -> None:
    log_path = tmp_path / "copilot.jsonl"
    r1 = log_event(log_path, "message_in", level="INFO", thread_id="t-2", text="Hi", chars=2)
    r2 = log_event(log_path, "error", level="ERROR", thread_id="t-2", where="tool", error="boom")

    assert "time" in r1
    assert r1["level"] == "INFO"
    assert r1["event"] == "message_in"
    assert r1["thread_id"] == "t-2"
    assert r2["level"] == "ERROR"
    assert r2["event"] == "error"


def test_L4a_log_event_masks_pii_and_truncates_500_chars(tmp_path: Path) -> None:
    log_path = tmp_path / "copilot.jsonl"
    long_msg = "Call 0300-1234567 " + ("x" * 600)
    entry = log_event(
        log_path,
        "message_in",
        thread_id="t-3",
        text=long_msg,
        chars=len(long_msg),
        args={"phone": "0300-1234567", "tags": ["ali@example.com"]},
    )
    assert "0300-1234567" not in entry["text"]
    assert "[PHONE]" in entry["text"]
    assert len(entry["text"]) <= 500
    assert entry["args"]["phone"] == "[PHONE]"
    assert entry["args"]["tags"] == ["[EMAIL]"]


def test_L6a_log_event_records_approval_fields(tmp_path: Path) -> None:
    log_path = tmp_path / "copilot.jsonl"
    entry = log_event(
        log_path,
        "approval",
        thread_id="t-4",
        tool="issue_refund",
        decision="approve",
        reason="Verified damaged item",
    )
    assert entry["tool"] == "issue_refund"
    assert entry["decision"] == "approve"
    assert entry["reason"] == "Verified damaged item"


def test_L7a_summarize_logs_missing_and_populated(tmp_path: Path) -> None:
    missing_path = tmp_path / "does_not_exist.jsonl"
    assert summarize_logs(missing_path) == {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }

    log_path = tmp_path / "copilot.jsonl"
    log_event(log_path, "message_in", thread_id="t-1", text="hi", chars=2)
    log_event(log_path, "message_in", thread_id="t-1", text="hello", chars=5)
    log_event(log_path, "message_out", thread_id="t-1", text="reply")
    log_event(log_path, "tool_call", thread_id="t-1", tool="get_order", args={}, ok=False, ms=5)
    log_event(log_path, "guardrail_blocked", level="WARNING", thread_id="t-1", rule="jailbreak", text="bad")
    log_event(log_path, "approval", thread_id="t-1", tool="issue_refund", decision="approve", reason="ok")
    log_event(log_path, "approval", thread_id="t-1", tool="issue_refund", decision="reject", reason="no")
    log_event(log_path, "error", level="ERROR", thread_id="t-1", where="get_order", error="fail")

    summary = summarize_logs(log_path)
    assert summary == {
        "messages_in": 2,
        "messages_out": 1,
        "tool_calls": 1,
        "tool_errors": 1,
        "blocked": 1,
        "refunds_approved": 1,
        "refunds_rejected": 1,
        "errors": 1,
    }


def test_L8a_cli_logs_summary_and_last_n(tmp_path: Path) -> None:
    log_path = tmp_path / "copilot.jsonl"
    for i in range(5):
        log_event(log_path, "message_in", thread_id=f"t-{i}", text=f"msg {i}", chars=5)

    summary_text = format_log_summary(log_path)
    assert "messages_in: 5" in summary_text

    last_text = format_last_logs(log_path, last=3)
    lines = last_text.strip().splitlines()
    assert len(lines) == 3
    assert "msg 2" in lines[0]
    assert "msg 4" in lines[2]
