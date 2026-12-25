"""Arma la hoja de personaje: python lamina.py CARPETA_RENDERS SALIDA.png"""
import sys
from PIL import Image, ImageDraw, ImageFont
R, S = sys.argv[1:3]; W, H = 2400, 3480; N = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FB, F = ImageFont.truetype(N, 84), ImageFont.truetype(N, 34)
im = Image.new('RGBA', (W, H), (236, 238, 232, 255)); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, 170], fill=(38, 92, 78, 255)); d.text((60, 40), 'ROCK LEE', font=FB, fill='white'); d.text((640, 72), 'genin · traje verde, vendas, cinta de la Hoja y pesas ocultas', font=F, fill=(255, 206, 150))


def pon(n, x, y, h, t, rec=(0, 0, 1, 1)):
    i = Image.open(f'{R}/{n}.png').convert('RGBA'); i = i.crop(tuple(int(q * i.size[k % 2]) for k, q in enumerate(rec))); i = i.resize((round(i.width * h / i.height), h), Image.LANCZOS)
    im.alpha_composite(i, (int(x - i.width / 2), y)); d.text((x, y + h + 6), t, font=F, fill=(50, 50, 56), anchor='ma')


for n, x, t in (('frente', 240, 'Frente'), ('tres', 720, 'Tres cuartos'), ('lado', 1200, 'Perfil'), ('atras3', 1680, 'Espalda 3/4'), ('atras', 2160, 'Espalda')): pon(n, x, 190, 860, t)
for n, x, t in (('guardia', 400, 'Su guardia'), ('patada', 1180, 'Remolino de la Hoja'), ('pulgar', 1990, 'Pose del buen tipo')): pon(n, x, 1130, 740, t)
pon('pesas', 620, 1960, 540, 'Pesas «agallas» (cap. 82)'); pon('dupla', 1720, 1950, 560, 'A escala con el humano')
for k, (n, t) in enumerate((('c_firme', 'Firme'), ('c_sonrisa', 'Sonrisa'), ('c_esfuerzo', 'Esfuerzo'), ('c_llanto', 'Llanto'), ('c_sorpresa', 'Sorpresa'), ('c_feliz', 'Feliz'))): pon(n, 200 + 400 * k, 2590, 340, t, (.05, .08, .95, .98))
for n, x, t in (('c_nuca', 280, 'Nuca'), ('c_lado', 840, 'Perfil'), ('yeso', 1290, 'En el hospital'), ('c_furia', 1720, 'Ocho Puertas'), ('puertas', 2160, 'Ocho Puertas')): pon(n, x, 3010, 400, t)
im.convert('RGB').save(S)
