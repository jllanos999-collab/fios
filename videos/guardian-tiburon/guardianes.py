"""Los otros cinco de la Orden: itzel (Colibri), tadeo (Tortuga), nara (Buho), ciro (Escorpion de Fuego), bruno (Rinoceronte). Disenos originales.
python guardianes.py SALIDA quien toma... [--res N] [--blend ARCHIVO]"""
from orden import *
import cara
from PIL import Image, ImageDraw
from personaje import FT


# ---------- cuerpo ----------
class Cuerpo:
    """Traje interior pegado. an: ancho de pecho, ci: cintura, ca: cadera, g: grosor de brazos y piernas."""
    def __init__(s, an=1., ci=1., ca=1., g=1.): s.an, s.ci, s.ca, s.g = an, ci, ca, g; s.rb = (.050 * g, .041 * g); s.ra = (.043 * g, .034 * g); s.rm = (.076 * g, .054 * g); s.rp = (.052 * g, .040 * g)
    def torso(s, p0):
        p = mir(p0); d = ell(p, (0, .008, 1.255), (.146 * s.an, .092 * (.4 + .6 * s.an), .165)); d = smin(d, ell(p, (0, .008, 1.065), (.106 * s.ci, .080 * s.ci, .160)), .07); d = smin(d, ell(p, (0, .010, .930), (.124 * s.ca, .096 * (.3 + .7 * s.ca), .105)), .05)
        return smin(d, cap(p, (0, .020, 1.365), (.145, .015, 1.350), .042, .044 * s.g), .05)
    def todo(s, p0):
        p = mir(p0); d = s.torso(p0); d = smin(d, smin(cap(p, SH, EL, *s.rb), cap(p, EL, WR, *s.ra), .015), .035); d = smin(d, smin(cap(p, HP, KN, *s.rm), cap(p, KN, AN, *s.rp), .02), .035); return smin(d, cap(p, (0, .018, 1.36), (0, .012, 1.44), .056, .052), .03)


def frente(f, z, x=0, atras=False):
    y = np.linspace(-.5, .1, 3000) if not atras else np.linspace(.6, -.05, 3000); return y[np.argmax(f(np.stack([y * 0 + x, y, y * 0 + z], -1)) < 0)]


# ---------- rostro ----------
NEG = (26, 18, 26, 255)
CARAS = dict(
    itzel=dict(piel=(188, 124, 88), iris=(40, 150, 150), pelo=(30, 22, 34), ce=.0052, gi=.0030, ojo=1.10, boca='sonrisa', pest=1, tam=(.93, .95, .97)),
    tadeo=dict(piel=(166, 108, 76), iris=(92, 66, 40), pelo=(70, 44, 32), ce=.0082, gi=.0000, ojo=.92, boca='sonrisa', tam=(1.10, 1.04, .99), barba=1),
    nara=dict(piel=(112, 74, 60), iris=(196, 170, 255), pelo=(36, 28, 48), ce=.0050, gi=.0035, ojo=1.05, boca='seria', pest=1, tam=(.92, .95, .98)),
    ciro=dict(piel=(140, 88, 62), iris=(240, 130, 30), pelo=(32, 22, 26), ce=.0080, gi=.0070, ojo=.88, boca='ladeada', tam=(1.0, 1.0, 1.0), pinta='ciro'),
    bruno=dict(piel=(212, 160, 128), iris=(96, 104, 120), pelo=(108, 92, 84), ce=.0098, gi=.0075, ojo=.74, boca='seria', tam=(1.10, 1.05, 1.04), barba=2))
GESTOS = dict(decidido={}, feliz=dict(boca='risa', cerrado=1, gi=-.002), dolor=dict(boca='aprieta', gi=.010, ab=.6), susto=dict(boca='o', gi=-.006, ab=1.25, pu=.6), serio=dict(boca='seria'))


def rostro(quien, expr, out):
    e = dict(ab=1, pu=1, cerrado=0, barba=0, pest=0, pinta=''); e.update(CARAS[quien]); e.update(GESTOS[expr]); im = Image.new('RGBA', (cara.W, cara.H), (*e['piel'], 0)); d = ImageDraw.Draw(im); pi_ = np.array(e['piel']); SO = (*(pi_ * (.72, .64, .68)).astype(int), 255); T = lambda p, w, c=NEG, t=(.15, .15): cara.stroke(d, p, w, c, t); disc = lambda x, z, r, c, k=1.: d.ellipse([*cara.P(x - r, z + r * k), *cara.P(x + r, z - r * k)], fill=c); pe = (*e['pelo'], 255)
    if e['barba']:
        a = np.linspace(-1, 1, 60); b = e['barba']; sup = [(x * .088, 1.545 + .035 * abs(x)**3 - .022 * (1 - abs(x)**2.4) + .012 * math.exp(-(x / .30)**2)) for x in a]; inf = [(.10, 1.40), (-.10, 1.40)]; cara.poly(d, sup + inf, pe)
        cara.poly(d, [(x * .031, 1.5065 + .011 * (1 - x * x)) for x in a] + [(x * .031, 1.5065 - .011 * (1 - x * x)) for x in a[::-1]], (*(pi_ * .9).astype(int), 255))
    if e['pinta'] == 'ciro':
        for s in (-1, 1): T([(s * .014, 1.665), (s * .030, 1.700), (s * .052, 1.672), (s * .074, 1.720)], .0060, (244, 118, 30, 255), (.6, .6)); T([(s * .034, 1.553), (s * .056, 1.546), (s * .078, 1.556)], .0050, (244, 118, 30, 255), (.6, .6))
    EXX, EZ = .0375, 1.580
    for s in (-1, 1):
        f = lambda x, z: (s * (EXX + x), EZ + z); k = e['ojo']; a = .0098 * k * e['ab']; g = np.linspace(0, 1, 24)
        if e['cerrado']: T([f(-.019, -.003), f(-.006, .006), f(.008, .006), f(.020, -.002)], .0044)
        else:
            up = [f(-.0195 + .040 * q, a * math.sin(math.pi * q**.85)**.75 - .003 + .005 * q) for q in g]; lo = [f(-.0195 + .040 * q, -a * .72 * math.sin(math.pi * q)**.8 - .003 + .005 * q) for q in g]
            cara.poly(d, up + lo[::-1], (250, 250, 250, 255)); r = .0092 * k * e['pu']; disc(s * EXX * 1.0 + .0006, EZ - .0005, r, (*(np.array(e['iris']) * .55).astype(int), 255), min(1, a / r)); disc(s * EXX + .0006, EZ - .0022, r * .74, (*e['iris'], 255), .8 * min(1, a / r)); disc(s * EXX + .0006, EZ, r * .42, (14, 10, 18, 255)); disc(s * EXX - .0030, EZ + .0036, .0025, (255, 255, 255, 255))
            T(up, .0046 + .0010 * e['pest'], t=(.35, .15)); T(lo[5:-3], .0014, t=(.6, .3))
            if e['pest']: T([f(.0175, .003), f(.0225, .0065), f(.0275, .0120)], .0040, t=(.05, .9))
        z = .0235; gi = e['gi']; T([f(-.0210, z - gi), f(-.004, z + .0025), f(.012, z + .0035 + gi * .5), f(.0290, z - .003 + gi * .7)], e['ce'], pe, (.10, .75))
    T([(.0035, 1.5620), (.0085, 1.5450), (.0005, 1.5385), (-.0060, 1.5400)], .0026, SO); z = 1.5080; b = e['boca']; o = 0 if e['barba'] else 1
    if b == 'sonrisa': T([(-.0230, z + .0030), (-.008, z - .0030), (.009, z - .0030), (.0245, z + .0050)], .0030); T([(-.008, z - .0105), (.008, z - .0105)], .0016, SO)
    elif b == 'seria': T([(-.0200, z - .0008), (0, z + .0012), (.0200, z - .0008)], .0030); T([(-.008, z - .0095), (.008, z - .0095)], .0016, SO)
    elif b == 'ladeada': T([(-.0190, z - .001), (.002, z - .002), (.0240, z + .0070)], .0032); T([(.0255, z + .010), (.0275, z + .004)], .0016, SO)
    elif b == 'risa': g = np.linspace(-1, 1, 30); cara.poly(d, [(x * .024, z + .006) for x in g] + [(x * .024, z + .006 - .019 * math.sqrt(1 - x * x)) for x in g[::-1]], (96, 24, 34, 255)); cara.poly(d, [(-.021, z + .006), (.021, z + .006), (.018, z), (-.018, z)], (252, 250, 246, 255)); T([(-.025, z + .007), (0, z + .0055), (.025, z + .007)], .0026)
    elif b == 'aprieta': cara.poly(d, [(-.021, z + .005), (.021, z + .005), (.019, z - .006), (-.019, z - .006)], (252, 250, 246, 255)); T([(-.022, z + .005), (.022, z + .005)], .0026); T([(-.020, z - .006), (.020, z - .006)], .0026); T([(-.021, z), (.021, z)], .0012)
    elif b == 'o': disc(0, z - .003, .0095, NEG, 1.35); disc(0, z - .005, .0065, (120, 34, 44, 255), 1.3)
    im.save(out)


def base(quien, c, traje, tex, expr='decidido', guante=None):
    """Esqueleto, traje interior, manos, cabeza con su cara y botas."""
    arm = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in P.bones():
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True; k = CARAS[quien]
    def add(ob, mat, th=.0028): ob.data.materials.append(mat); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; th and P.outline(ob, th); return ob
    rigido = lambda ob, h: ob.vertex_groups.new(name=h).add(range(len(ob.data.vertices)), 1, 'REPLACE')
    ob, v = P.mesh_from('traje', c.todo, (-.66, -.30, .08), (.66, .30, 1.50), .0085); P.set_weights(ob, v, [b[0] for b in P.bones() if not b[0].startswith(('d', 'pul', 'cola', 'mano', 'pie.', 'cabeza', 'cuello'))]); P.attr(ob, 'costura', .0026 - ab(ab(v[:, 0]) - .104 + .10 * ab(v[:, 2] - 1.08)) - 9 * (v[:, 2] < .92)); add(ob, P.toon('g_traje', lin(*traje), [('costura', lin(*[q * .55 for q in traje]))]))
    for s in (1, -1):
        L_ = 'LR'[s < 0]; M = np.array([s, 1, 1]); ob, v = P.mesh_from('mano' + L_, lambda p: P.sdf_hand(p * M), *(sorted(q) for q in ()), h=.0040) if 0 else P.mesh_from('mano' + L_, lambda p: P.sdf_hand(p * M), tuple(np.minimum(np.array((.50, -.12, .76)) * M, np.array((.76, .12, 1.03)) * M)), tuple(np.maximum(np.array((.50, -.12, .76)) * M, np.array((.76, .12, 1.03)) * M)), .0040)
        P.set_weights(ob, v, [f'mano.{L_}', f'antebrazo.{L_}'] + [b[0] for b in P.bones() if b[0].endswith(L_) and b[0].startswith(('d', 'pul'))], sharp=9.); add(ob, P.toon('g_guante', lin(*(guante or traje))), .0024)
    tm = np.array(k['tam']); C0 = A3(0, .010, 1.50); hd = lambda p: smin(L.sdf_cabeza((p - C0) / tm + C0) * tm.min(), ell(mir(p), A3(.092 * tm[0], .022, 1.578), (.012, .024, .032)), .008)
    ob, v = P.mesh_from('cabeza', hd, (-.14, -.17, 1.42), (.14, .17, 1.80), .0038); u = (v - C0) / tm + C0; a = ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT'); q = np.zeros_like(v); q[:, 0] = (u[:, 0] - cara.X0) / (cara.X1 - cara.X0); q[:, 1] = (u[:, 2] - cara.Z0) / (cara.Z1 - cara.Z0); a.data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); P.attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1]); path = f'{tex}/{quien}_{expr}.png'; os.makedirs(tex, exist_ok=True); rostro(quien, expr, path); rigido(ob, 'cabeza'); add(ob, P.toon('g_cara', lin(*k['piel']), img=bpy.data.images.load(path), edge=-.05, cast=False), .0022)
    ob, v = P.mesh_from('cuello', lambda p: cap(p, (0, .018, 1.34), (0, .012, 1.53), .050 * c.g**.5, .046 * c.g**.5), (-.09, -.09, 1.33), (.09, .10, 1.56), .005); P.set_weights(ob, v, ['pecho', 'cuello', 'cabeza']); add(ob, P.toon('g_cuello', lin(*k['piel'])), .0022)
    return rig


# ---------- piezas comunes ----------
no = lambda v: -np.ones(len(v)); MB = dict(junta=no, canal=no)
def con_(**k): return {**MB, **k}
hexa = lambda u, v, w: (lambda q: .0030 - q * w)(_hx(u / w, v / w))
def _hx(x, y):
    """Distancia al borde del panal."""
    s = np.array([1, 1.7320508]); a = np.stack([x, y], -1); f = lambda q: ab(q - s * np.round(q / s)); g = lambda q: .5 - np.maximum(q[..., 0], q[..., 0] * .5 + q[..., 1] * .8660254); return np.maximum(g(f(a)), g(f(a + s / 2)))


def pluma(t, n, p, d, largo, ancho, lat, mat, pesos, th=.006, comba=0.):
    p, d, l = (np.array(q, float) for q in (p, d, lat)); d /= np.linalg.norm(d); l -= (l @ d) * d; l /= np.linalg.norm(l); nr = np.cross(d, l) * comba * largo
    aleta(t, n, [(tuple(p - l * ancho * .28), None), (tuple(p + l * ancho * .28), tuple(p + l * ancho * 1.05 + d * largo * .52 + nr)), (tuple(p + d * largo + nr * .6), tuple(p - l * ancho * 1.05 + d * largo * .52 + nr))], th, pesos, mat, False, filo=.22, k=7)


def brazales(t, c, g=.012, r0=.12, r1=.96, pico=.20, **k):
    out = -np.array(F_PALM) / np.linalg.norm(F_PALM); t.placa('brazal', lambda p: cap(p, EL, WR, c.ra[0] + .006, c.ra[1] + .006), lambda p: np.maximum(r0 - pico * np.clip((p - EL) @ out / .06, -1, 1) - tr(p, EL, WR), tr(p, EL, WR) - r1) * .27, ((.20, -.18, .88), (.72, .18, 1.44)), {'antebrazo.*': 1}, g=g, borde=.007, lados=True, **k)
    t.placa('dorso', P.sdf_hand, lambda p: mx((tr(p, EL, WR) - 1.36) * .27, (.98 - tr(p, EL, WR)) * .27, -((p - WR) @ out) + .002), ((.48, -.12, .78), (.74, .12, 1.05)), {'mano.*': 1}, h=.0034, g=.008, borde=.004, lados=True, marcas=MB)


def piernas(t, c, g=.012, alto=.50, bajo=.10, pico=.07, rod=.075, mat2=None, marcas=None, bota=None):
    fr = lambda p: np.arctan2(p[..., 0] - .127, -(p[..., 1] - .005)); t.placa('greba', lambda p: cap(p, KN, AN, *c.rp), lambda p: np.maximum(p[..., 2] - alto + pico * np.clip(ab(fr(p)) / 1.2, 0, 1.4), bajo - p[..., 2]), ((.0, -.15, .05), (.27, .16, alto + .05)), {'pierna.*': 1}, g=g, borde=.008, lados=True, marcas=marcas or con_(canal=lambda v: np.where(v[:, 1] < 0, .0032 - ab(ab(v[:, 0]) - .127) - 9 * (v[:, 2] > alto - .05), -1)))
    if rod: t.placa('rodilla', lambda p: smin(cap(p, HP, KN, *c.rm), cap(p, KN, AN, *c.rp), .03), lambda p: np.maximum(np.hypot(p[..., 0] - KN[0], (p[..., 2] - KN[2] - .03) * .72) - rod, p[..., 1] + .02), ((.0, -.20, .36), (.25, .05, .68)), {'pierna.*': .5, 'muslo.*': .5}, g=g + .008, borde=.007, lados=True, mat=mat2, marcas=MB)
    pie = lambda p: smin(P.sdf_sock(p) - .006 * c.g, box(p, (.139, -.078, .020), (.040 * c.g**.5, .135, .012), .014), .03); t.suelta('bota', pie, ((.03, -.33, -.02), (.26, .13, .20)), {'pie.*': 1}, bota or mat2 or t.mat, .0052, marcas=dict(junta=lambda v: .0026 - ab((v[:, 1] + .06) / .045 - np.round((v[:, 1] + .06) / .045)) * .045 - 9 * (v[:, 1] > -.05) - 9 * (v[:, 2] < .028)), lados=True)


def quijotes(t, c, g=.010, marcas=None, mat=None, z=(.62, .80)): t.placa('quijote', lambda p: cap(p, HP, KN, *c.rm), lambda p: mx(p[..., 2] - z[1] - .3 * (p[..., 0] - .11), z[0] - .05 * ab(np.sin(np.arctan2(p[..., 0] - .11, -p[..., 1]))) - p[..., 2], p[..., 1] - .045), ((.0, -.17, .52), (.30, .17, .92)), {'muslo.*': 1}, g=g, borde=.008, lados=True, marcas=marcas or MB, mat=mat)


def hombros(t, c, R, capas=3, g=.012, paso=.045, k0=.014, sep=.030, marcas=None, lados=True, mat=None, onda=.010, fr=26, baja=1.27, cx=.205):
    S0 = A3(cx, .012, 1.385); n = A3(.80, 0, -.60); s_ = ('*',) if lados else ()
    for i in range(capas):
        e = np.array(R) * (1 - .10 * i); t.placa(f'hombro{i}', lambda p, i=i, e=e: ell(p, S0 + n * sep * i, e), lambda p, i=i: np.maximum(np.maximum((p - S0) @ n - k0 - paso * i - onda * np.cos((p[..., 1] - .012) * fr), .118 + .02 * i - p[..., 0]), baja - .05 * i - p[..., 2]), ((.09, -.24, 1.08), (.52, .26, 1.62)), {'hombro.*': .55, 'brazo.*': .45}, h=.0044, g=g, borde=.009, lados=True, marcas=marcas or MB, mat=mat)


def peto(t, c, abajo, escote=.095, lado=(.250, .206, .180, .172), g=.014, **k): t.placa('peto', c.torso, lambda p: mx(np.interp(ang(p), [0, .5, 1.2, 2.2, 3.15], abajo) - p[..., 2], escote - np.hypot(p[..., 0], p[..., 1] - .012) - np.clip(1.40 - p[..., 2], 0, 9) * 1.5, (ab(p[..., 0]) - np.interp(p[..., 2], [1.10, 1.22, 1.30, 1.40], np.array(lado) * (.4 + .6 * c.an))) * .9), ((-.34, -.30, .90), (.34, .30, 1.47)), ['pecho', 'torso', 'cadera'], h=.0044, g=g, borde=.010, alto=.005, **k)


def cinto(t, c, mat, z=.955, w=.024, g=.014): t.placa('cinto', c.torso, lambda p: ab(p[..., 2] - z + .010 * np.cos(ang(p))) - w, ((-.30, -.26, z - .07), (.30, .26, z + .07)), {'cadera': 1}, g=g, borde=.006, mat=mat, marcas=MB)


def yelmo(p, k=(1, 1, 1)): p = mir(p); return smin(ell(p, (0, .018, 1.640), np.array((.114, .132, .122)) * k), ell(p, (0, .000, 1.560), np.array((.100, .108, .100)) * k), .04)
abre = lambda p, w, z1, z0=0: np.minimum(np.minimum(w - ab(p[..., 0]), z1 - p[..., 2]), -p[..., 1] - .012)


def cadena(t, n, pts, r, m, mat, pesos, h=.0045):
    """Cola o trenza de eslabones a lo largo de una curva."""
    Q = _curva(pts, m); f = lambda p: np.minimum.reduce([ell2(p, Q[i], Q[i + 1], r(i / (m - 1))) for i in range(m - 1)]); lo, hi = Q.min(0) - .10, Q.max(0) + .10; return Q, f, lo, hi
def _curva(pts, m): from armadura import _cat; return _cat(pts, np.linspace(0, 1, m))
def ell2(p, a, b, r):
    """Eslabon: elipsoide alineado de a hacia b."""
    c = (a + b) / 2; u = b - a; l = np.linalg.norm(u); u = u / l; w = p - c; y = w @ u; x = np.sqrt(np.maximum((w * w).sum(-1) - y * y, 0)); return (np.hypot(x / r, y / (l * .62)) - 1) * min(r, l * .62)


# ---------- los cinco ----------
LAT = A3(1, 0, 0)
def itzel(rig, c):
    lz = (255, 150, 232); m, cl, hu = placas(lz, ((214, 255, 250), (42, 184, 186), (22, 128, 146), (14, 62, 96)), ((255, 255, 255), (170, 244, 230), (98, 196, 196), (36, 104, 130)), 'it'); mg = metal('it_mag', ((255, 214, 240), (230, 52, 150), (168, 26, 118), (92, 14, 82)), [('raya', (40, 6, 40)), ('junta', (80, 6, 70)), ('filo', ((255, 240, 250), (255, 138, 200), (214, 80, 160), (120, 30, 100))), ('canal', lz)]); t = Taller(rig, c, 'it', m, .0026); PE = {'pecho': 1}
    peto(t, c, [1.105, 1.150, 1.180, 1.16, 1.10], .108, (.200, .176, .150, .140), marcas=con_(canal=lambda v: np.where(v[:, 1] < 0, .0032 - ab(v[:, 2] - 1.225 - .9 * ab(v[:, 0])) - 9 * (ab(v[:, 0]) < .035), -1), junta=no))
    t.placa('gorguera', lambda p: smin(c.torso(p), cap(p, (0, .018, 1.36), (0, .012, 1.44), .056, .052), .03), lambda p: mx(p[..., 2] - 1.455, 1.300 + 1.10 * np.clip(ab(p[..., 0]) - .0, 0, .2) - p[..., 2], p[..., 1] - .02), ((-.16, -.15, 1.27), (.16, .08, 1.48)), PE, h=.0036, g=.018, borde=.006, mat=mg, marcas=con_(junta=lambda v: escamas(v[:, 0], v[:, 2], .034, .026)))
    y = frente(c.torso, 1.235) - .018; estrella(t, (0, y, 1.232), .040, lz, cl, PE, .014); cinto(t, c, mg, .965, .020)
    for s in (1, -1):
        L_ = 'LR'[s < 0]; hw = {f'hombro.{L_}': .55, f'brazo.{L_}': .45}; l = LAT * s
        for i, (a, b, k) in enumerate(((-.075, .19, 0), (.0, .235, 0), (.075, .19, 0), (-.035, .15, 1), (.040, .15, 1))): pluma(t, f'hp{i}{L_}', (s * (.165 + .012 * k), .012 + a * .8, 1.405 + .016 * k), (s * 1, a * 3.0, -.28 + .45 * k), b, .046, (0, .5, .85), (m, mg)[k], hw, .007)
        for i in range(5): u = i / 4; pluma(t, f'ala{i}{L_}', (s * (.050 + .008 * i), .115 + .006 * i, 1.33 - .035 * i), (s * (.62 + .30 * u), .34, 1.02 - 1.36 * u), .56 - .055 * i, .058, (s * .5, -.1, -.8), (cl, m, m, mg, mg)[i], PE, .006)
        for i, a in enumerate((-.55, .15, .85, 1.55, 2.25)): pluma(t, f'fal{i}{L_}', (s * math.sin(a + .65) * .128 * c.ca, .010 - math.cos(a + .65) * .100, .945), (s * math.sin(a + .65) * .42, -math.cos(a + .65) * .34, -1), .25 - .02 * (i % 2), .050, (math.cos(a + .65), s * math.sin(a + .65), 0), (m, mg)[i % 2], {'cadera': .55, f'muslo.{L_}': .45}, .007)
        for i in range(3): pluma(t, f'pie{i}{L_}', (s * .172, .035, .19 + .035 * i), (s * .55, .75, .55 + .35 * i), .13 + .02 * i, .026, (0, .3, -1), (mg, cl, m)[i], {f'pierna.{L_}': 1}, .005)
    brazales(t, c, .009, .22, .96, .16, marcas=con_(canal=lambda v: .0030 - ab(tr(v * [1, 1, 1], EL, WR) - .60) * .27, junta=no)); piernas(t, c, .010, .55, .10, .10, 0, mg); out = 0
    # casco de colibri: cresta lisa hacia atras y pico al frente
    bor = lambda p: 1.630 + .030 * np.clip(-p[..., 1] / .1, -1, 1) + .26 * ab(p[..., 0]) * (p[..., 1] < 0) - .55 * np.clip(ab(p[..., 0]) - .072, 0, 1)
    t.placa('casco', lambda p: yelmo(p, (.99, .99, .97)), lambda p: np.where(p[..., 1] < -.02, bor(p), 1.625 - .35 * np.clip(p[..., 1] + .02, 0, 1)) - p[..., 2], ((-.15, -.17, 1.50), (.15, .19, 1.80)), {'cabeza': 1}, h=.0038, g=.012, borde=.007, marcas=con_(junta=lambda v: np.where(v[:, 1] > -.01, escamas(np.arctan2(v[:, 0], v[:, 2] - 1.60) * .13, v[:, 1], .050, .036), -1), canal=no))
    t.placa('antifaz', lambda p: yelmo(p, (.99, .99, .97)), lambda p: mx(p[..., 2] - 1.700 + .5 * ab(p[..., 0]), 1.655 + .26 * ab(p[..., 0]) - p[..., 2], p[..., 1] + .03), ((-.12, -.17, 1.61), (.12, .0, 1.75)), {'cabeza': 1}, h=.0032, g=.017, borde=.004, mat=mg, marcas=MB)
    t.suelta('pico', lambda p: curva(p, [(0, -.110, 1.700), (0, -.185, 1.718), (0, -.300, 1.712), (0, -.410, 1.680)], .024, .003), ((-.04, -.44, 1.64), (.04, -.07, 1.76)), {'cabeza': 1}, mg, .0034)
    t.suelta('ojo', lambda p: ell(mir(p), (.076, -.092, 1.722), (.016, .016, .014)), ((-.11, -.13, 1.69), (.11, -.06, 1.75)), {'cabeza': 1}, P.solid('it_ojo', lin(*lz)), .0030)
    for i, (z, l, k) in enumerate(((1.775, .30, 0), (1.745, .27, 1), (1.700, .24, 2))): aleta(t, f'cresta{i}', [((0, .010 + .045 * i, z), None), ((0, .100 + .030 * i, z - .030), (0, .20 + .03 * i, z - .03)), ((0, .100 + l, z + .085 - .055 * i), (0, .10, z + .085 - .03 * i))], .012, {'cabeza': 1}, (cl, m, mg)[k], filo=.20)
    for s in (1, -1): b = A3(s * .118, .030, 1.655); aleta(t, f'alita{s}', [(tuple(b + [0, -.035, .020]), None), (tuple(b + [0, .030, -.030]), tuple(b + [s * .05, .11, -.005])), (tuple(b + [s * .070, .215, .070]), tuple(b + [s * .05, .060, .085]))], .009, {'cabeza': 1}, cl)
    # pelo y trenzas
    pe = P.toon('it_pelo', lin(36, 26, 44), hair=True) if 0 else P.toon('it_pelo', lin(44, 30, 52)); hd = lambda p: np.maximum(ell(mir(p), (0, .026, 1.640), (.099, .118, .113)), np.minimum(np.minimum(.072 - ab(p[..., 0]) + .0 * p[..., 1], 1.668 - .55 * ab(p[..., 0]) - p[..., 2]), -p[..., 1] - .012) * .8) + .0010 * np.sin(p[..., 0] * 260)
    t.suelta('pelo', lambda p: np.maximum(hd(p), 1.50 - p[..., 2]), ((-.12, -.12, 1.48), (.12, .17, 1.78)), {'cabeza': 1}, pe, .0042)
    for s in (1, -1):
        Q, f, lo, hi = cadena(t, 'tz', [(s * .092, .030, 1.545), (s * .118, -.020, 1.440), (s * .098, -.112, 1.330), (s * .092, -.122, 1.180), (s * .098, -.118, 1.040)], lambda u: .0250 - .009 * u, 15, pe, 0); ob, v = P.mesh_from(f'it_trenza{s}', f, lo, hi, .0045); P.set_weights(ob, v, ['cabeza', 'pecho'], sharp=5.); t._pon(ob, pe, {}, t.th)
        for k_, q in enumerate((Q[-1], Q[-5])): t.suelta(f'aro{k_}{s}', lambda p, q=q: np.maximum(np.hypot(p[..., 0] - q[0], p[..., 1] - q[1]) - .024, ab(p[..., 2] - q[2]) - .011), (tuple(q - .035), tuple(q + .035)), {'pecho': 1}, (cl, mg)[k_], .0036)
    for L_, eje in (('L', (.75, -.55, .75)), ('R', (-.75, -.55, .75))):
        ma = empuna(rig, L_, POSES['itzel'], eje, (0, -1, .2)); arma(t, 'daga' + L_, lambda q: hoja(q, [(-.026, .06, 0), (.026, .06, 0), (.030, .16, 0), (.010, .58, 0), (-.012, .16, 0)], .010, .002, .02)[0], L_, ma, ((-.05, .05), (.04, .61), (-.02, .02)), cl, .0036, dict(canal=lambda q: .0040 - ab(q[:, 0] - .006) - 9 * (q[:, 1] > .42) - 9 * (q[:, 1] < .09)))
        arma(t, 'mango' + L_, lambda q: mn(np.maximum(np.hypot(q[..., 0], q[..., 2]) - .014, ab(q[..., 1]) - .065), box(q, (0, .062, 0), (.052, .010, .012), .004), ell(q, (0, -.072, 0), (.020,) * 3)), L_, ma, ((-.07, .07), (-.11, .09), (-.03, .03)), mg, .0036)


def tadeo(rig, c):
    lz = (206, 255, 120); m, cl, hu = placas(lz, ((232, 240, 178), (126, 140, 66), (86, 100, 50), (42, 52, 36)), ((255, 236, 206), (214, 134, 80), (160, 86, 52), (92, 44, 38)), 'ta'); t = Taller(rig, c, 'ta', m, .0032); PE = {'pecho': 1}; ME = lambda f: con_(junta=f)
    peto(t, c, [.995, 1.010, 1.030, 1.02, 1.01], .115, g=.022, marcas=ME(lambda v: np.where(v[:, 1] < 0, hexa(v[:, 0], v[:, 2] - 1.232, .105), -1))); y = frente(c.torso, 1.232) - .024; estrella(t, (0, y, 1.232), .046, lz, cl, PE, .016)
    # el caparazon de la espalda
    ca = lambda p: ell(p, (0, .120, 1.150), (.305, .235, .355)); t.placa('caparazon', ca, lambda p: np.maximum(.135 - p[..., 1], -9.), ((-.37, .10, .74), (.37, .42, 1.56)), PE, h=.0052, g=.020, borde=.022, alto=.010, marcas=con_(junta=lambda v: hexa(v[:, 0], v[:, 2] - 1.15, .150), canal=lambda v: hexa(v[:, 0], v[:, 2] - 1.15, .150) - .0015 - 9 * (np.hypot(v[:, 0], v[:, 2] - 1.15) > .20)))
    hombros(t, c, (.150, .150, .118), 2, .016, .060, marcas=ME(lambda v: hexa(ab(v[:, 0]), v[:, 1], .070)), onda=0); cinto(t, c, cl, .945, .034, .020); estrella(t, (0, frente(c.torso, .945) - .022, .945), .026, lz, m, {'cadera': 1}, .010)
    hip = lambda p: smin(ell(p, (.100, .010, .860), (.150, .150, .150)), cap(p, HP, KN, c.rm[0] + .012, c.rm[1] + .012), .05)
    t.placa('faldon', hip, lambda p: (lambda a: mx(p[..., 2] - .905, .690 + .035 * np.cos(a * 1.4) - p[..., 2], .025 - p[..., 0]))(np.arctan2(p[..., 0] - .10, -(p[..., 1] - .01))), ((.0, -.22, .60), (.33, .22, .95)), {'cadera': .5, 'muslo.*': .5}, g=.018, borde=.012, lados=True, marcas=ME(lambda v: hexa(np.arctan2(ab(v[:, 0]) - .10, -(v[:, 1] - .01)) * .15, v[:, 2], .085)))
    brazales(t, c, .016, .14, .96, .10, marcas=MB); piernas(t, c, .020, .48, .08, .03, .088, cl, bota=m)
    # casco redondo con ala, como un caparazon chico
    t.placa('casco', lambda p: ell(p, (0, .018, 1.640), (.132, .146, .135)), lambda p: np.maximum(1.640 - p[..., 2], -9.), ((-.18, -.19, 1.60), (.18, .22, 1.83)), {'cabeza': 1}, h=.0042, g=.012, borde=.010, marcas=ME(lambda v: np.where(v[:, 2] > 1.655, hexa(v[:, 0], v[:, 1] - .018, .085), -1)))
    t.suelta('ala', lambda p: (lambda r: np.maximum(ab(p[..., 2] - 1.640 + .30 * (r - 1) * .14) - .010, np.maximum(r - 1.42, .92 - r) * .13))(np.hypot(p[..., 0] / .140, (p[..., 1] - .018) / .154)), ((-.23, -.23, 1.58), (.23, .27, 1.67)), {'cabeza': 1}, cl, .0042)
    ba = P.toon('ta_barba', lin(*CARAS['tadeo']['pelo'])); t.suelta('barba', lambda p: np.maximum(smin(ell(p, (0, -.050, 1.470), (.074, .056, .052)), cap(p, (0, -.075, 1.455), (0, -.105, 1.375), .040, .010), .03), p[..., 2] - 1.496) + .0016 * np.sin(p[..., 0] * 170), ((-.10, -.15, 1.34), (.10, .03, 1.52)), {'cabeza': 1}, ba, .0040)
    for L_, s in (('L', 1), ('R', -1)):                    # dos medios caparazones que se unen
        ma = empuna(rig, L_, POSES['tadeo'], (0, 0, 1), (1, 0, 0)); o = ma[0]; F = lambda q, s=s: (lambda u, y, z: smax(np.abs(z - .045 + 1.05 * (np.hypot(u * .9, y))**2) - .013, mx(np.hypot(u / .30, (y) / .42) - 1, -9.) * .28, .006))(q[..., 0] - .02 * s, q[..., 1], -q[..., 2])
        r = lambda q, s=s: 1 - np.hypot((q[:, 0] - .02 * s) / .30, q[:, 1] / .42); arma(t, 'escudo' + L_, lambda q, F=F: F(q * [1, 1, SG]), L_, ma, ((-.32, .34), (-.45, .45), (-.12, .30)), m, .0060, dict(filo=lambda q, r=r: (.085 - r(q)) * .3, junta=lambda q, s=s, r=r: np.where(r(q) > .10, hexa(q[:, 0] - .02 * s, q[:, 1], .170) + .0016, -1), canal=lambda q, s=s, r=r: np.where(r(q) > .10, hexa(q[:, 0] - .02 * s, q[:, 1], .170) - .0012, -1) - 9 * (r(q) < .52))); arma(t, 'umbo' + L_, lambda q, s=s: ell(q * [1, 1, SG], (.02 * s, 0, -.052), (.052, .060, .026)), L_, ma, ((-.08, .08), (-.08, .08), (-.09, .09)), cl, .0045)


SG = -1
def nara(rig, c):
    lz = (226, 206, 255); m, cl, hu = placas(lz, ((224, 210, 255), (104, 80, 172), (70, 50, 128), (34, 24, 74)), ((255, 255, 255), (206, 206, 228), (146, 144, 184), (82, 76, 124)), 'na'); t = Taller(rig, c, 'na', m, .0026); PE = {'pecho': 1}
    peto(t, c, [1.060, 1.120, 1.150, 1.13, 1.10], .108, (.200, .176, .150, .140), marcas=con_(junta=lambda v: np.where(v[:, 2] < 1.21, escamas(v[:, 0], v[:, 2], .050, .034), -1), canal=lambda v: np.where(v[:, 1] < 0, .0030 - ab(np.hypot(v[:, 0], v[:, 2] - 1.250) - .066), -1))); estrella(t, (0, frente(c.torso, 1.25) - .018, 1.250), .036, lz, cl, PE, .012); cinto(t, c, cl, .960, .018)
    cp = metal('na_capa', ((150, 126, 220), (74, 54, 134), (50, 36, 100), (26, 18, 60)), [('raya', (14, 8, 40)), ('adorno', (190, 180, 226)), ('filo', ((255, 255, 255), (188, 182, 224), (130, 122, 180), (72, 62, 118)))], brillo=(2, 0))
    S = tira([(0, .125, 1.375), (0, .205, 1.10), (0, .275, .70), (0, .345, .22)], [.34, .52, .70, .86], lat=(1, 0, 0), comba=-.17, frente=(0, 1, 0)); S2 = lambda u, v: S(u, v) + np.stack([0 * u, .018 * np.sin(u * 19) * v, .055 * (ab(np.sin(u * math.pi * 7)) - 1) * v**6 * 1.2], -1)
    manto(t, 'capa', S2, ['pecho', 'cadera'], cp, th=.008, filo=.012, bordes=(1, 1, 0, 1), adornos=[([(u, .30), (u, .62), (u, .93)], .0030) for u in np.linspace(.12, .88, 7)], nu=70)
    for r, (z, R, l, k) in enumerate(((1.285, (.262, .165), .165, 13), (1.335, (.215, .138), .150, 12), (1.385, (.158, .108), .135, 10))):   # manto de plumas en tres filas
        for i in range(k):
            for s in (1, -1): a = (i + .5) / k * math.pi; q = A3(s * math.sin(a) * R[0], .014 - math.cos(a) * R[1], z + .030 * math.sin(a) - .02); (a > .30) and pluma(t, f'pl{r}{i}{s}', q, (s * math.sin(a) * .42, -math.cos(a) * .42, -1), l, .043, (math.cos(a), s * math.sin(a), 0), (m, cl, m)[r], PE, .006)
    brazales(t, c, .009, .16, .96, .18, marcas=con_(junta=lambda v: escamas(np.arctan2((v - EL) @ F_ACROSS, (v - EL) @ np.array(F_PALM)) * .05, tr(v, EL, WR) * .27, .050, .040))); quijotes(t, c, .009, mat=m); piernas(t, c, .010, .52, .10, .08, .055, cl, bota=m)
    # capucha de metal con penachos y visor de dos lunas
    t.placa('capucha', lambda p: smin(yelmo(p, (1.04, 1.06, 1.05)), ell(p, (0, .03, 1.455), (.112, .108, .060)), .05), lambda p: mx(abre(p, .066 + .0 * p[..., 0], 1.612), 1.405 + .25 * np.clip(-p[..., 1], 0, .2) - p[..., 2]), ((-.17, -.18, 1.38), (.17, .21, 1.82)), {'cabeza': .8, 'cuello': .2}, h=.0042, g=.010, borde=.009, marcas=con_(junta=lambda v: np.where((v[:, 1] > -.03), escamas(np.arctan2(v[:, 0], v[:, 2] - 1.55) * .13, v[:, 1], .058, .042), -1)))
    LU = A3(.050, -.136, 1.592); an_ = lambda p: np.hypot(ab(p[..., 0]) - LU[0], p[..., 2] - LU[2]); yy = lambda p: p[..., 1] - LU[1] - 1.6 * p[..., 0]**2 * 1.2
    t.suelta('visor', lambda p: np.maximum(np.minimum(an_(p) - .052, np.maximum(ab(p[..., 0]) - .02, ab(p[..., 2] - LU[2] - .004) - .013)), ab(yy(p)) - .011), ((-.12, -.17, 1.52), (.12, -.08, 1.66)), {'cabeza': 1}, cl, .0034, marcas=dict(junta=lambda v: .0022 - ab(an_(v) - .041)))
    lm = P.solid('na_luna', lin(240, 232, 255)); lm2 = P.solid('na_luna2', lin(150, 116, 232)); t.suelta('luna', lambda p: np.maximum(an_(p) - .037, ab(yy(p) + .010) - .0055), ((-.10, -.18, 1.54), (.10, -.10, 1.65)), {'cabeza': 1}, lm, .0032, th=.0016); t.suelta('luna2', lambda p: np.maximum(np.maximum(np.hypot(ab(p[..., 0]) - LU[0] - .010, p[..., 2] - LU[2] - .008) - .0, .030 - np.hypot(ab(p[..., 0]) - LU[0] + .012, p[..., 2] - LU[2] - .012)) * 0 + np.maximum(an_(p) - .0345, .033 - np.hypot(ab(p[..., 0]) - LU[0] + .012, p[..., 2] - LU[2] - .012)), ab(yy(p) + .016) - .003), ((-.10, -.19, 1.54), (.10, -.10, 1.65)), {'cabeza': 1}, lm2, .0026, th=0)
    t.suelta('pico', lambda p: curva(p, [(0, -.140, 1.612), (0, -.176, 1.590), (0, -.176, 1.552)], .015, .002), ((-.03, -.21, 1.53), (.03, -.11, 1.64)), {'cabeza': 1}, hu, .003)
    for s in (1, -1):
        b = A3(s * .078, -.050, 1.725)
        for i, (w, h, x) in enumerate(((.044, .165, .150), (.034, .105, .175))): o = b + [s * .022 * i, .050 * i, -.018 * i]; aleta(t, f'pen{i}{s}', [(tuple(o + [-s * w, -.020, .018]), None), (tuple(o + [s * w * .9, .045, -.030]), tuple(o + [s * (w + .055), .055, .070])), (tuple(o + [s * x, .050, h]), tuple(o + [-s * .005, .000, h * .55]))], .016, {'cabeza': 1}, (m, cl)[i])
    ma = empuna(rig, 'L', POSES['nara'], (.10, .10, 1), (0, -1, 0)); arma(t, 'arco', lambda q: np.minimum(curva(np.stack([q[..., 0], ab(q[..., 1]), q[..., 2]], -1), [(0, 0, 0), (.012, .12, 0), (.060, .30, 0), (.010, .50, 0), (-.105, .66, 0), (-.095, .74, 0)], .021, .008), box(q, (0, 0, 0), (.020, .085, .017), .006)), 'L', ma, ((-.14, .10), (-.78, .78), (-.04, .04)), cl, .0046, dict(canal=lambda q: np.where(ab(q[:, 1]) > .12, .0045 - ab(q[:, 2]), -1), junta=lambda q: .003 - ab(ab(q[:, 1]) - .10)))
    for s in (1, -1):
        for i in range(2): aletaA(t, f'ar{i}{s}', ma, [(.055, s * (.22 + .12 * i), 0), (.050, s * (.32 + .10 * i), 0), (.150 - .03 * i, s * (.40 + .13 * i), 0)], m, 'L')
    lu = P.solid('na_cuerda', lin(236, 226, 255)); arma(t, 'cuerda', lambda q: cap(q, A3(-.098, -.72, 0), A3(-.098, .72, 0), .0045, .0045), 'L', ma, ((-.115, -.08), (-.74, .74), (-.012, .012)), lu, .0030, th=.0012)


def aletaA(t, n, ma, pts, mat, L_):
    Q = [np.array(q) @ np.array(ma[1:]) + ma[0] for q in pts]; aleta(t, n, [(tuple(Q[0]), None), (tuple(Q[1]), None), (tuple(Q[2]), None)], .006, {f'mano.{L_}': 1}, mat)


def ciro(rig, c):
    lz = (255, 176, 60); m, cl, hu = placas(lz, ((190, 180, 200), (58, 50, 64), (38, 32, 44), (18, 14, 24)), ((255, 226, 170), (226, 98, 32), (168, 54, 26), (92, 24, 26)), 'ci'); t = Taller(rig, c, 'ci', m, .0028); PE = {'pecho': 1}; lava = lambda v, w=.0028: grietas(v, w); CA = con_(canal=lava)
    peto(t, c, [1.040, 1.110, 1.150, 1.13, 1.06], .100, g=.014, marcas=CA); estrella(t, (0, frente(c.torso, 1.255) - .016, 1.255), .050, lz, cl, PE, .018)
    for i, z in enumerate((1.085, 1.030, .975)): t.placa(f'abd{i}', c.torso, lambda p, z=z: ab(p[..., 2] - z - .022 * np.cos(ang(p) * 2)) - .032, ((-.24, -.20, z - .08), (.24, .22, z + .08)), ['pecho', 'torso', 'cadera'], g=.012 - .001 * i, borde=.006, mat=(m, cl, m)[i], marcas=MB)
    hombros(t, c, (.128, .124, .104), 3, .012, .046, marcas=CA, onda=.016, fr=20)
    for s in (1, -1):                                       # pinzas en los hombros, espinas en brazos y piernas
        L_ = 'LR'[s < 0]; hw = {f'hombro.{L_}': .55, f'brazo.{L_}': .45}; b = A3(s * .285, .012, 1.480)
        for k, (d, w) in enumerate((((s * .10, -.05, .30), .8), ((s * .21, .03, .20), 1))): d = np.array(d); aleta(t, f'pin{k}{L_}', [(tuple(b + [-s * .045, 0, .0]), None), (tuple(b + [s * .045, 0, -.02]), tuple(b + d * .55 + [s * (.11 if k else .055), 0, -.02])), (tuple(b + d), tuple(b + d * .5 + [-s * .02, 0, .02]))], .012, hw, (cl, m)[k])
        for k in range(3): q = EL + (WR - EL) * (.15 + .26 * k); o = -np.array(F_PALM) / np.linalg.norm(F_PALM); q = (q + o * .052) * [s, 1, 1]; d = (o * 1.0 - (WR - EL) / np.linalg.norm(WR - EL) * .8) * [s, 1, 1]; t.suelta(f'esp{k}{L_}', lambda p, q=q, d=d: cap(p, q, q + d * .070, .016, .002), (tuple(np.minimum(q, q + d * .07) - .025), tuple(np.maximum(q, q + d * .07) + .025)), {f'antebrazo.{L_}': 1}, cl, .0036)
    brazales(t, c, .011, .10, .96, .22, marcas=CA); cinto(t, c, cl, .930, .018); quijotes(t, c, .010, marcas=CA); piernas(t, c, .012, .54, .10, .10, .066, cl, con_(canal=lava), bota=m)
    hip = lambda p: smin(ell(p, (.100, .010, .860), (.140, .128, .140)), cap(p, HP, KN, c.rm[0] + .012, c.rm[1] + .012), .05); t.placa('faldon', hip, lambda p: (lambda a: mx(p[..., 2] - .905, .845 - .20 * np.clip(np.cos((a - 1.0) * 1.3), 0, 1) - p[..., 2], .030 - p[..., 0]))(np.arctan2(p[..., 0] - .10, -(p[..., 1] - .01))), ((.0, -.19, .60), (.29, .19, .95)), {'cadera': .5, 'muslo.*': .5}, g=.014, borde=.009, lados=True, marcas=CA)
    # media mascara: visera levantada y mentonera
    t.placa('banda', lambda p: yelmo(p, (.93, .93, .95)), lambda p: mx(ab(p[..., 2] - 1.655 - .012 * np.clip(p[..., 1] / .1, -1, 1)) - .012, -9.), ((-.13, -.15, 1.56), (.13, .18, 1.72)), {'cabeza': 1}, h=.0034, g=.010, borde=.004, mat=cl, marcas=MB)
    for s in (1, -1): b = A3(s * .100, -.015, 1.640); aleta(t, f'cue{s}', [(tuple(b + [0, -.035, 0]), None), (tuple(b + [0, .040, .010]), tuple(b + [s * .085, .050, .060])), (tuple(b + [s * .060, -.020, .200]), tuple(b + [s * .040, -.030, .080]))], .010, {'cabeza': 1}, m)
    t.placa('gola', lambda p: np.hypot(p[..., 0], (p[..., 1] - .014) * 1.04) - (.088 + .22 * (p[..., 2] - 1.40)), lambda p: np.maximum(1.375 - p[..., 2] - .02 * np.cos(ang(p)), p[..., 2] - 1.470 + .030 * np.cos(ang(p))), ((-.16, -.16, 1.33), (.16, .17, 1.53)), PE, g=.010, borde=.006, marcas=MB)
    # cola articulada que pasa por encima
    pts = [(0, .115, 1.02), (0, .330, .930), (0, .560, 1.12), (0, .610, 1.52), (0, .430, 1.90), (0, .110, 2.06), (0, -.090, 1.96)]; Q, f, lo, hi = cadena(t, 'cola', pts, lambda u: .070 - .022 * u, 13, m, 0); lo[0], hi[0] = -.09, .09
    u_ = lambda v: np.argmin(np.linalg.norm(v[:, None] - (Q[:-1] + Q[1:])[None] / 2, axis=-1), 1); t.suelta('cola', f, (tuple(lo), tuple(hi)), PE, m, .0062, marcas=dict(canal=lambda v: np.maximum(grietas(v, .0022), .006 - np.min(np.linalg.norm(v[:, None] - Q[None], axis=-1), 1) + .034), filo=lambda v: no(v)))
    e = Q[-1]; d = Q[-1] - Q[-2]; d /= np.linalg.norm(d)
    aleta(t, 'aguijon', [(tuple(e + [0, .055, .050]), None), (tuple(e + [0, -.060, .030]), tuple(e + [0, -.130, -.050])), (tuple(e + [0, -.020, -.250]), tuple(e + [0, .030, -.110]))], .024, PE, cl); t.suelta('bulbo', lambda p: ell(p, e + [0, 0, .025], (.056, .078, .064)), (tuple(e - .10), tuple(e + .11)), PE, m, .005, marcas=dict(canal=lambda v: grietas(v, .004)))
    ma = empuna(rig, 'R', POSES['ciro'], (-.12, -.10, 1), (1, 0, 0)); arma(t, 'lanza', lambda q: np.minimum(np.maximum(np.hypot(q[..., 0], q[..., 2]) - .015, ab(q[..., 1] + .20) - .76), np.minimum(ell(q, (0, .56, 0), (.034, .040, .034)), ell(q, (0, -.97, 0), (.022, .05, .022)))), 'R', ma, ((-.05, .05), (-1.05, .64), (-.05, .05)), m, .0048, dict(canal=lambda q: .006 - ab(ab(q[:, 1] - .10) - .16) + .0, junta=lambda q: .004 - ab(ab(q[:, 1] - .10) - .20)))
    arma(t, 'punta', lambda q: (lambda w: mn(hoja(w, [(-.030, .82, 0), (.030, .82, 0), (.062, .92, 0), (0, 1.20, 0), (-.062, .92, 0)], .018, .002, .04)[0], curva(w * [1, 1, 1] if 0 else np.stack([ab(w[..., 0]), w[..., 1], w[..., 2]], -1), [(.02, .83, 0), (.09, .80, 0), (.135, .87, 0), (.120, .96, 0)], .013, .003)))(q + [0, .24, 0]), 'R', ma, ((-.16, .16), (.52, .98), (-.03, .03)), cl, .0044, dict(canal=lambda q: .007 - ab(q[:, 0]) - 9 * (ab(q[:, 1] - .74) > .11)))


def bruno(rig, c):
    lz = (255, 200, 70); m, cl, hu = placas(lz, ((240, 242, 248), (134, 138, 150), (94, 98, 114), (46, 48, 66)), ((255, 250, 226), (226, 160, 62), (170, 104, 40), (96, 52, 36)), 'br'); t = Taller(rig, c, 'br', m, .0036); PE = {'pecho': 1}; hs = metal('br_cuerno', ((255, 255, 250), (232, 222, 200), (186, 170, 150), (118, 100, 98)), [('raya', (60, 48, 50)), ('junta', (150, 128, 112))])
    rem = lambda v, a, b: .0  # placas gruesas con pliegues de rinoceronte
    pl = lambda v: np.where(v[:, 1] < .05, .0030 - ab(v[:, 2] - 1.170 - .16 * ab(v[:, 0])), -1); peto(t, c, [1.055, 1.070, 1.085, 1.07, 1.05], .125, g=.030, marcas=con_(junta=lambda v: np.maximum(pl(v), .0030 - ab(ab(v[:, 0]) - .150 - .10 * (v[:, 2] - 1.25))), canal=lambda v: np.where(v[:, 1] < 0, .0045 - ab(v[:, 2] - 1.265 - .35 * (ab(v[:, 0]) - .05)) - 9 * (ab(v[:, 0]) < .055) - 9 * (ab(v[:, 0]) > .135), -1))); estrella(t, (0, frente(c.torso, 1.265) - .034, 1.265), .058, lz, cl, PE, .022)
    for i, z in enumerate((1.040, .985)): t.placa(f'abd{i}', c.torso, lambda p, z=z: ab(p[..., 2] - z - .010 * np.cos(ang(p))) - .036, ((-.30, -.27, z - .07), (.30, .28, z + .07)), ['torso', 'cadera'], g=.024 - .004 * i, borde=.008, marcas=MB)
    cinto(t, c, cl, .930, .032, .026); estrella(t, (0, frente(c.torso, .93) - .028, .930), .030, lz, m, {'cadera': 1}, .010)
    hombros(t, c, (.200, .195, .150), 3, .022, .066, marcas=con_(junta=lambda v: .003 - ab(ab(v[:, 1] - .012) - .085)), onda=0, baja=1.24, cx=.235, sep=.036)
    for s in (1, -1):
        L_ = 'LR'[s < 0]; hw = {f'hombro.{L_}': .55, f'brazo.{L_}': .45}
        for k, (x, z, h, r) in enumerate(((.250, 1.535, .150, .040), (.360, 1.480, .105, .031))): a = A3(s * x, .010, z); d = A3(s * (.35 + .35 * k), -.10, 1 - .3 * k); d /= np.linalg.norm(d); q = [a - d * .03, a + d * h * .5, a + d * h + [0, -.015, .02]]; t.suelta(f'cu{k}{L_}', lambda p, q=q, r=r: curva(p, q, r, .004), (tuple(np.min(q, 0) - .05), tuple(np.max(q, 0) + .05)), hw, hs, .0044)
    hip = lambda p: smin(ell(p, (.100, .010, .860), (.165, .160, .155)), cap(p, HP, KN, c.rm[0] + .012, c.rm[1] + .012), .05); t.placa('faldon', hip, lambda p: (lambda a: mx(p[..., 2] - .900, .640 + .02 * np.cos(a * 2) - p[..., 2], .022 - p[..., 0]))(np.arctan2(p[..., 0] - .10, -(p[..., 1] - .01))), ((.0, -.23, .57), (.34, .23, .95)), {'cadera': .5, 'muslo.*': .5}, g=.022, borde=.012, lados=True, marcas=con_(junta=lambda v: .003 - ab(v[:, 2] - .775 - .01 * np.cos(v[:, 0] * 20))))
    brazales(t, c, .024, .06, .98, .10, marcas=con_(junta=lambda v: .003 - ab(tr(v, EL, WR) - .5) * .27, canal=lambda v: .0045 - ab(tr(v, EL, WR) - .72) * .27)); piernas(t, c, .024, .47, .07, .02, .092, m, bota=m)
    t.placa('yelmo', lambda p: yelmo(p, (1.08, 1.08, 1.06)), lambda p: mx(abre(p, .066 - .10 * np.clip(1.56 - p[..., 2], 0, .1), 1.618 + .25 * ab(p[..., 0])), 1.470 + .20 * np.clip(p[..., 1], -.2, .1) - p[..., 2]), ((-.18, -.18, 1.42), (.18, .21, 1.83)), {'cabeza': 1}, h=.0042, g=.018, borde=.010, marcas=con_(junta=lambda v: np.maximum(.003 - ab(v[:, 1] - .02), .003 - ab(ab(v[:, 0]) - .055) - 9 * (v[:, 2] < 1.66)), canal=no))
    t.suelta('cuerno', lambda p: curva(p, [(0, -.120, 1.668), (0, -.215, 1.705), (0, -.275, 1.800), (0, -.280, 1.935)], .050, .004, .01), ((-.07, -.35, 1.60), (.07, -.06, 1.96)), {'cabeza': 1}, hs, .0044, marcas=dict(junta=lambda v: .0026 - ab((v[:, 2] - .5 * v[:, 1]) / .030 - np.round((v[:, 2] - .5 * v[:, 1]) / .030)) * .030 - 9 * (v[:, 2] > 1.80)))
    t.suelta('cuerno2', lambda p: curva(p, [(0, -.065, 1.760), (0, -.100, 1.810), (0, -.095, 1.870)], .032, .004), ((-.05, -.15, 1.71), (.05, -.02, 1.90)), {'cabeza': 1}, hs, .0040)
    for s in (1, -1): b = A3(s * .118, .050, 1.690); pluma(t, f'ore{s}', b, (s * .55, .25, .9), .115, .034, (0, 1, 0), m, {'cabeza': 1}, .012)
    ma = empuna(rig, 'R', POSES['bruno'], (0, 0, -1), (0, -1, 0)); hb = lambda q: smax(smax(box(q, (0, .74, 0), (.200, .105, .105), .012), ab(q[..., 1] - .74) + ab(q[..., 2]) - .158, .008), ab(q[..., 0]) - .195, .006)
    arma(t, 'mazo', hb, 'R', ma, ((-.23, .23), (.60, .88), (-.13, .13)), m, .0056, dict(filo=lambda q: ab(q[:, 0]) - .150, junta=lambda q: .004 - ab(ab(q[:, 0]) - .080), canal=lambda q: .007 - ab(np.hypot(q[:, 0], q[:, 1] - .74) - .045) - 9 * (ab(q[:, 2]) < .09)))
    arma(t, 'mango', lambda q: mn(np.maximum(np.hypot(q[..., 0], q[..., 2]) - .022, ab(q[..., 1] - .18) - .50), ell(q, (0, -.33, 0), (.040, .034, .040))), 'R', ma, ((-.05, .05), (-.38, .70), (-.05, .05)), hu, .0050, dict(junta=lambda q: .004 - ab((q[:, 1] + q[:, 0] * .5) / .05 - np.round((q[:, 1] + q[:, 0] * .5) / .05)) * .05 - 9 * (q[:, 1] > .30)))


PI_ = dict(muslo_L=(.20, -.06, -1), muslo_R=(-.20, .0, -1), pierna_L=(.06, .05, -1), pierna_R=(-.06, .06, -1), pie_L=(.22, -1, -.32), pie_R=(-.26, -1, -.32))
POSES = dict(
    itzel=dict(dirs=D(brazo_L=(.62, -.05, -1), brazo_R=(-.62, -.05, -1), antebrazo_L=(.55, -.85, -.10), antebrazo_R=(-.55, -.85, -.10), mano_L=(.5, -.85, -.1), mano_R=(-.5, -.85, -.1), **PI_), curl=(1, 1)),
    tadeo=dict(dirs=D(brazo_L=(.95, -.10, -.75), brazo_R=(-.95, -.10, -.75), antebrazo_L=(.55, -.80, -.12), antebrazo_R=(-.55, -.80, -.12), mano_L=(.5, -.85, -.1), mano_R=(-.5, -.85, -.1), **PI_), curl=(1, 1)),
    nara=dict(dirs=D(brazo_L=(.85, -.10, -.60), antebrazo_L=(.55, -.70, .06), mano_L=(.55, -.70, .06), brazo_R=(-.45, .05, -1), antebrazo_R=(-.12, -.30, -1), mano_R=(-.05, -.2, -1), **PI_), curl=(1, .4)),
    ciro=dict(dirs=D(brazo_R=(-.85, -.10, -.60), antebrazo_R=(-.55, -.70, .16), mano_R=(-.55, -.70, .16), brazo_L=(.55, .05, -1), antebrazo_L=(.22, -.35, -1), mano_L=(.1, -.3, -1), **PI_), curl=(.9, 1)),
    bruno=dict(dirs=D(brazo_R=(-.85, -.05, -.75), antebrazo_R=(-.45, -.80, -.25), mano_R=(-.45, -.80, -.25), brazo_L=(.80, .05, -1), antebrazo_L=(.25, -.40, -1), mano_L=(.1, -.3, -1), **PI_), curl=(.9, 1)))
QUIEN = dict(itzel=(itzel, Cuerpo(.90, .84, 1.04, .88), (34, 52, 84), (.95, .95, .95)), tadeo=(tadeo, Cuerpo(1.28, 1.52, 1.22, 1.30), (66, 56, 48), (1.06, 1.06, .88)), nara=(nara, Cuerpo(.92, .88, 1.02, .90), (42, 36, 66), (.98, .98, 1.01)), ciro=(ciro, Cuerpo(1.10, .98, .98, 1.08), (52, 34, 40), (1.02, 1.02, 1.05)), bruno=(bruno, Cuerpo(1.50, 1.58, 1.34, 1.56), (54, 50, 58), (1.16, 1.16, 1.14)))


def crea_g(quien, tex, expr='decidido'):
    f, c, tj, esc = QUIEN[quien]; rig = base(quien, c, tj, tex, expr); f(rig, c); P.pose(rig, **POSES[quien]); rig.scale = esc; return rig


if __name__ == '__main__':
    out, q = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None); os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); rig = crea_g(q, f'{out}/tex'); print(q, 'modelo', round(time.time() - t0, 1), 's', flush=True); sc, cam = H.setup((R, R), 8); sc.cycles.use_light_tree = False
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
    for n in a:
        az, el = EP.get(n, (-24, -3)); luz_sigue(az); z = QUIEN[q][3][2]
        if n == 'busto': H.shoot(sc, cam, az, el, 1.47 * z, 1.05); sc.render.resolution_x = R
        else: H.shoot(sc, cam, az, el, 1.10, 2.62); sc.render.resolution_x = int(R * .92)
        sc.render.filepath = f'{os.path.abspath(out)}/{q}_{n}.png'; bpy.ops.render.render(write_still=True)
    print(q, 'listo', round(time.time() - t0, 1), 's', flush=True)
    if blend: bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
