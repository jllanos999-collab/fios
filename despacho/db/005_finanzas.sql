-- 005: vistas de SOLO LECTURA para Finanzas y Reportes del panel.
-- No cambian ninguna regla ni fórmula: leen el libro contable (ledger_*) tal como ya se escribe.

-- Movimientos: un renglón por asiento y moneda, con lo que se movió (suma de lo que entró a alguna cuenta)
create or replace view v_movimientos as
select e.id as entry_id, e.kind, e.description, e.created_at, e.created_by,
       e.rider_id, r.full_name as rider_name, e.order_id, o.code as order_code,
       a.currency,
       sum(l.amount_minor) filter (where l.amount_minor > 0)::bigint as amount_minor,
       (select string_agg(distinct m.name, ', ') from ledger_lines l2
          join ledger_accounts a2 on a2.id = l2.account_id
          join merchants m on m.id = a2.merchant_id
         where l2.entry_id = e.id) as merchant_name
  from ledger_entries e
  join ledger_lines l on l.entry_id = e.id
  join ledger_accounts a on a.id = l.account_id
  left join riders r on r.id = e.rider_id
  left join orders o on o.id = e.order_id
 group by e.id, r.full_name, o.code, a.currency;

-- Lo que compone el saldo ACTUAL de cada repartidor desde su última liquidación (fondo, cobros, pagos a
-- comercios, su parte del delivery, propinas…). Positivo = el repartidor le debe a la casa.
create or replace view v_rider_desglose as
with ultima as (
  select rider_id, max(created_at) as at from ledger_entries where kind = 'shift_settlement' group by rider_id
)
select a.rider_id, a.currency, l.component,
       sum(l.amount_minor)::bigint as amount_minor,
       count(distinct e.order_id) filter (where e.order_id is not null) as pedidos
  from ledger_lines l
  join ledger_accounts a on a.id = l.account_id and a.type = 'rider_position'
  join ledger_entries e on e.id = l.entry_id
  left join ultima u on u.rider_id = a.rider_id
 where u.at is null or e.created_at > u.at
 group by a.rider_id, a.currency, l.component;

-- Ganancia de cada repartidor por día (su parte del delivery + propinas), para Reportes
create or replace view v_rider_daily_earnings as
select date_trunc('day', e.created_at at time zone 'America/Santo_Domingo') as day, a.rider_id, a.currency,
       -sum(l.amount_minor) filter (where l.component = 'delivery_fee_rider')::bigint as earnings_minor,
       -sum(l.amount_minor) filter (where l.component = 'tip')::bigint as tips_minor,
       count(distinct e.order_id) filter (where e.kind = 'order_delivered') as deliveries
  from ledger_lines l
  join ledger_accounts a on a.id = l.account_id and a.type = 'rider_position'
  join ledger_entries e on e.id = l.entry_id
 where e.kind = 'order_delivered'
 group by 1, 2, 3;

-- Las vistas solo las lee el Worker con la llave de servicio (el panel no las consulta directo)
revoke all on v_movimientos, v_rider_desglose, v_rider_daily_earnings from anon, authenticated;
grant select on v_movimientos, v_rider_desglose, v_rider_daily_earnings to service_role;
