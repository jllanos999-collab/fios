\set ON_ERROR_STOP on
\pset footer off
select r.full_name, o.status from dispatch_offers o join riders r on r.id = o.rider_id order by r.full_name;
select code, status, (select full_name from riders where id = rider_id) as rider from orders;

-- Ana llega, paga el pollo en caja con su dinero ANTES de entregar
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','at_pickup','rider');
do $$ begin
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','picked_up','rider');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'GUARD_NO_FINAL_AMOUNT%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
update orders set product_amount_final_minor = 70000 where id = '00000000-0000-0000-0000-0000000000d1';
select fn_record_merchant_payment('00000000-0000-0000-0000-0000000000a1','00000000-0000-0000-0000-0000000000d1',
       'rider','00000000-0000-0000-0000-0000000000b1','cash','DOP',70000,null,'rider:Ana') is not null as pago_comercio;
do $$ begin
  perform fn_record_merchant_payment('00000000-0000-0000-0000-0000000000a1','00000000-0000-0000-0000-0000000000d1',
       'rider','00000000-0000-0000-0000-0000000000b1','cash','DOP',100,null,'rider:Ana');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'MERCHANT_OVERPAY%' then raise; end if; raise notice 'OK doble pago al comercio bloqueado';
end $$;
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','picked_up','rider');

-- Entregar sin registrar el cobro: bloqueado
do $$ begin
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','delivered','rider');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'COLLECTION_MISMATCH%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
-- Cobra US$15 (= RD$892.50 a 59.50) y da RD$42.50 de vuelto
insert into order_payments(order_id, method, received_by, currency, amount_minor, recorded_by) values
  ('00000000-0000-0000-0000-0000000000d1','cash','rider','USD', 1500,'rider:Ana'),
  ('00000000-0000-0000-0000-0000000000d1','cash','rider','DOP',-4250,'rider:Ana');
select currency, amount_minor, rate_usd_to_dop, equivalent_minor from order_payments order by created_at, id;
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','delivered','rider');
select l.component, a.type, a.currency, l.amount_minor
  from ledger_lines l join ledger_accounts a on a.id = l.account_id
  join ledger_entries e on e.id = l.entry_id where e.kind = 'order_delivered' order by l.id;

-- Pedido 2 (farmacia): Ana lo entrega SIN pagarle al comercio; paga RD$500 en efectivo
insert into orders(id, kind, category_id, customer_id, merchant_id, dropoff_lat, dropoff_lng, product_amount_estimated_minor,
                   product_amount_final_minor, delivery_fee_minor, status, rider_id, rider_share_bps,
                   shift_id)
values ('00000000-0000-0000-0000-0000000000d2','shopping','farmacia','00000000-0000-0000-0000-0000000000c1',
        '00000000-0000-0000-0000-0000000000a2', 18.47, -69.93, 40000, 40000, 10000, 'picked_up',
        '00000000-0000-0000-0000-0000000000b1', 6000,
        (select id from shifts where rider_id = '00000000-0000-0000-0000-0000000000b1' and status = 'open'));
insert into order_payments(order_id, method, received_by, currency, amount_minor, recorded_by)
values ('00000000-0000-0000-0000-0000000000d2','cash','rider','DOP',50000,'rider:Ana');
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d2','delivered','rider');
select code, merchant, rider, pending_minor from v_merchant_pending_orders;

-- Blindaje
do $$ begin
  perform fn_post_entry('adjustment','fraude', '[{"type":"owner_delivery_revenue","component":"product","amount":-100},{"type":"house_cash","component":"adjustment","amount":100}]', 'test');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'LEDGER_RULE%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
do $$ begin   -- 100 USD contra 100 DOP: no cuadra por moneda
  perform fn_post_entry('adjustment','mezcla','[{"type":"adjustments","currency":"USD","component":"adjustment","amount":100},{"type":"house_cash","currency":"DOP","component":"adjustment","amount":-100}]','test');
  set constraints all immediate;
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'LEDGER_UNBALANCED%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
do $$ begin
  update ledger_lines set amount_minor = 1 where true;
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'LEDGER_IMMUTABLE%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;

select full_name, currency, balance_minor from v_rider_balances where balance_minor <> 0 order by 1, 2;
select * from v_merchant_payables order by name;
select currency, owner_revenue_minor, riders_earnings_minor, product_passthrough_minor, orders_delivered from v_daily_delivery_revenue;

-- Cierre de Ana: entrega los US$15 y la casa le paga lo que se le debe en pesos
select status from fn_set_rider_status('00000000-0000-0000-0000-0000000000b1','off_shift','button');
select fn_settle_shift((select id from shifts where rider_id='00000000-0000-0000-0000-0000000000b1'), 'USD', 1500, 'cash', '00000000-0000-0000-0000-00000000f001');
select fn_settle_shift((select id from shifts where rider_id='00000000-0000-0000-0000-0000000000b1'), 'DOP', 39250, 'cash', '00000000-0000-0000-0000-00000000f001');
select status from shifts where rider_id='00000000-0000-0000-0000-0000000000b1';

-- El dueño le transfiere a la farmacia lo pendiente
select fn_record_merchant_payment('00000000-0000-0000-0000-0000000000a2','00000000-0000-0000-0000-0000000000d2',
       'owner',null,'transfer','DOP',40000,'BHD-778812','owner') is not null as transferencia;
select count(*) as pedidos_con_comercio_pendiente from v_merchant_pending_orders;
select kind, severity, summary from incidents order by created_at;

-- Conversión: Beto recibe adelanto de US$10 y se pasa a pesos a 59.50
select fn_cash_advance('00000000-0000-0000-0000-0000000000b2', 1000, 'USD', 'gasolina', 'owner') is not null as adelanto;
select fn_fx_convert_rider('00000000-0000-0000-0000-0000000000b2','USD',1000,59.50,'owner') is not null as conversion;
select full_name, currency, balance_minor from v_rider_balances where full_name='Beto' order by currency;

-- Tarifa por distancia definida por el dueño: RD$100 incluye 2 km, RD$30/km extra, mínimo RD$100, redondeo a RD$25
insert into admin_users(user_id, role, display_name) values ('00000000-0000-0000-0000-00000000f001','owner','Dueño');
do $$ begin
  perform fn_set_delivery_tariff('00000000-0000-0000-0000-0000000000b1', null, 'DOP', 10000, 2, 3000, 10000, 15, 1.35, 2500);
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'TARIFF_ONLY_OWNER%' then raise; end if; raise notice 'OK solo el dueño define tarifas';
end $$;
select fn_set_delivery_tariff('00000000-0000-0000-0000-00000000f001', null, 'DOP', 10000, 2, 3000, 10000, 15, 1.35, 2500) > 0 as tarifa;
-- Zona Colonial → Naco (~4 km en línea recta) y Zona Colonial → Boca Chica (fuera de cobertura)
select fn_quote_delivery('comida', 18.4735, -69.8840, 18.4740, -69.9290) as cerca;
select fn_quote_delivery('comida', 18.4735, -69.8840, 18.4505, -69.6060) as lejos;

-- Fase 3: herramientas y panel
select jsonb_array_length(fn_search_catalog('pollo')) as items_pollo, fn_search_catalog('mofongo') as mofongo;
select jsonb_array_length(fn_list_merchants('comida')) as comercios_comida;
select fn_dashboard() ? 'riders' and fn_dashboard() ? 'comercios_pendientes' as dashboard_ok;
select fn_set_fx_rate('00000000-0000-0000-0000-00000000f001', 60.10) > 0 as tasa_nueva;
do $$ begin perform fn_set_fx_rate('00000000-0000-0000-0000-00000000f001', 6010);
  raise exception 'debió fallar'; exception when others then
  if sqlerrm not like 'FX_RATE_OUT_OF_RANGE%' then raise; end if; raise notice 'OK tasa absurda rechazada'; end $$;
