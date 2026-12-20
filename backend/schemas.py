"""Pydantic v2 request and response schemas for QuickBasket Backend API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class StaffPermissions(BaseModel):
    can_approve_refunds: bool = False
    can_manage_orders: bool = False
    can_manage_tickets: bool = False
    can_manage_products: bool = False


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    phone: str = Field(..., min_length=7, max_length=25)
    area: str = Field(default="Gulshan-e-Iqbal", min_length=2, max_length=80)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=120)
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    user_id: str
    name: str
    email: str
    phone_masked: str
    area: str
    role: Literal["customer", "staff", "admin"]
    active: bool
    permissions: StaffPermissions


class AuthResponse(BaseModel):
    token: str
    user: UserPublic


class StaffCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    phone: str = Field(default="0300-0000000", min_length=7, max_length=25)
    password: str = Field(..., min_length=8, max_length=128)
    permissions: StaffPermissions


class StaffUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    active: bool | None = None
    permissions: StaffPermissions | None = None


class ProductCreateRequest(BaseModel):
    sku: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=120)
    category: Literal["fresh", "grocery", "household", "electronics"]
    price: int = Field(..., gt=0, le=1_000_000)
    in_stock: bool = True


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: Literal["fresh", "grocery", "household", "electronics"] | None = None
    price: int | None = Field(default=None, gt=0, le=1_000_000)
    in_stock: bool | None = None


class CartItemRequest(BaseModel):
    sku: str = Field(..., min_length=1, max_length=20)
    qty: int = Field(..., ge=1, le=50)


class CartItemPatchRequest(BaseModel):
    qty: int = Field(..., ge=0, le=50)


class CheckoutRequest(BaseModel):
    area: str = Field(..., min_length=2, max_length=80)
    note: str = Field(default="", max_length=300)
    payment_method: Literal["cod", "card_on_delivery"] = "cod"
    idempotency_key: str | None = Field(default=None, max_length=80)


class OrderStatusPatchRequest(BaseModel):
    status: Literal["placed", "packed", "out_for_delivery", "delivered", "cancelled"]


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=2000)


class ChatRequest(BaseModel):
    thread_id: str = Field(..., min_length=1, max_length=80)
    message: str = Field(default="", max_length=2000)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=30)


class ApproveRequest(BaseModel):
    thread_id: str = Field(..., min_length=1, max_length=80)
    decision: Literal["approve", "reject"]
    reason: str = Field(default="", max_length=300)


class TriageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class StoreSettingsModel(BaseModel):
    free_delivery_threshold: int = Field(default=5000, ge=0, le=100_000)
    delivery_fee: int = Field(default=150, ge=0, le=5000)
    delivery_hours: str = Field(default="9:00 AM – 9:00 PM", max_length=80)
    support_hours: str = Field(default="9:00 AM – 11:00 PM", max_length=80)
    announcement: str = Field(
        default="Same-day delivery on all Fresh items across Karachi.",
        max_length=200,
    )
