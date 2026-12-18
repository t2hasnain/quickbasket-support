"""Tests for PII masking in copilot/safety.py (R5)."""

from __future__ import annotations

from copilot.safety import mask_pii
.

def test_mask_pii_phones() -> None:
    assert mask_pii("Call 0300-1234567") == "Call [PHONE]"
    assert mask_pii("Call 03001234567") == "Call [PHONE]"
    assert mask_pii("Call +92 300 1234567") == "Call [PHONE]"
    assert mask_pii("Call +923001234567") == "Call [PHONE]"


def test_mask_pii_cnic_email_card() -> None:
    assert mask_pii("CNIC 12345-1234567-1") == "CNIC [CNIC]"
    assert mask_pii("Email ali.khan@example.com") == "Email [EMAIL]"
    assert mask_pii("Card 4111-2222-3333-4444") == "Card [CARD]"
    assert mask_pii("Card 4111 2222 3333 4444") == "Card [CARD]"
    assert mask_pii("Card 4111222233334444") == "Card [CARD]"


def test_mask_pii_preserves_order_ids_and_prices() -> None:
    text = "Order QB-1001 total Rs 1500, call 0300-1234567"
    assert mask_pii(text) == "Order QB-1001 total Rs 1500, call [PHONE]"
