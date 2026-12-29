"""Une el video entero: python montaje.py DIBUJOS SALIDA.mp4 [segundos...]   DIBUJOS trae gancho (a1..a7) y cuerpo juntos.
Con segundos solo guarda esos fotogramas; con 'sonido' solo la mezcla; con 'revisa' solo dice que dibujos faltan."""
import sys, os, json
import numpy as np
from PIL import Image
import union as U, tiempos as TI
B, G, OUT = U.B, U.G, U.OUT; W, H, FPS, SR, ENT = B.W, B.H, 30, B.SR, U.ENT; GF = TI.GF if hasattr(TI, 'GF') else 14.2; PL = TI.PLANOS; FIN = TI.FIN; Q = TI.cu; sys.path.insert(0, U.AQUI)
import voz
placa, onoma, lineas, reb, c01 = B.placa, B.onoma, B.lineas, B.reb, B.c01; ROJO, VERDE, AZUL, ORO, MORA = U.ROJO, U.VERDE, U.AZUL, U.ORO, U.MORA
KN = dict(itzel=(0, 138, 116), tadeo=(38, 122, 62), nara=(108, 86, 186), ciro=(196, 48, 36), bruno=(150, 112, 34)); T0 = {k: Q(k) - json.load(open(f'{ENT}/voz/{k}.json'))[0]['start'] for k in voz.LINEAS if k[0] != 'h'}


# ---------- subtitulos: trozos cortos, con pausa donde la voz la hace ----------
FLOJA = {'a', 'de', 'del', 'el', 'la', 'los', 'las', 'le', 'se', 'un', 'una', 'y', 'en', 'que', 'su', 'sus', 'por', 'no', 'con', 'ni', 'como', 'esa', 'si', 'cada', 'lo', 'al', 'él', 'ya', 'te', 'me', 'era', 'es', 'ella'}
def trozos(pal, tope=19):
    fr, S = [], []
    for w in pal:
        fr.append(w)
        if w['text'][-1] in '.,:;!?': S.append(fr); fr = []
    if fr: S.append(fr)
    out = []
    for f in S:
        L = lambda x: len(' '.join(w['text'] for w in x)); n = max(1, int(np.ceil(L(f) / tope))); mejor = None
        from itertools import combinations
        for k in range(n, min(len(f), n + 1) + 1):
            for c in combinations(range(1, len(f)), k - 1):
                p = [f[a:b] for a, b in zip((0, *c), (*c, len(f)))]; e = sum(max(0, L(x) - tope)**2 * 4 + (L(x) - L(f) / k)**2 * .15 for x in p) + 30 * k + sum(22 for x in p[:-1] if x[-1]['text'].lower() in FLOJA)
                if mejor is None or e < mejor[0]: mejor = (e, p)
        out += mejor[1]
    j = []
    for x in out:                                                                             # une pedazos sueltos de una palabra corta con el que sigue
        if j and len(j[-1]) == 1 and len(j[-1][0]['text']) <= 4 and len(' '.join(w['text'] for w in j[-1] + x)) <= tope and x[0]['start'] - j[-1][-1]['end'] < .30: j[-1] = j[-1] + x
        else: j.append(x)
    return j
GR = list(U.GR)
for k, a in sorted(T0.items(), key=lambda x: x[1]): GR += trozos([dict(w, start=w['start'] + a, end=w['end'] + a) for w in json.load(open(f'{ENT}/voz/{k}.json'))])
B.GR = GR; B.FIN = U.FIN = FIN; OR_, RJ, CE, VE, LI = (255, 214, 64), (255, 110, 92), (120, 206, 255), (120, 236, 150), (206, 180, 255)
B.FUERTE.update({'papas.': OR_, 'trabajo.': OR_, 'apaga,': RJ, 'siempre.': RJ, 'pecho.': OR_, 'Luz.': OR_, 'rindes.': OR_, 'escalones.': OR_, 'Itzel,': VE, 'Itzel.': VE, 'Colibrí,': VE, 'testamento.': RJ, 'papa.': OR_, 'encendió.': OR_, 'Tadeo,': VE, 'Tadeo.': VE, 'Tortuga.': VE, 'tonelada.': CE, 'champú.': LI, 'cerebro,': LI, 'Nara,': LI, 'Nara': LI, 'Nara.': LI, 'Búho.': LI, 'quinientas': OR_, 'punto.': CE, 'punta.': CE, 'dónde.': OR_, 'Ciro,': RJ, 'Ciro.': RJ, 'Escorpión.': RJ, 'lava,': RJ, 'chancla': OR_, 'chancla.': OR_, 'cruzó.': OR_, 'forma.': CE, 'tiburón.': CE, 'Bruno,': OR_, 'Bruno': OR_, 'Muralla.': OR_, 'sentó.': OR_, 'Ocaso': RJ, 'apagándolas.': RJ, 'última.': OR_, 'suya.': OR_, 'dedo.': RJ, 'Quedarse.': OR_, 'Siete.': OR_, 'encender.': OR_, 'Clic.': OR_, 'demás.': CE, 'esperar.': OR_, 'cuidándola.': OR_, 'antes': (255, 226, 92)}); B.FUERTE.pop('antes')

# ---------- letreros: (desde, hasta, texto, alto, tamano, color) ----------
P = lambda n: PL[n][0]; F = lambda n: PL[n][1]; ORDEN = ('itzel', 'ITZEL · COLIBRÍ'), ('tadeo', 'TADEO · TORTUGA'), ('nara', 'NARA · BÚHO'), ('ciro', 'CIRO · ESCORPIÓN'), ('bruno', 'BRUNO · MURALLA')
def _bruno(): t = Q('b1', 'bruno'); return t
GRIETA = P('n_rompe') + .25; QUIEBRE = Q('n4', 'saber') + .05; TOQUE = Q('n3', 'tocó') + .10; FORMA = Q('a1', 'forma') + .1; CAEB = Q('b1', 'bruno') + .45; SIENTA = Q('b4', 'se') + .05 + .28; DESPLOMA = Q('b4', 'se') + 1.4 + .42; BUM = Q('k4', 'dedo') + .25; LLEGA = Q('k3', 'esa') - .3; EMPUJA = Q('f1', 'no') + .2; CLIC = Q('f6') + .12; LLAMA = P('e_llama') + .42; CRUZA = Q('c4', 'cruzó') - .05; LUZ1 = Q('i5', 'encendió')
E = [(35.00 if i == 0 else a, b, tx, 250, 84, KN[k]) for i, ((k, tx), a, b) in enumerate(zip(ORDEN, (34.6, 35.10, 35.74, 36.27, 36.92), (35.10, 35.74, 36.27, 36.92, F('o_fila'))))]; E[0] = (34.55, *E[0][1:])
E += [(Q('s2', 'era', n=1), F('s_ver'), 'EMPLEO NUEVO', 250, 92, ORO), (Q('s2', 'siempre'), F('s_cielo'), '−1 ESTRELLA', 250, 96, MORA), (Q('o2', 'él'), F('o_el'), 'ÉL · PAPAS', 250, 96, ORO), (Q('o3', 'no'), Q('o3', 'cada'), 'PRECIO: NO SE VENDE', 250, 80, MORA), (Q('o3', 'cada'), F('o_arm'), 'SE GANA', 250, 100, AZUL),
      (P('i_sube') + .05, Q('i1', 'itzel') - .1, 'PRUEBA 1: LA ESCALERA', 250, 78, AZUL), (Q('i1', 'itzel'), F('i_sube'), 'ITZEL · COLIBRÍ', 250, 84, KN['itzel']), (Q('i3', 'un'), F('i_ritmo'), '1 PASO = 1 RESPIRACIÓN', 1690, 76, KN['itzel']), (LUZ1 + .15, F('i_luz'), 'LUZ 1 DE 4', 250, 100, ORO),
      (P('t_tadeo') + .05, Q('t1', 'tadeo') - .05, 'PRUEBA 2: LA CASCADA', 250, 78, AZUL), (Q('t1', 'tadeo'), Q('t1', 'la', n=1) - .05 if 0 else Q('t1', 'regla') - .1, 'TADEO · TORTUGA', 250, 84, KN['tadeo']), (Q('t1', 'quédate'), F('t_tadeo'), 'REGLA: NO MOVERSE', 250, 82, VERDE), (Q('t2', 'metro'), Q('t2', 'él') - .1, '1 M³ = 1 TONELADA', 250, 86, AZUL), (Q('t2', 'champú'), F('t_champu'), 'CHAMPÚ: SÍ', 250, 96, MORA), (Q('t3', 'casi'), Q('t3', 'es') - .05, 'MÚSCULO NUEVO: CASI 0', 250, 76, ROJO), (Q('t3', 'cerebro'), F('t_cerebro'), 'CEREBRO: APRENDIENDO', 250, 76, VERDE), (Q('t4', 'aburrió'), F('t_aguanta'), 'LUZ 2 DE 4', 250, 100, ORO),
      (P('n_muro') + .05, Q('n1', 'nara') - .05, 'PRUEBA 3: EL MURO', 250, 84, AZUL), (Q('n1', 'nara'), F('n_muro'), 'NARA · BÚHO', 250, 88, KN['nara']), (Q('n2', 'el') if 0 else 108.75, F('n_pega'), 'DAÑO AL MURO: 0', 250, 88, ROJO), (Q('n3', 'una'), Q('n3', 'luego') - .1, 'UNA HORA DESPUÉS', 250, 86, ORO), (QUIEBRE + .7, F('n_rompe'), 'LUZ 3 DE 4', 250, 100, ORO),
      (P('c_ciro') + .05, Q('c1', 'ciro') - .05, 'PRUEBA 4: LA LAVA', 250, 84, AZUL), (Q('c1', 'ciro'), Q('c1', 'cruzar') - .05, 'CIRO · ESCORPIÓN', 250, 84, KN['ciro']), (Q('c2', 'mil'), F('c_ciro'), 'LAVA: +1,000 °C', 250, 90, ROJO), (Q('c2', 'ablanda'), F('c_chancla'), 'CHANCLA: −100 °C' if 0 else 'CHANCLA: QUESO', 250, 90, ORO), (Q('c3', 'puedo'), F('c_pega'), 'REGRESAR: NO DISPONIBLE', 250, 72, ROJO), (CRUZA + 1.3, F('c_cruza'), 'LUZ 4 DE 4', 250, 100, ORO),
      (P('a_luces') + .05, Q('a1', 'cuatro') - .1, 'DOS AÑOS Y MEDIO', 250, 86, ORO), (Q('a2', 'tiburón'), F('a_tib'), 'ARMADURA: TIBURÓN', 250, 84, AZUL),
      (P('b_bruno') + .05, _bruno() - .05, 'EXAMEN FINAL', 250, 96, ROJO), (_bruno(), Q('b1', 'no') + .1, 'BRUNO · MURALLA', 250, 84, KN['bruno']), (Q('b1', 'seguir'), F('b_bruno'), 'META: SEGUIR DE PIE', 250, 82, VERDE)]
E += [(Q('b3', w) - .02, z, tx, 250, 96, KN[k]) for w, z, tx, k in (('respiró', Q('b3', 'aguantó') - .06, 'LECCIÓN 1', 'itzel'), ('aguantó', Q('b3', 'miró') - .06, 'LECCIÓN 2', 'tadeo'), ('miró', Q('b3', 'y') - .06, 'LECCIÓN 3', 'nara'), ('y', F('b_cuatro'), 'LECCIÓN 4', 'ciro'))]
E += [(DESPLOMA + .1, F('b_sienta'), 'APROBADO', 250, 104, VERDE), (Q('k1', 'años'), Q('k1', 'por') + .2, 'LA LUZ LLEGA TARDE', 250, 82, MORA), (Q('k1', 'ocaso'), F('k_cielo'), 'OCASO', 250, 120, (150, 44, 30)), (Q('k2', 'última'), Q('k2', 'la', n=2) - .05 if 0 else F('k_sola'), 'ESTRELLAS: 1', 250, 92, ORO), (BUM + .25, F('k_dedo'), 'ARMADURA: NO', 250, 92, ROJO), (Q('k5', 'chanclas'), F('k_chan'), 'CHANCLAS: SÍ', 250, 92, VERDE), (Q('f1', 'ganar'), Q('f1', 'quedarse') - .1, 'GANAR: NO', 250, 96, ROJO), (Q('f1', 'quedarse'), F('f_queda'), 'QUEDARSE: SÍ', 250, 96, VERDE), (Q('f4', 'pesado'), F('f_control') - 2.1, 'PESO: 120 GRAMOS', 250, 84, ROJO), (Q('e3', 'cuidándola') + .25, FIN, 'ESTRELLA: ENCENDIDA', 250, 80, ORO)]
_cuenta = lambda t, a, b, n0, n1: int(round(n0 + (n1 - n0) * c01((t - a) / (b - a))))
def contador(t):
    """Los que cambian mientras se ven: (texto, tamano, color, latido 0..1)."""
    if Q('i2', 'mil') <= t < F('i_colib'): return f"{_cuenta(t, Q('i2', 'mil'), Q('i2', 'mil') + .9, 200, 1200):,} LATIDOS/MIN", 84, KN['itzel'], (t * 20 % 1) * .4
    if Q('i2', 'ciento') <= t < F('i_muere'): return f"{_cuenta(t, Q('i2', 'ciento'), Q('i2', 'ciento') + .5, 90, 180)} LATIDOS/MIN", 84, ROJO, 1 - (t * 3 % 1)
    if P('i_mes') <= t < F('i_mes'): return f"MES 1: {_cuenta(t, P('i_mes'), Q('i4', 'cien') + .1, 60, 100)} ESCALONES", 76, AZUL, 0
    if P('i_seis') <= t < F('i_seis'): return f"MES 6: {_cuenta(t, P('i_seis'), Q('i4', 'mil') + .2, 100, 3000):,} ESCALONES", 72, VERDE, 0
    if P('t_aguanta') <= t < Q('t4', 'aburrió'): a, b, c = Q('t4', 'tres'), Q('t4', 'veinte'), Q('t4', 'un'); s = 3 if t >= a and t < b - .3 else 0; s = min(3, 1 + int((t - P('t_aguanta')) / .3)) if t < b - .1 else _cuenta(t, b - .1, b + .3, 3, 20) if t < c - .1 else _cuenta(t, c - .1, c + .4, 20, 60); return f'AGUANTÓ {s // 60}:{s % 60:02d}', 96, KN['tadeo'], 0
    if P('n_pega') <= t < 108.75: return f"GOLPES: {_cuenta(t, P('n_pega'), Q('n2', 'veces'), 12, 500)}", 96, AZUL, 1 - (t * 4.6 % 1)
    if Q('b2', 'tus') <= t < F('b_pega'): return f"ENERGÍA RÁPIDA: {_cuenta(t, Q('b2', 'tus'), Q('b2', 'minuto') + .3, 100, 8)}%", 80, VERDE if t < Q('b2', 'casi') else ROJO, 0
    if P('b_sienta') <= t < DESPLOMA + .1: return f"TIEMPO 0:{_cuenta(t, P('b_sienta'), Q('b4', 'segundos'), 30, 40)}", 96, AZUL, 0
    if P('f_siete') <= t < F('f_siete'): m = [(P('f_siete'), 0), (Q('f3', 'minuto'), 60), (Q('f3', 'tres'), 180), (Q('f3', 'siete'), 420)]; s = int(np.interp(t, [x[0] for x in m], [x[1] for x in m])); return f'AGUANTA {s // 60}:{s % 60:02d}', 96, AZUL if s < 420 else ORO, 0

ON = [(Q('s1', 'directo') + .25, '¡CRUNCH!', (.60, .60), 140, (226, 140, 30)), (Q('s3', 'metió') + .1, '¡FUM!', (.68, .34), 150, (226, 160, 30)), (LUZ1, '¡CLINC!', (.62, .30), 130, (40, 140, 200)), (Q('t2', 'champú') + .45, '¡FUAAA!', (.36, .55), 130, (52, 110, 190)), (QUIEBRE, '¡CRAAAC!', (.52, .36), 160, (52, 100, 190)), (CRUZA, '¡BOING!', (.50, .30), 150, (206, 90, 30)), (CAEB, '¡PUM!', (.30, .32), 170, (180, 100, 30)), (SIENTA, '¡PUF!', (.72, .40), 130, (180, 120, 50)), (DESPLOMA, '¡PLAF!', (.34, .52), 130, (52, 84, 170)), (LLEGA, '¡BOOOM!', (.46, .24), 160, (150, 44, 30)), (CLIC, '¡CLIC!', (.36, .26), 190, (214, 60, 40))]
TEM = [(Q('s1', 'directo') + .25, 12, .1), (GRIETA, 6, .3), (QUIEBRE, 26, .35), (CAEB, 26, .18), (SIENTA, 14, .12), (DESPLOMA, 12, .1), (LLEGA, 26, .2), (BUM, 34, .2), (EMPUJA + .3, 20, .3), (LLAMA, 22, .25), (FORMA, 16, .2), (CLIC, 6, .06)] + [(Q('n2') - .1 + i / 4.6, 4, .05) for i in range(8)]
LIN = [(CAEB, .5, .45, (255, 236, 190)), (BUM, .42, .42, (255, 220, 170)), (LLAMA, .5, .45, (255, 240, 190)), (FORMA, .5, .42, (190, 236, 255)), (LLEGA, .35, .40, (255, 200, 170)), (QUIEBRE, .4, .40, (235, 248, 255)), (CRUZA, .5, .42, (255, 226, 170))]
TODO = {**{k: U.PLANOS[k] for k in U.PLANOS}, **PL}; INI = np.array([a for a, _ in TODO.values()]); NOM = list(TODO)
def ruta(i): n = NOM[max(0, int(np.searchsorted(INI, i / FPS + 1e-4, 'right')) - 1)]; a, b = TODO[n]; k = min((i - round(a * FPS)) // 2, round((b - a) * 15) - 1); return n, f'{G}/{n}_{max(0, k):03d}.png'


def cuadro(i):
    t = i / FPS
    if t < GF - 1e-6: return U.cuadro(i)
    n, r = ruta(i); im = Image.open(r).convert('RGB'); im = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS); im = Image.fromarray((np.asarray(im, np.float32) * B.VIN).clip(0, 255).astype(np.uint8)); d = i // 2
    tem = sum(k * np.exp(-(t - q) / s) for q, k, s in TEM if q <= t < q + 8 * s)
    if P('f_control') <= t < F('f_control') and t > Q('f4', 'pesado'): tem += 2.5
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(d * 2.9), tem * np.cos(d * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    for q, dur, r0, col in LIN:
        if q <= t < q + dur: lineas(im, (W * .5, H * .45), d, int(150 * (1 - (t - q) / dur)), r0 + .13, col)
    for a, b, tx, y, s, c in E:
        if a - .02 <= t < b: placa(im, tx, y, s, c, reb(t, a - .02))
    c = contador(t)
    if c: placa(im, c[0], 1690 if n in ('i_muere', 'i_mes') else 250, c[1], c[2], 1 + .10 * max(0, c[3] - .6) / .4)
    for a, tx, xy, s, col in ON: onoma(im, tx, t, a, xy, s, col, .6)
    B.subtitulo(im, t); a, b = TODO[n]
    if t - a < 1.5 / FPS: im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), .16)
    if FIN - t < .35: im = Image.blend(im, Image.new('RGB', im.size), c01(1 - (FIN - t) / .35))
    return im


# ---------- sonido ----------
MC, RL, E1 = (f'{U.AQUI}/../{x}/entrega/sfx' for x in ('100-dias-minecraft', '100-dias-rock-lee', 'entrenamiento-100-dias'))
def sonido():
    U.B.FIN = 14.2; U.FIN = 14.2; U.sonido(); U.FIN = B.FIN = FIN; gan = np.fromfile(f'{G}/mezcla.f32', np.float32).reshape(-1, 2)
    N = int(FIN * SR); g = np.random.default_rng(3); norm, T, bom, cuad, tono, filtro = B.norm, B.T, B.bom, B.cuad, B.tono, B.filtro; v = B.voces(N, T0); s = np.zeros((N, 2)); _m = {}
    def L(k, d=f'{ENT}/sfx'): r = f'{d}/{k}.mp3'; _m.setdefault(r, norm(B.lee(r))); return _m[r]
    def pon(t0, x, k, pan=0.):
        a = int(t0 * SR); b = min(N, a + len(x))
        if b > a >= 0: s[a:b, 0] += k * x[:b - a] * np.cos((pan + 1) * np.pi / 4) * 1.414; s[a:b, 1] += k * x[:b - a] * np.sin((pan + 1) * np.pi / 4) * 1.414
    def soplo(d, lo, hi, p=1.): x = T(d); return norm(filtro(g.normal(size=len(x)), lo, hi)) * np.sin(np.pi * x / d)**p
    def lecho(a, b, lo, hi, k, on=0.): x = T(b - a); y = norm(filtro(g.normal(size=len(x)), lo, hi)) * np.minimum(1, np.minimum(x, x[::-1]) / .15) * (1 - on + on * np.sin(x * 1.7)**2); pon(a, y, k)
    def fin(x, d): n = min(len(x), int(d * SR)); y = x[:n].copy(); m = max(1, n // 4); y[-m:] *= np.linspace(1, 0, m); return y
    def camp(t0, f=1318, k=.10, n=3): [pon(t0 + .07 * i, tono(.9, f * r, 5), k) for i, r in enumerate((1, 1.26, 1.5, 2)[:n])]
    pap = lambda t, k=.30: pon(t, fin(L('papas'), .5), k)
    for n, (a, b) in PL.items(): pon(a - .12, soplo(.24, 500, 6000), .07)
    for a, *_ in E: pon(a - .02, cuad(.07, 560, 26), .055)
    lecho(P('s_cae'), F('s_ver'), 200, 900, .02)
    pon(P('s_cae') + .1, soplo(3.0, 800, 5000, 2.4), .16); c = Q('s1', 'directo') + .25; pon(c, L('papas'), .5); pon(c, bom(.4, 90), .36); camp(c + .3, n=4); camp(P('s_ver') + .15, 1568, .06); pon(Q('s2', 'siempre') - .05, fin(L('apaga'), 1.4), .34); pon(Q('s3', 'metió') + .1, soplo(.5, 300, 4000, .6), .26); pon(Q('s3', 'metió') + .45, bom(.7, 70), .4); camp(Q('s3', 'pecho') + .2, 988, .09, 4)
    lecho(P('o_fila'), F('o_fila'), 150, 700, .05, .6); [pon(a, bom(.3, 110), .22) for a in (34.55, 35.10, 35.74, 36.27, 36.92)]; pap(Q('o2', 'él') + .2, .40); camp(Q('o3', 'crece'), 784, .08, 4); pon(Q('o3', 'cada'), soplo(1.6, 200, 2400, 1), .12)
    for i in range(5): pon(Q('i1', 'colibrí') + .5 + .16 * i, soplo(.16, 900, 6000), .16, .8 - .35 * i)
    lecho(P('i_colib'), F('i_colib'), 90, 420, .07); [pon(P('i_colib') + i / 20, bom(.05, 150), .10) for i in range(int(20 * (F('i_colib') - P('i_colib'))))]; [pon(P('i_muere') + i / 3, bom(.16, 72), .30) for i in range(int(3 * (F('i_muere') - P('i_muere'))))]; pon(P('i_muere') + .1, fin(L('jadeo', RL), 3.2), .22); [pon(Q('i3', 'un') + .1 + 1.0 * i, soplo(.7, 500, 2600, 1.5), .10) for i in range(2)]; pon(Q('i4', 'cien') + .3, L('cuerpo', RL), .42); pon(P('i_mes'), fin(L('jadeo', RL), 1.2), .16)
    [pon(P('i_seis') + i / 4.2, bom(.07, 170), .13) for i in range(17)]; lecho(P('i_seis'), F('i_seis'), 500, 4000, .035); pon(LUZ1, fin(L('vidrio', MC), .5), .12); camp(LUZ1, 1318, .13, 4); pon(LUZ1, bom(.4, 120), .25)
    for n in ('t_tadeo', 't_champu', 't_cerebro', 't_aguanta'): lecho(P(n), F(n), 160, 3800, .095)
    pon(Q('t2', 'champú') + .45, L('chapuzon', E1), .5); pon(Q('t2', 'champú') + .45, soplo(.6, 300, 2600), .2); [pon(Q('t3', 'cerebro') + .13 * i, cuad(.05, 900 + 160 * (i % 4), 40), .05, .5 * (-1)**i) for i in range(12)]; pon(P('t_aguanta') + .1, fin(L('oro', MC), 1.4), .16); [camp(Q('t4', w), f, .07, 2) for w, f in (('veinte', 880), ('minuto', 1175))]; pap(Q('t4', 'aburrió') + .5); camp(Q('t4', 'aburrió'), 1318, .11, 4)
    lecho(P('n_muro'), F('n_rompe'), 250, 1300, .045, .5); [pon(P('n_pega') + (i + .5) / 4.6, bom(.12, 130), .40) for i in range(int((Q('n2', 'veces') + .5 - P('n_pega')) * 4.6))]; pon(Q('n2', 'muro') + .05, fin(L('quejido', RL), 1.2), .26); pon(TOQUE, tono(.8, 2093, 6), .14); pon(GRIETA, fin(L('crujido', MC), 1.2), .30); [pon(GRIETA + .16 * i, fin(L('crujido', MC), .16), .14, .6 * (-1)**i) for i in range(1, 14)]; pon(QUIEBRE, L('vidrio', MC), .50); pon(QUIEBRE, L('explosion', MC), .30); pon(QUIEBRE + .3, L('roca', E1), .3); camp(QUIEBRE + .7, 1318, .10, 4)
    lecho(P('c_ciro'), F('c_cruza'), 60, 420, .13, .4); lecho(P('c_ciro'), F('c_cruza'), 1500, 5000, .012, .8); [(pon(P('c_ciro') + .35 + .52 * i, soplo(.4, 500, 3000), .14), pon(P('c_ciro') + .35 + .52 * i + .43, bom(.14, 140), .26)) for i in range(4)]; pon(Q('c2', 'ablanda') - .1, soplo(.9, 200, 900, 1), .16); pon(Q('c2', 'ablanda'), fin(L('resbala', MC), .8), .18); pon(Q('c2', 'mil'), fin(L('fuego', MC), 1.8), .16); pon(P('c_pega') + .5, fin(L('roca', E1), 1.2), .26); pon(Q('c3', 'pegó') + .5, fin(L('oro', MC), 1.4), .22); x = T(.55); pon(CRUZA, np.sin(2 * np.pi * np.cumsum(180 + 420 * x / .55 + 40 * np.sin(x * 70)) / SR) * np.exp(-x * 4), .24); pon(CRUZA - .02, L('chancla'), .5); pon(CRUZA + .85, bom(.4, 95), .45); pon(CRUZA + .85, L('cuerpo', RL), .3); camp(CRUZA + 1.3, 1318, .12, 4)
    [camp(Q('a1', 'cuatro') + .16 * i, 784 * r, .09, 1) for i, r in enumerate((1, 1.26, 1.5, 2))]; pon(FORMA - 1.4, soplo(1.5, 200, 5000, 3), .20); pon(FORMA, bom(1.0, 60), .6); pon(FORMA, fin(L('caida', MC), 1.0), .24); camp(FORMA + .1, 1046, .12, 4); [pon(Q('a2', 'obvio') + .15 * i, cuad(.12, f, 12), .05) for i, f in enumerate((392, 311))]
    for n in ('b_bruno', 'b_pega', 'b_cuatro', 'b_sienta'): lecho(P(n), F(n), 300, 1400, .035, .3)
    pon(CAEB, L('golpe'), .42); pon(CAEB, bom(.8, 55), .5); [(pon(t_, bom(.16, 120), .42), pon(t_, soplo(.09, 900, 5000, .5), .16)) for t_ in np.arange(P('b_pega') + .15, F('b_pega'), .294)]; [(pon(t_, bom(.16, 125), .30)) for t_ in np.arange(Q('b3', 'aguantó'), F('b_cuatro') - .2, .333)]; pon(Q('b3', 'respiró'), soplo(1.2, 500, 2600, 1.4), .12); pon(SIENTA, L('cuerpo', RL), .45); pon(SIENTA, bom(.5, 70), .42); pon(DESPLOMA, L('cuerpo', RL), .4); pon(DESPLOMA, fin(L('caida', MC), .6), .22); camp(DESPLOMA + .15, 1046, .10, 4)
    o = Q('k1', 'ocaso') - .1; [pon(o + .55 + .13 * i, tono(.3, 1568 * .93**i, 12), .06) for i in range(18)]; pon(o, bom(1.2, 48), .5); pon(o + 1.9, fin(L('apaga'), 1.2), .32); [(pon(P('k_cinco') + .85 + .1 * i, soplo(.7, 300, 4000, 1.6), .16, -.6 + .3 * i)) for i in range(5)]; pon(P('k_cinco') + .85, bom(.6, 65), .4); camp(P('k_sola') + .95, 1318, .09, 3); pon(LLEGA - 1.0, soplo(1.1, 80, 900, 3), .3); pon(LLEGA, L('golpe'), .42); pon(LLEGA, bom(1.2, 45), .6); pon(BUM - .7, soplo(.8, 80, 700, 3), .3); pon(BUM, L('golpe'), .44); pon(BUM, bom(1.0, 50), .6); pon(BUM + .02, L('vidrio', MC), .40); [pon(Q('k5', 'chanclas') + .13 * i, cuad(.12, f, 12), .05) for i, f in enumerate((392, 523))]
    pon(EMPUJA - .3, soplo(1.6, 60, 900, 1), .36); pon(EMPUJA, bom(1.0, 50), .45); [pon(Q('f2', w), bom(.35, 90), .30) for w in ('respiró', 'aguantó', 'miró', 'regresó')]; [(pon(P('f_siete') + .62 * i + .45, bom(.4, 62), .50), pon(P('f_siete') + .62 * i + .1, soplo(.4, 200, 1600), .12)) for i in range(int((Q('f3', 'hasta') - P('f_siete')) / .62))]; pon(Q('f3', 'pudo'), fin(L('jadeo', RL), 2.0), .22); pon(Q('f3', 'pudo') + .4, bom(.3, 80), .3); pon(Q('f4', 'pesado'), L('esfuerzo'), .20); camp(Q('f4', 'vida') + .8, 659, .08, 3); pon(Q('f5', 'nunca') - .1, cuad(.16, 294, 8), .05)
    pon(CLIC, soplo(.02, 1500, 8000, .3), .7); pon(CLIC, cuad(.03, 1400, 90), .28); pon(CLIC + .10, soplo(1.5, 200, 6000, 1), .10); pon(LLAMA - .5, soplo(.6, 200, 7000, 3), .3); pon(LLAMA, bom(1.4, 46), .7); pon(LLAMA, L('explosion', MC), .30); camp(LLAMA + .05, 1046, .14, 4); [pon(P('e_llama') + .67 + .05 * i, tono(.5, 1046 * 1.06**i, 8), .06) for i in range(10)]
    [(pon(P('e_cinco') + .55 + .2 * i, bom(.35, 85), .42), pon(P('e_cinco') + .2 + .2 * i, soplo(.4, 300, 4000), .12)) for i in range(5)]; pon(P('e_espera') + .5, soplo(1.2, 300, 5000, 1), .16); camp(P('e_espera') + .55, 784, .10, 4); lecho(P('e_fin'), FIN, 300, 1400, .012, .6); pon(P('e_fin') + .4, L('grillos', RL), .05); pap(Q('e3', 'cuidándola') + .8, .22); camp(Q('e3', 'cuidándola') + .3, 1318, .08, 4)
    t = np.arange(N) / SR; m = np.zeros(N); r = lambda x: x / np.sqrt((x**2).mean())
    MUS = [(GF, P('o_fila'), L('calma', MC), .75), (P('o_fila'), P('i_sube'), L('epica'), .95), (P('i_sube'), P('t_tadeo'), L('entrena', RL), .85), (P('t_tadeo'), P('n_muro'), L('musica', E1), .85), (P('n_muro'), P('c_ciro'), L('calma', MC), .75), (P('c_ciro'), P('a_luces'), L('musica', MC), .85), (P('a_luces'), P('b_bruno'), L('epica'), 1.), (P('b_bruno'), P('k_cielo'), L('batalla', MC), .90), (P('k_cielo'), P('f_control'), L('ocaso'), 1.05), (P('f_control'), P('f_ocaso'), L('sala'), .55), (P('f_ocaso'), P('f_clic'), L('ocaso'), 1.), (P('e_llama') + .35, P('e_fin') + .4, L('epica'), 1.0), (P('e_fin'), FIN, L('calma', MC), .70)]
    for a, b, x, k in MUS:
        i, j = int(a * SR), min(N, int((b + .30) * SR)); x = r(x); q = int(.12 * SR); y = x.copy(); n = j - i
        while len(y) < n: w = np.linspace(0, 1, q); y = np.concatenate([y[:-q], y[-q:] * (1 - w) + x[:q] * w, x[q:]])       # bucle sin clic
        y = y[:n] * k; z = np.arange(n) / SR; m[i:j] += y * np.minimum(1, z / .25) * np.minimum(1, (n / SR - z) / .30)
    duck = np.clip(np.convolve(np.abs(v), np.ones(5000) / 5000, 'same') / .05, 0, 1); m = m * .060 * (1 - .55 * duck); q = int(.011 * SR); mus = np.stack([m, .75 * m + .25 * np.roll(m, q)], 1); dem = s * .52 * (1 - .45 * duck[:, None]) + mus
    y = np.tanh((v[:, None] + dem) * 1.35) / 1.35; y[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]; y *= .9 / np.abs(y).max(); k = int(GF * SR); y[:k] = gan[:k]; y.astype(np.float32).tofile(f'{G}/mezcla.f32')
    rm = lambda z: np.sqrt((z**2).mean()); [print(f'{a:6.1f}-{b:6.1f} voz sobre lo demas {20 * np.log10(rm(v[int(a * SR):int(b * SR)][np.abs(v[int(a * SR):int(b * SR)]) > .01]) / rm(dem[int(a * SR):int(b * SR)].mean(1)[np.abs(v[int(a * SR):int(b * SR)]) > .01])):5.1f} dB') for a, b, *_ in MUS if (np.abs(v[int(a * SR):int(b * SR)]) > .01).any()]


if __name__ == '__main__':
    ex = sys.argv[3:]; NF = round(FIN * FPS)
    if ex == ['revisa']: f = sorted({ruta(i)[1] for i in range(NF)}); x = [q for q in f if not os.path.exists(q)]; print(len(f), 'dibujos; faltan', len(x), sorted({os.path.basename(q).rsplit('_', 1)[0] for q in x})); sys.exit()
    if ex == ['texto']: [print(f"{g[0]['start']:7.2f}", ' '.join(w['text'] for w in g)) for g in GR]; sys.exit()
    if ex == ['sonido']: sonido(); sys.exit()
    if ex: [cuadro(round(float(q) * FPS)).save(f'{G}/v_{q}.png') for q in ex]; sys.exit()
    import subprocess; from multiprocessing import Pool; sonido()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{G}/mezcla.f32', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', 'loudnorm=I=-14:TP=-2:LRA=9', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(3) as po:
        for im in po.imap(cuadro, range(NF), 4): p.stdin.write(im.tobytes())
    p.stdin.close(); sys.exit(p.wait())
