#!/usr/bin/env bash
# Prueba de carrera real: dos conexiones aceptan el mismo pedido casi a la vez.
# Uso: PSQL="psql -h ... -d despacho" ./race.sh
set -euo pipefail
$PSQL -X -q -t -A -c "begin; select 'ANA  => ' || fn_claim_offer('00000000-0000-0000-0000-0000000000e1','5491100000001')::text; select pg_sleep(2); commit;" &
sleep 0.5
$PSQL -X -q -t -A -c "select 'BETO => ' || fn_claim_offer('00000000-0000-0000-0000-0000000000e2','5491100000002')::text;" &
wait
