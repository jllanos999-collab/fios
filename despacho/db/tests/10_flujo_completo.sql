-- Escenario RD: tasa 59.50; pollo en pesos; el cliente paga con US$15 y recibe vuelto en pesos.
\set ON_ERROR_STOP on
\pset footer off
begin;
insert into fx_rates(usd_to_dop, note) values (59.50, 'tasa del día');
insert into merchants(id, name, category_id, default_payer) values
  ('00000000-0000-0000-0000-0000000000a1','Pollos Don Beto','comida','rider'),
  ('00000000-0000-0000-0000-0000000000a2','Farmacia Central','farmacia','owner');
insert into catalog_items(merchant_id, sku, name, price_minor) values
  ('00000000-0000-0000-0000-0000000000a1','P1','1/4 pollo con tostones', 35000);   -- RD$350.00
insert into riders(id, wa_id, full_name, skills) values
  ('00000000-0000-0000-0000-0000000000b1','18090000001','Ana','{comida,farmacia}'),
  ('00000000-0000-0000-0000-0000000000b2','18090000002','Beto','{comida}');
insert into customers(id, wa_id, name) values ('00000000-0000-0000-0000-0000000000c1','18090000009','Carla');
commit;

select status from fn_set_rider_status('00000000-0000-0000-0000-0000000000b1','available','button');
select status from fn_set_rider_status('00000000-0000-0000-0000-0000000000b2','available','command');

do $$ begin
  perform fn_set_rider_status('00000000-0000-0000-0000-0000000000b1','off_shift','nlu',0.6);
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'RIDER_NLU_LOW_CONFIDENCE%' then raise; end if;
  raise notice 'OK NLU baja confianza bloqueada';
end $$;

-- Pedido 1: 2 x pollo = RD$700; delivery RD$150; el cliente avisa que paga con US$15
insert into orders(id, kind, category_id, customer_id, merchant_id, dropoff_lat, dropoff_lng, dropoff_reference,
                   product_amount_estimated_minor, delivery_fee_minor, payment_plan)
values ('00000000-0000-0000-0000-0000000000d1','catalog','comida','00000000-0000-0000-0000-0000000000c1',
        '00000000-0000-0000-0000-0000000000a1', 18.47, -69.93, 'casa verde al lado del colmado', 70000, 15000,
        '{"method":"cash","currency":"USD","tender_minor":1500}');
insert into order_items(order_id, catalog_item_id, description, qty, unit_price_minor, source)
select '00000000-0000-0000-0000-0000000000d1', id, name, 2, price_minor, 'catalog' from catalog_items where sku='P1';

do $$ begin
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','awaiting_customer_confirmation','ai');
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','confirmed','ai');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'ORDER_BAD_TRANSITION%' then raise; end if;
  raise notice 'OK la IA no puede confirmar: %', sqlerrm;
end $$;

select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','awaiting_customer_confirmation','ai');
select status, rider_share_bps as comision_congelada
  from fn_transition_order('00000000-0000-0000-0000-0000000000d1','confirmed','customer','18090000009');
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','dispatching','system');

insert into dispatch_offers(id, order_id, rider_id, wave, expires_at) values
  ('00000000-0000-0000-0000-0000000000e1','00000000-0000-0000-0000-0000000000d1','00000000-0000-0000-0000-0000000000b1',1, now() + interval '45 s'),
  ('00000000-0000-0000-0000-0000000000e2','00000000-0000-0000-0000-0000000000d1','00000000-0000-0000-0000-0000000000b2',1, now() + interval '45 s');
