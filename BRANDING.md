# QuickBasket Brand & UI Design System (`BRANDING.md`)

QuickBasket is a fast-moving Karachi online grocery and home essentials store. The visual identity combines **tactile market freshness** on the Customer Storefront with **high-density operational clarity** on the Staff Desk and Admin Control Panel.

---

## 1. Anti-AI-Slop Rules (Strict)

1. **No purple/indigo/cyan neon gradients** anywhere in backgrounds, buttons, borders, or text.
2. **No glassmorphism blur soup** or floating glowing orbs. Surfaces use solid warm stone, crisp white, and 1px hairline borders.
3. **No fake marketing filler or generic stock hero banners.** The storefront leads immediately with real Karachi delivery info (9:00 AM–9:00 PM, free delivery ≥ Rs 5,000), category tabs, search, and live product grid.
4. **No oversized bubbly cards in operational views.** Staff and Admin panels use compact, scannable tables, inline status pills, monospace IDs (`QB-1001`, `RF-0001`, `T-0001`), and right-aligned tabular currency (`Rs 3,020`).
5. **No decorative emojis as UI icons.** Use crisp 1.75px stroke SVG icons (Lucide) with clear text labels.

---

## 2. Color Tokens

### Brand & Accent Palette
| Token | Hex | Usage |
|---|---|---|
| `--qb-primary` | `#14532D` | Primary actions, active nav indicator, brand header mark (Deep Karachi Herb Green) |
| `--qb-primary-hover` | `#166534` | Hover state for primary buttons |
| `--qb-primary-soft` | `#DCFCE7` | Subtle active pill background, "In Stock" / "Delivered" badge fill |
| `--qb-accent` | `#D97706` | Warm Saffron/Mango accent for cart badge, pending refund alert, same-day fresh tag |
| `--qb-accent-soft` | `#FEF3C7` | Soft amber fill for `pending_approval` and `out_for_delivery` |

### Neutral Surfaces & Ink
| Token | Hex | Usage |
|---|---|---|
| `--qb-bg` | `#FAF9F6` | Customer storefront warm alabaster canvas |
| `--qb-bg-ops` | `#F4F5F4` | Staff & Admin console neutral stone canvas |
| `--qb-surface` | `#FFFFFF` | Cards, tables, drawers, chat panel |
| `--qb-border` | `#E5E7EB` | Hairline structural borders (`1px solid`) |
| `--qb-border-strong` | `#D1D5DB` | Form inputs, focused table dividers |
| `--qb-ink` | `#111827` | Primary headings and body copy |
| `--qb-ink-muted` | `#4B5563` | Secondary metadata, timestamps, descriptions |
| `--qb-ink-subtle` | `#6B7280` | Placeholders, disabled labels |

### Semantic & Guardrail States
| State | Text / Border | Fill | Usage |
|---|---|---|---|
| **Success / Approved** | `#166534` | `#DCFCE7` | Delivered orders, `RF-XXXX` approved refunds, in-stock items |
| **Warning / HITL Hold** | `#92400E` | `#FEF3C7` | Refund waiting for staff approval (`G8`), `high` priority ticket |
| **Danger / Blocked** | `#991B1B` | `#FEE2E2` | `urgent` safety ticket, rejected refund, `guardrail_blocked`, out-of-stock |
| **Info / Order Active** | `#1E40AF` | `#DBEAFE` | `placed`, `packed`, `normal` priority ticket |

---

## 3. Typography & Number Formatting

- **Display / Headings:** `'Plus Jakarta Sans'`, system-ui, sans-serif — weights `600` and `700`, tight tracking (`-0.02em`).
- **Body / UI Controls:** `'Inter'`, system-ui, sans-serif — weights `400` and `500`, line-height `1.5`.
- **IDs, SKUs, & Logs:** `'JetBrains Mono'`, ui-monospace, monospace — used for `QB-1001`, `F-102`, `RF-0001`, `T-0001`, masked phones (`0300-*****67`), and JSONL audit lines.
- **Currency & Quantities:** Always enable `font-variant-numeric: tabular-nums`. Format Pakistani Rupees cleanly as `Rs 260` or `Rs 6,500` (never `$` or trailing `.00` for integer prices).

---

## 4. Layout & Three Distinct Role Experiences

### A. Customer Storefront & Cart (`/`, `/cart`, `/orders`, `/support`)
- **Top Utility Strip:** Delivery hours (`Karachi · 9:00 AM – 9:00 PM`), Free delivery threshold progress (`Free delivery on orders ≥ Rs 5,000`, otherwise `Rs 150`), Account menu, and Cart trigger with live item count & subtotal.
- **Catalog Grid:** Filter pills (`All`, `Fresh`, `Grocery`, `Household`, `Electronics`) + instant search by name or SKU. Product cards show category tag (`Same-day` on `fresh`), SKU in subtle monospace, clear price, stock badge, and inline `+ Add` / `- 1 +` stepper.
- **Cart & Checkout Drawer/Page:** Itemized lines (`qty × price`), automatic delivery fee calculation (`Rs 0` if subtotal ≥ `5000`, else `Rs 150`), Karachi area selector (Gulshan-e-Iqbal, Clifton, DHA, North Nazimabad, PECHS, etc.), delivery note input (with privacy notice), and Cash/Card-on-Delivery confirmation creating a real `QB-XXXX` order.
- **Order History & Support Copilot:** Customers view their own orders, see refund eligibility rules transparently, and chat with the QuickBasket AI Copilot in a docked drawer or full `/support` view. Tool steps render as calm inline activity chips (`Checking order QB-1001...`), never raw JSON dumps.

### B. Staff Operations & Support Desk (`/staff`)
- **Left Rail Navigation:** `Pending Refunds (HITL)`, `Tickets & Triage`, `Orders`, `Catalog Stock` (shown based on staff permissions), `Copilot Sandbox`.
- **HITL Refund Approval Card (`G8`):** Shows Order ID, masked customer phone, item SKU/name, refund amount, delivery date vs. policy window, and two explicit actions: **Approve Refund** or **Reject Refund** with a required reason input.
- **Ticket Triage Bar (`R19`–`R23`):** Paste or view incoming English / Urdu / Roman Urdu messages with structured badges for Category, Priority (`urgent` highlighted in crimson if safety words match), Language, and `Needs Human` flag.

### C. Admin Control Panel (`/admin`)
- **Everything in Staff**, plus three dedicated administrative modules:
  1. **Team & Roles (`/admin/staff`):** Create staff accounts, assign granular permissions (`can_approve_refunds`, `can_manage_products`, `can_manage_orders`, `can_manage_tickets`), suspend/reactivate staff.
  2. **Product Catalog CRUD (`/admin/products`):** Add new products (SKU, name, category, price, stock toggle), edit prices/stock inline.
  3. **Audit & Safety Logs (`/admin/logs`):** Two-tab view — **Staff Action Audit Log** (who approved/rejected which refund, who edited which product/staff role, when) and **AI Copilot Guardrail Summary** (`L7`/`L8` counters + masked JSONL stream).

---

## 5. Component & Spacing Standards

- **Border Radius:** `6px` for inputs, badges, and buttons; `10px` for cards and modals; `0px` for data table rows.
- **Elevation:** Flat `1px solid var(--qb-border)` by default; `0 4px 12px rgba(17, 24, 39, 0.06)` only on slide-over cart drawer and modals.
- **Forms & Validation:** Inline field errors directly below inputs in `#991B1B`; clear disabled states during async requests; zero browser `alert()` popups.
- **Privacy by Design:** Customer phones in Staff/Admin views always render masked (`0300-*****67`), delivery notes always pass through `mask_pii()`, and API keys never leave the server.
