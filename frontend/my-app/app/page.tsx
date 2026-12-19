"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Minus, Plus, Search } from "lucide-react";
import { CustomerShell } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import { type Product, type StoreSettings, formatRs, qbApi } from "@/lib/api";

const CATEGORY_CARDS: Array<{
  id: Product["category"];
  label: string;
  timing: string;
  image: string;
}> = [
  { id: "fresh", label: "Fresh Produce & Dairy", timing: "Same-day · 1-day refund", image: "/images/fresh.jpg" },
  { id: "grocery", label: "Grocery & Staples", timing: "Next-day · 7-day refund", image: "/images/grocery.jpg" },
  { id: "household", label: "Household Care", timing: "Next-day · 7-day refund", image: "/images/household.jpg" },
  { id: "electronics", label: "Home Appliances", timing: "Next-day · 7-day warranty", image: "/images/electronics.jpg" },
];

const CATEGORY_IMAGES: Record<Product["category"], string> = {
  fresh: "/images/fresh.jpg",
  grocery: "/images/grocery.jpg",
  household: "/images/household.jpg",
  electronics: "/images/electronics.jpg",
};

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
      } catch (err) {
        if (active) {
          const msg = err instanceof Error ? err.message : "Could not load store catalog.";
          setError(msg);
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

  const countsByCategory = useMemo(() => {
    const counts: Record<string, number> = { fresh: 0, grocery: 0, household: 0, electronics: 0 };
    for (const p of products) {
      counts[p.category] = (counts[p.category] || 0) + 1;
    }
    return counts;
  }, [products]);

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
        {/* Market Header + Search */}
        <section className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-[#E5E7EB] pb-5">
          <div>
            <p className="text-[11px] font-mono-id uppercase tracking-wider text-[#14532D] font-semibold">
              Karachi Dispatch · {settings?.delivery_hours || "9:00 AM – 9:00 PM"}
            </p>
            <h1 className="font-display font-bold text-2xl sm:text-3xl text-[#111827] mt-1">
              Shop Groceries & Essentials
            </h1>
            <p className="text-xs sm:text-sm text-[#4B5563] mt-1">
              Free delivery on baskets {formatRs(settings?.free_delivery_threshold ?? 5000)} or more · Cash or Card on delivery.
            </p>
          </div>

          <div className="relative w-full md:w-80">
            <Search className="w-4 h-4 text-[#6B7280] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search items or SKU (milk, rice, E-401)..."
              className="qb-input pl-9 bg-white"
            />
          </div>
        </section>

        {/* Visual Department Strip (Real Category Photography) */}
        <section className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
          {CATEGORY_CARDS.map((cat) => {
            const isActive = category === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => setCategory(isActive ? "all" : cat.id)}
                className={`group text-left rounded-[10px] overflow-hidden border transition-all bg-white cursor-pointer ${
                  isActive
                    ? "border-[#14532D] ring-2 ring-[#14532D]/20"
                    : "border-[#E5E7EB] hover:border-[#9CA3AF]"
                }`}
              >
                <div className="relative h-28 sm:h-32 w-full overflow-hidden bg-[#F4F5F4]">
                  <img
                    src={cat.image}
                    alt={cat.label}
                    className="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-300"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/65 via-black/15 to-transparent" />
                  <div className="absolute bottom-2.5 left-3 right-3 flex items-end justify-between text-white">
                    <div>
                      <p className="font-display font-semibold text-xs sm:text-sm leading-tight">
                        {cat.label}
                      </p>
                      <p className="text-[11px] text-white/85 mt-0.5">{cat.timing}</p>
                    </div>
                    <span className="font-mono-id text-[11px] bg-black/45 px-1.5 py-0.5 rounded tabular-nums">
                      {countsByCategory[cat.id] || 0}
                    </span>
                  </div>
                </div>
              </button>
            );
          })}
        </section>

        {/* Filter Status Bar */}
        <div className="flex items-center justify-between text-xs text-[#4B5563]">
          <div className="flex items-center gap-2">
            <span className="font-medium text-[#111827]">
              Showing {filtered.length} {filtered.length === 1 ? "item" : "items"}
            </span>
            {category !== "all" && (
              <button
                type="button"
                onClick={() => setCategory("all")}
                className="px-2 py-0.5 rounded bg-[#DCFCE7] text-[#14532D] font-medium cursor-pointer"
              >
                {category} ×
              </button>
            )}
          </div>
          {category !== "all" && (
            <button
              type="button"
              onClick={() => setCategory("all")}
              className="text-[#14532D] font-medium hover:underline cursor-pointer"
            >
              Show all categories
            </button>
          )}
        </div>

        {/* Product Grid */}
        {error ? (
          <div className="qb-card p-6 bg-[#FEE2E2] border-[#FCA5A5] text-sm text-[#991B1B]">
            {error}
          </div>
        ) : loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, idx) => (
              <div key={idx} className="qb-card p-4 h-52 animate-pulse bg-white" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="qb-card p-10 text-center space-y-2 bg-white">
            <p className="text-sm font-semibold text-[#111827]">No matching products</p>
            <p className="text-xs text-[#6B7280]">
              Try clearing your search or switching department filters.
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
                  className="qb-card overflow-hidden flex flex-col justify-between bg-white hover:border-[#9CA3AF] transition-colors"
                >
                  <div>
                    <div className="relative h-28 bg-[#FAF9F6] border-b border-[#E5E7EB] overflow-hidden">
                      <img
                        src={CATEGORY_IMAGES[prod.category]}
                        alt={prod.name}
                        className="w-full h-full object-cover opacity-90"
                      />
                      <span className="absolute top-2 left-2 font-mono-id text-[10px] font-medium px-1.5 py-0.5 rounded bg-white/95 text-[#374151] border border-[#E5E7EB]">
                        {prod.sku}
                      </span>
                      {prod.category === "fresh" && (
                        <span className="absolute top-2 right-2 text-[10px] font-medium px-1.5 py-0.5 rounded bg-[#FEF3C7] text-[#92400E] border border-[#FCD34D]">
                          Same-day
                        </span>
                      )}
                    </div>

                    <div className="p-4 space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[11px] uppercase tracking-wide font-medium text-[#6B7280]">
                          {prod.category}
                        </span>
                        <span
                          className={`inline-flex items-center gap-1 text-[11px] font-medium ${
                            prod.in_stock ? "text-[#166534]" : "text-[#991B1B]"
                          }`}
                        >
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              prod.in_stock ? "bg-[#166534]" : "bg-[#991B1B]"
                            }`}
                          />
                          {prod.in_stock ? "In Stock" : "Out of Stock"}
                        </span>
                      </div>
                      <h2 className="font-display font-semibold text-sm text-[#111827] leading-snug">
                        {prod.name}
                      </h2>
                    </div>
                  </div>

                  <div className="px-4 py-3 border-t border-[#E5E7EB] flex items-center justify-between gap-2 bg-[#FAF9F6]/50">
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
