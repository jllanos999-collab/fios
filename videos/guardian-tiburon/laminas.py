"""Laminas de presentacion: python laminas.py DIBUJOS SALIDA FUENTE"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D, O, FU = sys.argv[1:4]; ft = lambda s: ImageFont.truetype(FU, s)
def fondo(w, h, seed=3):
    y = np.linspace(0, 1, h)[:, None, None]; a = np.array([22, 20, 58]) * (1 - y) + np.array([74, 66, 138]) * y; im = Image.fromarray(np.broadcast_to(a, (h, w, 3)).astype(np.uint8)).convert('RGBA'); g = np.random.default_rng(seed); d = ImageDraw.Draw(im)
    for x, y_, r in zip(g.uniform(0, w, 260), g.uniform(0, h * .8, 260), g.uniform(.8, 3.4, 260)): d.ellipse([x - r, y_ - r, x + r, y_ + r], fill=(222, 226, 255, 255))
    return im
def lamina(out, titulo, filas, cw, ch):
    n = max(map(len, filas)); W = cw * n; H = 170 + (ch + 130) * len(filas) + 20; im = fondo(W, H); d = ImageDraw.Draw(im); d.text((W / 2, 95), titulo, font=ft(76), fill=(255, 255, 255), anchor='mm', stroke_width=5, stroke_fill=(20, 16, 44))
    for j, fila in enumerate(filas):
        x0 = (W - cw * len(fila)) // 2; y0 = 170 + j * (ch + 130)
        for i, (arch, nom, sub, col) in enumerate(fila):
            cx = x0 + cw * i + cw // 2; c = Image.open(f'{D}/{arch}.png').convert('RGBA'); k = ch / c.height; c = c.resize((int(c.width * k), ch), Image.LANCZOS); h = Image.new('RGBA', (W, H)); e = ImageDraw.Draw(h); e.ellipse([cx - cw * .42, y0 + ch * .10, cx + cw * .42, y0 + ch * .98], fill=(*col, 105)); im.alpha_composite(h.filter(ImageFilter.GaussianBlur(70)))
            e = ImageDraw.Draw(im); im.alpha_composite(c, (max(0, cx - c.width // 2), y0)) if cx - c.width // 2 >= 0 else im.alpha_composite(c.crop((c.width // 2 - cx, 0, c.width, ch)), (0, y0)); d = ImageDraw.Draw(im)
            d.text((cx, y0 + ch + 14), nom, font=ft(50), fill=col, anchor='mm', stroke_width=5, stroke_fill=(20, 16, 44)); d.text((cx, y0 + ch + 66), sub, font=ft(31), fill=(236, 236, 255), anchor='mm', stroke_width=3, stroke_fill=(20, 16, 44))
    im.convert('RGB').save(out)
A = (110, 220, 240); lamina(f'{O}/lamina-tiburon.png', 'LA ARMADURA DE TIBURÓN', [[('civil_tres', '1. MORTAL', 'mono y chanclas', (190, 196, 214)), ('chispa_tres', '2. CHISPA', 'un guante y una hombrera', A)], [('caballero_tres', '3. CABALLERO', 'armadura completa y ancla', A), ('supernova_tres', '4. SUPERNOVA', 'la estrella al máximo', (236, 255, 255))]], 900, 960)
lamina(f'{O}/lamina-orden.png', 'LA ORDEN DE LA ÚLTIMA LUZ', [[('itzel_tres', 'ITZEL', 'Colibrí', (96, 236, 226)), ('tadeo_tres', 'TADEO', 'Tortuga', (196, 226, 110))], [('nara_tres', 'NARA', 'Búho', (196, 170, 255)), ('ciro_tresd', 'CIRO', 'Escorpión de Fuego', (255, 150, 70))], [('bruno_tresd', 'BRUNO', 'Rinoceronte', (255, 206, 96)), ('caballero_tres', 'EL PROTA', 'Tiburón', A)]], 900, 960)
