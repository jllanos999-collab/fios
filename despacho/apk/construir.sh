#!/usr/bin/env bash
# Construye la app de Android, sin firmar:   VERSION=12 ./construir.sh   → sin-firmar.apk
# VERSION es un entero que siempre sube: Android no deja instalar encima una versión más vieja.
set -euo pipefail
cd "$(dirname "$0")"
: "${VERSION:?Falta VERSION}"
rm -rf www android sin-firmar.apk
mkdir www
cp arranque.html www/index.html
cp ../panel/logo.svg www/
servidor=$(node -p "require('./capacitor.config.json').server.allowNavigation[0]")
grep -q "https://$servidor/" www/index.html || { echo "arranque.html y capacitor.config.json no apuntan al mismo servidor"; exit 1; }
npm install --no-audit --no-fund
npx cap add android
npx cap sync android
# El número de la app viaja en el User-Agent: así el panel sabe cuál está instalada y avisa si hay otra
node -e '
  const fs = require("fs"), p = "android/app/src/main/assets/capacitor.config.json", c = JSON.parse(fs.readFileSync(p, "utf8"));
  fs.writeFileSync(p, JSON.stringify({ ...c, appendUserAgent: "DespachoApp/" + process.env.VERSION }, null, 2));'
sed -i -E "s/versionCode [0-9]+/versionCode $VERSION/; s/versionName \"[^\"]*\"/versionName \"$VERSION\"/" android/app/build.gradle
grep -q "versionCode $VERSION$" android/app/build.gradle
python3 iconos.py
(cd android && chmod +x gradlew && ./gradlew --no-daemon assembleRelease)
cp android/app/build/outputs/apk/release/app-release-unsigned.apk sin-firmar.apk
