-- Menús en foto (re-ejecutable): varias imágenes por comercio, sin precios que cargar (se ven en la foto).
-- La IA lee cada una ANTES de poder enviarla (mismos estados que las fotos de 006). "texto" = lo que se puede pedir, según el menú.
create table if not exists merchant_menus (
  id               uuid primary key default gen_random_uuid(),
  merchant_id      uuid not null references merchants(id) on delete cascade,
  title            text not null default 'Menú',
  image_path       text not null,
  image_status     text not null default 'pendiente' check (image_status in ('pendiente', 'lista', 'revisar')),
  image_info       jsonb,                 -- {descripcion, motivos[], productos, modelo, aprobada_por?}
  texto            text not null default '',
  image_checked_at timestamptz not null default now(),
  created_at       timestamptz not null default now()
);
create index if not exists merchant_menus_comercio on merchant_menus (merchant_id, created_at);
create index if not exists merchant_menus_pendiente on merchant_menus (image_checked_at) where image_status = 'pendiente';
alter table merchant_menus enable row level security;
drop policy if exists admin_read on merchant_menus;
create policy admin_read on merchant_menus for select to authenticated using (is_admin());

create or replace function fn_list_merchants(p_category text default null)
returns jsonb language sql stable set search_path = public, pg_temp as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'category', category_id, 'address', address_text,
           'has_menu', exists (select 1 from merchant_menus mm where mm.merchant_id = m.id and mm.image_status = 'lista')) order by name), '[]')
    from merchants m where is_active and (p_category is null or category_id = p_category)
$$;

-- Catálogo + menús en foto, en una sola llamada: {items: [...], menus: [...]}
create or replace function fn_search_all(p_query text, p_merchant uuid default null, p_category text default null)
returns jsonb language sql stable set search_path = public, pg_temp as $$
  with q as (select nullif(trim(coalesce(p_query, '')), '') as t),
  mm as (
    select x.id, x.merchant_id, m.name as merchant, m.category_id, x.title, left(x.texto, 2500) as texto, x.created_at
      from merchant_menus x join merchants m on m.id = x.merchant_id
     where m.is_active and x.image_status = 'lista'
       and (p_merchant is null or m.id = p_merchant)
       and (p_category is null or m.category_id = p_category)
       and ((select t from q) is null
            or to_tsvector('spanish', x.texto) @@ websearch_to_tsquery('spanish', (select t from q))
            or lower(x.texto) like '%' || lower((select t from q)) || '%'
            or lower(m.name) like '%' || lower((select t from q)) || '%'
            or lower((select t from q)) like '%' || lower(m.name) || '%')
     order by m.name, x.created_at limit 6)
  select jsonb_build_object('items', fn_search_catalog(p_query, p_merchant, p_category),
    'menus', (select coalesce(jsonb_agg(jsonb_build_object('menu_id', id, 'merchant_id', merchant_id, 'merchant', merchant,
       'category', category_id, 'title', title, 'dice', texto) order by merchant, created_at), '[]') from mm))
$$;
revoke all on function fn_search_all(text, uuid, text) from public, anon, authenticated;
grant execute on function fn_search_all(text, uuid, text) to service_role;
grant all on merchant_menus to service_role;   -- el Worker entra con este rol
