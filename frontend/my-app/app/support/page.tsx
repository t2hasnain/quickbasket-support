"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertCircle, Clock, RotateCcw, Send, ShieldCheck, Wrench } from "lucide-react";
import { CustomerShell } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import { ApiClientError, type PendingRefundAction, qbApi } from "@/lib/api";

interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  text: string;
  toolsUsed?: string[];
  sources?: string[];
  status?: "completed" | "pending_approval";
  pendingRefunds?: PendingRefundAction[];
}

interface ChatApiResponse {
  thread_id: string;
  status: "completed" | "pending_approval";
  reply: string;
  pending_refunds: PendingRefundAction[];
  tools_used: string[];
  sources?: string[];
}

function makeThreadId(): string {
  return `web-${Math.random().toString(36).slice(2, 10)}`;
}

function SupportCopilotInner() {
  const searchParams = useSearchParams();
  const initialPrompt = searchParams.get("prompt") || "";
  const { user, loading: authLoading } = useAuth();
  const storageKey = user ? `qb_support_chat_${user.user_id}` : "qb_support_chat_guest";

  const [threadId, setThreadId] = useState<string>(() => makeThreadId());
  const [input, setInput] = useState<string>(() => initialPrompt);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [hydratedKey, setHydratedKey] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (authLoading) return;
    const timer = setTimeout(() => {
      try {
        const raw = window.localStorage.getItem(storageKey);
        if (raw) {
          const parsed = JSON.parse(raw) as { threadId?: string; turns?: ChatTurn[] };
          setThreadId(parsed.threadId || makeThreadId());
          setTurns(Array.isArray(parsed.turns) ? parsed.turns : []);
        } else {
          setThreadId(makeThreadId());
          setTurns([]);
        }
      } catch {
        setThreadId(makeThreadId());
        setTurns([]);
      }
      setHydratedKey(storageKey);
    }, 0);
    return () => clearTimeout(timer);
  }, [authLoading, storageKey]);

  useEffect(() => {
    if (hydratedKey !== storageKey) return;
    try {
      window.localStorage.setItem(
        storageKey,
        JSON.stringify({ threadId, turns: turns.slice(-50) }),
      );
    } catch {
      // Ignore storage quota errors
    }
  }, [hydratedKey, storageKey, threadId, turns]);

  function handleNewChat() {
    const nextThread = makeThreadId();
    setThreadId(nextThread);
    setTurns([]);
    setError(null);
    setInput("");
    try {
      window.localStorage.setItem(
        storageKey,
        JSON.stringify({ threadId: nextThread, turns: [] }),
      );
    } catch {
      // Ignore storage quota errors
    }
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (sending) return;
    const messageText = input;
    setSending(true);
    setError(null);

    const userTurn: ChatTurn = {
      id: `u-${Date.now()}`,
      role: "user",
      text: messageText,
    };
    setTurns((prev) => [...prev, userTurn]);
    setInput("");

    try {
      const historyPayload = turns.slice(-20).map((t) => ({
        role: t.role,
        content: t.text,
      }));
      const res = await qbApi<ChatApiResponse>("/chat", {
        method: "POST",
        body: JSON.stringify({
          thread_id: threadId,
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
        status: res.status,
        pendingRefunds: res.pending_refunds,
      };
      setTurns((prev) => [...prev, aiTurn]);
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
    <div className="max-w-4xl mx-auto space-y-4">
      <div className="qb-card p-4 bg-white flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display font-bold text-lg text-[#111827]">
            QuickBasket AI Support Copilot
          </h1>
          <p className="text-xs text-[#4B5563]">
            English, Urdu & Roman Urdu · Looks up live orders & products · Human staff approve every refund (`G8`).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="font-mono-id text-xs text-[#6B7280] bg-[#F3F4F6] px-2.5 py-1 rounded">
            Thread: {threadId}
          </span>
          <button type="button" onClick={handleNewChat} className="qb-btn-secondary text-xs py-1.5">
            <RotateCcw className="w-3.5 h-3.5" />
            New Chat
          </button>
        </div>
      </div>

      {/* Chat Transcript */}
      <div className="qb-card bg-white min-h-[430px] max-h-[560px] flex flex-col">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {turns.length === 0 ? (
            <div className="py-10 text-center space-y-4">
              <p className="text-sm font-medium text-[#111827]">
                How can QuickBasket help you today?
              </p>
              <div className="flex flex-wrap justify-center gap-2 max-w-xl mx-auto">
                {[
                  "Where is my order QB-1005?",
                  "Do you have basmati rice or LED bulbs?",
                  "Mera order QB 1017 abhi tak nahi aaya",
                  "The kettle E-401 in QB-1003 is damaged, please refund it",
                ].map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => setInput(sample)}
                    className="text-xs px-3 py-1.5 rounded-md border border-[#D1D5DB] bg-[#FAF9F6] hover:bg-[#F3F4F6] text-[#374151] cursor-pointer"
                  >
                    {sample}
                  </button>
                ))}
              </div>
              <p className="text-[11px] text-[#6B7280] inline-flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5 text-[#14532D]" />
                Phones, CNICs, emails & card numbers are automatically masked before reaching the AI (`G7`).
              </p>
            </div>
          ) : (
            turns.map((turn) => (
              <div
                key={turn.id}
                className={`flex ${turn.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  dir="auto"
                  className={`max-w-[82%] rounded-lg px-4 py-3 text-sm space-y-2 ${
                    turn.role === "user"
                      ? "bg-[#14532D] text-white"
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
                          <Wrench className="w-3 h-3 text-[#14532D]" />
                          {tool}
                        </span>
                      ))}
                    </div>
                  )}

                  <p className="whitespace-pre-wrap leading-relaxed">{turn.text}</p>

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
            <div className="text-xs text-[#6B7280] animate-pulse">
              QuickBasket Copilot is checking store records...
            </div>
          )}
        </div>

        {error && (
          <div className="mx-5 mb-3 p-2.5 rounded bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B] flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSend} className="p-4 border-t border-[#E5E7EB] flex gap-2">
          <input
            type="text"
            dir="auto"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask in English, Urdu, or Roman Urdu (max 1,000 characters)..."
            className="qb-input flex-1"
          />
          <button type="submit" disabled={sending} className="qb-btn-primary px-4">
            <Send className="w-4 h-4" />
            Send
          </button>
        </form>
      </div>
    </div>
  );
}

export default function SupportCopilotPage() {
  return (
    <CustomerShell>
      <Suspense fallback={<div className="text-xs text-[#6B7280]">Loading Copilot...</div>}>
        <SupportCopilotInner />
      </Suspense>
    </CustomerShell>
  );
}
