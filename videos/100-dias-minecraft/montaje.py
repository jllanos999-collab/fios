"""Une el gancho con voz, subtitulos, rotulos y sonido: python montaje.py CARPETA_DIBUJOS SALIDA.mp4 [segundos...]
Con segundos solo guarda esos fotogramas (v_X.png). Con 'sonido' solo hace la mezcla."""
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); G, OUT = sys.argv[1:3]; W, H, FPS, SR = 1080, 1920, 30, 48000; ENT = f'{AQUI}/entrega'
PLANOS = dict(g1=(0, 3.0), g2=(3.0, 5.4), g3=(5.4, 6.8), g4=(6.8, 8.6), g5=(8.6, 10.1)); FIN = 10.1
CAEN = [.62, .80, .98, 1.18, 1.36, 1.62]; BOLSA = 2.50; CAE = 3 + 1.52 + .26; RUGE = 6.8 + .72; ROMPE = 8.6 + .42; SUSTO = 8.6 + .84
VOZ = dict(h1=.05, h2=3.08, h3=5.44)
FT = f'{AQUI}/../../tools/blender/font-bold.otf'; _f = {}
def ft(s): return _f.setdefault(int(s), ImageFont.truetype(FT, int(s)))
c01 = lambda x: min(1., max(0., x))
def reb(t, a, d=.16, k=1.9): x = c01((t - a) / d) - 1; return 1 + (k + 1) * x**3 + k * x**2


# ---------- subtitulos: grupos cortos, la palabra que suena en color ----------
PAL = [dict(w, start=w['start'] + VOZ[k], end=w['end'] + VOZ[k]) for k in VOZ for w in json.load(open(f'{ENT}/voz/{k}.json'))]
CORTES = ['Steve carga', 'seis torres Eiffel', 'en la bolsa.', 'Este tipo', 'no puede', 'ni con un bloque.', 'Y en cien días...', 'tiene que matar', 'a una dragona.']; GR, _k = [], 0
for c in CORTES: n = len(c.split()); GR.append(PAL[_k:_k + n]); _k += n
assert _k == len(PAL) and all(' '.join(w['text'] for w in g) == c for g, c in zip(GR, CORTES)), 'los cortes no cuadran con la voz'
Y_SUB = 1450
FUERTE = {'seis': (255, 214, 64), 'bolsa.': (110, 236, 226), 'bloque.': (255, 214, 64), 'cien': (255, 214, 64), 'días...': (255, 214, 64), 'dragona.': (226, 130, 255)}


def subtitulo(im, t):
    for i, g in enumerate(GR):
        a = g[0]['start'] - .04; b = GR[i + 1][0]['start'] - .04 if i + 1 < len(GR) else FIN
        if not a <= t < min(b, g[-1]['end'] + .30): continue
        tx = [w['text'].upper().strip(',').replace('...', '') for w in g]; s = 106
        while ft(s).getlength(' '.join(tx)) > W * .86: s -= 3
        f = ft(s * (1 + .15 * max(0, 1 - (t - a) / .12))); x = W / 2 - f.getlength(' '.join(tx)) / 2; y = Y_SUB; d = ImageDraw.Draw(im); e = max(8, int(f.size * .12))
        d.text((x + 5, y + 9), ' '.join(tx), font=f, anchor='lm', fill=(18, 12, 26), stroke_width=e, stroke_fill=(18, 12, 26))
        for w, q in zip(g, tx): act = w['start'] - .03 <= t; c = FUERTE.get(w['text'], (255, 226, 92)) if act and (w['text'] in FUERTE or t < w['end'] + .05) else (255, 255, 255); d.text((x, y), q, font=f, anchor='lm', fill=c, stroke_width=e, stroke_fill=(18, 12, 26)); x += f.getlength(q + ' ')


# ---------- rotulos con esquinas de pixel ----------
def placa(im, tx, y, s, c, k=1., x=W / 2, u=8, tinta=(255, 250, 236)):
    f = ft(s); w = f.getlength(tx) + s * 1.0; h = s * 1.55; o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o); a, b = x - w / 2, y - h / 2; os_ = tuple(int(v * .62) for v in c); cl = tuple(min(255, int(v * 1.25 + 22)) for v in c)
    d.rectangle([a - u, b, a + w + u, b + h], fill=(18, 12, 26, 255)); d.rectangle([a, b - u, a + w, b + h + u], fill=(18, 12, 26, 255)); d.rectangle([a, b, a + w, b + h], fill=(*c, 255)); d.rectangle([a, b, a + w, b + u], fill=(*cl, 255)); d.rectangle([a, b + h - u, a + w, b + h], fill=(*os_, 255)); d.text((x, y), tx, font=f, anchor='mm', fill=(*tinta, 255))
    if k != 1: z = max(.02, k); o = o.transform(o.size, Image.AFFINE, (1 / z, 0, x - x / z, 0, 1 / z, y - y / z), Image.BICUBIC)
    im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))


def onoma(im, tx, t, a, xy, s, c, dur=.6, g=9):
    if not a <= t < a + dur: return
    o = Image.new('RGBA', im.size); x, y = xy[0] * W, xy[1] * H; f = ft(s * (.4 + .6 * reb(t, a, .13))); ImageDraw.Draw(o).text((x, y), tx, font=f, anchor='mm', fill=(*c, 255), stroke_width=int(s * .12), stroke_fill=(255, 248, 226, 255)); o = o.rotate(g + 2 * np.sin(t * 50), Image.BICUBIC, center=(x, y)); im.paste(o.convert('RGB'), (0, 0), o.getchannel('A'))


def lineas(im, c, seed, a=170, r0=.55, col=(255, 255, 255)):
    g = np.random.default_rng(seed); o = Image.new('L', im.size); d = ImageDraw.Draw(o)
    for q in g.uniform(0, 2 * np.pi, 70): r = g.uniform(r0, r0 + .3) * W; w = g.uniform(.006, .020); e = 2400; d.polygon([(c[0] + r * np.cos(q), c[1] + r * np.sin(q)), (c[0] + e * np.cos(q - w), c[1] + e * np.sin(q - w)), (c[0] + e * np.cos(q + w), c[1] + e * np.sin(q + w))], fill=a)
    im.paste(col, (0, 0), o)


_y, _x = np.mgrid[:H, :W]; VIN = (1 - .26 * np.clip(np.hypot((_x / W - .5) / .75, (_y / H - .5) / .72) - .55, 0, 1)**1.5 / .45**1.5 * .45)[..., None].astype(np.float32)


def cuadro(i):
    t = i / FPS; n = next(k for k, (a, b) in PLANOS.items() if round(a * FPS) <= i < round(b * FPS)); j = i - round(PLANOS[n][0] * FPS); im = Image.open(f'{G}/{n}_{j:03d}.png').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    im = Image.fromarray((np.asarray(im, np.float32) * VIN).clip(0, 255).astype(np.uint8))
    tem = sum(k * np.exp(-(t - q) / d) for q, k, d in [(q, 12 + 3 * m, .07) for m, q in enumerate(CAEN)] + [(CAE, 30, .11), (RUGE, 34, .34), (SUSTO, 16, .10)] if t >= q)
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(i * 2.9), tem * np.cos(i * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    if RUGE - .02 <= t < RUGE + .75: lineas(im, (W * .5, H * .42), i // 2, int(150 * (1 - (t - RUGE) / .75)), .62, (238, 206, 255))
    if SUSTO <= t < SUSTO + .30: lineas(im, (W * .55, H * .55), i // 2, 150, .60)
    e = i - round(RUGE * FPS)
    if e == 0: m = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2))) > 74; im = Image.fromarray(np.where(m[..., None], [250, 232, 255], [44, 12, 66]).astype(np.uint8))          # un fotograma de impacto
    if n == 'g1':
        k = sum(q <= t for q in CAEN)
        if k and t < BOLSA - .05: a = CAEN[k - 1]; placa(im, f'{k} TORRE' + 'S' * (k > 1), 250, 84, (206, 58, 48), 1 + .30 * max(0, 1 - (t - a) / .12))
        if BOLSA <= t: placa(im, '44,518 TONELADAS', 250, 74, (34, 122, 132), reb(t, BOLSA))
        onoma(im, '¡PLOP!', t, BOLSA, (.24, .47), 120, (34, 140, 146), .5)
    if n == 'g2':
        placa(im, '1 BLOQUE = 19 TONELADAS', 250, 62, (214, 150, 30), reb(t, 3.10)); onoma(im, '¡PLAF!', t, CAE, (.60, .36), 190, (232, 48, 44), .55)
    if n == 'g3': v = c01((t - 5.72) / .52)**1.5; placa(im, f'DÍA {int(1 + 99 * v)}', 250, 92, (206, 58, 48), reb(t, 5.42) * (1 + .22 * max(0, 1 - abs(t - 6.27) / .10)))
    if n == 'g4': onoma(im, '¡GRRRAAA!', t, RUGE + .03, (.5, .185), 176, (150, 52, 214), 1.0, 5)
    if n == 'g5': onoma(im, '¡CRAC!', t, ROMPE, (.40, .20), 150, (232, 48, 44), .40); SUSTO + .12 <= t and placa(im, 'DÍA 1', 250, 92, (206, 58, 48), reb(t, SUSTO + .12))
    subtitulo(im, t); q = min([abs(t - a) for a, _ in list(PLANOS.values())[1:]] + [9])
    if any(0 <= t - a < 1.5 / FPS for a, _ in list(PLANOS.values())[1:]): im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), .22)
    if FIN - t < .10: im = Image.blend(im, Image.new('RGB', im.size), c01(1 - (FIN - t) / .10))
    return im


# ---------- sonido en estereo ----------
def lee(f): r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout; return np.frombuffer(r, np.float32).astype(float)
def filtro(x, lo=0, hi=1e9): q = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(q / (1 + (f / hi)**4) * (1 if lo <= 0 else 1 - 1 / (1 + (f / lo)**4)), len(x))


def comprime(x, umbral=.16, razon=3., at=.005, rel=.09):
    """Compresor suave: iguala silabas flojas y fuertes."""
    m = 48; e = np.abs(x[:len(x) // m * m]).reshape(-1, m).max(1); s = np.zeros_like(e); v = 0; a, r = np.exp(-m / SR / at), np.exp(-m / SR / rel)
    for i, q in enumerate(e): v = q + (v - q) * (a if q > v else r); s[i] = v
    g = np.where(s > umbral, (s / umbral)**(1 / razon - 1), 1.); return x * np.interp(np.arange(len(x)), np.arange(len(g)) * m + m / 2, g)


T = lambda d: np.arange(int(d * SR)) / SR; norm = lambda x: x / (np.abs(x).max() + 1e-9)
bom = lambda d, f0: np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-T(d) * 5) + 34) / SR) * np.exp(-T(d) * 4.5); tono = lambda d, f, k: np.sin(2 * np.pi * f * T(d)) * np.exp(-T(d) * k); cuad = lambda d, f, k: filtro(np.sign(np.sin(2 * np.pi * f * T(d))), 0, 5000) * np.exp(-T(d) * k)
def agudo(x, r): return np.interp(np.arange(0, len(x), r), np.arange(len(x)), x)                              # cambia el tono


def voces(N, V):
    v = np.zeros(N)
    for k, a in V.items(): x = lee(f'{ENT}/voz/{k}.mp3'); x = x / np.sqrt((x[np.abs(x) > .01]**2).mean()) * .14; i = int(a * SR); b = min(N, i + len(x)); v[i:b] += x[:b - i]
    v = filtro(v, 75); v = v + .22 * filtro(v, 2600, 7500); return comprime(v)                               # quita retumbe, da claridad, empareja


def efectos(N, g):
    """Efectos del gancho en una pista estereo de N muestras; devuelve la pista y la funcion que coloca sonidos en ella."""
    s = np.zeros((N, 2))
    def pon(t0, x, k, pan=0.):
        a = int(t0 * SR); x = x[max(0, -a):]; a = max(0, a); b = min(N, a + len(x))
        if b > a: s[a:b, 0] += k * x[:b - a] * np.cos((pan + 1) * np.pi / 4) * 1.414; s[a:b, 1] += k * x[:b - a] * np.sin((pan + 1) * np.pi / 4) * 1.414
    S = {k: norm(lee(f'{ENT}/sfx/{k}.mp3')) for k in ('rugido', 'caida', 'aleteo', 'resbala', 'oro')}
    def soplo(d, lo, hi, p=1.): x = T(d); return norm(filtro(g.normal(size=len(x)), lo, hi)) * np.sin(np.pi * x / d)**p
    for i, q in enumerate(CAEN): pon(q - .02, agudo(S['caida'], .92 + .07 * i), .30 + .03 * i, (-.5, 0, .5, -.3, .3, 0)[i]); pon(q, bom(.4, 95), .30); pon(q, cuad(.16, 330 * 1.122**(2 * i), 16), .07)
    x = T(.52); pon(1.98, np.sin(2 * np.pi * np.cumsum(1500 - 2300 * x) / SR) * np.minimum(1, (.52 - x) * 12) * np.minimum(1, x * 30), .10); x = T(.11); pon(BOLSA, np.sin(2 * np.pi * (260 * x + 3600 * x * x)) * np.exp(-x * 26), .42); [pon(BOLSA + .07 + .07 * i, cuad(.22, f, 13), .07) for i, f in enumerate((784, 1047, 1568))]
    for a, _ in list(PLANOS.values())[1:]: pon(a - .13, soplo(.24, 500, 6000), .12)
    pon(3.12, S['oro'], .20, -.15); pon(3.7, S['resbala'][:int(.85 * SR)], .13, -.1); x = T(.24); pon(CAE - .26, np.sin(2 * np.pi * np.cumsum(1100 - 3000 * x) / SR) * np.sin(np.pi * x / .24), .10); pon(CAE, bom(.7, 130), .62); pon(CAE, soplo(.16, 150, 2600, .4), .32); [pon(CAE + .30 + .17 * i, cuad(.2, f, 9), .055) for i, f in enumerate((311, 262))]
    pon(5.50, agudo(S['aleteo'], .9), .22, -.6); pon(5.52, tono(.6, 1568, 6) + .6 * tono(.6, 2349, 7), .07)
    for i in range(14): pon(5.72 + .52 * (i / 14)**.66, cuad(.03, 1200 + 40 * i, 60), .07)
    pon(6.25, cuad(.35, 880, 8), .08); pon(6.86, S['aleteo'], .34, .3); x = T(.62); pon(RUGE - .64, norm(filtro(g.normal(size=len(x)), 200, 3200)) * (x / .62)**3, .20)
    pon(RUGE - .05, S['rugido'], .62); pon(RUGE, bom(1.5, 120), .55); pon(ROMPE, soplo(.05, 900, 7000, .3), .40); pon(ROMPE + .01, cuad(.07, 190, 40), .28); pon(ROMPE + .55, tono(.12, 420, 26), .22)
    for q in np.arange(9.17, 9.95, .112): pon(q, soplo(.045, 200, 1800, .5), .16, -.4 - .6 * (q - 9.17))                             # Steve se va de puntitas
    x = T(.42); pon(SUSTO, np.sign(np.sin(2 * np.pi * np.cumsum(500 + 900 * np.sin(x * 27)) / SR)) * norm(filtro(g.normal(size=len(x)), 400, 5000)) * (1 - x / .42), .13); pon(SUSTO, bom(.8, 100), .42); pon(SUSTO + .10, S['rugido'][:int(.55 * SR)] * np.linspace(.3, 1, int(.55 * SR)), .13)
    return s, pon


def sonido():
    N = int(FIN * SR); v = voces(N, VOZ); s, _ = efectos(N, np.random.default_rng(1)); m = norm(lee(f'{ENT}/sfx/musica.mp3'))[:N]; m = np.pad(m, (0, N - len(m))); t = np.arange(N) / SR; e = np.minimum(1, t / .03 + .3); e = np.where((t > RUGE - .08) & (t < RUGE + .95), .22, e); e = np.where((t > ROMPE), 0, e); e = np.convolve(e, np.ones(1200) / 1200, 'same'); duck = np.convolve(np.abs(v), np.ones(5000) / 5000, 'same'); duck = np.clip(duck / .05, 0, 1)
    m = m / np.sqrt((m**2).mean()) * .055 * e * (1 - .58 * duck); d = int(.011 * SR); mus = np.stack([m, .75 * m + .25 * np.roll(m, d)], 1)
    y = v[:, None] * 1.0 + s * .52 * (1 - .50 * duck[:, None]) + mus; y = np.tanh(y * 1.35) / 1.35; y[-700:] *= np.linspace(1, 0, 700)[:, None]; y *= .9 / np.abs(y).max(); y.astype(np.float32).tofile(f'{G}/mezcla.f32')
    f = lambda q: np.sqrt((q[np.abs(v) > .01]**2).mean()); print('voz sobre lo demas:', round(20 * np.log10(f(v) / f((s * .52 * (1 - .50 * duck[:, None]) + mus).mean(1))), 1), 'dB')


if __name__ == '__main__':
    ex = sys.argv[3:]
    if ex == ['sonido']: sonido(); sys.exit()
    if ex: [cuadro(int(float(q) * FPS)).save(f'{G}/v_{q}.png') for q in ex]; sys.exit()
    sonido(); p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{G}/mezcla.f32', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', 'loudnorm=I=-14:TP=-2:LRA=9', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(3) as po:
        for im in po.imap(cuadro, range(round(FIN * FPS)), 4): p.stdin.write(im.tobytes())
    p.stdin.close(); sys.exit(p.wait())
