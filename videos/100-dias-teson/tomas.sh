#!/bin/bash
# tomas.sh RES: todas las tomas de validacion en tres procesos
cd "$(dirname "$0")"; PY=${PY:-python}; printf '%s\n' "frente tres lado atras" "ordena carga dupla" "c_sereno c_orgulloso c_exigente c_sorpresa" | xargs -P3 -I{} sh -c "$PY teson.py out {} --res $1 2>&1 | grep -E 'rror|Trace|line' ; true"
