-- Datos de demostración (Santo Domingo) para el servidor local, el simulador y la prueba de punta a punta.
-- Idempotente: ids fijos + on conflict do nothing.
insert into admin_users(user_id, role, display_name) values
  ('00000000-0000-0000-0000-00000000f001', 'owner', 'Dueño (demo)')
on conflict do nothing;

insert into fx_rates(usd_to_dop, note)
select 59.50, 'tasa demo' where not exists (select 1 from fx_rates);

-- Tarifa general: RD$100 incluye 2 km, RD$30 por km extra, mínimo RD$100, máx 15 km, redondeo RD$25
select fn_set_delivery_tariff('00000000-0000-0000-0000-00000000f001', null, 'DOP', 10000, 2, 3000, 10000, 15, 1.35, 2500, 'demo')
 where not exists (select 1 from delivery_tariffs);

insert into merchants(id, name, category_id, address_text, lat, lng, default_payer, notes_for_rider) values
  ('00000000-0000-0000-0000-00000000aa01', 'Pollos Don Beto', 'comida', 'Calle El Conde 105, Zona Colonial', 18.4735, -69.8840, 'rider', 'Preguntar por Beto en caja'),
  ('00000000-0000-0000-0000-00000000aa02', 'Farmacia Central', 'farmacia', 'Av. Tiradentes 30, Naco', 18.4740, -69.9290, 'owner', null),
  ('00000000-0000-0000-0000-00000000aa03', 'Súper La Esquina', 'supermercado', 'Av. Independencia 220, Gazcue', 18.4650, -69.9020, 'rider', null)
on conflict do nothing;

insert into catalog_items(id, merchant_id, sku, name, description, price_minor, tags) values
  ('00000000-0000-0000-0000-00000000ab01', '00000000-0000-0000-0000-00000000aa01', 'P1', '1/4 pollo con tostones', 'Pollo frito con tostones', 35000, '{pollo,frito}'),
  ('00000000-0000-0000-0000-00000000ab02', '00000000-0000-0000-0000-00000000aa01', 'P2', 'Chicharrón de pollo', 'Libra de chicharrón de pollo', 45000, '{pollo,chicharron}'),
  ('00000000-0000-0000-0000-00000000ab03', '00000000-0000-0000-0000-00000000aa01', 'B1', 'Refresco 20 oz', 'Refresco frío', 7500, '{bebida,refresco}'),
  ('00000000-0000-0000-0000-00000000ab04', '00000000-0000-0000-0000-00000000aa02', 'F1', 'Acetaminofén 500 mg (10 tabletas)', null, 9500, '{dolor,fiebre}')
on conflict do nothing;

insert into riders(id, wa_id, full_name, skills, last_lat, last_lng, last_location_at) values
  ('00000000-0000-0000-0000-00000000bb01', '18095550001', 'Ana Pérez',   '{comida,farmacia,supermercado,mandados,paqueteria}', 18.4720, -69.8860, now()),
  ('00000000-0000-0000-0000-00000000bb02', '18095550002', 'Beto Gómez',  '{comida,supermercado}', 18.4800, -69.9100, now()),
  ('00000000-0000-0000-0000-00000000bb03', '18095550003', 'Carlos Díaz', '{comida,farmacia}', 18.4500, -69.9500, now())
on conflict do nothing;
