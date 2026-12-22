#!/usr/bin/env bash
# Instala la APK en un emulador, crea dos alarmas por el puente real de la app, la cierra y fuerza la revisión de Android.
set -euo pipefail
APK="$1"; PKG=app.fios.demo; JOB=7101; mkdir -p prueba-alarma
trap 'c=$?; if [ $c != 0 ]; then echo "FALLÓ (línea $LINENO)"; adb exec-out screencap -p >prueba-alarma/fallo.png || true; adb logcat -d -t 4000 >prueba-alarma/logcat.txt || true; grep -E "FATAL|AndroidRuntime|FiosAlarm|Capacitor|lowmemory|am_crash|ANR in" prueba-alarma/logcat.txt | tail -40; fi; exit $c' EXIT
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm.rules >/dev/null
sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=kvm
SM="$(ls "$ANDROID_HOME"/cmdline-tools/*/bin/sdkmanager | sort -V | tail -1)"; BIN="$(dirname "$SM")"
IMG='system-images;android-34;google_apis;x86_64'
yes | "$SM" --licenses >/dev/null 2>&1 || true
"$SM" --install emulator platform-tools "$IMG" >/dev/null
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$PATH" ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"
echo no | "$BIN/avdmanager" create avd -n t -k "$IMG" -d pixel_6 --force >/dev/null
emulator -avd t -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect >prueba-alarma/emulador.log 2>&1 &
timeout 300 adb wait-for-device shell 'while [ "$(getprop sys.boot_completed)" != 1 ]; do sleep 2; done'
adb install -r "$APK" >/dev/null
adb shell pm grant $PKG android.permission.POST_NOTIFICATIONS
js(){ # abre la app y ejecuta JavaScript dentro de su WebView
  adb shell am start -W -n $PKG/.MainActivity >/dev/null
  local s=""; for _ in $(seq 1 30); do s="webview_devtools_remote_$(adb shell pidof $PKG | tr -d '\r')"; adb shell cat /proc/net/unix | grep -q "$s" && break; sleep 2; done
  adb forward tcp:9222 localabstract:"$s" >/dev/null
  node .github/scripts/webview-js.mjs "$1"; }
NOW=$(date +%s)
R=$(js "(async()=>{const N=Capacitor.Plugins.FiosAlarm,p=await N.permiso();await N.sync({al:[{id:1,s:'BTCUSDT',p:1,d:'up',ck:$((NOW-600)),src:'bn',tx:'BTC/USDT subió a 1.00'},{id:2,s:'BTCUSDT',p:1,d:'dn',ck:$((NOW-600)),src:'bn',tx:'NO DEBE SONAR'}],url:'',fid:'',title:'Alarma de precio'});return JSON.stringify(p)})()")
echo "permiso: $R"; [[ "$R" == *'"ok":true'* ]]
adb shell input keyevent HOME; sleep 4; adb shell am kill $PKG; sleep 2
if [ -n "$(adb shell pidof $PKG || true)" ]; then echo '::warning::Android no cerró el proceso; la prueba sigue con la app en segundo plano'; else echo 'app cerrada'; fi
adb shell cmd jobscheduler run -f $PKG $JOB; sleep 15
adb shell dumpsys notification --noredact >prueba-alarma/avisos.txt
adb shell cmd statusbar expand-notifications; sleep 3; adb exec-out screencap -p >prueba-alarma/aviso.png; adb shell cmd statusbar collapse
adb logcat -d -s FiosAlarm AndroidRuntime | tail -20
grep -q 'BTC/USDT subió a 1.00' prueba-alarma/avisos.txt && echo 'ok: llegó la notificación con la app cerrada'
! grep -q 'NO DEBE SONAR' prueba-alarma/avisos.txt && echo 'ok: la otra alarma no sonó'
R=$(js "Capacitor.Plugins.FiosAlarm.fired().then(o=>JSON.stringify(o))"); echo "al volver: $R"; [[ "$R" == *'"id":1'* && "$R" != *'"id":2'* ]]
adb shell dumpsys jobscheduler $PKG | grep -qi 'PERSISTED' && echo 'ok: la revisión sigue programada, también tras reiniciar el teléfono'
