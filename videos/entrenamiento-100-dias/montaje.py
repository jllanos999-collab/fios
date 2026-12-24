"""Une los dibujos con voz, subtitulos, efectos y sonido: python montaje.py CARPETA_DIBUJOS VOZ.mp3 ALINEACION.json SALIDA.mp4"""
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
G, VOZ, AL, OUT = sys.argv[1:5]; W, H, F2, SR = 1080, 1920, 30, 44100
PLANOS = dict(g1=(0, 3.13), g2=(3.13, 4.87), g3=(4.87, 7.27), g4=(7.27, 10.34)); GOLPE, ZOOM, TIESO, PUM, FIN = 4.0, 6.17, 8.29, 9.36, 10.34
FT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'blender', 'font-bold.otf'); ft = lambda s: ImageFont.truetype(FT, s)

# ---------- subtitulos: grupos cortos, la palabra que suena en amarillo ----------
P = [w for w in json.load(open(AL))['words'] if w['text'].strip()]; CORTES = ['Jonathan Joestar', 'entrenó atado', 'a pesas', 'bajo el agua,', 'hasta partir', 'una roca.', 'Este tipo', 'va a intentarlo', 'cien días.', 'Y la primera', 'semana...', 'casi se muere.']; GR, k = [], 0
for c in CORTES: n = len(c.split()); GR.append(P[k:k + n]); k += n
assert k == len(P) and all(' '.join(w['text'] for w in g) == c for g, c in zip(GR, CORTES)), 'los cortes no cuadran con la voz'
FUERTE = {'pesas': (120, 226, 255), 'roca.': (255, 120, 70), 'cien': (255, 214, 64), 'días.': (255, 214, 64), 'muere.': (255, 84, 74)}


def subtitulo(im, t):
    for i, g in enumerate(GR):
        a = g[0]['start'] - .04; b = GR[i + 1][0]['start'] - .04 if i + 1 < len(GR) else FIN
        if not a <= t < min(b, g[-1]['end'] + .45): continue
        s = 104; tx = [w['text'].upper().strip(',') for w in g]; f = ft(s)
        while f.getlength(' '.join(tx)) > W * .84: s -= 4; f = ft(s)
        k = 1 + .16 * max(0, 1 - (t - a) / .12); f = ft(int(s * k)); x = W / 2 - f.getlength(' '.join(tx)) / 2; y = 560 if i == len(GR) - 1 else 1400; d = ImageDraw.Draw(im)
        for w, q in zip(g, tx): act = w['start'] - .03 <= t; d.text((x, y), q, font=f, anchor='lm', fill=FUERTE.get(w['text'], (255, 226, 92)) if act and (w['text'] in FUERTE or t < w['end'] + .06) else (255, 255, 255), stroke_width=int(s * .11), stroke_fill=(18, 12, 26)); x += f.getlength(q + ' ')


def etiqueta(im, tx, k, y=250, c=(214, 48, 52)):
    f = ft(70); w = f.getlength(tx) + 76; o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o); x = W / 2 - w / 2; d.rounded_rectangle([x + 8, y - 48, x + w + 8, y + 72], 26, fill=(18, 12, 26, 255)); d.rounded_rectangle([x, y - 60, x + w, y + 60], 26, fill=(*c, 255), outline=(18, 12, 26, 255), width=7); d.text((W / 2, y), tx, font=f, anchor='mm', fill=(255, 250, 236, 255))
    im.paste(o.convert('RGB'), (0, int(-420 * (1 - k))), o.getchannel('A'))


def lineas(im, c, seed, a=210, r0=.55):
    """Lineas de velocidad hacia un punto."""
    g = np.random.default_rng(seed); o = Image.new('L', im.size); d = ImageDraw.Draw(o)
    for q in g.uniform(0, 2 * np.pi, 70): r = g.uniform(r0, r0 + .3) * W; w = g.uniform(.006, .022); e = 2400; d.polygon([(c[0] + r * np.cos(q), c[1] + r * np.sin(q)), (c[0] + e * np.cos(q - w), c[1] + e * np.sin(q - w)), (c[0] + e * np.cos(q + w), c[1] + e * np.sin(q + w))], fill=a)
    im.paste((255, 255, 255), (0, 0), o)


def cuadro(i):
    t = i / F2
    for n, (a, b) in PLANOS.items():
        f0, f1 = round(a * 15), round(b * 15)
        if f0 <= i // 2 < f1: im = Image.open(f'{G}/{n}_{i // 2 - f0:03d}.png').convert('RGB'); break
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    tem = sum(k * np.exp(-(t - q) / d) for q, k, d in ((GOLPE, 46, .16), (PUM, 34, .12), (TIESO, 12, .10)) if t >= q)
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(i * 2.9), tem * np.cos(i * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    e = i - round(GOLPE * F2)                                # dos fotogramas de impacto, como en el anime
    if e in (0, 1): m = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2))) > 118; m = m if e else ~m; im = Image.fromarray(np.where(m[..., None], [255, 244, 214], [40, 8, 34]).astype(np.uint8))
    if -7 <= e < 0: lineas(im, (W * .42, H * .47), i // 2, 170)
    if 2 <= e < 7: im = Image.blend(im, Image.new('RGB', im.size, (255, 246, 210)), .55 * (1 - (e - 2) / 5))
    if ZOOM - .05 < t < ZOOM + .45: lineas(im, (W * .5, H * .45), i // 2, 150, .62)
    if 5.0 <= t < PLANOS['g3'][1]: k = min(1, (t - 5.0) / .16); k = 1 - (1 - k)**3; n = 1 if t < 6.05 else int(1 + 99 * min(1, (t - 6.05) / .55)**1.6); etiqueta(im, f'DÍA {n}', k)
    if t >= PLANOS['g4'][0] + .05: k = 1 - (1 - min(1, (t - 7.32) / .16))**3; etiqueta(im, 'SEMANA 1', k, c=(34, 122, 132))
    n = FIN - t
    if n < .20: im = Image.blend(im, Image.new('RGB', im.size), min(1, 1 - n / .20))
    subtitulo(im, t); return im


# ---------- sonido: todo sintetizado ----------
def sonido():
    N = int(FIN * SR); p = f'{G}/voz.wav'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', VOZ, '-ac', '1', '-ar', str(SR), '-f', 'f32le', p], check=True); v = np.fromfile(p, np.float32); voz = np.zeros(N); m = min(N, len(v)); voz[:m] = v[:m]; voz *= .80 / np.abs(voz).max(); g = np.random.default_rng(1); s = np.zeros(N); T = lambda d: np.arange(int(d * SR)) / SR
    def pon(t0, x, k): a = int(t0 * SR); b = min(N, a + len(x)); s[a:b] += k * x[:b - a]
    def filtro(x, lo, hi): q = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); q *= (1 / (1 + (f / hi)**4)) * (1 - 1 / (1 + (f / max(lo, 1))**4)); y = np.fft.irfft(q, len(x)); return y / (np.abs(y).max() + 1e-9)
    bom = lambda d, f0: np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-T(d) * 5) + 34) / SR) * np.exp(-T(d) * 4.5)
    t = T(3.13); pon(0, filtro(g.normal(size=len(t)), 40, 260) * np.minimum(1, (3.13 - t) * 8), .16)                                  # agua
    for q in g.uniform(.1, 3.0, 22): x = T(.09); f = g.uniform(380, 900); pon(q, np.sin(2 * np.pi * (f * x + f * 5 * x * x)) * np.sin(np.pi * x / .09), .045)   # burbujas
    pon(0, bom(1.2, 90), .40); x = T(.80); pon(3.2, filtro(g.normal(size=len(x)), 300, 3500) * (x / .80)**3, .30)                      # subida
    pon(GOLPE, bom(1.4, 150), .75); x = T(.9); pon(GOLPE, filtro(g.normal(size=len(x)), 200, 6000) * np.exp(-x * 9), .50)
    for q in GOLPE + g.exponential(.22, 26): x = T(.05); pon(q, filtro(g.normal(size=len(x)), 500, 4000) * np.exp(-x * 90), .13)        # cascotes
    x = T(.22); pon(4.87, np.sign(np.sin(2 * np.pi * np.cumsum(500 + 900 * np.sin(x * 26)) / SR)) * filtro(g.normal(size=len(x)), 400, 5000) * (1 - x / .22), .16)          # disco rayado
    for i in range(12): x = T(.025); pon(6.05 + .55 * (i / 12)**.62, np.sin(2 * np.pi * 1500 * x) * np.exp(-x * 160), .12)                # contador
    x = T(.18); pon(ZOOM - .1, filtro(g.normal(size=len(x)), 400, 5000) * np.sin(np.pi * x / .18), .22); pon(6.35, bom(.8, 110), .45)
    for q, d in ((7.38, .20), (7.68, .17), (7.92, .15), (8.12, .12)): x = T(d); pon(q, filtro(g.normal(size=len(x)), 700, 3600) * np.sin(np.pi * x / d), .13)       # respira
    x = T(.5); pon(TIESO, np.sin(2 * np.pi * 1180 * x) * np.exp(-x * 7), .10); x = T(.5); pon(8.86, np.sin(2 * np.pi * np.cumsum(900 - 1100 * x) / SR) * np.minimum(1, (.5 - x) * 20), .06)
    pon(PUM, bom(.7, 120), .80); x = T(.12); pon(PUM, filtro(g.normal(size=len(x)), 150, 2500) * np.exp(-x * 40), .40); pon(PUM + .72, filtro(g.normal(size=len(x)), 300, 2500) * np.exp(-x * 60), .30)
    k = np.convolve(np.abs(voz), np.ones(4000) / 4000, 'same'); s *= 1 - .45 * np.clip(k / .08, 0, 1); y = np.tanh(voz * 1.15 + s * .85); y *= .89 / np.abs(y).max(); y[-1500:] *= np.linspace(1, 0, 1500); y.astype(np.float32).tofile(f'{G}/mezcla.f32')


if __name__ == '__main__':
    if len(sys.argv) > 5:                                   # solo fotogramas sueltos, para revisar
        for i in sys.argv[5:]: cuadro(int(i)).save(f'{G}/c_{int(i):03d}.png')
        sys.exit()
    sonido(); p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(F2), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', f'{G}/mezcla.f32', '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    for i in range(int(FIN * F2)): p.stdin.write(cuadro(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
