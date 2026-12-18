-- =====================================================================
-- Despacho multirubro por WhatsApp · Esquema núcleo (Fase 1)
-- Postgres 15+ (Supabase). Usar un proyecto de Supabase NUEVO, separado de Fi.OS.
--
-- Principios que este archivo hace cumplir EN LA BASE (no solo en el código):
--   1. Dinero en enteros (unidades mínimas: centavos). Nunca float.
--   2. Precio del producto (del comercio) y tarifa de delivery viven en columnas
--      distintas y en "componentes" contables distintos: el producto JAMÁS puede
--      terminar en la cuenta de ganancia (lo impide un trigger, ver §7).
--   3. Contabilidad de partida doble, inmutable: cada asiento suma 0; correcciones
--      solo por asiento de reverso.
--   4. Estados del pedido solo cambian por fn_transition_order (tabla de
--      transiciones permitidas + guardas + bitácora).
--   5. Asignación de repartidor con bloqueo de fila: si dos aceptan a la vez,
--      gana uno y el otro recibe 'already_taken' (fn_claim_offer).
--   6. Dos monedas (DOP y USD). Cada asiento cuadra POR MONEDA; los cambios de
--      moneda pasan por la cuenta fx_position con la tasa congelada del momento.
--   7. El producto SIEMPRE se le debe al comercio al entregar; el pago al comercio
--      es un evento aparte (lo paga el repartidor antes/después, o el dueño transfiere).
-- =====================================================================

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------
-- 0. Tipos
-- ---------------------------------------------------------------------
do $$ begin
  create type order_kind as enum (
    'catalog',   -- menú/catálogo con precio fijo (comida, tiendas)
    'shopping',  -- lista de compras: precio final se conoce en caja (súper, farmacia)
    'errand',    -- mandado libre (pagar un recibo, comprar algo puntual)
    'parcel'     -- paquetería A→B, sin producto
  );
  create type order_status as enum (
    'draft','awaiting_customer_confirmation','confirmed','dispatching','no_rider',
    'assigned','at_pickup','picked_up','at_dropoff','delivered','failed_delivery',
    'closed','cancelled'
  );
  create type rider_status as enum (
    'off_shift','available','busy','paused','unconfirmed','suspended'
  );
  create type offer_status as enum ('sent','won','lost','rejected','expired','cancelled');
  create type actor_type as enum ('customer','rider','operator','owner','system','ai');
  create type incident_severity as enum ('info','warning','critical');
  create type incident_status as enum ('open','acknowledged','resolved','dismissed');
  create type ledger_account_type as enum (
    'rider_position',         -- saldo deudor = el repartidor le debe a la casa; acreedor = la casa le debe
    'merchant_payable',       -- saldo acreedor = la casa le debe al comercio
    'transfers_pending',      -- transferencias de clientes aún no conciliadas con el banco
    'house_cash',             -- efectivo físico de la casa
    'house_bank',             -- cuenta bancaria de la casa
    'owner_delivery_revenue', -- GANANCIA del dueño (solo su parte del delivery)
    'fx_position',            -- puente de cambio de moneda (USD recibidos que valen X DOP)
    'adjustments'             -- ajustes manuales del dueño (siempre con motivo)
  );
exception when duplicate_object then null; end $$;

-- ---------------------------------------------------------------------
-- 1. Administración (dueño / operadores) — usuarios de Supabase Auth
-- ---------------------------------------------------------------------
create table if not exists admin_users (
  user_id     uuid primary key,              -- auth.users.id
  role        text not null check (role in ('owner','operator')),
  display_name text not null,
  alert_wa_id text,                          -- WhatsApp personal para alarmas críticas
  created_at  timestamptz not null default now()
);

create or replace function is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from admin_users where user_id = auth.uid())
$$;

create table if not exists settings (
  key   text primary key,
  value jsonb not null,
  updated_at timestamptz not null default now()
);
insert into settings(key, value) values
  ('base_currency',            '"DOP"'),
  ('accepted_currencies',      '["DOP","USD"]'),
  ('offer_wave_sizes',         '[2,999]'),         -- flota pequeña: top 2, luego todos
  ('offer_ttl_seconds',        '45'),
  ('rider_stale_minutes',      '45'),
  ('price_stale_days',         '7'),
  ('stt_min_word_confidence',  '0.85'),
  ('critical_ack_sla_seconds', '180')
on conflict (key) do nothing;

-- ---------------------------------------------------------------------
-- 2. Rubros, comercios y catálogo
-- ---------------------------------------------------------------------
create table if not exists categories (
  id   text primary key,                     -- 'comida','farmacia','supermercado','mandados','paqueteria'
  name text not null,
  default_order_kind order_kind not null,
  requires_human_check boolean not null default false  -- p.ej. farmacia con receta
);
insert into categories values
  ('comida','Comida','catalog',false),
  ('farmacia','Farmacia','shopping',true),
  ('supermercado','Supermercado','shopping',false),
  ('mandados','Mandados','errand',false),
  ('paqueteria','Paquetería','parcel',false)
on conflict (id) do nothing;

create table if not exists merchants (
  id              uuid primary key default gen_random_uuid(),
  name            text not null,
  category_id     text not null references categories(id),
  phone           text,
  address_text    text,
  lat             double precision,
  lng             double precision,
  is_active       boolean not null default true,  -- "cadena activa"
  default_payer   text not null default 'rider' check (default_payer in ('rider','owner')), -- quién suele pagarle
  opening_hours   jsonb,                           -- {"mon":[["09:00","22:00"]],...}
  notes_for_rider text,
  created_at      timestamptz not null default now()
);

-- array_to_string no es IMMUTABLE; este envoltorio sí lo es para columnas generadas
create or replace function immutable_join(text[]) returns text
language sql immutable parallel safe as $$ select array_to_string($1, ' ') $$;

create table if not exists catalog_items (
  id               uuid primary key default gen_random_uuid(),
  merchant_id      uuid not null references merchants(id) on delete cascade,
  sku              text,
  name             text not null,
  description      text,
  price_minor      bigint not null check (price_minor >= 0),
  currency         text not null default 'DOP' check (currency in ('DOP','USD')),
  is_available     boolean not null default true,
  requires_prescription boolean not null default false,
  image_path       text,                           -- Storage
  tags             text[] not null default '{}',
  last_verified_at timestamptz not null default now(), -- precio viejo => la IA no lo afirma
  search           tsvector generated always as (
                     to_tsvector('spanish', coalesce(name,'') || ' ' || coalesce(description,'') || ' ' || immutable_join(tags))
                   ) stored,
  created_at       timestamptz not null default now(),
  unique (merchant_id, sku)
);
create index if not exists catalog_items_search on catalog_items using gin (search);

-- ---------------------------------------------------------------------
-- 3. Personas: clientes y repartidores
-- ---------------------------------------------------------------------
create table if not exists customers (
  id         uuid primary key default gen_random_uuid(),
  wa_id      text not null unique,               -- número E.164 sin '+', tal como lo manda Meta
  name       text,
  blocked    boolean not null default false,
  notes      text,
  created_at timestamptz not null default now()
);

create table if not exists customer_addresses (
  id          uuid primary key default gen_random_uuid(),
  customer_id uuid not null references customers(id) on delete cascade,
  label       text,                              -- 'casa','trabajo'
  address_text text,
  reference   text,                              -- "portón negro, frente a la panadería"
  lat         double precision,
  lng         double precision,
  source      text not null check (source in ('wa_pin','geocoded','operator')),
  verified    boolean not null default false,    -- true solo si vino de un pin o lo confirmó un humano
  last_used_at timestamptz,
  created_at  timestamptz not null default now()
);

create table if not exists riders (
  id              uuid primary key default gen_random_uuid(),
  wa_id           text not null unique,
  full_name       text not null,
  status          rider_status not null default 'off_shift',
  status_since    timestamptz not null default now(),
  last_signal_at  timestamptz,                   -- último mensaje/botón recibido
  max_concurrent  int not null default 1 check (max_concurrent between 1 and 4),
  skills          text[] not null default '{}',  -- rubros que acepta: {'comida','farmacia'}
  vehicle         text,
  last_lat        double precision,
  last_lng        double precision,
  last_location_at timestamptz,
  is_active       boolean not null default true,
  created_at      timestamptz not null default now()
);

create table if not exists rider_status_events (
  id         bigint generated always as identity primary key,
  rider_id   uuid not null references riders(id),
  from_status rider_status,
  to_status  rider_status not null,
  source     text not null check (source in ('button','command','nlu','system','operator')),
  confidence numeric(4,3),
  message_id uuid,
  note       text,
  created_at timestamptz not null default now()
);

create table if not exists shifts (
  id                  uuid primary key default gen_random_uuid(),
  rider_id            uuid not null references riders(id),
  opened_at           timestamptz not null default now(),
  closed_at           timestamptz,
  status              text not null default 'open' check (status in ('open','closing','settled')),
  settled_at          timestamptz
);

-- Una fila por moneda liquidada en el cierre
create table if not exists shift_settlements (
  id             bigint generated always as identity primary key,
  shift_id       uuid not null references shifts(id),
  currency       text not null check (currency in ('DOP','USD')),
  expected_minor bigint not null,               -- saldo según el sistema (valor absoluto)
  direction      text not null check (direction in ('rider_pays_house','house_pays_rider','zero')),
  declared_minor bigint not null,               -- lo que REALMENTE se entregó/pagó
  difference_minor bigint not null,             -- declared - expected (≠0 => incidente)
  method         text not null check (method in ('cash','transfer')),
  settled_by     uuid not null,
  created_at     timestamptz not null default now()
);
create unique index if not exists one_open_shift_per_rider
  on shifts(rider_id) where status in ('open','closing');

-- ---------------------------------------------------------------------
-- 4. Reglas económicas (versionadas; el pedido guarda una FOTO al confirmarse)
-- ---------------------------------------------------------------------
create table if not exists commission_rules (
  id              bigint generated always as identity primary key,
  category_id     text references categories(id),   -- null = todas
  rider_id        uuid references riders(id),       -- null = todos
  rider_share_bps int not null check (rider_share_bps between 0 and 10000), -- 6000 = 60% del delivery
  effective_from  timestamptz not null default now(),
  created_by      uuid,
  note            text
);

insert into commission_rules(rider_share_bps, note)
select 6000, 'Default: 60% del delivery para el repartidor'
 where not exists (select 1 from commission_rules);

-- Tasa del día (la fija el dueño en el panel). Pesos dominicanos por 1 dólar.
create table if not exists fx_rates (
  id             bigint generated always as identity primary key,
  usd_to_dop     numeric(12,4) not null check (usd_to_dop > 0),
  effective_from timestamptz not null default now(),
  set_by         uuid,
  note           text
);
create or replace function fn_current_usd_to_dop() returns numeric
language plpgsql stable as $$
declare r numeric;
begin
  select usd_to_dop into r from fx_rates where effective_from <= now() order by effective_from desc limit 1;
  if r is null then raise exception 'FX_RATE_MISSING: el dueño debe fijar la tasa del día'; end if;
  return r;
end $$;

-- Tarifa de delivery POR DISTANCIA. La define el dueño desde el panel; cada cambio es una
-- versión nueva (no se edita la anterior) y cada pedido guarda la cotización que se le aplicó.
-- fee = max(min, base + max(0, km - km_incluidos) * por_km), redondeado HACIA ARRIBA al múltiplo indicado.
create table if not exists delivery_tariffs (
  id             bigint generated always as identity primary key,
  category_id    text references categories(id),          -- null = todos los rubros
  currency       text not null default 'DOP' check (currency in ('DOP','USD')),
  base_minor     bigint not null check (base_minor >= 0),  -- incluye los primeros km
  included_km    numeric(5,2) not null default 0 check (included_km >= 0),
  per_km_minor   bigint not null default 0 check (per_km_minor >= 0),
  min_minor      bigint not null default 0 check (min_minor >= 0),
  max_km         numeric(5,2) not null default 15 check (max_km > 0),  -- más lejos = fuera de cobertura (humano)
  road_factor    numeric(4,2) not null default 1.35 check (road_factor between 1 and 3), -- línea recta → calles
  round_to_minor bigint not null default 2500 check (round_to_minor > 0),  -- RD$25
  effective_from timestamptz not null default now(),
  created_by     uuid,
  note           text
);

create or replace function fn_haversine_km(lat1 double precision, lng1 double precision,
                                           lat2 double precision, lng2 double precision)
returns double precision language sql immutable as $$
  select 2 * 6371 * asin(sqrt(power(sin(radians(lat2 - lat1) / 2), 2) +
         cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2)))
$$;

-- Cotización determinística (la usa la herramienta quote_delivery y el resumen al cliente)
create or replace function fn_quote_delivery(p_category text, p_from_lat double precision, p_from_lng double precision,
                                             p_to_lat double precision, p_to_lng double precision)
returns jsonb language plpgsql stable as $$
declare t delivery_tariffs; km_line numeric; km numeric; fee bigint;
begin
  if p_from_lat is null or p_to_lat is null then raise exception 'QUOTE_NEEDS_COORDINATES'; end if;
  select * into t from delivery_tariffs
   where (category_id is null or category_id = p_category) and effective_from <= now()
   order by (category_id is not null) desc, effective_from desc limit 1;
  if not found then raise exception 'TARIFF_MISSING: el dueño debe definir la tarifa en el panel'; end if;
  km_line := round(fn_haversine_km(p_from_lat, p_from_lng, p_to_lat, p_to_lng)::numeric, 2);
  km := round(km_line * t.road_factor, 2);
  if km > t.max_km then
    return jsonb_build_object('ok', false, 'reason', 'out_of_coverage', 'km', km, 'max_km', t.max_km, 'tariff_id', t.id);
  end if;
  fee := greatest(t.min_minor, t.base_minor + ceil(greatest(0, km - t.included_km) * t.per_km_minor)::bigint);
  fee := ceil(fee::numeric / t.round_to_minor)::bigint * t.round_to_minor;
  return jsonb_build_object('ok', true, 'fee_minor', fee, 'currency', t.currency, 'km', km, 'km_line', km_line,
                            'tariff_id', t.id, 'road_factor', t.road_factor);
end $$;

-- Lo que llama el panel al guardar la tarifa (vía Worker, con el usuario dueño)
create or replace function fn_set_delivery_tariff(p_actor uuid, p_category text, p_currency text, p_base bigint,
                                                  p_included_km numeric, p_per_km bigint, p_min bigint, p_max_km numeric,
                                                  p_road_factor numeric, p_round_to bigint, p_note text default null)
returns bigint language plpgsql as $$
declare v bigint;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then
    raise exception 'TARIFF_ONLY_OWNER';
  end if;
  insert into delivery_tariffs(category_id, currency, base_minor, included_km, per_km_minor, min_minor, max_km,
                               road_factor, round_to_minor, created_by, note)
  values (p_category, p_currency, p_base, p_included_km, p_per_km, p_min, p_max_km, p_road_factor, p_round_to, p_actor, p_note)
  returning id into v;
  return v;
end $$;

-- ---------------------------------------------------------------------
-- 5. Pedidos
-- ---------------------------------------------------------------------
create sequence if not exists order_code_seq start 1001;

create table if not exists orders (
  id             uuid primary key default gen_random_uuid(),
  code           text not null unique default ('P-' || nextval('order_code_seq')),
  kind           order_kind not null,
  category_id    text not null references categories(id),
  status         order_status not null default 'draft',
  version        int not null default 0,          -- bloqueo optimista para el panel
  customer_id    uuid not null references customers(id),
  customer_name_snapshot text,
  merchant_id    uuid references merchants(id),
  pickup_text    text,                            -- para mandados/paquetería sin comercio
  pickup_lat     double precision,
  pickup_lng     double precision,
  dropoff_address_id uuid references customer_addresses(id),
  dropoff_text   text,
  dropoff_reference text,
  dropoff_lat    double precision,
  dropoff_lng    double precision,
  -- ===== Dinero (separado por dueño del dinero), todo en la moneda del pedido =====
  currency       text not null default 'DOP' check (currency in ('DOP','USD')),
  product_amount_estimated_minor bigint check (product_amount_estimated_minor >= 0), -- del catálogo o tope del cliente
  product_amount_final_minor     bigint check (product_amount_final_minor >= 0),     -- ticket real en caja
  product_receipt_path           text,                                               -- foto del ticket
  delivery_fee_minor             bigint not null default 0 check (delivery_fee_minor >= 0),
  delivery_quote                 jsonb,           -- cotización aplicada: km, tarifa, factor (auditable)
  tip_minor                      bigint not null default 0 check (tip_minor >= 0),
  payment_plan                   jsonb,           -- lo que el cliente anunció: {"method":"cash","currency":"USD","tender_minor":2000}
  -- ===== Fotos de reglas al confirmar (los cambios de reglas NO reescriben historia) =====
  rider_share_bps int check (rider_share_bps between 0 and 10000),
  -- ===== Ejecución =====
  rider_id       uuid references riders(id),
  shift_id       uuid references shifts(id),
  assigned_at    timestamptz,
  picked_up_at   timestamptz,
  delivered_at   timestamptz,
  scheduled_for  timestamptz,
  cancel_reason  text,
  notes          text,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  constraint merchant_required check (kind in ('errand','parcel') or merchant_id is not null)
);
-- Envíos fuera de la zona (guagua / mensajería de terceros): los aprueba el dueño antes de que el cliente confirme
alter table orders add column if not exists shipping_mode text not null default 'local' check (shipping_mode in ('local','intercity'));
alter table orders add column if not exists destination_place text;     -- p.ej. 'Santo Domingo' (lo que dijo el cliente)
alter table orders add column if not exists owner_approval jsonb;       -- {status: pending|approved|rejected, reason, by, at, note}
create index if not exists orders_status on orders(status) where status not in ('closed','cancelled');
create index if not exists orders_rider_active on orders(rider_id)
  where status in ('assigned','at_pickup','picked_up','at_dropoff');

create table if not exists order_items (
  id               uuid primary key default gen_random_uuid(),
  order_id         uuid not null references orders(id) on delete cascade,
  catalog_item_id  uuid references catalog_items(id),
  description      text not null,                -- copia del nombre del catálogo o texto del cliente
  qty              numeric(10,3) not null check (qty > 0),
  unit_price_minor bigint check (unit_price_minor >= 0), -- SIEMPRE copiado del catálogo por el backend, nunca de la IA
  line_total_minor bigint generated always as (round(qty * unit_price_minor)::bigint) stored,
  source           text not null check (source in ('catalog','free_text')),
  created_at       timestamptz not null default now()
);

-- Cobros al cliente. Pueden ser varios y en monedas distintas.
-- Un vuelto en efectivo es un pago NEGATIVO (p.ej. paga US$20 y recibe RD$ de vuelto).
create table if not exists order_payments (
  id               uuid primary key default gen_random_uuid(),
  order_id         uuid not null references orders(id),
  method           text not null check (method in ('cash','transfer')),
  received_by      text not null check (received_by in ('rider','house')),
  currency         text not null check (currency in ('DOP','USD')),
  amount_minor     bigint not null check (amount_minor <> 0),
  rate_usd_to_dop  numeric(12,4),                -- congelada al registrar; null si es la misma moneda
  equivalent_minor bigint not null,              -- en la moneda del pedido (lo calcula el trigger)
  reference        text,                         -- nº de transferencia
  recorded_by      text not null,
  created_at       timestamptz not null default now(),
  constraint change_only_cash check (amount_minor > 0 or (method = 'cash' and received_by = 'rider'))
);

create or replace function trg_order_payment_fx() returns trigger
language plpgsql as $$
declare oc text;
begin
  select currency into oc from orders where id = new.order_id;
  if new.currency = oc then
    new.rate_usd_to_dop := null; new.equivalent_minor := new.amount_minor;
  else
    new.rate_usd_to_dop := coalesce(new.rate_usd_to_dop, fn_current_usd_to_dop());
    new.equivalent_minor := case when new.currency = 'USD'
        then round(new.amount_minor * new.rate_usd_to_dop)::bigint    -- USD → DOP
        else round(new.amount_minor / new.rate_usd_to_dop)::bigint end; -- DOP → USD
  end if;
  return new;
end $$;
drop trigger if exists order_payment_fx on order_payments;
create trigger order_payment_fx before insert on order_payments
  for each row execute function trg_order_payment_fx();

-- Pagos al comercio (eventos aparte de la entrega)
create table if not exists merchant_payments (
  id              uuid primary key default gen_random_uuid(),
  merchant_id     uuid not null references merchants(id),
  order_id        uuid references orders(id),
  payer           text not null check (payer in ('rider','owner')),
  rider_id        uuid references riders(id),
  method          text not null check (method in ('cash','transfer')),
  currency        text not null check (currency in ('DOP','USD')),
  amount_minor    bigint not null check (amount_minor > 0),
  reference       text,
  ledger_entry_id uuid,
  recorded_by     text not null,
  created_at      timestamptz not null default now(),
  constraint rider_payer_has_rider check ((payer = 'rider') = (rider_id is not null))
);

create table if not exists order_status_events (
  id          bigint generated always as identity primary key,
  order_id    uuid not null references orders(id),
  from_status order_status,
  to_status   order_status not null,
  actor_type  actor_type not null,
  actor_id    text,
  reason      text,
  created_at  timestamptz not null default now()
);

-- Transiciones permitidas y quién puede ejecutarlas
create table if not exists order_transitions (
  from_status order_status not null,
  to_status   order_status not null,
  actors      actor_type[] not null,
  primary key (from_status, to_status)
);
insert into order_transitions values
  ('draft','awaiting_customer_confirmation','{ai,system,operator,owner}'),
  ('draft','cancelled','{customer,operator,owner,system}'),
  ('awaiting_customer_confirmation','draft','{customer,ai,operator,owner}'),
  ('awaiting_customer_confirmation','confirmed','{customer,operator,owner}'),   -- solo botón del cliente o humano, nunca la IA
  ('awaiting_customer_confirmation','cancelled','{customer,operator,owner,system}'),
  ('confirmed','dispatching','{system,operator,owner}'),
  ('confirmed','cancelled','{customer,operator,owner}'),
  ('dispatching','assigned','{system,operator,owner}'),                         -- system = fn_claim_offer
  ('dispatching','no_rider','{system}'),
  ('dispatching','cancelled','{customer,operator,owner}'),
  ('no_rider','dispatching','{system,operator,owner}'),
  ('no_rider','assigned','{operator,owner}'),
  ('no_rider','cancelled','{operator,owner}'),
  ('assigned','at_pickup','{rider,operator,owner}'),
  ('assigned','dispatching','{rider,system,operator,owner}'),                   -- el repartidor suelta el pedido / reasignación
  ('assigned','cancelled','{operator,owner}'),                                  -- ya hay alguien en camino: solo humano
  ('at_pickup','picked_up','{rider,operator,owner}'),
  ('at_pickup','dispatching','{operator,owner}'),
  ('at_pickup','cancelled','{operator,owner}'),                                 -- p.ej. sin stock
  ('picked_up','at_dropoff','{rider,operator,owner}'),
  ('picked_up','delivered','{rider,operator,owner}'),
  ('picked_up','failed_delivery','{operator,owner}'),                           -- producto ya comprado: nunca "cancelled"
  ('at_dropoff','delivered','{rider,operator,owner}'),
  ('at_dropoff','failed_delivery','{operator,owner}'),
  ('delivered','closed','{system,operator,owner}'),
  ('failed_delivery','closed','{operator,owner}')
on conflict do nothing;

-- ---------------------------------------------------------------------
-- 6. Despacho: ofertas a repartidores
-- ---------------------------------------------------------------------
create table if not exists dispatch_offers (
  id              uuid primary key default gen_random_uuid(),
  order_id        uuid not null references orders(id),
  rider_id        uuid not null references riders(id),
  wave            int not null,
  score           numeric(6,3),
  score_breakdown jsonb,                         -- explicación del ranking (auditable)
  status          offer_status not null default 'sent',
  sent_at         timestamptz not null default now(),
  expires_at      timestamptz not null,
  responded_at    timestamptz,
  wa_message_id   text,
  unique (order_id, rider_id)
);
create index if not exists offers_open on dispatch_offers(order_id) where status = 'sent';

-- ---------------------------------------------------------------------
-- 7. WhatsApp: eventos crudos, conversaciones, mensajes, audio, IA
-- ---------------------------------------------------------------------
create table if not exists webhook_events (
  id           bigint generated always as identity primary key,
  source       text not null,                    -- 'whatsapp'
  external_id  text not null,                    -- wamid o id de status: IDEMPOTENCIA
  kind         text not null,                    -- 'message' | 'status'
  payload      jsonb not null,
  received_at  timestamptz not null default now(),
  processed_at timestamptz,
  error        text,
  unique (source, external_id, kind)
);

create table if not exists conversations (
  id               uuid primary key default gen_random_uuid(),
  wa_id            text not null,
  line             text not null default 'principal' check (line in ('principal','clientes','repartidores')), -- hoy: un solo número
  role             text not null check (role in ('customer','rider','partner','unknown')),
  mode             text not null default 'bot' check (mode in ('bot','human')), -- 'human' = la IA se calla
  operator_id      uuid,
  active_order_id  uuid references orders(id),
  state            jsonb not null default '{}',  -- carrito/borrador y slots pendientes
  last_inbound_at  timestamptz,                  -- ventana de 24 h de Meta
  updated_at       timestamptz not null default now(),
  unique (wa_id, line)
);

create table if not exists messages (
  id              uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references conversations(id),
  wamid           text unique,
  direction       text not null check (direction in ('in','out')),
  type            text not null,                 -- text|audio|image|location|interactive|template|system
  body            text,
  payload         jsonb,
  media_path      text,
  delivery_status text,                          -- sent|delivered|read|failed
  order_id        uuid references orders(id),
  created_at      timestamptz not null default now()
);
create index if not exists messages_conv_t on messages(conversation_id, created_at);

create table if not exists audio_transcriptions (
  id                 uuid primary key default gen_random_uuid(),
  message_id         uuid not null references messages(id),
  provider           text not null,
  model              text not null,
  language           text,
  transcript         text,
  words              jsonb,                      -- [{w,start,end,conf}]
  avg_confidence     numeric(4,3),
  min_critical_confidence numeric(4,3),          -- la más baja entre palabras de campos críticos
  extraction         jsonb,                      -- salida JSON estricta de la IA (con evidencias)
  validation         jsonb,                      -- reglas que pasaron/fallaron
  decision           text not null check (decision in
                       ('auto_applied','confirmation_requested','confirmed_by_user','corrected_by_user','escalated','reviewed_ok','reviewed_wrong')),
  reviewed_by        uuid,
  reviewed_at        timestamptz,
  created_at         timestamptz not null default now()
);

create table if not exists ai_decisions (
  id              bigint generated always as identity primary key,
  conversation_id uuid references conversations(id),
  order_id        uuid references orders(id),
  agent           text not null,                 -- 'customer'|'rider'|'audit'|'stt_extract'
  prompt_version  text not null,
  model           text not null,
  input_digest    text,
  output          jsonb,
  schema_valid    boolean not null,
  validation_errors jsonb,
  escalated       boolean not null default false,
  latency_ms      int,
  created_at      timestamptz not null default now()
);

create table if not exists incidents (
  id              uuid primary key default gen_random_uuid(),
  severity        incident_severity not null,
  status          incident_status not null default 'open',
  kind            text not null,                 -- missing_data|ai_guard|no_rider|audio_ambiguous|cash_discrepancy|price_mismatch|...
  blocking        boolean not null default false,-- bloquea que el pedido avance
  order_id        uuid references orders(id),
  rider_id        uuid references riders(id),
  conversation_id uuid references conversations(id),
  summary         text not null,
  context         jsonb not null default '{}',   -- todo lo que el humano necesita para decidir
  created_at      timestamptz not null default now(),
  acked_at        timestamptz,
  acked_by        uuid,
  resolved_at     timestamptz,
  resolved_by     uuid,
  resolution      text
);
create index if not exists incidents_open on incidents(severity, created_at) where status in ('open','acknowledged');

-- ---------------------------------------------------------------------
-- 8. Contabilidad de partida doble (inmutable)
--    Convención: amount_minor > 0 = DEBE, < 0 = HABER. Cada asiento suma 0.
-- ---------------------------------------------------------------------
create table if not exists ledger_accounts (
  id          uuid primary key default gen_random_uuid(),
  type        ledger_account_type not null,
  rider_id    uuid references riders(id),
  merchant_id uuid references merchants(id),
  currency    text not null,
  constraint owner_matches_type check (
    (type = 'rider_position')   = (rider_id is not null) and
    (type = 'merchant_payable') = (merchant_id is not null)
  )
);
create unique index if not exists ledger_accounts_uniq
  on ledger_accounts(type, coalesce(rider_id, '00000000-0000-0000-0000-000000000000'),
                     coalesce(merchant_id, '00000000-0000-0000-0000-000000000000'), currency);

create table if not exists ledger_entries (
  id                uuid primary key default gen_random_uuid(),
  kind              text not null,               -- order_delivered|cash_advance|shift_settlement|merchant_payout|transfer_reconcile|adjustment|reversal
  order_id          uuid references orders(id),
  shift_id          uuid references shifts(id),
  rider_id          uuid references riders(id),
  description       text not null,
  reverses_entry_id uuid references ledger_entries(id),
  created_by        text not null,
  created_at        timestamptz not null default now()
);
create unique index if not exists one_delivery_entry_per_order
  on ledger_entries(order_id) where kind = 'order_delivered' and reverses_entry_id is null;

create table if not exists ledger_lines (
  id           bigint generated always as identity primary key,
  entry_id     uuid not null references ledger_entries(id),
  account_id   uuid not null references ledger_accounts(id),
  component    text not null,                    -- ver ledger_component_rules
  amount_minor bigint not null check (amount_minor <> 0)
);
create index if not exists ledger_lines_account on ledger_lines(account_id);

-- El "blindaje": cada componente solo puede tocar ciertas cuentas.
-- El dinero de producto NO tiene permitido llegar a owner_delivery_revenue.
create table if not exists ledger_component_rules (
  component    text not null,
  account_type ledger_account_type not null,
  primary key (component, account_type)
);
delete from ledger_component_rules where component = 'merchant_payout';  -- renombrado a merchant_payment
insert into ledger_component_rules values
  ('collection','rider_position'), ('collection','transfers_pending'),
  ('fx','fx_position'),
  ('fx_conversion','rider_position'), ('fx_conversion','fx_position'),
  ('product','merchant_payable'),
  ('product','rider_position'),                 -- solo mandados sin comercio registrado: lo compró el repartidor
  ('delivery_fee_owner','owner_delivery_revenue'),
  ('delivery_fee_rider','rider_position'),
  ('tip','rider_position'),
  ('advance','rider_position'), ('advance','house_cash'), ('advance','house_bank'),
  ('settlement','rider_position'), ('settlement','house_cash'), ('settlement','house_bank'),
  ('merchant_payment','merchant_payable'), ('merchant_payment','rider_position'),
  ('merchant_payment','house_cash'), ('merchant_payment','house_bank'),
  ('transfer_reconcile','transfers_pending'), ('transfer_reconcile','house_bank'),
  ('adjustment','adjustments'), ('adjustment','rider_position'), ('adjustment','merchant_payable'),
  ('adjustment','house_cash'), ('adjustment','house_bank'), ('adjustment','fx_position')
on conflict do nothing;

create or replace function trg_ledger_line_rules() returns trigger
language plpgsql as $$
declare t ledger_account_type;
begin
  select type into t from ledger_accounts where id = new.account_id;
  if new.component = 'reversal' then return new; end if;  -- el reverso espeja líneas ya validadas
  if not exists (select 1 from ledger_component_rules r where r.component = new.component and r.account_type = t) then
    raise exception 'LEDGER_RULE: el componente % no puede tocar una cuenta %', new.component, t;
  end if;
  return new;
end $$;
drop trigger if exists ledger_line_rules on ledger_lines;
create trigger ledger_line_rules before insert on ledger_lines
  for each row execute function trg_ledger_line_rules();

-- Suma cero POR MONEDA en cada asiento (diferido: se comprueba al terminar la transacción)
create or replace function trg_ledger_entry_balanced() returns trigger
language plpgsql as $$
declare bad record;
begin
  select a.currency, sum(l.amount_minor) as s into bad
    from ledger_lines l join ledger_accounts a on a.id = l.account_id
   where l.entry_id = new.entry_id
   group by a.currency having sum(l.amount_minor) <> 0 limit 1;
  if found then
    raise exception 'LEDGER_UNBALANCED: asiento % no cuadra en % (suma %)', new.entry_id, bad.currency, bad.s;
  end if;
  return null;
end $$;
drop trigger if exists ledger_entry_balanced on ledger_lines;
create constraint trigger ledger_entry_balanced after insert on ledger_lines
  deferrable initially deferred for each row execute function trg_ledger_entry_balanced();

-- Inmutabilidad
create or replace function trg_ledger_immutable() returns trigger
language plpgsql as $$ begin raise exception 'LEDGER_IMMUTABLE: usa un asiento de reverso'; end $$;
drop trigger if exists ledger_entries_immutable on ledger_entries;
create trigger ledger_entries_immutable before update or delete on ledger_entries
  for each row execute function trg_ledger_immutable();
drop trigger if exists ledger_lines_immutable on ledger_lines;
create trigger ledger_lines_immutable before update or delete on ledger_lines
  for each row execute function trg_ledger_immutable();

create or replace function fn_account(p_type ledger_account_type, p_rider uuid, p_merchant uuid, p_currency text)
returns uuid language plpgsql as $$
declare v uuid;
begin
  select id into v from ledger_accounts
   where type = p_type and rider_id is not distinct from p_rider
     and merchant_id is not distinct from p_merchant and currency = p_currency;
  if v is null then
    insert into ledger_accounts(type, rider_id, merchant_id, currency)
    values (p_type, p_rider, p_merchant, p_currency)
    on conflict do nothing returning id into v;
    if v is null then  -- carrera: otro lo creó
      select id into v from ledger_accounts
       where type = p_type and rider_id is not distinct from p_rider
         and merchant_id is not distinct from p_merchant and currency = p_currency;
    end if;
  end if;
  return v;
end $$;

create or replace function fn_base_currency() returns text language sql stable as $$
  select value #>> '{}' from settings where key = 'base_currency'
$$;

-- Asiento genérico. Cada línea puede traer su moneda (por defecto, la base):
-- [{"type":"rider_position","rider_id":"...","currency":"USD","component":"advance","amount":500}, ...]
create or replace function fn_post_entry(p_kind text, p_description text, p_lines jsonb, p_created_by text,
                                         p_order uuid default null, p_shift uuid default null, p_rider uuid default null)
returns uuid language plpgsql as $$
declare e uuid; l jsonb;
begin
  insert into ledger_entries(kind, order_id, shift_id, rider_id, description, created_by)
  values (p_kind, p_order, p_shift, p_rider, p_description, p_created_by) returning id into e;
  for l in select * from jsonb_array_elements(p_lines) loop
    if coalesce((l->>'amount')::bigint, 0) = 0 then continue; end if;
    insert into ledger_lines(entry_id, account_id, component, amount_minor)
    values (e, fn_account((l->>'type')::ledger_account_type, (l->>'rider_id')::uuid, (l->>'merchant_id')::uuid,
                          coalesce(l->>'currency', fn_base_currency())),
            l->>'component', (l->>'amount')::bigint);
  end loop;
  return e;
end $$;

-- Asiento al ENTREGAR. Todo sale de la foto del pedido y de order_payments; la IA no aporta ningún número.
--  · El producto queda como deuda con el comercio (merchant_payable). Pagarle es otro evento.
--  · Cada cobro en otra moneda pasa por fx_position con su tasa congelada.
create or replace function fn_post_order_delivered(p_order uuid, p_actor text)
returns uuid language plpgsql as $$
declare
  o orders; p bigint; f bigint; t bigint; rider_fee bigint; owner_fee bigint;
  paid bigint; n_fx int; residual bigint; lines jsonb := '[]'; pay record; acct text;
begin
  select * into o from orders where id = p_order for update;
  if o.rider_id is null then raise exception 'ORDER_NO_RIDER'; end if;
  if o.rider_share_bps is null then raise exception 'ORDER_NO_COMMISSION_SNAPSHOT: %', o.code; end if;
  p := case when o.kind = 'parcel' then 0 else o.product_amount_final_minor end;
  if p is null then raise exception 'ORDER_NO_FINAL_PRODUCT_AMOUNT: %', o.code; end if;
  f := o.delivery_fee_minor; t := o.tip_minor;
  rider_fee := round(f * o.rider_share_bps / 10000.0)::bigint;   -- redondeo half-up documentado
  owner_fee := f - rider_fee;

  select coalesce(sum(equivalent_minor),0), count(*) filter (where currency <> o.currency)
    into paid, n_fx from order_payments where order_id = o.id;
  residual := paid - (p + f + t);
  -- Solo se tolera el redondeo de la conversión: 1 centavo por cada cobro en otra moneda
  if residual <> 0 and (n_fx = 0 or abs(residual) > n_fx) then
    raise exception 'COLLECTION_MISMATCH: % registra cobros por % % pero producto+delivery+propina = %',
      o.code, paid, o.currency, p + f + t;
  end if;

  for pay in select * from order_payments where order_id = o.id order by created_at, id loop
    acct := case when pay.received_by = 'rider' then 'rider_position' else 'transfers_pending' end;
    lines := lines || jsonb_build_array(jsonb_build_object('type',acct,
               'rider_id', case when acct = 'rider_position' then o.rider_id end,
               'currency',pay.currency,'component','collection','amount',pay.amount_minor));
    if pay.currency <> o.currency then
      lines := lines || jsonb_build_array(
        jsonb_build_object('type','fx_position','currency',pay.currency,'component','fx','amount',-pay.amount_minor),
        jsonb_build_object('type','fx_position','currency',o.currency,'component','fx','amount',pay.equivalent_minor));
    end if;
  end loop;
  lines := lines || jsonb_build_array(
    jsonb_build_object('type','fx_position','currency',o.currency,'component','fx','amount',-residual),
    jsonb_build_object('type','owner_delivery_revenue','currency',o.currency,'component','delivery_fee_owner','amount',-owner_fee),
    jsonb_build_object('type','rider_position','rider_id',o.rider_id,'currency',o.currency,'component','delivery_fee_rider','amount',-rider_fee),
    jsonb_build_object('type','rider_position','rider_id',o.rider_id,'currency',o.currency,'component','tip','amount',-t));
  if p > 0 then
    lines := lines || jsonb_build_array(case when o.merchant_id is not null
      then jsonb_build_object('type','merchant_payable','merchant_id',o.merchant_id,'currency',o.currency,'component','product','amount',-p)
      else jsonb_build_object('type','rider_position','rider_id',o.rider_id,'currency',o.currency,'component','product','amount',-p) end);
  end if;

  return fn_post_entry('order_delivered', 'Entrega ' || o.code, lines, p_actor, o.id, o.shift_id, o.rider_id);
end $$;

create or replace function fn_reverse_entry(p_entry uuid, p_reason text, p_actor text)
returns uuid language plpgsql as $$
declare e uuid; src ledger_entries;
begin
  select * into src from ledger_entries where id = p_entry;
  insert into ledger_entries(kind, order_id, shift_id, rider_id, description, reverses_entry_id, created_by)
  values ('reversal', src.order_id, src.shift_id, src.rider_id, 'Reverso: ' || p_reason, p_entry, p_actor)
  returning id into e;
  insert into ledger_lines(entry_id, account_id, component, amount_minor)
  select e, account_id, 'reversal', -amount_minor from ledger_lines where entry_id = p_entry;
  return e;
end $$;

-- ---------------------------------------------------------------------
-- 9. Máquina de estados del pedido
-- ---------------------------------------------------------------------
create or replace function fn_transition_order(p_order uuid, p_to order_status, p_actor actor_type,
                                               p_actor_id text default null, p_reason text default null,
                                               p_expected_version int default null)
returns orders language plpgsql as $$
declare o orders; v_from order_status; v_prev_rider uuid;
begin
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'ORDER_NOT_FOUND'; end if;
  v_from := o.status; v_prev_rider := o.rider_id;
  if p_expected_version is not null and o.version <> p_expected_version then
    raise exception 'ORDER_VERSION_CONFLICT: esperaba %, hay %', p_expected_version, o.version;
  end if;
  if not exists (select 1 from order_transitions t
                  where t.from_status = o.status and t.to_status = p_to and p_actor = any(t.actors)) then
    raise exception 'ORDER_BAD_TRANSITION: % -> % por %', o.status, p_to, p_actor;
  end if;
  -- Un incidente bloqueante abierto congela el pedido, salvo para humanos o cancelación
  if p_actor not in ('operator','owner') and p_to <> 'cancelled' and exists (
       select 1 from incidents where order_id = o.id and blocking and status in ('open','acknowledged')) then
    raise exception 'ORDER_BLOCKED_BY_INCIDENT: %', o.code;
  end if;
  -- Guardas de datos
  if p_to = 'awaiting_customer_confirmation' and (o.dropoff_lat is null and o.dropoff_address_id is null)
     and o.shipping_mode = 'local' then
    raise exception 'GUARD_NO_DROPOFF: falta ubicación de entrega';
  end if;
  -- Un envío fuera de la zona solo avanza cuando el dueño lo aprobó (fija el costo y a dónde se lleva)
  if p_to in ('awaiting_customer_confirmation','confirmed') and o.shipping_mode = 'intercity'
     and coalesce(o.owner_approval->>'status', '') <> 'approved' then
    raise exception 'OWNER_APPROVAL_PENDING: % espera aprobación del dueño', o.code;
  end if;
  if p_to = 'confirmed' and o.rider_share_bps is null then   -- congela la comisión vigente (por rubro o general)
    select rider_share_bps into o.rider_share_bps from commission_rules
     where rider_id is null and (category_id is null or category_id = o.category_id) and effective_from <= now()
     order by (category_id is not null) desc, effective_from desc limit 1;
    if o.rider_share_bps is null then raise exception 'GUARD_NO_SNAPSHOT: no hay regla de comisión vigente'; end if;
  end if;
  if p_to in ('assigned','at_pickup','picked_up','at_dropoff','delivered') and o.rider_id is null then
    raise exception 'GUARD_NO_RIDER';
  end if;
  if p_to = 'picked_up' and o.kind <> 'parcel' and o.product_amount_final_minor is null then
    raise exception 'GUARD_NO_FINAL_AMOUNT: confirmar monto del ticket antes de retirar';
  end if;

  if p_to = 'dispatching' then  -- vuelve a despacho: suelta al repartidor
    update dispatch_offers set status = 'cancelled' where order_id = o.id and status = 'sent';
    o.rider_id := null; o.assigned_at := null;
  end if;
  if p_to = 'picked_up' then o.picked_up_at := now(); end if;
  if p_to = 'delivered' then o.delivered_at := now(); end if;
  if p_to = 'cancelled' then
    o.cancel_reason := p_reason;
    update dispatch_offers set status = 'cancelled' where order_id = o.id and status = 'sent';
  end if;

  update orders set status = p_to, rider_id = o.rider_id, assigned_at = o.assigned_at, rider_share_bps = o.rider_share_bps,
         picked_up_at = o.picked_up_at, delivered_at = o.delivered_at, cancel_reason = o.cancel_reason,
         version = version + 1, updated_at = now()
   where id = o.id returning * into o;
  insert into order_status_events(order_id, from_status, to_status, actor_type, actor_id, reason)
  values (o.id, v_from, p_to, p_actor, p_actor_id, p_reason);

  if p_to = 'delivered' then perform fn_post_order_delivered(o.id, p_actor::text || ':' || coalesce(p_actor_id,'')); end if;

  -- Libera capacidad del repartidor que tenía el pedido
  if p_to in ('delivered','cancelled','failed_delivery','dispatching') then
    perform fn_refresh_rider_load(v_prev_rider);
  end if;
  return o;
end $$;

-- busy <-> available según pedidos activos
create or replace function fn_refresh_rider_load(p_rider uuid) returns void
language plpgsql as $$
declare r riders; active int;
begin
  if p_rider is null then return; end if;
  select * into r from riders where id = p_rider for update;
  select count(*) into active from orders where rider_id = p_rider
     and status in ('assigned','at_pickup','picked_up','at_dropoff');
  if r.status = 'busy' and active < r.max_concurrent then
    perform fn_set_rider_status(p_rider, 'available', 'system', null, null, 'capacidad liberada');
  elsif r.status = 'available' and active >= r.max_concurrent then
    perform fn_set_rider_status(p_rider, 'busy', 'system', null, null, 'capacidad completa');
  end if;
end $$;

-- ---------------------------------------------------------------------
-- 10. Máquina de estados del repartidor
-- ---------------------------------------------------------------------
create or replace function fn_set_rider_status(p_rider uuid, p_to rider_status, p_source text,
                                               p_confidence numeric default null, p_message uuid default null,
                                               p_note text default null)
returns riders language plpgsql as $$
declare r riders; active int; ok boolean;
begin
  select * into r from riders where id = p_rider for update;
  if not found then raise exception 'RIDER_NOT_FOUND'; end if;
  if r.status = p_to then
    update riders set last_signal_at = now() where id = p_rider returning * into r; return r;
  end if;
  if r.status = 'suspended' and p_source not in ('operator') then raise exception 'RIDER_SUSPENDED'; end if;
  if p_to = 'suspended' and p_source <> 'operator' then raise exception 'RIDER_SUSPEND_ONLY_OPERATOR'; end if;
  -- La NLU solo cambia estado con confianza alta; si no, el orquestador pide confirmación con botones
  if p_source = 'nlu' and coalesce(p_confidence,0) < 0.90 then raise exception 'RIDER_NLU_LOW_CONFIDENCE'; end if;

  select count(*) into active from orders where rider_id = p_rider
     and status in ('assigned','at_pickup','picked_up','at_dropoff');
  ok := case
    when p_to = 'off_shift' then active = 0
    when p_to = 'available' then active < r.max_concurrent
    when p_to = 'busy'      then true
    else true end;
  if not ok then raise exception 'RIDER_HAS_ACTIVE_ORDERS: % activos', active; end if;

  -- Turnos: entrar en servicio abre turno; salir lo pone en 'closing' (pendiente de liquidar)
  if p_to in ('available','busy','paused','unconfirmed') and r.status = 'off_shift' then
    insert into shifts(rider_id) values (p_rider) on conflict do nothing;
  end if;
  if p_to = 'off_shift' then
    update shifts set status = 'closing', closed_at = now() where rider_id = p_rider and status = 'open';
  end if;

  insert into rider_status_events(rider_id, from_status, to_status, source, confidence, message_id, note)
  values (p_rider, r.status, p_to, p_source, p_confidence, p_message, p_note);
  update riders set status = p_to, status_since = now(),
         last_signal_at = case when p_source in ('button','command','nlu') then now() else last_signal_at end
   where id = p_rider returning * into r;
  return r;
end $$;

-- ---------------------------------------------------------------------
-- 11. Aceptación concurrente (race condition)
--     Devuelve: won | already_taken | expired | not_eligible | invalid
--     'losers' = ofertas que el orquestador debe avisar con "ya fue tomado".
-- ---------------------------------------------------------------------
create or replace function fn_claim_offer(p_offer uuid, p_rider_wa text)
returns jsonb language plpgsql as $$
declare off dispatch_offers; o orders; r riders; active int; shift uuid; losers jsonb;
begin
  select * into off from dispatch_offers where id = p_offer;
  if not found then return jsonb_build_object('result','invalid'); end if;
  select * into r from riders where id = off.rider_id;
  if r.wa_id <> p_rider_wa then return jsonb_build_object('result','invalid'); end if; -- botón reenviado por otro

  -- Serializa a todos los que aceptan el MISMO pedido: el segundo espera aquí al primero
  select * into o from orders where id = off.order_id for update;

  if o.status <> 'dispatching' or o.rider_id is not null then
    update dispatch_offers set status = 'lost', responded_at = now() where id = off.id and status = 'sent';
    return jsonb_build_object('result','already_taken','order_code',o.code);
  end if;
  if off.status <> 'sent' then
    return jsonb_build_object('result', case when off.status = 'expired' then 'expired' else 'invalid' end, 'order_code', o.code);
  end if;
  if off.expires_at < now() then
    update dispatch_offers set status = 'expired', responded_at = now() where id = off.id;
    return jsonb_build_object('result','expired','order_code',o.code);
  end if;

  select * into r from riders where id = off.rider_id for update;
  select count(*) into active from orders where rider_id = r.id and status in ('assigned','at_pickup','picked_up','at_dropoff');
  if r.status not in ('available','busy','unconfirmed') or active >= r.max_concurrent or not r.is_active then
    update dispatch_offers set status = 'rejected', responded_at = now() where id = off.id;
    return jsonb_build_object('result','not_eligible','order_code',o.code,'active',active);
  end if;

  select id into shift from shifts where rider_id = r.id and status = 'open';
  update orders set rider_id = r.id, shift_id = shift, assigned_at = now() where id = o.id;
  update dispatch_offers set status = 'won', responded_at = now() where id = off.id;
  with l as (
    update dispatch_offers set status = 'lost', responded_at = now()
     where order_id = o.id and status = 'sent' and id <> off.id
    returning rider_id, wa_message_id)
  select coalesce(jsonb_agg(jsonb_build_object('rider_id', l.rider_id, 'wa_id', rr.wa_id)), '[]') into losers
    from l join riders rr on rr.id = l.rider_id;
  perform fn_transition_order(o.id, 'assigned', 'system', 'claim:' || off.id::text, 'aceptó oferta');
  if r.status = 'unconfirmed' then perform fn_set_rider_status(r.id, 'available', 'button', null, null, 'aceptó oferta'); end if;
  perform fn_refresh_rider_load(r.id);
  return jsonb_build_object('result','won','order_code',o.code,'order_id',o.id,'losers',losers);
end $$;

-- ---------------------------------------------------------------------
-- 12. Adelantos, pagos a comercios, conversión de moneda y cierre de turno
-- ---------------------------------------------------------------------
create or replace function fn_cash_advance(p_rider uuid, p_amount bigint, p_currency text, p_reason text, p_actor text)
returns uuid language plpgsql as $$
begin
  if p_amount <= 0 then raise exception 'ADVANCE_AMOUNT'; end if;
  return fn_post_entry('cash_advance', 'Adelanto: ' || p_reason, jsonb_build_array(
    jsonb_build_object('type','rider_position','rider_id',p_rider,'currency',p_currency,'component','advance','amount', p_amount),
    jsonb_build_object('type','house_cash','currency',p_currency,'component','advance','amount', -p_amount)),
    p_actor, null, (select id from shifts where rider_id = p_rider and status in ('open','closing')), p_rider);
end $$;

-- Pago al comercio: lo hace el repartidor con sus fondos (antes o después de entregar)
-- o el dueño por transferencia cuando el repartidor no pudo.
create or replace function fn_record_merchant_payment(p_merchant uuid, p_order uuid, p_payer text, p_rider uuid,
                                                      p_method text, p_currency text, p_amount bigint,
                                                      p_reference text, p_actor text)
returns uuid language plpgsql as $$
declare o orders; already bigint; due bigint; e uuid; counter text;
begin
  if p_amount <= 0 then raise exception 'MERCHANT_PAYMENT_AMOUNT'; end if;
  if p_order is not null then
    select * into o from orders where id = p_order for update;
    if o.merchant_id is distinct from p_merchant then raise exception 'MERCHANT_PAYMENT_WRONG_MERCHANT'; end if;
    if o.currency <> p_currency then raise exception 'MERCHANT_PAYMENT_CURRENCY: el pedido % es en %', o.code, o.currency; end if;
    if p_payer = 'rider' and o.rider_id is distinct from p_rider then raise exception 'MERCHANT_PAYMENT_NOT_ORDER_RIDER'; end if;
    due := coalesce(o.product_amount_final_minor, o.product_amount_estimated_minor);
    select coalesce(sum(amount_minor),0) into already from merchant_payments where order_id = p_order;
    if due is null or already + p_amount > due then
      raise exception 'MERCHANT_OVERPAY: % ya tiene % pagado de % ', o.code, already, due;
    end if;
  end if;
  counter := case when p_payer = 'rider' then 'rider_position'
                  when p_method = 'cash' then 'house_cash' else 'house_bank' end;
  e := fn_post_entry('merchant_payment', 'Pago a comercio' || coalesce(' ' || o.code, '') || coalesce(' ref ' || p_reference, ''),
    jsonb_build_array(
      jsonb_build_object('type','merchant_payable','merchant_id',p_merchant,'currency',p_currency,'component','merchant_payment','amount', p_amount),
      jsonb_build_object('type',counter,'rider_id',case when p_payer = 'rider' then p_rider end,'currency',p_currency,
                         'component','merchant_payment','amount', -p_amount)),
    p_actor, p_order, null, p_rider);
  insert into merchant_payments(merchant_id, order_id, payer, rider_id, method, currency, amount_minor, reference, ledger_entry_id, recorded_by)
  values (p_merchant, p_order, p_payer, p_rider, p_method, p_currency, p_amount, p_reference, e, p_actor);
  return e;
end $$;

-- Pasa deuda del repartidor de una moneda a otra con una tasa explícita
-- (p.ej. "me debes US$20 y yo te debo RD$1.500: lo dejamos todo en pesos").
create or replace function fn_fx_convert_rider(p_rider uuid, p_from text, p_amount bigint, p_rate numeric, p_actor text)
returns uuid language plpgsql as $$
declare dest text; eq bigint;
begin
  if p_amount = 0 or p_rate is null or p_rate <= 0 then raise exception 'FX_CONVERT_ARGS'; end if;
  dest := case when p_from = 'USD' then 'DOP' else 'USD' end;
  eq := case when p_from = 'USD' then round(p_amount * p_rate)::bigint else round(p_amount / p_rate)::bigint end;
  return fn_post_entry('fx_conversion', 'Conversión ' || p_from || '→' || dest || ' a ' || p_rate, jsonb_build_array(
    jsonb_build_object('type','rider_position','rider_id',p_rider,'currency',p_from,'component','fx_conversion','amount', -p_amount),
    jsonb_build_object('type','fx_position','currency',p_from,'component','fx_conversion','amount', p_amount),
    jsonb_build_object('type','fx_position','currency',dest,'component','fx_conversion','amount', -eq),
    jsonb_build_object('type','rider_position','rider_id',p_rider,'currency',dest,'component','fx_conversion','amount', eq)),
    p_actor, null, null, p_rider);
end $$;

-- Saldo del repartidor POR MONEDA: > 0 él debe a la casa; < 0 la casa le debe a él
create or replace view v_rider_balances as
select r.id as rider_id, r.full_name, r.status, c.currency,
       coalesce(sum(l.amount_minor), 0)::bigint as balance_minor
  from riders r
 cross join (values ('DOP'), ('USD')) as c(currency)
  left join ledger_accounts a on a.type = 'rider_position' and a.rider_id = r.id and a.currency = c.currency
  left join ledger_lines l on l.account_id = a.id
 group by r.id, c.currency;

-- Pedidos entregados cuyo comercio aún no cobró completo
create or replace view v_merchant_pending_orders as
select o.id as order_id, o.code, o.merchant_id, m.name as merchant, o.rider_id, r.full_name as rider,
       o.currency, o.product_amount_final_minor as due_minor,
       coalesce(mp.paid, 0)::bigint as paid_minor,
       (o.product_amount_final_minor - coalesce(mp.paid, 0))::bigint as pending_minor,
       o.delivered_at
  from orders o
  join merchants m on m.id = o.merchant_id
  left join riders r on r.id = o.rider_id
  left join (select order_id, sum(amount_minor) as paid from merchant_payments group by order_id) mp on mp.order_id = o.id
 where o.status in ('delivered','closed') and o.kind <> 'parcel'
   and o.product_amount_final_minor > coalesce(mp.paid, 0);

-- Liquidación de UNA moneda. Registra lo que REALMENTE se entregó/pagó. La diferencia NO se
-- ajusta sola: queda como saldo pendiente + incidente. El turno queda 'settled' cuando todas
-- las monedas quedan en cero.
create or replace function fn_settle_shift(p_shift uuid, p_currency text, p_declared bigint, p_method text, p_actor uuid)
returns jsonb language plpgsql as $$
declare s shifts; bal bigint; diff bigint; acct text; dir text; pending jsonb; remaining jsonb;
begin
  if p_actor is null then raise exception 'SETTLE_NEEDS_ACTOR: toda liquidación tiene un responsable'; end if;
  if p_declared < 0 then raise exception 'DECLARED_NEGATIVE'; end if;
  select * into s from shifts where id = p_shift for update;
  if s.status <> 'closing' then raise exception 'SHIFT_NOT_CLOSING'; end if;
  select balance_minor into bal from v_rider_balances where rider_id = s.rider_id and currency = p_currency;
  acct := case when p_method = 'transfer' then 'house_bank' else 'house_cash' end;
  dir := case when bal > 0 then 'rider_pays_house' when bal < 0 then 'house_pays_rider' else 'zero' end;
  diff := p_declared - abs(bal);
  if p_declared > 0 and bal <> 0 then
    perform fn_post_entry('shift_settlement', 'Liquidación turno ' || p_currency, jsonb_build_array(
      jsonb_build_object('type',acct,'currency',p_currency,'component','settlement',
                         'amount', case when bal > 0 then p_declared else -p_declared end),
      jsonb_build_object('type','rider_position','rider_id',s.rider_id,'currency',p_currency,'component','settlement',
                         'amount', case when bal > 0 then -p_declared else p_declared end)),
      p_actor::text, null, s.id, s.rider_id);
  end if;
  insert into shift_settlements(shift_id, currency, expected_minor, direction, declared_minor, difference_minor, method, settled_by)
  values (s.id, p_currency, abs(bal), dir, p_declared, diff, p_method, p_actor);
  if diff <> 0 then
    insert into incidents(severity, kind, rider_id, summary, context)
    values ('critical', 'cash_discrepancy', s.rider_id,
            'Diferencia en cierre de turno: ' || diff || ' ' || p_currency,
            jsonb_build_object('shift_id', s.id, 'currency', p_currency, 'expected', abs(bal), 'declared', p_declared, 'difference', diff));
  end if;

  select coalesce(jsonb_agg(jsonb_build_object('code', code, 'merchant', merchant, 'pending', pending_minor, 'currency', currency)), '[]')
    into pending from v_merchant_pending_orders where rider_id = s.rider_id;
  if jsonb_array_length(pending) > 0 and not exists (
       select 1 from incidents where kind = 'merchant_unpaid' and rider_id = s.rider_id and status in ('open','acknowledged')) then
    insert into incidents(severity, kind, rider_id, summary, context)
    values ('warning', 'merchant_unpaid', s.rider_id, 'Comercios sin pagar en pedidos de este repartidor',
            jsonb_build_object('orders', pending));
  end if;

  select jsonb_object_agg(currency, balance_minor) into remaining from v_rider_balances where rider_id = s.rider_id;
  if not exists (select 1 from v_rider_balances where rider_id = s.rider_id and balance_minor <> 0) then
    update shifts set status = 'settled', settled_at = now() where id = s.id;
  end if;
  return jsonb_build_object('currency', p_currency, 'expected', abs(bal), 'direction', dir, 'declared', p_declared,
                            'difference', diff, 'remaining_balances', remaining, 'merchant_pending', pending);
end $$;

-- ---------------------------------------------------------------------
-- 13. Vistas del panel del dueño
-- ---------------------------------------------------------------------
create or replace view v_merchant_payables as
select m.id as merchant_id, m.name, a.currency,
       -coalesce(sum(l.amount_minor),0)::bigint as owed_minor   -- > 0 = se le debe al comercio
  from merchants m
  join ledger_accounts a on a.type = 'merchant_payable' and a.merchant_id = m.id
  left join ledger_lines l on l.account_id = a.id
 group by m.id, a.currency;

create or replace view v_daily_delivery_revenue as
select date_trunc('day', e.created_at at time zone 'America/Santo_Domingo') as day, a.currency,
       -sum(l.amount_minor) filter (where l.component = 'delivery_fee_owner')::bigint as owner_revenue_minor,
       -sum(l.amount_minor) filter (where l.component = 'delivery_fee_rider')::bigint as riders_earnings_minor,
       -sum(l.amount_minor) filter (where l.component = 'tip')::bigint               as tips_minor,
       -sum(l.amount_minor) filter (where l.component = 'product')::bigint           as product_passthrough_minor,
       count(distinct e.order_id) filter (where e.kind = 'order_delivered')           as orders_delivered
  from ledger_entries e
  join ledger_lines l on l.entry_id = e.id
  join ledger_accounts a on a.id = l.account_id
 where e.kind in ('order_delivered','reversal')
   and l.component in ('delivery_fee_owner','delivery_fee_rider','tip','product')
 group by 1, 2;

create or replace view v_rider_stats_30d as
select r.id as rider_id,
       count(o.*) filter (where o.status in ('delivered','closed'))                       as delivered,
       count(o.*) filter (where o.status = 'failed_delivery')                              as failed,
       count(off.*)                                                                        as offers,
       count(off.*) filter (where off.status = 'won')                                      as offers_won,
       count(off.*) filter (where off.status in ('expired','rejected'))                    as offers_ignored,
       percentile_cont(0.5) within group (order by extract(epoch from (o.delivered_at - o.assigned_at)))
         filter (where o.delivered_at is not null)                                         as median_assign_to_deliver_s,
       (select count(*) from incidents i where i.rider_id = r.id and i.created_at > now() - interval '30 days'
          and i.severity <> 'info')                                                         as incidents
  from riders r
  left join dispatch_offers off on off.rider_id = r.id and off.sent_at > now() - interval '30 days'
  left join orders o on o.id = off.order_id and off.status = 'won'
 group by r.id;

-- ---------------------------------------------------------------------
-- 14. Seguridad: RLS. El panel LEE con su sesión (solo admins); toda ESCRITURA pasa por el
--     Worker con la clave de servicio, que audita. anon no ve nada.
-- ---------------------------------------------------------------------
do $$
declare t text;
begin
  foreach t in array array['admin_users','settings','categories','merchants','catalog_items','customers',
    'customer_addresses','riders','rider_status_events','shifts','commission_rules','delivery_tariffs','orders',
    'order_items','order_payments','merchant_payments','fx_rates','shift_settlements',
    'order_status_events','order_transitions','dispatch_offers','webhook_events','conversations',
    'messages','audio_transcriptions','ai_decisions','incidents','ledger_accounts','ledger_entries','ledger_lines',
    'ledger_component_rules'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists admin_read on %I', t);
    execute format('create policy admin_read on %I for select to authenticated using (is_admin())', t);
  end loop;
end $$;

-- Las vistas se ejecutan con permisos del que consulta (respetan RLS)
alter view v_rider_balances set (security_invoker = true);
alter view v_merchant_payables set (security_invoker = true);
alter view v_daily_delivery_revenue set (security_invoker = true);
alter view v_rider_stats_30d set (security_invoker = true);
alter view v_merchant_pending_orders set (security_invoker = true);

-- Las funciones que mueven dinero o estados no son invocables desde el navegador
do $$
declare f text;
begin
  foreach f in array array['fn_post_entry(text,text,jsonb,text,uuid,uuid,uuid)','fn_post_order_delivered(uuid,text)',
    'fn_reverse_entry(uuid,text,text)','fn_transition_order(uuid,order_status,actor_type,text,text,int)',
    'fn_set_rider_status(uuid,rider_status,text,numeric,uuid,text)','fn_claim_offer(uuid,text)',
    'fn_cash_advance(uuid,bigint,text,text,text)','fn_settle_shift(uuid,text,bigint,text,uuid)',
    'fn_record_merchant_payment(uuid,uuid,text,uuid,text,text,bigint,text,text)',
    'fn_fx_convert_rider(uuid,text,bigint,numeric,text)','fn_refresh_rider_load(uuid)',
    'fn_set_delivery_tariff(uuid,text,text,bigint,numeric,bigint,bigint,numeric,numeric,bigint,text)',
    'fn_account(ledger_account_type,uuid,uuid,text)'] loop
    execute format('revoke all on function %s from public', f);
    execute format('revoke all on function %s from anon, authenticated', f);
  end loop;
end $$;
