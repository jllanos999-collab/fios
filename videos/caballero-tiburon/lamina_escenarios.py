"""Laminas de escenarios: python lamina_escenarios.py CARPETA_RENDERS CARPETA_SALIDA"""
import sys
from PIL import Image, ImageDraw, ImageFont
R, S = sys.argv[1:3]; F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 32); w, h = 720, 1280
N = (('sala', 'Mortal · la sala'), ('santuario', 'Prueba 1 · Santuario'), ('rozan', 'Prueba 2 · Rozan'), ('siberia', 'Prueba 3 · Siberia'), ('andromeda', 'Prueba 4 · Andrómeda'), ('reina', 'Prueba 5 · Reina Muerte'),
     ('coliseo', 'Combate final · Cassios'), ('jamir', 'Jamir · la torre de Mu'), ('septimo', 'Séptimo Sentido'), ('barrera', 'La Hiperdimensión'), ('eliseos', 'Campos Elíseos · Thanatos'), ('llegada', 'Llegan los cinco'))
for p in (0, 1):
    im = Image.new('RGB', (3 * (w + 20) + 20, 2 * (h + 72) + 20), (34, 30, 62)); d = ImageDraw.Draw(im)
    for k, (n, t) in enumerate(N[p * 6:p * 6 + 6]): x, y = 20 + (k % 3) * (w + 20), 20 + (k // 3) * (h + 72); im.paste(Image.open(f'{R}/{n}/s_{n}.png').convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.text((x + w / 2, y + h + 14), t, font=F, fill='white', anchor='ma')
    im.save(f'{S}/escenarios-{p + 1}.png')
