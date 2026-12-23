-- Provincias: cada una con su zona, precio, comisión, repartidores y comercios
do $$
declare dueno uuid; p uuid; r uuid; m uuid; mp uuid; c uuid; o orders; q jsonb; antes jsonb; n int; rid uuid;
  z jsonb := '{"nombre":"La Romana","centro":{"lat":18.42332,"lng":-68.96635},"radio_km":8,"dentro":["La Romana"],"fuera":[]}';
begin
  select user_id into dueno from admin_users where role = 'owner' limit 1;
  p := fn_area_principal();
  if fn_area_unica() <> p then raise exception 'la primera debe ser la única'; end if;
  antes := fn_quote_delivery('comida', 18.61, -68.70, 18.62, -68.71);
  begin perform fn_create_area(gen_random_uuid(), 'X1', z); raise exception 'debía fallar'; exception when others then if sqlerrm not like 'AREA_ONLY_OWNER%' then raise; end if; end;
  r := fn_create_area(dueno, 'La Romana', z);
  begin perform fn_create_area(dueno, 'la romana ', z); raise exception 'debía fallar'; exception when others then if sqlerrm not like 'AREA_DUPLICATE%' then raise; end if; end;
  if (fn_zone_check(18.4233, -68.9663)->>'ok')::boolean then raise exception 'cerrada: no debe atender'; end if;
  begin perform fn_update_area(dueno, p, 'cerrar'); raise exception 'debía fallar'; exception when others then if sqlerrm not like 'AREA_LAST_ACTIVE%' then raise; end if; end;
  insert into merchants(name, category_id, lat, lng, area_id) values ('Pollo Romana', 'comida', 18.424, -68.966, r) returning id into m;
  if fn_list_merchants()::text like '%Pollo Romana%' then raise exception 'comercio de provincia cerrada no se ofrece'; end if;
  perform fn_update_area(dueno, r, 'abrir');
  if fn_zone_check(18.4233, -68.9663)->>'area_id' <> r::text then raise exception 'zona nueva'; end if;
  if (fn_zone_check(18.4233, -68.9663, p)->>'ok')::boolean then raise exception 'no pertenece a la primera'; end if;
  if fn_list_merchants(null, p)::text like '%Pollo Romana%' or fn_list_merchants(null, r)::text not like '%Pollo Romana%' then raise exception 'lista por provincia'; end if;

  perform fn_set_delivery_tariff(dueno, null, 'DOP', 50000, 2, 0, 50000, 15, 1.35, 2500, null, r);
  perform fn_set_commission(dueno, 7500, null, r);
  if fn_quote_delivery('comida', 18.61, -68.70, 18.62, -68.71, p)->'fee_minor' <> antes->'fee_minor' then raise exception 'cambió el precio de la primera'; end if;
  if (fn_quote_delivery('comida', 18.424, -68.966, 18.425, -68.967, r)->>'fee_minor')::int <> 50000 then raise exception 'precio propio'; end if;

  insert into customers(wa_id, name) values ('18090003030', 'Romano') returning id into c;
  insert into orders(kind, category_id, customer_id, merchant_id, dropoff_lat, dropoff_lng, delivery_fee_minor, product_amount_estimated_minor, payment_plan)
    values ('catalog', 'comida', c, m, 18.425, -68.967, 50000, 10000, '{"method":"cash"}') returning * into o;
  if o.area_id <> r then raise exception 'el pedido toma la provincia del comercio'; end if;
  if (select area_id from customers where id = c) <> r then raise exception 'última provincia del cliente'; end if;
  perform fn_transition_order(o.id, 'awaiting_customer_confirmation', 'ai');
  o := fn_transition_order(o.id, 'confirmed', 'customer');
  if o.rider_share_bps <> 7500 then raise exception 'comisión propia, no %', o.rider_share_bps; end if;
  insert into riders(wa_id, full_name, status, area_id) values ('18090003031', 'Rider Romana', 'available', r) returning id into rid;
  select count(*) into n from fn_rank_riders(o.id) where rider_id <> rid;
  if n <> 0 then raise exception 'se ofreció a repartidores de otra provincia'; end if;
  select count(*) into n from fn_rank_riders(o.id) where rider_id = rid;
  if n <> 1 then raise exception 'falta el repartidor de la provincia'; end if;
  insert into incidents(severity, kind, summary, order_id) values ('info', 'prueba', 'x', o.id);
  if (select area_id from incidents where order_id = o.id and kind = 'prueba') <> r then raise exception 'provincia de la alarma'; end if;
  if jsonb_array_length(fn_dashboard(r)->'riders') <> 1 then raise exception 'tablero por provincia'; end if;
  if (fn_dashboard(r)->>'comision_bps')::int <> 7500 then raise exception 'comisión en tablero'; end if;
  begin perform fn_update_area(dueno, r, 'borrar'); raise exception 'debía fallar'; exception when others then if sqlerrm not like 'AREA_NOT_EMPTY%' then raise; end if; end;
  -- pin sin comercio: la provincia sale del punto
  insert into orders(kind, category_id, customer_id, dropoff_lat, dropoff_lng) values ((select default_order_kind from categories where id = 'mandados'), 'mandados', c, 18.61, -68.70) returning * into o;
  if o.area_id <> p then raise exception 'provincia por el pin'; end if;
  mp := fn_create_area(dueno, 'Prueba', z); perform fn_update_area(dueno, mp, 'borrar');
  if exists (select 1 from delivery_tariffs where area_id = mp) then raise exception 'quedaron tarifas'; end if;
end $$;
-- El dinero por provincia suma lo mismo que el total
do $$ begin
  if exists (select day, currency, owner_revenue_minor, orders_delivered::bigint from v_daily_delivery_revenue
             except select day, currency, sum(owner_revenue_minor)::bigint, sum(orders_delivered)::bigint from v_area_daily_revenue group by 1, 2)
  then raise exception 'las ganancias por provincia no cuadran con el total'; end if;
end $$;
