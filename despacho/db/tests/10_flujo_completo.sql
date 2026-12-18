-- Escenario: 1 comercio que cobra en caja, 2 repartidores, 1 cliente que paga en efectivo.
\set ON_ERROR_STOP on
\pset footer off
begin;
insert into commission_rules(rider_share_bps, note) values (7000, '70% delivery al repartidor');
insert into merchants(id, name, category_id, settlement_mode)
  values ('00000000-0000-0000-0000-0000000000a1','Pollos Don Beto','comida','rider_pays_at_pickup'),
         ('00000000-0000-0000-0000-0000000000a2','Farmacia Central','farmacia','house_credit');
insert into catalog_items(merchant_id, sku, name, price_minor) values
  ('00000000-0000-0000-0000-0000000000a1','P1','1/4 pollo con papas', 650);
insert into riders(id, wa_id, full_name) values
  ('00000000-0000-0000-0000-0000000000b1','5491100000001','Ana'),
  ('00000000-0000-0000-0000-0000000000b2','5491100000002','Beto');
insert into customers(id, wa_id, name) values ('00000000-0000-0000-0000-0000000000c1','5491100000009','Carla');
commit;

-- Los repartidores se ponen disponibles (abre turno)
select status from fn_set_rider_status('00000000-0000-0000-0000-0000000000b1','available','button');
select status from fn_set_rider_status('00000000-0000-0000-0000-0000000000b2','available','command');

-- La NLU con confianza baja NO cambia el estado
do $$ begin
  perform fn_set_rider_status('00000000-0000-0000-0000-0000000000b1','off_shift','nlu',0.6);
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'RIDER_NLU_LOW_CONFIDENCE%' then raise; end if;
  raise notice 'OK NLU baja confianza bloqueada';
end $$;

-- Pedido: 2 x 1/4 pollo = 1300; delivery 300; propina 50; paga efectivo
insert into orders(id, kind, category_id, customer_id, merchant_id, dropoff_lat, dropoff_lng, dropoff_reference,
                   product_amount_estimated_minor, delivery_fee_minor, tip_minor)
values ('00000000-0000-0000-0000-0000000000d1','catalog','comida','00000000-0000-0000-0000-0000000000c1',
        '00000000-0000-0000-0000-0000000000a1', -34.6, -58.4, 'portón negro', 1300, 300, 50);
insert into order_items(order_id, catalog_item_id, description, qty, unit_price_minor, source)
select '00000000-0000-0000-0000-0000000000d1', id, name, 2, price_minor, 'catalog' from catalog_items where sku='P1';

-- La IA NO puede confirmar el pedido por el cliente
do $$ begin
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','awaiting_customer_confirmation','ai');
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','confirmed','ai');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'ORDER_BAD_TRANSITION%' then raise; end if;
  raise notice 'OK la IA no puede confirmar: %', sqlerrm;
end $$;

-- Flujo correcto (la foto económica se congela al confirmar)
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','awaiting_customer_confirmation','ai');
update orders set rider_share_bps = 7000, settlement_mode = 'rider_pays_at_pickup',
       collect_cash_minor = 1650, collect_transfer_minor = 0
 where id = '00000000-0000-0000-0000-0000000000d1';
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','confirmed','customer','5491100000009');
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','dispatching','system');

insert into dispatch_offers(id, order_id, rider_id, wave, expires_at) values
  ('00000000-0000-0000-0000-0000000000e1','00000000-0000-0000-0000-0000000000d1','00000000-0000-0000-0000-0000000000b1',1, now() + interval '60 s'),
  ('00000000-0000-0000-0000-0000000000e2','00000000-0000-0000-0000-0000000000d1','00000000-0000-0000-0000-0000000000b2',1, now() + interval '60 s');
