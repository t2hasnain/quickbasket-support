"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Check,
  Leaf,
  Minus,
  PackageCheck,
  Plus,
  Search,
  ShoppingBag,
  Sparkles,
  Truck,
  X,
  Zap,
} from "lucide-react";
import { CustomerShell } from "@/components/Shells";
import { ProductArtwork } from "@/components/ProductArtwork";
import { useAuth } from "@/context/AuthContext";
import { type Product, type StoreSettings, formatRs, qbApi } from "@/lib/api";

const DEPARTMENTS: Array<{
  id: "all" | Product["category"];
  label: string;
  hint: string;
  icon: React.ComponentType<{ className?: string }>;
}> = [
  { id: "all", label: "All Departments", hint: "Full Karachi catalog", icon: ShoppingBag },
  { id: "fresh", label: "Fresh & Dairy", hint: "Same-day · 1-day refund", icon: Leaf },
  { id: "grocery", label: "Grocery & Staples", hint: "Next-day · 7-day refund", icon: PackageCheck },
  { id: "household", label: "Household Care", hint: "Next-day · 7-day refund", icon: Sparkles },
  { id: "electronics", label: "Electronics", hint: "Next-day · 7-day warranty", icon: Zap },
];

function splitTitleAndPack(name: string): { title: string; pack: string | null } {
  const match = name.match(/^(.*?)\s*\(([^)]+)\)\s*$/);
  if (!match) return { title: name, pack: null };
  return { title: match[1].trim(), pack: match[2].trim() };
}

export default function CustomerStorefrontPage() {
  const router = useRouter();
  const { user, cart, addToCart, updateCartQty, setCartOpen } = useAuth();

  const [products, setProducts] = useState<Product[]>([]);
  const [settings, setSettings] = useState<StoreSettings | null>(null);
  const [category, setCategory] = useState<string>("all");
  const [query, setQuery] = useState<string>("");
  const [inStockOnly, setInStockOnly] = useState<boolean>(false);
  const [sortBy, setSortBy] = useState<"featured" | "price_asc" | "price_desc">("featured");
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
    const counts: Record<string, number> = {
      all: products.length,
      fresh: 0,
      grocery: 0,
      household: 0,
      electronics: 0,
    };
    for (const p of products) {
      counts[p.category] = (counts[p.category] || 0) + 1;
    }
    return counts;
  }, [products]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = products.filter((p) => {
      if (category !== "all" && p.category !== category) return false;
      if (inStockOnly && !p.in_stock) return false;
      if (q) {
        const hay = `${p.name} ${p.sku} ${p.category}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    if (sortBy === "price_asc") {
      return [...list].sort((a, b) => a.price - b.price);
    }
    if (sortBy === "price_desc") {
      return [...list].sort((a, b) => b.price - a.price);
    }
    return list;
  }, [products, category, query, inStockOnly, sortBy]);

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

  const freeThreshold = settings?.free_delivery_threshold ?? 5000;
  const freePct = Math.min(100, Math.round((cart.subtotal / freeThreshold) * 100));
  const activeDept = DEPARTMENTS.find((d) => d.id === category) || DEPARTMENTS[0];

  return (
    <CustomerShell announcement={settings?.announcement}>
      <div className="space-y-6">
        {/* Clean Retail Header + Search */}
        <section className="qb-card bg-white p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 text-[11px] font-mono-id uppercase tracking-wider text-[#14532D] font-semibold bg-[#ECFDF5] px-2.5 py-1 rounded-full">
              <Truck className="w-3.5 h-3.5" />
              Karachi Dispatch · {settings?.delivery_hours || "9:00 AM – 9:00 PM"}
            </div>
            <h1 className="font-display font-bold text-2xl sm:text-3xl text-[#111827] pt-0.5">
              Fresh Groceries &amp; Home Essentials
            </h1>
            <p className="text-xs sm:text-sm text-[#4B5563]">
              Free delivery on orders {formatRs(freeThreshold)}+ · Cash or Card on delivery · Instant tracking.
            </p>
          </div>

          <div className="w-full lg:w-96 space-y-2">
            <div className="relative">
              <Search className="w-4 h-4 text-[#6B7280] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search milk, bananas, rice, LED bulbs, E-401..."
                className="qb-input pl-9 pr-8 bg-[#FAF9F6]"
              />
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery("")}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#6B7280] hover:text-[#111827] cursor-pointer"
                  aria-label="Clear search"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        </section>

        {/* Live Free Delivery Progress Strip (when cart has items) */}
        {user && cart.subtotal > 0 && (
          <section className="qb-card bg-white px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex-1 space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-[#111827]">
                  {cart.amount_to_free_delivery === 0
                    ? "You unlocked FREE Karachi delivery!"
                    : `Add ${formatRs(cart.amount_to_free_delivery)} more for FREE delivery`}
                </span>
                <span className="font-mono-id text-[#14532D] font-semibold">
                  {formatRs(cart.subtotal)} / {formatRs(freeThreshold)}
                </span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-[#E5E7EB] overflow-hidden">
                <div
                  className="h-full bg-[#14532D] transition-all duration-300 rounded-full"
                  style={{ width: `${freePct}%` }}
                />
              </div>
            </div>
            <button
              type="button"
              onClick={() => setCartOpen(true)}
              className="qb-btn-primary text-xs py-1.5 shrink-0"
            >
              View Basket ({cart.items.reduce((s, i) => s + i.qty, 0)})
            </button>
          </section>
        )}

        {/* Department Navigation Pills (distinct from Product Cards) */}
        <section className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-center gap-2 overflow-x-auto pb-1">
            {DEPARTMENTS.map((dept) => {
              const Icon = dept.icon;
              const active = category === dept.id;
              return (
                <button
                  key={dept.id}
                  type="button"
                  onClick={() => setCategory(dept.id)}
                  className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-full text-xs font-medium whitespace-nowrap border transition-all cursor-pointer ${
                    active
                      ? "bg-[#14532D] text-white border-[#14532D] shadow-xs"
                      : "bg-white text-[#374151] border-[#E5E7EB] hover:border-[#9CA3AF] hover:bg-[#F9FAFB]"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{dept.label}</span>
                  <span
                    className={`font-mono-id text-[10px] px-1.5 py-0.2 rounded-full ${
                      active ? "bg-white/20 text-white" : "bg-[#F3F4F6] text-[#6B7280]"
                    }`}
                  >
                    {countsByCategory[dept.id] ?? 0}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-3 text-xs shrink-0">
            <label className="inline-flex items-center gap-1.5 text-[#374151] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={inStockOnly}
                onChange={(e) => setInStockOnly(e.target.checked)}
                className="accent-[#14532D] rounded cursor-pointer"
              />
              In stock only
            </label>
            <select
              value={sortBy}
              onChange={(e) =>
                setSortBy(e.target.value as "featured" | "price_asc" | "price_desc")
              }
              className="rounded-md border border-[#D1D5DB] bg-white px-2.5 py-1.5 text-xs text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#14532D]"
              aria-label="Sort products"
            >
              <option value="featured">Sort: Featured</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
            </select>
          </div>
        </section>

        {/* Results Meta Line */}
        <div className="flex items-center justify-between text-xs text-[#6B7280] border-b border-[#E5E7EB] pb-2.5">
          <span>
            <strong className="text-[#111827]">{filtered.length}</strong>{" "}
            {filtered.length === 1 ? "product" : "products"} · {activeDept.hint}
          </span>
          {(category !== "all" || query || inStockOnly) && (
            <button
              type="button"
              onClick={() => {
                setCategory("all");
                setQuery("");
                setInStockOnly(false);
              }}
              className="text-[#14532D] font-medium hover:underline cursor-pointer"
            >
              Reset filters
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
              <div key={idx} className="qb-card p-4 h-64 animate-pulse bg-white" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="qb-card p-10 text-center space-y-2 bg-white">
            <p className="text-sm font-semibold text-[#111827]">No matching products</p>
            <p className="text-xs text-[#6B7280]">
              Try clearing your search or switching departments.
            </p>
          </div>
        ) : (
          <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {filtered.map((prod) => {
              const qtyInCart = cartQtyBySku[prod.sku] || 0;
              const isBusy = busySku === prod.sku;
              const { title, pack } = splitTitleAndPack(prod.name);

              return (
                <article
                  key={prod.sku}
                  className={`group qb-card overflow-hidden flex flex-col justify-between bg-white transition-all duration-200 ${
                    prod.in_stock
                      ? "hover:border-[#9CA3AF] hover:shadow-sm"
                      : "opacity-75"
                  }`}
                >
                  <div>
                    {/* Distinct Per-SKU Studio Product Visual */}
                    <div className="relative h-36 border-b border-[#E5E7EB] overflow-hidden">
                      <div className="w-full h-full transition-transform duration-300 group-hover:scale-105">
                        <ProductArtwork sku={prod.sku} category={prod.category} />
                      </div>
                      {prod.category === "fresh" && prod.in_stock && (
                        <span className="absolute top-2.5 right-2.5 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#DCFCE7] text-[#14532D] border border-[#86EFAC]">
                          Same-day
                        </span>
                      )}
                      {!prod.in_stock && (
                        <span className="absolute top-2.5 right-2.5 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#FEE2E2] text-[#991B1B] border border-[#FCA5A5]">
                          Out of stock
                        </span>
                      )}
                    </div>

                    <div className="p-4 space-y-1">
                      <div className="flex items-center justify-between text-[10px] font-mono-id uppercase tracking-wider text-[#6B7280]">
                        <span>{prod.category}</span>
                        <span>{prod.sku}</span>
                      </div>
                      <h2 className="font-display font-semibold text-[15px] text-[#111827] leading-snug">
                        {title}
                      </h2>
                      <p className="text-xs text-[#6B7280] min-h-[16px]">
                        {pack || "Standard pack"}
                      </p>
                    </div>
                  </div>

                  <div className="px-4 py-3 border-t border-[#E5E7EB] flex items-center justify-between gap-2 bg-[#FAF9F6]/60">
                    <span className="font-display font-bold text-base text-[#111827] tabular-nums">
                      {formatRs(prod.price)}
                    </span>

                    {!prod.in_stock ? (
                      <button
                        type="button"
                        disabled
                        className="qb-btn-secondary py-1.5 px-3 text-xs opacity-70"
                      >
                        Sold out
                      </button>
                    ) : qtyInCart > 0 ? (
                      <div className="inline-flex items-center border border-[#14532D] rounded-md bg-[#DCFCE7]">
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleQty(prod.sku, qtyInCart - 1)}
                          className="p-1.5 text-[#14532D] hover:bg-[#BBF7D0] transition-colors cursor-pointer"
                          aria-label="Decrease quantity"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setCartOpen(true)}
                          className="px-2.5 text-xs font-bold text-[#14532D] tabular-nums inline-flex items-center gap-1 cursor-pointer"
                        >
                          <Check className="w-3 h-3" />
                          {qtyInCart}
                        </button>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleQty(prod.sku, qtyInCart + 1)}
                          className="p-1.5 text-[#14532D] hover:bg-[#BBF7D0] transition-colors cursor-pointer"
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
                        className="qb-btn-primary py-1.5 px-3.5 text-xs transition-transform active:scale-95"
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
