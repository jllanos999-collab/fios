"""Une el gancho: python union.py DIBUJOS SALIDA.mp4 [segundos...]   15 dibujos por segundo en un video de 30. Con segundos solo guarda esos fotogramas; con 'sonido' solo la mezcla."""
import sys, os, json, importlib.util
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('mont_mc', f'{AQUI}/../100-dias-minecraft/montaje.py'); B = importlib.util.module_from_spec(_s); _s.loader.exec_module(B)      # rotulos, subtitulos y sonido del video 2
G, OUT = sys.argv[1:3]; W, H, FPS, SR, ENT = B.W, B.H, 30, B.SR, f'{AQUI}/entrega'
PLANOS = dict(a1=(0, 1.6), a2=(1.6, 2.8667), a3=(2.8667, 4.1333), a4=(4.1333, 5.3333), a5=(5.3333, 6.9333), a6=(6.9333, 8.9333), a7=(8.9333, 14.2)); FIN = 14.2
VOZ = dict(h1=.05, h2=5.38, h3=9.0); ROJO, VERDE, AZUL, ORO, MORA = (206, 58, 48), (44, 132, 78), (52, 84, 170), (214, 150, 30), (88, 64, 168)
APAGA, POP, CAE, DEDO, TIRA = 2.05, 4.1333 + .52, 4.1333 + .88, 6.9333 + .62, 12.97; PAPAS = TIRA + .36
CORTES = ['Este tipo', 'está frente al ser', 'que apaga', 'las estrellas.', 'Sin armadura.', 'Y en chanclas.', 'Solo tiene', 'que aguantar', 'hasta que lleguen', 'los otros caballeros.', 'Pero hace', 'tres años,', 'lo más pesado', 'que levantaba', 'era el control', 'de la tele.']
PAL = [dict(w, start=w['start'] + VOZ[k], end=w['end'] + VOZ[k]) for k in VOZ for w in json.load(open(f'{ENT}/voz/{k}.json'))]; GR, _k = [], 0
for c in CORTES: n = len(c.split()); GR.append(PAL[_k:_k + n]); _k += n
assert _k == len(PAL) and all(' '.join(w['text'] for w in g) == c for g, c in zip(GR, CORTES)), 'los cortes no cuadran con la voz'
OR_, RJ, CE = (255, 214, 64), (255, 110, 92), (120, 206, 255); B.GR, B.FIN, B.ENT, B.Y_SUB = GR, FIN, ENT, 1500; B.FUERTE = {'apaga': RJ, 'estrellas.': OR_, 'armadura.': RJ, 'chanclas.': OR_, 'aguantar': RJ, 'caballeros.': CE, 'tres': OR_, 'años,': OR_, 'control': OR_, 'tele.': OR_}
placa, onoma, lineas, reb, c01 = B.placa, B.onoma, B.lineas, B.reb, B.c01


def cuadro(i):
    t = i / FPS; n = next(k for k, (a, b) in PLANOS.items() if round(a * FPS) <= i < round(b * FPS)); im = Image.open(f'{G}/{n}_{(i - round(PLANOS[n][0] * FPS)) // 2:03d}.png').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    im = Image.fromarray((np.asarray(im, np.float32) * B.VIN).clip(0, 255).astype(np.uint8)); d = i // 2
    tem = sum(k * np.exp(-(t - q) / s) for q, k, s in ((APAGA, 26, .13), (CAE, 8, .06), (DEDO, 30, .16), (PAPAS, 10, .08)) if t >= q)
    if n == 'a5': tem += 5 * c01((t - 5.5) / .5)
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(d * 2.9), tem * np.cos(d * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    if APAGA <= t: im = Image.blend(im, Image.new('RGB', im.size, (8, 4, 30)), .45 * max(0, 1 - (t - APAGA) / .30)) if n == 'a2' else im
    if DEDO <= t < DEDO + .35: lineas(im, (W * .52, H * .40), d, int(150 * (1 - (t - DEDO) / .35)), .58, (255, 236, 190))
    if n == 'a2' and t >= APAGA + .06: placa(im, '−1 ESTRELLA', 250, 96, MORA, reb(t, APAGA + .06))
    if n == 'a3' and t >= PAL[11]['start'] - .02: placa(im, 'ARMADURA: NO', 1690, 92, ROJO, reb(t, PAL[11]['start'] - .02))
    if n == 'a4':
        if t < POP: placa(im, 'CHANCLAS: 2', 250, 92, VERDE, reb(t, 4.15))
        else: placa(im, 'CHANCLAS: 1', 250, 92, ROJO, 1 + .30 * max(0, 1 - (t - POP) / .14))
        onoma(im, '¡PLOC!', t, CAE, (.36, .60), 130, (52, 84, 170), .5)
    if n in ('a5', 'a6'): s = int(t - 5.42); placa(im, f'AGUANTA 00:0{max(0, s)}', 250, 92, AZUL, reb(t, 5.40) * (1 + .16 * max(0, 1 - ((t - 5.42) % 1) / .12) * (s > 0)))
    if n == 'a7':
        if t < 10.9: placa(im, 'TRES AÑOS ANTES', 770, 84, ORO, reb(t, 9.02))
        elif t < TIRA: placa(im, 'PESO: 120 GRAMOS', 250, 84, ROJO, reb(t, 10.95))
        onoma(im, '¡CRUNCH!', t, PAPAS, (.60, .52), 140, (226, 140, 30), .55)
    B.subtitulo(im, t)
    if any(0 <= t - a < 1.5 / FPS for a, _ in list(PLANOS.values())[1:]): im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), .20)
    if FIN - t < .10: im = Image.blend(im, Image.new('RGB', im.size), c01(1 - (FIN - t) / .10))
    return im


def sonido():
    N = int(FIN * SR); g = np.random.default_rng(1); norm, T, bom, cuad, tono, filtro = B.norm, B.T, B.bom, B.cuad, B.tono, B.filtro; v = B.voces(N, VOZ); s = np.zeros((N, 2)); L = lambda k: norm(B.lee(f'{ENT}/sfx/{k}.mp3'))
    def pon(t0, x, k, pan=0.):
        a = int(t0 * SR); b = min(N, a + len(x))
        if b > a: s[a:b, 0] += k * x[:b - a] * np.cos((pan + 1) * np.pi / 4) * 1.414; s[a:b, 1] += k * x[:b - a] * np.sin((pan + 1) * np.pi / 4) * 1.414
    def soplo(d, lo, hi, p=1.): x = T(d); return norm(filtro(g.normal(size=len(x)), lo, hi)) * np.sin(np.pi * x / d)**p
    fin = lambda x, d: x[:int(d * SR)] * np.minimum(1, np.linspace(d / .25, 0, int(d * SR)))[:len(x)]
    for a, _ in list(PLANOS.values())[1:]: pon(a - .13, soplo(.24, 500, 6000), .10)
    pon(0, bom(.7, 60), .40); pon(0, fin(L('coloso'), 1.6), .22); ap = L('apaga'); pon(APAGA - .08, fin(ap, 1.2), .34); pon(APAGA, bom(.7, 70), .52); [pon(APAGA + .10 + .085 * i, tono(.25, 1568 * .84**i, 12), .07) for i in range(5)]
    pon(3.30, cuad(.10, 210, 26), .10); pon(4.15, cuad(.08, 520, 26), .08); pon(POP - .03, fin(L('chancla'), .5), .50); pon(CAE, soplo(.12, 200, 2600, .4), .24); pon(CAE, bom(.16, 150), .24); [pon(CAE + .10 + .12 * i, cuad(.16, f, 9), .045) for i, f in enumerate((311, 262))]
    pon(5.36, fin(L('piedra'), 2.1), .42); [pon(5.42 + i, cuad(.05, 1180, 40), .10) for i in (1, 2, 3)]; pon(DEDO - .5, soplo(.6, 80, 700, 2), .34); pon(DEDO, fin(L('golpe'), 1.35), .46); pon(DEDO, bom(.9, 52), .60)
    pon(8.93, cuad(.14, 392, 14), .06); pon(10.95, cuad(.09, 620, 24), .08); pon(10.95, fin(L('esfuerzo'), 1.95), .17); pon(TIRA, soplo(.30, 400, 3600), .16); pon(PAPAS - .02, L('papas'), .50)
    t = np.arange(N) / SR; c = int(8.9 * SR); a, b = L('epica'), L('sala'); m = np.zeros(N); r = lambda x: x / np.sqrt((x**2).mean()); m[:c] = r(a[:c]) * np.linspace(.75, 1.1, c); m[c:] = r(b)[:N - c] if len(b) >= N - c else np.resize(r(b), N - c); m[c:] *= .85
    duck = np.clip(np.convolve(np.abs(v), np.ones(5000) / 5000, 'same') / .05, 0, 1); m = m * .060 * np.minimum(1, t / .03 + .3) * (1 - .55 * duck); q = int(.011 * SR); mus = np.stack([m, .75 * m + .25 * np.roll(m, q)], 1)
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
