"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, Lock, RefreshCw, Sparkles, XCircle } from "lucide-react";
import { OpsShell, type OpsNavTab } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import {
  ApiClientError,
  type OrderRecord,
  type PendingRefundThread,
  type Product,
  type RefundRecord,
  type TicketRecord,
  type TicketTriageResult,
  formatRs,
  qbApi,
} from "@/lib/api";

export default function StaffDeskPage() {
  const { user, loading: authLoading } = useAuth();

  const isAdmin = user?.role === "admin";
  const perms = user?.permissions || {
    can_approve_refunds: false,
    can_manage_orders: false,
    can_manage_tickets: false,
    can_manage_products: false,
  };

  const canRefunds = Boolean(isAdmin || perms.can_approve_refunds);
  const canTickets = Boolean(isAdmin || perms.can_manage_tickets);
  const canOrders = Boolean(isAdmin || perms.can_manage_orders);
  const canProducts = Boolean(isAdmin || perms.can_manage_products);

  const [activeTab, setActiveTab] = useState<string>("refunds");
  const [pendingRefunds, setPendingRefunds] = useState<PendingRefundThread[]>([]);
  const [issuedRefunds, setIssuedRefunds] = useState<RefundRecord[]>([]);
  const [tickets, setTickets] = useState<TicketRecord[]>([]);
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [products, setProducts] = useState<Product[]>([]);

  const [reasonsByThread, setReasonsByThread] = useState<Record<string, string>>({});
  const [lastDecisionNote, setLastDecisionNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  // Triage state
  const [triageInput, setTriageInput] = useState("");
  const [triageLoading, setTriageLoading] = useState(false);
  const [triageResult, setTriageResult] = useState<TicketTriageResult | null>(null);

  const loadWorkspace = useCallback(async () => {
    if (!user || (user.role !== "staff" && user.role !== "admin")) return;
    setError(null);
    try {
      const tasks: Promise<void>[] = [];
      tasks.push(
        qbApi<{ refunds: RefundRecord[] }>("/refunds").then((r) => setIssuedRefunds(r.refunds))
      );
      if (canRefunds) {
        tasks.push(
          qbApi<{ pending: PendingRefundThread[] }>("/staff/pending-refunds").then((r) =>
            setPendingRefunds(r.pending)
          )
        );
      }
      if (canTickets) {
        tasks.push(
          qbApi<{ tickets: TicketRecord[] }>("/tickets").then((r) => setTickets(r.tickets))
        );
      }
      if (canOrders) {
        tasks.push(
          qbApi<{ orders: OrderRecord[] }>("/staff/orders").then((r) => setOrders(r.orders))
        );
      }
      if (canProducts) {
        tasks.push(
          qbApi<{ products: Product[] }>("/products").then((r) => setProducts(r.products))
        );
      }
      await Promise.all(tasks);
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }, [user, canRefunds, canTickets, canOrders, canProducts]);

  useEffect(() => {
    if (user && (user.role === "staff" || user.role === "admin")) {
      const timer = setTimeout(() => {
        if (!canRefunds && canTickets) setActiveTab("tickets");
        else if (!canRefunds && canOrders) setActiveTab("orders");
        void loadWorkspace();
      }, 0);
      return () => clearTimeout(timer);
    }
  }, [user, canRefunds, canTickets, canOrders, loadWorkspace]);

  if (authLoading) {
    return <div className="p-8 text-xs text-[#6B7280]">Verifying staff session...</div>;
  }

  if (!user || (user.role !== "staff" && user.role !== "admin")) {
    return (
      <div className="min-h-screen bg-[#F4F5F4] flex items-center justify-center p-4">
        <div className="qb-card p-6 max-w-md w-full text-center space-y-3">
          <Lock className="w-7 h-7 text-[#991B1B] mx-auto" />
          <h1 className="font-display font-bold text-base">Staff Workspace Restricted</h1>
          <p className="text-xs text-[#4B5563]">
            Sign in with a `staff` or `admin` employee account to access QuickBasket operations.
          </p>
          <div className="flex justify-center gap-2 pt-1">
            <Link href="/login" className="qb-btn-primary text-xs">
              Employee Sign In
            </Link>
            <Link href="/" className="qb-btn-secondary text-xs">
              Return to Storefront
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const tabs: OpsNavTab[] = [
    {
      id: "refunds",
      label: "Pending Refunds (HITL)",
      badge: pendingRefunds.length,
      disabled: !canRefunds,
    },
    {
      id: "tickets",
      label: "Tickets & AI Triage",
      badge: tickets.length,
      disabled: !canTickets,
    },
    {
      id: "orders",
      label: "Order Fulfillment",
      disabled: !canOrders,
    },
    {
      id: "stock",
      label: "Catalog Stock",
      disabled: !canProducts,
    },
  ];

  async function handleDecision(threadId: string, decision: "approve" | "reject") {
    const reason = (reasonsByThread[threadId] || "").trim();
    if (!reason) {
      setError("Please enter a staff verification reason before approving or rejecting.");
      return;
    }
    setBusyId(threadId);
    setError(null);
    setLastDecisionNote(null);
    try {
      const res = await qbApi<{ reply: string }>("/approve", {
        method: "POST",
        body: JSON.stringify({ thread_id: threadId, decision, reason }),
      });
      setLastDecisionNote(`Thread ${threadId} (${decision}): ${res.reply}`);
      await loadWorkspace();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  async function handleRunTriage(e: React.FormEvent) {
    e.preventDefault();
    if (!triageInput.trim()) return;
    setTriageLoading(true);
    setError(null);
    try {
      const res = await qbApi<TicketTriageResult>("/staff/triage", {
        method: "POST",
        body: JSON.stringify({ message: triageInput }),
      });
      setTriageResult(res);
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    } finally {
      setTriageLoading(false);
    }
  }

  async function handleOrderStatus(orderId: string, status: OrderRecord["status"]) {
    setBusyId(orderId);
    setError(null);
    try {
      await qbApi(`/staff/orders/${encodeURIComponent(orderId)}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await loadWorkspace();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  async function handleToggleStock(prod: Product) {
    setBusyId(prod.sku);
    setError(null);
    try {
      await qbApi(`/admin/products/${encodeURIComponent(prod.sku)}`, {
        method: "PATCH",
        body: JSON.stringify({ in_stock: !prod.in_stock }),
      });
      await loadWorkspace();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  async function handleResolveTicket(ticketId: string) {
    setBusyId(ticketId);
    setError(null);
    try {
      await qbApi(`/tickets/${encodeURIComponent(ticketId)}/resolve`, {
        method: "PATCH",
      });
      setLastDecisionNote(`Ticket ${ticketId} marked as solved.`);
      await loadWorkspace();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <OpsShell
      roleLabel="STAFF DESK"
      title="Support & Fulfillment Operations Desk"
      subtitle="Human-in-the-loop refund verification (G8), structured AI ticket triage (R19–R23), and Karachi order dispatch."
      tabs={tabs}
      activeTab={activeTab}
      onSelectTab={setActiveTab}
    >
      <div className="space-y-5">
        {/* Operational KPI Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="qb-card p-3.5 bg-white">
            <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Pending Refunds</p>
            <p className="font-display font-bold text-2xl tabular-nums text-[#92400E] mt-1">
              {pendingRefunds.length}
            </p>
          </div>
          <div className="qb-card p-3.5 bg-white">
            <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Open Tickets</p>
            <p className="font-display font-bold text-2xl tabular-nums text-[#111827] mt-1">
              {tickets.filter((t) => t.status !== "solved").length}
            </p>
          </div>
          <div className="qb-card p-3.5 bg-white">
            <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Active Orders</p>
            <p className="font-display font-bold text-2xl tabular-nums text-[#111827] mt-1">
              {orders.filter((o) => o.status !== "delivered" && o.status !== "cancelled").length}
            </p>
          </div>
          <div className="qb-card p-3.5 bg-white flex items-center justify-between">
            <div>
              <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Issued Refunds</p>
              <p className="font-display font-bold text-2xl tabular-nums text-[#166534] mt-1">
                {issuedRefunds.length}
              </p>
            </div>
            <button
              type="button"
              onClick={() => void loadWorkspace()}
              className="qb-btn-secondary text-xs py-1.5 px-2.5"
              title="Refresh Queue"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-md bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B]">
            {error}
          </div>
        )}

        {lastDecisionNote && (
          <div className="p-3 rounded-md bg-[#DCFCE7] border border-[#86EFAC] text-xs text-[#166534]">
            {lastDecisionNote}
          </div>
        )}

        {/* TAB 1: HITL REFUNDS */}
        {activeTab === "refunds" && canRefunds && (
          <div className="space-y-6">
            <section className="space-y-3">
              <h2 className="font-display font-semibold text-sm text-[#111827]">
                Waiting for Human Approval ({pendingRefunds.length})
              </h2>
              {pendingRefunds.length === 0 ? (
                <div className="qb-card p-6 text-xs text-[#6B7280]">
                  No pending refund interrupts right now. When a customer asks the AI Copilot for a refund, it pauses here before `issue_refund` runs.
                </div>
              ) : (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {pendingRefunds.map((item) => (
                    <div key={item.thread_id} className="qb-card p-4 space-y-3 border-l-4 border-l-[#D97706]">
                      <div className="flex items-center justify-between">
                        <span className="font-mono-id text-xs font-semibold">
                          Thread: {item.thread_id}
                        </span>
                        <span className="qb-badge bg-[#FEF3C7] text-[#92400E]">
                          HITL Hold · G8
                        </span>
                      </div>
                      <p className="text-xs text-[#4B5563]">
                        Customer session: <span className="font-medium">{item.customer_email}</span>
                      </p>
                      <div className="bg-[#FAF9F6] border border-[#E5E7EB] rounded p-2.5 space-y-1">
                        {item.requests.map((req, idx) => (
                          <div key={idx} className="text-xs font-mono-id flex flex-wrap gap-3">
                            <span>Order: <strong>{req.args.order_id}</strong></span>
                            <span>SKU: <strong>{req.args.sku}</strong></span>
                            <span>Reason: <strong>{req.args.reason}</strong></span>
                          </div>
                        ))}
                      </div>
                      <div>
                        <label className="block text-[11px] font-medium text-[#374151] mb-1">
                          Staff Decision Reason (logged to L6 & Admin Audit Log)
                        </label>
                        <input
                          type="text"
                          value={reasonsByThread[item.thread_id] || ""}
                          onChange={(e) =>
                            setReasonsByThread((prev) => ({
                              ...prev,
                              [item.thread_id]: e.target.value,
                            }))
                          }
                          placeholder="e.g. Verified damaged item within 7-day window"
                          className="qb-input text-xs"
                        />
                      </div>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          disabled={busyId === item.thread_id}
                          onClick={() => void handleDecision(item.thread_id, "approve")}
                          className="qb-btn-primary text-xs py-1.5 flex-1"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          Approve Refund
                        </button>
                        <button
                          type="button"
                          disabled={busyId === item.thread_id}
                          onClick={() => void handleDecision(item.thread_id, "reject")}
                          className="qb-btn-danger text-xs py-1.5 flex-1"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          Reject Refund
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="qb-card overflow-x-auto">
              <div className="px-4 py-3 border-b border-[#E5E7EB] bg-[#FAF9F6]">
                <h2 className="font-display font-semibold text-xs uppercase tracking-wider text-[#4B5563]">
                  Issued Refunds Ledger ({issuedRefunds.length})
                </h2>
              </div>
              {issuedRefunds.length === 0 ? (
                <div className="p-5 text-xs text-[#6B7280]">No refunds issued yet.</div>
              ) : (
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-left border-b border-[#E5E7EB] text-[#6B7280]">
                      <th className="p-3 font-medium">Refund ID</th>
                      <th className="p-3 font-medium">Order</th>
                      <th className="p-3 font-medium">SKU</th>
                      <th className="p-3 font-medium">Reason</th>
                      <th className="p-3 font-medium text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {issuedRefunds.map((rf) => (
                      <tr key={rf.refund_id}>
                        <td className="p-3 font-mono-id font-semibold text-[#166534]">{rf.refund_id}</td>
                        <td className="p-3 font-mono-id">{rf.order_id}</td>
                        <td className="p-3 font-mono-id">{rf.sku}</td>
                        <td className="p-3 capitalize">{rf.reason.replace(/_/g, " ")}</td>
                        <td className="p-3 text-right tabular-nums font-semibold">{formatRs(rf.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </div>
        )}

        {/* TAB 2: TICKETS & AI TRIAGE */}
        {activeTab === "tickets" && canTickets && (
          <div className="space-y-6">
            <section className="qb-card p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="font-display font-semibold text-sm">
                    Structured AI Ticket Triage (Bonus 1: R19–R23)
                  </h2>
                  <p className="text-xs text-[#4B5563]">
                    Classifies English, Urdu, and Roman Urdu messages and auto-escalates safety (`urgent`) and legal/social-media (`high`) risks.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {[
                  "Mera order QB 1017 abhi tak nahi aaya",
                  "The kettle in QB-1003 gave a shock and there was smoke!",
                  "I will post this on tiktok and call my wakeel about QB-1013",
                ].map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => setTriageInput(sample)}
                    className="text-[11px] px-2.5 py-1 rounded border border-[#D1D5DB] bg-[#FAF9F6] hover:bg-[#F3F4F6] cursor-pointer"
                  >
                    {sample}
                  </button>
                ))}
              </div>

              <form onSubmit={handleRunTriage} className="flex gap-2">
                <input
                  type="text"
                  dir="auto"
                  value={triageInput}
                  onChange={(e) => setTriageInput(e.target.value)}
                  placeholder="Paste customer WhatsApp or app message..."
                  className="qb-input flex-1"
                />
                <button type="submit" disabled={triageLoading} className="qb-btn-primary text-xs">
                  <Sparkles className="w-3.5 h-3.5" />
                  {triageLoading ? "Triaging..." : "Classify"}
                </button>
              </form>

              {triageResult && (
                <div className="p-3.5 rounded-md bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="qb-badge bg-[#DBEAFE] text-[#1E40AF]">
                      Category: {triageResult.category}
                    </span>
                    <span
                      className={`qb-badge uppercase font-semibold ${
                        triageResult.priority === "urgent"
                          ? "bg-[#FEE2E2] text-[#991B1B]"
                          : triageResult.priority === "high"
                          ? "bg-[#FEF3C7] text-[#92400E]"
                          : "bg-[#F3F4F6] text-[#374151]"
                      }`}
                    >
                      Priority: {triageResult.priority}
                    </span>
                    <span className="qb-badge bg-[#F3F4F6] text-[#374151]">
                      Language: {triageResult.language}
                    </span>
                    {triageResult.order_id && (
                      <span className="qb-badge bg-white border border-[#D1D5DB] font-mono-id">
                        {triageResult.order_id}
                      </span>
                    )}
                    {triageResult.needs_human && (
                      <span className="qb-badge bg-[#FEE2E2] text-[#991B1B] font-semibold">
                        <AlertTriangle className="w-3 h-3" />
                        Human Escalation Required
                      </span>
                    )}
                  </div>
                  <p className="text-[#111827] font-medium">{triageResult.summary}</p>
                </div>
              )}
            </section>

            <section className="qb-card overflow-x-auto">
              <div className="px-4 py-3 border-b border-[#E5E7EB] bg-[#FAF9F6]">
                <h2 className="font-display font-semibold text-xs uppercase tracking-wider text-[#4B5563]">
                  Support Tickets ({tickets.length})
                </h2>
              </div>
              {tickets.length === 0 ? (
                <div className="p-5 text-xs text-[#6B7280]">No tickets created yet.</div>
              ) : (
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-left border-b border-[#E5E7EB] text-[#6B7280]">
                      <th className="p-3 font-medium">Ticket ID</th>
                      <th className="p-3 font-medium">Priority</th>
                      <th className="p-3 font-medium">Category</th>
                      <th className="p-3 font-medium">Order</th>
                      <th className="p-3 font-medium">Created By</th>
                      <th className="p-3 font-medium">Summary</th>
                      <th className="p-3 font-medium">Status</th>
                      <th className="p-3 font-medium text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {tickets.map((t) => {
                      const isSolved = t.status === "solved";
                      return (
                        <tr key={t.ticket_id} className="hover:bg-[#FAF9F6]">
                          <td className="p-3 font-mono-id font-semibold">{t.ticket_id}</td>
                          <td className="p-3">
                            <span
                              className={`qb-badge capitalize ${
                                t.priority === "urgent"
                                  ? "bg-[#FEE2E2] text-[#991B1B]"
                                  : t.priority === "high"
                                  ? "bg-[#FEF3C7] text-[#92400E]"
                                  : "bg-[#DBEAFE] text-[#1E40AF]"
                              }`}
                            >
                              {t.priority}
                            </span>
                          </td>
                          <td className="p-3">{t.category}</td>
                          <td className="p-3 font-mono-id">{t.order_id || "—"}</td>
                          <td className="p-3 text-[#4B5563]">
                            {t.created_by_email || "copilot"}
                          </td>
                          <td className="p-3 text-[#111827]">{t.summary}</td>
                          <td className="p-3">
                            <span
                              className={`qb-badge capitalize ${
                                isSolved
                                  ? "bg-[#DCFCE7] text-[#166534]"
                                  : "bg-[#FEF3C7] text-[#92400E]"
                              }`}
                            >
                              {t.status || "open"}
                            </span>
                          </td>
                          <td className="p-3 text-right">
                            {isSolved ? (
                              <span className="text-[11px] text-[#6B7280]">
                                {t.resolved_by || "Resolved"}
                              </span>
                            ) : (
                              <button
                                type="button"
                                disabled={busyId === t.ticket_id}
                                onClick={() => void handleResolveTicket(t.ticket_id)}
                                className="qb-btn-secondary py-1 px-2.5 text-[11px]"
                              >
                                Mark Solved
                              </button>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </section>
          </div>
        )}

        {/* TAB 3: ORDERS */}
        {activeTab === "orders" && canOrders && (
          <section className="qb-card overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left border-b border-[#E5E7EB] bg-[#FAF9F6] text-[#6B7280]">
                  <th className="p-3 font-medium">Order ID</th>
                  <th className="p-3 font-medium">Customer & Masked Phone</th>
                  <th className="p-3 font-medium">Area & Masked Note</th>
                  <th className="p-3 font-medium text-right">Total</th>
                  <th className="p-3 font-medium">Dispatch Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {orders.map((o) => (
                  <tr key={o.order_id}>
                    <td className="p-3 font-mono-id font-semibold">{o.order_id}</td>
                    <td className="p-3">
                      <div className="font-medium text-[#111827]">{o.customer_name}</div>
                      <div className="font-mono-id text-[11px] text-[#6B7280]">{o.phone}</div>
                    </td>
                    <td className="p-3">
                      <div>{o.area}</div>
                      {o.note && <div className="text-[11px] text-[#6B7280] italic">{o.note}</div>}
                    </td>
                    <td className="p-3 text-right tabular-nums font-semibold">
                      {formatRs(o.total)}
                    </td>
                    <td className="p-3">
                      <select
                        disabled={busyId === o.order_id}
                        value={o.status}
                        onChange={(e) =>
                          void handleOrderStatus(
                            o.order_id,
                            e.target.value as OrderRecord["status"]
                          )
                        }
                        className="qb-input py-1 px-2 text-xs w-40"
                      >
                        <option value="placed">placed</option>
                        <option value="packed">packed</option>
                        <option value="out_for_delivery">out_for_delivery</option>
                        <option value="delivered">delivered</option>
                        <option value="cancelled">cancelled</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {/* TAB 4: STOCK */}
        {activeTab === "stock" && canProducts && (
          <section className="qb-card overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left border-b border-[#E5E7EB] bg-[#FAF9F6] text-[#6B7280]">
                  <th className="p-3 font-medium">SKU</th>
                  <th className="p-3 font-medium">Product</th>
                  <th className="p-3 font-medium">Category</th>
                  <th className="p-3 font-medium text-right">Price</th>
                  <th className="p-3 font-medium text-right">Availability</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {products.map((p) => (
                  <tr key={p.sku}>
                    <td className="p-3 font-mono-id">{p.sku}</td>
                    <td className="p-3 font-medium">{p.name}</td>
                    <td className="p-3 capitalize">{p.category}</td>
                    <td className="p-3 text-right tabular-nums">{formatRs(p.price)}</td>
                    <td className="p-3 text-right">
                      <button
                        type="button"
                        disabled={busyId === p.sku}
                        onClick={() => void handleToggleStock(p)}
                        className={`qb-badge cursor-pointer ${
                          p.in_stock
                            ? "bg-[#DCFCE7] text-[#166534]"
                            : "bg-[#FEE2E2] text-[#991B1B]"
                        }`}
                      >
                        {p.in_stock ? "In Stock (Click to disable)" : "Out of Stock (Click to restock)"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </div>
    </OpsShell>
  );
}
