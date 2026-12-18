"""PII masking and input safety checks for QuickBasket Support Copilot."""

from __future__ import annotations

import re

_CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_CARD_RE = re.compile(r"(?<!\d)(?:\d{4}[-\s]?){3}\d{4}(?!\d)")
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+92[\s-]?3\d{2}[\s-]?\d{7}|03\d{2}[\s-]?\d{7})(?!\d)"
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
