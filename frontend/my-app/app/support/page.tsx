"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  MessageSquare,
  MessageSquarePlus,
  PanelLeftClose,
  PanelLeftOpen,
  Send,
  ShieldCheck,
  ShoppingBag,
  Trash2,
  Wrench,
} from "lucide-react";
import { CustomerShell } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import { ApiClientError, type PendingRefundAction, qbApi } from "@/lib/api";

interface CreatedOrderInfo {
  order_id: string;
  total: number;
  area?: string;
  status?: string;
}

interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  text: string;
  toolsUsed?: string[];
  sources?: string[];
  createdOrder?: CreatedOrderInfo | null;
  status?: "completed" | "pending_approval";
  pendingRefunds?: PendingRefundAction[];
}

interface ChatSession {
  threadId: string;
  title: string;
  updatedAt: string;
  turns: ChatTurn[];
}

interface ChatApiResponse {
  thread_id: string;
  status: "completed" | "pending_approval";
  reply: string;
  pending_refunds: PendingRefundAction[];
  tools_used: string[];
  sources?: string[];
  created_order?: CreatedOrderInfo | null;
}

function makeThreadId(): string {
  return `web-${Math.random().toString(36).slice(2, 10)}`;
}

function formatShortTime(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

function deriveTitle(turns: ChatTurn[]): string {
  const firstUser = turns.find((t) => t.role === "user" && t.text.trim());
  if (!firstUser) return "New chat";
  const clean = firstUser.text.trim();
  return clean.length > 36 ? `${clean.slice(0, 36)}…` : clean;
}

function SupportCopilotInner() {
  const searchParams = useSearchParams();
  const initialPrompt = searchParams.get("prompt") || "";
  const { user, loading: authLoading } = useAuth();

  const sessionsKey = user
    ? `qb_support_sessions_${user.user_id}`
    : "qb_support_sessions_guest";
  const activeKey = `${sessionsKey}_active`;
  const legacyKey = user
    ? `qb_support_chat_${user.user_id}`
    : "qb_support_chat_guest";

  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [threadId, setThreadId] = useState<string>("web-init");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [input, setInput] = useState<string>(() => initialPrompt);
  const [hydratedKey, setHydratedKey] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState<boolean>(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (authLoading) return;
    const timer = setTimeout(() => {
      try {
        const rawList = window.localStorage.getItem(sessionsKey);
        let loaded: ChatSession[] = [];
        if (rawList) {
          const parsed = JSON.parse(rawList);
          if (Array.isArray(parsed)) loaded = parsed;
        } else {
          const rawLegacy = window.localStorage.getItem(legacyKey);
          if (rawLegacy) {
            const parsedLegacy = JSON.parse(rawLegacy) as {
              threadId?: string;
              turns?: ChatTurn[];
            };
            if (parsedLegacy.turns && parsedLegacy.turns.length > 0) {
              loaded = [
                {
                  threadId: parsedLegacy.threadId || makeThreadId(),
                  title: deriveTitle(parsedLegacy.turns),
                  updatedAt: new Date().toISOString(),
                  turns: parsedLegacy.turns,
                },
              ];
            }
          }
        }

        const savedActive = window.localStorage.getItem(activeKey);
        setSessions(loaded);

        if (savedActive) {
          const matched = loaded.find((s) => s.threadId === savedActive);
          if (matched) {
            setThreadId(matched.threadId);
            setTurns(matched.turns);
          } else {
            setThreadId(savedActive);
            setTurns([]);
          }
        } else if (loaded.length > 0) {
          setThreadId(loaded[0].threadId);
          setTurns(loaded[0].turns);
          window.localStorage.setItem(activeKey, loaded[0].threadId);
        } else {
          const fresh = makeThreadId();
          setThreadId(fresh);
          setTurns([]);
          window.localStorage.setItem(activeKey, fresh);
        }
      } catch {
        const fresh = makeThreadId();
        setSessions([]);
        setThreadId(fresh);
        setTurns([]);
      }
      setHydratedKey(sessionsKey);
    }, 0);
    return () => clearTimeout(timer);
  }, [authLoading, sessionsKey, activeKey, legacyKey]);

  useEffect(() => {
    if (hydratedKey !== sessionsKey) return;
    try {
      window.localStorage.setItem(
        sessionsKey,
        JSON.stringify(sessions.slice(0, 25)),
      );
      if (threadId && threadId !== "web-init") {
        window.localStorage.setItem(activeKey, threadId);
      }
    } catch {
      // Ignore storage quota errors
    }
  }, [hydratedKey, sessionsKey, activeKey, sessions, threadId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, sending]);

  function syncSession(nextThreadId: string, nextTurns: ChatTurn[]) {
    if (nextTurns.length === 0) return;
    const updated: ChatSession = {
      threadId: nextThreadId,
      title: deriveTitle(nextTurns),
      updatedAt: new Date().toISOString(),
      turns: nextTurns.slice(-50),
    };
    setSessions((prev) =>
      [updated, ...prev.filter((s) => s.threadId !== nextThreadId)].slice(0, 25),
    );
  }

  function handleNewChat() {
    const nextThread = makeThreadId();
    setThreadId(nextThread);
    setTurns([]);
    setError(null);
    setInput("");
    try {
      window.localStorage.setItem(activeKey, nextThread);
    } catch {
      // Ignore storage errors
    }
  }

  function handleSelectSession(session: ChatSession) {
    setThreadId(session.threadId);
    setTurns(session.turns);
    setError(null);
    try {
      window.localStorage.setItem(activeKey, session.threadId);
    } catch {
      // Ignore storage errors
    }
  }

  function handleDeleteSession(targetId: string, e: React.MouseEvent) {
    e.stopPropagation();
    const remaining = sessions.filter((s) => s.threadId !== targetId);
    setSessions(remaining);
    if (targetId === threadId) {
      if (remaining.length > 0) {
        setThreadId(remaining[0].threadId);
        setTurns(remaining[0].turns);
        try {
          window.localStorage.setItem(activeKey, remaining[0].threadId);
        } catch {
          // Ignore
        }
      } else {
        handleNewChat();
      }
    }
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (sending || !input.trim()) return;
    const activeTid = threadId === "web-init" ? makeThreadId() : threadId;
    if (activeTid !== threadId) setThreadId(activeTid);

    const messageText = input;
    setSending(true);
    setError(null);

    const userTurn: ChatTurn = {
      id: `u-${Date.now()}`,
      role: "user",
      text: messageText,
    };
    const withUser = [...turns, userTurn];
    setTurns(withUser);
    syncSession(activeTid, withUser);
    setInput("");

    try {
      const historyPayload = turns.slice(-20).map((t) => ({
        role: t.role,
        content: t.text,
      }));
      const res = await qbApi<ChatApiResponse>("/chat", {
        method: "POST",
        body: JSON.stringify({
          thread_id: activeTid,
          message: messageText,
          history: historyPayload,
        }),
      });
      const aiTurn: ChatTurn = {
        id: `a-${Date.now()}`,
        role: "assistant",
        text: res.reply,
        toolsUsed: res.tools_used,
        sources: res.sources,
        createdOrder: res.created_order ?? null,
        status: res.status,
        pendingRefunds: res.pending_refunds,
      };
      const withAi = [...withUser, aiTurn];
      setTurns(withAi);
      syncSession(activeTid, withAi);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Could not reach QuickBasket Support Copilot.");
      }
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="max-w-6xl mx-auto">
      <style jsx>{`
        @keyframes qbFadeSlideUp {
          from {
            opacity: 0;
            transform: translateY(8px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        .qb-msg-enter {
          animation: qbFadeSlideUp 0.22s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }
      `}</style>

      <div className="grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-4 items-start">
        {/* Conversations Sidebar */}
        <aside
          className={`qb-card bg-white overflow-hidden transition-all duration-300 ${
            sidebarOpen ? "block" : "hidden lg:block"
          }`}
        >
          <div className="p-3.5 border-b border-[#E5E7EB] flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#111827]">
              <MessageSquare className="w-4 h-4 text-[#14532D]" />
              <span>Chats</span>
              {sessions.length > 0 && (
                <span className="text-[11px] font-normal text-[#6B7280] bg-[#F3F4F6] px-1.5 py-0.5 rounded-full">
                  {sessions.length}
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={handleNewChat}
              className="inline-flex items-center gap-1 text-xs font-medium text-[#14532D] hover:text-[#166534] transition-colors cursor-pointer"
              title="Start a new chat"
            >
              <MessageSquarePlus className="w-4 h-4" />
              New
            </button>
          </div>

          <div className="max-h-[490px] overflow-y-auto p-2 space-y-1">
            {sessions.length === 0 ? (
              <p className="text-xs text-[#6B7280] px-2.5 py-6 text-center">
                No conversations yet. Start chatting to save one automatically.
              </p>
            ) : (
              sessions.map((s) => {
                const active = s.threadId === threadId;
                return (
                  <div
                    key={s.threadId}
                    onClick={() => handleSelectSession(s)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") handleSelectSession(s);
                    }}
                    className={`group flex items-start justify-between gap-2 p-2.5 rounded-lg cursor-pointer transition-all duration-150 ${
                      active
                        ? "bg-[#ECFDF5] border border-[#A7F3D0]"
                        : "hover:bg-[#F9FAFB] border border-transparent"
                    }`}
                  >
                    <div className="min-w-0 flex-1">
                      <p
                        className={`text-xs font-medium truncate ${
                          active ? "text-[#065F46]" : "text-[#111827]"
                        }`}
                      >
                        {s.title}
                      </p>
                      <p className="text-[10px] text-[#6B7280] mt-0.5 flex items-center gap-1.5">
                        <span>{s.turns.length} msgs</span>
                        <span>·</span>
                        <span>{formatShortTime(s.updatedAt)}</span>
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteSession(s.threadId, e)}
                      className="opacity-0 group-hover:opacity-100 text-[#9CA3AF] hover:text-[#DC2626] p-1 rounded transition-all cursor-pointer"
                      title="Delete chat"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </aside>

        {/* Main Chat Panel */}
        <div className="space-y-4">
          <div className="qb-card p-4 bg-white flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <button
                type="button"
                onClick={() => setSidebarOpen((v) => !v)}
                className="lg:hidden qb-btn-secondary p-1.5"
                title="Toggle chats"
              >
                {sidebarOpen ? (
                  <PanelLeftClose className="w-4 h-4" />
                ) : (
                  <PanelLeftOpen className="w-4 h-4" />
                )}
              </button>
              <div>
                <h1 className="font-display font-bold text-lg text-[#111827]">
                  QuickBasket AI Support Copilot
                </h1>
                <p className="text-xs text-[#4B5563]">
                  English, Urdu & Roman Urdu · Help Center RAG · Shop, add to cart & place orders directly.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Link href="/customer" className="qb-btn-secondary text-xs py-1.5">
                Phase 2 Customer Login →
              </Link>
              <button
                type="button"
                onClick={handleNewChat}
                className="qb-btn-secondary text-xs py-1.5 transition-transform active:scale-95"
              >
                <MessageSquarePlus className="w-3.5 h-3.5" />
                New Chat
              </button>
            </div>
          </div>

          <div className="qb-card bg-white min-h-[450px] max-h-[580px] flex flex-col">
            <div className="flex-1 overflow-y-auto p-5 space-y-4 scroll-smooth">
              {turns.length === 0 ? (
                <div className="py-10 text-center space-y-4 qb-msg-enter">
                  <p className="text-sm font-medium text-[#111827]">
                    How can QuickBasket help you today?
                  </p>
                  <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                    {[
                      "Order LED bulbs to Clifton",
                      "How much is the delivery fee?",
                      "Add 2 bananas to my cart",
                      "Show my cart",
                      "Where is my order QB-1005?",
                      "Mera order QB 1017 abhi tak nahi aaya",
                    ].map((sample) => (
                      <button
                        key={sample}
                        type="button"
                        onClick={() => setInput(sample)}
                        className="text-xs px-3 py-1.5 rounded-full border border-[#D1D5DB] bg-[#FAF9F6] hover:bg-[#ECFDF5] hover:border-[#14532D] hover:text-[#14532D] text-[#374151] cursor-pointer transition-all duration-150 active:scale-95"
                      >
                        {sample}
                      </button>
                    ))}
                  </div>
                  <p className="text-[11px] text-[#6B7280] inline-flex items-center gap-1">
                    <ShieldCheck className="w-3.5 h-3.5 text-[#14532D]" />
                    Personal data masked (`G7`) · Rate-limited (`G15`/`G16`) · Secure order scoping.
                  </p>
                </div>
              ) : (
                turns.map((turn) => (
                  <div
                    key={turn.id}
                    className={`flex qb-msg-enter ${
                      turn.role === "user" ? "justify-end" : "justify-start"
                    }`}
                  >
                    <div
                      dir="auto"
                      className={`max-w-[84%] rounded-xl px-4 py-3 text-sm space-y-2 transition-all duration-200 ${
                        turn.role === "user"
                          ? "bg-[#14532D] text-white shadow-xs"
                          : "bg-[#FAF9F6] border border-[#E5E7EB] text-[#111827]"
                      }`}
                    >
                      {turn.toolsUsed && turn.toolsUsed.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 pb-1">
                          {turn.toolsUsed.map((tool, i) => (
                            <span
                              key={`${tool}-${i}`}
                              className="inline-flex items-center gap-1 text-[11px] font-mono-id px-2 py-0.5 rounded bg-white border border-[#E5E7EB] text-[#4B5563]"
                            >
                              {tool === "add_to_cart" || tool === "place_order" || tool === "view_cart" ? (
                                <ShoppingBag className="w-3 h-3 text-[#14532D]" />
                              ) : (
                                <Wrench className="w-3 h-3 text-[#14532D]" />
                              )}
                              {tool}
                            </span>
                          ))}
                        </div>
                      )}

                      <p className="whitespace-pre-wrap leading-relaxed">{turn.text}</p>

                      {turn.createdOrder && (
                        <div className="mt-2 p-3 rounded-lg bg-[#ECFDF5] border border-[#6EE7B7] text-xs text-[#065F46] flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2 font-semibold">
                            <CheckCircle2 className="w-4 h-4 text-[#059669]" />
                            <span>
                              Order {turn.createdOrder.order_id} placed · Rs{" "}
                              {turn.createdOrder.total.toLocaleString()}
                            </span>
                          </div>
                          <Link
                            href="/orders"
                            className="underline font-semibold hover:text-[#047857]"
                          >
                            View My Orders →
                          </Link>
                        </div>
                      )}

                      {turn.sources && turn.sources.length > 0 && (
                        <div className="mt-2 pt-2 border-t border-[#E5E7EB] flex flex-wrap gap-1.5">
                          {turn.sources.map((src, idx) => (
                            <span
                              key={`${src}-${idx}`}
                              className="inline-flex items-center text-[11px] px-2 py-0.5 rounded bg-[#ECFDF5] border border-[#A7F3D0] text-[#065F46]"
                            >
                              From: {src}
                            </span>
                          ))}
                        </div>
                      )}

                      {turn.status === "pending_approval" && (
                        <div className="mt-2 p-3 rounded-md bg-[#FEF3C7] border border-[#F59E0B] text-xs text-[#92400E] space-y-1">
                          <div className="flex items-center gap-1.5 font-semibold">
                            <Clock className="w-3.5 h-3.5" />
                            Waiting for Staff Refund Approval (Guardrail G8)
                          </div>
                          <p>
                            A QuickBasket support staff member must approve or reject this refund in the Staff Desk (`/staff`) before any money moves.
                          </p>
                          {turn.pendingRefunds?.map((pr, idx) => (
                            <p key={idx} className="font-mono-id text-[11px]">
                              Order: {pr.args.order_id} · SKU: {pr.args.sku} · Reason: {pr.args.reason}
                            </p>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}

              {sending && (
                <div className="flex items-center gap-2 text-xs text-[#6B7280] qb-msg-enter">
                  <span className="inline-flex gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#14532D] animate-bounce [animation-delay:-0.3s]" />
                    <span className="w-1.5 h-1.5 rounded-full bg-[#14532D] animate-bounce [animation-delay:-0.15s]" />
                    <span className="w-1.5 h-1.5 rounded-full bg-[#14532D] animate-bounce" />
                  </span>
                  <span>QuickBasket Copilot is thinking...</span>
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            {error && (
              <div className="mx-5 mb-3 p-2.5 rounded bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B] flex items-center gap-2 qb-msg-enter">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSend} className="p-4 border-t border-[#E5E7EB] flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                maxLength={1000}
                placeholder="Ask about delivery, order LED bulbs or groceries, or check your orders..."
                className="flex-1 rounded-md border border-[#D1D5DB] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#14532D] transition-shadow"
              />
              <button
                type="submit"
                disabled={sending || !input.trim()}
                className="qb-btn-primary transition-transform active:scale-95"
              >
                <Send className="w-4 h-4" />
                Send
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function SupportPage() {
  return (
    <CustomerShell>
      <Suspense fallback={<div className="max-w-6xl mx-auto p-6 text-sm text-[#6B7280]">Loading QuickBasket Copilot...</div>}>
        <SupportCopilotInner />
      </Suspense>
    </CustomerShell>
  );
}
