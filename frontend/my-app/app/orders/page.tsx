"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Headphones, Package, RefreshCw } from "lucide-react";
import { CustomerShell } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import { type OrderRecord, formatRs, qbApi } from "@/lib/api";

function statusBadgeStyle(status: OrderRecord["status"]): string {
  switch (status) {
    case "delivered":
      return "bg-[#DCFCE7] text-[#166534]";
    case "out_for_delivery":
      return "bg-[#FEF3C7] text-[#92400E]";
    case "cancelled":
      return "bg-[#FEE2E2] text-[#991B1B]";
    default:
      return "bg-[#DBEAFE] text-[#1E40AF]";
  }
}

export default function CustomerOrdersPage() {
  const { user, loading: authLoading } = useAuth();
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [loading, setLoading] = useState(false);

  async function fetchOrders() {
    if (!user) return;
    setLoading(true);
    try {
      const res = await qbApi<{ orders: OrderRecord[] }>("/my/orders");
      setOrders(res.orders);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (user) {
      const timer = setTimeout(() => void fetchOrders(), 0);
      return () => clearTimeout(timer);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  return (
    <CustomerShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display font-bold text-xl text-[#111827]">
              My Orders & Refund Eligibility
            </h1>
            <p className="text-xs text-[#4B5563]">
              Only delivered orders qualify for line-item refunds (1 day for Fresh, 7 days for Grocery/Household/Electronics). Delivery fees are non-refundable.
            </p>
          </div>
          {user && (
            <button
              type="button"
              onClick={() => void fetchOrders()}
              className="qb-btn-secondary text-xs py-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh
            </button>
          )}
        </div>

        {authLoading ? null : !user ? (
          <div className="qb-card p-8 text-center space-y-3">
            <Package className="w-8 h-8 text-[#6B7280] mx-auto" />
            <p className="text-sm font-semibold">Sign in to view your QuickBasket orders</p>
            <p className="text-xs text-[#6B7280]">
              Tip: Sign in with the seeded customer account (`customer@quickbasket.pk`) or place a new order.
            </p>
            <Link href="/login" className="qb-btn-primary inline-flex">
              Sign In
            </Link>
          </div>
        ) : loading ? (
          <div className="qb-card p-8 text-center text-xs text-[#6B7280]">Loading orders...</div>
        ) : orders.length === 0 ? (
          <div className="qb-card p-8 text-center space-y-3">
            <p className="text-sm font-semibold">No orders placed yet</p>
            <Link href="/" className="qb-btn-primary inline-flex">
              Browse Storefront
            </Link>
          </div>
        ) : (
          <div className="space-y-4">
            {orders.map((order) => (
              <section key={order.order_id} className="qb-card overflow-hidden bg-white">
                <div className="px-5 py-3.5 bg-[#FAF9F6] border-b border-[#E5E7EB] flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="font-mono-id font-bold text-sm text-[#111827]">
                      {order.order_id}
                    </span>
                    <span className={`qb-badge capitalize ${statusBadgeStyle(order.status)}`}>
                      {order.status.replace(/_/g, " ")}
                    </span>
                    <span className="text-xs text-[#4B5563]">
                      Placed: <span className="font-mono-id">{order.placed_on}</span>
                      {order.delivered_on && (
                        <>
                          {" "}· Delivered: <span className="font-mono-id">{order.delivered_on}</span>
                        </>
                      )}
                    </span>
                    <span className="text-xs text-[#6B7280]">· {order.area}</span>
                  </div>

                  <div className="flex items-center gap-2">
                    <Link
                      href={`/support?prompt=${encodeURIComponent(
                        order.status === "delivered"
                          ? `I want to check refund eligibility for my order ${order.order_id}`
                          : `Where is my order ${order.order_id}?`
                      )}`}
                      className="qb-btn-secondary text-xs py-1.5 px-3"
                    >
                      <Headphones className="w-3.5 h-3.5 text-[#14532D]" />
                      {order.status === "delivered" ? "Request Refund / Support" : "Track with Copilot"}
                    </Link>
                  </div>
                </div>

                <div className="p-5 space-y-3">
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[600px] text-xs">
                    <thead>
                      <tr className="text-left text-[#6B7280] border-b border-[#E5E7EB]">
                        <th className="pb-2 font-medium">SKU</th>
                        <th className="pb-2 font-medium">Item</th>
                        <th className="pb-2 font-medium">Category</th>
                        <th className="pb-2 font-medium text-right">Qty × Price</th>
                        <th className="pb-2 font-medium text-right">Line Total</th>
                        <th className="pb-2 font-medium text-right">Refund Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7EB]">
                      {order.items.map((item) => (
                        <tr key={item.sku}>
                          <td className="py-2.5 font-mono-id text-[#4B5563]">{item.sku}</td>
                          <td className="py-2.5 font-medium text-[#111827]">{item.name}</td>
                          <td className="py-2.5 capitalize text-[#4B5563]">{item.category}</td>
                          <td className="py-2.5 text-right tabular-nums text-[#4B5563]">
                            {item.qty} × {formatRs(item.price)}
                          </td>
                          <td className="py-2.5 text-right tabular-nums font-medium text-[#111827]">
                            {formatRs(item.line_total)}
                          </td>
                          <td className="py-2.5 text-right">
                            {item.refund ? (
                              <span className="qb-badge bg-[#DCFCE7] text-[#166534] font-mono-id">
                                Approved · {item.refund.refund_id} ({formatRs(item.refund.amount)})
                              </span>
                            ) : order.status === "delivered" ? (
                              <Link
                                href={`/support?prompt=${encodeURIComponent(
                                  `Please refund item ${item.sku} (${item.name}) in order ${order.order_id} because it arrived damaged.`
                                )}`}
                                className="text-[#14532D] font-medium hover:underline"
                              >
                                Request via Copilot →
                              </Link>
                            ) : (
                              <span className="text-[#9CA3AF]">After delivery</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  </div>

                  <div className="pt-3 border-t border-[#E5E7EB] flex flex-wrap items-center justify-between gap-2 text-xs text-[#4B5563]">
                    <div>
                      <span>Masked Phone: </span>
                      <span className="font-mono-id">{order.phone}</span>
                      {order.note && (
                        <span className="ml-3">
                          Note: <span className="italic">{order.note}</span>
                        </span>
                      )}
                    </div>
                    <div className="tabular-nums space-x-4">
                      <span>
                        Delivery Fee:{" "}
                        <strong>{order.delivery_fee === 0 ? "Free" : formatRs(order.delivery_fee)}</strong>
                      </span>
                      <span className="text-sm text-[#111827]">
                        Total: <strong>{formatRs(order.total)}</strong>
                      </span>
                    </div>
                  </div>
                </div>
              </section>
            ))}
          </div>
        )}
      </div>
    </CustomerShell>
  );
}
