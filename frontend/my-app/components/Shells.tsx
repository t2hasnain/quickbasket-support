"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Clock,
  Headphones,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Shield,
  ShoppingBag,
  Store as StoreIcon,
  Truck,
  User,
  X,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatRs } from "@/lib/api";
import { CartDrawer } from "@/components/CartDrawer";

export function CustomerShell({
  children,
  announcement = "Same-day delivery on all Fresh items across Karachi.",
}: {
  children: React.ReactNode;
  announcement?: string;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, cart, setCartOpen, logout } = useAuth();

  const itemCount = cart.items.reduce((sum, it) => sum + it.qty, 0);

  return (
    <div className="min-h-screen flex flex-col bg-[#FAF9F6] text-[#111827]">
      {/* Utility Top Strip */}
      <div className="bg-[#14532D] text-white text-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-4">
            <span className="inline-flex items-center gap-1.5 font-medium">
              <Clock className="w-3.5 h-3.5 text-[#FCD34D]" />
              Karachi · 9:00 AM – 9:00 PM
            </span>
            <span className="hidden sm:inline text-white/80">|</span>
            <span className="hidden sm:inline-flex items-center gap-1.5 text-white/95">
              <Truck className="w-3.5 h-3.5 text-[#FCD34D]" />
              {announcement}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span className="tabular-nums text-white/90">
              Free delivery ≥ Rs 5,000 (else Rs 150)
            </span>
            {user?.role === "staff" && (
              <Link
                href="/staff"
                className="px-2 py-0.5 rounded bg-white/15 hover:bg-white/25 font-medium"
              >
                Staff Desk →
              </Link>
            )}
            {user?.role === "admin" && (
              <Link
                href="/admin"
                className="px-2 py-0.5 rounded bg-white/15 hover:bg-white/25 font-medium"
              >
                Admin Panel →
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Main Retail Header */}
      <header className="bg-white border-b border-[#E5E7EB] sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-7">
            <Link href="/" className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-md bg-[#14532D] text-white flex items-center justify-center font-display font-bold text-sm">
                QB
              </div>
              <div>
                <span className="font-display font-bold text-lg tracking-tight text-[#111827] block leading-none">
                  QuickBasket
                </span>
                <span className="text-[11px] text-[#6B7280] block mt-0.5">
                  Karachi Grocery & Home
                </span>
              </div>
            </Link>

            <nav className="hidden md:flex items-center gap-1 text-sm">
              <Link
                href="/"
                className={`px-3 py-1.5 rounded-md font-medium ${
                  pathname === "/"
                    ? "bg-[#DCFCE7] text-[#14532D]"
                    : "text-[#4B5563] hover:text-[#111827] hover:bg-[#F3F4F6]"
                }`}
              >
                Storefront
              </Link>
              <Link
                href="/orders"
                className={`px-3 py-1.5 rounded-md font-medium inline-flex items-center gap-1.5 ${
                  pathname === "/orders"
                    ? "bg-[#DCFCE7] text-[#14532D]"
                    : "text-[#4B5563] hover:text-[#111827] hover:bg-[#F3F4F6]"
                }`}
              >
                <Package className="w-4 h-4" />
                My Orders & Refunds
              </Link>
              <Link
                href="/support"
                className={`px-3 py-1.5 rounded-md font-medium inline-flex items-center gap-1.5 ${
                  pathname === "/support"
                    ? "bg-[#DCFCE7] text-[#14532D]"
                    : "text-[#4B5563] hover:text-[#111827] hover:bg-[#F3F4F6]"
                }`}
              >
                <Headphones className="w-4 h-4" />
                Support Copilot
              </Link>
            </nav>
          </div>

          <div className="flex items-center gap-2.5">
            {user ? (
              <div className="flex items-center gap-2">
                <div className="hidden sm:block text-right">
                  <p className="text-xs font-semibold text-[#111827] leading-tight">
                    {user.name}
                  </p>
                  <p className="text-[11px] text-[#6B7280] capitalize">{user.role}</p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    logout();
                    router.push("/");
                  }}
                  className="qb-btn-secondary py-1.5 px-2.5 text-xs"
                  title="Sign out"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Sign out</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link href="/login" className="qb-btn-secondary py-1.5 px-3 text-xs">
                  <User className="w-3.5 h-3.5" />
                  Sign in
                </Link>
                <Link href="/signup" className="hidden sm:inline-flex qb-btn-primary py-1.5 px-3 text-xs">
                  Create account
                </Link>
              </div>
            )}

            <button
              type="button"
              onClick={() => setCartOpen(true)}
              className="qb-btn-primary py-1.5 px-3 text-xs tabular-nums"
            >
              <ShoppingBag className="w-4 h-4" />
              <span>{itemCount}</span>
              {cart.subtotal > 0 && (
                <span className="hidden sm:inline border-l border-white/25 pl-2">
                  {formatRs(cart.subtotal)}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* Mobile sub-nav */}
        <div className="md:hidden border-t border-[#E5E7EB] px-4 py-1.5 flex items-center gap-2 text-xs overflow-x-auto">
          <Link href="/" className={`px-2.5 py-1 rounded ${pathname === "/" ? "bg-[#DCFCE7] text-[#14532D] font-medium" : "text-[#4B5563]"}`}>
            Shop
          </Link>
          <Link href="/orders" className={`px-2.5 py-1 rounded ${pathname === "/orders" ? "bg-[#DCFCE7] text-[#14532D] font-medium" : "text-[#4B5563]"}`}>
            My Orders
          </Link>
          <Link href="/support" className={`px-2.5 py-1 rounded ${pathname === "/support" ? "bg-[#DCFCE7] text-[#14532D] font-medium" : "text-[#4B5563]"}`}>
            Support Copilot
          </Link>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {children}
      </main>

      <footer className="border-t border-[#E5E7EB] bg-white text-xs text-[#6B7280] py-4">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-wrap items-center justify-between gap-2">
          <span>QuickBasket Karachi · Support hours 9:00 AM – 11:00 PM daily</span>
          <span>Cash or Card on Delivery · Human-approved refunds & PII protection</span>
        </div>
      </footer>

      <CartDrawer />
    </div>
  );
}

export interface OpsNavTab {
  id: string;
  label: string;
  badge?: number;
  disabled?: boolean;
}

export function OpsShell({
  title,
  subtitle,
  roleLabel,
  tabs,
  activeTab,
  onSelectTab,
  children,
}: {
  title: string;
  subtitle: string;
  roleLabel: "STAFF DESK" | "ADMIN CONTROL";
  tabs: OpsNavTab[];
  activeTab: string;
  onSelectTab: (id: string) => void;
  children: React.ReactNode;
}) {
  const router = useRouter();
  const { user, logout } = useAuth();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#F4F5F4] text-[#111827]">
      {/* Left Operational Rail (collapsible on mobile) */}
      <aside className="w-full md:w-64 bg-white border-b md:border-b-0 md:border-r border-[#E5E7EB] flex flex-col">
        <div className="p-4 border-b border-[#E5E7EB] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-md bg-[#14532D] text-white flex items-center justify-center font-display font-bold text-sm">
              QB
            </div>
            <div>
              <span className="font-display font-bold text-sm text-[#111827] block leading-none">
                QuickBasket
              </span>
              <span className="font-mono-id text-[10px] font-medium text-[#14532D] mt-1 inline-flex items-center gap-1">
                {roleLabel === "ADMIN CONTROL" ? (
                  <Shield className="w-3 h-3" />
                ) : (
                  <LayoutDashboard className="w-3 h-3" />
                )}
                {roleLabel}
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setMobileNavOpen((v) => !v)}
            className="md:hidden p-1.5 rounded-md border border-[#E5E7EB] text-[#374151]"
            aria-label="Toggle navigation"
          >
            {mobileNavOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>

        <nav className={`p-3 space-y-1 flex-1 ${mobileNavOpen ? "block" : "hidden md:block"}`}>
          {tabs.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                disabled={tab.disabled}
                onClick={() => {
                  onSelectTab(tab.id);
                  setMobileNavOpen(false);
                }}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-md text-xs font-medium transition-colors ${
                  tab.disabled
                    ? "text-[#9CA3AF] cursor-not-allowed opacity-60"
                    : isActive
                    ? "bg-[#14532D] text-white"
                    : "text-[#374151] hover:bg-[#F3F4F6]"
                }`}
              >
                <span>{tab.label}</span>
                {typeof tab.badge === "number" && tab.badge > 0 && (
                  <span
                    className={`px-1.5 py-0.5 rounded text-[11px] tabular-nums font-semibold ${
                      isActive ? "bg-[#D97706] text-white" : "bg-[#FEF3C7] text-[#92400E]"
                    }`}
                  >
                    {tab.badge}
                  </span>
                )}
                {tab.disabled && (
                  <span className="text-[10px] uppercase tracking-wider">Locked</span>
                )}
              </button>
            );
          })}
        </nav>

        <div className={`p-3 border-t border-[#E5E7EB] space-y-2 md:pb-12 ${mobileNavOpen ? "block" : "hidden md:block"}`}>
          {user?.role === "admin" && roleLabel === "STAFF DESK" && (
            <Link href="/admin" className="qb-btn-secondary w-full text-xs py-1.5">
              Switch to Admin Panel
            </Link>
          )}
          {user?.role === "admin" && roleLabel === "ADMIN CONTROL" && (
            <Link href="/staff" className="qb-btn-secondary w-full text-xs py-1.5">
              Open Staff Desk View
            </Link>
          )}
          <Link href="/" className="qb-btn-secondary w-full text-xs py-1.5">
            <StoreIcon className="w-3.5 h-3.5" />
            Customer Storefront
          </Link>
        </div>
      </aside>

      {/* Main Content Workspace */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-[#E5E7EB] px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-display font-bold text-lg text-[#111827] leading-tight">{title}</h1>
            <p className="text-xs text-[#4B5563] mt-0.5">{subtitle}</p>
          </div>
          {user && (
            <div className="flex items-center gap-3">
              <div className="text-right">
                <p className="text-xs font-semibold text-[#111827] leading-tight">{user.name}</p>
                <p className="text-[11px] text-[#6B7280]">{user.email}</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  logout();
                  router.push("/login");
                }}
                className="qb-btn-secondary py-1.5 px-2.5 text-xs"
                title="Sign out"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Sign out</span>
              </button>
            </div>
          )}
        </header>
        <main className="p-6 flex-1 overflow-x-auto">{children}</main>
      </div>
    </div>
  );
}
