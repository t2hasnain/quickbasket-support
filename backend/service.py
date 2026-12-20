"""Commerce, RBAC, Cart/Checkout, Catalog CRUD, and PII-masked Staff Audit Log service."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import httpx
from fastapi import HTTPException

from backend.auth import hash_password, verify_password
from backend.schemas import (
    CheckoutRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    SignupRequest,
    StaffCreateRequest,
    StaffPermissions,
    StaffUpdateRequest,
    StoreSettingsModel,
    UserPublic,
)
from copilot.logs import _mask_value
from copilot.safety import mask_pii
from copilot.store import Store, _mask_phone, normalize_order_id

_EMAIL_CHECK_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class SupabaseRestMirror:
    """Supabase PostgREST repository using server-only SUPABASE_SERVICE_ROLE_KEY."""

    def __init__(self, supabase_url: str, service_role_key: str) -> None:
        self.base_url = f"{supabase_url.rstrip('/')}/rest/v1"
        self.headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        }

    def select_all(self, table: str) -> list[dict[str, Any]]:
        try:
            resp = httpx.get(
                f"{self.base_url}/{table}",
                headers=self.headers,
                params={"select": "*"},
                timeout=10.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data if isinstance(data, list) else []
            print(f"[Supabase WARN] SELECT {table} failed ({resp.status_code}): {resp.text[:200]}")
        except Exception as exc:
            print(f"[Supabase WARN] SELECT {table} error: {exc}")
        return []

    def upsert(self, table: str, payload: dict[str, Any] | list[dict[str, Any]]) -> bool:
        try:
            resp = httpx.post(
                f"{self.base_url}/{table}",
                headers=self.headers,
                json=payload,
                timeout=10.0,
            )
            if resp.status_code in {200, 201, 204}:
                return True
            print(f"[Supabase WARN] UPSERT {table} failed ({resp.status_code}): {resp.text[:200]}")
        except Exception as exc:
            print(f"[Supabase WARN] UPSERT {table} error: {exc}")
        return False


class CommerceService:
    """Manages accounts, staff permissions, carts, checkout, catalog CRUD, and audit logs."""

    def __init__(self, store: Store, mirror: SupabaseRestMirror | None = None) -> None:
        self.store = store
        self.mirror = mirror
        self._users_by_id: dict[str, dict[str, Any]] = {}
        self._users_by_email: dict[str, dict[str, Any]] = {}
        self._carts: dict[str, dict[str, int]] = {}
        self._order_owners: dict[str, str] = {}
        self._checkout_idempotency: dict[tuple[str, str], dict[str, Any]] = {}
        self._audit_logs: list[dict[str, Any]] = []
        self._settings = StoreSettingsModel()

        self._seed_defaults()
        if self.mirror:
            self._sync_with_supabase()

    def _sync_with_supabase(self) -> None:
        """Load persisted rows from Supabase, seeding starter data if tables are empty."""
        assert self.mirror is not None

        # 1. Users (qb_users)
        sb_users = self.mirror.select_all("qb_users")
        if sb_users:
            self._users_by_id.clear()
            self._users_by_email.clear()
            for u in sb_users:
                perms = u.get("permissions") or StaffPermissions().model_dump()
                user_rec = {
                    "user_id": u["user_id"],
                    "name": u["name"],
                    "email": u["email"],
                    "phone": u.get("phone", ""),
                    "area": u.get("area", "Karachi"),
                    "password_hash": u["password_hash"],
                    "role": u["role"],
                    "active": bool(u.get("active", True)),
                    "permissions": perms,
                }
                self._users_by_id[user_rec["user_id"]] = user_rec
                self._users_by_email[user_rec["email"].lower()] = user_rec
        else:
            self.mirror.upsert("qb_users", list(self._users_by_id.values()))

        # 2. Products (qb_products)
        sb_products = self.mirror.select_all("qb_products")
        if sb_products:
            self.store._products = [
                {
                    "sku": p["sku"],
                    "name": p["name"],
                    "category": p["category"],
                    "price": int(p["price"]),
                    "in_stock": bool(p.get("in_stock", True)),
                }
                for p in sb_products
            ]
            self.store._products_by_sku = {
                p["sku"].lower(): p for p in self.store._products
            }
        else:
            self.mirror.upsert("qb_products", list(self.store._products))

        # 3. Orders (qb_orders)
        sb_orders = self.mirror.select_all("qb_orders")
        if sb_orders:
            self.store._orders.clear()
            self._order_owners.clear()
            for o in sb_orders:
                raw_order = {
                    "order_id": o["order_id"],
                    "customer_name": o["customer_name"],
                    "phone": o["phone"],
                    "area": o["area"],
                    "note": o.get("note", ""),
                    "status": o["status"],
                    "placed_on": o["placed_on"],
                    "delivered_on": o.get("delivered_on"),
                    "items": list(o.get("items") or []),
                    "delivery_fee": int(o.get("delivery_fee", 150)),
                    "total": int(o["total"]),
                    "payment_method": o.get("payment_method", "cod"),
                }
                self.store._orders[raw_order["order_id"]] = raw_order
                if o.get("user_id"):
                    self._order_owners[raw_order["order_id"]] = o["user_id"]
        else:
            seed_orders = [
                {
                    "order_id": o["order_id"],
                    "user_id": self._order_owners.get(o["order_id"]),
                    "customer_name": o["customer_name"],
                    "phone": o["phone"],
                    "area": o["area"],
                    "note": o.get("note", ""),
                    "status": o["status"],
                    "placed_on": o["placed_on"],
                    "delivered_on": o.get("delivered_on"),
                    "items": o.get("items", []),
                    "delivery_fee": int(o.get("delivery_fee", 150)),
                    "total": int(o["total"]),
                    "payment_method": o.get("payment_method", "cod"),
                }
                for o in self.store._orders.values()
            ]
            if seed_orders:
                self.mirror.upsert("qb_orders", seed_orders)

        # 4. Settings (qb_settings)
        sb_settings = self.mirror.select_all("qb_settings")
        if sb_settings:
            row = sb_settings[0]
            self._settings = StoreSettingsModel(
                free_delivery_threshold=int(row.get("free_delivery_threshold", 5000)),
                delivery_fee=int(row.get("delivery_fee", 150)),
                delivery_hours=row.get("delivery_hours", "9:00 AM – 9:00 PM"),
                support_hours=row.get("support_hours", "9:00 AM – 11:00 PM"),
                announcement=row.get(
                    "announcement",
                    "Same-day delivery on all Fresh items across Karachi.",
                ),
            )
        else:
            self.mirror.upsert("qb_settings", {"id": 1, **self._settings.model_dump()})

        # 5. Audit Logs (qb_audit_logs)
        sb_logs = self.mirror.select_all("qb_audit_logs")
        if sb_logs:
            self._audit_logs = sorted(sb_logs, key=lambda x: x.get("audit_id", ""))

    def _seed_defaults(self) -> None:
        all_perms = {
            "can_approve_refunds": True,
            "can_manage_orders": True,
            "can_manage_tickets": True,
            "can_manage_products": True,
        }
        staff_perms = {
            "can_approve_refunds": True,
            "can_manage_orders": True,
            "can_manage_tickets": True,
            "can_manage_products": False,
        }
        no_perms = {
            "can_approve_refunds": False,
            "can_manage_orders": False,
            "can_manage_tickets": False,
            "can_manage_products": False,
        }
        seeds = [
            {
                "user_id": "U-0001",
                "name": "Hasnain Iqbal (Admin)",
                "email": "admin@quickbasket.pk",
                "phone": "0335-6916802",
                "area": "Clifton",
                "password_hash": hash_password("AdminPassword123!"),
                "role": "admin",
                "active": True,
                "permissions": all_perms,
            },
            {
                "user_id": "U-0002",
                "name": "Sara Khan (Support Desk)",
                "email": "staff@quickbasket.pk",
                "phone": "0300-4455667",
                "area": "PECHS",
                "password_hash": hash_password("StaffPassword123!"),
                "role": "staff",
                "active": True,
                "permissions": staff_perms,
            },
            {
                "user_id": "U-0003",
                "name": "Ayesha Siddiqui",
                "email": "customer@quickbasket.pk",
                "phone": "0300-1234567",
                "area": "Gulshan-e-Iqbal",
                "password_hash": hash_password("CustomerPassword123!"),
                "role": "customer",
                "active": True,
                "permissions": no_perms,
            },
        ]
        for u in seeds:
            self._users_by_id[u["user_id"]] = u
            self._users_by_email[u["email"].lower()] = u

        # Link sample orders to demo customer U-0003 for rich order history
        for oid in ("QB-1001", "QB-1003", "QB-1005"):
            if oid in self.store._orders:
                self._order_owners[oid] = "U-0003"

    def to_public_user(self, u: dict[str, Any]) -> UserPublic:
        return UserPublic(
            user_id=u["user_id"],
            name=u["name"],
            email=u["email"],
            phone_masked=_mask_phone(u.get("phone", "")),
            area=u.get("area", "Karachi"),
            role=u["role"],
            active=u["active"],
            permissions=StaffPermissions(**u["permissions"]),
        )

    def record_audit(
        self,
        actor: dict[str, Any],
        action: str,
        target_id: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        entry = {
            "audit_id": f"AUD-{len(self._audit_logs) + 1:04d}",
            "time": datetime.now().isoformat(timespec="seconds"),
            "actor_id": actor.get("user_id", "system"),
            "actor_email": actor.get("email", "system"),
            "actor_role": actor.get("role", "system"),
            "action": action,
            "target_id": target_id,
            "details": _mask_value(details or {}),
        }
        self._audit_logs.append(entry)
        if self.mirror:
            self.mirror.upsert("qb_audit_logs", entry)
        return entry

    # --- Auth & Users ---
    def signup_customer(self, req: SignupRequest) -> dict[str, Any]:
        email = req.email.strip().lower()
        if not _EMAIL_CHECK_RE.match(email):
            raise HTTPException(status_code=400, detail="Invalid email format.")
        if email in self._users_by_email:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")

        uid = f"U-{len(self._users_by_id) + 1:04d}"
        user = {
            "user_id": uid,
            "name": req.name.strip(),
            "email": email,
            "phone": req.phone.strip(),
            "area": req.area.strip(),
            "password_hash": hash_password(req.password),
            "role": "customer",
            "active": True,
            "permissions": StaffPermissions().model_dump(),
        }
        self._users_by_id[uid] = user
        self._users_by_email[email] = user
        if self.mirror:
            self.mirror.upsert("qb_users", user)
        return user

    def authenticate(self, email: str, password: str) -> dict[str, Any] | None:
        u = self._users_by_email.get((email or "").strip().lower())
        if not u or not verify_password(password, u["password_hash"]):
            return None
        if not u.get("active", True):
            raise HTTPException(status_code=403, detail="This account has been suspended.")
        return u

    def get_active_user(self, user_id: str, email: str = "") -> dict[str, Any]:
        u = self._users_by_id.get(user_id) or self._users_by_email.get(email.lower())
        if not u and self.mirror:
            self._sync_with_supabase()
            u = self._users_by_id.get(user_id) or self._users_by_email.get(email.lower())
        if not u:
            raise HTTPException(status_code=401, detail="User account not found.")
        if not u.get("active", True):
            raise HTTPException(status_code=403, detail="Account is suspended.")
        return u

    # --- Staff Management (Admin) ---
    def list_staff(self) -> list[UserPublic]:
        return [
            self.to_public_user(u)
            for u in self._users_by_id.values()
            if u["role"] in {"staff", "admin"}
        ]

    def list_customers(self) -> list[dict[str, Any]]:
        customers = []
        for u in self._users_by_id.values():
            if u["role"] == "customer":
                order_count = sum(1 for owner in self._order_owners.values() if owner == u["user_id"])
                customers.append(
                    {
                        **self.to_public_user(u).model_dump(),
                        "order_count": order_count,
                    }
                )
        return customers

    def create_staff(self, req: StaffCreateRequest, actor: dict[str, Any]) -> UserPublic:
        email = req.email.strip().lower()
        if not _EMAIL_CHECK_RE.match(email):
            raise HTTPException(status_code=400, detail="Invalid email format.")
        if email in self._users_by_email:
            raise HTTPException(status_code=409, detail="Email already registered.")

        uid = f"U-{len(self._users_by_id) + 1:04d}"
        user = {
            "user_id": uid,
            "name": req.name.strip(),
            "email": email,
            "phone": req.phone.strip(),
            "area": "Karachi HQ",
            "password_hash": hash_password(req.password),
            "role": "staff",
            "active": True,
            "permissions": req.permissions.model_dump(),
        }
        self._users_by_id[uid] = user
        self._users_by_email[email] = user
        if self.mirror:
            self.mirror.upsert("qb_users", user)
        self.record_audit(
            actor,
            "staff.create",
            uid,
            {"email": email, "permissions": user["permissions"]},
        )
        return self.to_public_user(user)

    def update_staff(self, user_id: str, req: StaffUpdateRequest, actor: dict[str, Any]) -> UserPublic:
        u = self._users_by_id.get(user_id)
        if not u or u["role"] != "staff":
            raise HTTPException(status_code=404, detail="Staff member not found.")
        changes: dict[str, Any] = {}
        if req.name is not None:
            u["name"] = req.name.strip()
            changes["name"] = u["name"]
        if req.active is not None:
            u["active"] = req.active
            changes["active"] = req.active
        if req.permissions is not None:
            u["permissions"] = req.permissions.model_dump()
            changes["permissions"] = u["permissions"]
        if self.mirror:
            self.mirror.upsert("qb_users", u)
        self.record_audit(actor, "staff.update", user_id, changes)
        return self.to_public_user(u)

    # --- Catalog CRUD ---
    def list_products(self, category: str | None = None, q: str | None = None) -> list[dict[str, Any]]:
        query = (q or "").strip().lower()
        cat = (category or "").strip().lower()
        out = []
        for p in self.store._products:
            if cat and cat != "all" and p["category"].lower() != cat:
                continue
            if query and query not in p["name"].lower() and query not in p["sku"].lower():
                continue
            out.append(dict(p))
        return out

    def create_product(self, req: ProductCreateRequest, actor: dict[str, Any]) -> dict[str, Any]:
        sku_clean = req.sku.strip().upper()
        if sku_clean.lower() in self.store._products_by_sku:
            raise HTTPException(status_code=409, detail=f"Product SKU {sku_clean} already exists.")
        prod = {
            "sku": sku_clean,
            "name": req.name.strip(),
            "category": req.category,
            "price": req.price,
            "in_stock": req.in_stock,
        }
        self.store._products.append(prod)
        self.store._products_by_sku[sku_clean.lower()] = prod
        if self.mirror:
            self.mirror.upsert("qb_products", prod)
        self.record_audit(actor, "product.create", sku_clean, prod)
        return dict(prod)

    def update_product(self, sku: str, req: ProductUpdateRequest, actor: dict[str, Any]) -> dict[str, Any]:
        prod = self.store._products_by_sku.get(sku.strip().lower())
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product {sku} not found.")
        changes: dict[str, Any] = {}
        if req.name is not None:
            prod["name"] = req.name.strip()
            changes["name"] = prod["name"]
        if req.category is not None:
            prod["category"] = req.category
            changes["category"] = req.category
        if req.price is not None:
            prod["price"] = req.price
            changes["price"] = req.price
        if req.in_stock is not None:
            prod["in_stock"] = req.in_stock
            changes["in_stock"] = req.in_stock
        if self.mirror:
            self.mirror.upsert("qb_products", prod)
        self.record_audit(actor, "product.update", prod["sku"], changes)
        return dict(prod)

    # --- Cart & Checkout ---
    def get_cart(self, user_id: str) -> dict[str, Any]:
        raw_cart = self._carts.get(user_id, {})
        items = []
        subtotal = 0
        for sku_lower, qty in list(raw_cart.items()):
            prod = self.store._products_by_sku.get(sku_lower)
            if not prod or qty <= 0:
                continue
            line_total = prod["price"] * qty
            subtotal += line_total
            items.append(
                {
                    "sku": prod["sku"],
                    "name": prod["name"],
                    "category": prod["category"],
                    "price": prod["price"],
                    "in_stock": prod["in_stock"],
                    "qty": qty,
                    "line_total": line_total,
                }
            )
        threshold = self._settings.free_delivery_threshold
        delivery_fee = 0 if (subtotal == 0 or subtotal >= threshold) else self._settings.delivery_fee
        return {
            "items": items,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "free_delivery_threshold": threshold,
            "amount_to_free_delivery": max(0, threshold - subtotal) if subtotal > 0 else threshold,
            "total": subtotal + delivery_fee,
        }

    def add_to_cart(self, user_id: str, sku: str, qty: int) -> dict[str, Any]:
        prod = self.store._products_by_sku.get(sku.strip().lower())
        if not prod:
            raise HTTPException(status_code=404, detail="Product SKU not found.")
        if not prod["in_stock"]:
            raise HTTPException(status_code=400, detail=f"{prod['name']} is currently out of stock.")
        cart = self._carts.setdefault(user_id, {})
        key = prod["sku"].lower()
        cart[key] = min(50, cart.get(key, 0) + qty)
        return self.get_cart(user_id)

    def set_cart_item_qty(self, user_id: str, sku: str, qty: int) -> dict[str, Any]:
        prod = self.store._products_by_sku.get(sku.strip().lower())
        if not prod:
            raise HTTPException(status_code=404, detail="Product SKU not found.")
        cart = self._carts.setdefault(user_id, {})
        key = prod["sku"].lower()
        if qty <= 0:
            cart.pop(key, None)
        else:
            if not prod["in_stock"]:
                raise HTTPException(status_code=400, detail=f"{prod['name']} is out of stock.")
            cart[key] = qty
        return self.get_cart(user_id)

    def clear_cart(self, user_id: str) -> dict[str, Any]:
        self._carts.pop(user_id, None)
        return self.get_cart(user_id)

    def checkout(self, user: dict[str, Any], req: CheckoutRequest) -> dict[str, Any]:
        uid = user["user_id"]
        if req.idempotency_key:
            cached = self._checkout_idempotency.get((uid, req.idempotency_key))
            if cached is not None:
                return cached

        cart = self.get_cart(uid)
        if not cart["items"]:
            raise HTTPException(status_code=400, detail="Your cart is empty.")

        for it in cart["items"]:
            prod = self.store._products_by_sku.get(it["sku"].lower())
            if not prod or not prod["in_stock"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Item {it['name']} just went out of stock. Please update your cart.",
                )

        existing_nums = [
            int(oid.split("-")[1])
            for oid in self.store._orders
            if oid.startswith("QB-") and oid.split("-")[1].isdigit()
        ]
        next_num = (max(existing_nums) + 1) if existing_nums else 1001
        order_id = f"QB-{next_num:04d}"

        raw_order = {
            "order_id": order_id,
            "customer_name": user["name"],
            "phone": user.get("phone", "0300-0000000"),
            "area": req.area.strip(),
            "note": mask_pii(req.note.strip()),
            "status": "placed",
            "placed_on": self.store._today.isoformat(),
            "delivered_on": None,
            "items": [
                {"sku": it["sku"], "qty": it["qty"], "price": it["price"]}
                for it in cart["items"]
            ],
            "delivery_fee": cart["delivery_fee"],
            "total": cart["total"],
            "payment_method": req.payment_method,
        }
        self.store._orders[order_id] = raw_order
        self._order_owners[order_id] = uid
        self._carts.pop(uid, None)

        if self.mirror:
            self.mirror.upsert("qb_orders", {**raw_order, "user_id": uid})

        masked_order = self.store.get_order(order_id)
        assert masked_order is not None
        masked_order["payment_method"] = req.payment_method
        if req.idempotency_key:
            self._checkout_idempotency[(uid, req.idempotency_key)] = masked_order
        return masked_order

    # --- Orders ---
    def list_customer_orders(self, user_id: str) -> list[dict[str, Any]]:
        if self.mirror:
            sb_orders = self.mirror.select_all("qb_orders")
            for o in sb_orders:
                oid = o["order_id"]
                if oid not in self.store._orders:
                    self.store._orders[oid] = {
                        "order_id": oid,
                        "customer_name": o["customer_name"],
                        "phone": o["phone"],
                        "area": o["area"],
                        "note": o.get("note", ""),
                        "status": o["status"],
                        "placed_on": o["placed_on"],
                        "delivered_on": o.get("delivered_on"),
                        "items": list(o.get("items") or []),
                        "delivery_fee": int(o.get("delivery_fee", 150)),
                        "total": int(o["total"]),
                        "payment_method": o.get("payment_method", "cod"),
                    }
                if o.get("user_id"):
                    self._order_owners[oid] = o["user_id"]

        refunded_pairs = {
            (r["order_id"], r["sku"].lower()): r for r in self.store.list_refunds()
        }
        orders = []
        for oid in sorted(self.store._orders.keys(), reverse=True):
            if self._order_owners.get(oid) == user_id:
                o = self.store.get_order(oid)
                if o:
                    for item in o["items"]:
                        rf = refunded_pairs.get((oid, item["sku"].lower()))
                        item["refund"] = rf
                    orders.append(o)
        return orders

    def list_all_orders(self) -> list[dict[str, Any]]:
        out = []
        for oid in sorted(self.store._orders.keys(), reverse=True):
            o = self.store.get_order(oid)
            if o:
                out.append(o)
        return out

    def update_order_status(
        self,
        order_id: str,
        new_status: str,
        actor: dict[str, Any],
    ) -> dict[str, Any]:
        norm = normalize_order_id(order_id)
        if not norm or norm not in self.store._orders:
            raise HTTPException(status_code=404, detail=f"Order {order_id} not found.")
        raw = self.store._orders[norm]
        old_status = raw["status"]
        raw["status"] = new_status
        if new_status == "delivered" and not raw.get("delivered_on"):
            raw["delivered_on"] = self.store._today.isoformat()
        if self.mirror:
            self.mirror.upsert("qb_orders", raw)
        self.record_audit(
            actor,
            "order.status_update",
            norm,
            {"from": old_status, "to": new_status},
        )
        res = self.store.get_order(norm)
        assert res is not None
        return res

    # --- Settings & Audit Logs ---
    def get_settings(self) -> StoreSettingsModel:
        return self._settings

    def update_settings(self, req: StoreSettingsModel, actor: dict[str, Any]) -> StoreSettingsModel:
        self._settings = req
        if self.mirror:
            self.mirror.upsert("qb_settings", {"id": 1, **req.model_dump()})
        self.record_audit(actor, "settings.update", "store_settings", req.model_dump())
        return self._settings

    def list_audit_logs(self) -> list[dict[str, Any]]:
        return list(reversed(self._audit_logs))
