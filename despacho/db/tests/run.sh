#!/usr/bin/env bash
# Corre la suite contra un Postgres local vacío. Uso: PGHOST=... PGPORT=... ./run.sh
set -euo pipefail
cd "$(dirname "$0")"
P="psql -U ${PGUSER:-postgres} -v ON_ERROR_STOP=1 -X -q"
$P -c "drop database if exists despacho_test" -c "create database despacho_test"
$P -d despacho_test -f 00_supabase_stub.sql
$P -d despacho_test -f ../001_schema.sql >/dev/null 2>&1 || $P -d despacho_test -f ../001_schema.sql
$P -d despacho_test -f ../001_schema.sql >/dev/null 2>&1 && echo "esquema re-ejecutable: OK"
$P -d despacho_test -f ../002_orquestador.sql >/dev/null 2>&1 || $P -d despacho_test -f ../002_orquestador.sql
$P -d despacho_test -f ../002_orquestador.sql >/dev/null 2>&1 && echo "orquestador re-ejecutable: OK"
$P -d despacho_test -f ../003_endurecer.sql && $P -d despacho_test -f ../003_endurecer.sql && echo "endurecimiento re-ejecutable: OK"
$P -d despacho_test -f ../004_zona_socios.sql && $P -d despacho_test -f ../004_zona_socios.sql && echo "zona y socios re-ejecutable: OK"
$P -d despacho_test -f ../005_finanzas.sql && $P -d despacho_test -f ../005_finanzas.sql && echo "finanzas re-ejecutable: OK"
$P -d despacho_test -f ../006_fotos.sql && $P -d despacho_test -f ../006_fotos.sql && echo "fotos re-ejecutable: OK"
$P -d despacho_test -f ../007_menus.sql && $P -d despacho_test -f ../007_menus.sql && echo "menús re-ejecutable: OK"
$P -d despacho_test -f ../008_prioridad.sql && $P -d despacho_test -f ../008_prioridad.sql && echo "prioridad re-ejecutable: OK"
$P -d despacho_test -f ../009_provincias.sql && $P -d despacho_test -f ../009_provincias.sql && echo "provincias re-ejecutable: OK"
for f in ../00[1-9]_*.sql; do $P -d despacho_test -f "$f" >/dev/null 2>&1 || { echo "falla al repetir la cadena: $f"; $P -d despacho_test -f "$f"; exit 1; }; done; echo "cadena completa repetible: OK"
$P -d despacho_test -f 05_permisos.sql && echo "permisos del Worker: OK"
$P -d despacho_test -f 10_flujo_completo.sql
PSQL="psql -U ${PGUSER:-postgres} -d despacho_test" ./race.sh
$P -d despacho_test -f 20_post_carrera.sql
$P -d despacho_test -f 30_provincias.sql && echo "provincias: OK"
