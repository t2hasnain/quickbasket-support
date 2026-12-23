"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Headphones,
  LogOut,
  RotateCcw,
  Send,
  ShieldCheck,
  Ticket,
  UserCheck,
  X,
} from "lucide-react";
import { CustomerShell } from "@/components/Shells";

interface P2Session {
  token: string;
  customer_id: string;
  name: string;
}

interface P2Ticket {
  ticket_id: string;
  status: string;
  summary: string;
  order_id: string | null;
  staff_reply: string;
}

interface P2Turn {
  id: string;
  role: "user" | "assistant";
  text: string;
  sources?: string[];
  ticket?: { ticket_id: string; status: string } | null;
}

function makeChatId(): string {
  return `p2-${Math.random().toString(36).slice(2, 10)}`;
}

export default function Phase2CustomerPage() {
  const [session, setSession] = useState<P2Session | null>(null);
  const [customerId, setCustomerId] = useState("C-101");
  const [last4, setLast4] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [chatId, setChatId] = useState<string>("p2-chat");
  const [turns, setTurns] = useState<P2Turn[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);

  const [ticketsOpen, setTicketsOpen] = useState(false);
  const [tickets, setTickets] = useState<P2Ticket[]>([]);
  const [loadingTickets, setLoadingTickets] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      setChatId(makeChatId());
      try {
        const raw = window.localStorage.getItem("qb_p2_session");
        if (raw) {
          const parsed = JSON.parse(raw) as P2Session;
          if (parsed?.token && parsed?.customer_id) setSession(parsed);
        }
      } catch {
        // Ignore invalid localStorage
      }
    }, 0);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, sending]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoggingIn(true);
    setLoginError(null);
    try {
      const res = await fetch("/api/p2/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ customer_id: customerId.trim(), last4: last4.trim() }),
      });
      const data = await res.json();
      if (!res.ok) {
        setLoginError(data.detail || "Login failed.");
        return;
      }
      const nextSession: P2Session = {
        token: data.token,
        customer_id: data.customer_id,
        name: data.name || data.customer_id,
      };
      setSession(nextSession);
      window.localStorage.setItem("qb_p2_session", JSON.stringify(nextSession));
      setLast4("");
    } catch {
      setLoginError("Could not reach Phase 2 Customer API.");
    } finally {
      setLoggingIn(false);
    }
  }

  async function handleLogout() {
    if (session) {
      try {
        await fetch("/api/p2/logout", {
          method: "POST",
          headers: { Authorization: `Bearer ${session.token}` },
        });
      } catch {
        // Ignore network errors on logout
      }
    }
    window.localStorage.removeItem("qb_p2_session");
    setSession(null);
    setTurns([]);
    setTickets([]);
    setTicketsOpen(false);
    setChatId(makeChatId());
  }

  async function loadMyTickets() {
    if (!session) return;
    setTicketsOpen(true);
    setLoadingTickets(true);
    try {
      const res = await fetch("/api/p2/tickets", {
        headers: { Authorization: `Bearer ${session.token}` },
      });
      const data = await res.json();
      if (res.status === 401) {
        await handleLogout();
        return;
      }
      setTickets(Array.isArray(data.tickets) ? data.tickets : []);
    } finally {
      setLoadingTickets(false);
    }
  }

  async function sendMessage(text: string) {
    if (!session || !text.trim() || sending) return;
    setSending(true);
    setChatError(null);
    const userTurn: P2Turn = { id: `u-${Date.now()}`, role: "user", text };
    setTurns((prev) => [...prev, userTurn]);
    setInput("");

    try {
      const res = await fetch("/api/p2/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.token}`,
        },
        body: JSON.stringify({ chat_id: chatId, message: text }),
      });
      const data = await res.json();
      if (res.status === 401) {
        await handleLogout();
        return;
      }
      if (!res.ok) {
        setChatError(data.detail || "Chat request failed.");
        return;
      }
      const aiTurn: P2Turn = {
        id: `a-${Date.now()}`,
        role: "assistant",
        text: data.reply,
        sources: Array.isArray(data.sources) ? data.sources : [],
        ticket: data.ticket || null,
      };
      setTurns((prev) => [...prev, aiTurn]);
    } catch {
      setChatError("Could not reach Phase 2 Customer API.");
    } finally {
      setSending(false);
    }
  }

  return (
    <CustomerShell>
      <div className="max-w-4xl mx-auto space-y-4">
        {!session ? (
          <div className="qb-card bg-white p-6 max-w-md mx-auto space-y-4">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-lg bg-[#ECFDF5] flex items-center justify-center text-[#14532D]">
                <UserCheck className="w-5 h-5" />
              </div>
              <div>
                <h1 className="font-display font-bold text-lg text-[#111827]">
                  Phase 2 Customer Care Login
                </h1>
                <p className="text-xs text-[#6B7280]">
                  Sign in with your Customer ID and last 4 digits of your phone number.
                </p>
              </div>
            </div>

            {loginError && (
              <div className="p-2.5 rounded bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B] flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{loginError}</span>
              </div>
            )}

            <form onSubmit={handleLogin} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-[#374151] mb-1">
                  Customer ID
                </label>
                <input
                  type="text"
                  required
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  placeholder="C-101"
                  className="w-full rounded-md border border-[#D1D5DB] px-3 py-2 text-sm font-mono-id focus:outline-none focus:ring-2 focus:ring-[#14532D]"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[#374151] mb-1">
                  Last 4 Phone Digits
                </label>
                <input
                  type="password"
                  required
                  maxLength={4}
                  value={last4}
                  onChange={(e) => setLast4(e.target.value)}
                  placeholder="4567"
                  className="w-full rounded-md border border-[#D1D5DB] px-3 py-2 text-sm font-mono-id focus:outline-none focus:ring-2 focus:ring-[#14532D]"
                />
              </div>
              <button
                type="submit"
                disabled={loggingIn}
                className="qb-btn-primary w-full justify-center"
              >
                {loggingIn ? "Signing in..." : "Sign in to Customer Care"}
              </button>
            </form>

            <p className="text-[11px] text-[#6B7280] flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-[#14532D]" />
              Demo: C-101 / 4567 · C-103 / 6789 · C-105 / 9011
            </p>
          </div>
        ) : (
          <>
            <div className="qb-card bg-white p-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h1 className="font-display font-bold text-lg text-[#111827]">
                  QuickBasket Customer Care · {session.name} ({session.customer_id})
                </h1>
                <p className="text-xs text-[#4B5563]">
                  Help Center RAG · Scoped Orders · Auto-refunds up to Rs 1,000 · Chat ID:{" "}
                  <span className="font-mono-id">{chatId}</span>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={loadMyTickets}
                  className="qb-btn-secondary text-xs py-1.5"
                >
                  <Ticket className="w-3.5 h-3.5" />
                  My Tickets
                </button>
                <button
                  type="button"
                  onClick={() => void sendMessage("I would like to talk to a person")}
                  className="qb-btn-secondary text-xs py-1.5"
                >
                  <Headphones className="w-3.5 h-3.5" />
                  Talk to a person
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setChatId(makeChatId());
                    setTurns([]);
                    setChatError(null);
                  }}
                  className="qb-btn-secondary text-xs py-1.5"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  New Chat
                </button>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="qb-btn-secondary text-xs py-1.5 text-[#991B1B]"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  Log out
                </button>
              </div>
            </div>

            {ticketsOpen && (
              <div className="qb-card bg-white p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-[#111827] flex items-center gap-1.5">
                    <Ticket className="w-4 h-4 text-[#14532D]" />
                    My Support Tickets
                  </h2>
                  <button
                    type="button"
                    onClick={() => setTicketsOpen(false)}
                    className="text-[#6B7280] hover:text-[#111827] cursor-pointer"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
                {loadingTickets ? (
                  <p className="text-xs text-[#6B7280]">Loading tickets...</p>
                ) : tickets.length === 0 ? (
                  <p className="text-xs text-[#6B7280]">You have no support tickets yet.</p>
                ) : (
                  <div className="space-y-2">
                    {tickets.map((t) => (
                      <div
                        key={t.ticket_id}
                        className="p-3 rounded-lg border border-[#E5E7EB] bg-[#FAF9F6] text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-mono-id font-semibold text-[#14532D]">
                            {t.ticket_id} {t.order_id ? `· ${t.order_id}` : ""}
                          </span>
                          <span className="px-2 py-0.5 rounded-full bg-[#ECFDF5] text-[#065F46] font-medium">
                            {t.status}
                          </span>
                        </div>
                        <p className="text-[#111827]">{t.summary}</p>
                        {t.staff_reply && (
                          <p className="text-[#065F46] font-medium">
                            Staff reply: {t.staff_reply}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="qb-card bg-white min-h-[420px] max-h-[540px] flex flex-col">
              <div className="flex-1 overflow-y-auto p-5 space-y-4">
                {turns.length === 0 ? (
                  <div className="py-10 text-center space-y-3">
                    <p className="text-sm font-medium text-[#111827]">
                      Ask about delivery fees, your orders, or request a refund.
                    </p>
                    <div className="flex flex-wrap justify-center gap-2">
                      {[
                        "How much is the delivery fee?",
                        "Show my orders",
                        "What are the refund time limits?",
                      ].map((q) => (
                        <button
                          key={q}
                          type="button"
                          onClick={() => setInput(q)}
                          className="text-xs px-3 py-1.5 rounded-full border border-[#D1D5DB] bg-[#FAF9F6] hover:bg-[#ECFDF5] text-[#374151] cursor-pointer"
                        >
                          {q}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  turns.map((t) => (
                    <div
                      key={t.id}
                      className={`flex ${t.role === "user" ? "justify-end" : "justify-start"}`}
                    >
                      <div
                        className={`max-w-[82%] rounded-xl px-4 py-3 text-sm space-y-2 ${
                          t.role === "user"
                            ? "bg-[#14532D] text-white"
                            : "bg-[#FAF9F6] border border-[#E5E7EB] text-[#111827]"
                        }`}
                      >
                        <p className="whitespace-pre-wrap leading-relaxed">{t.text}</p>
                        {t.sources && t.sources.length > 0 && (
                          <div className="pt-2 border-t border-[#E5E7EB] flex flex-wrap gap-1.5">
                            {t.sources.map((src, i) => (
                              <span
                                key={`${src}-${i}`}
                                className="text-[11px] px-2 py-0.5 rounded bg-[#ECFDF5] border border-[#A7F3D0] text-[#065F46]"
                              >
                                From: {src}
                              </span>
                            ))}
                          </div>
                        )}
                        {t.ticket && (
                          <div className="pt-2 border-t border-[#E5E7EB] flex items-center gap-2 text-xs text-[#065F46] font-medium">
                            <CheckCircle2 className="w-4 h-4" />
                            <span>
                              Ticket {t.ticket.ticket_id} · Status: {t.ticket.status}
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                  ))
                )}
                {sending && (
                  <p className="text-xs text-[#6B7280] animate-pulse">
                    Checking QuickBasket records...
                  </p>
                )}
                <div ref={bottomRef} />
              </div>

              {chatError && (
                <div className="mx-5 mb-3 p-2.5 rounded bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B] flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{chatError}</span>
                </div>
              )}

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void sendMessage(input);
                }}
                className="p-4 border-t border-[#E5E7EB] flex gap-2"
              >
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  maxLength={1000}
                  placeholder="Ask about delivery, your orders, or refunds..."
                  className="flex-1 rounded-md border border-[#D1D5DB] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#14532D]"
                />
                <button
                  type="submit"
                  disabled={sending || !input.trim()}
                  className="qb-btn-primary"
                >
                  <Send className="w-4 h-4" />
                  Send
                </button>
              </form>
            </div>
          </>
        )}
      </div>
    </CustomerShell>
  );
}
