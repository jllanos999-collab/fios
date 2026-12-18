-- =====================================================================
-- Despacho · Fase 3 · Soporte del orquestador, el simulador y el panel.
-- Ejecutar DESPUÉS de 001_schema.sql. Se puede ejecutar varias veces.
-- =====================================================================

-- Bandeja del simulador: lo que el sistema "envía" a cada teléfono de prueba
create table if not exists sim_outbox (
  id         bigint generated always as identity primary key,
  wa_id      text not null,
  payload    jsonb not null,        -- {texto, botones:[{id,titulo}], ubicacion?, imagen?}
  created_at timestamptz not null default now()
);
create index if not exists sim_outbox_wa on sim_outbox(wa_id, id);

-- Acciones propuestas que esperan un "Sí" de la persona (confirmaciones con botones)
create table if not exists pending_actions (
  id              uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references conversations(id),
  kind            text not null,     -- confirm_commands | ask_currency | confirm_off_shift
  payload         jsonb not null,    -- {commands:[...], motivos:[...], ...}
  question        text not null,
  status          text not null default 'open' check (status in ('open','accepted','rejected','expired')),
  created_at      timestamptz not null default now(),
  resolved_at     timestamptz,
  expires_at      timestamptz not null default now() + interval '10 minutes'
);
create index if not exists pending_open on pending_actions(conversation_id) where status = 'open';

-- Tolerancia del ticket contra lo estimado antes de pedirle aprobación al cliente
insert into settings(key, value) values ('ticket_tolerance_pct', '15') on conflict (key) do nothing;

-- Rondas de despacho: si un pedido quedó sin repartidor y se reintenta, empieza una ronda nueva
-- (se le puede volver a ofrecer a quien antes no pudo).
alter table dispatch_offers add column if not exists round int not null default 1;
alter table dispatch_offers drop constraint if exists dispatch_offers_order_id_rider_id_key;
create unique index if not exists offers_round_uniq on dispatch_offers(order_id, rider_id, round);

-- Comercios activos (para la herramienta list_merchants)
create or replace function fn_list_merchants(p_category text default null)
returns jsonb language sql stable as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'category', category_id,
                                               'address', address_text) order by name), '[]')
    from merchants where is_active and (p_category is null or category_id = p_category)
$$;

-- Búsqueda de catálogo: texto completo en español + coincidencia parcial. Nunca devuelve inactivos.
create or replace function fn_search_catalog(p_query text, p_merchant uuid default null, p_category text default null)
returns jsonb language sql stable as $$
  with q as (select nullif(trim(coalesce(p_query, '')), '') as t),
  r as (
    select ci.id, ci.name, ci.description, ci.is_available, ci.requires_prescription, ci.image_path,
           m.id as merchant_id, m.name as merchant, m.category_id,
           ci.last_verified_at < now() - ((select value #>> '{}' from settings where key = 'price_stale_days') || ' days')::interval as stale,
           case when (select t from q) is null then 0
                else ts_rank(ci.search, websearch_to_tsquery('spanish', (select t from q)))
                   + case when lower(ci.name) like '%' || lower((select t from q)) || '%' then 1 else 0 end end as rank
      from catalog_items ci join merchants m on m.id = ci.merchant_id
     where m.is_active
       and (p_merchant is null or m.id = p_merchant)
       and (p_category is null or m.category_id = p_category)
       and ((select t from q) is null
            or ci.search @@ websearch_to_tsquery('spanish', (select t from q))
            or lower(ci.name) like '%' || lower((select t from q)) || '%'
            or lower(m.name) like '%' || lower((select t from q)) || '%'))
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'description', description,
           'available', is_available, 'merchant_id', merchant_id, 'merchant', merchant, 'category', category_id,
           'requires_prescription', requires_prescription, 'has_image', image_path is not null,
           'price_is_reference', stale) order by rank desc, name), '[]')
    from (select * from r order by rank desc, name limit 8) x
$$;

-- Ranking de repartidores para un pedido (explicable: devuelve el desglose)
drop function if exists fn_rank_riders(uuid);
create or replace function fn_rank_riders(p_order uuid, p_round int default 1)
returns table(rider_id uuid, wa_id text, full_name text, status rider_status, score numeric, breakdown jsonb)
language sql stable as $$
  with o as (
    select o.*, coalesce(m.lat, o.pickup_lat) as plat, coalesce(m.lng, o.pickup_lng) as plng
      from orders o left join merchants m on m.id = o.merchant_id where o.id = p_order),
  base as (
    select r.*,
      (select count(*) from orders x where x.rider_id = r.id and x.status in ('assigned','at_pickup','picked_up','at_dropoff')) as active,
      (select count(*) from orders x where x.rider_id = r.id and x.assigned_at > date_trunc('day', now() at time zone 'America/Santo_Domingo') at time zone 'America/Santo_Domingo') as today,
      s.delivered, s.failed, s.offers, s.offers_ignored, s.median_assign_to_deliver_s::numeric as median_assign_to_deliver_s, s.incidents,
      case when r.last_lat is null or (select plat from o) is null then null
           else fn_haversine_km(r.last_lat, r.last_lng, (select plat from o), (select plng from o))::numeric end as km
      from riders r left join v_rider_stats_30d s on s.rider_id = r.id
     where r.is_active and r.status in ('available','busy','unconfirmed')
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
                            'equidad', round(s_equidad,2), 'pedidos_hoy', today)
    from sc order by score desc
$$;

-- Todo lo que muestra la pantalla "Hoy" del panel, en una sola llamada
create or replace function fn_dashboard() returns jsonb language sql stable as $$
  select jsonb_build_object(
    'riders', (select coalesce(jsonb_agg(x order by x->>'nombre'), '[]') from (
        select jsonb_build_object('id', r.id, 'nombre', r.full_name, 'estado', r.status, 'wa_id', r.wa_id,
          'saldo', (select jsonb_object_agg(b.currency, b.balance_minor) from v_rider_balances b where b.rider_id = r.id),
          'activos', (select count(*) from orders o where o.rider_id = r.id and o.status in ('assigned','at_pickup','picked_up','at_dropoff')),
          'turno', (select status from shifts s where s.rider_id = r.id and s.status in ('open','closing') limit 1)) as x
        from riders r where r.is_active) t),
    'comercios_pendientes', (select coalesce(jsonb_agg(to_jsonb(p) order by p.delivered_at), '[]') from v_merchant_pending_orders p),
    'deuda_comercios', (select coalesce(jsonb_agg(to_jsonb(m)), '[]') from v_merchant_payables m where owed_minor <> 0),
    'ganancias_hoy', (select coalesce(jsonb_agg(to_jsonb(g)), '[]') from v_daily_delivery_revenue g
                       where g.day = date_trunc('day', now() at time zone 'America/Santo_Domingo')),
    'pedidos_activos', (select coalesce(jsonb_object_agg(status, n), '{}') from (
        select status, count(*) n from orders where status not in ('closed','cancelled','delivered','draft') group by status) a),
    'entregados_hoy', (select count(*) from orders where delivered_at >= date_trunc('day', now() at time zone 'America/Santo_Domingo') at time zone 'America/Santo_Domingo'),
    'incidentes_abiertos', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'severidad', severity, 'tipo', kind,
         'resumen', summary, 'creado', created_at, 'reconocido', acked_at is not null) order by created_at desc), '[]')
         from incidents where status in ('open','acknowledged')),
    'tasa', (select usd_to_dop from fx_rates where effective_from <= now() order by effective_from desc limit 1),
    'tarifa', (select to_jsonb(t) from delivery_tariffs t where category_id is null and effective_from <= now() order by effective_from desc limit 1),
    'comision_bps', (select rider_share_bps from commission_rules where rider_id is null and category_id is null order by effective_from desc limit 1)
  )
$$;

-- Tasa del día y comisión: solo el dueño (las llama el Worker con el usuario del panel)
create or replace function fn_set_fx_rate(p_actor uuid, p_rate numeric, p_note text default null)
returns bigint language plpgsql as $$
declare v bigint;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'FX_ONLY_OWNER'; end if;
  if p_rate is null or p_rate < 30 or p_rate > 150 then raise exception 'FX_RATE_OUT_OF_RANGE: %', p_rate; end if;
  insert into fx_rates(usd_to_dop, set_by, note) values (p_rate, p_actor, p_note) returning id into v;
  return v;
end $$;

create or replace function fn_set_commission(p_actor uuid, p_bps int, p_note text default null)
returns bigint language plpgsql as $$
declare v bigint;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'COMMISSION_ONLY_OWNER'; end if;
  insert into commission_rules(rider_share_bps, created_by, note) values (p_bps, p_actor, p_note) returning id into v;
  return v;
end $$;

-- RLS en las tablas nuevas (el panel lee por la API del Worker; anon no ve nada)
alter table sim_outbox enable row level security;
alter table pending_actions enable row level security;

-- El Worker usa service_role: necesita permisos explícitos sobre tablas y funciones
grant usage on schema public to service_role;
grant all on all tables in schema public to service_role;
grant usage, select on all sequences in schema public to service_role;
grant execute on all functions in schema public to service_role;
