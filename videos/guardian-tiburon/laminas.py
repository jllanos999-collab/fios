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
A = (120, 200, 255)
lamina(f'{O}/lamina-caballeros.png', 'LA ORDEN DE LA ÚLTIMA LUZ', [[('tiburon_tres', 'EL PROTA', 'Caballero de Tiburón', A), ('itzel_tres', 'ITZEL', 'Colibrí', (96, 236, 200))], [('tadeo_tres', 'TADEO', 'Tortuga', (150, 226, 140)), ('nara_tres', 'NARA', 'Búho', (206, 184, 255))], [('ciro_tresd', 'CIRO', 'Escorpión de Fuego', (255, 130, 110)), ('bruno_tresd', 'BRUNO', 'Rinoceronte', (226, 230, 246))]], 900, 960)
lamina(f'{O}/lamina-ocaso.png', 'OCASO', [[('ocaso_tres', 'EL QUE APAGA LAS ESTRELLAS', 'su propia estrella está apagada', (255, 190, 110)), ('ocaso_busto', '', '', (255, 190, 110))]], 1000, 1100)
