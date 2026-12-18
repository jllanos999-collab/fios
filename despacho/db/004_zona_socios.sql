-- =====================================================================
-- Despacho · Zona de cobertura, envíos fuera de zona con aprobación del dueño y socios.
-- Ejecutar DESPUÉS de 001, 002 y 003. Se puede ejecutar varias veces.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Zona de cobertura (la edita el dueño en el panel → Ajustes)
--    Centro + radio en línea recta. "dentro" y "fuera" orientan a la IA cuando el cliente
--    escribe un lugar sin mandar el pin; con pin manda el cálculo (determinístico).
-- ---------------------------------------------------------------------
insert into settings(key, value) values ('service_area', '{
  "nombre": "Higüey hasta La Otra Banda",
  "centro": {"lat": 18.6160, "lng": -68.7080},
  "radio_km": 8,
  "dentro": ["Higüey (todos sus sectores)", "La Otra Banda"],
  "fuera": ["Santo Domingo", "Santiago", "La Romana", "San Pedro de Macorís", "El Seibo", "Hato Mayor", "Miches",
            "Bávaro", "Punta Cana", "Verón", "Cap Cana", "Boca de Yuma", "San Rafael del Yuma", "Bayahíbe"],
  "envios_fuera": "Paquetes o productos se pueden enviar fuera de la zona por guagua o mensajería, con aprobación del encargado."
}') on conflict (key) do nothing;

create or replace function fn_zone_check(p_lat double precision, p_lng double precision)
returns jsonb language plpgsql stable as $$
declare z jsonb; km numeric;
begin
  select value into z from settings where key = 'service_area';
  if z is null or p_lat is null or p_lng is null then return jsonb_build_object('ok', true, 'sin_datos', true); end if;
  km := round(fn_haversine_km((z->'centro'->>'lat')::float8, (z->'centro'->>'lng')::float8, p_lat, p_lng)::numeric, 2);
  return jsonb_build_object('ok', km <= (z->>'radio_km')::numeric, 'km', km, 'radio_km', (z->>'radio_km')::numeric,
                            'zona', z->>'nombre');
end $$;

create or replace function fn_set_service_area(p_actor uuid, p_area jsonb)
returns jsonb language plpgsql as $$
declare la float8; ln float8; r numeric;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'ZONE_ONLY_OWNER'; end if;
  la := (p_area->'centro'->>'lat')::float8; ln := (p_area->'centro'->>'lng')::float8; r := (p_area->>'radio_km')::numeric;
  if la is null or ln is null or la not between 17 and 20.5 or ln not between -72.5 and -68 then raise exception 'ZONE_BAD_CENTER'; end if;
  if r is null or r < 0.5 or r > 80 then raise exception 'ZONE_BAD_RADIUS'; end if;
  if coalesce(trim(p_area->>'nombre'), '') = '' then raise exception 'ZONE_NAME_REQUIRED'; end if;
  insert into settings(key, value, updated_at) values ('service_area', p_area, now())
    on conflict (key) do update set value = excluded.value, updated_at = now();
  return p_area;
end $$;

-- ---------------------------------------------------------------------
-- 2. Envíos fuera de la zona: el dueño fija el costo, a dónde se lleva y aprueba (o rechaza)
-- ---------------------------------------------------------------------
create or replace function fn_approve_shipment(p_actor uuid, p_order uuid, p_fee bigint, p_drop_text text, p_note text default null)
returns orders language plpgsql as $$
declare o orders;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'APPROVAL_ONLY_OWNER'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'NOT_FOUND'; end if;
  if o.shipping_mode <> 'intercity' or o.status <> 'draft' or coalesce(o.owner_approval->>'status', '') <> 'pending' then
    raise exception 'APPROVAL_NOT_PENDING: %', o.code;
  end if;
  if p_fee is null or p_fee < 0 then raise exception 'BAD_NUMBER: costo'; end if;
  if coalesce(trim(p_drop_text), '') = '' then raise exception 'APPROVAL_NEEDS_DESTINATION: a dónde lleva el paquete el repartidor'; end if;
  update orders set delivery_fee_minor = p_fee,
         delivery_quote = jsonb_build_object('manual', true, 'por', 'dueño', 'nota', p_note),
         dropoff_text = p_drop_text,
         owner_approval = o.owner_approval || jsonb_build_object('status', 'approved', 'by', p_actor, 'at', now(), 'note', p_note),
         updated_at = now()
   where id = o.id returning * into o;
  update incidents set status = 'resolved', resolved_at = now(), resolved_by = p_actor, resolution = 'envío aprobado', blocking = false
   where order_id = o.id and kind = 'aprobacion_envio' and status in ('open','acknowledged');
  return o;
end $$;

create or replace function fn_reject_shipment(p_actor uuid, p_order uuid, p_reason text)
returns orders language plpgsql as $$
declare o orders;
begin
  if not exists (select 1 from admin_users where user_id = p_actor and role = 'owner') then raise exception 'APPROVAL_ONLY_OWNER'; end if;
  if coalesce(trim(p_reason), '') = '' then raise exception 'RESOLUTION_REQUIRED'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'NOT_FOUND'; end if;
  if o.status not in ('draft','awaiting_customer_confirmation') then raise exception 'APPROVAL_NOT_PENDING: %', o.code; end if;
  update orders set owner_approval = coalesce(o.owner_approval, '{}') ||
         jsonb_build_object('status', 'rejected', 'by', p_actor, 'at', now(), 'note', p_reason) where id = o.id;
  perform fn_transition_order(o.id, 'cancelled', 'owner', p_actor::text, 'envío rechazado: ' || p_reason);
  update incidents set status = 'resolved', resolved_at = now(), resolved_by = p_actor, resolution = 'envío rechazado: ' || p_reason,
         blocking = false
   where order_id = o.id and kind = 'aprobacion_envio' and status in ('open','acknowledged');
  select * into o from orders where id = p_order;
  return o;
end $$;

-- ---------------------------------------------------------------------
-- 3. Socios: comercios, cadenas, proveedores o mensajerías con las que se trabaja.
--    Sus números NO se tratan como clientes: el bot los reconoce y les da su propio menú.
-- ---------------------------------------------------------------------
create table if not exists partners (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  kind        text not null default 'comercio' check (kind in ('comercio','cadena','proveedor','mensajeria','otro')),
  merchant_id uuid references merchants(id) on delete set null,   -- si es un comercio del catálogo
  is_active   boolean not null default true,
  notes       text,
  created_at  timestamptz not null default now()
);
create table if not exists partner_contacts (
  wa_id        text primary key,                                 -- número tal como llega de WhatsApp (1809…)
  partner_id   uuid not null references partners(id) on delete cascade,
  contact_name text,
  created_at   timestamptz not null default now()
);
create index if not exists partner_contacts_partner on partner_contacts(partner_id);

alter table conversations drop constraint if exists conversations_role_check;
alter table conversations add constraint conversations_role_check check (role in ('customer','rider','partner','unknown'));

-- ¿Quién escribe? 1) repartidor activo, 2) contacto de un socio activo, 3) teléfono de un comercio activo, 4) cliente.
create or replace function fn_identify_contact(p_wa_id text)
returns jsonb language sql stable as $$
  with num as (select regexp_replace(coalesce(p_wa_id, ''), '\D', '', 'g') as d),
  rider as (select id from riders where wa_id = (select d from num) and is_active limit 1),
  socio as (
    select p.id, p.name, p.kind, p.merchant_id, c.contact_name from partner_contacts c join partners p on p.id = c.partner_id
     where c.wa_id = (select d from num) and p.is_active limit 1),
  comercio as (
    select m.id, m.name from merchants m, num
     where m.is_active and length(num.d) >= 10 and (
       regexp_replace(coalesce(m.phone, ''), '\D', '', 'g') = num.d or
       '1' || regexp_replace(coalesce(m.phone, ''), '\D', '', 'g') = num.d)
     limit 1)
  select case
    when exists (select 1 from rider) then jsonb_build_object('role', 'rider', 'rider_id', (select id from rider))
    when exists (select 1 from socio) then (select jsonb_build_object('role', 'partner', 'partner_id', id, 'name', name, 'kind', kind,
                                                                     'merchant_id', merchant_id, 'contact_name', contact_name) from socio)
    when exists (select 1 from comercio) then (select jsonb_build_object('role', 'partner', 'partner_id', null, 'name', name, 'kind', 'comercio',
                                                                        'merchant_id', id) from comercio)
    else jsonb_build_object('role', 'customer') end
$$;

-- Guarda un socio con sus números (reemplaza la lista de números)
create or replace function fn_save_partner(p_id uuid, p_name text, p_kind text, p_merchant uuid, p_active boolean,
                                           p_notes text, p_numbers jsonb)
returns uuid language plpgsql as $$
declare v uuid := p_id; n jsonb; d text;
begin
  if coalesce(trim(p_name), '') = '' then raise exception 'BAD_PARTNER: falta el nombre'; end if;
  if v is null then
    insert into partners(name, kind, merchant_id, is_active, notes) values (p_name, coalesce(p_kind, 'comercio'), p_merchant, coalesce(p_active, true), p_notes)
    returning id into v;
  else
    update partners set name = p_name, kind = coalesce(p_kind, 'comercio'), merchant_id = p_merchant, is_active = coalesce(p_active, true), notes = p_notes
     where id = v;
    if not found then raise exception 'NOT_FOUND'; end if;
  end if;
  delete from partner_contacts where partner_id = v;
  for n in select * from jsonb_array_elements(coalesce(p_numbers, '[]')) loop
    d := regexp_replace(coalesce(n->>'wa_id', ''), '\D', '', 'g');
    if length(d) = 10 then d := '1' || d; end if;
    if d !~ '^\d{11,15}$' then raise exception 'BAD_WA_ID: %', n->>'wa_id'; end if;
    if exists (select 1 from riders where wa_id = d and is_active) then raise exception 'WA_ID_IS_RIDER: %', d; end if;
    insert into partner_contacts(wa_id, partner_id, contact_name) values (d, v, nullif(trim(n->>'contact_name'), ''))
      on conflict (wa_id) do update set partner_id = excluded.partner_id, contact_name = excluded.contact_name;
  end loop;
  -- Las conversaciones abiertas de esos números pasan a ser de socio
  update conversations set role = 'partner', updated_at = now()
   where wa_id in (select wa_id from partner_contacts where partner_id = v) and role = 'customer';
  return v;
end $$;

-- ---------------------------------------------------------------------
-- 4. Seguridad: RLS en las tablas nuevas y funciones solo para el servidor
-- ---------------------------------------------------------------------
do $$
declare t text;
begin
  foreach t in array array['partners','partner_contacts'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists admin_read on %I', t);
    execute format('create policy admin_read on %I for select to authenticated using (is_admin())', t);
  end loop;
end $$;

do $$
declare f text;
begin
  foreach f in array array['fn_set_service_area(uuid,jsonb)', 'fn_approve_shipment(uuid,uuid,bigint,text,text)',
    'fn_reject_shipment(uuid,uuid,text)', 'fn_save_partner(uuid,text,text,uuid,boolean,text,jsonb)',
    'fn_identify_contact(text)', 'fn_zone_check(double precision,double precision)'] loop
    execute format('revoke all on function %s from public', f);
    execute format('revoke all on function %s from anon, authenticated', f);
    execute format('grant execute on function %s to service_role', f);   -- el Worker las usa
  end loop;
end $$;

-- Tablas nuevas: el Worker (service_role) necesita acceso explícito, igual que en 002
grant all on partners, partner_contacts to service_role;

-- Mismo endurecimiento que 003 (search_path fijo) para las funciones nuevas o recreadas
do $$ declare f record; begin
  for f in select p.oid::regprocedure as firma from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and (p.proname like 'fn\_%' or p.proname like 'trg\_%' or p.proname in ('immutable_join','is_admin'))
  loop execute format('alter function %s set search_path = public, pg_temp', f.firma); end loop; end $$;
