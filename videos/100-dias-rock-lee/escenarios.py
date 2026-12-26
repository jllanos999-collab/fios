"""Escenarios de «100 dias entrenando como Rock Lee»: python escenarios.py SALIDA nombre [nombre...] [--res ALTO] [--vacio]
Nombres: patio campo muralla crater bosque arena dia100
Necesita entrega/lee.blend, lee_vendado.blend y lee_puertas.blend (lee.py --tipo) y ../entrenamiento-100-dias/entrega/protagonista.blend"""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import lee as L
import importlib.util
_s = importlib.util.spec_from_file_location('esc_base', os.path.join(AQUI, '..', 'entrenamiento-100-dias', 'escenarios.py')); E = importlib.util.module_from_spec(_s); _s.loader.exec_module(E)
from decorado import *
P, D, rad = L.P, L.D, math.radians
TEX = ''; EXTRA = []
JP = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'


# ---------- actores ----------
def puntos(rig, saca=()):
    """Vertices ya posados, en el mundo."""
    dg = bpy.context.evaluated_depsgraph_get(); q = []
    for o in rig.children:
        if o.type != 'MESH' or o.name.startswith(saca or ('~',)): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(3 * len(me.vertices)); me.vertices.foreach_get('co', v); e.to_mesh_clear(); M_ = np.array(e.matrix_world); q.append(v.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3])
    return np.vstack(q)


def apoya(rig, z=0., hunde=.0): bpy.context.view_layer.update(); rig.location.z += z - hunde - puntos(rig)[:, 2].min(); bpy.context.view_layer.update(); return rig


def lee(xy, giro_, pose, cara_, z=0., tipo='lee', cabeza=None, piso=True):
    antes = set(bpy.data.objects)
    with bpy.data.libraries.load(os.path.join(AQUI, 'entrega', tipo + '.blend')) as (a, b): b.objects = [n for n in a.objects if n != 'cam']
    for o in b.objects: bpy.context.collection.objects.link(o)
    rig = next(o for o in b.objects if o.type == 'ARMATURE'); rig.hide_render = True
    if cabeza: pose = {**pose, 'rot': {**pose.get('rot', {}), 'cabeza': cabeza}}
    L.posa(rig, **pose); L.PUERTAS = 'puertas' in tipo; L.cara_l(cara_, TEX); rig.location = (*xy, z); rig.rotation_euler = (0, 0, rad(giro_)); EXTRA.append(rig); return apoya(rig, z) if piso else rig


def humano(act, xy, giro_, pose, cara_, z=0., cabeza=None, piso=True):
    q = {k: v for k, v in pose.items() if k != 'pul'}; rig = act('p', xy, giro_, q, cara_, z, cabeza)
    if pose.get('pul'): L.posa(rig, **{**q, **({'rot': {**q.get('rot', {}), 'cabeza': cabeza}} if cabeza else {})}, pul=pose['pul'])
    return apoya(rig, z) if piso else rig


def acuesta(rig, tilt, giro_, z=0.):
    """Boca abajo: la cabeza apunta a -y antes de girar. tilt=None: apoyado en manos y puntas."""
    if tilt is None:
        b = rig.pose.bones; h = min((b['d1a.L'].tail, b['d1a.R'].tail), key=lambda v: v.y); f = min((b['pie.L'].tail, b['pie.R'].tail), key=lambda v: v.z); tilt = math.degrees(math.atan2(h.z - f.z, f.y - h.y))
    rig.rotation_euler = (Matrix.Rotation(rad(giro_), 3, 'Z') @ Matrix.Rotation(rad(tilt), 3, 'X')).to_euler(); return apoya(rig, z)


LAGARTIJA = dict(dirs=D(brazo_L=(.42, -1, .02), brazo_R=(-.42, -1, .02), antebrazo_L=(-.12, -1, .05), antebrazo_R=(.12, -1, .05), mano_L=(-.1, -.4, 1), mano_R=(.1, -.4, 1), muslo_L=(.05, .02, -1), muslo_R=(-.05, .02, -1), pierna_L=(.01, .02, -1), pierna_R=(-.01, .02, -1), pie_L=(0, -1, -.35), pie_R=(0, -1, -.35)), rot={'cabeza': ((1, 0, 0), -34)}, curl=(.05, .05))
UNA = {**LAGARTIJA, 'dirs': {**LAGARTIJA['dirs'], **D(brazo_L=(.30, .10, -1), antebrazo_L=(.16, -.12, -1), mano_L=(.05, -.1, -1), brazo_R=(-.10, -1, .02), antebrazo_R=(.05, -1, .02))}, 'rot': {'cabeza': ((1, 0, 0), -34)}}
TIRADO = dict(dirs=D(brazo_L=(1, -.12, .75), antebrazo_L=(.35, -.05, 1), mano_L=(.1, 0, 1), brazo_R=(-1, -.10, .15), antebrazo_R=(-.55, -.05, .9), mano_R=(-.3, 0, 1), muslo_L=(.32, .0, -1), muslo_R=(-.26, .0, -1), pierna_L=(.20, .03, -1), pierna_R=(-.16, .03, -1), pie_L=(.5, .2, -1), pie_R=(-.5, .2, -1)), curl=(.3, .3))
MANOS = dict(dirs=D(brazo_L=(.22, -.05, 1), brazo_R=(-.22, -.05, 1), antebrazo_L=(-.02, -.02, 1), antebrazo_R=(.02, -.02, 1), mano_L=(.05, -.9, .35), mano_R=(-.05, -.9, .35), muslo_L=(.10, -.62, -1), pierna_L=(.02, .55, -1), muslo_R=(-.10, .40, -1), pierna_R=(-.02, .95, -.75), pie_L=(0, -.5, -1), pie_R=(0, .3, -1)), rot={'cabeza': ((1, 0, 0), 8)}, curl=(.05, .05))
TROTE = dict(dirs=D(brazo_L=(.45, .55, -.80), antebrazo_L=(.10, -.60, -.55), mano_L=(0, -.6, -.9), brazo_R=(-.45, -.35, -.85), antebrazo_R=(.05, -.75, -.15), mano_R=(.1, -.5, -.9), muslo_L=(.05, -.80, -.80), pierna_L=(0, .35, -1), pie_L=(.1, -1, -.05), muslo_R=(-.05, .35, -1), pierna_R=(0, .95, -.55), pie_R=(0, -.4, -1)), rot={'torso': ((1, 0, 0), 14), 'cabeza': [((1, 0, 0), -12), ((0, 1, 0), 12)]}, curl=(.4, .4))
VUELA = dict(dirs=D(brazo_L=(1, -.2, .65), antebrazo_L=(.5, -.4, 1), mano_L=(.3, -.4, 1), brazo_R=(-1, -.1, .45), antebrazo_R=(-.6, -.5, .9), mano_R=(-.5, -.4, .8), muslo_L=(.55, -.80, -.45), pierna_L=(.25, -.35, -1), muslo_R=(-.45, -.50, -.75), pierna_R=(-.35, .40, -.9)), curl=(.1, .1), root_rot=((0, 1, 0), -22), rot={'cabeza': ((0, 1, 0), 16)})
PUJA = dict(dirs=D(brazo_L=(.60, -.10, -.85), antebrazo_L=(.05, -.80, .55), mano_L=(-.05, -.5, .9), brazo_R=(-.60, -.10, -.85), antebrazo_R=(-.05, -.80, .55), mano_R=(.05, -.5, .9), muslo_L=(.62, -.45, -.85), pierna_L=(-.02, .30, -1), muslo_R=(-.62, -.45, -.85), pierna_R=(.02, .30, -1), pie_L=(.5, -1, -.3), pie_R=(-.5, -1, -.3)), rot={'torso': ((1, 0, 0), 10), 'cabeza': ((1, 0, 0), -10)}, curl=(1, 1))
OCHO = dict(dirs=D(brazo_L=(.75, -.15, -.75), antebrazo_L=(.40, -.55, -.35), mano_L=(.2, -.7, -.1), brazo_R=(-.75, -.15, -.75), antebrazo_R=(-.40, -.55, -.35), mano_R=(-.2, -.7, -.1), muslo_L=(.45, -.30, -1), pierna_L=(.10, .22, -1), muslo_R=(-.45, -.30, -1), pierna_R=(-.10, .22, -1), pie_L=(.4, -1, -.3), pie_R=(-.4, -1, -.3)), rot={'torso': ((1, 0, 0), 8), 'cabeza': ((1, 0, 0), -4)}, curl=(.85, .85))
APUNTA = {**L.PULGAR}


# ---------- utileria ----------
def cielo(cols, n=(), c=((255, 255, 255), (214, 232, 246), (168, 200, 232)), y=70, z=22, w=78, h=100, extra=None, seed=3):
    im = degradado(1400, 1800, cols)
    if extra: extra(im)
    if n: nubes(im, list(n), c, seed)
    lona('cielo', im, (0, y, z), w, h)


def cartel(name, c, w, h, dibuja, R=None, px=900):
    im = Image.new('RGBA', (px, int(px * h / w)), (0, 0, 0, 0)); dibuja(ImageDraw.Draw(im), *im.size); return lona(name, im, c, w, h, R)


def F(t, jp=False): return ImageFont.truetype(JP if jp else FUENTE, int(t))
def arbol(i, x, y, k, hojas, tr, z=0.): cil(f'tr{i}', (x, y, z - .2), (x + .12 * k, y, z + 2.4 * k), .15 * k, tr, .08 * k, 10); o = hojas[i % len(hojas)].copy(); bpy.context.collection.objects.link(o); o.location = (x + .1 * k, y, z + 2.9 * k); o.scale = (1.45 * k * (1 if i % 3 else -1), 1.15 * k, 1.2 * k)
def copas(a, b): m = [M('hj1', manchas(*a, 1.4, .5), edge=(.50, .05)), M('hj2', manchas(*b, 1.4, .5), edge=(.50, .05))]; return [copa_arbol(f'copa{i}', (0, 0, -60), 1., m[i % 2], i) for i in range(4)]


def pasto(cols, h, zona=(-7, 7, -4, 14), n=1500, alto=(.10, .28), libre=lambda x, y: False, relieve=lambda x, y: 0 * x):
    suelo('pasto', (-24, 24), (-9, 46), -.012, M('pasto', manchas(cols[0], cols[1], .55, .5, (1, .45, 1), None, cols[2])), 60, relieve); ms = [M(f'h{i}', c, tono=False) for i, c in enumerate(h)]
    hierba('mata', zona, n, ms, alto, 2, lambda x, y: libre(x, y) or (abs(x) < 1.9 and -2.4 < y < 1.9), relieve); hierba('corta', (-2.2, 2.2, -2.6, 2), 260, ms, (.03, .07), 5, z=relieve)


def poste(name, x, y, h, r, m, cuerda=None):
    cil(name, (x, y, -.05), (x, y, h), r, m[0], n=20, bisel=.02); torno(name + '_t', [(r * .82, 0), (r * .80, .006)], m[1], (x, y, h + .001), th=0)
    for i, z in enumerate(np.arange(cuerda[0], cuerda[1], .052) if cuerda else ()): torno(f'{name}_c{i}', [(r + .004, -.022), (r + .026, -.010), (r + .026, .010), (r + .004, .022)], m[2], (x, y, z + .004 * math.sin(i * 2.3)), th=.004, n=24)


def gotas(n=9): a = luz('sudor', (170, 224, 255)); return [objeto(f'gota{i}', [(-.018, 0, 0), (0, 0, -.022), (.018, 0, 0), (0, 0, .040)], [(0, 1, 2, 3)], a, th=0, fuera=False) for i in range(n)]


def tronco(): return [M('corteza', manchas((150, 108, 78), (126, 88, 68), 3, .5, (3, 3, .5), (7, .02))), M('corte', (222, 182, 130)), M('mecate', (220, 196, 146))]


def narciso(x, y, k=1., vaso=True):
    v, am, na = M('tallo', (86, 150, 80), tono=False), M('petalo', (252, 224, 92), niebla=False, sombra=False), M('trompeta', (244, 158, 48), niebla=False, sombra=False); c = np.array([x + .05 * k, y - .03 * k, .50 * k])
    tubo('tallo', [(x, y, .02), (x - .01 * k, y, .25 * k), (x + .01 * k, y, .46 * k), c + [-.005, .02 * k, 0]], .011 * k, v); V, Q = [], []
    ax = np.array([.45, -1, .18]); ax /= np.linalg.norm(ax); a = np.cross(ax, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(a, ax)
    for i in range(6): t = i * math.pi / 3; u = math.cos(t) * a + math.sin(t) * b; w = -math.sin(t) * a + math.cos(t) * b; n = len(V); V += [c, c + (u * .055 + w * .034 + ax * .012) * k, c + (u * .118 + ax * .004) * k, c + (u * .055 - w * .034 + ax * .012) * k]; Q.append((n, n + 1, n + 2, n + 3))
    objeto('petalos', V, Q, am, th=.005 * k, fuera=False); torno('tromp', [(.018 * k, 0), (.026 * k, .035 * k), (.040 * k, .062 * k), (.030 * k, .056 * k)], na, c, ax, 16, th=.004 * k); [hierba('hojan', (x - .03, x + .03, y - .01, y + .01), 2, [v], (.22 * k, .36 * k), 8)]
    if vaso: s = P.NT('vidrio'); transparente(s, lin((206, 232, 244)), .45); torno('vaso', [(.050 * k, 0), (.062 * k, .15 * k), (.057 * k, .15 * k)], s.m, (x, y, 0), th=.004); torno('agua_v', [(.047 * k, .004), (.056 * k, .10 * k)], luz('agua_v', (150, 204, 232)), (x, y, 0), th=0)


def cerca(y, x0, x1, m, alto=1.05):
    for i, x in enumerate(np.arange(x0, x1, 1.5)): cil(f'ce{i}', (x, y, -.1), (x, y, alto), .075, m[0], n=12, bisel=.015)
    for i, z in enumerate((.38, .78)): cil(f'cb{i}', (x0 - .3, y - .06, z), (x1 - .6, y - .06, z + .03), .045, m[0], n=10)


def caras_piedra(im, x, y, k):
    """Monte de los rostros: cuatro caras talladas, en dos tonos."""
    d = ImageDraw.Draw(im); lu, so, li = (222, 188, 152, 255), (186, 146, 122, 255), (128, 92, 88, 255)
    for i in range(4):
        cx, cy = x + i * 1.12 * k, y + (.05 * k if i % 2 else 0); q = lambda *p: [(cx + a * k, cy + b * k) for a, b in p]
        d.polygon(q((-.56, -.30), (-.40, -.62), (-.16, -.54 - .1 * (i == 3)), (.05, -.72), (.22, -.55), (.46, -.60), (.56, -.25), (.50, .2), (.30, .62), (0, .74), (-.30, .62), (-.50, .2)), fill=so); d.polygon(q((-.42, -.26), (.30, -.30), (.36, .10), (.18, .52), (0, .64), (-.26, .50), (-.42, .10)), fill=lu); w = max(2, int(.035 * k))
        for s in (-1, 1): d.line(q((s * .10, -.10), (s * .32, -.16)), fill=li, width=int(w * 1.6)); d.line(q((s * .12, -.01), (s * .30, -.02)), fill=li, width=w)
        d.line(q((0, -.06), (-.05, .20), (.04, .22)), fill=li, width=w); d.line(q((-.15, .36), (.14, .35)), fill=li, width=w)
        if i in (1, 3): d.line(q((-.42, -.28), (-.20, -.34), (0, -.26), (.30, -.32)), fill=li, width=w)
    return im


def monte(y=62, z=9, w=60, h=26):
    im = sierra(1600, 700, [(0, .42), (.12, .62), (.2, .84), (.5, .90), (.8, .84), (.88, .60), (1, .44)], ((214, 178, 146), (182, 142, 122)), 4, rug=.02); lona('monte', caras_piedra(im, 460, 300, 205), (0, y, z), w, h)


def pizarra(c, m, giro_=0, a='6', b='10', pie='SEMANA 1', tit='LAGARTIJAS', solo=None):
    R = giro((0, 0, 1), giro_); g = lambda *q: np.array(c) + R @ np.array(q); caja('piz_m', g(0, .03, 1.42), (1.32, .05, .98), m[0], .015, R); caja('piz', g(0, -.002, 1.42), (1.20, .02, .86), M('verde_p', (44, 92, 80)), .004, R, 0)
    [cil(f'piz_p{s}', g(s * .52, .06, 0), g(s * .40, .05, 1.0), .035, m[0], n=8) for s in (-1, 1)]; cil('piz_p3', g(0, .65, 0), g(0, .07, 1.7), .03, m[0], n=8)
    def f(d, w, h, a=a, n=b, solo=False):
        b = (246, 246, 236, 255); d.text((w / 2, h * .14), tit, font=F(h * .135), fill=b, anchor='mm'); d.line([w * .10, h * .25, w * .90, h * .24], fill=b, width=6); d.text((w / 2, h * .925), pie, font=F(h * .085), fill=b, anchor='mm')
        if solo: d.text((w / 2, h * .60), a, font=F(h * .56), fill=(255, 226, 110, 255), anchor='mm'); return
        d.text((w * .27, h * .60), a, font=F(h * .50), fill=(188, 206, 196, 255), anchor='mm'); d.line([w * .12, h * .76, w * .43, h * .42], fill=(240, 110, 100, 255), width=18); d.text((w * .68, h * .60), n, font=F(h * .56), fill=(255, 226, 110, 255), anchor='mm')
    if solo is not False: cartel('piz_s', g(0, -.020, 1.42), 1.16, .82, lambda d, w, h: f(d, w, h, solo=True), R)          # solo el numero de inicio
    if not solo: cartel('piz_t', g(0, -.024, 1.42), 1.16, .82, f, R)


def calendario(c, m, giro_=0):
    R = giro((0, 0, 1), giro_); g = lambda *q: np.array(c) + R @ np.array(q); [cil(f'cal_p{s}', g(s * .62, .06, -.1), g(s * .62, .06, 2.25), .05, m[0], n=10) for s in (-1, 1)]; caja('cal_t', g(0, .06, 2.30), (1.7, .30, .07), M('teja_c', (176, 70, 58)), .02, R); caja('cal', g(0, .01, 1.42), (1.16, .04, 1.50), M('papel', (250, 240, 212)), .006, R)
    def f(d, w, h):
        t = (54, 40, 44, 255); d.rectangle([0, 0, w, h * .13], fill=(46, 104, 78, 255)); d.text((w / 2, h * .066), 'LA SEMANA DE LEE', font=F(h * .062), fill=(255, 255, 246, 255), anchor='mm')
        for i, (a, b) in enumerate((('LUN', 'lagartijas'), ('MAR', 'vueltas'), ('MIÉ', 'tronco'), ('JUE', 'patadas'), ('VIE', 'de manos'), ('SÁB', '¡TODO!'), ('DOM', 'el doble'))):
            y = h * (.135 + .1225 * i); d.rectangle([0, y, w * .27, y + h * .118], fill=((214, 130, 66, 255) if i < 6 else (196, 58, 62, 255))); d.text((w * .135, y + h * .060), a, font=F(h * .058), fill=(255, 250, 236, 255), anchor='mm'); d.text((w * .31, y + h * .060), b, font=F(h * .062), fill=t, anchor='lm'); d.line([0, y + h * .120, w, y + h * .120], fill=(150, 130, 116, 255), width=4)
    cartel('cal_x', g(0, -.018, 1.42), 1.10, 1.44, f, R)


# ---------- gancho y dia 100: el patio del hospital, de noche ----------
def _patio(flor=(-.62, -1.45, .95)):
    ambiente((70, 100, 158), 12, 70, (92, 92, 164), (142, 150, 204), 6, (190, 204, 246))
    def estrellas(im):
        d = ImageDraw.Draw(im); g = np.random.default_rng(4)
        for _ in range(170): x, y, r = g.uniform(300, 1100), g.uniform(250, 1100), g.choice([1.2, 1.8, 3]); d.ellipse([x - r, y - r, x + r, y + r], fill=(236, 240, 255, 255))
    cielo([(0, (16, 24, 66)), (.40, (24, 42, 96)), (.62, (52, 86, 148)), (.75, (92, 132, 184)), (1, (92, 132, 184))], ((.30, .67, .16), (.72, .52, .22)), ((112, 138, 192), (78, 104, 164), (56, 80, 140)), extra=estrellas, seed=5); halo('lh', (-4.6, 40, 12.6), 8, (210, 224, 255), .55); torno('luna', [(2.1, 0), (2.1, .01)], luz('luna', (250, 246, 220)), (-4.6, 39.5, 12.6), (0, -1, 0), 48, th=0)
    # hospital
    mu = M('muro_h', manchas((206, 204, 216), (194, 192, 208), .7, .55)); X0, X1, Y = -1.1, 13, 13.; col = [.1 + 1.95 * i for i in range(6)]; hu = [(x - X0 - .5, x - X0 + .5, z, z + 1.25) for z in (1.1, 3.9, 6.7) for x in col ]; pared('hosp', (X0, Y), (X1, Y), 0, 9.4, mu, hu); pared('hosp_l', (X0, Y + 9), (X0, Y), 0, 9.4, mu); am, os_, ma = luz('vent_on', (255, 222, 130)), M('vent_off', (72, 92, 146)), M('marco', (236, 238, 246))
    for k, (s0, s1, z0, z1) in enumerate(hu): x = X0 + (s0 + s1) / 2; caja(f'v{k}', (x, Y + .22, (z0 + z1) / 2), (s1 - s0, .02, z1 - z0), am if k in (1, 6, 12) else os_, 0, th=0); [caja(f'vm{k}{i}', c, t, ma, .01, th=.006) for i, (c, t) in enumerate((((x, Y - .02, z0 - .04), (1.2, .16, .09)), ((x, Y + .1, (z0 + z1) / 2), (.05, .05, z1 - z0)), ((x, Y - .01, z1 + .03), (1.1, .1, .07))))]
    caja('cornisa', ((X0 + X1) / 2, Y - .05, 9.45), (X1 - X0 + .5, .5, .28), M('cornisa', (166, 84, 84)), .03); [caja(f'faja{i}', ((X0 + X1) / 2, Y - .03, z), (X1 - X0 + .1, .1, .12), M('faja', (166, 84, 84)), .01) for i, z in enumerate((3.05, 5.85))]
    def f(d, w, h): d.rounded_rectangle([4, 4, w - 5, h - 5], 24, fill=(250, 248, 240, 255), outline=(60, 50, 70, 255), width=8); d.rectangle([h * .22, h * .42, h * .78, h * .58], fill=(212, 56, 56, 255)); d.rectangle([h * .42, h * .22, h * .58, h * .78], fill=(212, 56, 56, 255)); d.text((h + (w - h) * .47, h / 2), '木ノ葉病院', font=F(h * .46, True), fill=(50, 40, 60, 255), anchor='mm', stroke_width=5, stroke_fill=(50, 40, 60, 255))
    cartel('letrero', (1.35, Y - .16, 3.02), 3.3, .70, f); m = tronco(); ho = copas(((52, 110, 104), (40, 92, 96)), ((66, 126, 108), (52, 106, 100))); [arbol(i, *q, ho, m[0]) for i, q in enumerate(((-3.9, 10, .9), (-6.4, 12, 1.6), (4.3, 7.5, 1.1)))]
    pasto(((70, 128, 98), (56, 108, 92), (88, 146, 104)), ((56, 112, 88), (104, 160, 112), (78, 134, 100))); narciso(*flor)
    halo('claro', (-.1, 3.2, .7), 2.6, (150, 180, 255), .22)


def patio(act):
    _patio(); r = lee((1.0, 1.75), 0, UNA, 'esfuerzo', tipo='lee_vendado', piso=False, cabeza=((1, 0, 0), -46)); acuesta(r, None, -56); h = humano(act, (-1.05, -.15), 0, TIRADO, 'cansado', cabeza=((0, 0, 1), -78), piso=False); acuesta(h, 90, 64)
    return (0, -5.9, 1.95), (0, .4, 1.28), 33


# ---------- semanas 1, 5 y 9: el campo de entrenamiento ----------
def _campo(utileria=True):
    ambiente((206, 230, 236), 14, 80, (106, 102, 170), (198, 194, 216), 8, (255, 252, 244)); cielo([(0, (52, 128, 212)), (.5, (116, 188, 236)), (.72, (218, 240, 240)), (1, (218, 240, 240))], ((.30, .50, .22), (.70, .45, .26), (.50, .60, .22), (.20, .62, .18))); monte(); lona('bosque_l', sierra(1600, 300, [(0, .8), (.2, .6), (.4, .72), (.6, .58), (.8, .74), (1, .66)], ((96, 160, 104), (66, 126, 98)), 6, rug=.10), (0, 40, 2.4), 44, 7)
    m = tronco(); ho = copas(((82, 156, 88), (64, 134, 84)), ((116, 178, 84), (94, 158, 80))); [arbol(i, *q, ho, m[0]) for i, q in enumerate(((-5.4, 10, 1.35), (5.8, 11, 1.5), (-7.6, 15, 1.7), (8.2, 17, 1.8), (-3.6, 19, 1.4), (4.0, 21, 1.5)))]
    pasto(((128, 178, 92), (104, 156, 84), (156, 198, 102)), ((84, 146, 80), (158, 198, 98), (116, 172, 86)), libre=lambda x, y: math.hypot(x / 2.6, (y - 1.) / 2.4) < 1); s = M('tierra_b', manchas((214, 180, 134), (198, 160, 118), 1.2, .5)); a = np.linspace(0, 2 * math.pi, 73)[:-1]; objeto('claro', [(2.6 * (1 + .06 * math.sin(5 * t) + .03 * math.sin(11 * t)) * math.cos(t), 1. + 2.35 * (1 + .06 * math.sin(4 * t + 1)) * math.sin(t), .002) for t in a], [tuple(range(72))], s, th=0, fuera=False); return m


def campo(act):
    m = _campo(); cerca(6.6, -6, 6.6, m); [poste(f'po{i}', x, 5.2, 1.75, .19, m, (.55, 1.25)) for i, x in enumerate((-1.15, 0, 1.15))]; pizarra((-1.12, 2.9, 0), m, 8, solo=False); calendario((1.12, 3.2, 0), m, -8)
    r = [M(f'marca{i}', c, sombra=False) for i, c in enumerate(((226, 70, 60), (244, 188, 66)))]; lee((-.12, 1.0), 6, L.PULGAR, 'sonrisa'); h = humano(act, (1.12, .30), 0, LAGARTIJA, 'dolor', piso=False, cabeza=((1, 0, 0), -68)); acuesta(h, None, -46)
    return (0, -6.6, 1.75), (0, .5, 1.42), 33


# ---------- semana 3: la muralla y la puerta de la aldea ----------
def tortuga(c, giro_, k=1.):
    """La tortuga ninja de Guy, con su banda."""
    V0 = np.array(c); R = giro((0, 0, 1), giro_); g = lambda *q: V0 + R @ (np.array(q) * k); pi, ca, pa = M('tort', manchas((236, 172, 92), (218, 146, 78), 6, .5)), M('capar', manchas((186, 74, 62), (160, 56, 58), 5, .5, (1, 1, 1), (5, .03))), M('panza_t', (246, 222, 160))
    def el(n, q, r, mat, th=.008): a = np.linspace(-90, 90, 13); o = torno(n, [(max(1e-3, r[0] * math.cos(rad(t))), r[2] * math.sin(rad(t))) for t in a], mat, th=th * k, n=28); v = np.array([w.co[:] for w in o.data.vertices]) * [1, r[1] / r[0], 1]; o.data.vertices.foreach_set('co', ((v * k) @ R.T + g(*q)).ravel()); o.data.update(); return o
    el('t_cap', (0, 0, .33), (.30, .38, .25), ca); el('t_bor', (0, 0, .25), (.33, .41, .07), pa); el('t_cue', (0, -.40, .38), (.085, .18, .10), pi); el('t_cab', (0, -.56, .54), (.135, .155, .125), pi); torno('t_ban', [(.105 * k, 0), (.118 * k, .02 * k), (.118 * k, .05 * k), (.105 * k, .07 * k)], M('banda_t', (52, 88, 158)), g(0, -.45, .39), R @ np.array([0, -.35, 1]), th=.004); caja('t_pla', g(0, -.572, .400), (.11 * k, .02 * k, .05 * k), M('placa_t', (206, 212, 222)), .006, R, .004)
    for s in (-1, 1):
        el(f't_o{s}', (s * .068, -.682, .585), (.032, .022, .042), luz('ojo_t', (252, 252, 250)), .005); el(f't_p{s}', (s * .064, -.705, .582), (.014, .010, .022), luz('pup_t', (20, 18, 24)), 0); caja(f't_ce{s}', g(s * .070, -.685, .655), (.075 * k, .03 * k, .020 * k), luz('ceja_t', (24, 20, 26)), .004 * k, R @ giro((0, 1, 0), s * 14), 0)
        for y in (-.24, .24): cil(f't_l{s}{y}', g(s * .24, y - .03 * s, .02), g(s * .20, y, .24), .072 * k, pi, .06 * k, 14, bisel=.01)
    tubo('t_boca', [g(-.06, -.705, .505), g(0, -.720, .488), g(.06, -.705, .505)], .006 * k, luz('boca_t', (90, 40, 40)), th=0); cil('t_rab', g(0, .36, .24), g(0, .50, .20), .04 * k, pi, .005, 10)


def _muralla():
    ambiente((224, 228, 222), 16, 90, (112, 98, 164), (204, 190, 210), 12, (255, 250, 240)); cielo([(0, (58, 136, 214)), (.5, (128, 196, 238)), (.72, (240, 240, 218)), (1, (240, 240, 218))], ((.32, .52, .24), (.72, .47, .24), (.52, .62, .20))); monte(64, 9.5, 52, 24)
    Y = 9.5; mu = M('muralla', manchas((226, 196, 150), (212, 178, 136), .5, .52)); hu = [(20 - 1.75, 20 + 1.75, 0, 6.3)]; pared('mur', (-20, Y), (20, Y), 0, 8.6, mu, hu); so = M('mur_d', (186, 148, 116)); pared('mur_i', (-1.75, Y + 2), (-1.75, Y), 0, 6.3, so); pared('mur_e', (1.75, Y), (1.75, Y + 2), 0, 6.3, so); [caja(f'mur_f{i}', (s * 11.4, Y - .06, z), (17.4, .16, .22), M('mur_b', (176, 92, 70)), .02) for i, (s, z) in enumerate(((-1, 7.6), (1, 7.6), (-1, .5), (1, .5)))]; [caja(f'pil{s}', (s * 2.15, Y - .12, 3.6), (.9, .7, 7.2), M('pilar', (150, 76, 62)), .04) for s in (-1, 1)]
    V = lambda n, c, t, mat: caja(n, c, t, mat, .04); V('viga', (0, Y - .2, 6.75), (8.0, .9, .85), M('viga', (72, 128, 96))); te = M('teja', ladrillo('xz', .34, .22, .02, (206, 88, 64), (190, 74, 60), (112, 46, 50)))
    objeto('techo', [(-5.0, Y - 1.5, 7.2), (5.0, Y - 1.5, 7.2), (4.0, Y - .1, 8.7), (-4.0, Y - .1, 8.7), (-5.0, Y + 1.3, 7.2), (5.0, Y + 1.3, 7.2)], [(0, 1, 2, 3), (4, 3, 2, 5), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)], te, th=.05); caja('caballete', (0, Y - .1, 8.75), (8.2, .3, .24), M('viga', (72, 128, 96)), .05)
    cartel('ninja', (0, Y - .68, 6.76), 1.1, .72, lambda d, w, h: (d.rounded_rectangle([5, 5, w - 6, h - 6], 40, fill=(250, 240, 210, 255), outline=(60, 34, 40, 255), width=14), d.text((w / 2, h / 2), '忍', font=F(h * .72, True), fill=(200, 48, 44, 255), anchor='mm', stroke_width=12, stroke_fill=(200, 48, 44, 255))))
    for s, k in ((-1, 'あ'), (1, 'ん')):                      # las dos hojas de la puerta, abiertas
        a, b = np.array((s * 1.75, Y - .5)), np.array((s * 3.25, Y - 1.45)); u = b - a; W = np.linalg.norm(u); ang = math.degrees(math.atan2(u[1], u[0])) + (180 if s < 0 else 0); R = giro((0, 0, 1), ang); c = (a + b) / 2; caja(f'hoja_p{s}', (*c, 3.05), (W, .18, 6.0), M('puerta_v', ladrillo('xz', .42, 9., .018, (74, 142, 104), (66, 130, 98), (40, 86, 74))), .02, R); n = R @ np.array([0, -1, 0])
        cartel(f'kana{s}', (*(c + n[:2] * .11), 3.4), 1.5, 1.5, lambda d, w, h, k=k: (d.ellipse([20, 20, w - 20, h - 20], outline=(212, 52, 46, 255), width=46), d.text((w / 2, h / 2), k, font=F(h * .66, True), fill=(212, 52, 46, 255), anchor='mm', stroke_width=20, stroke_fill=(212, 52, 46, 255))), R)
    cols = [((240, 214, 160), (206, 92, 70)), ((226, 164, 118), (92, 140, 118)), ((236, 226, 200), (82, 116, 164)), ((222, 184, 140), (190, 110, 60))]      # casas dentro
    for i, (x, y, w, h) in enumerate(((-3.4, 17, 2.4, 3.6), (3.3, 18, 2.6, 4.2), (-4.2, 24, 3, 5.2), (4.4, 26, 3.2, 5.6), (-1.6, 33, 2.6, 5), (1.9, 34, 3, 6.4))): p, t = cols[i % 4]; caja(f'casa{i}', (x, y, h / 2), (w, 2, h), M(f'casa{i % 4}', p), .03); torno(f'tejado{i}', [(w * .78, 0), (w * .62, .28), (.12, .95)], M(f'tej{i % 4}', t), (x, y, h), n=6, suave=False, th=.03); [caja(f'cv{i}{j}', (x + (j % 2 - .5) * w * .5, y - 1.02, h * (.42 + .3 * (j // 2))), (.42, .05, .55), M('vent_c', (92, 120, 150)), .01) for j in range(4)]
    pasto(((144, 184, 100), (120, 164, 92), (166, 202, 110)), ((96, 154, 84), (164, 200, 100), (122, 174, 90)), libre=lambda x, y: abs(x) < 2.4 + .12 * y or y > 9, zona=(-7, 7, -3, 9)); tb = M('camino', manchas((226, 196, 150), (212, 178, 134), 1., .5, (1, .5, 1))); objeto('camino', [(-2.3, -9, .004), (2.3, -9, .004), (2.9, 11, .004), (3, 44, .004), (-3, 44, .004), (-2.9, 11, .004)], [(0, 1, 2, 5), (5, 2, 3, 4)], tb, th=0, fuera=False)


def muralla(act):
    _muralla(); r = lee((-.84, .60), 0, MANOS, 'feliz', piso=False); r.rotation_euler = (Matrix.Rotation(rad(-24), 3, 'Z') @ Matrix.Rotation(rad(180), 3, 'Y')).to_euler(); apoya(r); humano(act, (.72, .85), -34, TROTE, 'cansado', cabeza=[((1, 0, 0), -8), ((0, 1, 0), 14)]); tortuga((.34, -.95, 0), -52, .95)
    pv = M('polvo', (244, 226, 190), edge=(.2, -.3)); [torno(f'pv{i}', [(max(.001, r * math.cos(rad(t))), r * .8 * math.sin(rad(t))) for t in np.linspace(-90, 90, 9)], pv, (x, y, z), th=.008, n=18) for i, (x, y, z, r) in enumerate(((.95, 1.45, .10, .13), (1.14, 1.6, .16, .18), (.78, 1.65, .10, .11), (.28, -.18, .06, .07), (.40, -.10, .10, .10)))]
    return (0, -6.9, 1.35), (0, 1.0, 1.85), 32


# ---------- semana 5: las pesas caen ----------
HOYOS = ((-1.02, 1.35, .92, .46), (1.02, 1.35, .92, .46))
def _hoyos(x, y):
    z = 0 * x + .0
    for cx, cy, r, h in HOYOS: q = np.hypot(x - cx, y - cy) / r; a = np.arctan2(y - cy, x - cx); b = 1 + .08 * np.sin(a * 7 + cx) ; z = z - h * np.clip(1 - (q / b)**2, 0, 1)**.8 + .24 * np.exp(-((q / b - 1.12) / .16)**2) * (1 + .15 * np.sin(a * 5 + 1))
    return z


def _crater():
    ambiente((236, 212, 176), 9, 60, (112, 90, 156), (204, 176, 196), 8, (255, 246, 230)); cielo([(0, (70, 142, 206)), (.45, (146, 196, 220)), (.68, (246, 222, 176)), (1, (246, 222, 176))], ((.30, .46, .22), (.72, .50, .22))); monte(); m = tronco(); ho = copas(((106, 158, 92), (86, 136, 86)), ((136, 180, 92), (112, 160, 86))); [arbol(i, *q, ho, m[0]) for i, q in enumerate(((-5.6, 11, 1.4), (5.6, 12, 1.5), (-8, 16, 1.7), (8.4, 17, 1.8)))]; cerca(7.4, -6, 6.6, m)
    t = M('tierra', manchas((214, 172, 124), (192, 146, 106), 1.1, .5, (1, 1, 1), (1.5, .012), (228, 190, 142))); suelo('tierra', (-4.2, 4.2), (-6, 6), 0, t, 200, _hoyos); suelo('lejos', (-24, 24), (5.9, 46), -.01, M('pasto_c', manchas((138, 176, 98), (114, 154, 90), .5, .5)), 1); [suelo(f'lado{s}', (4.15, 24) if s > 0 else (-24, -4.15), (-9, 6), -.01, bpy.data.materials['pasto_c'], 1) for s in (-1, 1)]
    ng, g = luz('grieta', (72, 40, 44)), np.random.default_rng(7)                                                        # grietas en estrella
    for cx, cy, r, _ in HOYOS:
        for i in range(11):
            a = i * 2 * math.pi / 11 + g.uniform(-.2, .2); q = [np.array([cx + r * 1.34 * math.cos(a), cy + r * 1.34 * math.sin(a)])]; n = g.integers(3, 6); V = []
            for _ in range(n): a += g.uniform(-.5, .5); q.append(q[-1] + g.uniform(.16, .34) * np.array([math.cos(a), math.sin(a)]))
            for j, p in enumerate(q): w = .030 * (1 - j / n); d = np.array([-math.sin(a), math.cos(a)]) * w; z = float(_hoyos(*p)) + .008; V += [(*(p + d), z), (*(p - d), z)]
            objeto('gr', V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n)], ng, th=0, fuera=False)
    for i, (cx, cy, r, h) in enumerate(HOYOS):                                                                         # las placas, clavadas en el fondo
        w = L.pesas(TEX, f'pesa{i}'); w.scale = (2.3,) * 3; w.location = (cx + (.04 if i else -.04), cy + .10, .33); w.rotation_euler = (rad(-14), rad(9 if i else -11), rad(-8 if i else 10))
    r1, r2 = M('terron', manchas((196, 148, 108), (168, 122, 96), 2, .5)), M('terron2', (226, 186, 138)); [roca(f'te{i}', (x, y, z), (k, k * .9, k * .8), (r1, r2)[i % 3 == 0], 30 + i, 14, .010, base=False) for i, (x, y, z, k) in enumerate([(c[0] + g.uniform(-.95, .95), c[1] + g.uniform(.55, 1.0), g.uniform(1.0, 3.4), g.uniform(.05, .17)) for c in HOYOS for _ in range(17)]) if abs(x + .18) > .42 or z > 2.3]
    pv = [M('polvo1', (250, 230, 194), edge=(.25, -.25), sombra=False), M('polvo2', (240, 210, 168), edge=(.35, -.1), sombra=False)]
    for i, (cx, cy, r, _) in enumerate(HOYOS):                                                                         # columnas de polvo
        for j in range(22): a = g.uniform(0, 2 * math.pi); h = g.uniform(0, 1)**1.4; q = r * (1.15 - .55 * h + .5 * max(0, h - .6)) * g.uniform(.7, 1.15); k = g.uniform(.22, .42) * (1 - .25 * h); y = cy + .75 + .5 * abs(math.sin(a)); torno(f'co{i}{j}', [(max(.001, k * math.cos(rad(t))), k * .88 * math.sin(rad(t))) for t in np.linspace(-90, 90, 9)], pv[j % 2], (cx * 1.22 + q * .8 * math.cos(a), y, .15 + 3.1 * h), th=0, n=20)


def crater(act):
    _crater(); lee((-.18, 1.75), 4, L.QUIETO, 'firme'); h = humano(act, (.80, -.30), -10, VUELA, 'susto', z=.55, piso=False); h.location.z = .46; ch = M('chancla', (34, 34, 42)); caja('chan', (.10, -.5, 2.42), (.16, .40, .05), ch, .016, giro((0, 1, 0), 40) @ giro((1, 0, 0), 30)); tubo('chan_t', [np.array((.10, -.5, 2.42)) + (giro((0, 1, 0), 40) @ giro((1, 0, 0), 30)) @ np.array(q) for q in ((-.08, -.07, .02), (-.045, -.07, .11), (.045, -.07, .11), (.08, -.07, .02))], .026, ch)
    return (0, -6.7, 2.45), (0, .6, 1.42), 32


# ---------- semana 7: el tronco ----------
def _bosque():
    ambiente((192, 226, 172), 7, 34, (78, 92, 146), (162, 186, 188), 7, (240, 252, 236)); im = degradado(1000, 1300, [(0, (92, 164, 124)), (.45, (164, 214, 156)), (.70, (232, 244, 190)), (1, (190, 222, 160))]); lona('cielo', im, (0, 40, 12), 44, 57)
    m = tronco(); bk = [M('tr_a', manchas((128, 100, 86), (102, 78, 76), 1.6, .5, (2.4, 2.4, .35), (3.2, .02))), M('tr_b', manchas((112, 98, 92), (90, 78, 84), 1.6, .5, (2.4, 2.4, .35)))]; g = np.random.default_rng(12)
    for i, (x, y, r) in enumerate(((-3.1, 4.2, .62), (3.3, 5.0, .72), (-1.7, 9.5, .55), (1.9, 11, .62), (-5.2, 9, .8), (5.6, 10.5, .85), (-3.6, 16, .7), (.2, 19, .6), (4.0, 18, .75), (-7, 17, .9), (7.4, 18, .9))):
        torno(f'gt{i}', [(r * 1.75, -.1), (r * 1.3, .22), (r * 1.06, .75), (r, 1.6), (r * .92, 5), (r * .84, 13)], bk[i % 2], (x, y, 0), (.02 * (-1)**i, 0, 1), 18, th=.02)
        if i < 6: [tubo(f'ra{i}{j}', [(x + r * .9 * math.cos(a), y + r * .9 * math.sin(a), .30), (x + r * 1.7 * math.cos(a), y + r * 1.7 * math.sin(a), .10), (x + r * 2.6 * math.cos(a + .2), y + r * 2.6 * math.sin(a + .2), -.04)], r * .20, bk[i % 2]) for j, a in enumerate(np.arange(5) * 1.25 + 3.4)]
    ho = copas(((66, 142, 92), (50, 118, 86)), ((112, 178, 92), (84, 152, 86)))
    for i, (x, y, z, k) in enumerate(((-3.2, 4.0, 5.0, 1.5), (3.4, 4.6, 5.1, 1.6), (0, 9, 7.4, 2.0), (-4.6, 8, 6.0, 1.9), (4.8, 9, 6.4, 2.0), (-1.8, 15, 8.8, 2.4), (2.6, 16, 9, 2.4))): o = ho[i % 4].copy(); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (1.5 * k, 1.1 * k, .85 * k)
    pasto(((104, 162, 96), (80, 138, 88), (136, 188, 104)), ((66, 132, 82), (142, 190, 98), (96, 158, 88)), n=1300, alto=(.12, .34), zona=(-6, 6, -3, 12)); [haz(f'sol{i}', [(x, y, 8), (x + w, y, 8), (x + 2.3 + w * 1.4, y, 0), (x + 2.3, y, 0)], (255, 252, 206), a) for i, (x, y, w, a) in enumerate(((-3.4, 3, 1.0, .34), (-1.4, 5.5, 1.4, .30), (.6, 7.5, 1.0, .26)))]
    poste('tronco_e', 0, .55, 2.05, .23, m, (.92, 1.62)); [cil(f'br{i}', a, b, .045, m[0], .035, 10) for i, (a, b) in enumerate((((.15, .5, 1.76), (.62, .28, 1.84)), ((-.15, .5, 1.30), (-.60, .26, 1.24)), ((.15, .5, .72), (.56, .22, .62))))]
    s = M('astilla', (244, 212, 160), sombra=False); [caja(f'as{i}', (g.uniform(-.7, .7), g.uniform(-.5, .3), .015), (.10, .025, .015), s, .003, giro((0, 0, 1), g.uniform(0, 180)), .003) for i in range(16)]; v = M('vendita', (236, 234, 240)); [torno(f'ven{i}', [(.05, 0), (.05, .07)], v, c, e, 18, th=.005) for i, (c, e) in enumerate((((-.42, -.80, 0), (0, 0, 1)), ((-.25, -.86, 0), (0, 0, 1))))]; tubo('ven_t', [(-.42, -.80, .005), (-.60, -.95, .01), (-.85, -.86, .008), (-1.0, -1.05, .008)], .014, v, 6)


def bosque(act):
    _bosque(); lee((-.72, .10), 26, L.GUARDIA, 'firme'); humano(act, (.80, .02), -18, {**L.GUARDIA, 'dirs': {**L.GUARDIA['dirs']}}, 'decidido'); return (0, -6.3, 1.25), (0, .4, 1.62), 34


# ---------- semana 12: la arena del examen ----------
def manos_piedra(m):
    """Las manos gigantes que hacen el sello, al fondo de la arena."""
    def f(p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); d = cap(q, (.95, .25, -1.6), (.34, .05, .10), .50, .34); d = smin(d, box(q, (.24, 0, .52), (.17, .28, .42), .12), .12)
        for i in range(3): d = smin(d, cap(p, (-.30, -.34 - .02 * i, .28 + .24 * i), (.30, -.36, .32 + .24 * i), .115, .115), .025)       # dedos trenzados
        d = smin(d, cap(q, (.105, -.08, .86), (.085, -.05, 1.95), .120, .095), .05); d = smin(d, cap(q, (.30, -.10, .75), (.13, -.36, 1.10), .11, .095), .05); return d
    ob, v = P.mesh_from('manos', f, (-1.6, -.75, -1.6), (1.6, .85, 2.15), .032); ob.data.materials.append(m); P.outline(ob, .012); return ob


smin, cap, box = P.smin, P.cap, P.box
def _arena():
    ambiente((52, 74, 88), 10, 46, (74, 70, 124), (134, 138, 172), 9, (226, 246, 226)); mu = M('muro_a', ladrillo('xz', 1.5, .75, .018, (150, 146, 142), (136, 134, 138), (78, 74, 92))); mz = M('muro_b', ladrillo('yz', 1.5, .75, .018, (124, 122, 130), (112, 112, 124), (70, 68, 88)))
    pared('fondo', (-6, 12), (6, 12), 0, 14, mu); pared('izq', (-6, 12), (-6, -9), 0, 14, mz); pared('der', (6, -9), (6, 12), 0, 14, mz); suelo('piso', (-6, 6), (-9, 12), 0, M('losas', ladrillo('xy', 1.1, 1.1, .022, (178, 170, 156), (162, 156, 148), (96, 88, 98), 0)), 1)
    ob = manos_piedra(M('estatua', manchas((186, 178, 160), (164, 156, 148), 1.1, .5, (1, 1, 1), (.9, .012)))); ob.scale = (2.1,) * 3; ob.location = (0, 9.6, 3.55); [caja(f'base{i}', (0, 9.4, z), t, M('base_e', (128, 122, 128)), .05) for i, (z, t) in enumerate(((.35, (7.4, 3.4, .7)), (.95, (6.2, 2.8, .5))))]
    hi, pi = M('barandal', (96, 122, 126)), M('pasillo', (112, 106, 114))
    for s in (-1, 1):
        caja(f'pas{s}', (s * 5.3, 1.5, 4.0), (1.5, 21, .3), pi, .03); [cil(f'bar{s}{i}', (s * 4.6, -9, z), (s * 4.6, 12, z), .05, hi, n=8) for i, z in enumerate((4.62, 5.05))]; [cil(f'bp{s}{i}', (s * 4.6, y, 4.1), (s * 4.6, y, 5.05), .04, hi, n=8) for i, y in enumerate(np.arange(-3, 12, 1.4))]; [caja(f'col{s}{i}', (s * 5.75, y, 7), (.5, .7, 14), M('columna', (142, 134, 134)), .05) for i, y in enumerate((1.5, 5.5, 9.5))]
    [cartel(f'pend{s}', (s * 3.25, 11.9, 6.9), 1.5, 4.2, lambda d, w, h: (d.rectangle([0, 0, w, h], fill=(58, 112, 96, 255)), d.rectangle([w * .07, 0, w * .93, h * .97], outline=(226, 206, 140, 255), width=22), d.text((w / 2, h * .42), '忍', font=F(w * .66, True), fill=(240, 230, 196, 255), anchor='mm', stroke_width=16, stroke_fill=(240, 230, 196, 255)))) for s in (-1, 1)]
    g = np.random.default_rng(3); pt = M('piedra_a', manchas((186, 176, 160), (150, 142, 140), 2, .5)); cx = -.62; objeto('hoyo', [(cx + 1.0 * (1 + .12 * math.sin(5 * t)) * math.cos(t), .5 + .85 * (1 + .12 * math.sin(6 * t)) * math.sin(t), .004) for t in np.linspace(0, 2 * math.pi, 61)[:-1]], [tuple(range(60))], M('hoyo', manchas((128, 116, 120), (104, 96, 108), 3, .5)), th=0, fuera=False)
    for i in range(13): a = i * 2 * math.pi / 13 + g.uniform(-.15, .15); p = np.array([cx + .95 * math.cos(a), .5 + .82 * math.sin(a), .10]); caja(f'lo{i}', p, (.34, .28, .10), pt, .015, giro((0, 0, 1), math.degrees(a)) @ giro((0, 1, 0), -34), .010)
    for i in range(30): a = g.uniform(0, 2 * math.pi); q = g.uniform(.75, 1.5); k = g.uniform(.04, .13); roca(f'fl{i}', (cx + q * math.cos(a), .75 + q * .8 * abs(math.sin(a)) - .2, g.uniform(.35, 3.3)), (k, k * .9, k), pt, 50 + i, 13, .008, base=False)
    halo('au1', (cx, 1.25, 1.5), 2.1, (110, 255, 160), .42); halo('au2', (cx, 1.15, 1.1), 1.35, (220, 255, 200), .55); V, Q = [], []                 # llamas de chakra verde
    for i in range(20): a = g.uniform(-1, 1); x = cx + a * .82; h = g.uniform(1.1, 2.7) * (1.1 - .55 * abs(a)); w = g.uniform(.04, .10); y = .98 + .1 * g.uniform(-1, 1); n = len(V); V += [(x - w, y, .05), (x + w, y, .05), (x + w * 1.1 + a * .12, y, h * .5), (x + a * .30, y, h), (x - w * .6 + a * .12, y, h * .55)]; Q.append((n, n + 1, n + 2, n + 3, n + 4))
    s = P.NT('chakra'); transparente(s, lin((170, 255, 178)), .50); objeto('chakra', V, Q, s.m, th=0, fuera=False)


def arena(act):
    _arena(); lee((-.62, .5), 10, OCHO, 'furia', tipo='lee_puertas'); humano(act, (.86, .15), -14, PUJA, 'dolor'); halo('pf', (.98, .75, .55), .55, (214, 232, 170), .75); return (0, -6.2, .95), (0, .6, 1.95), 33


# ---------- dia 100: amanece de golpe, con olas ----------
def ola(name, x, y, k, m, s=1):
    a = np.linspace(0, 1, 40); V, Q, C_ = [], [], []; pts = np.c_[-1.5 + 2.4 * a, 1.25 * np.sin(np.clip(a, 0, 1) * math.pi * .55)**2.2]; r = np.linspace(0, 1, 26); t = rad(80) - r * rad(275); q = .40 * (1 - .72 * r); c0 = pts[-1] - [math.cos(rad(80)) * .40, math.sin(rad(80)) * .40]; rizo = np.c_[c0[0] + q * np.cos(t), c0[1] + q * np.sin(t)]; lomo = np.vstack([pts, rizo]); base = [[rizo[-1][0] - .05, .5], [.35, .25], [1.1, 0], [-1.5, 0]]
    im = Image.new('RGBA', (1000, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im); T = lambda p: [(300 + 300 * u * 1.0, 560 - 300 * w) for u, w in p]
    d.polygon(T(np.vstack([lomo, base])), fill=(52, 146, 176, 255)); d.polygon(T(np.vstack([pts[8:] + [-.02, -.20], rizo[:12] * [1, 1] + [-.03, -.13], [[.5, .4], [.0, .1], [-1.0, 0]]])), fill=(92, 188, 200, 255)); g = np.random.default_rng(int(abs(x) * 10))
    for i, (u, w) in enumerate(lomo[14:]): e = g.uniform(8, 17) * (1 + .5 * (i > 24)); X, Y_ = T([(u, w)])[0]; d.ellipse([X - e, Y_ - e, X + e, Y_ + e], fill=(255, 248, 232, 255))
    for _ in range(26): X, Y_ = T([(g.uniform(-.1, 1.35), g.uniform(.95, 1.70))])[0]; e = g.uniform(2, 7); d.ellipse([X - e, Y_ - e, X + e, Y_ + e], fill=(255, 250, 240, 255))
    for h in (.12, .30, .50): d.line(T([(-1.2 + h * 1.5 + .7 * v, h * 1.0 * (v * .9 + .25) + .02) for v in np.linspace(0, 1, 12)]), fill=(200, 238, 232, 255), width=7)
    im = im if s > 0 else im.transpose(Image.FLIP_LEFT_RIGHT); lona(name, im, (x, y, .80 * k), 3.33 * k, 2. * k)


def _dia100(flor=(0, -1.05, .95)):
    ambiente((255, 214, 150), 12, 80, (136, 92, 146), (222, 168, 176), 8, (255, 238, 214))
    def rayos(im):
        for k in range(22): a, b = rad(180 + 180 * k / 22), rad(180 + 180 * (k + .45) / 22); o = Image.new('RGBA', im.size); ImageDraw.Draw(o).polygon([(700, 1235), (700 + 2400 * math.cos(a), 1235 + 2400 * math.sin(a)), (700 + 2400 * math.cos(b), 1235 + 2400 * math.sin(b))], fill=(255, 246, 190, 62)); im.alpha_composite(o)
    cielo([(0, (214, 84, 84)), (.35, (240, 126, 84)), (.55, (252, 178, 96)), (.70, (255, 232, 150)), (1, (255, 232, 150))], ((.27, .52, .20), (.75, .49, .22), (.24, .63, .16), (.78, .62, .16)), ((255, 238, 200), (252, 186, 140), (222, 122, 118)), extra=rayos, seed=8); halo('sh', (0, 60, 5.5), 17, (255, 250, 200), .85); torno('sol', [(5.2, 0), (5.2, .01)], luz('sol', (255, 250, 214)), (0, 59, 4.6), (0, -1, 0), 64, th=0)
    agua('mar', (-40, 40), (3.4, 58), -.25, ((40, 126, 162), (70, 164, 184), (246, 186, 128), (255, 244, 206)), 1., (.6, 1.4), .8, .63); lu = luz('reflejo', (255, 242, 184)); g = np.random.default_rng(2); [objeto(f're{i}', [(-w, y, -.22), (0, y - .12 - y * .006, -.22), (w, y, -.22), (0, y + .12 + y * .006, -.22)], [(0, 1, 2, 3)], lu, th=0, fuera=False) for i, (y, w) in enumerate((y, g.uniform(.6, 1.6) * (.6 + y * .05)) for y in np.arange(9, 56, 1.7))]
    ola('ola1', -2.35, 6.2, 1.75, None, 1); ola('ola2', 2.45, 5.6, 1.70, None, -1); ola('ola3', -.2, 13, 1.5, None, 1)
    al = lambda x, y: -.9 * np.clip((y - 2.1 - .25 * np.sin(x * 1.7)) / 1.0, 0, 1)**1.4 + .03 * np.sin(x * 1.3) * np.sin(y); suelo('pasto', (-9, 9), (-9, 3.6), 0, M('pasto', manchas((170, 178, 88), (140, 152, 84), .7, .5, (1, .6, 1), None, (206, 198, 100))), 90, al); ms = [M(f'h{i}', c, tono=False) for i, c in enumerate(((116, 142, 76), (208, 200, 98), (156, 170, 84)))]; hierba('mata', (-4, 4, -3, 2.4), 650, ms, (.08, .24), 2, lambda x, y: abs(x) < 1.5 and y < 1.2, al); hierba('corta', (-2, 2, -2.6, 1.6), 260, ms, (.03, .08), 5, z=al)
    [roca(f'ro{i}', (x, y, -.1), (k, k * .8, k * .8), M('roca_m', manchas((190, 138, 130), (150, 104, 124), 1.2, .5)), 20 + i, 20, .014) for i, (x, y, k) in enumerate(((-2.5, 2.5, .55), (2.7, 2.3, .62), (-3.4, 1.7, .4), (1.9, 3.0, .30)))]; flor and narciso(*flor)


def dia100(act):
    _dia100(); d = D(brazo_L=(.72, -.62, .10), antebrazo_L=(.25, -.85, .55), mano_L=(.0, -1, .10)); PD = {**L.PULGAR, 'rot': {'mano.L': ((0, 1, 0), 30)}}; esp = lambda p: {**p, 'dirs': {k.replace('.L', '.#').replace('.R', '.L').replace('.#', '.R'): (-v[0], *v[1:]) for k, v in p['dirs'].items()}, 'rot': {'mano.R': ((0, 1, 0), -30)}, 'pul': 'R'}
    lee((-.56, .15), 12, esp(PD), 'feliz'); humano(act, (.60, .10), -10, PD, 'feliz'); return (0, -6.1, 1.25), (0, .5, 1.60), 34


SETS = dict(patio=patio, campo=campo, muralla=muralla, crater=crater, bosque=bosque, arena=arena, dia100=dia100)


def monta(n, tex, vacio=False):
    global TEX; TEX = os.path.join(tex, 'tex_e_' + (n if isinstance(n, str) else 'x')); os.makedirs(TEX, exist_ok=True); EXTRA.clear(); sc, cam = E.monta(SETS[n] if isinstance(n, str) else n, TEX, vacio); tinte_personajes(EXTRA)
    for r in EXTRA:
        for o in r.children: o.hide_render = vacio
    return sc, cam


if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; H = 1920; va = '--vacio' in a; a = [x for x in a if x != '--vacio']
    if '--res' in a: i = a.index('--res'); H = int(a[i + 1]); del a[i:i + 2]
    os.makedirs(out, exist_ok=True)
    for n in a or SETS:
        t = time.time(); sc, cam = monta(n, out, va); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; t1 = time.time(); sc.render.filepath = os.path.abspath(f'{out}/s_{n}.png'); bpy.ops.render.render(write_still=True); print(n, 'arma', round(t1 - t, 1), 's, render', round(time.time() - t1, 1), 's', flush=True)
