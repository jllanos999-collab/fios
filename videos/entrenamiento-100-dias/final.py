"""Video completo: python final.py DIBUJOS_GANCHO DIBUJOS_CUERPO SALIDA.mp4 [fotogramas sueltos del cuerpo, en segundos]"""
import sys, os, json, math, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
GG, GC, OUT = sys.argv[1:4]; SUELTOS = sys.argv[4:]; AQUI = os.path.dirname(os.path.abspath(__file__)); ENT = os.path.join(AQUI, 'entrega')
sys.argv = ['montaje.py', GG, f'{ENT}/voces/1-brian.mp3', f'{ENT}/voces/1-brian.json', OUT]
import montaje as G, tiempo as TT
from montaje import W, H, F2, SR, ft
G.FIN = 99.                                                  # el gancho ya no funde a negro
cu, PL = TT.cu, TT.PLANOS; INK, CREMA = (18, 12, 26), (255, 250, 236)
AZUL, ROJO, VERDE, AMAR = (58, 88, 190), (208, 44, 50), (38, 140, 88), (255, 214, 64)
sen = math.sin
def sua(t, a, b): u = min(1, max(0, (t - a) / (b - a))); return u * u * (3 - 2 * u)
def reb(t, a, d=.22): u = min(1, max(0, (t - a) / d)); return 1 + 2.2 * (u - 1)**3 + 1.2 * (u - 1)**2


# ---------- que se ve en cada momento ----------
SEM = [('a1', 'SEMANA 1', 'RESPIRAR', 1), ('b1', 'SEMANA 2', 'BAJO EL AGUA', 3), ('c1', 'SEMANA 4', 'BOXEO', 5), ('d1', 'SEMANA 6', 'EQUILIBRIO', 7), ('e1', 'SEMANA 8', 'CANALIZAR', 9), ('f1', 'SEMANA 10', 'FUERZA', 13), ('g1', 'DÍA 100', 'LA ROCA', 14), ('g4', '12 SEMANAS DESPUÉS', '', 14)]
CHIP = {k: v for n, v in (('inhala fondo ring fluye camina vino espada toxina alza', ('ASÍ LO HACE JONATHAN', AZUL)), ('desmayo cerebro hundido frenesi rinon chapuzon puja espalda puno yeso', ('SI TÚ LO COPIAS', ROJO)), ('organos', ('LO QUE DICE LA CIENCIA', (92, 70, 160))), ('aparato socorrista saco siesta grulla escoba muerto martillo partida', ('VERSIÓN HUMANA', VERDE))) for k in n.split()}
S1 = PL['desmayo'][0] + cu('a2', 'apaga') - PL['desmayo'][0]; HIT = TT.acaba('g2') + .22; SUDA = cu('e2', 'suda'); CRAC = cu('f2', 'no'); HUNDE = cu('d3', 'hundes'); TAJO = cu('e1', 'defiende') + .14; ROCA = PL['partida'][0]; PUN = [PL['ring'][0] + a for a in (.55, 1.05, 1.75, 2.10, 3.55, 3.95)]; FRE = [PL['frenesi'][0] + .12 + .17 * i for i in range(7)]; SAC = [cu('c3', w) + e for w, e in (('vendas', 0), ('guantes', 0), ('guantes', .32), ('saco', 0), ('saco', .28))]
TEMB = [(S1 + .34, 30, .14), (HIT, 46, .16), (CRAC, 30, .14), (HUNDE + .1, 22, .15), (TAJO, 30, .13), (SUDA, 24, .12), (ROCA, 52, .20), (cu('b2', 'pesas') + .25, 16, .12)] + [(q, 13, .07) for q in PUN] + [(q, 8, .05) for q in FRE]
IMPACTO = [HIT, ROCA, TAJO, CRAC]


# ---------- subtitulos ----------
CAMBIO = {'treinta': '30', 'quince': '15', 'doce': '12'}; CLAVE = dict(rápido=ROJO, apaga=ROJO, sangre=ROJO, desmayas=ROJO, flotas=ROJO, rompe=ROJO, riñones=ROJO, hundes=ROJO, tumbarte=ROJO, no=ROJO, brazo=ROJO)
def frases():
    R = []
    for k in TT.LIN:
        W_, i, P = [], 0, TT.PAL[k]
        while i < len(P):
            w = P[i]; tx, e = w['text'], w['end']; j = i + 1; low = tx.lower()
            if k == 'a3' and low == 'ce': tx, e, j = 'CO₂,', P[i + 2]['end'], i + 3
            elif low == 'luck': tx, e, j = 'LUCK & PLUCK.', P[i + 2]['end'], i + 3
            elif low == 'ciento': tx, e, j = '101.', P[i + 1]['end'], i + 2
            elif k == 'g1' and low.startswith('cien'): tx = '100.'
            elif low in CAMBIO: tx = CAMBIO[low]
            W_.append(dict(t=tx, a=w['start'] + TT.INI[k], b=e + TT.INI[k])); i = j
        g = []
        for n, w in enumerate(W_):
            g.append(w); largo = sum(len(x['t']) + 1 for x in g); sig = W_[n + 1]['t'] if n + 1 < len(W_) else None
            if sig is None or re.search(r'[.,:]$', w['t']) or largo + len(sig) > 17 and (len(w['t']) > 3 or largo > 15): R.append(g); g = []
    return R


GR = frases()
def subtitulo(im, t, y=1400):
    for i, g in enumerate(GR):
        a = g[0]['a'] - .04; b = GR[i + 1][0]['a'] - .04 if i + 1 < len(GR) else 1e9
        if not a <= t < min(b, g[-1]['b'] + .40): continue
        tx = [w['t'].upper().strip(',:') for w in g]; s = 100
        while ft(s).getlength(' '.join(tx)) > W * .86: s -= 4
        f = ft(int(s * (1 + .14 * max(0, 1 - (t - a) / .12)))); x = W / 2 - f.getlength(' '.join(tx)) / 2; d = ImageDraw.Draw(im)
        for w, q in zip(g, tx):
            c = CLAVE.get(re.sub(r'\W', '', w['t'].lower())); d.text((x, y), q, font=f, anchor='lm', fill=((255, 96, 84) if c else (255, 226, 92)) if w['a'] - .03 <= t and (c or t < w['b'] + .06) else (255, 255, 255), stroke_width=int(s * .11), stroke_fill=INK); x += f.getlength(q + ' ')


# ---------- etiquetas y barra de semanas ----------
def placa(o, tx, y, s, c, k=1.):
    d = ImageDraw.Draw(o); f = ft(int(s * k)); w = f.getlength(tx) + s * 1.0; h = s * .86; x = W / 2 - w / 2; r = int(s * .34); d.rounded_rectangle([x + 7, y - h + 11, x + w + 7, y + h + 11], r, fill=(*INK, 255)); d.rounded_rectangle([x, y - h, x + w, y + h], r, fill=(*c, 255), outline=(*INK, 255), width=6); d.text((W / 2, y), tx, font=f, anchor='mm', fill=(*CREMA, 255))


def marcador(im, t, n):
    if n == 'manana': return
    i = max(j for j, s in enumerate(SEM) if t >= cu(s[0]) - .12 or j == 0); k, a, b, hasta = SEM[i]; t0 = cu(k) - .08; o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o); antes = SEM[i - 1][3] if i else 0
    x0, x1, y = 110, W - 110, 168; p = (x1 - x0) / 14; d.rounded_rectangle([x0 - 10, y - 17, x1 + 10, y + 17], 17, fill=(*INK, 235)); lleno = antes + (hasta - antes) * sua(t, t0, t0 + .6)
    for j in range(14):
        q = min(1, max(0, lleno - j)); d.rounded_rectangle([x0 + j * p + 3, y - 9, x0 + (j + 1) * p - 3, y + 9], 8, fill=(255, 255, 255, 60))
        if q > .05: d.rounded_rectangle([x0 + j * p + 3, y - 9, x0 + j * p + 3 + max(16, (p - 6) * q), y + 9], 8, fill=(*AMAR, 255))
    placa(o, a + (' · ' + b if b else ''), 262, 62, (34, 122, 132) if i < 6 else (150, 40, 52) if i == 6 else (34, 122, 132), .6 + .4 * reb(t, t0))
    if n in CHIP and not (n == 'puno' and t < HIT): tx, c = CHIP[n]; ini = min(PL[m][0] for m in PL if CHIP.get(m) == CHIP[n] and PL[m][0] <= t and all(CHIP.get(q) == CHIP[n] for q in PL if PL[m][0] <= PL[q][0] <= t)); placa(o, tx, 384, 46, c, .5 + .5 * reb(t, max(ini, HIT if n == 'puno' else 0)))
    im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))


# ---------- planos dibujados ----------
def rayado(c1, c2, t, n=26):
    im = Image.new('RGB', (W, H), c1); d = ImageDraw.Draw(im)
    for i in range(n): a = 2 * math.pi * i / n + t * .12; b = a + math.pi / n; d.polygon([(W / 2, 860), (W / 2 + 2400 * math.cos(a), 860 + 2400 * sen(a)), (W / 2 + 2400 * math.cos(b), 860 + 2400 * sen(b))], fill=c2)
    return im


def forma(d, pts, c, g=12): pts = [tuple(p) for p in pts]; d.polygon(pts, fill=c); d.line(pts + pts[:2], fill=INK, width=g, joint='curve')
def curva(P, n=14):
    P = np.array(P, float); R = []
    for i in range(len(P)): a, b, c, e = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]; [R.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u**3)) for u in np.linspace(0, 1, n, endpoint=False)]
    return np.array(R)
def rotul(d, tx, x, y, s, c=(255, 255, 255)): d.text((x, y), tx, font=ft(int(s)), anchor='mm', fill=c, stroke_width=int(s * .12), stroke_fill=INK)
def mezc(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


CEREBRO = curva([(-330, 40), (-318, -90), (-230, -205), (-80, -258), (90, -250), (235, -185), (325, -60), (322, 60), (235, 125), (110, 120), (20, 150), (-110, 160), (-230, 130)])
def cerebro(t):
    a = PL['cerebro'][0]; L = cu('a3', 'cerebro') - a; M = cu('a3', 'menos') - a; s = t - a; k = sua(s, .5, M + .3); im = rayado((46, 30, 78), (56, 38, 92), t); d = ImageDraw.Draw(im); cx, cy = W / 2, 800 + 8 * sen(t * 3); g = np.random.default_rng(4)
    an = 78 - 50 * k                                         # la arteria se estrecha
    for q, c in ((an + 14, INK), (an, mezc((214, 48, 58), (150, 48, 78), k))): d.polygon([(cx + 10 - q, 1330), (cx + 10 + q, 1330), (cx + 40 + q * .8, cy + 90), (cx + 40 - q * .8, cy + 90)], fill=c)
    for i in range(int(13 - 8 * k)): u = (i / 13 + s * (.55 - .3 * k) + g.uniform(0, .05)) % 1; y = 1320 - u * 420; x = cx + 10 + 30 * u + g.uniform(-.55, .55) * an; r = 15; d.ellipse([x - r, y - r * .75, x + r, y + r * .75], fill=(255, 116, 104), outline=INK, width=4)
    d.polygon([tuple(p) for p in curva([(cx + 120, cy + 80), (cx + 270, cy + 90), (cx + 262, cy + 200), (cx + 150, cy + 215)])], fill=mezc((226, 120, 142), (118, 104, 140), k), outline=INK, width=12); c1 = mezc((255, 158, 176), (142, 128, 164), k); c2 = mezc((214, 96, 124), (98, 86, 124), k); forma(d, CEREBRO + [cx, cy], c1, 14)
    for P in ([(-250, -60), (-160, -110), (-110, -30), (-190, 30)], [(-90, -200), (-30, -110), (60, -140), (30, -40), (-60, 0)], [(120, -200), (130, -110), (220, -90), (200, 0)], [(-240, 90), (-120, 60), (-40, 90), (60, 40), (180, 70), (270, 20)], [(-10, 10), (70, -10), (130, -50)]):
        q = np.array(P, float) + [cx, cy]; q = np.vstack([q[0], q, q[-1]]); R = [.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * u + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * u * u + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * u**3) for i in range(1, len(q) - 2) for u in np.linspace(0, 1, 12)]; d.line([tuple(p) for p in R], fill=c2, width=15, joint='curve')
    fe = k > .6
    for x in (-95, 95):
        if fe: [d.line([(cx + x - 26, cy - 20 - e), (cx + x + 26, cy - 20 + e)], fill=INK, width=13) for e in (26, -26)]
        else: d.ellipse([cx + x - 34, cy - 56, cx + x + 34, cy + 16], fill=(255, 255, 255), outline=INK, width=9); d.ellipse([cx + x - 12, cy - 32, cx + x + 12, cy - 6], fill=INK)
    d.arc([cx - 42, cy + (48 if fe else 20), cx + 42, cy + (108 if fe else 78)], 180 if fe else 0, 360 if fe else 180, fill=INK, width=12)
    for i in range(9): u = (s * .42 + i / 9) % 1; x = 130 + g.uniform(0, 820); y = 1000 - 640 * u; r = 50; al = min(1, s * 3) * (1 - .4 * u); x += 60 * (u) * (1 if x > W / 2 else -1); vis = k < .85 or i < 3; vis and (d.ellipse([x - r, y - r, x + r, y + r], fill=mezc((56, 38, 92), (120, 214, 236), al), outline=INK, width=7), d.text((x, y), 'CO₂', font=ft(34), anchor='mm', fill=INK))
    if s > M - .1: e = reb(s, M - .1); rotul(d, 'SANGRE ↓', cx, 1215, 92 * (.5 + .5 * e), (255, 96, 84))
    return im


RINON = curva([(0, -165), (85, -140), (125, -40), (118, 70), (60, 160), (-20, 160), (-52, 95), (-18, 20), (-40, -40), (-66, -110)])
def rinon(t):
    a = PL['rinon'][0]; s = t - a; R_ = cu('c2', 'rompe') - a; S_ = cu('c2', 'sangre') - a; K_ = cu('c2', 'daña') - a; im = rayado((94, 26, 40), (108, 32, 46), t); d = ImageDraw.Draw(im); g = np.random.default_rng(2); cx = W / 2; ab = 70 * sua(s, R_ - .05, R_ + .2); te = 7 * sen(s * 70) * (s < R_)
    for i in range(5):                                       # fibras que se parten
        y = 520 + i * 56
        for e in (-1, 1): z = [(cx + e * ab * (.7 + .3 * g.uniform()) + 14 * (-1)**j * e, y - 24 + 12 * j) for j in range(5)] if ab > 1 else [(cx, y - 24), (cx, y + 24)]; ex = cx + e * 400; pts = [(ex, y - 20 + te), *[(x, yy + te) for x, yy in z], (ex, y + 24 + te)]; forma(d, pts, (236, 98, 92) if i % 2 else (222, 78, 80), 8)
    for e in (-1, 1): forma(d, [(cx + e * 395, 500), (cx + e * 470, 610), (cx + e * 470, 670), (cx + e * 395, 780)], (250, 226, 200), 9)
    v = sua(s, S_ - .45, S_ - .1); y0, y1 = 830, 830 + 260 * v
    if v > .02:                                              # vaso sanguineo
        for q, c in ((46, INK), (34, (196, 36, 50))): d.line([(cx, y0 - 6), (cx, y1)], fill=c, width=q * 2); (v > .95) and [d.line([(cx, 1060), (cx + e * 190, 1090)], fill=c, width=q * 2) for e in (-1, 1)]
    vk = reb(s, S_ - .1, .3) if s > S_ - .1 else 0; da = sua(s, K_, K_ + .9)
    if vk > .02:
        for e in (-1, 1): P = RINON * [e, 1] * vk + [cx + e * 270 + (5 * sen(s * 60) if s > K_ else 0), 1100]; forma(d, P, mezc((226, 112, 104), (112, 62, 84), da), 13); d.line([tuple(p) for p in (RINON[8:44] * [e, 1] * .72 * vk + [cx + e * 285, 1100])], fill=mezc((255, 176, 160), (150, 92, 112), da), width=12)
        if s > K_ + .1: [d.line([(cx + e * 300 + x, 1100 + y) for x, y in ((0, -120), (-26, -60), (22, -20), (-18, 40), (10, 100))], fill=INK, width=11, joint='curve') for e in (-1, 1)]
    if s > R_:                                               # restos de musculo viajando
        for i in range(26):
            u = (s - R_) * .75 - i * .05
            if not 0 < u < 1.5: continue
            x = cx + g.uniform(-1, 1) * 22 + g.uniform(-1, 1) * 70 * max(0, 1 - u * 4); y = 640 + min(u, .8) * 540; e = 1 if i % 2 else -1; x += e * 240 * max(0, u - .8) / .7; r = 13 + 6 * (i % 3); d.regular_polygon((x, y, r), 5, rotation=i * 40 + int(s * 90), fill=(255, 178, 92), outline=INK)
    if R_ < s < R_ + .75: rotul(d, '¡RAS!', cx, 640, 150 * (.4 + .6 * reb(s, R_)), (255, 226, 92))
    return im


HIGADO = curva([(-150, -60), (-60, -92), (80, -74), (170, -40), (110, 10), (10, 34), (-60, 92), (-140, 70), (-172, 0)])
def organos(t):
    a = PL['organos'][0]; s = t - a; L_ = cu('e3', 'hígado') - a; K_ = cu('e3', 'riñones') - a; im = _frente(); d = ImageDraw.Draw(im); cx = W / 2; HY, RY = 860, 1030; g = np.random.default_rng(3)
    for t0, P, c, x, y, tx, ty in ((L_, HIGADO, (178, 62, 66), cx - 22, HY, 'HÍGADO', 800), (K_, None, (232, 116, 104), cx, RY, 'RIÑONES', 1215)):
        e = reb(s, t0 - .08, .28) if s > t0 - .08 else 0
        if e <= .02: continue
        pu = e * (1 + .05 * sen(s * 11)); q = [P * pu + [x, y]] if P is not None else [RINON * [z * .55, .55] * pu + [cx + z * 88, y] for z in (-1, 1)]
        for w in q: d.line([tuple(p) for p in w] + [tuple(w[0])], fill=(255, 236, 150), width=34, joint='curve'); forma(d, w, c, 10)
        rotul(d, tx, cx + (300 if P is not None else 0), ty, 84 * (.5 + .5 * min(1.1, e)), (255, 226, 92))
    for i in range(16):
        u = (s * .8 + i / 16) % 1; y = 560 + 620 * u; x = cx + g.uniform(-150, 150); limpio = (y > HY and s > L_ + .1) or (y > RY and s > K_)
        if s > .15 and y < 1130: r = 15; d.ellipse([x - r, y - r, x + r, y + r], fill=(130, 226, 150) if limpio else (146, 62, 178), outline=INK, width=5)
    return im


_FR = []
def _frente():
    if not _FR:
        im = Image.open(f'{GC}/frente_000.png').convert('RGB').resize((W, H), Image.LANCZOS); m = np.asarray(im, float); lum = m.mean(2, keepdims=True); fondo = np.asarray(rayado((30, 38, 74), (38, 48, 90), 0), float); q = (np.abs(m - m[4, 4]).max(2) > 10).astype(np.uint8) * 255; q = Image.fromarray(q).filter(ImageFilter.MedianFilter(5)); fg = Image.fromarray((np.clip(lum * .40, 0, 255) * [.62, .85, 1.35]).clip(0, 255).astype(np.uint8)); b = Image.fromarray(fondo.astype(np.uint8)); b.paste(fg, (0, 0), q); _FR.append(b)
    return _FR[0].copy()


def calendario(t):
    a, b = PL['calendario']; s = t - a; Q = cu('g4', 'permiso') - a; im = rayado((250, 206, 120), (253, 216, 140), t); d = ImageDraw.Draw(im); u = min(1, s / (Q - .05)); n = min(12, 1 + int(12 * u**1.25)); cx, x0, y0, x1, y1 = W / 2, 190, 560, 890, 1230
    d.rounded_rectangle([x0 + 18, y0 + 24, x1 + 18, y1 + 24], 44, fill=(196, 140, 84)); [d.rounded_rectangle([x0 + 4 * k, y0 + 10 * k, x1 - 4 * k, y1 + 10 * k], 44, fill=(236, 226, 206), outline=INK, width=9) for k in (3, 2, 1)]; d.rounded_rectangle([x0, y0, x1, y1], 44, fill=CREMA, outline=INK, width=13); d.rounded_rectangle([x0, y0, x1, y0 + 170], 44, fill=(208, 60, 56), outline=INK, width=13); d.rectangle([x0 + 8, y0 + 110, x1 - 8, y0 + 166], fill=(208, 60, 56)); d.line([(x0, y0 + 170), (x1, y0 + 170)], fill=INK, width=12)
    for x in (340, 740): d.rounded_rectangle([x - 20, y0 - 58, x + 20, y0 + 52], 20, fill=(188, 194, 206), outline=INK, width=9)
    d.text((cx, y0 + 96), 'SEMANA', font=ft(96), anchor='mm', fill=CREMA); d.text((cx, y0 + 420), str(n), font=ft(370), anchor='mm', fill=INK)
    if n < 12: v = (12 * u**1.25) % 1; al = [(x0 + 12, y0 + 176), (x1 - 12, y0 + 176), (x1 - 12 + 120 * v, y0 + 176 + 470 * (1 - v)), (x0 + 12 + 160 * v, y0 + 176 + 440 * (1 - v) - 60 * v)]; d.polygon(al, fill=(250, 240, 220), outline=INK, width=8)
    if s > Q:
        e = 1 + 1.6 * max(0, 1 - (s - Q) / .14); o = Image.new('RGBA', (W, H)); q = ImageDraw.Draw(o); w = 330 * e; h = 92 * e; q.rounded_rectangle([cx - w, 1010 - h, cx + w, 1010 + h], 26, fill=(255, 250, 236, 235), outline=(38, 140, 88, 255), width=16); q.text((cx, 1010), 'ALTA MÉDICA ✓', font=ft(int(76 * e)), anchor='mm', fill=(38, 140, 88, 255)); o = o.rotate(11, Image.BICUBIC, center=(cx, 1010)); im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))
    return im


# ---------- fotograma del cuerpo ----------
def fuerza(im, t):
    """La fuerza sube del pie a la cadera y a la mano."""
    f = f'{GC}/escoba_{int(round((t - PL["escoba"][0]) * 15 - .49)):03d}.json'
    if not os.path.exists(f): return
    q = json.load(open(f)); q = q[max(q, key=int)] if isinstance(q, dict) else q; P = np.array([(x * W, (1 - y) * H) for x, y in q]); a = [cu('e4', w) for w in ('pie', 'cadera', 'mano')]; u = 0 if t < a[0] - .05 else .25 + 1.75 * sua(t, a[0], a[1]) if t < a[1] + .02 else 2 + 4 * sua(t, a[2] - .30, a[2] + .12) + sua(t, a[2] + .1, a[2] + .3)
    if u <= 0: return
    n = int(u); pts = [tuple(p) for p in P[:n + 1]]
    if n < len(P) - 1: pts.append(tuple(P[n] + (P[n + 1] - P[n]) * (u - n)))
    o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o); [(d.line(pts, fill=c, width=w, joint='curve'), [d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c) for x, y in pts]) for c, w in (((255, 180, 40, 110), 62), ((255, 214, 64, 255), 30), ((255, 252, 220, 255), 12))]; x, y = pts[-1]; r = 44 + 8 * sen(t * 40); d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 246, 190, 255), outline=(255, 170, 40, 255), width=9); im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))
    for w, tx, i, dx in ((1, 'CADERA', 2, -210), (2, 'MANO', 6, 30)):
        if t > a[w] - .05 and not t > a[w] + 1.3: rotul(ImageDraw.Draw(im), tx, min(W - 170, max(170, P[i][0] + dx)), P[i][1] - 105, 70 * (.5 + .5 * reb(t, a[w] - .05)), (255, 226, 92))


def onoma(im, tx, t, a, xy, s, c=(232, 48, 44), dur=.7, g=9):
    if not a <= t < a + dur: return
    o = Image.new('RGBA', im.size); x, y = xy[0] * W, xy[1] * H; ImageDraw.Draw(o).text((x, y), tx, font=ft(int(s * (.45 + .55 * reb(t, a, .14)))), anchor='mm', fill=(*c, 255), stroke_width=int(s * .12), stroke_fill=(255, 248, 226, 255)); o = o.rotate(g + 2 * sen(t * 50), Image.BICUBIC, center=(x, y)); im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))


def cuerpo(i):
    t = i / F2; n = next(m for m, (a, b) in PL.items() if a - 1e-6 <= t < b - 1e-6); a, b = PL[n]
    if n in TT.DIBUJO2D: im = globals()[n](int(t * 15 + 1e-6) / 15)
    else:
        q = int((t - a) * 15 + 1e-6); r = f'{GC}/{n}_{q:03d}.png'
        while not os.path.exists(r) and SUELTOS and q: q -= 1; r = f'{GC}/{n}_{q:03d}.png'      # vista previa con dibujos sueltos
        im = Image.open(r).convert('RGB'); im = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)
        if n == 'escoba': fuerza(im, t)
    te = sum(k * math.exp(-(t - q) / d) for q, k, d in TEMB if t >= q)
    if te > .8: z = 1 + te / 420; dx, dy = te * sen(i * 2.9), te * math.cos(i * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    for q in IMPACTO:
        e = i - math.ceil(q * F2 - 1e-6)
        if e in (0, 1): m = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2))) > 118; m = m if e else ~m; im = Image.fromarray(np.where(m[..., None], [255, 244, 214], [40, 8, 34]).astype(np.uint8))
        if 2 <= e < 7: im = Image.blend(im, Image.new('RGB', im.size, (255, 246, 210)), .5 * (1 - (e - 2) / 5))
    if n == 'martillo' and t > b - .30 or n == 'puno' and HIT - .25 < t < HIT: G.lineas(im, (W * .55, H * .45), i // 2, 160)
    if n == 'alza' and t < cu('f1', 'roca') + .3: G.lineas(im, (W * .5, H * .45), i // 2, 70, .75)
    onoma(im, 'ZZZ', t, PL['siesta'][0] + .45, (.30, .40), 130, (58, 88, 190), PL['siesta'][1] - PL['siesta'][0] - .45, 14); onoma(im, '¡CRAC!', t, HIT + .03, (.52, .30), 210, dur=1.1); onoma(im, '¡CRAC!', t, CRAC + .05, (.42, .33), 190, dur=.8); onoma(im, '¡SPLASH!', t, HUNDE + .15, (.40, .36), 160, (40, 130, 200), .7); onoma(im, '¡PUM!', t, S1 + .36, (.5, .34), 190, dur=.7); onoma(im, '¡PRRRT!', t, SUDA + .03, (.40, .30), 160, (168, 22, 56), .7); onoma(im, '¡BOOM!', t, ROCA + .1, (.5, .30), 200, (255, 140, 40), .8)
    marcador(im, t, n)
    if n == 'manana' and t > cu('g7', 'día') - .05: o = Image.new('RGBA', im.size); placa(o, 'DÍA 101', 262, 84, (208, 44, 50), .5 + .5 * reb(t, cu('g7', 'día') - .05)); im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))
    subtitulo(im, t); return im


# ---------- sonido ----------
def lee(f, p='/tmp'):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout; return np.frombuffer(r, np.float32).astype(float)


def sonido():
    G.FIN = TT.GANCHO; G.sonido(); gan = np.fromfile(f'{GG}/mezcla.f32', np.float32).astype(float); NG = round(TT.GANCHO * SR); gan = np.pad(gan, (0, max(0, NG - len(gan))))[:NG]; N = round(TT.FIN * SR); v = np.zeros(N); s = np.zeros(N); g = np.random.default_rng(1); T = lambda d: np.arange(int(d * SR)) / SR
    def pon(t0, x, k, y=s): a = max(0, int(t0 * SR)); b = min(N, a + len(x)); y[a:b] += k * x[:b - a]
    norm = lambda x: x / (np.abs(x).max() + 1e-9)
    def filtro(x, lo, hi): q = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); q *= (1 / (1 + (f / hi)**4)) * (1 - 1 / (1 + (f / max(lo, 1))**4)); return norm(np.fft.irfft(q, len(x)))
    bom = lambda d, f0: np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-T(d) * 5) + 34) / SR) * np.exp(-T(d) * 4.5)
    def soplo(d, lo, hi, p=1.): x = T(d); return filtro(g.normal(size=len(x)), lo, hi) * np.sin(np.pi * x / d)**p
    tono = lambda d, f, k: np.sin(2 * np.pi * f * T(d)) * np.exp(-T(d) * k)
    for k in TT.LIN: x = lee(f'{TT.VOZ}/{k}.mp3'); pon(TT.INI[k], x / np.sqrt((x[np.abs(x) > .01]**2).mean()) * .16, 1, v)          # misma sonoridad en todas las lineas
    S = {k: norm(lee(f'{ENT}/sfx/{k}.mp3')) for k in ('roca', 'hueso', 'chapuzon', 'golpes', 'musica')}; m = np.tile(S['musica'], int(N / len(S['musica'])) + 2)[:N]; e = np.ones(N); tt = np.arange(N) / SR
    e *= np.clip(tt / .5, 0, 1); e[(tt > HIT) & (tt < PL['calendario'][0])] = 0; e[(tt >= PL['calendario'][0]) & (tt < ROCA)] = .5; e *= np.clip((TT.FIN - tt) / .25, 0, 1); e = np.convolve(e, np.ones(900) / 900, 'same'); duck = np.convolve(np.abs(v), np.ones(6000) / 6000, 'same'); m = m / np.sqrt((m**2).mean()) * .055 * e * (1 - .45 * np.clip(duck / .06, 0, 1))
    for n, (a, b) in PL.items(): pon(a - .10, soplo(.22, 500, 5000), .07)                                                         # cambio de plano
    for k, *_ in SEM: pon(cu(k) - .1, tono(.5, 880, 9), .07); pon(cu(k) - .02, tono(.5, 1320, 9), .06)
    for q in np.arange(PL['inhala'][0] + .4, PL['inhala'][1] - 1, 1.3): pon(q, soplo(1.1, 300, 2500, 2), .10)
    f = 0; q = PL['desmayo'][0] + .1
    while q < S1 - .4: d = max(.14, .42 - .10 * f); pon(q, soplo(d, 600, 3500), .13); q += d * 1.25; f += .6
    pon(S1 - .1, tono(.5, 1180, 7), .07); pon(S1 + .34, bom(.8, 120), .55); pon(S1 + .34, soplo(.15, 200, 2500), .25)
    for i, q in enumerate(np.arange(cu('a3'), cu('a3', 'menos') + .6, .55)): pon(q + .05 * i, bom(.35, 60 - 3 * i), .30); pon(q + .18 + .05 * i, bom(.3, 50), .20)
    for q in np.arange(PL['aparato'][0] + .3, PL['aparato'][1] - .8, 1.25): pon(q, soplo(.9, 200, 900, 2), .10)
    a, b = PL['fondo'][0], PL['hundido'][1]; x = T(b - a); pon(a, filtro(g.normal(size=len(x)), 40, 260) * np.minimum(1, (x[-1] - x) * 6), .09)
    for q in g.uniform(a, cu('b2', 'desmayas') + .4, 34): x = T(.09); f = g.uniform(380, 900); pon(q, np.sin(2 * np.pi * (f * x + f * 5 * x * x)) * np.sin(np.pi * x / .09), .035)
    pon(cu('b2', 'pesas') + .25, bom(.8, 90), .45); pon(PL['socorrista'][0] + .5, tono(.35, 2350, 3) * (1 + .5 * np.sin(2 * np.pi * 32 * T(.35))), .05)
    gol = S['golpes']; i0 = int(np.argmax(np.abs(gol) > .35)); go = norm(gol[max(0, i0 - 200):i0 + int(.28 * SR)]) * np.linspace(1, 0, min(len(gol), i0 + int(.28 * SR)) - max(0, i0 - 200))**.5
    for q in PUN + SAC: pon(q - .01, go, .34)
    for q in FRE: pon(q - .01, go, .22)
    R_ = cu('c2', 'rompe'); pon(R_, soplo(.3, 700, 6000, .5), .28); pon(cu('c2', 'daña'), bom(.6, 80), .35)
    for q in (PL['siesta'][0] + .3, PL['siesta'][0] + 1.25): x = T(.7); pon(q, filtro(np.sign(np.sin(2 * np.pi * (62 + 8 * x) * x)) * (1 + .5 * g.normal(size=len(x))), 60, 700) * np.sin(np.pi * x / .7), .09)
    a, b = PL['fluye'][0], PL['grulla'][1]; x = T(b - a); pon(a, filtro(g.normal(size=len(x)), 300, 1800) * (1 + .35 * np.sin(x * 2.1)) / 1.35 * np.minimum(1, np.minimum(x, x[-1] - x) * 4), .040)
    for i in range(5): pon(PL['camina'][0] + .15 + i * math.pi / 5, tono(.7, 740 * 1.122**i, 5), .08); pon(PL['camina'][0] + .15 + i * math.pi / 5, soplo(.12, 500, 2500), .07)
    pon(HUNDE + .02, S['chapuzon'], .50)
    a = cu('e1', 'vino'); pon(a - .7, tono(1.6, 1568, 2.2), .05); pon(a - .5, tono(1.5, 2093, 2.4), .04)
    x = T(.9); pon(PL['espada'][0], tono(.9, 2637, 4) + .6 * tono(.9, 3951, 5), .05); pon(TAJO - .12, soplo(.25, 900, 8000), .22); pon(TAJO, bom(.7, 140), .40); pon(TAJO, np.sign(np.sin(2 * np.pi * 95 * T(.35))) * soplo(.35, 800, 6000, .6), .12)
    for i in range(4): x = T(.10); pon(PL['toxina'][0] + .5 + .42 * i, np.sin(2 * np.pi * (300 * x + 2600 * x * x)) * np.exp(-x * 30), .13)
    x = T(max(.2, SUDA - PL['puja'][0] - .3)); pon(PL['puja'][0] + .25, filtro(np.sign(np.sin(2 * np.pi * np.cumsum(70 + 60 * x / x[-1]) / SR)), 80, 700) * (x / x[-1]), .06); x = T(.4); pon(SUDA, filtro(np.sign(np.sin(2 * np.pi * np.cumsum(120 - 90 * x) / SR)) * (1 + .6 * g.normal(size=len(x))), 60, 1500) * np.exp(-x * 5), .30); pon(SUDA + .05, S['chapuzon'][:int(.6 * SR)] * np.linspace(1, 0, int(.6 * SR)), .22)
    for w, f in (('hígado', 660), ('riñones', 880)): pon(cu('e3', w), tono(.4, f, 9), .13)
    for w, f in (('pie', 330), ('cadera', 440), ('mano', 660)): pon(cu('e4', w), tono(.5, f, 6), .12)
    pon(cu('e4', 'mano') - .12, soplo(.3, 600, 6000), .20); x = T(1.6); pon(PL['alza'][0] + .3, filtro(g.normal(size=len(x)), 30, 180) * np.sin(np.pi * x / 1.6), .40); pon(cu('f1', 'roca') + .1, bom(1, 80), .40)
    pon(CRAC, S['hueso'], .50); w = (PL['muerto'][1] - PL['muerto'][0]) / 3
    for i in range(3): pon(PL['muerto'][0] + w * (i + .95), bom(.4, 95), .28); x = T(.3); pon(PL['muerto'][0] + w * (i + .95), sum(np.sin(2 * np.pi * f * x) for f in (1240, 1870, 2630)) * np.exp(-x * 22), .035)
    for q in (0, .22): pon(PL['cien'][0] + .5 + q, S['hueso'][:int(.12 * SR)], .10)
    x = T(.7); pon(HIT - .72, filtro(g.normal(size=len(x)), 300, 3500) * (x / .7)**3, .25); pon(HIT, S['hueso'], .75); pon(HIT, bom(.5, 130), .45); [pon(HIT + .5 + q, tono(.05, 2100, 60), .05) for q in (0, .45)]
    pon(PL['yeso'][0] + .05, tono(.12, 990, 4), .07); pon(PL['yeso'][0] + .6, tono(.12, 990, 4), .07); a, Q = PL['calendario'][0], cu('g4', 'permiso')
    for i in range(1, 12): pon(a + (Q - a - .05) * (i / 12)**.8, soplo(.07, 900, 6000), .13)
    pon(Q + .12, bom(.35, 130), .45); pon(PL['martillo'][1] - .30, soplo(.30, 400, 5000, 2), .30); pon(ROCA, S['roca'], .65); pon(ROCA, bom(1.4, 150), .60)
    for i, f in enumerate((523, 659, 784, 1047)): pon(cu('g6') + .1 * i, tono(.8, f, 5), .07)
    q = cu('g6') + math.pi / 7.5
    while q < PL['partida'][1] - .1: pon(q, soplo(.06, 900, 5000, .5), .16); q += math.pi / 7.5
    x = T(.45); pon(TT.FIN - 1.12, np.sign(np.sin(2 * np.pi * np.cumsum(500 + 900 * np.sin(x * 26)) / SR)) * filtro(g.normal(size=len(x)), 400, 5000) * (1 - x / .45), .10); pon(TT.FIN - 1.1, bom(.9, 110), .40)
    y = v + s * .62 * (1 - .25 * np.clip(duck / .06, 0, 1)) + m; y = np.tanh(y * 1.5) / 1.5; r = lambda z: np.sqrt((z[np.abs(z) > .01]**2).mean()); y *= min(.95 / np.abs(y).max(), r(gan) / r(y)); np.concatenate([gan, y]).astype(np.float32).tofile(f'{GC}/mezcla.f32'); np.concatenate([gan * 0, v]).astype(np.float32).tofile(f'{GC}/voz.f32')


def todo(j): return (G.cuadro(j) if j < NGF else cuerpo(j - NGF)).tobytes()


NGF, NCF = round(TT.GANCHO * F2), round(TT.FIN * F2)
if __name__ == '__main__':
    if SUELTOS == ['sonido']: sonido(); sys.exit()
    if SUELTOS:
        for x in SUELTOS: cuerpo(int(float(x) * F2)).save(f'{GC}/v_{float(x):06.2f}.png')
        sys.exit()
    from multiprocessing import Pool
    sonido(); p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(F2), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', f'{GC}/mezcla.f32', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(3) as pool: [p.stdin.write(b) for b in pool.imap(todo, range(NGF + NCF), 4)]
    p.stdin.close(); sys.exit(p.wait())
