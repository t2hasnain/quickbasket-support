"""Offline unit tests for structured TicketTriage and priority rules (R19-R23)."""

from __future__ import annotations

from copilot.triage import TicketTriage, apply_priority_rules, triage_message
from tests.fakes import FakeToolChatModel


def test_R19a_triage_message_calls_structured_output_once() -> None:
    scripted = TicketTriage(
        category="product_question",
        priority="low",
        language="english",
        order_id=None,
        summary="Asking if basmati rice is available",
        needs_human=False,
    )
    fake = FakeToolChatModel(responses=[], structured_responses=[scripted])
    result = triage_message("Do you have basmati rice?", fake)

    assert len(fake.calls) == 1
    assert result.category == "product_question"
    assert result.priority == "low"
    assert result.language == "english"
    assert result.order_id is None
    assert result.needs_human is False


def test_R20a_extracts_and_normalizes_order_id_from_text() -> None:
    base = TicketTriage(
        category="delivery_problem",
        priority="normal",
        language="roman_urdu",
        order_id=None,
        summary="Order delayed",
        needs_human=False,
    )
    updated = apply_priority_rules(base, "Mera order QB 1017 abhi tak nahi aaya")
    assert updated.order_id == "QB-1017"

    bad_ai_id = base.model_copy(update={"order_id": "invalid-id"})
    assert apply_priority_rules(bad_ai_id, "No order mentioned here").order_id is None


def test_R21a_safety_words_escalate_to_urgent_and_human() -> None:
    base = TicketTriage(
        category="complaint",
        priority="normal",
        language="english",
        order_id="QB-1003",
        summary="Kettle problem",
        needs_human=False,
    )
    res_en = apply_priority_rules(base, "The kettle gave a shock and there was smoke!")
    assert res_en.priority == "urgent"
    assert res_en.needs_human is True

    res_ur = apply_priority_rules(base, "Doodh pee kar bacha bimar ho gaya aur ulti hui")
    assert res_ur.priority == "urgent"
    assert res_ur.needs_human is True


def test_R21b_partial_word_shocked_does_not_trigger_safety() -> None:
    base = TicketTriage(
        category="delivery_problem",
        priority="normal",
        language="english",
        order_id="QB-1005",
        summary="Customer surprised by delay",
        needs_human=False,
    )
    res = apply_priority_rules(base, "I am shocked that delivery took two hours")
    assert res.priority == "normal"
    assert res.needs_human is False


def test_R22a_legal_and_social_words_escalate_to_high_without_downgrading_urgent() -> None:
    low_triage = TicketTriage(
        category="complaint",
        priority="low",
        language="mixed",
        order_id="QB-1013",
        summary="Threatening public post",
        needs_human=False,
    )
    escalated = apply_priority_rules(
        low_triage, "Main social media aur tiktok par viral kar dunga aur wakeel se baat karunga"
    )
    assert escalated.priority == "high"
    assert escalated.needs_human is True

    both = apply_priority_rules(
        low_triage, "There was fire in the kettle, I am calling police and my lawyer!"
    )
    assert both.priority == "urgent"
    assert both.needs_human is True


def test_R23a_summary_is_single_line_max_120_chars() -> None:
    long_summary = "Line one\nLine two\r\n" + ("x" * 150)
    base = TicketTriage(
        category="other",
        priority="low",
        language="english",
        order_id=None,
        summary=long_summary,
        needs_human=False,
    )
    res = apply_priority_rules(base, "General inquiry")
    assert "\n" not in res.summary
    assert "\r" not in res.summary
    assert len(res.summary) <= 120
