export interface StaffPermissions {
  can_approve_refunds: boolean;
  can_manage_orders: boolean;
  can_manage_tickets: boolean;
  can_manage_products: boolean;
}

export interface UserPublic {
  user_id: string;
  name: string;
  email: string;
  phone_masked: string;
  area: string;
  role: "customer" | "staff" | "admin";
  active: boolean;
  permissions: StaffPermissions;
  order_count?: number;
}

export interface Product {
  sku: string;
  name: string;
  category: "fresh" | "grocery" | "household" | "electronics";
  price: number;
  in_stock: boolean;
}

export interface StoreSettings {
  free_delivery_threshold: number;
  delivery_fee: number;
  delivery_hours: string;
  support_hours: string;
  announcement: string;
}

export interface CartItem extends Product {
  qty: number;
  line_total: number;
}

export interface CartState {
  items: CartItem[];
  subtotal: number;
  delivery_fee: number;
  free_delivery_threshold: number;
  amount_to_free_delivery: number;
  total: number;
}

export interface OrderItem {
  sku: string;
  name: string;
  category: string;
  qty: number;
  price: number;
  line_total: number;
  refund?: {
    refund_id: string;
    reason: string;
    amount: number;
  } | null;
}

export interface OrderRecord {
  order_id: string;
  customer_name: string;
  phone: string;
  area: string;
  note: string;
  status: "placed" | "packed" | "out_for_delivery" | "delivered" | "cancelled";
  placed_on: string;
  delivered_on: string | null;
  items: OrderItem[];
  delivery_fee: number;
  total: number;
  payment_method?: string;
}

export interface PendingRefundAction {
  tool: string;
  args: {
    order_id?: string;
    sku?: string;
    reason?: string;
  };
}

export interface PendingRefundThread {
  thread_id: string;
  customer_email: string;
  requests: PendingRefundAction[];
}

export interface TicketRecord {
  ticket_id: string;
  summary: string;
  category: string;
  priority: "low" | "normal" | "high" | "urgent";
  order_id: string | null;
  status?: "open" | "solved";
  created_by_email?: string;
  resolved_by?: string | null;
}

export interface RefundRecord {
  refund_id: string;
  order_id: string;
  sku: string;
  reason: string;
  amount: number;
}

export interface TicketTriageResult {
  category: string;
  priority: "low" | "normal" | "high" | "urgent";
  language: string;
  order_id: string | null;
  summary: string;
  needs_human: boolean;
}

export interface AuditLogEntry {
  audit_id: string;
  time: string;
  actor_id: string;
  actor_email: string;
  actor_role: string;
  action: string;
  target_id: string;
  details: Record<string, unknown>;
}

export interface LogSummary {
  messages_in: number;
  messages_out: number;
  tool_calls: number;
  tool_errors: number;
  blocked: number;
  refunds_approved: number;
  refunds_rejected: number;
  errors: number;
}

export class ApiClientError extends Error {
  status: number;
  retryAfterSeconds?: number;

  constructor(message: string, status: number, retryAfterSeconds?: number) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

const TOKEN_STORAGE_KEY = "qb_auth_token_v1";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function formatRs(amount: number): string {
  return `Rs ${Math.round(amount).toLocaleString("en-PK")}`;
}

export async function qbApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const cleanPath = endpoint.replace(/^\/+/, "");
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  const token = getStoredToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`/api/qb/${cleanPath}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  const retryHeader = res.headers.get("Retry-After");
  const retryAfterSeconds = retryHeader ? parseInt(retryHeader, 10) : undefined;

  let payload: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = { detail: text };
    }
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    if (typeof payload === "object" && payload !== null && "detail" in payload) {
      const rawDetail = (payload as { detail: unknown }).detail;
      if (typeof rawDetail === "string") {
        detail = rawDetail;
      } else if (Array.isArray(rawDetail)) {
        detail = rawDetail
          .map((item) => {
            if (typeof item === "string") return item;
            if (typeof item === "object" && item !== null) {
              const obj = item as { loc?: unknown[]; msg?: string };
              const field = Array.isArray(obj.loc)
                ? obj.loc.filter((p) => p !== "body").join(".")
                : "";
              return field && obj.msg ? `${field}: ${obj.msg}` : obj.msg || JSON.stringify(item);
            }
            return String(item);
          })
          .join("; ");
      } else if (rawDetail !== null && rawDetail !== undefined) {
        detail = JSON.stringify(rawDetail);
      }
    }
    throw new ApiClientError(detail, res.status, retryAfterSeconds);
  }

  return payload as T;
}
