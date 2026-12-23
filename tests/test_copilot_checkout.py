"""Tests for Copilot cart & checkout tools (add_to_cart, view_cart, place_order) with RBAC & limits."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from backend.app import create_app
from tests.fakes import FakeToolChatModel

SECRET = "test-secret"


def _signup_customer(client: TestClient, email: str = "shopper@example.com") -> str:
    res = client.post(
        "/auth/signup",
        headers={"X-API-Secret": SECRET},
        json={
            "name": "Shopper",
            "email": email,
            "phone": "0300-1234567",
            "password": "Password123!",
        },
    )
    assert res.status_code == 201
    return res.json()["token"]


def test_guest_cannot_add_to_cart_or_place_order_via_copilot(tmp_path: Path):
    model = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc1", "name": "add_to_cart", "args": {"sku": "F-101", "qty": 2}},
                    {"id": "tc2", "name": "place_order", "args": {"area": "Clifton"}},
                ],
            ),
            "Please sign in first to add items or place an order.",
        ]
    )
    app = create_app(model=model, log_path=tmp_path / "api.jsonl", api_secret=SECRET, use_supabase=False)
    client = TestClient(app)

    res = client.post(
        "/chat",
        headers={"X-API-Secret": SECRET},
        json={"thread_id": "guest-shop", "message": "Add bananas and order to Clifton"},
    )
    assert res.status_code == 200
    assert res.json()["created_order"] is None
    second_call = "\n".join(str(m.content) for m in model.calls[1])
    assert "Please sign in" in second_call


def test_customer_can_add_to_cart_and_place_order_via_copilot(tmp_path: Path):
    model = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc1", "name": "add_to_cart", "args": {"sku": "F-101", "qty": 2}},
                    {"id": "tc2", "name": "view_cart", "args": {}},
                    {"id": "tc3", "name": "place_order", "args": {"area": "Clifton", "note": "Ring bell"}},
                ],
            ),
            "Your order is placed!",
        ]
    )
    app = create_app(model=model, log_path=tmp_path / "api.jsonl", api_secret=SECRET, use_supabase=False)
    client = TestClient(app)
    token = _signup_customer(client)

    res = client.post(
        "/chat",
        headers={"X-API-Secret": SECRET, "Authorization": f"Bearer {token}"},
        json={"thread_id": "shop-1", "message": "Add 2 bananas and deliver to Clifton"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["created_order"] is not None
    order_id = body["created_order"]["order_id"]
    assert order_id.startswith("QB-")
    assert "add_to_cart" in body["tools_used"]
    assert "place_order" in body["tools_used"]

    # Order appears in /my/orders
    orders_res = client.get(
        "/my/orders",
        headers={"X-API-Secret": SECRET, "Authorization": f"Bearer {token}"},
    )
    assert orders_res.status_code == 200
    assert any(o["order_id"] == order_id for o in orders_res.json()["orders"])


def test_copilot_cart_enforces_qty_limits(tmp_path: Path):
    model = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc1", "name": "add_to_cart", "args": {"sku": "F-101", "qty": 99}},
                ],
            ),
            "Quantity limit is 1 to 20 per request.",
        ]
    )
    app = create_app(model=model, log_path=tmp_path / "api.jsonl", api_secret=SECRET, use_supabase=False)
    client = TestClient(app)
    token = _signup_customer(client, email="limit@example.com")

    res = client.post(
        "/chat",
        headers={"X-API-Secret": SECRET, "Authorization": f"Bearer {token}"},
        json={"thread_id": "limit-1", "message": "Add 99 bananas"},
    )
    assert res.status_code == 200
    second_call = "\n".join(str(m.content) for m in model.calls[1])
    assert "between 1 and 20" in second_call


def test_copilot_electronic_led_keyword_resolves_and_orders(tmp_path: Path):
    model = FakeToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc1", "name": "find_products", "args": {"query": "electronic led"}},
                    {"id": "tc2", "name": "add_to_cart", "args": {"sku": "electronic led", "qty": 1}},
                    {"id": "tc3", "name": "place_order", "args": {"area": "Clifton"}},
                ],
            ),
            "Placed your order for LED bulbs (pack of 4)!",
        ]
    )
    app = create_app(model=model, log_path=tmp_path / "api.jsonl", api_secret=SECRET, use_supabase=False)
    client = TestClient(app)
    token = _signup_customer(client, email="led@example.com")

    res = client.post(
        "/chat",
        headers={"X-API-Secret": SECRET, "Authorization": f"Bearer {token}"},
        json={"thread_id": "led-1", "message": "make an order in electronic led to Clifton"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["created_order"] is not None
    assert body["created_order"]["items"][0]["sku"] == "E-404"
