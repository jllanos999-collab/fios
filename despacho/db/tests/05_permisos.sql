-- El Worker entra como service_role (no como superusuario): debe poder usar TODAS las tablas del esquema public.
do $$ declare faltan text; begin
  select string_agg(tablename, ', ') into faltan from pg_tables
   where schemaname = 'public' and not (has_table_privilege('service_role', format('%I.%I', schemaname, tablename), 'select')
     and has_table_privilege('service_role', format('%I.%I', schemaname, tablename), 'insert')
     and has_table_privilege('service_role', format('%I.%I', schemaname, tablename), 'update')
     and has_table_privilege('service_role', format('%I.%I', schemaname, tablename), 'delete'));
  if faltan is not null then raise exception 'service_role sin permiso en: %', faltan; end if;
end $$;
