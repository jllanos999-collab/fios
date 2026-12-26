"""Planos dibujados a mano (sin Blender): cada funcion recibe segundos desde que empieza el plano y devuelve el cuadro."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import linea as L
AQUI = os.path.dirname(os.path.abspath(__file__)); W, H, INK = 1080, 1920, (18, 12, 26); CU = ''; _f = {}
def ft(s): return _f.setdefault(int(s), ImageFont.truetype(f'{AQUI}/../../tools/blender/font-bold.otf', max(1, int(s))))
sen, cos, pi = math.sin, math.cos, math.pi; c01 = lambda x: min(1., max(0., x))
def sua(t, a, b): x = c01((t - a) / (b - a)); return x * x * (3 - 2 * x)
def reb(t, a, d=.16, k=1.9): x = c01((t - a) / d) - 1; return 1 + (k + 1) * x**3 + k * x**2 if t > a else 0.
def en(n, k, p, **q): return L.cu(k, p, **q) - L.PLANOS[n][0]
def mezc(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))
def rayado(c1, c2, t, cy=860, n=26):
    im = Image.new('RGB', (W, H), c1); d = ImageDraw.Draw(im)
    for i in range(n): a = 2 * pi * i / n + t * .12; b = a + pi / n; d.polygon([(W / 2, cy), (W / 2 + 2400 * cos(a), cy + 2400 * sen(a)), (W / 2 + 2400 * cos(b), cy + 2400 * sen(b))], fill=c2)
    return im
def forma(d, pts, c, g=12): pts = [tuple(p) for p in pts]; d.polygon(pts, fill=c); d.line(pts + pts[:2], fill=INK, width=g, joint='curve')
def curva(P, n=14):
    P = np.array(P, float); R = []
    for i in range(len(P)): a, b, c, e = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]; R += [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u**3) for u in np.linspace(0, 1, n, endpoint=False)]
    return np.array(R)
def rotul(d, tx, x, y, s, c=(255, 255, 255)): s > 3 and d.text((x, y), tx, font=ft(s), anchor='mm', fill=c, stroke_width=int(s * .12), stroke_fill=INK)


# ---------- sabado: pagina de manga con toda la semana ----------
CUAD = [([(30, 40), (610, 40), (540, 620), (30, 700)], 'l_mar', .5), ([(640, 40), (1050, 40), (1050, 560), (570, 616)], 'l_mie', .5), ([(30, 735), (500, 668), (430, 1310), (30, 1360)], 'l_jue', .42), ([(530, 664), (1050, 596), (1050, 1240), (460, 1306)], 'l_lun', .45), ([(30, 1395), (1050, 1275), (1050, 1880), (30, 1880)], 'l_vie', .60)]
def l_sab(t):
    im = Image.new('RGB', (W, H), (250, 246, 236)); j = int(t * 15)
    for i, (P, n, cy) in enumerate(CUAD):
        a = .02 + .09 * i
        if t < a: continue
        N = round((L.PLANOS[n][1] - L.PLANOS[n][0]) * 15); f = Image.open(f'{CU}/{n}_{(j + 5 * i + N // 3) % N:03d}.png').convert('RGB'); x0, y0 = min(p[0] for p in P), min(p[1] for p in P); w, h = max(p[0] for p in P) - x0, max(p[1] for p in P) - y0; z = max(w / f.width, h / f.height) * 1.02; g = f.resize((int(f.width * z), int(f.height * z)), Image.LANCZOS); v = int((g.height - h) * cy); g = g.crop(((g.width - w) // 2, v, (g.width - w) // 2 + w, v + h)); m = Image.new('L', (w, h)); ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in P], fill=255); dx = int((1 - reb(t, a, .14, 1.2)) * 500) * (-1 if i % 2 == 0 else 1); im.paste(g, (x0 + dx, y0), m); q = [(x + dx, y) for x, y in P]; ImageDraw.Draw(im).line(q + q[:2], fill=INK, width=13, joint='curve')
    return im


# ---------- semana 1: el musculo se deshace ----------
def a_fibra(t):
    R_ = en('a_fibra', 'a3', 'deshace') + .05; S_ = en('a_fibra', 'a3', 'sangre'); im = rayado((94, 26, 40), (108, 32, 46), t); d = ImageDraw.Draw(im); g = np.random.default_rng(2); cx = W / 2; ab = 95 * sua(t, R_ - .05, R_ + .2); te = 8 * sen(t * 70) * (t < R_)
    v = sua(t, R_ + .1, R_ + .45)
    if v > .02:
        x0 = cx - 620 * v; x1 = cx + 620 * v
        for q, c in ((100, INK), (86, (176, 30, 46)), (60, (206, 44, 58))): d.line([(x0, 1200), (x1, 1200)], fill=c, width=q * 2)
        for i in range(10): u = (i / 10 + t * .55) % 1; x = -80 + 1240 * u; y = 1200 + 44 * sen(i * 2.1); (x0 < x < x1) and d.ellipse([x - 34, y - 21, x + 34, y + 21], fill=(236, 84, 84), outline=INK, width=6)
    for i in range(6):
        y = 440 + i * 78
        for e in (-1, 1):
            z = [(cx + e * ab * (.7 + .3 * g.uniform()) + 18 * (-1)**j * e, y - 33 + 16 * j) for j in range(5)] if ab > 1 else [(cx, y - 33), (cx, y + 33)]; ex = cx + e * 410; forma(d, [(ex, y - 28 + te), *[(x, yy + te) for x, yy in z], (ex, y + 33 + te)], (236, 98, 92) if i % 2 else (222, 78, 80), 9)
    for e in (-1, 1): forma(d, [(cx + e * 405, 405), (cx + e * 490, 560), (cx + e * 490, 690), (cx + e * 405, 868)], (250, 226, 200), 10)
    if t > R_:
        for i in range(40):
            u = (t - R_) * 1.15 - i * .028
            if not 0 < u < 2: continue
            x = cx + g.uniform(-1, 1) * 60 + g.uniform(-1, 1) * 160 * min(1, u); y = 620 + min(u, 1) * (580 + g.uniform(-60, 60)); x += (640 * (u - 1) if u > 1 else 0); r = 15 + 7 * (i % 3); d.regular_polygon((x, y, r), 5, rotation=i * 40 + int(t * 90), fill=(255, 178, 92), outline=INK)
        if t < R_ + .8: rotul(d, '¡RAS!', cx, 630, 170 * (.4 + .6 * reb(t, R_)), (255, 226, 92))
    return im


# ---------- semana 7: radiografia de la mano ----------
DEDOS = [((392, 1080), (330, 800), (292, 640), (274, 545), (262, 480)), ((478, 1050), (452, 730), (440, 540), (434, 425), (430, 345)), ((562, 1050), (566, 725), (570, 515), (572, 385), (574, 295)), ((640, 1070), (676, 765), (700, 585), (714, 470), (722, 395))]; PULG = ((372, 1160), (244, 1040), (170, 930), (120, 850)); MENI = DEDOS[0]
def _hueso(d, a, b, r, c, g=8):
    a, b = np.array(a, float), np.array(b, float); u = (b - a) / np.hypot(*(b - a)); n = np.array([-u[1], u[0]]); a, b = a + u * 9, b - u * 9; forma(d, curva([a + n * r, a - u * r * .25, a - n * r, a * .7 + b * .3 - n * r * .58, a * .3 + b * .7 - n * r * .55, b - n * r * .85, b + u * r * .2, b + n * r * .85, a * .3 + b * .7 + n * r * .55, a * .7 + b * .3 + n * r * .58], 6), c, g)
def d_mano(t):
    p_ = en('d_mano', 'd3', 'piel') - .08; q = en('d_mano', 'd3', 'truena') + .05; im = rayado((16, 34, 60), (20, 42, 72), t); s = t - q; C = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im); tie = 14 * math.exp(-s * 7) * sen(s * 80) if s > 0 else 0; z = 1 + .05 * sua(t, 0, q) + .16 * sua(t, q - .02, q + .18); k = sua(t, 0, .25)
    pt = lambda p: ((p[0] - 440) * z + 540 - 90 * (z - 1) + tie + 30, (p[1] - 850) * z + 830)
    M_ = MENI; rot = 21 * sua(t, q, q + .10); a, b = np.array(M_[0], float), np.array(M_[1], float); m = a * .33 + b * .67; w_ = math.radians(-rot); R = np.array([[cos(w_), -sen(w_)], [sen(w_), cos(w_)]]); g_ = lambda p: tuple(R @ (np.array(p, float) - m) + m + ([-10, 6] if s > 0 else [0, 0]))   # el del menique se parte por el cuello del metacarpo
    piel = (58, 104, 146)                                    # sombra de la carne
    for D_, r in [(x, 58) for x in ([MENI[0], *map(g_, MENI[1:])], *DEDOS[1:])] + [(PULG, 60)]: Q = [pt(p) for p in D_]; d.line([*Q, (Q[-1][0] + (Q[-1][0] - Q[-2][0]) * .3, Q[-1][1] + (Q[-1][1] - Q[-2][1]) * .3)], fill=piel, width=int(r * 2 * z), joint='curve'); [d.ellipse([x - r * z, y - r * z, x + r * z, y + r * z], fill=piel) for x, y in Q[-1:]]
    d.polygon([pt(p) for p in ((300, 800), (420, 700), (570, 690), (720, 760), (720, 1060), (670, 1240), (640, 1500), (380, 1500), (350, 1250), (200, 1080))], fill=piel); hu = (222, 238, 250)
    for p0, p1, r in (((400, 1500), (424, 1190), 46), ((610, 1500), (590, 1190), 40)): _hueso(d, pt(p0), pt(p1), r * z, hu)
    for x, y, r in ((410, 1130, 34), (474, 1116, 36), (548, 1112, 36), (618, 1128, 34), (450, 1172, 32), (524, 1176, 34), (590, 1174, 30)): X, Y = pt((x, y)); d.ellipse([X - r * z, Y - r * z, X + r * z, Y + r * z], fill=hu, outline=INK, width=8)
    for j, D_ in enumerate([*DEDOS[1:], PULG]): [_hueso(d, pt(x), pt(y), (30 - 3.5 * i) * z, hu) for i, (x, y) in enumerate(zip(D_[:-1], D_[1:]))]
    if s < 0: [_hueso(d, pt(x), pt(y), (30 - 3.5 * i) * z, hu) for i, (x, y) in enumerate(zip(M_[:-1], M_[1:]))]
    else:
        ro = (255, 112, 92); X, Y = pt(m); r = 120 * (1 + .10 * sen(t * 14)); o = Image.new('RGBA', im.size); ImageDraw.Draw(o).ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 50, 40, 190)); o = o.filter(ImageFilter.GaussianBlur(34)); im.paste(o.convert('RGB'), (0, 0), o.getchannel('A')); d = ImageDraw.Draw(im)
        _hueso(d, pt(a), pt(m), 30 * z, ro); _hueso(d, pt(g_(m)), pt(g_(b)), 29 * z, ro); [_hueso(d, pt(g_(x)), pt(g_(y)), (26.5 - 3.5 * i) * z, hu) for i, (x, y) in enumerate(zip(M_[1:-1], M_[2:]))]
        for i in range(9): w = i * .7 + .3; r0, r1 = 105 + 40 * sua(t, q, q + .15), 160 + 90 * sua(t, q, q + .15); (s < .5) and d.line([(X + r0 * cos(w), Y + r0 * sen(w)), (X + r1 * cos(w), Y + r1 * sen(w))], fill=(255, 226, 92), width=15)
    if t > p_:                                               # la piel de los nudillos
        for i, D_ in enumerate(DEDOS): X, Y = pt(D_[1]); e = reb(t, p_ + .07 * i, .15); (e > .05) and [d.line([(X - 40 * e, Y + v), (X - 12 * e, Y - 13 * e + v), (X + 14 * e, Y + 13 * e + v), (X + 42 * e, Y - 4 * e + v)], fill=c, width=w_, joint='curve') for v, c, w_ in ((0, INK, 28), (0, (232, 40, 48), 15))]
    return im


# ---------- semana 12: las puertas ----------
_S = []
def _lee():
    if not _S: i = Image.open(f'{AQUI}/entrega/silueta.png'); b = i.getchannel('A').getbbox(); i = i.crop((540 - 220, b[1], 540 + 220, b[3])); i = i.resize((int(i.width * 1.46), int(i.height * 1.46)), Image.LANCZOS); _S.extend((i, np.asarray(i.getchannel('A'), float) / 255, np.asarray(i.convert('L'), float) / 255))
    return _S
PX = lambda x, y: (540 + (x - 540) * 1.46, 400 + (y - 615) * 1.46)
PUERTAS = [(540, 652), (540, 700), (540, 775), (540, 808), (540, 862), (540, 898), (540, 945), (566, 838)]; NOM = ['APERTURA', 'DESCANSO', 'VIDA', 'DOLOR', 'LÍMITE', 'VISIÓN', 'ASOMBRO', 'MUERTE']
def _figura(im, osc, cla, dx=0, luz=None, halo=None):
    """Lee en dos tonos, con halo opcional."""
    f, a, g = _lee(); x0, y0 = int(540 - f.width / 2 + dx), 400
    if halo: m = Image.new('L', im.size); m.paste(f.getchannel('A'), (x0, y0)); m = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(halo[1])).point(lambda v: min(255, int(v * halo[2]))); im.paste(halo[0], (0, 0), m)
    q = np.clip(g * 1.5, 0, 1)[..., None]; c = np.array(osc) * (1 - q) + np.array(cla) * q; im.paste(Image.fromarray(c.astype(np.uint8)), (x0, y0), f.getchannel('A')); return im
def _punto(d, x, y, r, c, e=1.): r *= e; r > 1 and (d.ellipse([x - r - 7, y - r - 7, x + r + 7, y + r + 7], fill=INK), d.ellipse([x - r, y - r, x + r, y + r], fill=c), d.ellipse([x - r * .5, y - r * .6, x + r * .1, y - r * .1], fill=(255, 255, 255)))
def f_silu(t):
    a = en('f_silu', 'f1', 'ocho') - .05; g_ = en('f_silu', 'f1', 'guarda') - .05; q = en('f_silu', 'f1', 'quitan') + .02; k = sua(t, q, q + .3); im = rayado(mezc((14, 40, 52), (20, 92, 70), k), mezc((18, 48, 62), (28, 112, 84), k), t * (1 + 2 * k)); _figura(im, (14, 24, 44), mezc((52, 96, 128), (90, 214, 150), k), 5 * sen(t * 80) * (t > q), halo=((130, 255, 170), 34, 1.1 * k) if k > .02 else ((90, 170, 210), 14, .55)); d = ImageDraw.Draw(im)
    n = 0
    for i, (x, y) in enumerate(PUERTAS):
        t0 = a + .13 * i
        if t > t0: X, Y = PX(x, y); n = i + 1; _punto(d, X, Y, 17 + 3 * sen(t * 9 + i), (255, 92, 84) if i == 7 else (140, 255, 176), reb(t, t0))
    if t > g_ - .1:                                          # barra de fuerza con candado
        e = reb(t, g_ - .1, .2); x, y0, y1 = 930, 520, 1340; w = 52 * e; d.rounded_rectangle([x - w - 9, y0 - 9, x + w + 9, y1 + 9], 26, fill=INK); d.rounded_rectangle([x - w, y0, x + w, y1], 20, fill=(44, 62, 84)); v = .62 + .38 * sua(t, q, q + .35); yy = y1 - (y1 - y0) * v * sua(t, g_, g_ + .4); d.rounded_rectangle([x - w, yy, x + w, y1], 20, fill=mezc((250, 196, 60), (110, 246, 140), k)); rotul(d, 'FUERZA', x - 20, y1 + 58, 54 * e, (255, 226, 92))
        s = t - q; ly = 740 if s < 0 else 740 + 2600 * s * s - 500 * s; lx = x + (0 if s < 0 else 160 * s) + (6 * sen(t * 60) if -.4 < s < 0 else 0)
        if ly < H + 200: d.line([(x - w - 30, 822), (x + w + 30, 822)], fill=(255, 96, 84), width=12) if s < 0 else None; d.arc([lx - 40, ly - 82, lx + 40, ly + 20], 180 if s < 0 else 215, 360 if s < 0 else 395, fill=INK, width=30); d.arc([lx - 33, ly - 75, lx + 33, ly + 13], 180 if s < 0 else 215, 360 if s < 0 else 395, fill=(200, 208, 220), width=15); d.rounded_rectangle([lx - 66, ly - 34, lx + 66, ly + 66], 16, fill=(232, 72, 66), outline=INK, width=10); d.ellipse([lx - 13, ly - 8, lx + 13, ly + 18], fill=INK); d.rectangle([lx - 6, ly + 8, lx + 6, ly + 42], fill=INK)
    return im


def f_roto(t):
    h, m, o, v = (en('f_roto', 'f3', p) for p in ('huesos', 'músculos', 'octava', 'vida')); k = sua(t, 0, .25); ap = sua(t, v + .05, v + .55); im = rayado(mezc((92, 22, 30), (10, 8, 14), ap), mezc((112, 28, 36), (14, 11, 18), ap), t); osc, cla = mezc((60, 10, 20), (12, 10, 16), ap), mezc((226, 92, 66), (48, 44, 56), ap); tie = 9 * (math.exp(-(t - h) * 5) * (t > h) + math.exp(-(t - m) * 5) * (t > m)) * sen(t * 90); _figura(im, osc, cla, tie, halo=(mezc((130, 255, 170), (255, 70, 50), k), 30, .9 * (1 - ap))); d = ImageDraw.Draw(im); P = lambda x, y: (PX(x, y)[0] + tie, PX(x, y)[1])
    if t > h - .05 and ap < .9:                              # huesos con fisuras
        c = mezc((250, 240, 222), (60, 56, 66), ap); e = sua(t, h - .05, h + .12)
        for a, b in (((610, 798), (668, 884)), ((668, 890), (712, 968)), ((470, 798), (412, 884)), ((412, 890), (368, 968)), ((576, 990), (608, 1130)), ((612, 1142), (620, 1275)), ((504, 990), (472, 1130)), ((468, 1142), (460, 1275))):
            A, B = np.array(P(*a)), np.array(P(*b)); B = A + (B - A) * e; d.line([*map(tuple, (A, B))], fill=INK, width=34); [d.ellipse([q[0] - 21, q[1] - 21, q[0] + 21, q[1] + 21], fill=INK) for q in (A, B)]; d.line([*map(tuple, (A, B))], fill=c, width=17); [d.ellipse([q[0] - 13, q[1] - 13, q[0] + 13, q[1] + 13], fill=c) for q in (A, B)]
            if t > h + .12: M = (A + B) / 2; d.line([(M[0] - 26, M[1] - 12), (M[0] - 5, M[1] + 10), (M[0] + 6, M[1] - 10), (M[0] + 28, M[1] + 12)], fill=INK, width=13, joint='curve')
    if t > m - .02 and ap < .9:
        for i, (x, y) in enumerate(((520, 800), (562, 800), (522, 860), (560, 862), (524, 1040), (590, 1050), (640, 840), (440, 842))):
            X, Y = P(x, y); e = reb(t, m + .03 * i, .14); e > .1 and d.line([(X - 34 * e, Y - 30 * e), (X - 6 * e, Y - 4 * e), (X - 12 * e, Y + 8 * e), (X + 30 * e, Y + 32 * e)], fill=(255, 226, 92), width=13, joint='curve')
    if t > o - .1:
        X, Y = P(*PUERTAS[7]); la = abs(sen((t - o) * 7)) if t < v + .1 else 0; r = (34 + 16 * la) * reb(t, o - .1, .2) * (1 - .55 * ap); g = Image.new('RGBA', im.size); ImageDraw.Draw(g).ellipse([X - r * 3, Y - r * 3, X + r * 3, Y + r * 3], fill=(255, 40, 40, int(210 * (1 - ap)))); g = g.filter(ImageFilter.GaussianBlur(26)); im.paste(g.convert('RGB'), (0, 0), g.getchannel('A')); _punto(ImageDraw.Draw(im), X, Y, r, mezc((255, 56, 48), (70, 40, 48), ap))
    return im


# ---------- semana 12: el cerebro aprende a usar mas musculo ----------
CEREBRO = curva([(-330, 40), (-318, -90), (-230, -205), (-80, -258), (90, -250), (235, -185), (325, -60), (322, 60), (235, 125), (110, 120), (20, 150), (-110, 160), (-230, 130)])
SURCOS = ([(-250, -60), (-160, -110), (-110, -30), (-190, 30)], [(-90, -200), (-30, -110), (60, -140), (30, -40), (-60, 0)], [(120, -200), (130, -110), (220, -90), (200, 0)], [(-240, 90), (-120, 60), (-40, 90), (60, 40), (180, 70), (270, 20)], [(-10, 10), (70, -10), (130, -50)])
def f_cere(t):
    fr, pr, ap, us = en('f_cere', 'f5', 'freno'), en('f_cere', 'f5', 'principio'), en('f_cere', 'f5', 'aprende'), en('f_cere', 'f5', 'usar'); im = rayado((40, 32, 84), (50, 40, 100), t, 560); d = ImageDraw.Draw(im); cx = W / 2; cy = 590 + 8 * sen(t * 3); PR = [3, 5, 0, 7, 1, 6, 2, 4]; T_ = [.2, pr + .2, ap - .35, ap - .05, ap + .2, us + .02, us + .16, us + .30]; on = [0.] * 8
    for j, t0 in zip(PR, T_): on[j] = t0
    for i in range(8):                                       # nervio y fibra
        x = 155 + i * 110; e = sua(t, on[i], on[i] + .14); c = mezc((86, 84, 122), (255, 222, 84), e); Q = [(cx - 26 + i * 7, cy + 140), (cx + (x - cx) * .18, cy + 240), (x, 900), (x, 985)]; d.line(Q, fill=INK, width=24, joint='curve'); d.line(Q, fill=c, width=11, joint='curve'); pu = 46 + 9 * e * (1 + .5 * sen(t * 13 + i)); forma(d, curva([(x, 975), (x + pu * .55, 1040), (x + pu, 1180), (x + pu * .55, 1320), (x, 1385), (x - pu * .55, 1320), (x - pu, 1180), (x - pu * .55, 1040)], 8), mezc((104, 92, 128), (240, 88, 80), e), 11); d.line([(x - 12, 1060), (x - 17, 1180), (x - 12, 1300)], fill=mezc((134, 122, 158), (255, 164, 142), e), width=11, joint='curve')
        if e > .5: u = (t * 1.6 + i * .21) % 1; n = len(Q) - 1; s = u * n; k = int(s); X = Q[k][0] + (Q[k + 1][0] - Q[k][0]) * (s - k); Y = Q[k][1] + (Q[k + 1][1] - Q[k][1]) * (s - k); d.ellipse([X - 17, Y - 17, X + 17, Y + 17], fill=(255, 255, 255), outline=INK, width=5)
    n = sum(t > q for q in on); k = n / 8; e = 1 + .06 * sum(max(0, 1 - (t - q) / .2) for q in on if t > q); forma(d, CEREBRO * e + [cx, cy], mezc((226, 142, 172), (255, 176, 176), k), 14)
    for P in SURCOS: q = np.array(P, float) * e + [cx, cy]; q = np.vstack([q[0], q, q[-1]]); R = [.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * u + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * u * u + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * u**3) for i in range(1, len(q) - 2) for u in np.linspace(0, 1, 12)]; d.line([tuple(p) for p in R], fill=(214, 96, 124), width=15, joint='curve')
    for x in (-95, 95):
        ce = 0 if t < ap else 1; d.ellipse([cx + x - 36, cy - 58, cx + x + 36, cy + 18], fill=(255, 255, 255), outline=INK, width=9); px = 0 if ce else 10 * sen(t * 2.4); d.ellipse([cx + x - 14 + px, cy - 30, cx + x + 14 + px, cy], fill=INK); d.line([(cx + x - 40, cy - 78 - (12 if x < 0 else -12) * ce), (cx + x + 40, cy - 78 + (12 if x < 0 else -12) * ce)], fill=INK, width=14)
    d.arc([cx - 44, cy + 14, cx + 44, cy + 84], 10, 170, fill=INK, width=12)
    return im


if __name__ == '__main__':
    import sys; CU = sys.argv[1]
    for n in sys.argv[3:]:
        a, b = L.PLANOS[n]; I = [globals()[n](round((b - a) * u * 15) / 15).resize((360, 640)) for u in (.05, .25, .42, .58, .75, .95)]; o = Image.new('RGB', (6 * 363, 640)); [o.paste(i, (363 * k, 0)) for k, i in enumerate(I)]; o.save(f'{sys.argv[2]}/dd_{n}.png')
