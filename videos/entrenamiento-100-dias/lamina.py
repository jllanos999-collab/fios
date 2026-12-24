"""Compone la hoja de personaje: python lamina.py CARPETA_RENDERS FUENTE.otf SALIDA.png"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R, F, O = sys.argv[1:]
W, H = 2400, 2960; BG = (240, 205, 150); INK = (28, 22, 34)
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); ft = lambda s: ImageFont.truetype(F, s)
def put(n, x, y, h, shadow=True):
    i = Image.open(f'{R}/{n}.png').convert('RGBA'); w = i.width * h // i.height; i = i.resize((w, h), Image.LANCZOS)
    im.paste(i, (x - w // 2, y), i)
d.text((80, 60), 'EL PROTAGONISTA', font=ft(104), fill=INK); d.text((84, 184), 'Humano promedio · Día 0 · Mono de tiburón', font=ft(44), fill=(120, 70, 50))
d.rounded_rectangle([60, 280, W - 60, 1320], 40, fill=(250, 226, 184))
for k, (n, t) in enumerate((('frente', 'Frente'), ('tres', '3/4'), ('lado', 'Perfil'), ('atras', 'Espalda'))):
    x = 340 + 573 * k; d.ellipse([x - 170, 1195, x + 170, 1245], fill=(222, 180, 126)); put(n, x, 270, 970); d.text((x, 1282), t, font=ft(36), fill=INK, anchor='mm')
d.text((80, 1360), 'Expresiones', font=ft(56), fill=INK)
for k, (n, t) in enumerate((('chill', 'Tranquilo'), ('decidido', 'Decidido'), ('dolor', 'Dolor'), ('susto', 'Susto'), ('feliz', 'Feliz'), ('cansado', 'Agotado'))):
    x = 60 + 384 * k; c = [(250, 226, 184), (246, 186, 120), (226, 132, 110), (170, 196, 224), (250, 214, 110), (188, 178, 206)][k]
    i = Image.open(f'{R}/c_{n}.png').convert('RGBA').resize((470, 470), Image.LANCZOS); b = Image.new('RGBA', (360, 420), c + (255,)); b.alpha_composite(i.crop((55, 0, 415, 420)))
    m = Image.new('L', (360, 420), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 359, 419], 30, fill=255); im.paste(b, (x, 1450), m); d.text((x + 180, 1900), t, font=ft(36), fill=INK, anchor='mm')
d.text((80, 1970), 'Prueba de movimiento (esqueleto)', font=ft(56), fill=INK)
for k, (n, t) in enumerate((('brazos', 'La pose de la foto'), ('correr', 'Correr'), ('flex', 'Fuerza'))):
    x = 430 + 770 * k; d.ellipse([x - 230, 2795, x + 230, 2850], fill=(222, 180, 126)); put(n, x, 2030, 800); d.text((x, 2895), t, font=ft(36), fill=INK, anchor='mm')
im.save(O)
