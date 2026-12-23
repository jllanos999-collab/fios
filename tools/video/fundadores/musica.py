"""Música y efectos del video de fundadores, hechos aquí mismo con numpy: no tienen derechos de nadie.

100 pulsos por minuto, en do mayor: dembow con güira y tambora, guitarra de requinto, marimba, bajo y olas.
Los cortes del video caen en el pulso (plan.mjs) y los efectos salen de la lista `fx` de cada escena.
montar.py lo usa solo:  FIOS_VIDEO=fundadores python3 tutorial/montar.py audio
"""
import numpy as np

SR = 44100; BT = 0.6; S16 = BT / 4  # pulso y semicorchea en segundos
rng = np.random.default_rng(809)
midi = lambda n: 440.0 * 2 ** ((n - 69) / 12)
seg = lambda d: np.arange(int(d * SR)) / SR

# ------------------------------------------------------------------ herramientas
class Pista:
    """Mezcla estéreo: pon(sonido, segundo, volumen, lado de 0 a 1)."""
    def __init__(s, n): s.L = np.zeros(n); s.R = np.zeros(n); s.n = n
    def pon(s, x, t, g=1.0, lado=0.5):
        i = int(round(t * SR))
        if i < 0: x = x[-i:]; i = 0
        x = x[: max(0, s.n - i)]
        if len(x): s.L[i:i + len(x)] += x * g * np.cos(lado * np.pi / 2) * 1.414; s.R[i:i + len(x)] += x * g * np.sin(lado * np.pi / 2) * 1.414

def banda(x, lo, hi):
    """Filtro por FFT: deja pasar de lo a hi (Hz) con bordes suaves."""
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    return np.fft.irfft(F / (1 + (lo / f) ** 6) ** 0.5 / (1 + (f / hi) ** 6) ** 0.5, len(x))

def ruido(d, lo, hi):
    x = banda(rng.standard_normal(int(d * SR) + 64), lo, hi)[: int(d * SR)]
    return x / (np.sqrt((x ** 2).mean()) + 1e-9)

def soplo(d, centro, ancho=0.55, bandas=18):
    """Ruido cuyo tono se mueve: centro = función (u de 0 a 1) -> Hz."""
    t = seg(d); u = t / d; c = np.log(centro(u)); y = np.zeros(len(t))
    for fc in np.geomspace(90, 13000, bandas): y += ruido(d, fc / 1.17, fc * 1.17)[: len(t)] * np.exp(-((c - np.log(fc)) / ancho) ** 2)
    return y / (np.abs(y).max() + 1e-9)

def tono(f, d, cae, arm=((1, 1.0),), ataque=0.003):
    t = seg(d); return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (1 + 0.6 * (k - 1)) / cae) for k, a in arm) * np.minimum(1, t / ataque)

def golpe_grave(f0, f1, d, cae, baja=0.03):
    t = seg(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / baja)) / SR) * np.exp(-t / cae) * np.minimum(1, t / 0.001)

def sala(P, dur=1.3, cae=0.34, g=0.3):
    """Eco de sala por convolución."""
    n = int(dur * SR); t = np.arange(n) / SR
    for lado in 'LR':
        ir = banda(rng.standard_normal(n), 250, 7000) * np.exp(-t / cae); ir /= np.sqrt((ir ** 2).sum()); x = getattr(P, lado); m = 1 << int(np.ceil(np.log2(len(x) + n)))
        setattr(P, lado, x + g * np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[: len(x)])

# ------------------------------------------------------------------ instrumentos
def cuerda(n, d=0.8, t60=0.85, br=0.62):
    """Guitarra de cuerda pulsada (Karplus-Strong por periodos), afinada al final."""
    f = midi(n); P = SR / f; p = int(round(P)); x = rng.uniform(-1, 1, p); x = br * x + (1 - br) * np.roll(x, 1); k = max(1, int(p * 0.17)); x = x - np.roll(x, k); x -= x.mean()
    rho = 10 ** (-3 / (t60 * f)); out = [x]; ant = 0.0
    for _ in range(int(d * SR / p) + 2): y = rho * 0.5 * (x + np.concatenate([[ant], x[:-1]])); ant = x[-1]; out.append(y); x = y
    z = np.concatenate(out); m = int(d * SR); z = np.interp(np.arange(m) * (p + 0.5) / P, np.arange(len(z)), z); z *= np.minimum(1, np.linspace(1, 0, m) * 12); return z / (np.abs(z).max() + 1e-9)

marimba = lambda n, d=0.7: tono(midi(n), d, 0.2, ((1, 1.0), (3.98, 0.2), (9.2, 0.05)))
campana = lambda n, d=1.6: tono(midi(n), d, 0.42, ((1, 1.0), (2.76, 0.3), (5.4, 0.12)))
BOMBO = golpe_grave(150, 47, 0.42, 0.13) + 0.16 * np.pad(ruido(0.012, 1500, 7000) * np.linspace(1, 0, int(0.012 * SR)), (0, int(0.42 * SR) - int(0.012 * SR)))
def caja():
    t = seg(0.2); return 0.55 * ruido(0.2, 1300, 8500) * np.exp(-t / 0.045) * 0.5 + golpe_grave(330, 185, 0.2, 0.05) * 0.8
def guira(fuerte):
    t = seg(0.12); return ruido(0.12, 4200, 12000) * (np.exp(-t / (0.012 + 0.03 * fuerte)) * np.minimum(1, t / 0.004)) * (0.65 + 0.35 * np.sin(2 * np.pi * 190 * t)) * 0.4
tambora = lambda f=96, c=0.11: golpe_grave(f * 1.5, f, 0.35, c, 0.02) + 0.1 * np.pad(ruido(0.02, 700, 3500) * np.linspace(1, 0, int(0.02 * SR)), (0, int(0.35 * SR) - int(0.02 * SR)))
def bajo(n, d=0.3):
    t = seg(d); f = midi(n); y = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.32 * np.sin(6 * np.pi * f * t) + 0.2 * np.sin(8 * np.pi * f * t); return np.tanh(1.5 * y) * np.minimum(1, t / 0.006) * np.minimum(1, (d - t) / 0.05) * np.exp(-t / 0.5)
def sierra(notas, d, cae, brillo=9):
    t = seg(d); y = np.zeros(len(t))
    for n in notas:
        for det in (0.9965, 1.0035):
            for h in range(1, brillo): y += np.sin(2 * np.pi * midi(n) * det * h * t + n * h) / h ** 1.6
    return y / len(notas) * np.exp(-t / cae) * np.minimum(1, t / 0.008) * np.minimum(1, (d - t) / 0.03)

# acordes (colchón), bajo y dibujo de la guitarra: (semicorchea, nota)
ACORDE = {'C': (48, 55, 60, 64), 'G': (47, 55, 59, 62), 'A': (45, 52, 60, 64), 'F': (45, 53, 57, 60)}
BAJO = {'C': (36, 43), 'G': (31, 38), 'A': (33, 40), 'F': (29, 36)}
RIFF = {'C': ((0, 76), (3, 79), (6, 84), (8, 83), (10, 79), (12, 76), (14, 79)), 'G': ((0, 74), (3, 79), (6, 83), (8, 81), (10, 79), (12, 74), (14, 79)),
        'A': ((0, 72), (3, 76), (6, 81), (8, 79), (10, 76), (12, 72), (14, 76)), 'F': ((0, 69), (3, 72), (6, 77), (8, 76), (10, 72), (12, 74), (14, 74))}
# compás: (inicio, acorde, energía). La energía decide qué instrumentos entran: 0 a 3, 's' = suave (solo guitarra, para las partes sinceras) o 'p' = casi en silencio (solo el colchón, para la frase clave).
COMPASES = [(3.0, 'C', 3), (5.4, 'G', 3),
            (6.6, 'A', 's'), (9.0, 'F', 's'), (11.4, 'A', 's'), (13.2, 'G', 's'),  # quién hace Fi.OS
            (15.0, 'C', 3), (17.4, 'F', 3), (19.8, 'G', 3), (21.0, 'C', 2), (23.4, 'G', 2), (25.8, 'A', 2), (28.2, 'F', 2), (30.6, 'C', 2), (33.0, 'G', 3), (35.4, 'A', 2), (39.0, 'C', 3), (41.4, 'F', 3),
            (43.8, 'A', 's'), (46.2, 'F', 'p'), (48.6, 'C', 's'),  # cuándo se cumple
            (51.0, 'A', 0), (53.4, 'F', 1), (55.8, 'C', 1), (58.2, 'G', 1), (60.6, 'C', 2), (63.0, 'G', 2), (65.4, 'A', 3), (67.8, 'F', 3), (69.6, 'C', 3)]
CORTE = {35.4: 37.8, 69.6: 72.0}  # compases que terminan antes de que empiece el siguiente
CALLA = [(37.8, 39.0), (51.0, 52.2), (64.2, 64.8), (69.0, 69.6), (72.0, 76)]  # aquí la batería y el bajo se callan (tensión antes de un golpe)
FIN = 72.0  # último golpe

def suave(cue, col, t0, t1, ac, guitarra=True):
    """Compás tranquilo: guitarra punteada con las cuerdas al aire y un colchón muy bajo. Sin batería, para que se oiga la voz."""
    lo, a, b, c = ACORDE[ac]; d = t1 - t0 + 0.5; t = seg(d); y = sierra(ACORDE[ac], d, 9, 5) * np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.5); col.pon(y, t0, 0.05, 0.36); col.pon(np.roll(y, 380), t0, 0.05, 0.64)
    for k, n in enumerate((lo, b, c, a + 12, b + 12, c, a + 12, c) if guitarra else (lo,)):
        if t0 + k * BT / 2 < t1 - 0.05: cue.pon(cuerda(n, 1.7, 1.9, 0.54), t0 + k * BT / 2 + (0.012 if k % 2 else 0), 0.25 if k % 4 == 0 else 0.17, 0.42 if k % 2 else 0.58)

def music(N):
    T = N / SR; bat = Pista(N); cue = Pista(N); col = Pista(N); gra = Pista(N); calla = lambda t: any(a - 0.01 <= t < b - 0.01 for a, b in CALLA)
    # entrada: marimba sobre las olas y güira que crece hasta el primer golpe
    for k, n in enumerate((65, 69, 72, 77, 72, 69, 72, 77, 67, 71, 74, 79, 74, 79, 83, 86)): cue.pon(marimba(n + 12), 0.3 + k * S16 * 1.12, 0.036 + 0.002 * k if k < 11 else 0.07 + 0.02 * (k - 11), 0.35 + 0.3 * (k % 2))
    for k in range(12): bat.pon(guira(k % 2), 1.2 + k * S16, 0.05 + 0.02 * k, 0.4)
    for j, (t0, ac, en) in enumerate(COMPASES):
        t1 = CORTE.get(t0) or COMPASES[j + 1][0]
        if en in ('s', 'p'): suave(cue, col, t0, t1, ac, en == 's'); continue
        pasos = int(round((t1 - t0) / S16)); d = t1 - t0 + 0.25; t = seg(d)
        # colchón que "respira" con el bombo
        y = sierra(ACORDE[ac], d, 9, 6) * np.minimum(1, t / 0.12) * np.minimum(1, (d - t) / 0.25); 
        if en > 0: y *= 1 - 0.55 * np.exp(-(t % BT) / 0.11)
        col.pon(y, t0, 0.055 + 0.012 * en, 0.36); col.pon(np.roll(y, 380), t0, 0.055 + 0.012 * en, 0.64)
        for s in range(pasos):
            tt = t0 + s * S16; b = s % 16
            if not calla(tt):
                if en >= 2:
                    if b % 4 == 0: gra.pon(BOMBO, tt, 0.50)
                    if b in (3, 6, 11, 14): bat.pon(caja(), tt, 0.24 if en == 3 else 0.17, 0.52)
                    bat.pon(guira(b % 4 == 2 or b % 4 == 0), tt, (0.17, 0.07, 0.14, 0.09)[b % 4] * (1 if en == 3 else 0.75), 0.33)
                    if en == 3 and b in (7, 10, 12, 15): bat.pon(tambora(128 if b in (7, 15) else 96), tt, 0.26, 0.68)
                    if b in (0, 3, 6, 8, 11, 14): gra.pon(bajo(BAJO[ac][1 if b in (6, 14) else 0] + (12 if b == 14 and en == 3 else 0)), tt, 0.30)
                elif en == 1:
                    if b in (0, 8): gra.pon(BOMBO, tt, 0.30)
                    if b % 4 == 2: bat.pon(guira(0), tt, 0.09, 0.33)
                    if b == 0: gra.pon(bajo(BAJO[ac][0], 0.9), tt, 0.22)
                    if b == 8: gra.pon(bajo(BAJO[ac][1], 0.7), tt, 0.16)
                elif b % 4 == 0: bat.pon(guira(0), tt, 0.10, 0.5)
            if en <= 2 and not (en == 0) and b % 2 == 0 and not calla(tt):  # marimba: arpegio discreto debajo de la voz
                n = ACORDE[ac][(0, 2, 1, 3, 2, 3, 1, 2)[(b // 2) % 8]] + 12; cue.pon(marimba(n), tt, 0.085 if en == 2 else 0.07, 0.66 if b % 4 else 0.4)
        if en == 3:  # requinto: el dibujo de la canción, con una segunda voz por debajo
            for b, n in RIFF[ac]:
                tt = t0 + b * S16
                if b < pasos and not calla(tt): z = cuerda(n); cue.pon(z, tt, 0.20, 0.42); cue.pon(cuerda(n - (4 if n % 12 in (4, 11, 9) else 3 if n % 12 != 0 else 5), 0.6), tt, 0.085, 0.72)
    # golpes de metales en los grandes momentos
    for t0, ac, reps in ((3.0, 'C', (0, 3, 6)), (15.0, 'C', (0, 3, 6)), (39.0, 'C', (0, 3, 6, 16, 19, 22)), (64.8, 'G', (0,)), (69.6, 'C', (0, 3, 6)), (FIN, 'C', (0,))):
        for b in reps: cue.pon(sierra([n + 12 for n in ACORDE[ac]] + [ACORDE[ac][0]], 0.5 if t0 != FIN else 1.1, 0.13 if t0 != FIN else 0.4, 12), t0 + b * S16, 0.15, 0.5)
    gra.pon(BOMBO, FIN, 0.55); gra.pon(bajo(36, 1.0), FIN, 0.34)
    for k, n in enumerate((72, 76, 79, 84, 88, 91)): cue.pon(marimba(n, 1.0), FIN + k * 0.05, 0.13, 0.3 + 0.08 * k)
    # la parte sincera: notas sueltas de marimba en las pausas de la voz; al terminar "cambiar eso" todo crece hasta el golpe de "Busco"
    for tt, n, g in ((9.45, 84, 0.10), (9.75, 88, 0.09), (14.1, 83, 0.10), (14.25, 86, 0.11), (14.4, 88, 0.12), (14.55, 91, 0.13), (14.7, 95, 0.14), (14.85, 98, 0.15), (48.95, 81, 0.07), (50.4, 88, 0.09), (50.7, 91, 0.09)): cue.pon(marimba(n, 0.9), tt, g, 0.5)
    for k in range(6): bat.pon(guira(k % 2 == 0), 14.1 + k * S16, 0.08 + 0.025 * k, 0.33)
    for k in (0, 4): gra.pon(BOMBO, 14.1 + k * S16, 0.28 + 0.03 * k)
    # redobles de caja que llevan a cada golpe
    for a, b in ((14.4, 15.0), (20.4, 21.0), (60.0, 60.6), (69.0, 69.6)):
        for k in range(int(round((b - a) / (S16 / 1)))): bat.pon(caja(), a + k * S16, 0.07 + 0.10 * k / 4, 0.5)
    sala(cue, g=0.34); sala(bat, 0.7, 0.16, 0.16)
    # el teléfono casi no reproduce graves: mandan la guitarra, la marimba y la güira, no el bombo
    L = 0.50 * gra.L + 1.45 * bat.L + 2.7 * cue.L + 1.8 * col.L; R = 0.50 * gra.R + 1.45 * bat.R + 2.7 * cue.R + 1.8 * col.R
    fin = np.ones(N); k = int(0.5 * SR); fin[-k:] = np.linspace(1, 0, k) ** 1.4; E = (L ** 2 + R ** 2) / 2; m = np.sqrt(np.concatenate([E[int(3 * SR):int(6.6 * SR)], E[int(15 * SR):int(20.4 * SR)]]).mean())
    return L / m * fin, R / m * fin  # volumen de referencia: 1 = la parte fuerte

# ------------------------------------------------------------------ efectos (cada uno devuelve [(sonido, retraso, volumen, lado)])
def f_mar(o):
    d = 3.4; t = seg(d); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.2; return [(ruido(d, 180, 1500) * e, 0, 0.055, 0.35), (ruido(d, 900, 5200) * e ** 2, 0, 0.032, 0.65)]
def f_ola(o):
    d = 1.5; t = seg(d); s = soplo(d, lambda u: 240 * (14 ** np.sin(np.pi * np.clip(u, 0, 1)))); e = np.sin(np.pi * t / d) ** 1.3; return [(s * e, 0, 0.25, 0.4), (np.roll(s, 700) * e, 0, 0.25, 0.6), (ruido(d, 40, 160) * e, 0, 0.05, 0.5)]
def f_golpe(o): return [(golpe_grave(170, 52, 0.4, 0.1), 0, 0.32, 0.5), (ruido(0.07, 300, 3500) * np.exp(-seg(0.07) / 0.014), 0, 0.035, 0.5)]
def f_impacto(o):
    d = 1.6; t = seg(d); return [(golpe_grave(110, 36, 1.2, 0.34, 0.06), 0, 0.50, 0.5), (ruido(d, 3500, 14000) * np.exp(-t / 0.36), 0, 0.035, 0.4), (ruido(d, 2500, 11000) * np.exp(-t / 0.3), 0.012, 0.035, 0.6), (ruido(0.12, 200, 2500) * np.exp(-seg(0.12) / 0.03), 0, 0.06, 0.5)]
def f_monedas(o):
    r = []
    for k in range(13): f = rng.uniform(2700, 3900); t = seg(0.35); r.append((sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / c) for m, a, c in ((1, 1, 0.09), (1.51, 0.7, 0.07), (2.32, 0.5, 0.05), (2.9, 0.3, 0.03))) * np.minimum(1, t / 0.001), 0.02 + 1.3 * (k / 13) ** 1.3, 0.030 * rng.uniform(0.6, 1), rng.uniform(0.2, 0.8)))
    return r
def f_pop(o): t = seg(0.12); return [(np.sin(2 * np.pi * np.cumsum(320 + 900 * np.exp(-t / 0.02) * 0 + 700 * np.minimum(1, t / 0.05)) / SR) * np.exp(-t / 0.028) * np.minimum(1, t / 0.002), 0, 0.17, 0.5)]
def f_aire(o):
    d = 0.5; t = seg(d); s = soplo(d, lambda u: 500 * 7 ** np.sin(np.pi * np.clip(u, 0, 1))) * np.sin(np.pi * t / d) ** 2; p = t / d; return [(s * (1 - p), 0, 0.26, 0.25), (s * p, 0, 0.26, 0.75)]
def f_brillo(o): return [(campana(n, 1.0), 0.045 * k, 0.034, 0.3 + 0.08 * k) for k, n in enumerate((84, 88, 91, 96, 100, 103))]
def f_campana(o): return [(campana(n), 0.09 * k, 0.07, 0.45 + 0.1 * k) for k, n in enumerate((79, 84))]
def f_mapa(o): return [(marimba(n, 0.6), 0.075 * k, 0.075, 0.2 + 0.06 * k) for k, n in enumerate((69, 72, 76, 79, 81, 84, 88, 91, 93, 96))] + [(golpe_grave(120, 44, 0.7, 0.2), 0, 0.28, 0.5)]
def f_numero(o): return [(golpe_grave(190, 60, 0.35, 0.09), 0, 0.36, 0.5), (campana(84, 0.9), 0.01, 0.06, 0.4), (campana(91, 0.9), 0.05, 0.04, 0.6)]
def f_teclas(o):
    r = []; t0 = 0.0
    while t0 < o.get('d', 1): t = seg(0.03); r.append((ruido(0.03, 1800, 6500) * np.exp(-t / 0.004) + 0.8 * np.sin(2 * np.pi * rng.uniform(900, 1250) * t) * np.exp(-t / 0.006), t0, rng.uniform(0.022, 0.036), rng.uniform(0.6, 0.75))); t0 += rng.uniform(0.055, 0.1)
    return r
def f_lapiz(o): d = o.get('d', 1); t = seg(d); return [(ruido(d, 2600, 7200) * (0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 3.4 * t + 2 * np.sin(5 * t)))) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.05), 0, 0.016, 0.68)]
def f_listo(o): return [(marimba(n, 0.8), 0.08 * k, 0.12, 0.45 + 0.05 * k) for k, n in enumerate((79, 84, 88))] + [(campana(96, 0.8), 0.17, 0.03, 0.6)]
def f_mensaje(o): return [(tono(midi(88), 0.4, 0.08, ((1, 1), (2, 0.2))), 0, 0.10, 0.62), (tono(midi(93), 0.5, 0.11, ((1, 1), (2, 0.2))), 0.09, 0.10, 0.62)]
def f_visto(o): n = (84, 86, 88, 91, 93, 96)[int(o.get('n', 0)) % 6]; return [(marimba(n, 0.5), 0, 0.10, 0.66), (ruido(0.02, 2500, 8000) * np.linspace(1, 0, int(0.02 * SR)), 0, 0.012, 0.66)]
def f_redoble(o):
    d = o.get('d', 1.2); n = int(d / 0.05); t = seg(d); u = t / d; r = [(caja(), k * d / n, 0.04 + 0.16 * (k / n) ** 1.6, 0.5 + 0.06 * (-1) ** k) for k in range(n)]
    return r + [(soplo(d, lambda u: 350 * 22 ** u) * u ** 2, 0, 0.2, 0.5), (np.sin(2 * np.pi * np.cumsum(196 * 2 ** (u * 1.5)) / SR) * u ** 2, 0, 0.05, 0.5)]
def f_confeti(o):
    d = 0.9; t = seg(d); return [(ruido(0.09, 500, 6000) * np.exp(-seg(0.09) / 0.016), 0, 0.11, 0.2), (ruido(0.09, 500, 6000) * np.exp(-seg(0.09) / 0.016), 0.05, 0.11, 0.8), (ruido(d, 5000, 12000) * np.exp(-t / 0.35) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t)), 0.05, 0.014, 0.5)]
def f_alerta(o): return [(tono(midi(n), 0.16, 0.12, ((1, 1), (3, 0.3), (5, 0.12))), 0.13 * k, 0.12, 0.5) for k, n in enumerate((81, 88))] + [(golpe_grave(90, 34, 1.0, 0.3), 0, 0.4, 0.5)]
def f_sello(o): return [(golpe_grave(140, 58, 0.3, 0.07), 0, 0.42, 0.5), (ruido(0.1, 350, 3200) * np.exp(-seg(0.1) / 0.016) * np.minimum(1, seg(0.1) / 0.001), 0, 0.08, 0.5)]
def f_candado(o): return [(ruido(0.03, 1500, 5200) * np.exp(-seg(0.03) / 0.004) + 0.7 * tono(2300 + 500 * k, 0.03, 0.012), 0.085 * k, 0.075, 0.5) for k in (0, 1)]
def f_multitud(o): return [(f_pop({})[0][0], 0.55 * rng.uniform(0, 1), 0.035, rng.uniform(0.1, 0.9)) for _ in range(18)]
def f_enviar(o): d = 0.26; t = seg(d); return [(np.sin(2 * np.pi * np.cumsum(520 * 3.2 ** (t / d)) / SR) * np.sin(np.pi * t / d), 0, 0.10, 0.62), (soplo(d, lambda u: 700 * 6 ** u) * np.sin(np.pi * t / d), 0, 0.14, 0.62)]

def sfx(TL, N):
    P = Pista(N)
    for s in TL['scenes']:
        for e in s['fx']:
            for x, dt, g, lado in globals()['f_' + e['what']](e['opt']): P.pon(x, s['start'] + e['t'] + dt, g * e['opt'].get('g', 1), lado)
    sala(P, 1.0, 0.2, 0.12); return P.L, P.R

def pistas(TL, N, sr):
    """Lo que pide montar.py: música, efectos, volumen de la música y cuánto baja cuando Fia habla."""
    assert sr == SR; mL, mR = music(N); eL, eR = sfx(TL, N); return dict(mL=mL, mR=mR, sL=eL, sR=eR, vol=0.088, baja=0.72, baja_fx=0.45)
