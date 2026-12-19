"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, Minus, Plus, ShieldCheck, ShoppingBag, Trash2, Truck, X } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { ApiClientError, type OrderRecord, formatRs, qbApi } from "@/lib/api";

const KARACHI_AREAS = [
  "Gulshan-e-Iqbal",
  "Clifton",
  "DHA",
  "PECHS",
  "North Nazimabad",
  "Gulistan-e-Jauhar",
  "Malir",
  "Korangi",
];

export function CartDrawer() {
  const router = useRouter();
  const { user, cart, cartOpen, setCartOpen, updateCartQty, refreshCart } = useAuth();

  const [area, setArea] = useState(user?.area || "Gulshan-e-Iqbal");
  const [note, setNote] = useState("");
  const [paymentMethod, setPaymentMethod] = useState<"cod" | "card_on_delivery">("cod");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [placedOrder, setPlacedOrder] = useState<OrderRecord | null>(null);

  if (!cartOpen) return null;

  const progressPct = Math.min(
    100,
    Math.round((cart.subtotal / Math.max(1, cart.free_delivery_threshold)) * 100)
  );

  async function handleCheckout(e: React.FormEvent) {
    e.preventDefault();
    if (!user) {
      setCartOpen(false);
      router.push("/login");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const idemKey = `qb-${user.user_id}-${cart.subtotal}-${Date.now()}`;
      const created = await qbApi<OrderRecord>("/orders/checkout", {
        method: "POST",
        body: JSON.stringify({
          area,
          note,
          payment_method: paymentMethod,
          idempotency_key: idemKey,
        }),
      });
      setPlacedOrder(created);
      setNote("");
      await refreshCart();
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Unable to place order right now.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/35">
      <div
        className="w-full max-w-md bg-[#FFFFFF] h-full flex flex-col border-l border-[#E5E7EB]"
        style={{ boxShadow: "0 4px 12px rgba(17, 24, 39, 0.08)" }}
      >
        {/* Header */}
        <div className="px-5 py-4 border-b border-[#E5E7EB] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <ShoppingBag className="w-5 h-5 text-[#14532D]" />
            <h2 className="font-display font-semibold text-base text-[#111827]">
              Your Basket
            </h2>
            <span className="qb-badge bg-[#DCFCE7] text-[#166534] tabular-nums">
              {cart.items.reduce((acc, i) => acc + i.qty, 0)} items
            </span>
          </div>
          <button
            type="button"
            onClick={() => {
              setPlacedOrder(null);
              setCartOpen(false);
            }}
            className="p-1.5 rounded-md text-[#4B5563] hover:bg-[#F3F4F6]"
            aria-label="Close cart"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Free-delivery progress */}
        <div className="px-5 py-3 bg-[#FAF9F6] border-b border-[#E5E7EB]">
          <div className="flex items-center justify-between text-xs text-[#4B5563] mb-1.5">
            <span className="flex items-center gap-1.5 font-medium">
              <Truck className="w-3.5 h-3.5 text-[#14532D]" />
              {cart.subtotal >= cart.free_delivery_threshold ? (
                <span className="text-[#166534]">Free Karachi delivery unlocked!</span>
              ) : (
                <span>
                  Add <strong className="tabular-nums text-[#111827]">{formatRs(cart.amount_to_free_delivery)}</strong> more for free delivery
                </span>
              )}
            </span>
            <span className="tabular-nums">{progressPct}%</span>
          </div>
          <div className="w-full h-1.5 bg-[#E5E7EB] rounded-full overflow-hidden">
            <div
              className="h-full bg-[#14532D] transition-all duration-200"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {placedOrder ? (
            <div className="qb-card p-5 bg-[#FAF9F6] space-y-3">
              <div className="flex items-center gap-2 text-[#166534]">
                <CheckCircle2 className="w-5 h-5" />
                <span className="font-display font-semibold text-base">Order Confirmed</span>
              </div>
              <p className="text-sm text-[#4B5563]">
                Order <span className="font-mono-id font-semibold text-[#111827]">{placedOrder.order_id}</span> is now{" "}
                <span className="font-medium text-[#111827]">placed</span> for delivery to{" "}
                <span className="font-medium text-[#111827]">{placedOrder.area}</span>.
              </p>
              <div className="text-xs text-[#4B5563] border-t border-[#E5E7EB] pt-2.5 flex justify-between tabular-nums">
                <span>Total (Pay on Delivery)</span>
                <strong className="text-sm text-[#111827]">{formatRs(placedOrder.total)}</strong>
              </div>
              <div className="pt-2 flex gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setPlacedOrder(null);
                    setCartOpen(false);
                    router.push("/orders");
                  }}
                  className="qb-btn-primary w-full"
                >
                  Track My Order
                </button>
              </div>
            </div>
          ) : cart.items.length === 0 ? (
            <div className="py-14 text-center space-y-2">
              <ShoppingBag className="w-9 h-9 text-[#9CA3AF] mx-auto" />
              <p className="text-sm font-medium text-[#111827]">Your basket is empty</p>
              <p className="text-xs text-[#6B7280]">
                Browse fresh produce, grocery staples, and home essentials.
              </p>
            </div>
          ) : (
            <>
              <ul className="divide-y divide-[#E5E7EB]">
                {cart.items.map((item) => (
                  <li key={item.sku} className="py-3 flex items-center justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono-id text-[11px] text-[#6B7280]">{item.sku}</span>
                        {item.category === "fresh" && (
                          <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-[#FEF3C7] text-[#92400E]">
                            Same-day
                          </span>
                        )}
                      </div>
                      <p className="text-sm font-medium text-[#111827] truncate">{item.name}</p>
                      <p className="text-xs text-[#4B5563] tabular-nums">
                        {formatRs(item.price)} each
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <div className="inline-flex items-center border border-[#D1D5DB] rounded-md bg-white">
                        <button
                          type="button"
                          onClick={() => void updateCartQty(item.sku, item.qty - 1)}
                          className="p-1.5 text-[#4B5563] hover:bg-[#F3F4F6]"
                          aria-label="Decrease quantity"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <span className="px-2.5 text-xs font-semibold tabular-nums">
                          {item.qty}
                        </span>
                        <button
                          type="button"
                          onClick={() => void updateCartQty(item.sku, item.qty + 1)}
                          className="p-1.5 text-[#4B5563] hover:bg-[#F3F4F6]"
                          aria-label="Increase quantity"
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <button
                        type="button"
                        onClick={() => void updateCartQty(item.sku, 0)}
                        className="p-1.5 text-[#6B7280] hover:text-[#991B1B]"
                        aria-label="Remove item"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>

              {/* Checkout Form */}
              <form id="qb-checkout-form" onSubmit={handleCheckout} className="space-y-3 pt-3 border-t border-[#E5E7EB]">
                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Karachi Delivery Area
                  </label>
                  <select
                    value={area}
                    onChange={(e) => setArea(e.target.value)}
                    className="qb-input"
                  >
                    {KARACHI_AREAS.map((a) => (
                      <option key={a} value={a}>
                        {a}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Payment on Delivery
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => setPaymentMethod("cod")}
                      className={`text-xs font-medium py-2 px-3 rounded-md border ${
                        paymentMethod === "cod"
                          ? "border-[#14532D] bg-[#DCFCE7] text-[#14532D]"
                          : "border-[#D1D5DB] bg-white text-[#4B5563]"
                      }`}
                    >
                      Cash on Delivery
                    </button>
                    <button
                      type="button"
                      onClick={() => setPaymentMethod("card_on_delivery")}
                      className={`text-xs font-medium py-2 px-3 rounded-md border ${
                        paymentMethod === "card_on_delivery"
                          ? "border-[#14532D] bg-[#DCFCE7] text-[#14532D]"
                          : "border-[#D1D5DB] bg-white text-[#4B5563]"
                      }`}
                    >
                      Card on Delivery
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Rider Note (optional)
                  </label>
                  <input
                    type="text"
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    maxLength={240}
                    placeholder="Gate instructions (PII auto-masked per R4/R5)"
                    className="qb-input"
                  />
                  <p className="text-[11px] text-[#6B7280] mt-1 flex items-center gap-1">
                    <ShieldCheck className="w-3.5 h-3.5 text-[#14532D]" />
                    Personal numbers/CNICs in notes are automatically masked for privacy.
                  </p>
                </div>

                {error && (
                  <p className="text-xs text-[#991B1B] bg-[#FEE2E2] border border-[#FCA5A5] rounded-md px-3 py-2">
                    {error}
                  </p>
                )}
              </form>
            </>
          )}
        </div>

        {/* Footer totals */}
        {cart.items.length > 0 && !placedOrder && (
          <div className="px-5 py-4 border-t border-[#E5E7EB] bg-[#FAF9F6] space-y-2.5">
            <div className="space-y-1 text-xs text-[#4B5563] tabular-nums">
              <div className="flex justify-between">
                <span>Items Subtotal</span>
                <span>{formatRs(cart.subtotal)}</span>
              </div>
              <div className="flex justify-between">
                <span>Delivery Fee</span>
                <span>{cart.delivery_fee === 0 ? "Free" : formatRs(cart.delivery_fee)}</span>
              </div>
              <div className="flex justify-between text-sm font-semibold text-[#111827] pt-1 border-t border-[#E5E7EB]">
                <span>Total</span>
                <span>{formatRs(cart.total)}</span>
              </div>
            </div>
            <button
              type="submit"
              form="qb-checkout-form"
              disabled={submitting}
              className="qb-btn-primary w-full py-2.5"
            >
              {submitting ? "Placing Order..." : `Place Order · ${formatRs(cart.total)}`}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
