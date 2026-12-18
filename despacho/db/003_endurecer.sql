-- Endurecimiento recomendado por el asesor de seguridad de Supabase (re-ejecutable).
-- 1) search_path fijo en todas las funciones del despacho: nadie puede "colar" otra tabla/función con el mismo nombre.
do $$
declare f record;
begin
  for f in select p.oid::regprocedure as firma from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where n.nspname = 'public' and (p.proname like 'fn\_%' or p.proname like 'trg\_%' or p.proname in ('immutable_join', 'is_admin'))
  loop
    execute format('alter function %s set search_path = public, pg_temp', f.firma);
  end loop;
end $$;
-- 2) is_admin() no la necesita nadie sin sesión (las políticas RLS la usan con usuarios autenticados)
revoke execute on function is_admin() from anon, public;
grant execute on function is_admin() to authenticated, service_role;
