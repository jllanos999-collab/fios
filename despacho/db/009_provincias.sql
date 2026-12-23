-- =====================================================================
-- Despacho · Provincias como áreas de trabajo (re-ejecutable; DESPUÉS de 001–008).
-- Cada provincia tiene su zona, repartidores, comercios, precio de delivery y comisión.
--   · La primera es la zona que ya existía: nada cambia mientras sea la única.
--   · Tarifas y comisiones con area_id null = generales; si la provincia tiene la suya, gana la suya.
--   · Las provincias nuevas nacen cerradas (is_active = false) hasta que el dueño las abre.
-- =====================================================================
create table if not exists areas (
  id         uuid primary key default gen_random_uuid(),
  name       text not null check (length(trim(name)) between 2 and 60),
  is_active  boolean not null default false,
  zona       jsonb not null,      -- {nombre, centro{lat,lng}, radio_km, dentro[], fuera[], envios_fuera}
  created_at timestamptz not null default now()
);
create unique index if not exists areas_nombre on areas (lower(name));
alter table areas enable row level security;
drop policy if exists admin_read on areas;
create policy admin_read on areas for select to authenticated using (is_admin());
grant all on areas to service_role;

insert into areas(name, is_active, zona)
select 'La Altagracia', true, value from settings where key = 'service_area' and not exists (select 1 from areas);

-- La principal (la más antigua): a ella va lo que no diga provincia
create or replace function fn_area_principal() returns uuid
language sql stable set search_path = public, pg_temp as $$ select id from areas order by created_at, id limit 1 $$;
-- La única abierta, si solo hay una (con varias no se adivina: null)
create or replace function fn_area_unica() returns uuid
language sql stable set search_path = public, pg_temp as $$
  select (array_agg(id))[1] from areas where is_active having count(*) = 1 $$;

alter table riders           add column if not exists area_id uuid references areas(id);
alter table merchants        add column if not exists area_id uuid references areas(id);
alter table orders           add column if not exists area_id uuid references areas(id);
alter table customers        add column if not exists area_id uuid references areas(id);   -- la última donde pidió
alter table incidents        add column if not exists area_id uuid references areas(id);
alter table delivery_tariffs add column if not exists area_id uuid references areas(id);   -- null = general
alter table commission_rules add column if not exists area_id uuid references areas(id);   -- null = general
update riders    set area_id = fn_area_principal() where area_id is null;
update merchants set area_id = fn_area_principal() where area_id is null;
update orders    set area_id = fn_area_principal() where area_id is null;
alter table riders    alter column area_id set default fn_area_principal(), alter column area_id set not null;
alter table merchants alter column area_id set default fn_area_principal(), alter column area_id set not null;
create index if not exists orders_area on orders (area_id, created_at desc);
create index if not exists riders_area on riders (area_id);
create index if not exists merchants_area on merchants (area_id);

-- Las firmas anteriores se quitan: con las dos a la vez, la llamada sería ambigua
drop function if exists fn_zone_check(double precision, double precision);
drop function if exists fn_quote_delivery(text, double precision, double precision, double precision, double precision);
drop function if exists fn_set_delivery_tariff(uuid, text, text, bigint, numeric, bigint, bigint, numeric, numeric, bigint, text);
drop function if exists fn_set_service_area(uuid, jsonb);
drop function if exists fn_set_commission(uuid, int, text);
drop function if exists fn_list_merchants(text);
drop function if exists fn_search_catalog(text, uuid, text);
drop function if exists fn_search_all(text, uuid, text);
drop function if exists fn_dashboard();

-- ---------------------------------------------------------------------
-- Zona: ¿el punto queda dentro? Con p_area se mira solo esa; sin ella, la abierta que mejor le queda
-- ---------------------------------------------------------------------
create or replace function fn_zone_check(p_lat double precision, p_lng double precision, p_area uuid default null)
returns jsonb language plpgsql stable set search_path = public, pg_temp as $$
declare r record;
begin
  if p_lat is null or p_lng is null then return jsonb_build_object('ok', true, 'sin_datos', true); end if;
  select a.id, a.name, a.is_active, a.zona->>'nombre' as zona, (a.zona->>'radio_km')::numeric as radio,
         round(fn_haversine_km((a.zona->'centro'->>'lat')::float8, (a.zona->'centro'->>'lng')::float8, p_lat, p_lng)::numeric, 2) as km
    into r from areas a
   where case when p_area is null then a.is_active else a.id = p_area end
   order by fn_haversine_km((a.zona->'centro'->>'lat')::float8, (a.zona->'centro'->>'lng')::float8, p_lat, p_lng)
            / (a.zona->>'radio_km')::float8 limit 1;
  if not found then return jsonb_build_object('ok', true, 'sin_datos', true); end if;
  return jsonb_build_object('ok', r.km <= r.radio, 'km', r.km, 'radio_km', r.radio, 'zona', r.zona,
                            'area_id', r.id, 'area', r.name, 'abierta', r.is_active);
end $$;

create or replace function fn_area_en(p_lat double precision, p_lng double precision) returns uuid
language sql stable set search_path = public, pg_temp as $$
  select case when (z->>'ok')::boolean then (z->>'area_id')::uuid end from (select fn_zone_check(p_lat, p_lng) as z) t $$;

create or replace function fn_validar_zona(p_zona jsonb) returns void
language plpgsql immutable set search_path = public, pg_temp as $$
declare la float8; ln float8; r numeric;
begin
  la := (p_zona->'centro'->>'lat')::float8; ln := (p_zona->'centro'->>'lng')::float8; r := (p_zona->>'radio_km')::numeric;
  if la is null or ln is null or la not between 17 and 20.5 or ln not between -72.5 and -68 then raise exception 'ZONE_BAD_CENTER'; end if;
  if r is null or r < 0.5 or r > 80 then raise exception 'ZONE_BAD_RADIUS'; end if;
  if coalesce(trim(p_zona->>'nombre'), '') = '' then raise exception 'ZONE_NAME_REQUIRED'; end if;
end $$;

create or replace function fn_set_service_area(p_actor uuid, p_area jsonb, p_id uuid default null)
returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare v uuid := coalesce(p_id, fn_area_principal());
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'ZONE_ONLY_OWNER'; end if;
  perform fn_validar_zona(p_area);
  update areas set zona = p_area where id = v;
  if not found then raise exception 'NOT_FOUND: provincia'; end if;
  if v = fn_area_principal() then   -- copia para la versión anterior del servidor
    insert into settings(key, value, updated_at) values ('service_area', p_area, now())
      on conflict (key) do update set value = excluded.value, updated_at = now();
  end if;
  return p_area;
end $$;

-- ---------------------------------------------------------------------
-- La provincia de cada pedido y de cada alarma la pone la base, no el que llama
-- ---------------------------------------------------------------------
create or replace function trg_order_area() returns trigger
language plpgsql set search_path = public, pg_temp as $$
begin
  if new.status not in ('draft', 'awaiting_customer_confirmation') then return new; end if;
  new.area_id := coalesce((select area_id from merchants where id = new.merchant_id),
    case when new.pickup_lat is not null then fn_area_en(new.pickup_lat, new.pickup_lng) end,
    case when new.dropoff_lat is not null then fn_area_en(new.dropoff_lat, new.dropoff_lng) end,
    new.area_id, (select c.area_id from customers c join areas a on a.id = c.area_id and a.is_active where c.id = new.customer_id), fn_area_unica());
  if new.area_id is not null then
    update customers set area_id = new.area_id where id = new.customer_id and area_id is distinct from new.area_id;
  end if;
  return new;
end $$;
drop trigger if exists order_area on orders;
create trigger order_area before insert or update of merchant_id, pickup_lat, pickup_lng, dropoff_lat, dropoff_lng, area_id on orders
  for each row execute function trg_order_area();

create or replace function trg_incident_area() returns trigger
language plpgsql set search_path = public, pg_temp as $$
declare c conversations;
begin
  if new.area_id is not null then return new; end if;
  new.area_id := coalesce((select area_id from orders where id = new.order_id), (select area_id from riders where id = new.rider_id));
  if new.area_id is null and new.conversation_id is not null then
    select * into c from conversations where id = new.conversation_id;
    new.area_id := coalesce(
      (select area_id from orders where id::text = c.state->>'draft_order_id'),
      case when c.role = 'rider' then (select area_id from riders where wa_id = c.wa_id limit 1) end,
      (select m.area_id from partner_contacts pc join partners p on p.id = pc.partner_id join merchants m on m.id = p.merchant_id where pc.wa_id = c.wa_id limit 1),
      (select id from areas where id::text = c.state->>'area_id'),
      (select area_id from customers where wa_id = c.wa_id limit 1));
  end if;
  new.area_id := coalesce(new.area_id, fn_area_unica());
  return new;
end $$;
drop trigger if exists incident_area on incidents;
create trigger incident_area before insert on incidents for each row execute function trg_incident_area();

-- ---------------------------------------------------------------------
-- Dinero por provincia: las MISMAS fórmulas de siempre (001 y 005), más la provincia del pedido
-- ---------------------------------------------------------------------
create or replace view v_area_daily_revenue as
select date_trunc('day', e.created_at at time zone 'America/Santo_Domingo') as day, a.currency, o.area_id,
       -sum(l.amount_minor) filter (where l.component = 'delivery_fee_owner')::bigint as owner_revenue_minor,
       -sum(l.amount_minor) filter (where l.component = 'delivery_fee_rider')::bigint as riders_earnings_minor,
       -sum(l.amount_minor) filter (where l.component = 'tip')::bigint               as tips_minor,
       -sum(l.amount_minor) filter (where l.component = 'product')::bigint           as product_passthrough_minor,
       count(distinct e.order_id) filter (where e.kind = 'order_delivered')           as orders_delivered
  from ledger_entries e
  join ledger_lines l on l.entry_id = e.id
  join ledger_accounts a on a.id = l.account_id
  left join orders o on o.id = e.order_id
 where e.kind in ('order_delivered','reversal')
   and l.component in ('delivery_fee_owner','delivery_fee_rider','tip','product')
 group by 1, 2, 3;

create or replace view v_movimientos_area as
select v.*, coalesce(o.area_id, r.area_id,
         (select m.area_id from ledger_lines l join ledger_accounts a on a.id = l.account_id join merchants m on m.id = a.merchant_id
           where l.entry_id = v.entry_id limit 1)) as area_id
  from v_movimientos v left join orders o on o.id = v.order_id left join riders r on r.id = v.rider_id;
revoke all on v_area_daily_revenue, v_movimientos_area from anon, authenticated;
grant select on v_area_daily_revenue, v_movimientos_area to service_role;


-- Iguales que antes, más la provincia (la regla propia gana a la general)
create or replace function fn_quote_delivery(p_category text, p_from_lat double precision, p_from_lng double precision,
                                             p_to_lat double precision, p_to_lng double precision,
                                             p_area uuid default null)
returns jsonb language plpgsql stable set search_path = public, pg_temp as $$
declare t delivery_tariffs; km_line numeric; km numeric; fee bigint;
begin
  if p_from_lat is null or p_to_lat is null then raise exception 'QUOTE_NEEDS_COORDINATES'; end if;
  select * into t from delivery_tariffs
   where (category_id is null or category_id = p_category)
     and (area_id is null or area_id = coalesce(p_area, fn_area_unica())) and effective_from <= now()
   order by (area_id is not null) desc, (category_id is not null) desc, effective_from desc, id desc limit 1;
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

create or replace function fn_set_delivery_tariff(p_actor uuid, p_category text, p_currency text, p_base bigint,
                                                  p_included_km numeric, p_per_km bigint, p_min bigint, p_max_km numeric,
                                                  p_road_factor numeric, p_round_to bigint, p_note text default null, p_area uuid default null)
returns bigint language plpgsql set search_path = public, pg_temp as $$
declare v bigint;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then
    raise exception 'TARIFF_ONLY_OWNER';
  end if;
  insert into delivery_tariffs(category_id, currency, base_minor, included_km, per_km_minor, min_minor, max_km,
                               road_factor, round_to_minor, created_by, note, area_id)
  values (p_category, p_currency, p_base, p_included_km, p_per_km, p_min, p_max_km, p_road_factor, p_round_to, p_actor, p_note, p_area)
  returning id into v;
  return v;
end $$;

create or replace function fn_set_commission(p_actor uuid, p_bps int, p_note text default null, p_area uuid default null)
returns bigint language plpgsql set search_path = public, pg_temp as $$
declare v bigint;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'COMMISSION_ONLY_OWNER'; end if;
  insert into commission_rules(rider_share_bps, created_by, note, area_id) values (p_bps, p_actor, p_note, p_area) returning id into v;
  return v;
end $$;

create or replace function fn_transition_order(p_order uuid, p_to order_status, p_actor actor_type,
                                               p_actor_id text default null, p_reason text default null,
                                               p_expected_version int default null)
returns orders language plpgsql set search_path = public, pg_temp as $$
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
     where rider_id is null and (category_id is null or category_id = o.category_id)
       and (area_id is null or area_id = o.area_id) and effective_from <= now()
     order by (area_id is not null) desc, (category_id is not null) desc, effective_from desc, id desc limit 1;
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

create or replace function fn_list_merchants(p_category text default null, p_area uuid default null)
returns jsonb language sql stable set search_path = public, pg_temp as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'category', category_id, 'address', address_text,
           'has_menu', exists (select 1 from merchant_menus mm where mm.merchant_id = m.id and mm.image_status = 'lista')) order by name), '[]')
    from merchants m where m.is_active and exists (select 1 from areas ar where ar.id = m.area_id and ar.is_active)
     and (p_area is null or m.area_id = p_area) and (p_category is null or category_id = p_category)
$$;

create or replace function fn_search_catalog(p_query text, p_merchant uuid default null, p_category text default null, p_area uuid default null)
returns jsonb language sql stable set search_path = public, pg_temp as $$
  with q as (select nullif(trim(coalesce(p_query, '')), '') as t),
  r as (
    select ci.id, ci.name, ci.description, ci.is_available, ci.requires_prescription, ci.image_status, ci.image_info,
           m.id as merchant_id, m.name as merchant, m.category_id,
           ci.last_verified_at < now() - ((select value #>> '{}' from settings where key = 'price_stale_days') || ' days')::interval as stale,
           case when (select t from q) is null then 0
                else ts_rank(ci.search, websearch_to_tsquery('spanish', (select t from q)))
                   + case when lower(ci.name) like '%' || lower((select t from q)) || '%' then 1 else 0 end end as rank
      from catalog_items ci join merchants m on m.id = ci.merchant_id
     where m.is_active and exists (select 1 from areas ar where ar.id = m.area_id and ar.is_active)
       and (p_area is null or m.area_id = p_area)
       and (p_merchant is null or m.id = p_merchant)
       and (p_category is null or m.category_id = p_category)
       and ((select t from q) is null
            or ci.search @@ websearch_to_tsquery('spanish', (select t from q))
            or lower(ci.name) like '%' || lower((select t from q)) || '%'
            or lower(m.name) like '%' || lower((select t from q)) || '%'))
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'description', description,
           'available', is_available, 'merchant_id', merchant_id, 'merchant', merchant, 'category', category_id,
           'requires_prescription', requires_prescription, 'has_image', coalesce(image_status = 'lista', false),
           'price_is_reference', stale)
           || case when image_status = 'lista' then jsonb_build_object('image_shows', image_info->>'descripcion') else '{}'::jsonb end
           order by rank desc, name), '[]')
    from (select * from r order by rank desc, name limit 8) x
$$;

create or replace function fn_search_all(p_query text, p_merchant uuid default null, p_category text default null, p_area uuid default null)
returns jsonb language sql stable set search_path = public, pg_temp as $$
  with q as (select nullif(trim(coalesce(p_query, '')), '') as t),
  mm as (
    select x.id, x.merchant_id, m.name as merchant, m.category_id, x.title, left(x.texto, 2500) as texto, x.created_at
      from merchant_menus x join merchants m on m.id = x.merchant_id
     where m.is_active and x.image_status = 'lista' and exists (select 1 from areas ar where ar.id = m.area_id and ar.is_active)
       and (p_area is null or m.area_id = p_area)
       and (p_merchant is null or m.id = p_merchant)
       and (p_category is null or m.category_id = p_category)
       and ((select t from q) is null
            or to_tsvector('spanish', x.texto) @@ websearch_to_tsquery('spanish', (select t from q))
            or lower(x.texto) like '%' || lower((select t from q)) || '%'
            or lower(m.name) like '%' || lower((select t from q)) || '%'
            or lower((select t from q)) like '%' || lower(m.name) || '%')
     order by m.name, x.created_at limit 6)
  select jsonb_build_object('items', fn_search_catalog(p_query, p_merchant, p_category, p_area),
    'menus', (select coalesce(jsonb_agg(jsonb_build_object('menu_id', id, 'merchant_id', merchant_id, 'merchant', merchant,
       'category', category_id, 'title', title, 'dice', texto) order by merchant, created_at), '[]') from mm))
$$;

create or replace function fn_rank_riders(p_order uuid, p_round int default 1)
returns table(rider_id uuid, wa_id text, full_name text, status rider_status, score numeric, breakdown jsonb)
language sql stable set search_path = public, pg_temp as $$
  with o as (
    select o.*, coalesce(m.lat, o.pickup_lat) as plat, coalesce(m.lng, o.pickup_lng) as plng
      from orders o left join merchants m on m.id = o.merchant_id where o.id = p_order),
  base as (
    select r.*, fn_es_dueno(r.wa_id) as dueno,
      (select count(*) from orders x where x.rider_id = r.id and x.status in ('assigned','at_pickup','picked_up','at_dropoff')) as active,
      (select count(*) from orders x where x.rider_id = r.id and x.assigned_at > date_trunc('day', now() at time zone 'America/Santo_Domingo') at time zone 'America/Santo_Domingo') as today,
      s.delivered, s.failed, s.offers, s.offers_ignored, s.median_assign_to_deliver_s::numeric as median_assign_to_deliver_s, s.incidents,
      case when r.last_lat is null or (select plat from o) is null then null
           else fn_haversine_km(r.last_lat, r.last_lng, (select plat from o), (select plng from o))::numeric end as km
      from riders r left join v_rider_stats_30d s on s.rider_id = r.id
     where r.is_active
       and ((select area_id from o) is null or r.area_id = (select area_id from o))   -- cada provincia con sus repartidores
       and (r.status in ('available','busy','unconfirmed') or (r.status = 'off_shift' and fn_es_dueno(r.wa_id)))
       and r.wa_id is distinct from (select c.wa_id from customers c where c.id = (select customer_id from o))
       and (cardinality(r.skills) = 0 or (select category_id from o) = any(r.skills))
       and not exists (select 1 from dispatch_offers d where d.order_id = p_order and d.rider_id = r.id and d.round = p_round)),
  sc as (
    select b.*,
      case when km is null then 0.5 else 1 - least(km / 5.0, 1) end as s_cerca,
      case when coalesce(delivered,0) + coalesce(failed,0) < 10 then 0.9 else delivered::numeric / (delivered + failed) end as s_cumple,
      case when coalesce(offers,0) < 10 then 0.8 else 1 - offers_ignored::numeric / offers end as s_responde,
      case when median_assign_to_deliver_s is null then 0.5 else 1 - least(median_assign_to_deliver_s / 3600.0, 1) end as s_rapidez,
      1 - least(coalesce(incidents,0) / 5.0, 1) as s_limpio,
      1 - least(today / 8.0, 1) as s_equidad
      from base b where b.active < b.max_concurrent)
  select id, sc.wa_id, sc.full_name, sc.status,
         round(0.30*s_cerca + 0.20*s_cumple + 0.15*s_responde + 0.15*s_rapidez + 0.10*s_limpio + 0.10*s_equidad
               - case when sc.status = 'unconfirmed' then 0.2 else 0 end, 3) as score,
         jsonb_build_object('cerca', round(s_cerca,2), 'km', round(km::numeric,2), 'cumplimiento', round(s_cumple,2),
                            'respuesta', round(s_responde,2), 'rapidez', round(s_rapidez,2), 'limpieza', round(s_limpio,2),
                            'equidad', round(s_equidad,2), 'pedidos_hoy', today, 'dueno', sc.dueno)
    from sc order by sc.dueno, score desc
$$;

create or replace function fn_dashboard(p_area uuid default null) returns jsonb language sql stable set search_path = public, pg_temp as $$
  select jsonb_build_object(
    'riders', (select coalesce(jsonb_agg(x order by x->>'nombre'), '[]') from (
        select jsonb_build_object('id', r.id, 'nombre', r.full_name, 'estado', r.status, 'wa_id', r.wa_id,
          'saldo', (select jsonb_object_agg(b.currency, b.balance_minor) from v_rider_balances b where b.rider_id = r.id),
          'activos', (select count(*) from orders o where o.rider_id = r.id and o.status in ('assigned','at_pickup','picked_up','at_dropoff')),
          'turno', (select status from shifts s where s.rider_id = r.id and s.status in ('open','closing') limit 1)) as x
        from riders r where r.is_active and (p_area is null or r.area_id = p_area)) t),
    'comercios_pendientes', (select coalesce(jsonb_agg(to_jsonb(p) order by p.delivered_at), '[]') from v_merchant_pending_orders p
                             where p_area is null or p.merchant_id in (select id from merchants where area_id = p_area)),
    'deuda_comercios', (select coalesce(jsonb_agg(to_jsonb(m)), '[]') from v_merchant_payables m where owed_minor <> 0
                         and (p_area is null or m.merchant_id in (select id from merchants where area_id = p_area))),
    'ganancias_hoy', (select coalesce(jsonb_agg(to_jsonb(g)), '[]') from (
        select day, currency, sum(owner_revenue_minor)::bigint as owner_revenue_minor, sum(riders_earnings_minor)::bigint as riders_earnings_minor,
               sum(tips_minor)::bigint as tips_minor, sum(product_passthrough_minor)::bigint as product_passthrough_minor,
               sum(orders_delivered)::bigint as orders_delivered
          from v_area_daily_revenue where p_area is null or area_id = p_area group by day, currency) g
                       where g.day = date_trunc('day', now() at time zone 'America/Santo_Domingo')),
    'pedidos_activos', (select coalesce(jsonb_object_agg(status, n), '{}') from (
        select status, count(*) n from orders where status not in ('closed','cancelled','delivered','draft')
           and (p_area is null or area_id = p_area) group by status) a),
    'entregados_hoy', (select count(*) from orders where delivered_at >= date_trunc('day', now() at time zone 'America/Santo_Domingo') at time zone 'America/Santo_Domingo'
                         and (p_area is null or area_id = p_area)),
    'incidentes_abiertos', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'severidad', severity, 'tipo', kind,
         'resumen', summary, 'creado', created_at, 'reconocido', acked_at is not null) order by created_at desc), '[]')
         from incidents where status in ('open','acknowledged')),
    'tasa', (select usd_to_dop from fx_rates where effective_from <= now() order by effective_from desc limit 1),
    'tarifa', (select to_jsonb(t) from delivery_tariffs t where category_id is null and effective_from <= now()
                 and (area_id is null or area_id = coalesce(p_area, fn_area_unica())) order by (area_id is not null) desc, effective_from desc, id desc limit 1),
    'comision_bps', (select rider_share_bps from commission_rules where rider_id is null and category_id is null and effective_from <= now()
                 and (area_id is null or area_id = coalesce(p_area, fn_area_unica())) order by (area_id is not null) desc, effective_from desc, id desc limit 1)
  )
$$;

-- ---------------------------------------------------------------------
-- Lo que hace el dueño: agregar, renombrar, abrir/cerrar y borrar provincias
-- ---------------------------------------------------------------------
create or replace function fn_areas() returns jsonb
language sql stable set search_path = public, pg_temp as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', a.id, 'name', a.name, 'is_active', a.is_active, 'zona', a.zona,
      'repartidores', (select count(*) from riders r where r.area_id = a.id and r.is_active),
      'comercios', (select count(*) from merchants m where m.area_id = a.id and m.is_active),
      'vacia', not exists (select 1 from riders where area_id = a.id) and not exists (select 1 from merchants where area_id = a.id)
               and not exists (select 1 from orders where area_id = a.id),
      'tarifa', (select to_jsonb(t) from delivery_tariffs t where t.category_id is null and (t.area_id is null or t.area_id = a.id)
                  and t.effective_from <= now() order by (t.area_id is not null) desc, t.effective_from desc, id desc limit 1),
      'comision_bps', (select c.rider_share_bps from commission_rules c where c.rider_id is null and c.category_id is null
                  and (c.area_id is null or c.area_id = a.id) and c.effective_from <= now()
                  order by (c.area_id is not null) desc, c.effective_from desc, id desc limit 1)) order by a.created_at, a.id), '[]')
    from areas a
$$;

create or replace function fn_create_area(p_actor uuid, p_name text, p_zona jsonb, p_copiar_de uuid default null)
returns uuid language plpgsql set search_path = public, pg_temp as $$
declare v uuid; de uuid := coalesce(p_copiar_de, fn_area_principal());
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'AREA_ONLY_OWNER'; end if;
  if length(trim(coalesce(p_name, ''))) not between 2 and 60 then raise exception 'AREA_NAME_REQUIRED'; end if;
  if exists (select 1 from areas where lower(name) = lower(trim(p_name))) then raise exception 'AREA_DUPLICATE'; end if;
  perform fn_validar_zona(p_zona);
  insert into areas(name, zona) values (trim(p_name), p_zona) returning id into v;
  -- Empieza con los precios y la comisión vigentes de la otra, ya como propios: cambiar uno no toca al otro
  insert into delivery_tariffs(category_id, currency, base_minor, included_km, per_km_minor, min_minor, max_km, road_factor, round_to_minor, created_by, note, area_id)
  select distinct on (category_id) category_id, currency, base_minor, included_km, per_km_minor, min_minor, max_km, road_factor, round_to_minor, p_actor, 'copiada al agregar la provincia', v
    from delivery_tariffs where (area_id is null or area_id = de) and effective_from <= now()
   order by category_id, (area_id is not null) desc, effective_from desc, id desc;
  insert into commission_rules(category_id, rider_share_bps, created_by, note, area_id)
  select distinct on (category_id) category_id, rider_share_bps, p_actor, 'copiada al agregar la provincia', v
    from commission_rules where rider_id is null and (area_id is null or area_id = de) and effective_from <= now()
   order by category_id, (area_id is not null) desc, effective_from desc, id desc;
  return v;
end $$;

-- p_accion: 'renombrar' (p_name) | 'abrir' | 'cerrar' | 'borrar' (solo si nunca se usó)
create or replace function fn_update_area(p_actor uuid, p_id uuid, p_accion text, p_name text default null)
returns void language plpgsql set search_path = public, pg_temp as $$
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'AREA_ONLY_OWNER'; end if;
  perform 1 from areas for update;   -- dos cambios a la vez no pueden dejar todo cerrado
  if not exists (select 1 from areas where id = p_id) then raise exception 'NOT_FOUND: provincia'; end if;
  if p_accion in ('cerrar', 'borrar') and not exists (select 1 from areas where is_active and id <> p_id) then raise exception 'AREA_LAST_ACTIVE'; end if;
  if p_accion = 'renombrar' then
    if length(trim(coalesce(p_name, ''))) not between 2 and 60 then raise exception 'AREA_NAME_REQUIRED'; end if;
    if exists (select 1 from areas where lower(name) = lower(trim(p_name)) and id <> p_id) then raise exception 'AREA_DUPLICATE'; end if;
    update areas set name = trim(p_name) where id = p_id;
  elsif p_accion = 'abrir' then update areas set is_active = true where id = p_id;
  elsif p_accion = 'cerrar' then update areas set is_active = false where id = p_id;
  elsif p_accion = 'borrar' then
    if exists (select 1 from riders where area_id = p_id) or exists (select 1 from merchants where area_id = p_id)
       or exists (select 1 from orders where area_id = p_id) then raise exception 'AREA_NOT_EMPTY'; end if;
    update customers set area_id = null where area_id = p_id;
    update incidents set area_id = null where area_id = p_id;
    delete from delivery_tariffs where area_id = p_id;
    delete from commission_rules where area_id = p_id;
    delete from areas where id = p_id;
  else raise exception 'BAD_ACTION'; end if;
end $$;

-- Solo el Worker (service_role) ejecuta estas funciones
do $$ declare f record; begin
  for f in select p.oid::regprocedure as firma from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where n.nspname = 'public' and p.proname in ('fn_area_principal','fn_area_unica','fn_zone_check','fn_area_en','fn_validar_zona','fn_set_service_area',
              'fn_quote_delivery','fn_set_delivery_tariff','fn_set_commission','fn_transition_order','fn_list_merchants','fn_search_catalog','fn_search_all',
              'fn_rank_riders','fn_dashboard','fn_areas','fn_create_area','fn_update_area','trg_order_area','trg_incident_area')
  loop
    execute format('revoke all on function %s from public, anon, authenticated', f.firma);
    execute format('grant execute on function %s to service_role', f.firma);
  end loop;
end $$;
