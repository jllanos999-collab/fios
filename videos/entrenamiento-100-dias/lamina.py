"""Compone las hojas de personaje: python lamina.py CARPETA_RENDERS FUENTE.otf SALIDA.png [jonathan [rostro]]"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R, F, O = sys.argv[1:4]
if 'jonathan' in sys.argv:
    TIT, SUB = 'EL MAESTRO: JONATHAN', '1,95 m · Referencia del entrenamiento · No es el protagonista'
    VIS = ('j_frente', 'j_tres', 'j_lado', 'j_atras'); CA = (('jc_serio', 'Serio'), ('jc_sonrie', 'Orgulloso'), ('jc_grito', 'Grito'), ('jc_calma', 'Respiración'))
    MOV, T3 = (('j_puno', 'Golpe'), ('dupla', 'Con el protagonista, a escala real')), 'Prueba de movimiento y escala'
else:
    TIT, SUB = 'EL PROTAGONISTA', 'Humano promedio · Día 0 · Mono de tiburón'
    VIS = ('frente', 'tres', 'lado', 'atras'); CA = (('c_chill', 'Tranquilo'), ('c_decidido', 'Decidido'), ('c_dolor', 'Dolor'), ('c_susto', 'Susto'), ('c_feliz', 'Feliz'), ('c_cansado', 'Agotado'))
    MOV, T3 = (('brazos', 'La pose de la foto'), ('correr', 'Correr'), ('flex', 'Fuerza')), 'Prueba de movimiento (esqueleto)'
W, H = 2400, 2960; BG = (240, 205, 150); INK = (28, 22, 34)
if 'rostro' in sys.argv:                                 # tres cabezas grandes
    im = Image.new('RGB', (W, 1120), BG); d = ImageDraw.Draw(im); d.text((60, 44), 'JONATHAN: ROSTRO Y PEINADO', font=ImageFont.truetype(F, 78), fill=INK)
    for k, (n, t) in enumerate((('jr_frente', 'Frente'), ('jr_tres', '3/4'), ('jr_perfil', 'Perfil'))):
        i = Image.open(f'{R}/{n}.png').convert('RGBA').resize((880, 880), Image.LANCZOS).crop((68, 0, 812, 860)); b = Image.new('RGBA', i.size, (250, 226, 184, 255)); b.alpha_composite(i); m = Image.new('L', i.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, i.width - 1, i.height - 1], 36, fill=255)
        x = 60 + 768 * k; im.paste(b, (x, 160), m); d.text((x + 372, 1066), t, font=ImageFont.truetype(F, 40), fill=INK, anchor='mm')
    im.save(O); sys.exit()
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); ft = lambda s: ImageFont.truetype(F, s)
def put(n, x, y, h, shadow=True):
    i = Image.open(f'{R}/{n}.png').convert('RGBA'); w = i.width * h // i.height; i = i.resize((w, h), Image.LANCZOS)
    im.paste(i, (x - w // 2, y), i)
d.text((80, 60), TIT, font=ft(104), fill=INK); d.text((84, 184), SUB, font=ft(44), fill=(120, 70, 50))
d.rounded_rectangle([60, 280, W - 60, 1320], 40, fill=(250, 226, 184))
for k, (n, t) in enumerate(zip(VIS, ('Frente', '3/4', 'Perfil', 'Espalda'))):
    x = 340 + 573 * k; r = 205 if MOV[1][0] == 'dupla' and k < 2 else 170; d.ellipse([x - r, 1195, x + r, 1245], fill=(222, 180, 126)); put(n, x, 270, 970); d.text((x, 1282), t, font=ft(36), fill=INK, anchor='mm')
d.text((80, 1360), 'Expresiones', font=ft(56), fill=INK)
for k, (n, t) in enumerate(CA):
    x = 60 + 384 * k + 192 * (6 - len(CA)); c = [(250, 226, 184), (246, 186, 120), (226, 132, 110), (170, 196, 224), (250, 214, 110), (188, 178, 206)][k]
    i = Image.open(f'{R}/{n}.png').convert('RGBA').resize((470, 470), Image.LANCZOS); b = Image.new('RGBA', (360, 420), c + (255,)); b.alpha_composite(i.crop((55, 0, 415, 420)))
    m = Image.new('L', (360, 420), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 359, 419], 30, fill=255); im.paste(b, (x, 1450), m); d.text((x + 180, 1900), t, font=ft(36), fill=INK, anchor='mm')
d.text((80, 1970), T3, font=ft(56), fill=INK)
for k, (n, t) in enumerate(MOV):
    x = 430 + 770 * k + (250 if len(MOV) == 2 else 0) * (1 + k * .6); x = int(x); r = 340 if len(MOV) == 2 else 230; d.ellipse([x - r, 2790, x + r, 2850], fill=(222, 180, 126)); put(n, x, 2030, 800); d.text((x, 2895), t, font=ft(36), fill=INK, anchor='mm')
im.save(O)
