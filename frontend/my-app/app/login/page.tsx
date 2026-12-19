"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, Lock, ShieldCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { ApiClientError, type UserPublic, qbApi } from "@/lib/api";

interface LoginApiResponse {
  token: string;
  user: UserPublic;
}

export default function LoginPage() {
  const router = useRouter();
  const { loginWithToken } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState<number>(0);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setInterval(() => {
      setCooldown((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(t);
  }, [cooldown]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (cooldown > 0) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await qbApi<LoginApiResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      await loginWithToken(res.token, res.user);
      if (res.user.role === "admin") {
        router.push("/admin");
      } else if (res.user.role === "staff") {
        router.push("/staff");
      } else {
        router.push("/");
      }
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
        if (err.status === 429 && err.retryAfterSeconds) {
          setCooldown(err.retryAfterSeconds);
        }
      } else {
        setError("Unable to sign in. Please verify backend connection.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  function fillDemo(demoEmail: string, demoPass: string) {
    setEmail(demoEmail);
    setPassword(demoPass);
    setError(null);
  }

  return (
    <div className="min-h-screen bg-[#FAF9F6] flex flex-col justify-center items-center px-4 py-12">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center">
          <Link href="/" className="inline-flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-md bg-[#14532D] text-white flex items-center justify-center font-display font-bold">
              QB
            </div>
            <span className="font-display font-bold text-xl text-[#111827]">
              QuickBasket Karachi
            </span>
          </Link>
          <p className="text-xs text-[#4B5563] mt-2">
            Sign in to shop, manage support queues, or administer store roles.
          </p>
        </div>

        <div className="qb-card p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
            <h1 className="font-display font-semibold text-base text-[#111827]">
              Account Sign In
            </h1>
            <span className="inline-flex items-center gap-1 text-[11px] text-[#166534] bg-[#DCFCE7] px-2 py-0.5 rounded">
              <Lock className="w-3 h-3" />
              Rate-limit protected
            </span>
          </div>

          {cooldown > 0 && (
            <div className="p-3 rounded-md bg-[#FEF3C7] border border-[#F59E0B] text-xs text-[#92400E] flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Login temporarily locked (brute-force protection)</p>
                <p className="tabular-nums mt-0.5">
                  Please wait <strong>{cooldown}s</strong> before trying again.
                </p>
              </div>
            </div>
          )}

          {error && cooldown === 0 && (
            <div className="p-3 rounded-md bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B]">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div>
              <label className="block text-xs font-medium text-[#374151] mb-1">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@quickbasket.pk"
                className="qb-input"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#374151] mb-1">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="qb-input"
              />
            </div>

            <button
              type="submit"
              disabled={submitting || cooldown > 0}
              className="qb-btn-primary w-full py-2.5"
            >
              {cooldown > 0
                ? `Locked (${cooldown}s)`
                : submitting
                ? "Verifying..."
                : "Sign In"}
            </button>
          </form>

          {/* Demo Role Quick-Fill for Live Desk Evaluation */}
          <div className="pt-3 border-t border-[#E5E7EB]">
            <p className="text-[11px] font-medium text-[#6B7280] mb-2">
              Quick-fill seeded workspace accounts (for desk demo):
            </p>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => fillDemo("customer@quickbasket.pk", "CustomerPassword123!")}
                className="qb-btn-secondary text-xs py-1.5 px-2"
              >
                Customer
              </button>
              <button
                type="button"
                onClick={() => fillDemo("staff@quickbasket.pk", "StaffPassword123!")}
                className="qb-btn-secondary text-xs py-1.5 px-2"
              >
                Staff Desk
              </button>
              <button
                type="button"
                onClick={() => fillDemo("admin@quickbasket.pk", "AdminPassword123!")}
                className="qb-btn-secondary text-xs py-1.5 px-2"
              >
                Admin
              </button>
            </div>
          </div>
        </div>

        <div className="text-center text-xs text-[#4B5563] space-y-2">
          <p>
            New customer?{" "}
            <Link href="/signup" className="font-semibold text-[#14532D] hover:underline">
              Create a QuickBasket customer account
            </Link>
          </p>
          <p className="text-[11px] text-[#6B7280] inline-flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-[#14532D]" />
            Staff accounts are provisioned exclusively by Admins in the Admin Control Panel.
          </p>
        </div>
      </div>
    </div>
  );
}
