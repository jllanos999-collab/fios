\set ON_ERROR_STOP on
\pset footer off
select r.full_name, o.status from dispatch_offers o join riders r on r.id = o.rider_id order by r.full_name;
select code, status, (select full_name from riders where id = rider_id) as rider from orders;
select full_name, status from riders order by full_name;

-- Retiro sin monto final: bloqueado
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','at_pickup','rider');
do $$ begin
  perform fn_transition_order('00000000-0000-0000-0000-0000000000d1','picked_up','rider');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'GUARD_NO_FINAL_AMOUNT%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
update orders set product_amount_final_minor = 1300 where id = '00000000-0000-0000-0000-0000000000d1';
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','picked_up','rider');
select status from fn_transition_order('00000000-0000-0000-0000-0000000000d1','delivered','rider');

-- Asiento: el producto NO toca la ganancia
select l.component, a.type, l.amount_minor from ledger_lines l join ledger_accounts a on a.id = l.account_id order by l.id;
select * from v_daily_delivery_revenue;

-- Blindaje: intentar meter producto en la cuenta de ganancia
do $$ begin
  perform fn_post_entry('adjustment','fraude', '[{"type":"owner_delivery_revenue","component":"product","amount":-100},{"type":"house_cash","component":"adjustment","amount":100}]', 'test');
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'LEDGER_RULE%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
-- Asiento descuadrado
do $$ begin
  perform fn_post_entry('adjustment','descuadre','[{"type":"adjustments","component":"adjustment","amount":100}]','test');
  set constraints all immediate;
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'LEDGER_UNBALANCED%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;
-- Inmutable
do $$ begin
  update ledger_lines set amount_minor = 1 where true;
  raise exception 'debió fallar';
exception when others then
  if sqlerrm not like 'LEDGER_IMMUTABLE%' then raise; end if; raise notice 'OK %', sqlerrm;
end $$;

-- Adelanto de 200 a Ana, luego cierre de turno
select fn_cash_advance('00000000-0000-0000-0000-0000000000b1', 200, 'combustible', 'owner') is not null as adelanto;
select full_name, balance_minor from v_rider_balances order by full_name;
select status from fn_set_rider_status('00000000-0000-0000-0000-0000000000b1','off_shift','button');
-- Esperado: debe 90 (30% de 300) + 200 adelanto = 290. Declara 280 => diferencia -10 + incidente
select fn_settle_shift((select id from shifts where rider_id='00000000-0000-0000-0000-0000000000b1'), 280, 'cash', '00000000-0000-0000-0000-00000000f001');
select kind, severity, summary from incidents;
select full_name, balance_minor from v_rider_balances order by full_name;
