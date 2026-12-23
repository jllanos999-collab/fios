# Pone el logo de Chamaquito Express como ícono de la app (y el fondo oscuro al abrirla).   python3 iconos.py
import glob, os
from PIL import Image, ImageDraw

FONDO = '#080D0D'
src = Image.open('../panel/icono-512.png').convert('RGBA')
frente = Image.open('../panel/icono-frente.png').convert('RGBA')   # logo dentro de la zona segura del ícono adaptable
res = 'android/app/src/main/res'
for d, (s, f) in {'mdpi': (48, 108), 'hdpi': (72, 162), 'xhdpi': (96, 216), 'xxhdpi': (144, 324), 'xxxhdpi': (192, 432)}.items():
    dd = res + '/mipmap-' + d
    os.makedirs(dd, exist_ok=True)
    a = src.resize((s, s), Image.LANCZOS)
    a.save(dd + '/ic_launcher.png')
    m = Image.new('L', (s, s), 0)
    ImageDraw.Draw(m).ellipse((0, 0, s - 1, s - 1), fill=255)
    r = a.copy(); r.putalpha(m); r.save(dd + '/ic_launcher_round.png')
    frente.resize((f, f), Image.LANCZOS).save(dd + '/ic_launcher_foreground.png')
for x in glob.glob(res + '/drawable*/ic_launcher_foreground.xml'):
    os.remove(x)
open(res + '/values/ic_launcher_background.xml', 'w').write(f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">{FONDO}</color>\n</resources>\n')
os.makedirs(res + '/mipmap-anydpi-v26', exist_ok=True)
for n in ('ic_launcher', 'ic_launcher_round'):
    open(res + '/mipmap-anydpi-v26/' + n + '.xml', 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@color/ic_launcher_background"/>\n    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n')
# Pantalla de apertura: el mismo fondo oscuro en vez del logo de Capacitor
for x in glob.glob(res + '/drawable*/splash.png'):
    Image.new('RGB', (8, 8), FONDO).save(x)
estilos = res + '/values/styles.xml'
t = open(estilos, encoding='utf8').read()
viejo = '<item name="android:background">@drawable/splash</item>'
assert viejo in t, 'cambió la plantilla de Capacitor: revisar la pantalla de apertura'
open(estilos, 'w', encoding='utf8').write(t.replace(viejo, viejo + f'\n        <item name="windowSplashScreenBackground">{FONDO}</item>'))
