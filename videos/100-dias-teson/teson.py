"""Don Teson, maestro original del canal: cargador de piedra, alto, flaco y terco.
Mismos huesos que el protagonista. Uso: python teson.py SALIDA toma... [--res N] [--blend ARCHIVO]"""
import os, sys, math, time
import numpy as np
import bpy
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..', 'entrenamiento-100-dias'))
import personaje as P, cara, hoja as H
from personaje import smin, ell, cap, box, SH, EL, WR, HP, KN, AN, FT, ARM

ESC = 1.08                                              # 1.75 m del esqueleto -> 1.89 m
PIEL = (.52, .270, .150); VINO = (.245, .030, .060); CREMA = (.78, .62, .40); MOSTAZA = (.66, .355, .045); CUERDA = (.60, .43, .22)
PIEDRA = (.250, .262, .285); PELO = (.050, .036, .034); CANA = (.52, .50, .50); PAJA = (.50, .33, .14)
mir = lambda p: np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)


# ---------- cuerpo ----------
def sdf_tronco(p):
    d = ell(p, (0, .008, 1.235), (.158, .100, .200))
    d = smin(d, ell(p, (0, .006, 1.050), (.122, .092, .170)), .06)
    d = smin(d, ell(p, (0, .008, .930), (.142, .104, .110)), .05)
    d = smin(d, ell(p, (.066, -.060, 1.270), (.070, .038, .050)), .025)      # pecho
    d = smin(d, cap(p, (0, .020, 1.370), (.155, .015, 1.352), .050, .052), .04)
    return smin(d, cap(p, (0, .022, 1.36), (0, .008, 1.50), .054, .050), .035)


def sdf_piel(p0):
    p = mir(p0); d = sdf_tronco(p); u = EL - SH; v = WR - EL
    a = smin(cap(p, SH, EL, .050, .036), cap(p, EL, WR, .037, .024), .015)
    a = smin(a, ell(p, SH + [.012, 0, -.010], (.060, .058, .060)), .025)                                  # hombro
    a = smin(a, cap(p, SH + u * .38 + [0, -.014, .004], SH + u * .70 + [0, -.012, .002], .036, .030), .02)  # biceps
    a = smin(a, cap(p, EL + v * .10, EL + v * .38, .040, .032), .02)                                      # antebrazo
    d = smin(d, a, .03)
    l = smin(cap(p, HP, KN, .070, .050), cap(p, KN, AN, .048, .030), .02)
    return smin(d, smin(l, cap(p, KN + [.004, .024, -.07], KN + [.004, .022, -.16], .040, .034), .02), .03)


def sdf_chaleco(p0):
    """Sin mangas, abierto en pico y con faldon."""
    p = mir(p0); x, y, z = p[..., 0], p[..., 1], p[..., 2]
    d = smin(sdf_tronco(p), cap(p, (.08, .018, 1.372), SH + [.012, 0, .006], .050, .058), .03) - .016
    d = np.minimum(d, ell(p, (0, .008, .985), (.196, .158, .165)))
    d = d + .0035 * np.sin(z * 46 + x * 24) * np.clip((1.18 - z) / .1, 0, 1)
    abre = np.interp(z, [.86, .98, 1.08, 1.22, 1.34, 1.42], [.085, .016, .014, .052, .072, .080])
    d = np.maximum(d, np.where(y < .02, abre - x, -1) * .85)                                               # abertura
    d = np.maximum(d, (x - np.interp(z, [.88, 1.18, 1.26, 1.34, 1.45], [.30, .30, .200, .192, .186])) * .8)   # sisa
    cu = .066 - np.sqrt(x**2 + (y - .014)**2); d = np.maximum(d, np.where(z > 1.36, cu, -1))
    return np.maximum(d, np.maximum(.850 + .010 * np.sin(x * 20) - z, z - 1.470))


def borde_chaleco(v):
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    f = np.interp(z, [.86, .98, 1.08, 1.22, 1.34, 1.42], [.085, .016, .014, .052, .072, .080])
    return np.maximum(np.where(y < .01, .017 - np.abs(x - f), -1), .868 - z)


def sdf_pantalon(p0):
    p = mir(p0); t = np.clip((HP[2] - p[..., 2]) / (HP[2] - .30), -.3, 1); z = p[..., 2]
    d = ell(p, (0, .010, .925), (.158, .122, .110)); c = np.stack([.098 + .036 * t, 0 * t, z], -1); q = p - c
    R = np.interp(z, [.225, .250, .275, .33, .45, .62, .80, .95], [.054, .056, .088, .116, .122, .116, .104, .094]); th = np.arctan2(q[..., 0], -q[..., 1])
    l = np.hypot(q[..., 0], q[..., 1] * .94) - R - .0065 * np.sin(5 * th + 2.2 * np.sin(z * 7)) * np.clip((.86 - z) / .2, 0, 1)
    l = np.maximum(l, np.maximum(.228 - z, z - .98)); l = np.maximum(l, .008 - p[..., 0])
    return np.maximum(smin(d, l * .8, .035), z - 1.015)


def _aro(p, z, rx, ry, g, n, fase):
    th = np.arctan2(p[..., 0] / rx, -(p[..., 1] - .008) / ry); r = np.hypot(p[..., 0] / rx, (p[..., 1] - .008) / ry); a = (r - 1) * min(rx, ry); b = p[..., 2] - z
    return np.hypot(a, b) - g * (1 + .16 * np.sin(n * th + 1.5 * np.arctan2(b, a) + fase))


def sdf_faja(p):
    """Tres vueltas de cuerda trenzada, nudo y dos cabos."""
    d = np.minimum.reduce([_aro(p, z, .192, .152, .0150, 30, f) for z, f in ((.982, 0), (1.008, 1), (1.034, 2))])
    d = smin(d, ell(p, (.052, -.160, 1.004), (.032, .024, .034)), .008); g = lambda z: .0125 * (1 + .16 * np.sin(z * 190))
    for a, b in (((.046, -.172, .99), (.030, -.186, .80)), ((.062, -.170, .99), (.088, -.180, .84))): d = np.minimum(d, cap(p, a, b, 0) - g(p[..., 2])); d = np.minimum(d, ell(p, np.array(b) - [0, 0, .012], (.019, .017, .028)))
    return d * .85


def sdf_piedra(p):
    """Aro de piedra tallada a golpes: su equipo de trabajo."""
    c = EL + (WR - EL) * .80; q = p - c; h = q @ ARM; w = q - h[..., None] * ARM; e = np.array([0, -1., 0]); f = np.cross(ARM, e); a = np.arctan2(w @ f, w @ e); r = np.linalg.norm(w, axis=-1)
    k = (a / (2 * math.pi) * 9) % 1 - .5; R = .064 / np.maximum(np.cos(k * 2 * math.pi / 9), .5) + .0025 * np.sin(a * 4 + h * 90)
    return np.maximum(np.maximum(r - R, .036 - r), np.abs(h) - .033 - .003 * np.sin(a * 5)) * .85


def sdf_pie(p):
    d = smin(cap(p, AN + [0, 0, .10], AN + [0, .006, -.040], .031, .037), cap(p, AN + [.002, -.02, -.055], FT + [0, .02, -.006], .034, .028), .03)
    for i, (x, y, r) in enumerate(((-.030, -.066, .0150), (-.008, -.068, .0115), (.011, -.060, .0108), (.027, -.050, .0100), (.041, -.038, .0092))): d = smin(d, cap(p, FT + [x * .8, .010, -.012], FT + [x, y, -.016], r * 1.1, r), .008)
    return d


def sdf_sandalia(p):
    s = P.sdf_sole(p); f = sdf_pie(p); return np.minimum(s, np.maximum(np.maximum(f - .009, -(f + .003)), np.maximum(np.minimum(np.abs(p[..., 1] + .120) - .016, np.abs(p[..., 1] + .070) - .013), .014 - p[..., 2])))


# ---------- cabeza ----------
def sdf_cabeza(p0):
    p = mir(p0); d = ell(p, (0, .020, 1.640), (.090, .112, .102))
    d = smin(d, ell(p, (0, -.018, 1.560), (.074, .086, .092)), .040)
    d = smin(d, ell(p, (.054, -.052, 1.572), (.020, .026, .016)), .025)      # pomulo
    d = smin(d, box(p, (0, -.066, 1.470), (.030, .024, .018), .012), .035)   # menton cuadrado
    d = smin(d, cap(p, (0, -.098, 1.606), (0, -.138, 1.556), .010, .0150), .016); d = smin(d, ell(p, (0, -.124, 1.580), (.0105, .016, .015)), .010)   # nariz de gancho
    d = smin(d, ell(p, (.0170, -.112, 1.550), (.0110, .013, .0100)), .010)
    o = ell(p, (.096, .022, 1.575), (.010, .024, .036)); d = smin(d, o, .008)
    return smin(d, cap(p, (0, .018, 1.53), (0, .016, 1.37), .050, .053), .03)


def sdf_pelo(p0):
    p = mir(p0); x, y, z = p[..., 0], p[..., 1], p[..., 2]
    linea = np.interp(y, [-.11, -.075, -.03, -.012, .0, .044, .062, .13], [1.700, 1.690, 1.655, 1.575, 1.622, 1.622, 1.540, 1.505])
    d = np.maximum(sdf_cabeza(p0) - .012 - .0028 * np.sin(np.arctan2(p0[..., 0], y + .02) * 26), (linea - z) * .75)
    b = ell(p0, (0, .060, 1.796), (.046, .046, .042)) + .0035 * np.sin(p0[..., 2] * 150 + p0[..., 0] * 90)
    d = smin(d, b, .010)
    for a, l in ((-.7, .050), (.1, .062), (.8, .046)): d = np.minimum(d, cap(p0, (0, .062, 1.815), (math.sin(a) * l, .075, 1.822 + math.cos(a) * l), .013, .002))
    return d


def sdf_lazo(p):
    q = p - np.array([0, .054, 1.757]); return np.hypot(np.hypot(q[..., 0], q[..., 1]) - .032, q[..., 2]) - .0095


BAR = [(0, -.098, 1.462), (0, -.128, 1.425), (0, -.146, 1.385), (0, -.154, 1.343), (0, -.158, 1.302), (0, -.158, 1.264)]


def sdf_barba(p0):
    """Pegada a la mandibula y rematada en una trenza."""
    p = mir(p0); x, y, z = p[..., 0], p[..., 1], p[..., 2]
    linea = np.interp(x, [0, .022, .040, .062, .085], [1.500, 1.500, 1.518, 1.546, 1.586]); c = sdf_cabeza(p0) - .010 - .002 * np.sin(x * 260 + z * 60)
    d = np.maximum(np.maximum(c, (z - linea) * .8), np.maximum(y - .004, (1.462 + .62 * np.clip(y + .070, 0, .1) - z) * .85)); d = smin(d, ell(p, (0, -.092, 1.462), (.036, .032, .034)), .014)
    for i, c in enumerate(BAR[1:]):
        r = .0275 - .0024 * i
        for s in (-1, 1): q = p0 - np.array(c) - [s * r * .42, 0, 0]; a = s * .62; q = np.stack([q[..., 0] * math.cos(a) - q[..., 2] * math.sin(a), q[..., 1], q[..., 0] * math.sin(a) + q[..., 2] * math.cos(a)], -1); d = np.minimum(d, ell(q, (0, 0, 0), (r * .62, r * .72, r * 1.12)))
    return np.minimum(d, cap(p0, (0, -.156, 1.226), (0, -.150, 1.170), .017, .003))


def sdf_cuenta(p):
    q = p - np.array([0, -.158, 1.236]); return np.maximum(np.maximum(np.hypot(q[..., 0], q[..., 1]), np.abs(q[..., 0] * .7 + q[..., 1] * .7)) - .0225, np.abs(q[..., 2]) - .0120)


# ---------- rostro ----------
EXPR = dict(sereno=dict(ab=.62, ce=.000, gi=.000, bo='linea'), orgulloso=dict(ab=0, ce=.005, gi=-.003, bo='risa'), exigente=dict(ab=.85, ce=-.004, gi=.0075, bo='grito'), sorpresa=dict(ab=1.7, ce=.011, gi=-.004, bo='o'))


def rostro(expr='sereno', out=None):
    e = EXPR[expr]; W, HH = cara.W, cara.H; im = Image.new('RGBA', (W, HH), (90, 48, 32, 0)); dr = ImageDraw.Draw(im); T = lambda p, w, c=cara.INK, t=(.15, .15): cara.stroke(dr, p, w, c, t); AR = (120, 62, 40, 255); PE = (52, 42, 42, 255)
    for s in (-1, 1):
        f = lambda x, z: (s * (.038 + x), 1.598 + z); a = e['ab']
        if a == 0: T([f(-.020, -.004), f(-.007, .006), f(.008, .005), f(.021, -.005)], .0048)
        else:
            top = cara.curve([f(-.020, -.003), f(-.008, .0065 * a), f(.006, .0072 * a), f(.021, .0015)]); bot = cara.curve([f(.021, .0015), f(.008, -.0045 * a), f(-.008, -.0046 * a), f(-.020, -.003)])
            mk = Image.new('L', (W, HH), 0); ImageDraw.Draw(mk).polygon([cara.P(*q) for q in np.vstack([top, bot])], fill=255); ojo = Image.new('RGBA', (W, HH), (246, 240, 228, 255)); d = ImageDraw.Draw(ojo); r = .0050 if a > 1.2 else .0078
            for k, c in ((1, (58, 34, 16)), (.74, (176, 112, 38)), (.40, (24, 14, 12))): d.ellipse([*cara.P(s * .037 - r * k, 1.5985 + r * k), *cara.P(s * .037 + r * k, 1.5985 - r * k)], fill=c + (255,))
            d.ellipse([*cara.P(s * .037 - r * .55, 1.5985 + r * .7), *cara.P(s * .037 - r * .1, 1.5985 + r * .25)], fill=(255, 255, 255, 255)); im.paste(ojo, (0, 0), mk); dr = ImageDraw.Draw(im); T(top[::8], .0046, t=(.4, .5)); T(bot[::8], .0015)
        for k in (-1, 0, 1): T([f(.026, .001 + k * .003), f(.033, k * .0065 + .001)], .0015, AR)                                   # patas de gallo
        T([f(-.012, -.013), f(.002, -.0155), f(.014, -.012)], .0017, AR)
        g = e['gi']; z = .019 + e['ce']; c = cara.curve([f(-.022, z - .002 - g), f(-.004, z + .003), f(.012, z + .005 + g * .5), f(.029, z - .005 + g * .4)]); n = np.linspace(0, 1, len(c)); th = .0060 * (1 - n**2 * .75); cara.poly(dr, np.vstack([c + np.c_[0 * th, th], (c - np.c_[0 * th, th])[::-1]]), PE)
        T([(s * .026, 1.556), (s * .036, 1.545), (s * .041, 1.530)], .0022, AR)
        b = {'risa': .004, 'grito': .003, 'o': .003}.get(e['bo'], 0); c = cara.curve([(s * .002, 1.5355 + b), (s * .018, 1.5345 + b), (s * .034, 1.526), (s * .046, 1.512)]); n = np.linspace(0, 1, len(c)); th = .0050 * np.minimum(1, .5 + n * 3) * (1 - n**3 * .7); cara.poly(dr, np.vstack([c + np.c_[0 * th, th], (c - np.c_[0 * th, th])[::-1]]), PE)     # bigote
    for z, w in ((1.655, .030), (1.666, .022)): T([(-w, z), (0, z + .002), (w, z)], .0017, AR)
    T([(.058, 1.585), (.066, 1.566), (.063, 1.548)], .0032, (214, 150, 112, 255))                                                    # cicatriz de cantera
    z = 1.5165
    if e['bo'] == 'linea': T([(-.020, z), (0, z + .001), (.021, z + .003)], .0030)
    else:
        sh = dict(risa=[(-.027, z + .006), (0, z + .003), (.027, z + .006), (.018, z - .010), (0, z - .014), (-.018, z - .010)], grito=[(-.024, z + .006), (0, z + .009), (.024, z + .006), (.021, z - .011), (0, z - .015), (-.021, z - .011)], o=[(-.010, z), (0, z + .007), (.010, z), (.009, z - .009), (0, z - .013), (-.009, z - .009)])[e['bo']]; sh = sh + sh[:1]
        mk = Image.new('L', (W, HH), 0); ImageDraw.Draw(mk).polygon([cara.P(*q) for q in cara.curve(sh)], fill=255); l = Image.new('RGBA', (W, HH), (74, 20, 24, 255)); d = ImageDraw.Draw(l)
        if e['bo'] != 'o': cara.poly(d, [(-.03, z + .02), (.03, z + .02), (.028, z), (0, z - .002), (-.028, z)], (246, 240, 226, 255))
        im.paste(l, (0, 0), mk); dr = ImageDraw.Draw(im); T(sh, .0024, t=(1, 1))
    im = im.resize((W // 2, HH // 2), Image.LANCZOS)
    if out: im.save(out)
    return im


def cara_t(expr, tex): P.set_face(expr, tex, 't_cara', 'teson', rostro)


# ---------- montaje ----------
def build(tex, expr='sereno'):
    os.makedirs(tex, exist_ok=True); arm = bpy.data.armatures.new('teson'); rig = bpy.data.objects.new('teson', arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in P.bones():
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True

    def add(ob, mat, th=.0030):
        ob.data.materials.append(mat); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; th and P.outline(ob, th)
    def fijo(ob, b): ob.vertex_groups.new(name=b).add(range(len(ob.data.vertices)), 1, 'REPLACE')
    tr = ['cadera', 'torso', 'pecho']; lados = lambda *q: [f'{b}.{s}' for b in q for s in 'LR']; todo = tr + lados('hombro', 'brazo', 'antebrazo', 'muslo', 'pierna'); piel = P.toon('t_piel', PIEL)
    def pesa(ob, v, names, s=7.): return P.set_weights(ob, v, names, s)
    ob, v = P.mesh_from('t_cuerpo', sdf_piel, (-.62, -.20, .12), (.62, .20, 1.46), .0060); pesa(ob, v, todo); add(ob, piel)
    ob, v = P.mesh_from('t_chaleco', sdf_chaleco, (-.28, -.22, .81), (.28, .22, 1.49), .0050); P.attr(ob, 'borde', borde_chaleco(v)); pesa(ob, v, tr + lados('hombro')); add(ob, P.toon('t_vino', VINO, [('borde', CREMA)]))
    ob, v = P.mesh_from('t_pantalon', sdf_pantalon, (-.30, -.20, .20), (.30, .20, 1.04), .0060); P.attr(ob, 'puno', .262 - v[:, 2]); pesa(ob, v, ['cadera'] + lados('muslo', 'pierna')); add(ob, P.toon('t_mostaza', MOSTAZA, [('puno', VINO)]))
    ob, v = P.mesh_from('t_faja', sdf_faja, (-.23, -.24, .74), (.23, .20, 1.07), .0036); fijo(ob, 'cadera'); add(ob, P.toon('t_cuerda', CUERDA), .0022)
    ob, v = P.mesh_from('t_cabeza', sdf_cabeza, (-.13, -.18, 1.36), (.13, .16, 1.77), .0036); q = np.zeros_like(v); q[:, 0] = (v[:, 0] - cara.X0) / (cara.X1 - cara.X0); q[:, 1] = (v[:, 2] - cara.Z0) / (cara.Z1 - cara.Z0); ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); P.attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1]); f = f'{tex}/teson_{expr}.png'; rostro(expr, f); fijo(ob, 'cabeza'); add(ob, P.toon('t_cara', PIEL, img=bpy.data.images.load(f), edge=-.05, cast=False), .0022)
    mp = lambda: P.toon('t_pelo', PELO, [('cana', CANA)], hair=True)
    ob, v = P.mesh_from('t_pelo', sdf_pelo, (-.13, -.14, 1.49), (.13, .19, 1.90), .0032); a = np.arctan2(np.abs(v[:, 0]), .10 - v[:, 1]); P.attr(ob, 'cana', np.where((v[:, 2] < 1.755) & (v[:, 1] < .03), .011 - np.abs(np.abs(v[:, 0]) - .058 + .25 * (v[:, 1] + .05)), -1)); fijo(ob, 'cabeza'); add(ob, mp(), .0020)
    ob, v = P.mesh_from('t_barba', sdf_barba, (-.12, -.20, 1.15), (.12, .04, 1.62), .0030); P.attr(ob, 'cana', .0065 - np.abs(np.abs(v[:, 0]) - .020) - 10 * (v[:, 2] < 1.43)); fijo(ob, 'cabeza'); add(ob, bpy.data.materials['t_pelo'], .0018)
    ob, v = P.mesh_from('t_lazo', sdf_lazo, (-.06, -.01, 1.73), (.06, .11, 1.785), .0026); fijo(ob, 'cabeza'); add(ob, bpy.data.materials['t_vino'], .0018); P.attr(ob, 'borde', -np.ones(len(v)))
    ob, v = P.mesh_from('t_cuenta', sdf_cuenta, (-.04, -.20, 1.21), (.04, -.12, 1.26), .0022); fijo(ob, 'cabeza'); mpi = P.toon('t_piedra', PIEDRA, [('veta', (.42, .43, .44))]); P.attr(ob, 'veta', -np.ones(len(v))); add(ob, mpi, .0018)
    def par(n, f, lo, hi, h, mat, bn, th=.0024, veta=False):
        for s, k in ((1, 'L'), (-1, 'R')):
            l, u = (lo, hi) if s > 0 else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])); ob, v = P.mesh_from(f't_{n}.{k}', lambda p: f(p * [s, 1, 1]), l, u, h)
            if veta: P.attr(ob, 'veta', .0040 - np.abs(np.sin(v[:, 0] * 60 + 2 * np.sin(v[:, 2] * 70) + v[:, 1] * 40)) * .02)
            pesa(ob, v, [f'{b}.{k}' for b in bn], 6.) if len(bn) > 1 else fijo(ob, f'{bn[0]}.{k}'); add(ob, mat, th)
    par('mano', P.sdf_hand, (.48, -.12, .79), (.73, .07, 1.05), .0026, piel, ['antebrazo', 'mano', 'pul_a', 'pul_b'] + [f'd{i}{k}' for i in range(4) for k in 'ab'])
    par('aro', sdf_piedra, (.40, -.10, .90), (.64, .11, 1.11), .0032, mpi, ['antebrazo'], .0030, True)
    par('pie', sdf_pie, (.05, -.26, .0), (.22, .08, .25), .0036, piel, ['pierna', 'pie']); par('sandalia', sdf_sandalia, (.05, -.26, -.02), (.22, .11, .12), .0036, P.toon('t_paja', PAJA), ['pie'])
    rig.scale = (ESC,) * 3; return rig


D = lambda **k: {a.replace('_', '.', 1): b for a, b in k.items()}
QUIETO = dict(dirs=D(brazo_L=(.34, .02, -1), brazo_R=(-.34, .02, -1), antebrazo_L=(.14, -.16, -1), antebrazo_R=(-.14, -.16, -1), mano_L=(.04, -.14, -1), mano_R=(-.04, -.14, -1)), curl=(.35, .35))
JARRAS = dict(dirs=D(brazo_L=(.95, .22, -.75), brazo_R=(-.95, .22, -.75), antebrazo_L=(-.80, -.42, -.42), antebrazo_R=(.80, -.42, -.42), mano_L=(-.5, -.8, -.2), mano_R=(.5, -.8, -.2), muslo_L=(.20, 0, -1), muslo_R=(-.20, 0, -1), pierna_L=(.10, .03, -1), pierna_R=(-.10, .03, -1)), curl=(.8, .8))
ORDENA = dict(dirs=D(brazo_L=(.75, -.62, .10), antebrazo_L=(.40, -1, .12), mano_L=(.35, -1, .05), brazo_R=(-.95, .22, -.75), antebrazo_R=(.80, -.42, -.42), mano_R=(.5, -.8, -.2), muslo_L=(.20, -.12, -1), muslo_R=(-.22, .10, -1)), curl=(.10, .8))
CARGA = dict(dirs=D(brazo_L=(.62, -.10, .80), brazo_R=(-.62, -.10, .80), antebrazo_L=(-.05, -.05, 1), antebrazo_R=(.05, -.05, 1), mano_L=(-.3, 0, .9), mano_R=(.3, 0, .9), muslo_L=(.42, -.45, -.85), muslo_R=(-.42, -.45, -.85), pierna_L=(.02, .42, -1), pierna_R=(-.02, .42, -1), pie_L=(.3, -1, -.28), pie_R=(-.3, -1, -.28)), curl=(.05, .05), root=(0, 0, -.075))
C = (.0, .0, 1.00, 2.18); K = 1.72
TOMAS = {'frente': (C, QUIETO, 'sereno'), 'tres': ((38, 4, *C[2:]), QUIETO, 'sereno'), 'lado': ((90, 0, *C[2:]), QUIETO, 'sereno'), 'atras': ((180, 0, *C[2:]), QUIETO, 'sereno'), 'ordena': ((-24, -3, 1.0, 2.18), ORDENA, 'exigente'), 'carga': ((-18, -3, 1.12, 2.5), CARGA, 'exigente'), 'dupla': ((-6, 0, 1.0, 2.25), JARRAS, 'orgulloso'),
         **{f'c_{e}': ((a, -3, K, .66), QUIETO, e) for e, a in dict(sereno=-16, orgulloso=14, exigente=-12, sorpresa=10).items()}}

if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None)
    bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); rig = build(out); print('modelo', round(time.time() - t, 1), 's', flush=True); sc, cam = H.setup((R, R)); otro = None
    for n in a:
        c, p, e = TOMAS[n]; P.pose(rig, **p); cara_t(e, out); rig.location = (0, 0, 0)
        if n == 'dupla': otro = P.build(tex=out); P.pose(otro, **H.IDLE); P.set_face('decidido', out); otro.location = (.52, 0, 0); rig.location = (-.42, 0, 0)
        H.shoot(sc, cam, *c); sc.render.resolution_x = R if n[:2] == 'c_' or n in ('ordena', 'carga', 'dupla') else int(R * .62); sc.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True); print(n, flush=True)
    if blend: P.pose(rig, **QUIETO); cara_t('sereno', out); rig.location = (0, 0, 0); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
