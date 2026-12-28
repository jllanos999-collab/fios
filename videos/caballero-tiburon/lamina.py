"""Hojas de diseno: python lamina.py CARPETA_RENDERS CARPETA_SALIDA"""
import sys
from PIL import Image, ImageDraw, ImageFont
R, S = sys.argv[1:3]; W = 2400; N = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FB, FM, F, FC = (ImageFont.truetype(N, k) for k in (84, 48, 34, 28)); TX = (46, 44, 58)


class Hoja:
    def __init__(s, alto, tit, sub, col): s.im = Image.new('RGBA', (W, alto), (236, 236, 240, 255)); s.d = ImageDraw.Draw(s.im); s.d.rectangle([0, 0, W, 170], fill=col); s.d.text((60, 38), tit, font=FB, fill='white'); s.d.text((W - 60, 76), sub, font=F, fill=(255, 220, 150), anchor='ra'); s.col = col
    def pon(s, n, x, y, h, t='', nota=''):
        """Recorta lo vacio y centra la figura en x con alto h."""
        i = Image.open(f'{R}/{n}.png').convert('RGBA'); i = i.crop(i.getbbox()); k = min(h / i.height, 1.0 * s.maxw / i.width); i = i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS); s.im.alpha_composite(i, (int(x - i.width / 2), int(y + h - i.height)))
        if t: s.d.text((x, y + h + 12), t, font=F, fill=TX, anchor='ma')
        if nota: s.d.text((x, y + h + 54), nota, font=FC, fill=(104, 100, 122), anchor='ma')
    def cara(s, n, x, y, h, t):
        i = Image.open(f'{R}/{n}.png').convert('RGBA'); i = i.resize((h, h), Image.LANCZOS); f = Image.new('RGBA', (h, h), (214, 216, 226, 255)); f.alpha_composite(i); s.im.alpha_composite(f, (int(x - h / 2), y)); s.d.text((x, y + h + 10), t, font=F, fill=TX, anchor='ma')
    def banda(s, y, t): s.d.rectangle([60, y, 74, y + 52], fill=s.col); s.d.text((92, y), t, font=FM, fill=TX)


h = Hoja(4080, 'CABALLERO DE TIBURÓN', 'de mortal en pijama a caballero de oro', (40, 58, 96)); h.maxw = 720
h.banda(210, 'Su evolución')
h.maxw = 440
for n, x, t, q in (('civil_tres', 240, '1. Mortal', 'sin cosmos'), ('aprendiz_tres', 700, '2. Aspirante', 'cuero y vendas'), ('bronce_tres', 1180, '3. Bronce', 'velocidad del sonido')): h.pon(n, x, 300, 900, t, q)
h.maxw = 860; h.pon('oro_tres', 1920, 270, 930, '4. Oro', 'velocidad de la luz')
h.banda(1350, 'Armadura de bronce'); h.maxw = 560
for n, x, t in (('bronce_frente', 300, 'Frente'), ('bronce_atras3', 840, 'Espalda'), ('bronce_guardia', 1350, 'Guardia')): h.pon(n, x, 1430, 760, t)
h.cara('bronce_busto', 1970, 1440, 740, 'Detalle')
h.banda(2290, 'Armadura de oro'); h.maxw = 800
h.pon('oro_frente', 420, 2370, 720, 'Frente'); h.pon('oro_atras3', 1210, 2370, 720, 'Espalda'); h.cara('oro_busto', 1970, 2370, 720, 'Detalle')
h.banda(3210, 'Campos Elíseos: sin armadura'); h.maxw = 480; h.pon('eliseos_tres', 260, 3290, 660, 'Mono roto'); h.cara('eliseos_dolor', 760, 3380, 480, 'Aguantando'); h.maxw = 620
h.banda(3210, ''); h.d.text((1130, 3210), 'La armadura en reposo y su caja', font=FM, fill=TX); h.pon('totem', 1430, 3290, 660, 'Tótem'); h.maxw = 540; h.pon('caja', 2060, 3370, 520, 'Caja de Pandora')
h.im.convert('RGB').save(f'{S}/diseno-tiburon.png')

h = Hoja(4960, 'THANATOS Y SEIYA', 'el dios de la Muerte y quien llega al final', (30, 34, 58)); h.banda(210, 'Thanatos · con su sapuri'); h.maxw = 1120
h.pon('thanatos_frente', 610, 290, 1080, 'Frente'); h.pon('thanatos_providencia', 1790, 290, 1080, 'Terrible Providencia'); h.maxw = 800
h.pon('thanatos_tres', 420, 1450, 760, 'Tres cuartos'); h.pon('thanatos_atras3', 1210, 1450, 760, 'Espalda'); h.cara('thanatos_busto', 1970, 1450, 760, 'Detalle')
for k, (n, t) in enumerate((('calma', 'Calma'), ('desden', 'Desdén'), ('furia', 'Furia'), ('susto', '¿Un mortal?'))): h.cara(f'thanatos_c_{n}', 330 + 580 * k, 2310, 460, t)
h.banda(2880, 'Thanatos · sin sapuri'); h.maxw = 900; h.pon('caido_rodillas', 520, 2960, 660, 'Vencido'); h.cara('caido_busto', 1330, 2960, 660, 'Detalle'); h.cara('caido_c_dolor', 2030, 2960, 660, 'La estrella en la frente')
h.banda(3740, 'Seiya de Pegaso'); h.maxw = 640
for n, x, t in (('frente', 250, 'Frente'), ('atras3', 650, 'Espalda')): h.pon(f'seiya_{n}', x, 3820, 1000, t)
h.pon('seiya_puno', 1190, 3820, 1000, 'Con su casco'); h.cara('seiya_busto', 1690, 3830, 460, 'Detalle')
for (x, y), (n, t) in zip(((2160, 3830), (1690, 4360), (2160, 4360)), (('decidido', 'Decidido'), ('sonrisa', 'Sonrisa'), ('grito', 'Grito'))): h.cara(f'seiya_c_{n}', x, y, 460, t)
h.im.convert('RGB').save(f'{S}/diseno-thanatos-seiya.png')
