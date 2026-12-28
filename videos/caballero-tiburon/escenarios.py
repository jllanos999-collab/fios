"""Escenarios de «¿Qué pasaría si fueras un Caballero del Zodiaco?»: python escenarios.py SALIDA nombre [nombre...] [--res ALTO] [--vacio]
Nombres: sala santuario rozan siberia andromeda reina coliseo jamir septimo barrera eliseos llegada
Necesita entrega/{civil,aprendiz,bronce,oro,eliseos}.blend (tiburon.py --blend) y entrega/{thanatos,seiya}.blend (personajes.py --blend)."""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import armadura as AR, personajes as Q, tiburon as TB
import importlib.util
_s = importlib.util.spec_from_file_location('esc_lee', os.path.join(AQUI, '..', '100-dias-rock-lee', 'escenarios.py')); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)
from decorado import *
E, L, P, D, rad = R.E, R.L, R.P, R.D, math.radians
TEX = ''; EXTRA = []


# ---------- actores ----------
def trae(archivo):
    with bpy.data.libraries.load(archivo) as (a, b): b.objects = [n for n in a.objects if n != 'cam']
    for o in b.objects: bpy.context.collection.objects.link(o)
    rig = next(o for o in b.objects if o.type == 'ARMATURE'); rig.hide_render = True; EXTRA.append(rig); return rig


def actor(tipo, xy, giro_, pose, cara_, z=0., piso=True, rot=None):
    """tipo = blend de entrega/. rot = matriz propia en vez de giro."""
    rig = trae(os.path.join(AQUI, 'entrega', tipo + '.blend')); P.pose(rig, **pose)
    if tipo in Q.QUIEN:
        f = f'{TEX}/{tipo[:2]}_{cara_}.png'; Q.rostro(Q.QUIEN[tipo], cara_, f); bpy.data.materials[tipo[:2] + '_cara'].node_tree.nodes['CARA'].image = bpy.data.images.load(f, check_existing=True)
        for o in rig.children: o.hide_render = bool(o.get('yelmo'))
    else: P.set_face(cara_, TEX)
    rig.location = (*xy, z); rig.rotation_euler = rot.to_euler() if rot else (0, 0, rad(giro_)); bpy.context.view_layer.update()
    return R.apoya(rig, z) if piso else rig


def silueta(rig, c, borde=None):
    """Deja al personaje en un solo color."""
    m = luz(f'sil_{len(EXTRA)}', c) if isinstance(c, tuple) else c
    for o in rig.children:
        for i in range(len(o.data.materials)): o.data.materials[i] = m
    EXTRA.remove(rig); return rig


def suelta(rig, xyz, giro_=0, tilt=0, k=1.):
    """Coloca el totem o la caja."""
    rig.location = xyz; rig.rotation_euler = (Matrix.Rotation(rad(giro_), 3, 'Z') @ Matrix.Rotation(rad(tilt), 3, 'X')).to_euler(); rig.scale = (k,) * 3; EXTRA.append(rig); rig.hide_render = True; return rig


def sin_base(rig):
    for o in rig.children: o.hide_render = o.hide_render or 'base' in o.name
    return rig


COLA = dict(cola1=(0, 1, -.25), cola2=(0, 1, .02))
def pz(**k): q = {a: b for a, b in k.items() if a in ('rot', 'curl', 'root', 'root_rot')}; return {**dict(curl=(.4, .4)), **q, 'dirs': {**COLA, **D(**{a: b for a, b in k.items() if a not in q})}}
SENTADO = {**E.SENTADO, 'dirs': {**COLA, **E.SENTADO['dirs'], **D(brazo_R=(-.55, -.25, -.8), antebrazo_R=(.25, -.7, .75), mano_R=(.3, -.5, .8), brazo_L=(.75, -.1, -.75), antebrazo_L=(.15, -1, -.1))}}
CUELGA = pz(brazo_L=(.55, -.35, .80), brazo_R=(-.55, -.35, .80), antebrazo_L=(.10, -.30, 1), antebrazo_R=(-.10, -.30, 1), mano_L=(.1, -.2, 1), mano_R=(-.1, -.2, 1), muslo_L=(.12, -.10, -1), muslo_R=(-.12, -.10, -1), pierna_L=(.02, 1, -.02), pierna_R=(-.02, 1, -.02), pie_L=(0, .5, -1), pie_R=(0, .5, -1), rot={'torso': ((1, 0, 0), 8), 'cabeza': ((1, 0, 0), 12)})
EMPUJA = pz(brazo_L=(.62, -.20, .75), brazo_R=(-.62, -.20, .75), antebrazo_L=(-.05, -.15, 1), antebrazo_R=(.05, -.15, 1), mano_L=(.1, .2, 1), mano_R=(-.1, .2, 1), muslo_L=(.55, -.40, -.9), muslo_R=(-.55, -.40, -.9), pierna_L=(.02, .28, -1), pierna_R=(-.02, .28, -1), pie_L=(.5, -1, -.3), pie_R=(-.5, -1, -.3), curl=(.1, .1), rot={'cabeza': ((1, 0, 0), -14)})
TIRITA = pz(brazo_L=(.22, -.50, -.85), brazo_R=(-.22, -.50, -.85), antebrazo_L=(-.90, -.35, .35), antebrazo_R=(.90, -.45, .20), mano_L=(-1, .1, .3), mano_R=(1, .1, .2), muslo_L=(-.02, -.25, -1), muslo_R=(.02, -.25, -1), pierna_L=(.10, .28, -1), pierna_R=(-.10, .28, -1), pie_L=(-.3, -1, -.3), pie_R=(.3, -1, -.3), curl=(.7, .7), rot={'torso': ((1, 0, 0), 10), 'cabeza': ((1, 0, 0), -6)})
CADENAS = pz(brazo_L=(1, -.02, .28), brazo_R=(-1, -.02, .28), antebrazo_L=(.85, -.05, .55), antebrazo_R=(-.85, -.05, .55), mano_L=(.7, 0, .8), mano_R=(-.7, 0, .8), muslo_L=(.12, -.1, -1), muslo_R=(-.12, -.1, -1), curl=(.8, .8))
TRAGA = pz(brazo_L=(.34, -.10, -1), brazo_R=(-.34, -.10, -1), antebrazo_L=(.02, -.65, -.75), antebrazo_R=(-.02, -.65, -.75), mano_L=(-.2, -.8, -.4), mano_R=(.2, -.8, -.4), muslo_L=(.06, -.12, -1), muslo_R=(-.06, -.12, -1), pierna_L=(-.03, .14, -1), pierna_R=(.03, .14, -1), rot={'cabeza': ((1, 0, 0), -16)})
DONA = pz(brazo_L=(.30, -.80, -.45), antebrazo_L=(-.25, -1, .05), mano_L=(-.2, -1, -.2), brazo_R=(-.35, -.35, -.9), antebrazo_R=(.55, -.80, .10), mano_R=(.8, -.5, .1), muslo_L=(.15, -.05, -1), muslo_R=(-.15, -.05, -1), pierna_L=(.05, .05, -1), pierna_R=(-.05, .05, -1), curl=(.9, .7), rot={'cabeza': [((0, 1, 0), 10), ((1, 0, 0), 12)]})
CAE = pz(brazo_L=(.90, -.35, .60), antebrazo_L=(.55, -.55, .85), mano_L=(.3, -.5, .9), brazo_R=(-.95, -.25, .30), antebrazo_R=(-.55, -.60, .85), mano_R=(-.4, -.5, .9), muslo_L=(.45, -.85, -.35), pierna_L=(.20, -.30, -1), muslo_R=(-.35, -.35, -.85), pierna_R=(-.25, .55, -.8), curl=(.1, .1), rot={'cabeza': ((0, 1, 0), 12)})
CUBRE = pz(brazo_L=(.45, -.75, .30), brazo_R=(-.45, -.75, .15), antebrazo_L=(-.75, -.45, .65), antebrazo_R=(.75, -.50, .60), mano_L=(-.6, -.2, .8), mano_R=(.6, -.2, .8), muslo_L=(.45, -1, -.02), pierna_L=(.02, .02, -1), muslo_R=(-.35, .20, -.9), pierna_R=(-.05, 1, -.12), pie_R=(0, 1, -.35), curl=(1, 1), root=(0, 0, -.38))
RENDIDO = pz(brazo_L=(.55, .55, -.90), brazo_R=(-.55, .55, -.90), antebrazo_L=(.10, .10, -1), antebrazo_R=(-.10, .10, -1), mano_L=(.3, .7, -.4), mano_R=(-.3, .7, -.4), muslo_L=(.42, -.80, .75), muslo_R=(-.40, -1, .02), pierna_L=(.05, -.60, -.85), pierna_R=(-.22, -1, -.06), pie_L=(.2, -1, .2), pie_R=(-.3, -.6, .9), curl=(.2, .2), cola1=(0, .4, .2), rot={'torso': ((1, 0, 0), -12), 'cabeza': ((1, 0, 0), 12)})
RENDIDO['dirs'].update(cola1=(.8, .6, .05), cola2=(1, .4, .1)); SENTADO['dirs'].update(cola1=(.9, .3, .15), cola2=(1, .1, .3))


# ---------- utileria ----------
def cortina(name, x, y, z, c, a=1., v=(2.2, .16), escala=1.3, blanco=.62, curva=0.):
    """Agua o hielo en vertical: c = (hondo, medio, claro, espuma)."""
    s = P.NT(name); w = pos(s, 'xyz', (v[0], 1, v[1])); q = ruido(s, w, escala, 3, .55, .6); o = s.mix(s.step(q, .44, .012), lin(c[0]), lin(c[1])); o = s.mix(s.step(q, .54, .012), o, lin(c[2])); o = s.mix(s.step(q, blanco, .010), o, lin(c[3])); transparente(s, o, a)
    X = np.linspace(*x, 25); u = np.linspace(-1, 1, 25); return objeto(name, [(p, y + curva * t * t, h) for h in z for p, t in zip(X, u)], [(i, i + 1, i + 26, i + 25) for i in range(24)], s.m, th=0, fuera=False)


def bola(name, c, r, m, th=0, k=.86, n=18): return torno(name, [(max(.001, r * math.cos(rad(t))), r * k * math.sin(rad(t))) for t in np.linspace(-90, 90, 9)], m, c, th=th, n=n)
def bruma(pre, lista, m): return [bola(f'{pre}{i}', q[:3], q[3], m[i % len(m)]) for i, q in enumerate(lista)]


def columna(name, x, y, h, r, m, z=0., rota=False):
    """Columna dorica; rota = sin capitel y con el corte ladeado."""
    n = 32; q = np.arange(n) * 2 * math.pi / n; al = r * (1 - .07 * (np.arange(n) % 2)); V, F = [], []
    for i, (e, k) in enumerate(((0, 1.), (.5, .95), (1, .84))): V += [(x + a * k * math.cos(t), y + a * k * math.sin(t), z + .16 * r / .2 + h * e * (1 + (.10 * math.cos(t) if rota and i == 2 else 0))) for a, t in zip(al, q)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)] + [tuple(range(2 * n, 3 * n))]; objeto(name, V, F, m, th=.10 * r)
    caja(name + '_b', (x, y, z + .08 * r / .2), (r * 2.5, r * 2.5, .16 * r / .2), m, .01, th=.08 * r)
    if not rota: t = z + h + .16 * r / .2; torno(name + '_c', [(r * .86, 0), (r * 1.25, .20 * r / .2)], m, (x, y, t), n=20, th=.08 * r); caja(name + '_a', (x, y, t + .26 * r / .2), (r * 2.8, r * 2.8, .13 * r / .2), m, .01, th=.08 * r)


def templo(pre, x, y, z, k, m, n=6, sombra=None):
    """Templo griego de frente: escalones, columnas y fronton."""
    w = 3.2 * k; [caja(f'{pre}e{i}', (x, y, z + .10 * k * (i + .5)), (w * (1.24 - .08 * i), 2 * k, .10 * k), m, .01, th=.012 * k) for i in range(3)]; b = z + .30 * k; caja(pre + 'int', (x, y + .5 * k, b + .85 * k), (w * .96, .3, 1.7 * k), sombra or m, 0, th=0)
    [columna(f'{pre}c{i}', x + w * (-.46 + .92 * i / (n - 1)), y - .7 * k, 1.36 * k, .13 * k, m, b) for i in range(n)]; t = b + 1.36 * k + .33 * k; caja(pre + 'arq', (x, y, t + .12 * k), (w * 1.12, 2 * k, .26 * k), m, .01, th=.012 * k)
    a, e = t + .25 * k, w * .60; objeto(pre + 'fr', [(x - e, y - 1.05 * k, a), (x + e, y - 1.05 * k, a), (x, y - 1.05 * k, a + .62 * k), (x - e, y + k, a), (x + e, y + k, a), (x, y + k, a + .62 * k)], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m, th=.014 * k)


def estrellas(im, n=260, c=(236, 240, 255), seed=4, y1=1.):
    d = ImageDraw.Draw(im); g = np.random.default_rng(seed); W, H = im.size
    for _ in range(n):
        x, y, r = g.uniform(0, W), g.uniform(0, H * y1), g.choice([1.2, 1.6, 2.2, 3.4], p=[.4, .3, .2, .1]); d.ellipse([x - r, y - r, x + r, y + r], fill=(*c, 255))
        if r > 3: d.line([x - 11, y, x + 11, y], fill=(*c, 255), width=2); d.line([x, y - 11, x, y + 11], fill=(*c, 255), width=2)


def chancla(c, Rm, k=1.):
    m = M('chancla', (34, 34, 42), niebla=False); c = np.array(c, float); g = lambda *q: c + Rm @ (np.array(q) * k); caja('chan', c, (.115 * k, .29 * k, .036 * k), m, .012, Rm); tubo('chan_t', [g(*q) for q in ((-.058, -.05, .015), (-.034, -.05, .080), (.034, -.05, .080), (.058, -.05, .015))], .022 * k, m)


def flores(pre, zona, n, cols, r=(.035, .075), seed=1, libre=lambda x, y: False, z=lambda x, y: 0 * x):
    """Prado de flores de cinco petalos, cada color en una sola malla."""
    g = np.random.default_rng(seed); K = [([], []) for _ in cols]; ce = ([], [])
    for _ in range(n):
        x, y = g.uniform(*zona[:2]), zona[2] + (zona[3] - zona[2]) * g.uniform() ** 1.5
        if libre(x, y): continue
        k = g.uniform(*r) * (1 + max(0, y) * .05); h = float(z(x, y)) + g.uniform(.05, .20); i = g.integers(len(cols)); V, F = K[i]; n_ = np.array([g.uniform(-.4, .4), -1, g.uniform(.5, 1.3)]); n_ /= np.linalg.norm(n_); a = np.cross(n_, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(a, n_); c = np.array([x, y, h]); t0 = g.uniform(0, 1.2)
        for j in range(5): t = t0 + j * 2 * math.pi / 5; u = math.cos(t) * a + math.sin(t) * b; w = -math.sin(t) * a + math.cos(t) * b; s = len(V); V += [c, c + (u * .55 + w * .40) * k, c + (u * 1.0 + w * .22) * k, c + (u * 1.0 - w * .22) * k, c + (u * .55 - w * .40) * k]; F.append((s, s + 1, s + 2, s + 3, s + 4))
        V, F = ce; s = len(V); V += [c + n_ * .006 + (math.cos(t) * a + math.sin(t) * b) * k * .26 for t in np.arange(6) * math.pi / 3]; F.append(tuple(range(s, s + 6)))
    for i, ((V, F), c) in enumerate(zip(K, cols)):
        if V: objeto(f'{pre}{i}', V, F, M(f'{pre}{i}', c, tono=False), th=0, fuera=False)
    objeto(pre + 'c', *ce, M(pre + 'c', (250, 196, 70), tono=False), th=0, fuera=False)


def rayo2d(name, y, pts, col, a=1.):
    """Mancha de luz plana paralela a la camara: pts = [(x, z)]."""
    s = P.NT(name); transparente(s, lin(col), a); return objeto(name, [(u, y, v) for u, v in pts], [tuple(range(len(pts)))], s.m, th=0, fuera=False)


def grietas(pre, c, n, largo, w, m, ax=((1, 0, 0), (0, 0, 1)), seed=3):
    g = np.random.default_rng(seed); c, a, b = (np.array(q, float) for q in (c, *ax))
    for i in range(n):
        t = i * 2 * math.pi / n + g.uniform(-.25, .25); q = [np.zeros(2)]; k = g.integers(4, 7)
        for _ in range(k): t += g.uniform(-.55, .55); q.append(q[-1] + largo * g.uniform(.6, 1.3) / k * np.array([math.cos(t), math.sin(t)]))
        V = []
        for j, p in enumerate(q): d = np.array([-math.sin(t), math.cos(t)]) * w * (1 - j / k); V += [c + a * (p + d)[0] + b * (p + d)[1], c + a * (p - d)[0] + b * (p - d)[1]]
        objeto(f'{pre}{i}', V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(k)], m, th=0, fuera=False)


# ---------- 0. la sala ----------
def sala(act):
    ambiente((66, 60, 118), 12, 50, (112, 108, 176), (176, 174, 222), 2.2, (238, 240, 255)); suelo('piso', (-3, 3), (-7, 3), 0, M('piso', ladrillo('xy', 1.6, .19, .006, (150, 104, 92), (134, 92, 86), (84, 56, 66)))); pared('fondo', (-3, 2.2), (3, 2.2), 0, 5.4, M('fondo', (112, 116, 172)), [(1.75, 3.45, 2.35, 4.15)]); pared('zoc', (-3, 2.19), (3, 2.19), 0, .22, M('zoc', (206, 204, 226)))
    im = degradado(700, 800, [(0, (14, 20, 62)), (1, (52, 66, 138))]); estrellas(im, 60); d = ImageDraw.Draw(im); S = [(150, 420), (270, 330), (390, 350), (500, 300), (590, 350), (520, 420), (400, 440), (380, 240), (300, 500), (110, 330), (150, 420)]; T = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 1), (2, 7), (7, 3), (6, 8), (0, 9)]      # la constelacion que no existe
    [d.line([S[a], S[b]], fill=(150, 196, 255, 255), width=4) for a, b in T]; [d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 255, 255, 255)) for x, y in S]; lona('vent', im, (-.40, 2.6, 3.25), 2.2, 2.3)
    ma = M('marco', (214, 210, 234)); [caja(f'ma{i}', c, t, ma) for i, (c, t) in enumerate((((-.40, 2.17, 2.32), (1.86, .16, .09)), ((-.40, 2.17, 4.18), (1.86, .12, .09)), ((-1.28, 2.17, 3.25), (.09, .12, 1.9)), ((.48, 2.17, 3.25), (.09, .12, 1.9)), ((-.40, 2.17, 3.25), (.05, .08, 1.86))))]
    def f(d, w, h): d.rectangle([0, 0, w, h], fill=(24, 30, 74, 255), outline=(232, 190, 92, 255), width=26); c = w / 2; [d.ellipse([c - r, h * .44 - r, c + r, h * .44 + r], outline=(232, 190, 92, 255), width=8) for r in (w * .36, w * .25)]; [d.line([c + w * .25 * math.cos(t), h * .44 + w * .25 * math.sin(t), c + w * .36 * math.cos(t), h * .44 + w * .36 * math.sin(t)], fill=(232, 190, 92, 255), width=8) for t in np.arange(12) * math.pi / 6]; [d.ellipse([c + w * .305 * math.cos(t) - 14, h * .44 + w * .305 * math.sin(t) - 14, c + w * .305 * math.cos(t) + 14, h * .44 + w * .305 * math.sin(t) + 14], fill=(255, 236, 170, 255)) for t in (np.arange(12) + .5) * math.pi / 6]; d.text((c, h * .89), '88 CONSTELACIONES', font=R.F(w * .075), fill=(255, 236, 170, 255), anchor='mm')
    R.cartel('poster', (1.02, 2.15, 3.05), .82, 1.10, f)
    so, s2 = M('sofa', (206, 92, 84)), M('sofa2', (226, 116, 98)); caja('s_base', (0, .62, .24), (2.05, .95, .36), so, .06); caja('s_resp', (0, 1.06, .74), (2.05, .30, .86), so, .11); [caja(f's_br{s}', (s * 1.06, .58, .42), (.26, 1.0, .66), so, .10) for s in (-1, 1)]; [caja(f's_co{s}', (s * .46, .50, .46), (.90, .84, .16), s2, .06) for s in (-1, 1)];
    md = M('mesa', manchas((176, 118, 78), (158, 102, 70), 1.6, .5, (1, 7, 1))); caja('mesa', (.62, -.95, .36), (.82, .50, .05), md); [caja(f'mp{i}', (.62 + a * .36, -.95 + b * .2, .17), (.05, .05, .34), md) for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]; torno('bol', [(.06, 0), (.15, .09), (.16, .10)], M('bol', (92, 186, 206)), (.50, -.95, .385)); g = np.random.default_rng(3); pa = M('papa', (252, 208, 96)); [bola(f'pa{i}', (.50 + g.uniform(-.09, .09), -.95 + g.uniform(-.09, .09), .485 + g.uniform(0, .04)), .045, pa, .003, .35, 8) for i in range(16)]; cil('lata', (.83, -.98, .385), (.83, -.98, .53), .035, M('lata', (226, 62, 66)), n=16)
    caja('alfom', (0, -.55, .006), (2.7, 2.1, .012), M('alfom', (92, 112, 178)), 0, th=0); halo('tele', (-1.2, -1.4, 1.0), 2.4, (130, 190, 255), .14); haz('tele_h', [(-2.6, -2.2, 2.9), (-2.6, -2.2, 1.0), (.9, -.2, 2.6), (.9, -.2, .1)], (150, 206, 255), .13)
    r = actor('civil', (-.42, .40), 8, SENTADO, 'feliz', piso=False, z=.06); c, _ = E.en_mano(r); bola('papita', c + [.02, -.05, .02], .045, pa, .003, .35, 8); return (0, -5.9, 1.65), (0, .3, 1.62), 33


# ---------- 1. el acantilado del Santuario ----------
def santuario(act):
    ambiente((196, 224, 244), 16, 90, (112, 98, 168), (206, 194, 214), 9, (255, 250, 240)); R.cielo([(0, (32, 104, 204)), (.45, (86, 170, 236)), (.68, (196, 232, 248)), (1, (214, 240, 248))], ((.30, .44, .22), (.72, .52, .24), (.44, .62, .18)))
    agua('mar', (-60, 60), (4, 66), -9, ((34, 104, 176), (54, 134, 196), (92, 176, 214), (240, 252, 255)), 1., (.35, 1.2), .5, .68); ro = M('roca_s', manchas((224, 196, 164), (196, 160, 142), .5, .52, (1, 1, 1.8), (.55, .018), (240, 218, 184))); ma = M('marmol', (246, 240, 226)); so = M('marmol_s', (128, 112, 150)); ve = M('mata_s', manchas((124, 156, 96), (98, 132, 88), 1, .5))
    # la colina de las doce casas
    for i, (x, z, rr, h) in enumerate(((3.6, -8.5, 9, 6.2), (4.6, -3.6, 6.4, 5.0), (3.4, .2, 4.4, 3.8), (4.4, 3.0, 3., 3.2))): roca(f'col{i}', (x, 30 + i * .8, z + h * .3), (rr, 5, h), ro, 40 + i, 30, .05)
    for i, (x, y, z, k) in enumerate(((1.2, 24.4, -2.6, .80), (3.9, 25.0, -.3, .74), (1.9, 26.0, 2.1, .66), (4.4, 26.8, 4.2, .60), (3.5, 28.0, 6.5, .95))): templo(f't{i}', x, y, z, k, ma, 6 if i < 4 else 8, so)
    q = [(1.2, -2.6), (3.9, -.3), (1.9, 2.1), (4.4, 4.2), (3.5, 6.5)]
    for i, ((a, b), (c, d)) in enumerate(zip(q, q[1:])): [caja(f'es{i}{j}', (a + (c - a) * t, 23.9 + i * .5, b + (d - b) * t - .10), (.62, .5, .16), ma, .0, th=.01) for j, t in enumerate(np.linspace(.16, .84, 9))]
    # la losa de la que cuelga
    co = [(-4.5, 2.97), (.86, 2.97), (1.02, 2.88), (.92, 2.74), (.40, 2.66), (-.10, 2.44), (-.55, 2.40), (-.95, 2.10), (-1.25, 1.62), (-1.62, 1.40), (-1.85, .70), (-2.3, .30), (-2.6, -1.6), (-4.5, -2.4)]; n = len(co)
    objeto('losa', [(x, y, z) for y in (.36, 2.4) for i, (x, z) in enumerate(co)], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M('losa', manchas((224, 196, 164), (196, 160, 142), .8, .52, (1, 1, 1.8), None, (240, 218, 184))), th=.02)
    [roca(f'lo{i}', (x, .42, z), (k, .16, k * .7), ro, 50 + i, 20, .012, base=False) for i, (x, z, k) in enumerate(((-1.35, 2.35, .42), (-2.0, 1.75, .5), (-.75, 2.68, .20), (-2.2, .75, .4), (.55, 2.80, .13)))]; hierba('hs', (-2.6, -.25, .5, 1.6), 70, [ve, M('mata_s2', (156, 182, 106), tono=False)], (.08, .22), 3, z=lambda x, y: 2.97 + 0 * x)
    actor('aprendiz', (.18, .30), 0, CUELGA, 'dolor', z=3.50, piso=False, rot=Matrix.Rotation(rad(180), 3, 'Y')); chancla((.72, -.2, .48), giro((0, 1, 0), 40) @ giro((1, 0, 0), 60)); return (.15, -7.2, 1.95), (.15, .3, 1.95), 32


# ---------- 2. la cascada de Rozan ----------
def rozan(act):
    ambiente((206, 236, 226), 12, 46, (76, 96, 150), (168, 196, 206), 7, (244, 255, 250)); R.cielo([(0, (70, 150, 190)), (.45, (150, 206, 214)), (.7, (234, 246, 226)), (1, (234, 246, 226))], ((.30, .50, .24), (.72, .46, .22)), y=60)
    r1 = M('pico', manchas((112, 160, 132), (82, 128, 124), .5, .5, (1, 1, .35))); g = np.random.default_rng(6)
    for i, (x, y, w, h) in enumerate(((-9, 38, 3.4, 17), (9.5, 40, 3.6, 20), (-14, 44, 4, 22), (4.8, 46, 2.6, 25), (-4.6, 48, 2.8, 23))): torno(f'pk{i}', [(w * 1.2, -2), (w, h * .3), (w * .86, h * .62), (w * .55, h * .88), (w * .16, h)], r1, (x, y, 0), n=9, suave=False, th=.05)
    r = M('roca_z', manchas((150, 158, 164), (118, 126, 146), .8, .5, (1, 1, 1.5), (.8, .016), (122, 164, 108))); [roca(f'pz{i}', c, k, r, 60 + i, 34, .03) for i, (c, k) in enumerate((((-4.3, 6.4, 4.0), (2.7, 2.4, 8.5)), ((4.4, 6.6, 3.6), (2.8, 2.4, 7.6)), ((0, 8.8, 5.4), (4.5, 2, 5.6))))]
    c = ((70, 150, 200), (118, 192, 222), (176, 226, 240), (250, 255, 255)); cortina('cas', (-1.9, 1.9), 4.6, (-.3, 10.6), c, 1., (2.4, .14), 1.2, .60, .5); cortina('cas2', (-1.45, 1.35), 4.2, (-.3, 10.4), c, .45, (3.4, .20), 1.4, .58, .5)
    agua('poza', (-8, 8), (-9, 8), -.10, ((58, 150, 176), (86, 184, 200), (140, 220, 222), (245, 255, 252)), .90, (.8, .6), 1.0, .66); suelo('lecho', (-8, 8), (-9, 9), -.8, M('lecho', (60, 120, 140)), 1); es = luz('esp', (248, 255, 254)); lz = luz('esp2', (206, 238, 244))
    bruma('br', [(g.uniform(-2.2, 2.2), 3.6 + g.uniform(-.3, .3), g.uniform(-.1, .75) * (1 - .1), g.uniform(.25, .55)) for _ in range(26)], [es, lz]); [roca(f'rz{i}', q[:3], (q[3], q[3] * .8, q[3] * .6), r, 83 + i, 30, .014) for i, q in enumerate(((0, .55, -.02, .85), (-1.9, 1.4, 0, .55), (2.1, .9, 0, .6), (-1.35, -1.6, -.06, .3), (1.5, -1.3, -.08, .34)))]; [ondas(f'oz{i}', (x, y, -.085), (k, k * 1.25), es, .03, .8) for i, (x, y, k) in enumerate(((0, .55, .98), (-1.9, 1.4, .64), (2.1, .9, .7), (-1.35, -1.6, .34), (1.5, -1.3, .38)))]
    for v in bpy.data.objects['rz0'].data.vertices: v.co.z = min(v.co.z, .36)                       # cima plana para los pies
    # el chorro que le cae y el que sube
    cortina('cho', (-.50, .50), .72, (1.9, 8.5), c, .92, (4.2, .22), 1.5, .56); bruma('sal', [(.62 * math.cos(t) * (1 + .25 * (i % 3)), .55, 1.98 + .22 * math.sin(t) + .10 * (i % 2), .13 + .05 * (i % 3)) for i, t in enumerate(np.linspace(0, math.pi, 17))], [es, lz]); go = luz('gota_z', (232, 250, 255)); [bola(f'gz{i}', (s * g.uniform(.6, 1.25), .2, g.uniform(.5, 2.4)), g.uniform(.015, .04), go, .003, 1.3, 8) for i in range(22) for s in (-1, 1)]
    pi = R.copas(((64, 128, 92), (46, 104, 84)), ((86, 148, 98), (62, 120, 88))); [R.arbol(i, x, y, k, pi, R.tronco()[0], z) for i, (x, y, z, k) in enumerate(((-2.5, 5.2, 3.6, .5), (2.7, 5.0, 3.3, .55), (-3.0, 4.6, .3, .7), (3.1, 4.2, .2, .7)))]
    actor('aprendiz', (0, .45), 0, EMPUJA, 'dolor', z=.36); return (0, -6.8, 1.45), (0, .5, 1.95), 32


# ---------- 3. el muro de hielo eterno ----------
def siberia(act):
    ambiente((158, 200, 236), 10, 60, (92, 104, 182), (174, 190, 230), 7, (222, 236, 255))
    def aurora(im):
        estrellas(im, 200, y1=.6)
        for k, (c, y0) in enumerate((((120, 255, 206), 620), ((150, 200, 255), 760), ((206, 160, 255), 540))):
            o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o)
            for x in range(0, im.width, 7): y = y0 + 90 * math.sin(x / 190 + k * 2) + 40 * math.sin(x / 71 + k); [d.rectangle([x, y - 36 * j, x + 7, y - 36 * (j - 1)], fill=(*c, max(0, 120 - 15 * j))) for j in range(1, 9)]
            im.alpha_composite(o)
    R.cielo([(0, (14, 26, 78)), (.45, (34, 70, 140)), (.7, (120, 172, 220)), (1, (150, 196, 232))], extra=aurora); lona('msi', sierra(1400, 400, [(0, .5), (.2, .8), (.4, .4), (.6, .7), (.8, .9), (1, .5)], ((206, 226, 246), (136, 164, 212)), 3), (0, 50, 4), 52, 14)
    ni = M('nieve', manchas((240, 248, 255), (214, 230, 250), .5, .5, (1, .4, 1))); al = lambda x, y: .10 * np.sin(x * .8 + 1) * np.sin(y * .6) * np.clip((np.hypot(x, y) - 1.2) / 3, 0, 1); suelo('nieve', (-24, 24), (-9, 50), 0, ni, 90, al)
    s = P.NT('hielo'); v = pos(s, 'xyz', (1, 1, .35)); q = ruido(s, v, 1.1, 3, .5, .9); o = s.mix(s.step(q, .42, .012), lin((74, 142, 214)), lin((118, 188, 236))); o = s.mix(s.step(q, .55, .012), o, lin((170, 222, 248))); o = s.mix(s.step(q, .64, .010), o, lin((232, 250, 255))); e = s.n('ShaderNodeEmission'); u = s.n('ShaderNodeOutputMaterial'); s.l(o, e.inputs[0]); s.l(e.outputs[0], u.inputs[0]); hi = s.m; h2 = M('hielo_c', manchas((150, 208, 244), (108, 170, 228), 1.2, .5, (1, 1, .5), None, (222, 244, 255)))
    # el puno toca el muro, que se va en diagonal hacia el fondo
    pu = {**TB.GUARDIA, 'dirs': {**TB.GUARDIA['dirs'], **D(brazo_L=(.10, -1, .02), antebrazo_L=(.02, -1, .02), mano_L=(0, -1, 0), brazo_R=(-.40, .35, -.8), antebrazo_R=(.35, -.65, .75), mano_R=(.4, -.5, .8))}}
    r = actor('aprendiz', (-.42, -.10), 72, pu, 'dolor'); c, _ = E.en_mano(r, 'L'); Rm = giro((0, 0, 1), -56); g = np.random.default_rng(5); ax, n = Rm @ np.array([1., 0, 0]), Rm @ np.array([0, -1., 0]); p0 = np.array([c[0], c[1], 0]) - n * .015
    for i, (a, b, w, h) in enumerate(((-.15, 0, 2.2, 7.4), (2.05, .10, 2.2, 8.4), (-2.3, .12, 2.1, 6.4), (-4.4, .02, 2.1, 5.2), (-6.5, .2, 2.1, 4.4))): caja(f'mu{i}', p0 + ax * a - n * (.8 + b) + [0, 0, h / 2 - .2], (w, 1.6, h), hi, .10, Rm, .02)
    for i in range(15): a = g.uniform(-6, -1.1) if i < 11 else g.uniform(.5, 1.4); k = g.uniform(.14, .40) * (1 if i < 11 else .6); torno(f'ca{i}', [(k * .55, -.1), (k * .5, k * .9), (.01, k * 2.6)], h2, p0 + ax * a + n * .12, n * g.uniform(.1, .4) + ax * g.uniform(-.3, .3) + [0, 0, 1], 6, False, .012)
    ce = np.array([c[0], c[1], c[2]]) - n * .010; grietas('gh', ce, 10, .70, .020, luz('gri_h', (28, 62, 140)), (ax, (0, 0, 1))); halo('fr', ce + [0, .02, 0], .42, (240, 252, 255), .7)
    [bola(f'va{i}', (.02 + .10 * i, -.55 - .03 * i, 1.70 + .045 * i), .030 + .018 * i, luz(f'va{i}', (226, 240, 255)), 0) for i in range(4)]
    co = M('copo', (255, 255, 255), tono=False, niebla=False); [bola(f'cp{i}', (g.uniform(-2.6, 2.6), g.uniform(-3, 4), g.uniform(.1, 4.6)), g.uniform(.010, .026), co, 0, 1, 7) for i in range(110)]; return (-.05, -6.6, 1.35), (-.02, .2, 1.70), 33


# ---------- 4. la isla de Andromeda ----------
def andromeda(act):
    ambiente((74, 92, 140), 10, 60, (70, 66, 132), (136, 134, 184), 6, (206, 212, 246))
    def rayos(im):
        d = ImageDraw.Draw(im); g = np.random.default_rng(9)
        for x, y in ((420, 520), (1020, 640)):
            p = [(x, y)]; [p.append((p[-1][0] + g.uniform(-60, 60), p[-1][1] + g.uniform(40, 80))) for _ in range(9)]; d.line(p, fill=(226, 226, 255, 255), width=9, joint='curve'); q = [p[4]]; [q.append((q[-1][0] + g.uniform(10, 70), q[-1][1] + g.uniform(30, 60))) for _ in range(4)]; d.line(q, fill=(200, 206, 255, 255), width=5)
    R.cielo([(0, (24, 24, 62)), (.45, (50, 58, 112)), (.68, (112, 128, 172)), (1, (112, 128, 172))], ((.30, .40, .34), (.74, .36, .34), (.52, .47, .30), (.22, .56, .26), (.80, .57, .26)), ((112, 116, 160), (78, 82, 130), (52, 54, 100)), extra=rayos, seed=6)
    ag = ((26, 62, 116), (42, 88, 142), (78, 130, 172), (226, 240, 250)); agua('mar', (-40, 40), (-9, 60), 1.0, ag, .90, (.6, 1.3), .8, .66); suelo('fondo', (-40, 40), (-9, 60), -.6, M('fondo', (20, 44, 92)), 1)
    ro = M('roca_a', manchas((142, 128, 146), (108, 96, 126), .9, .5, (1, 1, 1.5), (.9, .017), (172, 156, 166))); es = luz('esp_a', (232, 242, 252)); mt = AR.metal('cad_m', AR.ACERO)
    for s, x, h, k in ((-1, -1.62, 2.75, 3), (1, 1.66, 3.05, 8)): roca(f'pil{s}', (x, .9, h * .42), (.62, .62, h * .62), ro, k, 34, .02); bruma(f'ep{s}', [(x + .68 * math.cos(t), .9 + .66 * math.sin(t), 1.02, .09 + .05 * (i % 3)) for i, t in enumerate(np.linspace(math.pi, 2 * math.pi, 9))], [es])
    roca('isla', (6.8, 24, 1.8), (6, 4, 5), ro, 20, 34, .05); roca('isla2', (-8, 30, 1.6), (4.6, 4, 7), ro, 23, 34, .05)
    r = actor('aprendiz', (0, .15), 0, CADENAS, 'susto', z=.02); w = r.matrix_world; bpy.context.view_layer.update()
    for q, s in (('L', 1), ('R', -1)): a = np.array(w @ r.pose.bones[f'mano.{q}'].head); b = np.array((s * 1.18, .55, 2.25)); cadena(f'cad{q}', [a, (a + b) / 2 - [0, 0, .06], b], mt, .10, .014); torno(f'gri{q}', [(.052, -.03), (.058, 0), (.052, .03)], mt, a, np.array(w.to_3x3() @ (r.pose.bones[f'antebrazo.{q}'].tail - r.pose.bones[f'antebrazo.{q}'].head)), 18)
    cadena('cadp', [(-1.15, .40, 1.9), (-.5, .0, 1.18), (.0, -.02, 1.08), (.5, .0, 1.18), (1.2, .40, 1.9)], mt, .10, .014); ondas('oc', (0, .10, 1.012), (.36, .50, .68), es, .020, .75)
    # un tiburon de verdad viene a saludar a la familia
    gr = M('tib_v', manchas((112, 134, 160), (88, 108, 140), 3, .5), niebla=False); al = [(0, 0), (.10, .20), (.24, .36), (.40, .44), (.36, .30), (.38, .14), (.46, 0)]; F0 = lambda x, y, k, s: objeto(f'al{x}', [(x + s * u * k, y - .02 * e, 1.0 + v * k) for e in (0, 1) for u, v in al], [tuple(range(7)), tuple(range(13, 6, -1))] + [(i, i + 1, i + 8, i + 7) for i in range(6)], gr, th=.012)
    F0(.42, -1.35, .92, 1); ondas('ot', (.66, -1.35, 1.012), (.30, .42), es, .022, .5); bruma('et', [(.38 + .10 * i, -1.42, 1.01, .035 + .012 * (i % 2)) for i in range(6)], [es]); lz = luz('llu', (190, 206, 240)); g = np.random.default_rng(2)
    V, Fz = [], []
    for i in range(170): x, y, z = g.uniform(-3, 3), g.uniform(-3, 5), g.uniform(1, 5.4); n = len(V); V += [(x, y, z), (x + .005, y, z), (x - .045, y, z - .24)]; Fz.append((n, n + 1, n + 2))
    objeto('lluvia', V, Fz, lz, th=0, fuera=False); return (0, -6.2, 1.95), (0, .3, 1.95), 32


# ---------- 5. la isla de la Reina Muerte ----------
def reina(act):
    ambiente((206, 84, 52), 10, 60, (104, 50, 96), (196, 120, 136), 7, (255, 226, 200))
    R.cielo([(0, (54, 16, 40)), (.40, (138, 36, 42)), (.65, (238, 112, 52)), (1, (252, 170, 84))], ((.30, .36, .34), (.74, .40, .34), (.5, .30, .3)), ((170, 74, 66), (120, 44, 58), (76, 26, 50)), seed=7)
    la = lambda n: (lambda s: (lambda v: (lambda q: transparente(s, s.mix(s.step(q, .60, .012), s.mix(s.step(q, .48, .012), lin((214, 48, 22)), lin((255, 126, 30))), lin((255, 226, 112))), 1.))(ruido(s, v, 1.3, 2.5, .5, 1.2)))(pos(s, 'xyz', (1, .5, .4))))(P.NT(n)); lava = la('lava'); suelo('lava', (-40, 40), (-9, 60), -.16, lava, 1)
    ro = M('roca_v', manchas((104, 74, 88), (74, 50, 72), .8, .5, (1, 1, 1.4), (.8, .018), (138, 96, 98)))
    torno('volcan', [(17, -1), (11, 4), (6.4, 10), (3.0, 16), (2.3, 16.2)], ro, (-2.5, 46, 0), n=22, suave=False, th=.08); torno('crat', [(2.4, 0), (2.1, .5), (1.0, 1.6)], luz('crat', (255, 170, 60)), (-2.5, 45.6, 16), n=16, th=0); halo('crh', (-2.5, 40, 16.8), 7, (255, 150, 50), .75)
    for i, (x0, dx, w) in enumerate(((-2.6, -.4, .9), (-1.8, 2.4, .6))): z = np.linspace(16, 0, 14); t = 1 - z / 16; X = x0 + dx * t + .5 * np.sin(t * 9 + i); Y = 46 - np.interp(z, [0, 4, 10, 16], [16, 11.2, 6.7, 3.3]) - .25; objeto(f'rio{i}', [q for x, y, h, k in zip(X, Y, z, t) for q in ((x - w * (.3 + k), y, h), (x + w * (.3 + k), y, h))], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(13)], lava, th=0, fuera=False)
    g = np.random.default_rng(8); hu = [M('humo1', (112, 48, 60), tono=False, niebla=False), M('humo2', (150, 66, 62), tono=False, niebla=False)]; bruma('hu', [(-2.5 + g.normal() * (1 + .32 * i), 47 + .2 * i, 18 + i * .85, 1.7 + .22 * i) for i in range(16)], hu)
    roca('plaza', (0, .5, -.22), (1.95, 1.55, .42), ro, 31, 44, .02, .012); [roca(f'rv{i}', q[:3], (q[3], q[3] * .8, q[3] * q[4]), ro, 90 + i, 24, .016) for i, q in enumerate(((-3.0, 4.2, .3, .9, 2.4), (3.2, 5.0, .3, 1.0, 3.0), (-2.2, -1.2, -.1, .4, .8), (2.1, -.9, -.1, .36, .9), (-4.6, 9, .5, 1.4, 3.2), (5.4, 11, .5, 1.6, 3.4), (1.5, 8, 0, .8, .9)))]
    p = {**EMPUJA, 'dirs': {**EMPUJA['dirs'], **D(brazo_L=(.62, -.12, .70), brazo_R=(-.62, -.12, .70), antebrazo_L=(.02, -.10, 1), antebrazo_R=(-.02, -.10, 1))}, 'rot': {'cabeza': ((1, 0, 0), -6)}}
    r = actor('aprendiz', (0, .20), 0, p, 'cansado', z=.02); c = np.mean([E.en_mano(r, q)[0] for q in 'LR'], 0); roca('pena', c + [0, .05, .62], (1.02, .74, .74), M('roca_v2', manchas((156, 112, 110), (120, 80, 96), .9, .5, (1, 1, 1.4), (1.0, .018), (188, 138, 122))), 14, 30, .02, base=False)
    ch = luz('chispa', (255, 214, 110)); [bola(f'chi{i}', (g.uniform(-2.2, 2.2), g.uniform(-2, 4), g.uniform(0, 4.6)), g.uniform(.008, .022), ch, 0, 1.4, 7) for i in range(80)]; halo('cal', (0, 3.0, .2), 3.2, (255, 170, 70), .5); go = R.gotas(6)
    for i, o in enumerate(go): t = i * math.pi / 5; o.location = (.34 * math.cos(t) * 1.1, -.35, r.location.z + 1.50 + .22 * math.sin(t))
    ne = M('derrite', (34, 34, 42), niebla=False); [bola(f'de{s}', (s * .43 + .02, .02, .085), .17, ne, .004, .10) for s in (-1, 1)]; return (0, -6.7, 1.55), (0, .5, 1.85), 32


# ---------- 6. el coliseo: Cassios ----------
def coliseo(act):
    ambiente((250, 226, 184), 14, 60, (118, 92, 158), (212, 184, 200), 9, (255, 248, 234)); R.cielo([(0, (40, 118, 206)), (.45, (108, 184, 232)), (.72, (244, 238, 214)), (1, (244, 238, 214))], ((.30, .46, .22), (.70, .42, .24), (.5, .56, .2)))
    ar = M('arena', manchas((240, 210, 158), (224, 188, 138), .7, .5, (1, .6, 1))); suelo('arena', (-16, 16), (-9, 16), 0, ar, 1); pi = M('grada', manchas((234, 214, 180), (214, 188, 160), .5, .5)); cx, cy = 0, 4.
    for i in range(7): q = np.linspace(rad(-20), rad(200), 60); r0, h = 9 + i * 1.05, 1.5 + i * .62; objeto(f'gr{i}', [(cx + r * math.cos(t), cy + r * math.sin(t), z) for t in q for r, z in ((r0, h - (1.5 if i == 0 else .62)), (r0, h), (r0 + 1.05, h))], [(3 * j + k, 3 * j + k + 1, 3 * j + k + 4, 3 * j + k + 3) for j in range(59) for k in (0, 1)], pi, th=0)
    ma = M('marmol', (248, 240, 222)); [columna(f'co{i}', cx + 16.8 * math.cos(t), cy + 16.8 * math.sin(t), 3.8, .42, ma, 5.2, rota=i in (3, 8)) for i, t in enumerate(np.linspace(rad(25), rad(155), 12))]
    g = np.random.default_rng(4); pb = [M(f'pub{i}', c, tono=False) for i, c in enumerate(((150, 96, 118), (178, 124, 122), (120, 88, 134)))]
    for i in range(120): k = g.integers(1, 7); t = rad(g.uniform(25, 155)); r = 9 + k * 1.05 + .5; x, y, z = cx + r * math.cos(t), cy + r * math.sin(t), 1.5 + k * .62; m = pb[i % 3]; torno(f'pu{i}', [(.24, 0), (.20, .5), (.10, .62)], m, (x, y, z), n=8, th=0); bola(f'pc{i}', (x, y, z + .74), .15, m, 0, 1.1, 8)
    [caja(f'pe{i}', (-.15, 6.4, z), t, ma, .02) for i, (z, t) in enumerate(((.12, (2.3, 1.8, .24)), (.36, (1.8, 1.4, .24))))]; suelta(AR.caja(False), (-.15, 6.3, .48), 20, 0, 1.35); halo('hc', (-.15, 6.9, 1.0), 2.0, (170, 220, 255), .75); [rayo2d(f'rc{i}', 7.0, [(-.15 + .12 * math.cos(t), 1.0 + .12 * math.sin(t)), (-.15 + 2.6 * math.cos(t - .05), 1.0 + 2.6 * math.sin(t - .05)), (-.15 + 2.6 * math.cos(t + .05), 1.0 + 2.6 * math.sin(t + .05))], (220, 242, 255), .55) for i, t in enumerate(np.linspace(.15, math.pi - .15, 9))]
    actor('aprendiz', (-.66, .75), 14, TRAGA, 'susto')
    # Cassios, de espaldas y a contraluz
    c = trae(os.path.join(AQUI, '..', 'entrenamiento-100-dias', 'entrega', 'jonathan.blend')); P.pose(c, dirs=D(brazo_L=(.75, .02, -.9), brazo_R=(-.75, .02, -.9), antebrazo_L=(.30, -.35, -1), antebrazo_R=(-.30, -.35, -1), mano_L=(0, -.2, -1), mano_R=(0, -.2, -1), muslo_L=(.20, -.02, -1), muslo_R=(-.20, .02, -1), pierna_L=(.08, .05, -1), pierna_R=(-.08, .05, -1)), curl=(1, 1)); c.scale = (1.42,) * 3; c.rotation_euler = (0, 0, rad(172)); c.location = (.80, -.95, 0)
    for o in c.children: o.hide_render = any(k in o.name for k in ('pelo', 'tachas', 'vuelta', 'trazos', 'hombrera', 'reborde', 'vuelo', 'casco'))
    for o in c.children:                                                                   # espalda ancha y cadera estrecha
        v = np.empty(3 * len(o.data.vertices)); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[:, 0] += np.clip(v[:, 0], -.24, .24) * np.where(np.abs(v[:, 0]) > .32, .24, np.interp(v[:, 2], [.5, .9, 1.15, 1.35, 1.55, 1.70, 1.76], [0, -.16, -.10, .10, .24, .15, 0])); o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    q = [(math.cos(t), math.sin(t)) for t in np.linspace(rad(-75), rad(150), 15)]; k = [1.50 + .08 * (i % 2) for i in range(15)]; V = [(s * .024, .035 + a * .150 * (f if e else 1), 1.800 + b * .150 * (f if e else 1)) for s in (-1, 1) for e in (0, 1) for (a, b), f in zip(q, k)]; J = lambda s, e, i: (s * 2 + e) * 15 + i
    cr = objeto('cresta', V, [p for i in range(14) for p in ((J(0, 0, i), J(0, 0, i + 1), J(0, 1, i + 1), J(0, 1, i)), (J(1, 0, i), J(1, 1, i), J(1, 1, i + 1), J(1, 0, i + 1)), (J(0, 1, i), J(0, 1, i + 1), J(1, 1, i + 1), J(1, 1, i)))], ar, th=.012); cr.parent = c; silueta(c, M('cassios', (92, 62, 88), niebla=False)); return (0, -7.4, 1.55), (0, .5, 1.75), 33


# ---------- 7. Jamir ----------
def jamir(act):
    ambiente((206, 214, 236), 12, 60, (104, 96, 168), (190, 184, 216), 8, (246, 244, 255)); R.cielo([(0, (54, 96, 176)), (.42, (118, 162, 218)), (.66, (232, 220, 226)), (1, (246, 230, 222))], ((.28, .60, .26), (.74, .63, .28), (.5, .68, .26)))
    lona('hi1', sierra(1600, 900, [(0, .5), (.14, .82), (.30, .52), (.46, .62), (.62, .96), (.80, .60), (.92, .78), (1, .55)], ((244, 246, 255), (164, 172, 216)), 5, rug=.03), (0, 60, 10), 62, 30); lona('hi2', sierra(1600, 600, [(0, .8), (.2, .5), (.4, .28), (.6, .34), (.8, .6), (1, .9)], ((196, 194, 218), (132, 128, 180)), 8, rug=.03), (0, 44, 3.5), 46, 14)
    nb = [M('nu1', (250, 246, 252), tono=False), M('nu2', (222, 222, 242), tono=False)]; g = np.random.default_rng(3); bruma('nu', [(g.uniform(-9, 9), g.uniform(12, 24), g.uniform(-1.6, .1), g.uniform(.8, 1.8)) for _ in range(46)], nb)
    ro = M('roca_j', manchas((188, 172, 178), (152, 136, 156), .7, .5, (1, 1, 1.5), (.7, .016), (212, 198, 194))); ri = roca('risco', (0, .6, -1.45), (3.6, 3.6, 2.9), ro, 12, 60, .02, .008)
    for v in ri.data.vertices: v.co.z = min(v.co.z, .012 * math.sin(v.co.x * 5))
    # la torre de Mu: cinco pisos y ninguna puerta
    roca('ptorre', (1.35, 9.2, -.6), (2.6, 2.2, 2.7), ro, 15, 40, .03); pa, te, os_ = M('pared_j', manchas((236, 222, 198), (218, 200, 182), 1, .5)), M('teja_j', (98, 108, 158)), M('hueco_j', (74, 58, 92))
    z = .75
    for i in range(5):
        w = 1.75 - .22 * i; h = 1.05 - .06 * i; caja(f'tp{i}', (1.35, 9.2, z + h / 2), (w, w, h), pa, .02, th=.016); [caja(f'tv{i}{s}', (1.35 + s * w * .26, 9.2 - w / 2 - .01, z + h * .55), (.22, .04, .34), os_, .01, th=.01) for s in ((-1, 1) if i % 2 else (0,))]
        z += h; e = w * .5; a = e + .38; objeto(f'tt{i}', [(1.35 + x * a, 9.2 + y * a, z + .10) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(1.35 + x * a, 9.2 + y * a, z + .02) for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0))] + [(1.35 + x * e * .72, 9.2 + y * e * .72, z + .36) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 4, 9, 8), (4, 1, 9), (1, 5, 10, 9), (5, 2, 10), (2, 6, 11, 10), (6, 3, 11), (3, 7, 8, 11), (7, 0, 8), (8, 9, 10, 11), (0, 7, 3, 6, 2, 5, 1, 4)], te, th=.02); z += .28
    cil('aguja', (1.35, 9.2, z), (1.35, 9.2, z + .9), .05, M('oro_j', (232, 186, 88)), .01, 10)
    # la armadura muerta
    t = suelta(AR.totem(False), (.42, .55, 0), -52, 0, .92); gm = luz('gri_n', (30, 26, 40))
    for o in t.children:
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith('to_'): o.data.materials[i] = M('muerto' if m.name.startswith('to_m') else 'muerto2', manchas(*(((142, 140, 150), (116, 112, 128)) if m.name.startswith('to_m') else ((168, 166, 174), (140, 136, 150))), 2.2, .5, (1, 1, 1), (3.4, .035)), niebla=False)
    r = actor('eliseos', (-.62, .10), 26, DONA, 'cansado'); c, _ = E.en_mano(r, 'L'); sa = M('sangre', (206, 26, 44), niebla=False, sombra=False); [bola(f'sa{i}', c + [.01, -.02, -.10 - .15 * i], .020 - .002 * i, sa, .003, 1.35, 10) for i in range(4)]; halo('viva', c + [.05, .10, -.62], .34, (255, 226, 130), .8)
    for i, (x, y, a) in enumerate(((-1.75, 2.1, 12), (-1.2, 2.7, -9), (2.0, 2.4, 14))): u = giro((0, 1, 0), a); cil(f'es{i}', (x, y, -.1), np.array((x, y, 0)) + u @ np.array([0, 0, 1.15]), .03, gm, .022, 8); caja(f'eg{i}', np.array((x, y, 0)) + u @ np.array([0, 0, .88]), (.34, .05, .05), gm, .01, u)
    return (0, -6.6, 1.55), (.02, .5, 1.85), 32


# ---------- 8. el Septimo Sentido ----------
def septimo(act):
    ambiente((30, 24, 84), 8, 60, (96, 78, 160), (190, 168, 214), 5, (255, 246, 232))
    im = degradado(1400, 1800, [(0, (8, 8, 34)), (.45, (28, 22, 78)), (.72, (70, 44, 128)), (1, (30, 20, 76))]); g = np.random.default_rng(12); neb = np.asarray(im).astype(float)[..., :3]; Y, X = np.mgrid[0:1800, 0:1400]
    for _ in range(70): t = g.uniform(-1, 1); x, y = 700 + t * 760, 760 - t * 420 + g.normal() * 110; r = g.uniform(60, 190); c = np.array([(255, 150, 190), (120, 150, 255), (255, 206, 140), (180, 110, 230)][g.integers(4)]); k = np.exp(-((X - x)**2 + (Y - y)**2) / r**2) * .16; neb = neb * (1 - k[..., None]) + c * k[..., None]
    im = Image.fromarray(np.dstack([neb, np.full(X.shape, 255)]).astype(np.uint8)); estrellas(im, 420); d = ImageDraw.Draw(im); S = [(420, 730), (520, 650), (640, 610), (760, 620), (880, 670), (990, 740), (1060, 650), (1070, 830), (860, 780), (700, 800), (540, 790), (680, 500), (640, 900)]; T = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (5, 7), (5, 8), (8, 9), (9, 10), (10, 0), (2, 11), (11, 3), (9, 12), (12, 10)]
    [d.line([S[a], S[b]], fill=(255, 226, 150, 255), width=5) for a, b in T]; [(d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(255, 250, 226, 255)), d.line([x - 26, y, x + 26, y], fill=(255, 250, 226, 255), width=3), d.line([x, y - 26, x, y + 26], fill=(255, 250, 226, 255), width=3)) for x, y in S]; lona('cielo', im, (0, 40, 9.2), 31, 40)
    agua('espejo', (-30, 30), (-9, 40), 0, ((22, 18, 72), (40, 30, 104), (96, 70, 160), (255, 226, 160)), 1., (.5, 1.6), .6, .70); an = luz('anillo', (255, 224, 140)); ondas('on', (0, .2, .006), (.9, 1.3, 1.8, 2.5), an, .025, 1.); halo('h1', (0, 2.2, 1.35), 3.0, (255, 196, 90), .55); halo('h2', (0, 1.6, 1.35), 1.7, (255, 240, 190), .55)
    for i in range(26): t = g.uniform(-1, 1); x = t * 1.05; h = g.uniform(1.2, 4.2) * (1.1 - .6 * abs(t)); rayo2d(f'll{i}', 1.4 + .02 * i, [(x - .035, 0), (x + .035, 0), (x + .06 + t * .2, h * .55), (x + t * .5, h), (x - .03 + t * .2, h * .55)], (255, 222, 130), .20)
    actor('oro', (0, .1), 14, TB.FIRME, 'decidido'); return (0, -6.7, 1.05), (0, .3, 1.55), 33


# ---------- 9. la Hiperdimension ----------
def barrera(act):
    ambiente((70, 40, 130), 10, 60, (96, 72, 160), (184, 158, 214), 5, (238, 226, 255)); W, H = 1000, 1300; Y, X = np.mgrid[0:H, 0:W]; u, v = (X - 500) / 500, (Y - 560) / 500; r = np.hypot(u, v) + 1e-3; a = np.arctan2(v, u); q = np.sin(a * 5 + 7 * np.log(r) + .8 * np.sin(a * 3)) + .5 * np.sin(a * 11 - 5 * np.log(r)); C_ = np.array([(38, 18, 88), (74, 36, 140), (128, 62, 186), (206, 120, 220)], float); k = np.digitize(q, (-.7, .1, .95)); im = C_[k]; w = np.clip(1 - r / .34, 0, 1)[..., None]; im = im * (1 - w) + np.array((250, 244, 255)) * w; im = Image.fromarray(np.dstack([im, np.full(r.shape, 255)]).astype(np.uint8)); estrellas(im, 90, seed=8); lona('cielo', im, (0, 24, 2.6), 21, 27.3); halo('fin', (0, 22, 3.6), 5, (255, 246, 230), .9)
    g = np.random.default_rng(5); ro = M('rv', manchas((150, 118, 186), (112, 82, 158), 1, .5)); [roca(f'fl{i}', (x, y, z), (s, s * .8, s * .8), ro, 40 + i, 18, .014, base=False) for i, (x, y, z, s) in enumerate(((-1.5, 3, .3, .30), (1.7, 5, 3.9, .42), (-2.3, 7, 4.4, .55), (2.4, 3, .5, .34), (-1.9, 9, 1.4, .5), (1.2, 10, .2, .45)))]
    # la pared que solo cruzan los dioses: panal de luz con la onda del golpe
    Rm = giro((0, 0, 1), -52); c0 = np.array([.36, .60, 1.95]); s = P.NT('panal'); transparente(s, lin((226, 206, 255)), .85); V, F = [], []; h = .24
    for i in range(-9, 10):
        for j in range(-12, 13):
            x, z = h * 1.5 * i, h * math.sqrt(3) * (j + .5 * (i % 2)); d = math.hypot(x, z - .15)
            if d > 2.7: continue
            gr = .016 * max(.35, 1.5 - d); n = len(V)
            for e in (h - .008, h - .008 - gr): V += [c0 + Rm @ np.array([x + e * math.cos(t), 0, z + e * math.sin(t)]) for t in np.arange(6) * math.pi / 3]
            F += [(n + p, n + (p + 1) % 6, n + 6 + (p + 1) % 6, n + 6 + p) for p in range(6)]
    objeto('panal', V, F, s.m, th=0, fuera=False); s = P.NT('vidrio_b'); transparente(s, lin((206, 170, 255)), .10); objeto('vid', [c0 + Rm @ np.array([2.7 * math.cos(q), .01, 2.7 * math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 49)[:-1]], [tuple(range(48))], s.m, th=0, fuera=False)
    n = Rm @ np.array([0, 1, 0]); sin_base(suelta(AR.totem(True), c0 + n * .78 - [.10, 0, 1.02], -40, 0, 1.0)); halo('imp', c0 + [.02, -.05, .05], .80, (255, 240, 190), .8); grietas('gb', c0 - n * .02, 9, .8, .018, luz('gb', (255, 250, 230)), (Rm @ np.array([1, 0, 0]), (0, 0, 1)))
    actor('eliseos', (-.30, -.55), 14, CAE, 'susto', z=.85, piso=False, rot=Matrix.Rotation(rad(14), 3, 'Z') @ Matrix.Rotation(rad(-24), 3, 'Y')); return (0, -7.2, 1.7), (0, .4, 1.85), 32


# ---------- 10 y 11. los Campos Eliseos ----------
def _campos(tarde=False):
    if tarde: ambiente((255, 226, 170), 12, 70, (138, 100, 164), (226, 184, 192), 8, (255, 240, 218)); cols, nb = [(0, (92, 122, 206)), (.40, (190, 166, 206)), (.62, (255, 214, 162)), (1, (255, 240, 200))], ((255, 246, 226), (252, 206, 178), (214, 158, 180))
    else: ambiente((206, 234, 250), 12, 70, (112, 104, 176), (204, 200, 228), 8, (252, 252, 255)); cols, nb = [(0, (28, 110, 222)), (.42, (92, 180, 244)), (.68, (206, 238, 252)), (1, (226, 246, 252))], ((255, 255, 255), (222, 236, 252), (176, 202, 238))
    R.cielo(cols, ((.30, .52, .24), (.72, .47, .26), (.50, .61, .24), (.16, .62, .2), (.86, .62, .2)), nb, seed=11); al = lambda x, y: (.16 * np.sin(x * .5 + 1) * np.sin(y * .35) + .010 * np.clip(y - 4, 0, 40)**1.4) * np.clip((np.hypot(x, y) - 1.8) / 4, 0, 1)
    lona('mel', sierra(1500, 420, [(0, .5), (.2, .72), (.4, .5), (.6, .62), (.82, .82), (1, .5)], ((176, 190, 226), (142, 152, 206)) if not tarde else ((226, 186, 190), (190, 146, 180)), 6), (0, 56, 5.2), 54, 14); suelo('pasto', (-26, 26), (-9, 50), -.012, M('pasto', manchas((122, 190, 110), (96, 166, 104), .55, .5, (1, .45, 1), None, (156, 212, 122))), 70, al)
    ma, so = M('marmol', (250, 248, 244)), M('marmol_s', (150, 148, 196)); templo('te', 3.6, 25, 1.0, 1.7, ma, 6, so); [columna(f'cl{i}', x, y, h, .24, ma, float(al(x, y)) - .1, rota=q) for i, (x, y, h, q) in enumerate(((-3.6, 9, 3.4, False), (-4.4, 13, 3.4, True), (-5.0, 18, 3.6, False), (3.3, 8.5, 1.7, True)))]
    ms = [M(f'h{i}', c, tono=False) for i, c in enumerate(((84, 156, 92), (150, 206, 112), (112, 182, 100)))]; hierba('mata', (-7, 7, -4, 14), 1000, ms, (.08, .22), 2, lambda x, y: abs(x) < 1.6 and -2.2 < y < 1.6, al); hierba('corta', (-2, 2, -2.6, 1.8), 260, ms, (.03, .08), 5, z=al)
    flores('flor', (-8, 8, -4.2, 22), 3000, ((255, 252, 250), (255, 186, 206), (250, 226, 130), (206, 186, 250)), libre=lambda x, y: abs(x) < 1.3 and -2.0 < y < 1.0, z=al); flores('flc', (-1.4, 1.4, -2.4, 1.4), 120, ((255, 252, 250), (255, 186, 206), (250, 226, 130)), (.028, .045), 7, z=al); g = np.random.default_rng(6); pe = M('petalo', (255, 214, 226), tono=False, niebla=False)
    V, F = [], []
    for _ in range(70): c = np.array([g.uniform(-2.4, 2.4), g.uniform(-2.5, 4), g.uniform(.3, 4.6)]); a = g.normal(size=3); a /= np.linalg.norm(a); b = np.cross(a, g.normal(size=3)); b /= np.linalg.norm(b); k = g.uniform(.025, .05); n = len(V); V += [c - a * k, c + b * k * .5, c + a * k, c - b * k * .5]; F.append((n, n + 1, n + 2, n + 3))
    objeto('petalos', V, F, pe, th=0, fuera=False); return al


def eliseos(act):
    _campos(); T = np.array([0, 3.6, 3.3]); th = actor('thanatos', T[:2], 0, Q.PROVIDENCIA, 'furia', z=2.05, piso=False); halo('hth', T + [0, 1.2, .3], 3.4, (190, 150, 255), .60)
    # la Terrible Providencia sale de las dos manos y el tiburon de oro la parte
    N = np.array([.0, 1.92]); m = {s: E.en_mano(th, q)[0] for q, s in (('L', 1), ('R', -1))}; pj = lambda p, y: ((p[0] * (y + 6.9) / (p[1] + 6.9)), 1.25 + (p[2] - 1.25) * (y + 6.9) / (p[1] + 6.9))
    for k, (c, w, a, y) in enumerate((((150, 104, 236), 1.0, .60, 1.7), ((206, 176, 255), .64, .8, 1.66), ((255, 255, 255), .30, .95, 1.62))):
        for s in (-1, 1):
            x, z = pj(m[s], y); rayo2d(f'ra{k}{s}', y, [(x - .05 * w, z + .06 * w), (x + .05 * w, z - .06 * w), (N[0] + s * .02, N[1] - .32 * w), (N[0] - s * .10, N[1] + .42 * w)], c, a)
            rayo2d(f'rb{k}{s}', y - .02, [(N[0], N[1] + .40 * w), (N[0] + s * .45 * w, N[1] + .38 * w), (N[0] + s * (1.75 + .8 * w), .0), (N[0] + s * (1.75 - .55 * w), .0), (N[0], N[1] - .2 * w)], c, a)
    [halo(f'hm{s}', np.array(m[s]) - [0, .3, 0], .55, (230, 206, 255), .95) for s in m]; sin_base(suelta(AR.totem(True), (.0, .75, .80), 205, -24, 1.0)); halo('cho', (N[0], 1.5, N[1] + .15), .62, (255, 240, 180), .95); actor('eliseos', (.02, -.55), 14, CUBRE, 'susto'); return (0, -6.9, 1.25), (0, .5, 1.9), 32


def saint(rig, tipo, xy, m):
    """Remata la silueta de cada caballero con lo que lo distingue. Coordenadas sobre el esqueleto en reposo."""
    for o in rig.children:
        if any(k in o.name for k in ('mechas', 'crin')) : o.hide_render = tipo != 'ikki'
    g = lambda n, p, y=.06: setattr(objeto(n + tipo, [(u, y, v) for u, v in p], [tuple(range(len(p)))], m, th=0, fuera=False), 'parent', rig); cu = lambda n, x, z, r, y=.02: setattr(bola(n + tipo, (x, y, z), r, m, 0, 1.12), 'parent', rig); cu('cr', 0, 1.60, .125)
    if tipo == 'shiryu': g('pe', [(-.13, 1.62), (.13, 1.62), (.15, 1.48), (.17, 1.40), (.12, 1.2), (.09, .70), (.05, .46), (.0, .60), (-.05, .44), (-.09, .70), (-.12, 1.2), (-.17, 1.40), (-.15, 1.48)], .12); setattr(torno('escudo', [(.01, .05), (.12, .04), (.19, .0), (.19, -.02)], m, (.36, -.16, .98), (.5, -1, .1), 28, th=0), 'parent', rig)
    if tipo == 'hyoga': g('pe', [(-.15, 1.66), (-.05, 1.74), (.06, 1.74), (.15, 1.66), (.20, 1.50), (.17, 1.42), (.20, 1.34), (.10, 1.38), (-.10, 1.38), (-.20, 1.33), (-.17, 1.43), (-.20, 1.50)]); g('ci', [(-.04, 1.70), (.03, 1.70), (.05, 1.84), (.10, 1.92), (.07, 1.97), (-.01, 1.93), (-.03, 1.84)]); [g(f'al{s}', [(s * .12, 1.36), (s * .30, 1.62), (s * .52, 1.70), (s * .46, 1.58), (s * .50, 1.50), (s * .42, 1.46), (s * .42, 1.36)]) for s in (-1, 1)]
    if tipo == 'shun':
        g('pe', [(-.14, 1.66), (0, 1.75), (.14, 1.66), (.21, 1.48), (.19, 1.34), (.26, 1.20), (.15, 1.22), (.12, 1.10), (-.12, 1.10), (-.15, 1.22), (-.26, 1.20), (-.19, 1.34), (-.21, 1.48)], .10)
        for s in (-1, 1): k = set(bpy.data.objects); cadena(f'cs{s}', [(s * .34, -.05, .82), (s * .42, -.1, .45), (s * .55, -.2, .16), (s * .75, -.3, .05)], m, .075, .012); [setattr(o, 'parent', rig) for o in set(bpy.data.objects) - k]
    if tipo == 'ikki': [g(f'co{i}', [(x * .4, 1.02), (x, .62), (x * 1.25, .24), (x * 1.30, .08), (x * 1.10, .22), (x * .80, .60)], .20) for i, x in enumerate((-.62, -.36, .36, .62))]


def llegada(act):
    _campos(True); halo('sol', (0, 24, 4.6), 9, (255, 252, 220), .95); so = (74, 50, 106)
    s = actor('seiya', (.62, .95), -14, Q.SEIYA, 'decidido')
    for i, (q, x, y, k) in enumerate((('shiryu', -1.62, 4.2, 1.04), ('hyoga', -.92, 5.2, 1.02), ('shun', .16, 5.0, .98), ('ikki', 1.72, 4.4, 1.07))): r = actor('seiya', (x, y), [12, 5, -5, -14][i], Q.SEIYA, 'decidido', z=.10); m = luz('sil_' + q, so); saint(r, q, (x, y), m); r.scale = [v * k for v in r.scale]; silueta(r, m)
    g = np.random.default_rng(3); oro = AR.metal('trozo', AR.ORO); [roca(f'tz{i}', (g.uniform(-1.7, 1.7), g.uniform(-1.6, 1.2), .03), (.09, .06, .03), oro, 70 + i, 9, .004, base=False) for i in range(16)]
    r = actor('eliseos', (-.45, -.35), 12, RENDIDO, 'feliz', piso=True); chancla((-.24, -.35, 1.80), giro((0, 1, 0), 24) @ giro((1, 0, 0), 20)); return (0, -6.7, 1.45), (0, .5, 1.65), 33


SETS = dict(sala=sala, santuario=santuario, rozan=rozan, siberia=siberia, andromeda=andromeda, reina=reina, coliseo=coliseo, jamir=jamir, septimo=septimo, barrera=barrera, eliseos=eliseos, llegada=llegada)


def monta(n, tex, vacio=False):
    global TEX; TEX = os.path.join(tex, 'tex_e_' + (n if isinstance(n, str) else 'x')); os.makedirs(TEX, exist_ok=True); EXTRA.clear(); sc, cam = E.monta(SETS[n] if isinstance(n, str) else n, TEX, vacio); tinte_personajes(EXTRA); sc.cycles.use_light_tree = False; sc.cycles.samples = 16
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
    if vacio:
        for r in EXTRA:
            for o in r.children: o.hide_render = True
    return sc, cam


if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; H = 1920; va = '--vacio' in a; a = [x for x in a if x != '--vacio']
    if '--res' in a: i = a.index('--res'); H = int(a[i + 1]); del a[i:i + 2]
    os.makedirs(out, exist_ok=True)
    for n in a or SETS:
        t = time.time(); sc, cam = monta(n, out, va); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; t1 = time.time(); sc.render.filepath = os.path.abspath(f'{out}/s_{n}.png'); bpy.ops.render.render(write_still=True); print(n, 'arma', round(t1 - t, 1), 's, render', round(time.time() - t1, 1), 's', flush=True)
