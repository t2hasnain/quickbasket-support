-- QuickBasket Supabase Schema & Row-Level Security (backend/supabase_schema.sql)
-- Run in Supabase SQL Editor to persist profiles, products, carts, orders, settings, and staff audit logs.

create table if not exists public.qb_users (
  user_id text primary key,
  name text not null,
  email text unique not null,
  phone text not null default '',
  area text not null default 'Karachi',
  password_hash text not null,
  role text not null check (role in ('customer', 'staff', 'admin')),
  active boolean not null default true,
  permissions jsonb not null default '{"can_approve_refunds": false, "can_manage_orders": false, "can_manage_tickets": false, "can_manage_products": false}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.qb_products (
  sku text primary key,
  name text not null,
  category text not null check (category in ('fresh', 'grocery', 'household', 'electronics')),
  price integer not null check (price > 0),
  in_stock boolean not null default true,
  updated_at timestamptz not null default now()
);

create table if not exists public.qb_orders (
  order_id text primary key,
  user_id text references public.qb_users(user_id) on delete set null,
  customer_name text not null,
  phone text not null,
  area text not null,
  note text not null default '',
  status text not null check (status in ('placed', 'packed', 'out_for_delivery', 'delivered', 'cancelled')),
  placed_on text not null,
  delivered_on text,
  items jsonb not null,
  delivery_fee integer not null default 150,
  total integer not null,
  payment_method text not null default 'cod'
);

create table if not exists public.qb_audit_logs (
  audit_id text primary key,
  time text not null,
  actor_id text not null,
  actor_email text not null,
  actor_role text not null,
  action text not null,
  target_id text not null,
  details jsonb not null default '{}'::jsonb
);

create table if not exists public.qb_settings (
  id integer primary key default 1,
  free_delivery_threshold integer not null default 5000,
  delivery_fee integer not null default 150,
  delivery_hours text not null default '9:00 AM – 9:00 PM',
  support_hours text not null default '9:00 AM – 11:00 PM',
  announcement text not null default 'Same-day delivery on all Fresh items across Karachi.'
);

alter table public.qb_users enable row level security;
alter table public.qb_products enable row level security;
alter table public.qb_orders enable row level security;
alter table public.qb_audit_logs enable row level security;
alter table public.qb_settings enable row level security;

-- Public read access to product catalog & store settings; all writes and private tables go through FastAPI SUPABASE_SERVICE_ROLE_KEY
create policy "Public can read products" on public.qb_products for select using (true);
create policy "Public can read settings" on public.qb_settings for select using (true);
