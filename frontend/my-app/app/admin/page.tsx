"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Lock, Plus, RefreshCw, Save, Shield, UserPlus } from "lucide-react";
import { OpsShell, type OpsNavTab } from "@/components/Shells";
import { useAuth } from "@/context/AuthContext";
import {
  ApiClientError,
  type AuditLogEntry,
  type LogSummary,
  type Product,
  type StaffPermissions,
  type StoreSettings,
  type UserPublic,
  qbApi,
} from "@/lib/api";

const PERM_KEYS: Array<{ key: keyof StaffPermissions; label: string }> = [
  { key: "can_approve_refunds", label: "Approve Refunds" },
  { key: "can_manage_orders", label: "Manage Orders" },
  { key: "can_manage_tickets", label: "Tickets & Triage" },
  { key: "can_manage_products", label: "Catalog & Stock" },
];

export default function AdminPanelPage() {
  const { user, loading: authLoading } = useAuth();

  const [activeTab, setActiveTab] = useState<string>("staff");
  const [staffList, setStaffList] = useState<UserPublic[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [customers, setCustomers] = useState<UserPublic[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [copilotSummary, setCopilotSummary] = useState<LogSummary | null>(null);
  const [settings, setSettings] = useState<StoreSettings | null>(null);

  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Add Staff form
  const [staffName, setStaffName] = useState("");
  const [staffEmail, setStaffEmail] = useState("");
  const [staffPhone, setStaffPhone] = useState("0300-1112233");
  const [staffPassword, setStaffPassword] = useState("");
  const [staffPerms, setStaffPerms] = useState<StaffPermissions>({
    can_approve_refunds: true,
    can_manage_orders: true,
    can_manage_tickets: true,
    can_manage_products: false,
  });

  // Add Product form
  const [newSku, setNewSku] = useState("");
  const [newName, setNewName] = useState("");
  const [newCategory, setNewCategory] = useState<Product["category"]>("grocery");
  const [newPrice, setNewPrice] = useState<string>("450");
  const [newInStock, setNewInStock] = useState<boolean>(true);
  const [priceDrafts, setPriceDrafts] = useState<Record<string, string>>({});

  const loadAdminData = useCallback(async () => {
    if (!user || user.role !== "admin") return;
    setError(null);
    try {
      const [sRes, pRes, cRes, aRes, lRes, setRes] = await Promise.all([
        qbApi<{ staff: UserPublic[] }>("/admin/staff"),
        qbApi<{ products: Product[] }>("/products"),
        qbApi<{ customers: UserPublic[] }>("/admin/customers"),
        qbApi<{ logs: AuditLogEntry[] }>("/admin/audit-logs"),
        qbApi<LogSummary>("/logs/summary"),
        qbApi<StoreSettings>("/admin/settings"),
      ]);
      setStaffList(sRes.staff);
      setProducts(pRes.products);
      setCustomers(cRes.customers);
      setAuditLogs(aRes.logs);
      setCopilotSummary(lRes);
      setSettings(setRes);
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }, [user]);

  useEffect(() => {
    if (user?.role === "admin") {
      const timer = setTimeout(() => void loadAdminData(), 0);
      return () => clearTimeout(timer);
    }
  }, [user, loadAdminData]);

  if (authLoading) {
    return <div className="p-8 text-xs text-[#6B7280]">Verifying Admin credentials...</div>;
  }

  if (!user || user.role !== "admin") {
    return (
      <div className="min-h-screen bg-[#F4F5F4] flex items-center justify-center p-4">
        <div className="qb-card p-6 max-w-md w-full text-center space-y-3">
          <Lock className="w-7 h-7 text-[#991B1B] mx-auto" />
          <h1 className="font-display font-bold text-base">Admin Control Panel Restricted</h1>
          <p className="text-xs text-[#4B5563]">
            Only `admin` accounts can manage employee permissions, catalog CRUD, settings, and staff audit logs.
          </p>
          <div className="flex justify-center gap-2 pt-1">
            <Link href="/login" className="qb-btn-primary text-xs">
              Admin Sign In
            </Link>
            <Link href="/" className="qb-btn-secondary text-xs">
              Storefront
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const tabs: OpsNavTab[] = [
    { id: "staff", label: "Team & Role Permissions", badge: staffList.length },
    { id: "products", label: "Product Catalog CRUD", badge: products.length },
    { id: "customers", label: "Customers (Masked PII)", badge: customers.length },
    { id: "audit", label: "Staff Audit & AI Guardrails", badge: auditLogs.length },
    { id: "settings", label: "Store Settings" },
  ];

  async function handleCreateStaff(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await qbApi("/admin/staff", {
        method: "POST",
        body: JSON.stringify({
          name: staffName,
          email: staffEmail,
          phone: staffPhone,
          password: staffPassword,
          permissions: staffPerms,
        }),
      });
      setStaffName("");
      setStaffEmail("");
      setStaffPassword("");
      setNotice("Staff member created and logged to Staff Audit Log.");
      await loadAdminData();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }

  async function handleToggleStaffPerm(member: UserPublic, permKey: keyof StaffPermissions) {
    if (member.role === "admin") return;
    setError(null);
    try {
      const updatedPerms = {
        ...member.permissions,
        [permKey]: !member.permissions[permKey],
      };
      await qbApi(`/admin/staff/${encodeURIComponent(member.user_id)}`, {
        method: "PATCH",
        body: JSON.stringify({ permissions: updatedPerms }),
      });
      await loadAdminData();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }

  async function handleToggleStaffActive(member: UserPublic) {
    if (member.role === "admin") return;
    setError(null);
    try {
      await qbApi(`/admin/staff/${encodeURIComponent(member.user_id)}`, {
        method: "PATCH",
        body: JSON.stringify({ active: !member.active }),
      });
      await loadAdminData();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }

  async function handleCreateProduct(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await qbApi("/admin/products", {
        method: "POST",
        body: JSON.stringify({
          sku: newSku,
          name: newName,
          category: newCategory,
          price: parseInt(newPrice, 10) || 100,
          in_stock: newInStock,
        }),
      });
      setNewSku("");
      setNewName("");
      setNotice("Product added to live catalog & AI Copilot store.");
      await loadAdminData();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }

  async function handleUpdateProduct(prod: Product, patch: Partial<Product>) {
    setError(null);
    try {
      await qbApi(`/admin/products/${encodeURIComponent(prod.sku)}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      setNotice(`Updated ${prod.sku}`);
      await loadAdminData();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }

  async function handleSaveSettings(e: React.FormEvent) {
    e.preventDefault();
    if (!settings) return;
    setError(null);
    setNotice(null);
    try {
      await qbApi("/admin/settings", {
        method: "PATCH",
        body: JSON.stringify(settings),
      });
      setNotice("Store settings updated.");
      await loadAdminData();
    } catch (err) {
      if (err instanceof ApiClientError) setError(err.message);
    }
  }

  return (
    <OpsShell
      roleLabel="ADMIN CONTROL"
      title="QuickBasket Admin Control Panel"
      subtitle="Manage employee roles & permissions, product catalog pricing/stock, store thresholds, and immutable staff action audit logs."
      tabs={tabs}
      activeTab={activeTab}
      onSelectTab={setActiveTab}
    >
      <div className="space-y-5">
        {/* Admin KPI Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="qb-card p-3.5 bg-white">
            <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Team Accounts</p>
            <p className="font-display font-bold text-2xl tabular-nums text-[#111827] mt-1">
              {staffList.length}
            </p>
          </div>
          <div className="qb-card p-3.5 bg-white">
            <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Catalog SKUs</p>
            <p className="font-display font-bold text-2xl tabular-nums text-[#14532D] mt-1">
              {products.length}
            </p>
          </div>
          <div className="qb-card p-3.5 bg-white">
            <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Customers</p>
            <p className="font-display font-bold text-2xl tabular-nums text-[#111827] mt-1">
              {customers.length}
            </p>
          </div>
          <div className="qb-card p-3.5 bg-white flex items-center justify-between">
            <div>
              <p className="text-[11px] font-medium text-[#6B7280] uppercase tracking-wide">Audit Events</p>
              <p className="font-display font-bold text-2xl tabular-nums text-[#111827] mt-1">
                {auditLogs.length}
              </p>
            </div>
            <button
              type="button"
              onClick={() => void loadAdminData()}
              className="qb-btn-secondary text-xs py-1.5 px-2.5"
              title="Refresh Data"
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
        {notice && (
          <div className="p-3 rounded-md bg-[#DCFCE7] border border-[#86EFAC] text-xs text-[#166534]">
            {notice}
          </div>
        )}

        {/* TAB 1: TEAM & STAFF PERMISSIONS */}
        {activeTab === "staff" && (
          <div className="space-y-6">
            <section className="qb-card p-5 space-y-4">
              <div className="flex items-center gap-2">
                <UserPlus className="w-4 h-4 text-[#14532D]" />
                <h2 className="font-display font-semibold text-sm">
                  Provision New Staff Employee
                </h2>
              </div>

              <form onSubmit={handleCreateStaff} className="grid grid-cols-1 md:grid-cols-4 gap-3">
                <input
                  type="text"
                  required
                  value={staffName}
                  onChange={(e) => setStaffName(e.target.value)}
                  placeholder="Employee Name"
                  className="qb-input"
                />
                <input
                  type="email"
                  required
                  value={staffEmail}
                  onChange={(e) => setStaffEmail(e.target.value)}
                  placeholder="staff.name@quickbasket.pk"
                  className="qb-input"
                />
                <input
                  type="tel"
                  required
                  value={staffPhone}
                  onChange={(e) => setStaffPhone(e.target.value)}
                  placeholder="0300-1112233"
                  className="qb-input"
                />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={staffPassword}
                  onChange={(e) => setStaffPassword(e.target.value)}
                  placeholder="Temporary Password (8+ chars)"
                  className="qb-input"
                />

                <div className="md:col-span-3 flex flex-wrap items-center gap-4 pt-1">
                  {PERM_KEYS.map((pk) => (
                    <label key={pk.key} className="inline-flex items-center gap-1.5 text-xs text-[#374151] cursor-pointer">
                      <input
                        type="checkbox"
                        checked={staffPerms[pk.key]}
                        onChange={() =>
                          setStaffPerms((prev) => ({ ...prev, [pk.key]: !prev[pk.key] }))
                        }
                        className="accent-[#14532D]"
                      />
                      {pk.label}
                    </label>
                  ))}
                </div>

                <div className="flex justify-end">
                  <button type="submit" className="qb-btn-primary text-xs w-full md:w-auto">
                    <Plus className="w-3.5 h-3.5" />
                    Add Staff Member
                  </button>
                </div>
              </form>
            </section>

            <section className="qb-card overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left border-b border-[#E5E7EB] bg-[#FAF9F6] text-[#6B7280]">
                    <th className="p-3 font-medium">Employee</th>
                    <th className="p-3 font-medium">Role</th>
                    {PERM_KEYS.map((pk) => (
                      <th key={pk.key} className="p-3 font-medium text-center">
                        {pk.label}
                      </th>
                    ))}
                    <th className="p-3 font-medium text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {staffList.map((member) => (
                    <tr key={member.user_id}>
                      <td className="p-3">
                        <div className="font-semibold text-[#111827]">{member.name}</div>
                        <div className="text-[11px] text-[#6B7280]">
                          {member.email} · <span className="font-mono-id">{member.phone_masked}</span>
                        </div>
                      </td>
                      <td className="p-3">
                        <span
                          className={`qb-badge uppercase ${
                            member.role === "admin"
                              ? "bg-[#14532D] text-white"
                              : "bg-[#DBEAFE] text-[#1E40AF]"
                          }`}
                        >
                          {member.role}
                        </span>
                      </td>
                      {PERM_KEYS.map((pk) => (
                        <td key={pk.key} className="p-3 text-center">
                          <input
                            type="checkbox"
                            disabled={member.role === "admin"}
                            checked={member.role === "admin" ? true : member.permissions[pk.key]}
                            onChange={() => void handleToggleStaffPerm(member, pk.key)}
                            className="accent-[#14532D] w-4 h-4 cursor-pointer disabled:cursor-not-allowed"
                          />
                        </td>
                      ))}
                      <td className="p-3 text-right">
                        {member.role === "admin" ? (
                          <span className="qb-badge bg-[#DCFCE7] text-[#166534]">
                            <Shield className="w-3 h-3" />
                            Protected
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => void handleToggleStaffActive(member)}
                            className={`qb-badge cursor-pointer ${
                              member.active
                                ? "bg-[#DCFCE7] text-[#166534]"
                                : "bg-[#FEE2E2] text-[#991B1B]"
                            }`}
                          >
                            {member.active ? "Active (Click to suspend)" : "Suspended (Click to activate)"}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {/* TAB 2: PRODUCT CATALOG CRUD */}
        {activeTab === "products" && (
          <div className="space-y-6">
            <section className="qb-card p-5 space-y-3">
              <h2 className="font-display font-semibold text-sm">Add New Catalog Product</h2>
              <form onSubmit={handleCreateProduct} className="grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
                <div>
                  <label className="block text-[11px] font-medium text-[#374151] mb-1">SKU</label>
                  <input
                    type="text"
                    required
                    value={newSku}
                    onChange={(e) => setNewSku(e.target.value)}
                    placeholder="G-207"
                    className="qb-input font-mono-id"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-[11px] font-medium text-[#374151] mb-1">Product Name</label>
                  <input
                    type="text"
                    required
                    value={newName}
                    onChange={(e) => setNewName(e.target.value)}
                    placeholder="Organic Chakki Atta (5 kg)"
                    className="qb-input"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-[#374151] mb-1">Category</label>
                  <select
                    value={newCategory}
                    onChange={(e) => setNewCategory(e.target.value as Product["category"])}
                    className="qb-input"
                  >
                    <option value="fresh">fresh</option>
                    <option value="grocery">grocery</option>
                    <option value="household">household</option>
                    <option value="electronics">electronics</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-[#374151] mb-1">Price (Rs)</label>
                  <input
                    type="number"
                    min={1}
                    required
                    value={newPrice}
                    onChange={(e) => setNewPrice(e.target.value)}
                    className="qb-input tabular-nums"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <label className="inline-flex items-center gap-1 text-xs cursor-pointer">
                    <input
                      type="checkbox"
                      checked={newInStock}
                      onChange={(e) => setNewInStock(e.target.checked)}
                      className="accent-[#14532D]"
                    />
                    In Stock
                  </label>
                  <button type="submit" className="qb-btn-primary text-xs flex-1">
                    <Plus className="w-3.5 h-3.5" />
                    Add
                  </button>
                </div>
              </form>
            </section>

            <section className="qb-card overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left border-b border-[#E5E7EB] bg-[#FAF9F6] text-[#6B7280]">
                    <th className="p-3 font-medium">SKU</th>
                    <th className="p-3 font-medium">Name</th>
                    <th className="p-3 font-medium">Category</th>
                    <th className="p-3 font-medium">Price (Rs)</th>
                    <th className="p-3 font-medium text-right">Stock</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {products.map((p) => {
                    const draft = priceDrafts[p.sku] ?? String(p.price);
                    return (
                      <tr key={p.sku}>
                        <td className="p-3 font-mono-id font-semibold">{p.sku}</td>
                        <td className="p-3 font-medium text-[#111827]">{p.name}</td>
                        <td className="p-3 capitalize">{p.category}</td>
                        <td className="p-3">
                          <div className="inline-flex items-center gap-1.5">
                            <input
                              type="number"
                              min={1}
                              value={draft}
                              onChange={(e) =>
                                setPriceDrafts((prev) => ({ ...prev, [p.sku]: e.target.value }))
                              }
                              className="qb-input py-1 px-2 w-24 tabular-nums text-xs"
                            />
                            {parseInt(draft, 10) !== p.price && (
                              <button
                                type="button"
                                onClick={() =>
                                  void handleUpdateProduct(p, {
                                    price: Math.max(1, parseInt(draft, 10) || p.price),
                                  })
                                }
                                className="qb-btn-primary py-1 px-2 text-[11px]"
                              >
                                Save
                              </button>
                            )}
                          </div>
                        </td>
                        <td className="p-3 text-right">
                          <button
                            type="button"
                            onClick={() => void handleUpdateProduct(p, { in_stock: !p.in_stock })}
                            className={`qb-badge cursor-pointer ${
                              p.in_stock
                                ? "bg-[#DCFCE7] text-[#166534]"
                                : "bg-[#FEE2E2] text-[#991B1B]"
                            }`}
                          >
                            {p.in_stock ? "In Stock" : "Out of Stock"}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {/* TAB 3: CUSTOMERS */}
        {activeTab === "customers" && (
          <section className="qb-card overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left border-b border-[#E5E7EB] bg-[#FAF9F6] text-[#6B7280]">
                  <th className="p-3 font-medium">User ID</th>
                  <th className="p-3 font-medium">Customer Name</th>
                  <th className="p-3 font-medium">Email</th>
                  <th className="p-3 font-medium">Masked Phone (R3)</th>
                  <th className="p-3 font-medium">Area</th>
                  <th className="p-3 font-medium text-right">Orders</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {customers.map((c) => (
                  <tr key={c.user_id}>
                    <td className="p-3 font-mono-id">{c.user_id}</td>
                    <td className="p-3 font-medium text-[#111827]">{c.name}</td>
                    <td className="p-3">{c.email}</td>
                    <td className="p-3 font-mono-id">{c.phone_masked}</td>
                    <td className="p-3">{c.area}</td>
                    <td className="p-3 text-right tabular-nums font-semibold">
                      {c.order_count ?? 0}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {/* TAB 4: STAFF AUDIT LOG & COPILOT GUARDRAIL SUMMARY */}
        {activeTab === "audit" && (
          <div className="space-y-6">
            {copilotSummary && (
              <section className="space-y-2">
                <h2 className="font-display font-semibold text-sm">
                  AI Copilot Guardrail & Log Telemetry (L7)
                </h2>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2.5">
                  {Object.entries(copilotSummary).map(([key, val]) => (
                    <div key={key} className="qb-card p-3 bg-white">
                      <p className="text-[11px] text-[#6B7280] font-mono-id truncate">{key}</p>
                      <p className="font-display font-bold text-lg tabular-nums text-[#111827] mt-0.5">
                        {val}
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}

            <section className="qb-card overflow-x-auto">
              <div className="px-4 py-3 border-b border-[#E5E7EB] bg-[#FAF9F6]">
                <h2 className="font-display font-semibold text-xs uppercase tracking-wider text-[#4B5563]">
                  Immutable Staff & Admin Action Audit Log ({auditLogs.length})
                </h2>
              </div>
              {auditLogs.length === 0 ? (
                <div className="p-5 text-xs text-[#6B7280]">
                  No staff or admin mutations recorded in this session yet. Try approving a refund, adding a product, or toggling a staff permission.
                </div>
              ) : (
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-left border-b border-[#E5E7EB] text-[#6B7280]">
                      <th className="p-3 font-medium">Audit ID</th>
                      <th className="p-3 font-medium">Timestamp</th>
                      <th className="p-3 font-medium">Actor</th>
                      <th className="p-3 font-medium">Action</th>
                      <th className="p-3 font-medium">Target</th>
                      <th className="p-3 font-medium">Details (PII-Masked)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {auditLogs.map((log) => (
                      <tr key={log.audit_id}>
                        <td className="p-3 font-mono-id font-semibold">{log.audit_id}</td>
                        <td className="p-3 font-mono-id text-[#6B7280]">{log.time}</td>
                        <td className="p-3">
                          <span className="font-medium">{log.actor_email}</span>{" "}
                          <span className="qb-badge bg-[#F3F4F6] text-[#374151] uppercase ml-1">
                            {log.actor_role}
                          </span>
                        </td>
                        <td className="p-3 font-mono-id text-[#14532D] font-medium">{log.action}</td>
                        <td className="p-3 font-mono-id">{log.target_id}</td>
                        <td className="p-3 font-mono-id text-[11px] text-[#4B5563]">
                          {JSON.stringify(log.details)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </div>
        )}

        {/* TAB 5: STORE SETTINGS */}
        {activeTab === "settings" && settings && (
          <section className="qb-card p-5 max-w-xl">
            <form onSubmit={handleSaveSettings} className="space-y-3.5">
              <h2 className="font-display font-semibold text-sm">
                Operational Thresholds & Storefront Banner
              </h2>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Free Delivery Threshold (Rs)
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={settings.free_delivery_threshold}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        free_delivery_threshold: parseInt(e.target.value, 10) || 0,
                      })
                    }
                    className="qb-input tabular-nums"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Standard Delivery Fee (Rs)
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={settings.delivery_fee}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        delivery_fee: parseInt(e.target.value, 10) || 0,
                      })
                    }
                    className="qb-input tabular-nums"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Delivery Hours
                  </label>
                  <input
                    type="text"
                    value={settings.delivery_hours}
                    onChange={(e) =>
                      setSettings({ ...settings, delivery_hours: e.target.value })
                    }
                    className="qb-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Support Hours
                  </label>
                  <input
                    type="text"
                    value={settings.support_hours}
                    onChange={(e) =>
                      setSettings({ ...settings, support_hours: e.target.value })
                    }
                    className="qb-input"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-[#374151] mb-1">
                  Top Storefront Announcement
                </label>
                <input
                  type="text"
                  value={settings.announcement}
                  onChange={(e) => setSettings({ ...settings, announcement: e.target.value })}
                  className="qb-input"
                />
              </div>

              <button type="submit" className="qb-btn-primary text-xs">
                <Save className="w-3.5 h-3.5" />
                Save Store Settings
              </button>
            </form>
          </section>
        )}
      </div>
    </OpsShell>
  );
}
