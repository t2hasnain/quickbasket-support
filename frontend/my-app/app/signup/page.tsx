"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, UserPlus } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { ApiClientError, type UserPublic, qbApi } from "@/lib/api";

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

export default function SignupPage() {
  const router = useRouter();
  const { loginWithToken } = useAuth();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [area, setArea] = useState("Gulshan-e-Iqbal");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState<number>(0);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setInterval(() => setCooldown((c) => Math.max(0, c - 1)), 1000);
    return () => clearInterval(t);
  }, [cooldown]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (cooldown > 0) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await qbApi<{ token: string; user: UserPublic }>("/auth/signup", {
        method: "POST",
        body: JSON.stringify({ name, email, phone, area, password }),
      });
      await loginWithToken(res.token, res.user);
      router.push("/");
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
        if (err.status === 429 && err.retryAfterSeconds) {
          setCooldown(err.retryAfterSeconds);
        }
      } else {
        setError("Unable to create account right now.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#FAF9F6] flex flex-col justify-center items-center px-4 py-10">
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
            Create your customer account for same-day fresh grocery delivery.
          </p>
        </div>

        <div className="qb-card p-6 space-y-4">
          <div className="flex items-center gap-2 border-b border-[#E5E7EB] pb-3">
            <UserPlus className="w-4 h-4 text-[#14532D]" />
            <h1 className="font-display font-semibold text-base text-[#111827]">
              Customer Registration
            </h1>
          </div>

          {cooldown > 0 && (
            <div className="p-3 rounded-md bg-[#FEF3C7] border border-[#F59E0B] text-xs text-[#92400E] flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Signup rate limit active</p>
                <p className="tabular-nums">Please wait {cooldown}s before registering another account.</p>
              </div>
            </div>
          )}

          {error && cooldown === 0 && (
            <div className="p-3 rounded-md bg-[#FEE2E2] border border-[#FCA5A5] text-xs text-[#991B1B]">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-[#374151] mb-1">Full Name</label>
              <input
                type="text"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Bilal Ahmed"
                className="qb-input"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#374151] mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="bilal@example.com"
                className="qb-input"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-[#374151] mb-1">
                  Mobile (Karachi)
                </label>
                <input
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="0300-1234567"
                  className="qb-input"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[#374151] mb-1">Area</label>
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
            </div>

            <div>
              <label className="block text-xs font-medium text-[#374151] mb-1">
                Password (min 8 characters)
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters"
                className="qb-input"
              />
            </div>

            <button
              type="submit"
              disabled={submitting || cooldown > 0}
              className="qb-btn-primary w-full py-2.5"
            >
              {submitting ? "Creating Account..." : "Create Customer Account"}
            </button>
          </form>
        </div>

        <p className="text-center text-xs text-[#4B5563]">
          Already have an account?{" "}
          <Link href="/login" className="font-semibold text-[#14532D] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
