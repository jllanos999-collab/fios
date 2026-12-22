"""Copia las alarmas en segundo plano al proyecto Android que crea Capacitor. Se ejecuta desde la carpeta app/."""
import glob, os, shutil
M = 'android/app/src/main'
J = M + '/java/app/fios/demo'
assert os.path.isdir(J), 'no existe ' + J
for f in glob.glob('nativo/*.java'):
    shutil.copy(f, J)
os.makedirs(M + '/res/drawable', exist_ok=True)
with open(M + '/res/drawable/ic_stat_fios.xml', 'w') as o:
    o.write('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24">\n'
            '    <path android:fillColor="#FFFFFFFF" android:pathData="M12,22a2,2 0,0 0,2 -2h-4a2,2 0,0 0,2 2zM18,16v-5c0,-3.1 -1.6,-5.6 -4.5,-6.3V4a1.5,1.5 0,0 0,-3 0v0.7C7.6,5.4 6,7.9 6,11v5l-2,2v1h16v-1z"/>\n</vector>\n')
f = M + '/AndroidManifest.xml'
t = open(f, encoding='utf8').read()
for p in ('POST_NOTIFICATIONS', 'RECEIVE_BOOT_COMPLETED', 'ACCESS_NETWORK_STATE'):
    if 'android.permission.' + p not in t:
        t = t.replace('<application', '<uses-permission android:name="android.permission.' + p + '" />\n    <application', 1)
if '.AlarmJob' not in t:
    t = t.replace('</application>', '    <service android:name=".AlarmJob" android:permission="android.permission.BIND_JOB_SERVICE" android:exported="false" />\n    </application>', 1)
assert '.AlarmJob' in t and 'POST_NOTIFICATIONS' in t
open(f, 'w', encoding='utf8').write(t)
print('alarmas en segundo plano instaladas')
