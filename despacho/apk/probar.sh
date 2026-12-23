#!/usr/bin/env bash
# Prueba la app en un teléfono Android virtual antes de publicarla:   ./probar.sh <nueva.apk>
#   1. Instala la que está publicada y, ENCIMA, la nueva sin desinstalar (con otra firma, Android la rechazaría aquí)
#   2. La abre y espera a que aparezca el panel
set -euo pipefail
nueva=$1; ID=app.despacho.panel; T=$(mktemp -d)
PUBLICADA=https://etjlxjtifsghdfhxznii.supabase.co/storage/v1/object/public/app/Despacho.apk

abrir() {   # abre la app y espera el panel (pantalla de entrada)
  adb shell am force-stop $ID; adb shell monkey -p $ID -c android.intent.category.LAUNCHER 1 >/dev/null
  for _ in $(seq 30); do
    if adb exec-out uiautomator dump /dev/tty 2>/dev/null | grep -q 'Contraseña'; then echo "✅ $1: abrió el panel"; adb exec-out screencap -p > "captura-$1.png"; return; fi
    sleep 2
  done
  adb exec-out screencap -p > "captura-$1.png"; echo "❌ $1: el panel no apareció"; exit 1
}

codigo=$(curl -sS -o "$T/publicada.apk" -w '%{http_code}' "$PUBLICADA")
if [ "$codigo" = 200 ]; then adb install "$T/publicada.apk"; abrir publicada
elif grep -q '"404"' "$T/publicada.apk"; then echo "Todavía no hay ninguna publicada: se prueba la nueva desde cero"
else echo "No se pudo bajar la publicada ($codigo)"; exit 1; fi
adb install -r "$nueva"
adb shell dumpsys package $ID | grep -E 'versionCode|firstInstallTime|lastUpdateTime'
abrir nueva
