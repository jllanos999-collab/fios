#!/usr/bin/env bash
# Firma fija para las APK de Fi.OS.
#
# Android solo instala una APK encima de la que ya está (sin desinstalar y sin borrar los datos)
# si las dos tienen la MISMA firma. Antes cada compilación usaba una firma nueva al azar.
#
# La llave de firma se guarda CIFRADA en app/firma/apk-firma.enc. La frase que la abre es el
# secreto FIRMA_APK de GitHub (Settings > Secrets and variables > Actions), que solo conoce el dueño.
# No borres ese secreto ni lo cambies: sin la misma frase, las APK nuevas no podrían actualizar a las viejas.
#
# Uso: firma-apk.sh crear   APK principal: si aún no hay llave, la crea (solo en main) y la guarda.
#      firma-apk.sh usar    Otras APK: usan la llave si ya existe.
set -euo pipefail
MODO="${1:-usar}"
ENC="app/firma/apk-firma.enc"
KSDIR="$HOME/.android"
KS="$KSDIR/debug.keystore"
ITER=1000000
EN_MAIN=false; [ "${GITHUB_REF:-}" = "refs/heads/main" ] && EN_MAIN=true
mkdir -p "$KSDIR"
# Gradle firma con $ANDROID_USER_HOME/debug.keystore: apuntarlo aquí para no depender del equipo.
[ -n "${GITHUB_ENV:-}" ] && echo "ANDROID_USER_HOME=$KSDIR" >> "$GITHUB_ENV"

abrir() {
  openssl enc -d -aes-256-cbc -pbkdf2 -iter "$ITER" -md sha256 -pass env:FIRMA_APK -in "$ENC" -out "$KS" 2>/dev/null &&
    keytool -list -keystore "$KS" -storepass android -alias androiddebugkey >/dev/null 2>&1
}
huella() {
  keytool -list -v -keystore "$KS" -storepass android -alias androiddebugkey |
    grep -m1 'SHA256:' | sed 's/.*SHA256:[[:space:]]*//' | tr -d ':' | tr 'A-F' 'a-f'
}
lista() {
  local h; h="$(huella)"
  [ -n "${GITHUB_ENV:-}" ] && echo "FIRMA_HUELLA=$h" >> "$GITHUB_ENV"
  echo "Firma fija lista (SHA-256 $h)"
}

if [ -z "${FIRMA_APK:-}" ]; then
  if $EN_MAIN && [ "$MODO" = crear ]; then
    echo "::error::Falta el secreto FIRMA_APK en GitHub (Settings > Secrets and variables > Actions). Sin él la APK no se podría actualizar sin desinstalar, así que no se publica."
    exit 1
  fi
  echo "::warning::Sin el secreto FIRMA_APK: esta APK de prueba usa una firma temporal y no se publica."
  exit 0
fi

if [ -f "$ENC" ]; then
  if ! abrir; then
    rm -f "$KS"
    echo "::error::La frase de FIRMA_APK no abre la firma guardada. Vuelve a poner en ese secreto la frase original."
    exit 1
  fi
  lista
  exit 0
fi

if [ "$MODO" != crear ] || ! $EN_MAIN; then
  echo "::warning::Todavía no hay firma guardada (se crea la primera vez que se publica desde main). Esta APK de prueba usa una firma temporal."
  exit 0
fi

# Primera vez en main: crear la llave, guardarla cifrada en el repositorio y seguir con la compilación.
rm -f "$KS"
keytool -genkeypair -noprompt -alias androiddebugkey -keyalg RSA -keysize 3072 -validity 36500 \
  -storetype PKCS12 -storepass android -keypass android -dname "CN=Fi.OS, O=Fi.OS, C=DO" -keystore "$KS" >/dev/null 2>&1
mkdir -p "$(dirname "$ENC")"
openssl enc -e -aes-256-cbc -pbkdf2 -iter "$ITER" -md sha256 -salt -pass env:FIRMA_APK -in "$KS" -out "$ENC"
cp "$KS" "$KS.nueva"
abrir && cmp -s "$KS" "$KS.nueva" || { echo "::error::No se pudo comprobar la firma nueva"; exit 1; }
rm -f "$KS.nueva"
git config user.name "github-actions[bot]"
git config user.email "41898099+github-actions[bot]@users.noreply.github.com"
git add "$ENC"
git commit -q -m "APK: guardar la firma fija (cifrada)"
if ! git push -q origin HEAD:main; then
  git fetch -q --depth=50 origin main && git rebase -q FETCH_HEAD && git push -q origin HEAD:main ||
    { echo "::error::No se pudo guardar la firma en el repositorio; no se publica esta APK."; exit 1; }
fi
echo "Firma nueva creada y guardada en $ENC"
lista
