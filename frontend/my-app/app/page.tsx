"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Minus, Plus, Search, ShieldCheck, Sparkles, Truck } from "lucide-react";
import { CustomerShell } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import { type Product, type StoreSettings, formatRs, qbApi } from "@/lib/api";

const CATEGORIES: Array<{ id: string; label: string; hint: string }> = [
  { id: "all", label: "All Items", hint: "Full Karachi catalog" },
  { id: "fresh", label: "Fresh", hint: "Same-day · 1-day refund window" },
  { id: "grocery", label: "Grocery", hint: "Next-day · 7-day refund window" },
  { id: "household", label: "Household", hint: "Next-day · 7-day refund window" },
  { id: "electronics", label: "Electronics", hint: "Next-day · 7-day fault/damage" },
];

export default function CustomerStorefrontPage() {
  const router = useRouter();
  const { user, cart, addToCart, updateCartQty, setCartOpen } = useAuth();

  const [products, setProducts] = useState<Product[]>([]);
  const [settings, setSettings] = useState<StoreSettings | null>(null);
  const [category, setCategory] = useState<string>("all");
  const [query, setQuery] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [busySku, setBusySku] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await qbApi<{ products: Product[]; settings: StoreSettings }>("/products");
        if (!active) return;
        setProducts(data.products);
        setSettings(data.settings);
      } catch {
        if (active) {
          setError("Could not load store catalog. Ensure FastAPI backend is running on port 8000.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return products.filter((p) => {
      if (category !== "all" && p.category !== category) return false;
      if (q && !p.name.toLowerCase().includes(q) && !p.sku.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [products, category, query]);

  const cartQtyBySku = useMemo(() => {
    const map: Record<string, number> = {};
    for (const item of cart.items) {
      map[item.sku] = item.qty;
    }
    return map;
  }, [cart.items]);

  async function handleAdd(sku: string) {
    if (!user) {
      router.push("/login");
      return;
    }
    setBusySku(sku);
    try {
      await addToCart(sku, 1);
    } finally {
      setBusySku(null);
    }
  }

  async function handleQty(sku: string, nextQty: number) {
    setBusySku(sku);
    try {
      await updateCartQty(sku, nextQty);
    } finally {
      setBusySku(null);
    }
  }

  return (
    <CustomerShell announcement={settings?.announcement}>
      <div className="space-y-6">
        {/* Compact Karachi Storefront Header & Policy Strip (No stock hero bloat) */}
        <section className="qb-card p-5 bg-white flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <h1 className="font-display font-bold text-xl sm:text-2xl text-[#111827]">
              Karachi Daily Essentials & Fresh Market
            </h1>
            <p className="text-xs sm:text-sm text-[#4B5563]">
              Fresh milk, produce, basmati rice, household supplies, and home appliances — delivered across Karachi.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="qb-badge bg-[#DCFCE7] text-[#166534]">
              <Truck className="w-3.5 h-3.5" />
              Free delivery ≥ {formatRs(settings?.free_delivery_threshold ?? 5000)}
            </span>
            <span className="qb-badge bg-[#FEF3C7] text-[#92400E]">
              <Sparkles className="w-3.5 h-3.5" />
              Fresh arrives same-day
            </span>
            <span className="qb-badge bg-[#F3F4F6] text-[#374151]">
              <ShieldCheck className="w-3.5 h-3.5 text-[#14532D]" />
              Transparent refund policy
            </span>
          </div>
        </section>

        {/* Search & Category Filter Bar */}
        <section className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0">
            {CATEGORIES.map((cat) => {
              const active = category === cat.id;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setCategory(cat.id)}
                  title={cat.hint}
                  className={`px-3.5 py-1.5 rounded-md text-xs font-medium whitespace-nowrap border transition-colors cursor-pointer ${
                    active
                      ? "bg-[#14532D] text-white border-[#14532D]"
                      : "bg-white text-[#374151] border-[#D1D5DB] hover:bg-[#F3F4F6]"
                  }`}
                >
                  {cat.label}
                </button>
              );
            })}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-[#6B7280] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name or SKU (e.g. milk, E-401)"
              className="qb-input pl-9"
            />
          </div>
        </section>

        {/* Product Grid */}
        {error ? (
          <div className="qb-card p-6 bg-[#FEE2E2] border-[#FCA5A5] text-sm text-[#991B1B]">
            {error}
          </div>
        ) : loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, idx) => (
              <div key={idx} className="qb-card p-4 h-44 animate-pulse bg-white" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="qb-card p-10 text-center space-y-2">
            <p className="text-sm font-semibold text-[#111827]">No matching products</p>
            <p className="text-xs text-[#6B7280]">
              Try clearing your search or switching category tabs.
            </p>
          </div>
        ) : (
          <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {filtered.map((prod) => {
              const qtyInCart = cartQtyBySku[prod.sku] || 0;
              const isBusy = busySku === prod.sku;

              return (
                <article
                  key={prod.sku}
                  className="qb-card p-4 flex flex-col justify-between gap-4 bg-white hover:border-[#9CA3AF] transition-colors"
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono-id text-xs text-[#6B7280]">{prod.sku}</span>
                      <div className="flex items-center gap-1.5">
                        {prod.category === "fresh" && (
                          <span className="qb-badge bg-[#FEF3C7] text-[#92400E]">
                            Same-day
                          </span>
                        )}
                        <span
                          className={`qb-badge ${
                            prod.in_stock
                              ? "bg-[#DCFCE7] text-[#166534]"
                              : "bg-[#FEE2E2] text-[#991B1B]"
                          }`}
                        >
                          {prod.in_stock ? "In Stock" : "Out of Stock"}
                        </span>
                      </div>
                    </div>

                    <h2 className="font-display font-semibold text-sm text-[#111827] leading-snug">
                      {prod.name}
                    </h2>
                    <p className="text-[11px] text-[#6B7280] capitalize">
                      {prod.category} ·{" "}
                      {prod.category === "fresh" ? "1-day refund window" : "7-day refund window"}
                    </p>
                  </div>

                  <div className="pt-3 border-t border-[#E5E7EB] flex items-center justify-between gap-2">
                    <span className="font-display font-bold text-base text-[#111827] tabular-nums">
                      {formatRs(prod.price)}
                    </span>

                    {!prod.in_stock ? (
                      <button
                        type="button"
                        disabled
                        className="qb-btn-secondary py-1.5 px-3 text-xs"
                      >
                        Unavailable
                      </button>
                    ) : qtyInCart > 0 ? (
                      <div className="inline-flex items-center border border-[#14532D] rounded-md bg-[#DCFCE7]">
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleQty(prod.sku, qtyInCart - 1)}
                          className="p-1.5 text-[#14532D] hover:bg-[#BBF7D0]"
                          aria-label="Decrease quantity"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setCartOpen(true)}
                          className="px-2.5 text-xs font-bold text-[#14532D] tabular-nums inline-flex items-center gap-1"
                        >
                          <Check className="w-3 h-3" />
                          {qtyInCart}
                        </button>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleQty(prod.sku, qtyInCart + 1)}
                          className="p-1.5 text-[#14532D] hover:bg-[#BBF7D0]"
                          aria-label="Increase quantity"
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => void handleAdd(prod.sku)}
                        className="qb-btn-primary py-1.5 px-3 text-xs"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        Add
                      </button>
                    )}
                  </div>
                </article>
              );
            })}
          </section>
        )}
      </div>
    </CustomerShell>
  );
}
