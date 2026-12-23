-- Prioridad del despacho (re-ejecutable):
--   1. repartidores disponibles, 2. el dueño como último recurso (aunque no haya abierto turno; en pausa no).
--   Quien hizo el pedido nunca recibe la oferta ni puede tomarla.
-- El dueño se reconoce por su WhatsApp de alertas en admin_users.
create or replace function fn_es_dueno(p_wa text) returns boolean
language sql stable set search_path = public, pg_temp as $$
  select exists (select 1 from admin_users where role = 'owner' and alert_wa_id = p_wa)
$$;
revoke all on function fn_es_dueno(text) from public, anon, authenticated;
grant execute on function fn_es_dueno(text) to service_role;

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

create or replace function fn_claim_offer(p_offer uuid, p_rider_wa text)
returns jsonb language plpgsql set search_path = public, pg_temp as $$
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
  if r.wa_id = (select wa_id from customers where id = o.customer_id) then   -- nadie se lleva su propio pedido
    update dispatch_offers set status = 'rejected', responded_at = now() where id = off.id;
    return jsonb_build_object('result','own_order','order_code',o.code);
  end if;
  if r.status = 'off_shift' and r.is_active and fn_es_dueno(r.wa_id) then   -- último recurso: al aceptar se le abre turno
    r := fn_set_rider_status(r.id, 'available', 'button', null, null, 'aceptó como último recurso');
  end if;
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
