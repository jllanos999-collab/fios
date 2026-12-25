"""Lamina con todos los escenarios: python lamina_escenarios.py CARPETA_RENDERS SALIDA.png"""
import sys
from PIL import Image, ImageDraw, ImageFont
R, S = sys.argv[1:3]; F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30); w, h = 675, 1200
N = (('patio', 'Gancho · patio del hospital'), ('campo', 'Semanas 1 y 9 · campo'), ('muralla', 'Semana 3 · la muralla'), ('crater', 'Semana 5 · caen las pesas'), ('bosque', 'Semana 7 · el tronco'), ('arena', 'Semana 12 · Ocho Puertas'), ('dia100', 'Día 100 · amanece'))
im = Image.new('RGB', (4 * (w + 20) + 20, 2 * (h + 70) + 20), (30, 60, 52)); d = ImageDraw.Draw(im)
for k, (n, t) in enumerate(N): x = 20 + (k % 4) * (w + 20) + (k // 4) * (w + 20) // 2; y = 20 + (k // 4) * (h + 70); im.paste(Image.open(f'{R}/s_{n}.png').convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.text((x + w / 2, y + h + 12), t, font=F, fill='white', anchor='ma')
im.save(S)
