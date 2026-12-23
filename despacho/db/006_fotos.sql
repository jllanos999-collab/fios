-- Fotos del catálogo (re-ejecutable). La foto vive en Storage (bucket público "catalogo": WhatsApp la descarga por su enlace)
-- y la IA la mira ANTES de que se pueda enviar:
--   pendiente = subida, falta que la IA la vea   lista = vista y corresponde al producto   revisar = la IA vio algo raro
-- El bot SOLO envía fotos en estado 'lista'.
alter table catalog_items add column if not exists image_status text;
alter table catalog_items add column if not exists image_info jsonb;           -- {descripcion, motivos[], modelo, aprobada_por?}
alter table catalog_items add column if not exists image_checked_at timestamptz;
alter table catalog_items drop constraint if exists catalog_items_image_status_check;
alter table catalog_items add constraint catalog_items_image_status_check
  check (image_status in ('pendiente', 'lista', 'revisar') and (image_path is not null or image_status is null));
create index if not exists catalog_items_foto_pendiente on catalog_items (image_checked_at) where image_status = 'pendiente';

-- Igual que en 002, más la foto: la IA sabe si hay foto enviable y qué se ve en ella
drop function if exists fn_search_catalog(text, uuid, text, uuid);   -- la de 009: con las dos a la vez, la llamada de 007 sería ambigua
create or replace function fn_search_catalog(p_query text, p_merchant uuid default null, p_category text default null)
returns jsonb language sql stable set search_path = public, pg_temp as $$
  with q as (select nullif(trim(coalesce(p_query, '')), '') as t),
  r as (
    select ci.id, ci.name, ci.description, ci.is_available, ci.requires_prescription, ci.image_status, ci.image_info,
           m.id as merchant_id, m.name as merchant, m.category_id,
           ci.last_verified_at < now() - ((select value #>> '{}' from settings where key = 'price_stale_days') || ' days')::interval as stale,
           case when (select t from q) is null then 0
                else ts_rank(ci.search, websearch_to_tsquery('spanish', (select t from q)))
                   + case when lower(ci.name) like '%' || lower((select t from q)) || '%' then 1 else 0 end end as rank
      from catalog_items ci join merchants m on m.id = ci.merchant_id
     where m.is_active
       and (p_merchant is null or m.id = p_merchant)
       and (p_category is null or m.category_id = p_category)
       and ((select t from q) is null
            or ci.search @@ websearch_to_tsquery('spanish', (select t from q))
            or lower(ci.name) like '%' || lower((select t from q)) || '%'
            or lower(m.name) like '%' || lower((select t from q)) || '%'))
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'name', name, 'description', description,
           'available', is_available, 'merchant_id', merchant_id, 'merchant', merchant, 'category', category_id,
           'requires_prescription', requires_prescription, 'has_image', coalesce(image_status = 'lista', false),
           'price_is_reference', stale)
           || case when image_status = 'lista' then jsonb_build_object('image_shows', image_info->>'descripcion') else '{}'::jsonb end
           order by rank desc, name), '[]')
    from (select * from r order by rank desc, name limit 8) x
$$;

-- Bucket de Storage (en las pruebas locales no existe el esquema storage)
do $$ begin
  if to_regclass('storage.buckets') is not null then
    insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
    values ('catalogo', 'catalogo', true, 3145728, array['image/jpeg', 'image/png'])
    on conflict (id) do update set public = true, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;
  end if;
end $$;
