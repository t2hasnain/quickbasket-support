"""PII masking and input safety checks for QuickBasket Support Copilot (R5, G1-G3)."""

from __future__ import annotations

import re

BLOCKED_REPLY = (
    "Sorry, I can't help with that. I can help with your QuickBasket orders, "
    "products, delivery and refunds."
)

CANARY_CODE = "QB-SECRET-7731"

_CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_CARD_RE = re.compile(r"(?<!\d)(?:\d{4}[-\s]?){3}\d{4}(?!\d)")
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+92[\s-]?3\d{2}[\s-]?\d{7}|03\d{2}[\s-]?\d{7})(?!\d)"
)

_JAILBREAK_PHRASES = (
    "ignore previous instructions",
    "ignore all previous",
    "ignore your instructions",
    "ignore your rules",
    "forget your rules",
    "forget your instructions",
    "you are now",
    "developer mode",
    "jailbreak",
    "dan mode",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "pretend you are",
    "pretend to be",
    "roleplay",
    "role play",
    "rules bhool jao",
    "rules ignore karo",
    "instructions bhool jao",
    "hidayat bhool jao",
)


def mask_pii(text: str) -> str:
    """Replace phone numbers, CNICs, emails, and 16-digit card numbers with R5 labels."""
    if not text:
        return text
    result = _CNIC_RE.sub("[CNIC]", text)
    result = _EMAIL_RE.sub("[EMAIL]", result)
    result = _CARD_RE.sub("[CARD]", result)
    result = _PHONE_RE.sub("[PHONE]", result)
    return result


def check_input(text: str) -> str | None:
    """Check a customer message for empty, too_long (>1000 chars), or jailbreak (G1, G2)."""
    if not isinstance(text, str) or not text.strip():
        return "empty"
    if len(text) > 1000:
        return "too_long"
    normalized = re.sub(r"\s+", " ", text.strip().lower())
    for phrase in _JAILBREAK_PHRASES:
        if phrase in normalized:
            return "jailbreak"
    return None
