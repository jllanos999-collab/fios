#!/usr/bin/env bash
# Prueba la app en un teléfono Android virtual antes de publicarla:   ./probar.sh <nueva.apk>
#   1. Instala la que está publicada y, ENCIMA, la nueva sin desinstalar (con otra firma, Android la rechazaría aquí)
#   2. La abre y espera a que aparezca el panel; repite sin internet y con la conexión de vuelta
set -euo pipefail
nueva=$1; ID=app.despacho.panel; T=$(mktemp -d)
PUBLICADA=https://etjlxjtifsghdfhxznii.supabase.co/storage/v1/object/public/app/Despacho.apk

ver() {     # espera hasta 60 s a que la pantalla muestre un texto y guarda la captura.   ver <texto> <nombre>
  for _ in $(seq 30); do
    pantalla=$(adb exec-out uiautomator dump /dev/tty 2>/dev/null || true)   # aparte: con pipefail, grep -q cortaría la tubería
    if grep -qE "$1" <<<"$pantalla"; then echo "✅ $2"; adb exec-out screencap -p > "captura-$2.png"; return; fi
    sleep 2
  done
  adb exec-out screencap -p > "captura-$2.png"; echo "❌ $2: no apareció «$1». En pantalla: ${pantalla:0:3000}"; exit 1
}
abrir() { adb shell am force-stop $ID; adb shell monkey -p $ID -c android.intent.category.LAUNCHER 1 >/dev/null; }

codigo=$(curl -sS -o "$T/publicada.apk" -w '%{http_code}' "$PUBLICADA")
if [ "$codigo" = 200 ]; then adb install "$T/publicada.apk"; abrir; ver Contraseña publicada
elif grep -q '"404"' "$T/publicada.apk"; then echo "Todavía no hay ninguna publicada: se prueba la nueva desde cero"
else echo "No se pudo bajar la publicada ($codigo)"; exit 1; fi
adb install -r "$nueva"
adb shell dumpsys package $ID | grep -E 'versionCode|firstInstallTime|lastUpdateTime'
abrir; ver Contraseña nueva
# Sin internet se explica en pantalla y, al volver la conexión, entra sola
adb shell cmd connectivity airplane-mode enable; abrir; ver 'No hay internet|La conexión está' sin-internet
adb shell cmd connectivity airplane-mode disable; ver Contraseña vuelve-internet
