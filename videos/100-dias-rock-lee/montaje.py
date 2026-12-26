"""Une el gancho: python montaje.py DIBUJOS SALIDA.mp4 [segundos...]   15 dibujos por segundo en un video de 30.
Con segundos solo guarda esos fotogramas (v_X.png); con 'sonido' solo la mezcla."""
import sys, os, json, importlib.util
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('mont_mc', f'{AQUI}/../100-dias-minecraft/montaje.py'); B = importlib.util.module_from_spec(_s); _s.loader.exec_module(B)      # rotulos, subtitulos y sonido del video 2
G, OUT = sys.argv[1:3]; W, H, FPS, SR, ENT = B.W, B.H, 30, B.SR, f'{AQUI}/entrega'
PLANOS = dict(g1=(0, 2.6), g2=(2.6, 4.2), g3=(4.2, 6.1333), g4=(6.1333, 8.6667), g5=(8.6667, 10.2), g6=(10.2, 11.9333)); FIN = 11.9333
VOZ = dict(h1=.05, h2=6.40, h3=8.72, h4=10.36); ROJO, VERDE, AZUL, ORO = (206, 58, 48), (44, 132, 78), (52, 84, 170), (214, 150, 30)
VENT, ATERRIZA, CAE, SEIS, PLAF, OJO, TING = 2.6 + .12, 2.6 + .92, 6.1333 + 1.80 + .13, 8.6667 + .60, 8.6667 + .86 + .12, 10.2 + .24, 10.2 + .66
CORTES = ['Este niño', 'tiene un brazo', 'y una pierna', 'destrozados.', 'Y se escapó', 'del hospital', 'para hacer', 'doscientas lagartijas.', 'Se desmayó', 'en la ciento', 'noventa y nueve.', 'Este tipo', 'hizo seis.', 'Tiene cien días.']
PAL = [dict(w, start=w['start'] + VOZ[k], end=w['end'] + VOZ[k]) for k in VOZ for w in json.load(open(f'{ENT}/voz/{k}.json'))]; GR, _k = [], 0
for c in CORTES: n = len(c.split()); GR.append(PAL[_k:_k + n]); _k += n
assert _k == len(PAL) and all(' '.join(w['text'] for w in g) == c for g, c in zip(GR, CORTES)), 'los cortes no cuadran con la voz'
B.GR, B.FIN, B.ENT, B.Y_SUB = GR, FIN, ENT, 1570; B.FUERTE = {'brazo': (255, 110, 92), 'pierna': (255, 110, 92), 'destrozados.': (255, 110, 92), 'doscientas': (255, 214, 64), 'noventa': (255, 214, 64), 'nueve.': (255, 214, 64), 'seis.': (120, 206, 255), 'cien': (124, 230, 130), 'días.': (124, 230, 130)}
placa, onoma, lineas, reb, c01 = B.placa, B.onoma, B.lineas, B.reb, B.c01
FASES = [4.2 + (-1.7 + (1.7**2 + 6.2 * n)**.5) / 3.1 for n in range(1, 12)]; FASES = [q for q in FASES if q < 6.13]                     # segundo en que acaba cada lagartija del conteo


def cuenta(t): x = c01((t - 4.25) / 1.80); return max(1, int(round(1 + 196 * x**1.6)))


def cuadro(i):
    t = i / FPS; n = next(k for k, (a, b) in PLANOS.items() if round(a * FPS) <= i < round(b * FPS)); im = Image.open(f'{G}/{n}_{(i - round(PLANOS[n][0] * FPS)) // 2:03d}.png').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    im = Image.fromarray((np.asarray(im, np.float32) * B.VIN).clip(0, 255).astype(np.uint8)); d = i // 2
    tem = sum(k * np.exp(-(t - q) / s) for q, k, s in [(VENT, 16, .10), (ATERRIZA, 24, .12), (CAE, 30, .13), (PLAF, 30, .12)] + [(q, 7, .05) for q in FASES] if t >= q)
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(d * 2.9), tem * np.cos(d * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    if VENT <= t < VENT + .3: lineas(im, (W * .55, H * .36), d, 120, .5)
    if n == 'g3': lineas(im, (W * .5, H * .5), d, int(40 + 110 * c01((t - 4.6) / 1.4)), .62)
    if n == 'g1':
        a, b = PAL[3]['start'], PAL[6]['start']
        if a <= t < b: placa(im, 'BRAZO: DESTROZADO', 250, 74, ROJO, reb(t, a))
        elif t >= b: placa(im, 'PIERNA: DESTROZADA', 250, 74, ROJO, reb(t, b))
    if n == 'g2': onoma(im, '¡CRASH!', t, VENT, (.60, .20), 170, (60, 132, 214), .55, -8); onoma(im, '¡TAP!', t, ATERRIZA, (.72, .74), 120, VERDE, .45)
    if n == 'g3': placa(im, f'{cuenta(t)} / 200', 250, 118, VERDE, 1 + .16 * sum(max(0, 1 - (t - q) / .10) for q in FASES if t >= q) if t > 4.36 else reb(t, 4.2))
    if n == 'g4':
        u = 6.1333 + 1.02; k = 199 if t >= u else 198; q = 1 + .30 * max(0, 1 - (t - (u if k == 199 else 6.1333)) / .14); placa(im, f'{k} / 200', 250, 118, ROJO if t >= CAE else VERDE, q); onoma(im, 'PUM', t, CAE, (.68, .40), 150, (120, 130, 150), .5)
    if n == 'g5': k = 6 if t >= SEIS else 5; placa(im, f'{k} / 200', 250, 118, AZUL, 1 + .30 * max(0, 1 - (t - (SEIS if k == 6 else 8.6667)) / .14)); onoma(im, '¡PLAF!', t, PLAF, (.60, .42), 180, (232, 48, 44), .50)
    if n == 'g6' and t >= OJO + .1: placa(im, 'DÍA 1 DE 100', 250, 100, ORO, reb(t, OJO + .1)); onoma(im, '¡TING!', t, TING, (.76, .44), 100, (232, 160, 20), .6)
    B.subtitulo(im, t)
    if any(0 <= t - a < 1.5 / FPS for a, _ in list(PLANOS.values())[1:]): im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), .22)
    if FIN - t < .10: im = Image.blend(im, Image.new('RGB', im.size), c01(1 - (FIN - t) / .10))
    return im


def sonido():
    N = int(FIN * SR); g = np.random.default_rng(1); norm, T, agudo, bom, cuad, tono, filtro = B.norm, B.T, B.agudo, B.bom, B.cuad, B.tono, B.filtro; v = B.voces(N, VOZ); s = np.zeros((N, 2)); L = lambda k: norm(B.lee(f'{ENT}/sfx/{k}.mp3'))
    def pon(t0, x, k, pan=0.):
        a = int(t0 * SR); b = min(N, a + len(x))
        if b > a: s[a:b, 0] += k * x[:b - a] * np.cos((pan + 1) * np.pi / 4) * 1.414; s[a:b, 1] += k * x[:b - a] * np.sin((pan + 1) * np.pi / 4) * 1.414
    def soplo(d, lo, hi, p=1.): x = T(d); return norm(filtro(g.normal(size=len(x)), lo, hi)) * np.sin(np.pi * x / d)**p
    gr, ja, cu = L('grillos'), L('jadeo'), L('cuerpo'); fin = lambda x, d: x[:int(d * SR)] * np.minimum(1, np.linspace(d / .25, 0, int(d * SR)))[:len(x)]
    for a, _ in list(PLANOS.values())[1:4]: pon(a - .13, soplo(.24, 500, 6000), .12)
    for a in (PAL[3]['start'], PAL[6]['start']): pon(a, bom(.35, 110), .34); pon(a, cuad(.10, 180, 30), .14)
    pon(.55, soplo(.14, 200, 2200), .16); pon(VENT, L('ventana'), .44, .2); pon(VENT + .1, soplo(.7, 300, 2600), .20); pon(ATERRIZA, bom(.45, 120), .46); pon(ATERRIZA, soplo(.14, 200, 3000, .4), .26)
    for i, q in enumerate(FASES): pon(q, bom(.18, 130 + 8 * i), .26); pon(q, cuad(.07, 420 * 1.06**(2 * i), 30), .09)
    pon(4.3, fin(ja, 1.8), .14); pon(6.1333, cuad(.12, 700, 20), .10); pon(6.1333 + 1.02, cuad(.16, 830, 14), .12); pon(6.2, agudo(ja, .82)[:int(1.6 * SR)], .13)
    pon(CAE - .13, cu, .60); pon(CAE, bom(.6, 100), .40); pon(CAE - .05, fin(gr, 8.6667 - CAE + .05), .34)
    pon(8.70, L('quejido')[:int(.95 * SR)], .15); pon(SEIS, cuad(.14, 392, 14), .10); pon(PLAF - .13, cu, .50); pon(PLAF, bom(.6, 130), .50); [pon(PLAF + .16 + .13 * i, cuad(.18, f, 9), .055) for i, f in enumerate((311, 262))]
    pon(OJO, cuad(.09, 620, 24), .10); pon(OJO + .06, soplo(.16, 400, 4000), .16); [pon(TING + .035 * i, tono(.9, f, 5), .10) for i, f in enumerate((2093, 2637, 3136, 4186))]
    m = L('entrena'); t = np.arange(N) / SR; tr = int((OJO - .0) * SR); m = np.concatenate([m[:int((CAE - .13) * SR)], np.zeros(tr - int((CAE - .13) * SR)), m[:N - tr]])[:N]; m = np.pad(m, (0, N - len(m))); e = np.minimum(1, t / .03 + .3)
    duck = np.clip(np.convolve(np.abs(v), np.ones(5000) / 5000, 'same') / .05, 0, 1); m = m / np.sqrt((m[m != 0]**2).mean()) * .058 * e * (1 - .58 * duck); q = int(.011 * SR); mus = np.stack([m, .75 * m + .25 * np.roll(m, q)], 1)
    dem = s * .52 * (1 - .45 * duck[:, None]) + mus; y = np.tanh((v[:, None] + dem) * 1.35) / 1.35; y[-700:] *= np.linspace(1, 0, 700)[:, None]; y *= .9 / np.abs(y).max(); y.astype(np.float32).tofile(f'{G}/mezcla.f32'); r = lambda z: np.sqrt((z[np.abs(v) > .01]**2).mean()); print('voz sobre lo demas:', round(20 * np.log10(r(v) / r(dem.mean(1))), 1), 'dB')


if __name__ == '__main__':
    ex = sys.argv[3:]
    if ex == ['sonido']: sonido(); sys.exit()
    if ex: [cuadro(round(float(q) * FPS)).save(f'{G}/v_{q}.png') for q in ex]; sys.exit()
    import subprocess; from multiprocessing import Pool; sonido()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{G}/mezcla.f32', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', 'loudnorm=I=-14:TP=-2:LRA=9', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(3) as po:
        for im in po.imap(cuadro, range(round(FIN * FPS)), 4): p.stdin.write(im.tobytes())
    p.stdin.close(); sys.exit(p.wait())
