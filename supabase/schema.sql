-- =====================================================================
-- Fi.OS · Programa Fundadores Beta · base de datos en Supabase
-- Pega TODO este archivo en Supabase → SQL Editor → New query → Run.
-- Se puede ejecutar varias veces sin romper nada.
-- =====================================================================

-- 1. Solicitudes de acceso (una por persona que se registra en beta.html)
create table if not exists public.solicitudes (
  n            bigint generated always as identity primary key,
  creado       timestamptz not null default now(),
  estado       text not null default 'pendiente'
               check (estado in ('pendiente','aprobada','rechazada')),
  founder_id   text unique,          -- FND-XXXXXX, se genera al aprobar
  numero       int unique,           -- número de fundador (#1, #2, ...)
  aprobado     timestamptz,
  revisado_por text,
  notas        text,
  nombre       text not null,
  email        text not null unique,
  telefono     text,
  ciudad       text,
  dispositivo  text,
  motivo       text,
  agree_v      text,
  agree_hash   text,
  firma        text,                 -- imagen PNG de la firma (data URL)
  firma_hash   text,
  client_time  text,
  tz           text,
  lang         text,
  ua           text,
  pantalla     text,
  ip           text,
  pais         text,
  consent      jsonb,
  recibo       text,
  vinculado    timestamptz,          -- cuándo abrió la app con su ID
  ultima_vez   timestamptz
);

-- 2. Uso de la app (pantallas, acciones, sesiones, errores)
create table if not exists public.eventos (
  i          bigint generated always as identity primary key,
  founder_id text not null,
  t          timestamptz not null,
  tipo       text not null,
  datos      jsonb not null default '{}'::jsonb,
  sesion     text,
  version    text
);
create index if not exists eventos_founder_t on public.eventos (founder_id, t);
create index if not exists eventos_tipo_t    on public.eventos (tipo, t);

-- 3. Reportes de bugs, confusiones e ideas
create table if not exists public.reportes (
  i          bigint generated always as identity primary key,
  founder_id text not null,
  t          timestamptz not null default now(),
  tipo       text not null check (tipo in ('bug','confusion','idea')),
  comentario text,
  contexto   jsonb not null default '{}'::jsonb
);

-- 4. Encuesta final (una por tester)
create table if not exists public.encuestas (
  founder_id text primary key,
  t          timestamptz not null default now(),
  respuestas jsonb not null
);

-- 5. Administradores (solo los correos de esta tabla ven el panel)
create table if not exists public.admins (email text primary key);

-- 6. Configuración del programa (cupos y registro abierto/cerrado)
create table if not exists public.config (
  clave text primary key,
  valor text not null
);
insert into public.config (clave, valor) values
  ('max_fundadores', '30'),
  ('registro_abierto', '1')
on conflict (clave) do nothing;

create sequence if not exists public.fundador_num;

-- ---------------------------------------------------------------------
-- Seguridad: nadie puede leer ni escribir directamente con la clave
-- pública. El Worker usa la clave secreta; el panel admin entra con
-- usuario y contraseña y solo ve datos si su correo está en "admins".
-- ---------------------------------------------------------------------
alter table public.solicitudes enable row level security;
alter table public.eventos     enable row level security;
alter table public.reportes    enable row level security;
alter table public.encuestas   enable row level security;
alter table public.admins      enable row level security;
alter table public.config      enable row level security;

create or replace function public.es_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from public.admins
    where email = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;

drop policy if exists admin_lee     on public.solicitudes;
drop policy if exists admin_edita   on public.solicitudes;
drop policy if exists admin_lee     on public.eventos;
drop policy if exists admin_lee     on public.reportes;
drop policy if exists admin_lee     on public.encuestas;
drop policy if exists admin_lee     on public.config;
drop policy if exists admin_edita   on public.config;

create policy admin_lee   on public.solicitudes for select to authenticated using (public.es_admin());
create policy admin_edita on public.solicitudes for update to authenticated using (public.es_admin()) with check (public.es_admin());
create policy admin_lee   on public.eventos     for select to authenticated using (public.es_admin());
create policy admin_lee   on public.reportes    for select to authenticated using (public.es_admin());
create policy admin_lee   on public.encuestas   for select to authenticated using (public.es_admin());
create policy admin_lee   on public.config      for select to authenticated using (public.es_admin());
create policy admin_edita on public.config      for update to authenticated using (public.es_admin()) with check (public.es_admin());

-- ---------------------------------------------------------------------
-- Aprobar una solicitud: genera el ID FND-XXXXXX y el número de fundador
-- ---------------------------------------------------------------------
create or replace function public.aprobar_solicitud(p_n bigint) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  r     public.solicitudes;
  abc   constant text := 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  b     bytea;
  v_id  text;
  v_num int;
  k     int;
  usados int;
  maximo int;
begin
  if not public.es_admin() then raise exception 'no_autorizado'; end if;
  select * into r from public.solicitudes where n = p_n for update;
  if not found then raise exception 'no_existe'; end if;
  if r.estado = 'aprobada' then
    return jsonb_build_object('founder_id', r.founder_id, 'numero', r.numero);
  end if;
  select count(*) into usados from public.solicitudes where estado = 'aprobada';
  select coalesce(valor::int, 30) into maximo from public.config where clave = 'max_fundadores';
  if usados >= coalesce(maximo, 30) then raise exception 'cupos_llenos'; end if;
  loop
    b := uuid_send(gen_random_uuid());
    v_id := 'FND-';
    for k in 0..5 loop
      v_id := v_id || substr(abc, (get_byte(b, k) % 32) + 1, 1);
    end loop;
    exit when not exists (select 1 from public.solicitudes where founder_id = v_id);
  end loop;
  v_num := nextval('public.fundador_num');
  update public.solicitudes
     set estado = 'aprobada', founder_id = v_id, numero = v_num,
         aprobado = now(), revisado_por = auth.jwt() ->> 'email'
   where n = p_n;
  return jsonb_build_object('founder_id', v_id, 'numero', v_num);
end $$;

create or replace function public.rechazar_solicitud(p_n bigint, p_nota text default null) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.es_admin() then raise exception 'no_autorizado'; end if;
  update public.solicitudes
     set estado = 'rechazada', notas = coalesce(p_nota, notas),
         revisado_por = auth.jwt() ->> 'email'
   where n = p_n and estado <> 'aprobada';
  if not found then raise exception 'no_se_puede_rechazar'; end if;
end $$;

-- ---------------------------------------------------------------------
-- Métricas para el APK de analíticas (solo administradores)
-- ---------------------------------------------------------------------
create or replace function public.metricas(p_dias int default 30) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare
  desde timestamptz := now() - make_interval(days => greatest(1, least(p_dias, 365)));
  res jsonb;
begin
  if not public.es_admin() then raise exception 'no_autorizado'; end if;
  with ev as (
    select e.*, case when jsonb_typeof(e.datos -> 'dur') = 'number'
                     then (e.datos ->> 'dur')::numeric end as dur
      from public.eventos e where e.t >= desde
  )
  select jsonb_build_object(
    'generado', now(),
    'dias', p_dias,
    'solicitudes', (select jsonb_build_object(
        'pendientes', count(*) filter (where estado = 'pendiente'),
        'aprobadas',  count(*) filter (where estado = 'aprobada'),
        'rechazadas', count(*) filter (where estado = 'rechazada'),
        'vinculadas', count(*) filter (where vinculado is not null))
      from public.solicitudes),
    'activos_7d', (select count(distinct founder_id) from public.eventos where t >= now() - interval '7 days'),
    'activos_periodo', (select count(distinct founder_id) from ev),
    'sesiones', (select jsonb_build_object(
        'total', count(*),
        'dur_media_min', round(coalesce(avg(dur), 0) / 60, 1),
        'tiempo_total_h', round(coalesce(sum(dur), 0) / 3600, 1))
      from ev where tipo = 'session_end'),
    'tiempo_por_tester', coalesce((select jsonb_agg(x order by x.minutos desc) from (
        select ev.founder_id as id, coalesce(s.nombre, ev.founder_id) as nombre,
               round(coalesce(sum(ev.dur), 0) / 60) as minutos,
               count(*) as sesiones, max(ev.t) as ultima
          from ev left join public.solicitudes s on s.founder_id = ev.founder_id
         where ev.tipo = 'session_end'
         group by ev.founder_id, s.nombre) x), '[]'::jsonb),
    'pantallas', coalesce((select jsonb_agg(x order by x.vistas desc) from (
        select datos ->> 'v' as pantalla, count(*) as vistas, count(distinct founder_id) as usuarios
          from ev where tipo = 'screen' group by 1 order by 2 desc limit 12) x), '[]'::jsonb),
    'acciones', coalesce((select jsonb_agg(x order by x.veces desc) from (
        select tipo as accion, count(*) as veces, count(distinct founder_id) as usuarios
          from ev where tipo not in ('screen','session_start','session_end','app_open','ob_step')
         group by 1 order by 2 desc limit 15) x), '[]'::jsonb),
    'misiones', coalesce((select jsonb_agg(x order by x.mision) from (
        select datos ->> 'id' as mision, count(distinct founder_id) as usuarios,
               round(avg(case when jsonb_typeof(datos -> 'sec') = 'number'
                              then (datos ->> 'sec')::numeric end) / 3600, 1) as horas_media
          from ev where tipo = 'mission_complete' group by 1) x), '[]'::jsonb),
    'abandono_registro', coalesce((select jsonb_agg(x order by x.sesiones desc) from (
        select datos ->> 'ob' as paso, count(*) as sesiones
          from ev where tipo = 'session_end' and datos ->> 'ab' = '1'
         group by 1 order by 2 desc limit 6) x), '[]'::jsonb),
    'uso_diario', coalesce((select jsonb_agg(x order by x.dia) from (
        select (t at time zone 'America/Santo_Domingo')::date as dia,
               count(distinct founder_id) as usuarios, count(*) as eventos
          from ev group by 1) x), '[]'::jsonb),
    'errores', (select count(*) from ev where tipo in ('js_error','fia_error')),
    'reportes', coalesce((select jsonb_agg(x order by x.t desc) from (
        select founder_id as id, tipo, left(comentario, 200) as comentario, t
          from public.reportes where t >= desde order by t desc limit 15) x), '[]'::jsonb),
    'encuestas', coalesce((select jsonb_agg(respuestas) from public.encuestas), '[]'::jsonb)
  ) into res;
  return res;
end $$;

-- Solo los usuarios con sesión iniciada pueden llamar estas funciones
-- (y dentro de cada una se comprueba que su correo sea de administrador).
revoke all on function public.es_admin()                    from public, anon;
revoke all on function public.aprobar_solicitud(bigint)      from public, anon;
revoke all on function public.rechazar_solicitud(bigint,text) from public, anon;
revoke all on function public.metricas(int)                 from public, anon;
grant execute on function public.es_admin()                    to authenticated;
grant execute on function public.aprobar_solicitud(bigint)      to authenticated;
grant execute on function public.rechazar_solicitud(bigint,text) to authenticated;
grant execute on function public.metricas(int)                 to authenticated;

-- ---------------------------------------------------------------------
-- Permisos de acceso (los proyectos nuevos de Supabase no los dan solos).
-- El servidor (service_role) guarda los datos; el panel (authenticated)
-- lee y edita, pero las reglas RLS de arriba lo limitan a administradores.
-- ---------------------------------------------------------------------
grant usage on schema public to anon, authenticated, service_role;
grant select, insert, update, delete on all tables in schema public to service_role;
grant usage, select on all sequences in schema public to service_role;
grant select, update on public.solicitudes, public.config to authenticated;
grant select on public.eventos, public.reportes, public.encuestas to authenticated;
