"""Rock Lee (genin, primera parte): traje verde, vendas, calentadores y pesas ocultas. Mismos huesos que el protagonista.
Uso: python lee.py SALIDA toma... [--res N] [--blend ARCHIVO]"""
import os, sys, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..', 'entrenamiento-100-dias'))
import personaje as P, cara, hoja as H
from personaje import smin, ell, cap, box, SH, EL, WR, HP, KN, AN, FT, ARM

ESC = .92                                               # a escala del protagonista: 1.61 m
lin = lambda *c: tuple((x / 255 / 12.92 if x < 11 else ((x / 255 + .055) / 1.055)**2.4) for x in c)
PIEL = lin(248, 206, 176); VERDE = lin(52, 116, 98); VENDA = lin(226, 226, 230); NARANJA = lin(220, 146, 88); ROJO = lin(176, 44, 40)
METAL = lin(176, 184, 196); NEGRO = lin(24, 23, 28); SUELA = lin(52, 54, 70); HUESO = lin(214, 211, 190); TINTA = (22, 18, 22, 255)
mir = lambda p: np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)
U = EL - SH; V = WR - EL


# ---------- cuerpo ----------
def sdf_tronco(p):
    d = ell(p, (0, .008, 1.240), (.150, .096, .190))
    d = smin(d, ell(p, (0, .006, 1.060), (.114, .086, .170)), .06)
    d = smin(d, ell(p, (0, .008, .935), (.136, .102, .110)), .05)
    d = smin(d, ell(p, (.062, -.056, 1.285), (.066, .036, .046)), .035)
    return smin(d, cap(p, (0, .020, 1.372), (.150, .015, 1.352), .046, .050), .04)


def sdf_traje(p0):
    p = mir(p0); d = sdf_tronco(p)
    a = smin(cap(p, SH, EL, .055, .042), cap(p, EL, EL + V * .34, .042, .042), .015)
    a = smin(a, ell(p, SH + [.000, 0, -.016], (.054, .054, .056)), .03); a = smin(a, cap(p, SH + U * .38 + [0, -.012, .004], SH + U * .70 + [0, -.010, .002], .040, .034), .02)
    a = a + P.folds(p, SH, EL, 3.4, .0026, [(.92, .16, 1)])
    l = smin(cap(p, HP, KN, .082, .059), cap(p, KN, AN + [0, 0, .20], .054, .040), .02)
    l = smin(l, cap(p, HP + [.010, -.018, -.06], KN + [0, -.012, .10], .060, .046), .03) + P.folds(p, HP, KN, 3.4, .0030, [(.96, .13, 1)])
    d = smin(smin(d, a, .035), l, .035)
    d = d + P.folds(p, np.array([0, 0, 1.24]), np.array([0, 0, .92]), 5, .0028, [(.45, .16, 1)])
    d = smin(d, cap(p, (.030, .024, 1.408), (.150, .018, 1.368), .034, .036), .050)                    # trapecio
    return smin(d, cap(p, (0, .018, 1.375), (0, .012, 1.400), .070, .062), .03)


def sdf_cuello(p):
    """Cuello alto y flojo, un poco abierto."""
    z = p[..., 2]; c = .016 - .10 * (z - 1.38); r = np.hypot(p[..., 0], (p[..., 1] - c) * .94)
    R = np.interp(z, [1.35, 1.385, 1.42, 1.455, 1.475], [.076, .076, .070, .076, .080]) + .0016 * np.sin(np.arctan2(p[..., 0], -p[..., 1]) * 3 + z * 90)
    top = 1.462 - .10 * np.clip(-p[..., 1], 0, .1) + .10 * np.clip(p[..., 1], 0, .1)
    return np.maximum(np.maximum(r - R, R - .009 - r), np.maximum(z - top, 1.355 - z)) * .85


def sdf_cuello_piel(p): return cap(p, (0, .018, 1.36), (0, .008, 1.52), .050, .047)


def _venda_brazo(p):
    q = p - EL; t = np.clip(q @ V / (V @ V), 0, 1); r = np.linalg.norm(q - t[..., None] * V, axis=-1)
    h = t * np.linalg.norm(V); a = np.arctan2(q @ np.array([0, -1., 0]), q @ np.cross(ARM, [0, -1., 0]))
    paso = (h + .0040 * np.sin(a + .6)) / .0235; return r, t, h, paso


def sdf_venda(p):
    """Del codo a la mitad de los dedos, en vueltas que se encajan."""
    r, t, h, paso = _venda_brazo(p); d = r - np.interp(t, [0, .22, .45, 1], [.044, .0485, .047, .034]) - .0022 * (paso % 1)
    d = np.maximum(d, (.20 - t) * .28); m = P.sdf_hand(p) - .0042; k = (p - WR) @ ARM
    m = np.maximum(m, k - .098 + .010 * np.sin((p - WR) @ P.F_ACROSS * 60))
    a, b = P.hpt(.048, .054, .012), P.hpt(.077, .066, .016); u = (b - a) / np.linalg.norm(b - a); m = np.maximum(m, np.minimum((p - a) @ u + .004, (p - WR) @ P.F_ACROSS - .040)); return smin(d, m, .012)


def linea_venda(v):
    _, t, h, paso = _venda_brazo(v); k = (v - WR) @ ARM; b = (v - WR) @ P.F_ACROSS; brazo = .045 - np.minimum(paso % 1, 1 - paso % 1)
    m = (k + .30 * b) / .021; mano = .055 - np.minimum(m % 1, 1 - m % 1); return np.where(k > .004, mano, brazo) * .02


def sdf_calenton(p0):
    """Calentador naranja acanalado, de la rodilla al empeine; debajo caben las pesas."""
    p = mir(p0); z = p[..., 2]; c = np.interp(z, [AN[2], KN[2]], [AN[0], KN[0]]); y = np.interp(z, [AN[2], KN[2]], [AN[1] - .006, KN[1]])
    x = p[..., 0] - c; w = p[..., 1] - y; a = np.arctan2(x, -w); r = np.hypot(x, w)
    R = np.interp(z, [.055, .075, .100, .150, .28, .41, .445, .460], [.066, .078, .073, .066, .070, .067, .071, .065]) + .0026 * np.cos(a * 12) + .0022 * np.sin(z * 75 + a) * np.clip((.20 - z) / .08, 0, 1)
    return np.maximum(np.maximum(r - R, .044 - r), np.maximum(z - .456 - .005 * np.sin(a * 2), .058 + .16 * np.clip(-w, 0, .1) - z)) * .8


def linea_calenton(v):
    z = v[:, 2]; c = np.interp(z, [AN[2], KN[2]], [AN[0], KN[0]]); y = np.interp(z, [AN[2], KN[2]], [AN[1] - .006, KN[1]]); a = np.arctan2(np.abs(v[:, 0]) - c, -(v[:, 1] - y))
    k = a * 12 / (2 * math.pi) + .5 + .05 * np.sin(z * 40 + a * 3); return (.075 - np.abs(k % 2 - 1)) * .04


def sdf_pie(p):
    d = smin(cap(p, AN + [0, 0, .06], AN + [0, .006, -.040], .036, .038), cap(p, AN + [.002, -.02, -.055], FT + [0, .02, -.006], .034, .030), .03)
    for x, y, r in ((-.030, -.066, .0150), (-.008, -.068, .0115), (.011, -.060, .0108), (.027, -.050, .0100), (.041, -.038, .0092)): d = smin(d, cap(p, FT + [x * .8, .010, -.012], FT + [x, y, -.016], r * 1.1, r), .006)
    return d


def sdf_sandalia(p):
    """Sandalia ninja: talon cerrado, empeine cubierto, dedos al aire."""
    f = sdf_pie(p); y = p[..., 1]; upper = np.maximum(np.maximum(f - .0085, -(f + .003)), np.maximum(-.150 - y + .10 * (p[..., 0] - .13), .012 - p[..., 2]))
    return np.minimum(P.sdf_sole(p), np.maximum(upper, p[..., 2] - .125))


def sdf_cinta(p):
    r = np.hypot(p[..., 0] / .139, (p[..., 1] - .008) / .106); d = np.maximum(np.abs((r - 1) * .106) - .0060, np.abs(p[..., 2] - .985 - .010 * np.cos(np.arctan2(p[..., 0], -p[..., 1]))) - .0220)
    n = ell(p, (0, .124, .978), (.020, .014, .018))
    for a, b in (((.006, .128, .97), (.034, .146, .85)), ((-.006, .128, .97), (-.026, .150, .83))): n = np.minimum(n, box(p, tuple((np.array(a) + b) / 2), (.016, .0022, abs(a[2] - b[2]) / 2), .002, np.array(Matrix.Rotation(math.atan2(b[0] - a[0], a[2] - b[2]), 3, 'Y'))))
    return np.minimum(d, n) * .9


def sdf_placa(p):
    r = np.hypot(p[..., 0] / .139, (p[..., 1] - .008) / .106); d = np.abs((r - 1) * .106 - .0085) - .0030
    q = np.maximum(np.abs(p[..., 0]) - .054, np.abs(p[..., 2] - .995) - .0205); return np.maximum(np.maximum(d, q), p[..., 1])


def hoja_konoha(v):
    """Distancia con signo al simbolo de la Hoja, grabado en la placa."""
    a = np.linspace(0, 2 * math.pi * 1.75, 200); r = .0012 + .0078 * a / a[-1]; f = a[-1] - math.radians(150); pts = [np.c_[r * np.cos(f - a), r * np.sin(f - a)]]      # espiral que cierra abajo a la izquierda
    L = lambda *q: np.vstack([np.linspace(q[i], q[i + 1], 40) for i in range(len(q) - 1)]); e = pts[0][-1]; b = np.linspace(math.radians(118), math.radians(-128), 90); R = .0108
    arco = np.c_[R * np.cos(b), R * np.sin(b)]; sube = np.radians(np.linspace(118, 75, 20)); punta = (.0200, .0118); m = (b > math.radians(-128)) & (b < math.radians(8))
    pts += [arco[m], L((R * math.cos(math.radians(8)), R * math.sin(math.radians(8))), punta, (R * math.cos(math.radians(75)), R * math.sin(math.radians(75)))), np.c_[R * np.cos(sube), R * np.sin(sube)], L(e, (-.0170, -.0112), arco[-1])]
    from scipy.spatial import cKDTree
    d = cKDTree(np.vstack(pts)).query(np.c_[v[:, 0], v[:, 2] - .995])[0]; rem = np.min([np.hypot(np.abs(v[:, 0]) - .047, v[:, 2] - .995 - s * .0135) for s in (-1, 1)], 0)
    return np.maximum(.00085 - d, .0022 - rem)


# ---------- cabeza ----------
def sdf_cabeza(p0):
    p = mir(p0); d = ell(p, (0, .020, 1.640), (.092, .108, .098))
    d = smin(d, ell(p, (0, -.018, 1.565), (.077, .084, .092)), .040)
    d = smin(d, ell(p, (0, -.052, 1.488), (.036, .040, .030)), .050)
    d = smin(d, cap(p, (0, -.098, 1.566), (0, -.1085, 1.543), .006, .0095), .016)
    return smin(d, cap(p, (0, .018, 1.53), (0, .016, 1.42), .046, .046), .03)


def _tazon(p):
    x, y, z = p[..., 0], p[..., 1] - .016, p[..., 2]
    d1 = ell(p, (0, .016, 1.612), (.119, .134, .150)); R = np.interp(z, [1.46, 1.485, 1.51, 1.55, 1.59, 1.612], [.56, .68, .80, .925, .985, 1.0])
    d2 = (np.hypot(x / .119, y / .134) - R) * .119; return np.where(z > 1.612, d1, d2)


def mechon(x):
    """Borde del flequillo: recto, con cortes finos."""
    m = sum(np.clip(1 - np.abs(x - c) / w, 0, 1)**1.3 * h for c, w, h in ((-.056, .0055, .014), (-.030, .0055, .017), (-.004, .0065, .026), (.021, .0050, .015), (.043, .0055, .018), (.062, .0050, .012)))
    return 1.6165 + m - 1.2 * x**2 + .0018 * np.sin(x * 210)


def sdf_pelo(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; d = _tazon(p) + .0009 * np.sin(np.arctan2(x, -(y - .016)) * 40)
    w = np.interp(z, [1.46, 1.49, 1.53, 1.57, 1.61], [.046, .058, .0735, .0800, .0805]); cara_ = np.maximum(np.maximum(np.abs(x) - w, z - mechon(x)), y + .012)
    d = np.maximum(d, -cara_ * .8); base = np.interp(y, [-.11, -.05, 0, .06, .15], [1.478, 1.480, 1.494, 1.508, 1.512]) + .0030 * np.sin(np.arctan2(x, -(y - .016)) * 13)
    return np.maximum(d, (base - z) * .9)


def brillo(v):
    """Franja blanca partida, como en el anime."""
    x, y, z = v[:, 0], v[:, 1] - .016, v[:, 2]; a = np.arctan2(x, -y); c = 1.6880 - .010 * np.cos(a * 1.0) + .004; k = a * 9.5
    alto = .0125 + .0045 * np.sin(k * 1.7 + .8); cortes = np.min([np.abs(a - q) - w for q, w in ((-.92, .030), (-.70, .012), (-.42, .045), (-.27, .012), (-.02, .050), (.16, .014), (.34, .035), (.62, .012), (.80, .040))], 0)
    return np.minimum(np.minimum(alto - np.abs(z - c), cortes * .10), (1.13 - np.abs(a)) * .1)


# ---------- rostro ----------
# ab: apertura del ojo, pu: pupila, ce/gi: alto y giro de la ceja, bo: boca
EXPR = dict(firme=dict(gi=.0050, bo='linea'), sonrisa=dict(gi=.0060, ce=.001, bo='dientes'), esfuerzo=dict(gi=.0095, ce=-.004, ab=.80, bo='aprieta', sudor=1), llanto=dict(gi=-.0070, ce=.004, bo='tiembla', cerrado=1, lagrimas=1), sorpresa=dict(gi=-.0030, ce=.007, pu=.55, bo='o'), feliz=dict(gi=-.002, ce=.005, cerrado=2, bo='risa'))
EX, EZ, RO = .0395, 1.5800, .0195


def rostro(expr='firme', out=None):
    e = dict(ab=1, pu=1, ce=0, gi=0, cerrado=0); e.update(EXPR[expr]); W, HH = cara.W, cara.H; im = Image.new('RGBA', (W, HH), (190, 120, 96, 0)); dr = ImageDraw.Draw(im); T = lambda p, w, c=TINTA, t=(.15, .15): cara.stroke(dr, p, w, c, t); SO = (190, 118, 96, 255)
    disco = lambda d, x, z, r, c, k=1: d.ellipse([*cara.P(x - r, z + r * k), *cara.P(x + r, z - r * k)], fill=c)
    xs = np.linspace(-.115, .115, 400); cara.poly(dr, [(-.115, 1.725)] + [(x, z) for x, z in zip(xs, mechon(xs) - .0060)] + [(.115, 1.725)], SO)            # sombra del flequillo
    for s in (-1, 1):
        x0 = s * EX; f = lambda x, z: (x0 + s * x, EZ + z)
        if e['cerrado']:
            k = .008 if e['cerrado'] == 2 else -.008
            T([f(-.019, -k * .6), f(-.009, k * .7), f(.006, k * .8), f(.020, -k * .6)], .0046)
        else:
            a = e['ab']; r = RO
            disco(dr, x0, EZ, r + .0019, TINTA, a); disco(dr, x0, EZ, r - .0005, (252, 252, 252, 255), a); q = .0098 * e['pu']; px = x0 - s * .0012
            disco(dr, px, EZ, q, (14, 12, 16, 255)); disco(dr, px - .0033 * e['pu'], EZ + .0036 * e['pu'], .0030 * e['pu'], (150, 150, 158, 255))
            for g in (-128, -108, -88): c, n = math.cos(math.radians(g + 38)), math.sin(math.radians(g + 38)) * a; T([f(c * r, n * r), f(c * (r + .0072), n * (r + .0072))], .0020, t=(.9, .5))       # pestanas de abajo
        z = .0215 + e['ce']; g = e['gi']; c = np.array([f(-.0215, z - g), f(-.006, z + .001 - g * .3), f(.010, z + .001 + g * .5), f(.0255, z - .003 + g * .8)]); c = cara.curve(c); n = np.linspace(0, 1, len(c)); th = .0088 * (1 - .28 * n**2)    # cejas de azotador
        sup, inf = c + np.c_[0 * th, th], c - np.c_[0 * th, th]; cara.poly(dr, np.vstack([sup, [f(.0290, z - .004 + g)], inf[::-1], [f(-.0245, z - g - .003), f(-.0205, z - g + .001), f(-.0250, z - g + .004)]]), TINTA)
    T([(-.0062, 1.5365), (0, 1.5335), (.0062, 1.5365)], .0026, SO); T([(-.0030, 1.5400), (.0, 1.5375), (.0030, 1.5400)], .0030, SO)
    z = 1.5075; b = e['bo']; blanco = (250, 248, 242, 255)
    if b == 'linea': T([(-.0215, z), (-.008, z + .0010), (.009, z + .0006), (.0230, z + .0034)], .0024)
    elif b == 'tiembla': T([(x, z - .003 + .0024 * math.sin(i * math.pi) + .0022 * (-1)**i) for i, x in enumerate(np.linspace(-.022, .022, 8))], .0026)
    else:
        sh = dict(dientes=[(-.0270, z + .0020), (-.008, z + .0012), (.012, z + .0040), (.0320, z + .0110), (.0265, z - .0040), (.008, z - .0105), (-.014, z - .0080)], aprieta=[(-.0240, z + .004), (0, z + .007), (.0240, z + .004), (.0230, z - .008), (0, z - .0095), (-.0230, z - .008)], o=[(-.0095, z), (0, z + .0085), (.0095, z), (.0085, z - .010), (0, z - .015), (-.0085, z - .010)], risa=[(-.0290, z + .0090), (0, z + .0045), (.0290, z + .0090), (.020, z - .0110), (0, z - .0180), (-.020, z - .0110)])[b]; sh = sh + sh[:1]
        mk = Image.new('L', (W, HH), 0); ImageDraw.Draw(mk).polygon([cara.P(*q) for q in cara.curve(sh)], fill=255); l = Image.new('RGBA', (W, HH), blanco if b in ('dientes', 'aprieta') else (120, 34, 40, 255)); d = ImageDraw.Draw(l)
        if b == 'risa': cara.poly(d, [(-.035, z + .02), (.035, z + .02), (.030, z + .002), (0, z - .001), (-.030, z + .002)], blanco); disco(d, 0, z - .020, .011, (222, 110, 104, 255))
        if b == 'aprieta': cara.stroke(d, [(-.03, z - .001), (.03, z - .001)], .0015, TINTA, (1, 1)); [cara.stroke(d, [(k, z + .01), (k, z - .012)], .0010, (120, 110, 116, 255), (1, 1)) for k in np.arange(-.018, .019, .009)]
        im.paste(l, (0, 0), mk); dr = ImageDraw.Draw(im); T(sh, .0024, t=(1, 1))
    if e.get('lagrimas'):
        for s in (-1, 1):
            for x, w in ((.034, .0052), (.047, .0040)): T([(s * x, EZ - .004), (s * (x + .003), 1.548), (s * (x - .001), 1.515), (s * (x - .010), 1.485)], w * 2, (176, 216, 244, 255), (.5, .9)); T([(s * (x + .001), EZ - .010), (s * (x + .004), 1.548), (s * x, 1.520)], w * .5, (244, 250, 255, 255))
    if e.get('sudor'):
        for x, zz, k in ((.064, 1.548, .9), (-.066, 1.560, .75)): c = cara.curve([(x, zz + .012 * k), (x + .0045 * k, zz), (x, zz - .0055 * k), (x - .0045 * k, zz), (x, zz + .012 * k)]); cara.poly(dr, c, (190, 228, 248, 255)); T(c[::20], .0014, t=(1, 1))
    im = im.resize((W // 2, HH // 2), Image.LANCZOS)
    if out: im.save(out)
    return im


def cara_l(expr, tex): P.set_face(expr, tex, 'l_cara', 'lee', rostro)


ARRUGAS = [('f', [(.020, .800), (.052, .824), (.092, .830)], .0036), ('f', [(.024, .770), (.060, .780), (.092, .776)], .0028), ('f', [(.070, .545), (.100, .528), (.140, .536)], .0034), ('f', [(.165, .505), (.135, .494), (.108, .498)], .0028),
           ('f', [(.105, 1.075), (.088, 1.050), (.060, 1.042)], .0030), ('f', [(.340, 1.150), (.362, 1.165), (.392, 1.160)], .0032), ('f', [(.322, 1.190), (.345, 1.196), (.368, 1.212)], .0026),
           ('f', [(.018, 1.262), (.050, 1.246), (.085, 1.256)], .0026), ('b', [(.130, 1.290), (.108, 1.250), (.100, 1.200)], .0034), ('b', [(.070, .520), (.110, .506), (.150, .518)], .0032), ('b', [(.020, .832), (.060, .815), (.105, .830)], .0036), ('b', [(.012, 1.300), (.010, 1.200), (.012, 1.100)], .0026)]


# ---------- montaje ----------
def textura(ob, v, x0, x1, z0, z1, eje=0):
    q = np.zeros_like(v); q[:, 0] = (v[:, eje] - x0) / (x1 - x0); q[:, 1] = (v[:, 2] - z0) / (z1 - z0); ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); P.attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1])


CAB = 1.13; BC = np.array([0, .010, 1.440])
def cabezon(ob, v): ob.data.vertices.foreach_set('co', ((v - BC) * CAB + BC).astype(np.float32).ravel()); ob.data.update()


def build(tex, expr='firme'):
    os.makedirs(tex, exist_ok=True); arm = bpy.data.armatures.new('lee'); rig = bpy.data.objects.new('lee', arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in P.bones():
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True

    def add(ob, mat, th=.0030):
        ob.data.materials.append(mat); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; th and P.outline(ob, th)
    def fijo(ob, b): ob.vertex_groups.new(name=b).add(range(len(ob.data.vertices)), 1, 'REPLACE')
    tr = ['cadera', 'torso', 'pecho']; todo = tr + [f'{b}.{s}' for b in ('hombro', 'brazo', 'antebrazo', 'muslo', 'pierna') for s in 'LR']; piel = P.toon('l_piel', PIEL)
    ob, v = P.mesh_from('l_traje', sdf_traje, (-.50, -.20, .24), (.50, .20, 1.49), .0060); W = P.set_weights(ob, v, todo); add(ob, P.toon('l_verde', VERDE)); P.creases(ob, v, W, todo, add, ARRUGAS, P.solid('l_trazo', lin(20, 52, 48)))
    ob, v = P.mesh_from('l_cuello', sdf_cuello, (-.10, -.10, 1.34), (.10, .12, 1.49), .0034); fijo(ob, 'cuello'); add(ob, bpy.data.materials['l_verde'], .0026)
    ob, v = P.mesh_from('l_nuca', sdf_cuello_piel, (-.07, -.06, 1.35), (.07, .09, 1.53), .0050); P.set_weights(ob, v, ['cuello', 'cabeza']); add(ob, piel, 0)
    ob, v = P.mesh_from('l_cinta', sdf_cinta, (-.17, -.13, .78), (.17, .18, 1.03), .0034); fijo(ob, 'cadera'); add(ob, P.toon('l_rojo', ROJO), .0024)
    ob, v = P.mesh_from('l_placa', sdf_placa, (-.060, -.13, .968), (.060, -.07, 1.022), .0009); P.attr(ob, 'grabado', hoja_konoha(v)); fijo(ob, 'cadera'); add(ob, P.toon('l_metal', METAL, [('grabado', NEGRO)], cast=False, edge=-.05), .0022)
    ob, v = P.mesh_from('l_cabeza', sdf_cabeza, (-.13, -.15, 1.40), (.13, .16, 1.76), .0034); textura(ob, v, cara.X0, cara.X1, cara.Z0, cara.Z1); f = f'{tex}/lee_{expr}.png'; rostro(expr, f); cabezon(ob, v); fijo(ob, 'cabeza'); add(ob, P.toon('l_cara', PIEL, img=bpy.data.images.load(f), edge=-.12, cast=False), .0022)
    ob, v = P.mesh_from('l_pelo', sdf_pelo, (-.14, -.14, 1.47), (.14, .17, 1.78), .0024); P.attr(ob, 'brillo', brillo(v)); cabezon(ob, v); fijo(ob, 'cabeza'); add(ob, P.toon('l_pelo', NEGRO, [('brillo', (.95, .95, .97))], cast=False, edge=-2), .0020)

    def par(n, f, lo, hi, h, mat, bn, th=.0024, extra=None):
        for s, k in ((1, 'L'), (-1, 'R')):
            l, u = (lo, hi) if s > 0 else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])); ob, v = P.mesh_from(f'l_{n}.{k}', lambda p: f(p * [s, 1, 1]), l, u, h)
            if extra: P.attr(ob, 'linea', extra(v * [s, 1, 1]))
            P.set_weights(ob, v, [f'{b}.{k}' for b in bn], 6.) if len(bn) > 1 else fijo(ob, f'{bn[0]}.{k}'); add(ob, mat, th)
    dedos = ['antebrazo', 'mano', 'pul_a', 'pul_b'] + [f'd{i}{k}' for i in range(4) for k in 'ab']
    par('mano', P.sdf_hand, (.52, -.12, .79), (.73, .07, 1.02), .0026, piel, dedos, .0020)
    par('venda', sdf_venda, (.36, -.12, .81), (.70, .08, 1.18), .0026, P.toon('l_venda', VENDA, [('linea', lin(96, 94, 108))]), dedos, .0024, linea_venda)
    par('calenton', sdf_calenton, (.02, -.12, .04), (.23, .11, .47), .0034, P.toon('l_naranja', NARANJA, [('linea', lin(112, 62, 38))]), ['pierna'], .0028, linea_calenton)
    par('pie', sdf_pie, (.05, -.26, .0), (.22, .08, .19), .0034, piel, ['pie'], .0020); par('sandalia', sdf_sandalia, (.05, -.26, -.02), (.22, .11, .14), .0034, P.toon('l_sandalia', SUELA), ['pie'])
    rig.scale = (ESC,) * 3; return rig


def pesas(tex, n='pesa'):
    """Las del capitulo 82: tres placas por lado con «根性» (agallas)."""
    f = f'{tex}/pesa.png'; W, HH = 520, 860; im = Image.new('RGBA', (W, HH), (222, 218, 196, 255)); d = ImageDraw.Draw(im); F = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 150)
    for i in range(3):
        y = 100 + i * 250; d.rounded_rectangle([42, y, W - 42, y + 205], 10, fill=(206, 201, 176, 255), outline=(60, 56, 56, 255), width=7); d.line([112, y, 112, y + 205], fill=(60, 56, 56, 255), width=5)
        for k, c in enumerate('根性'): d.text((205 + 165 * k, y + 102), c, font=F, fill=(24, 20, 24, 255), anchor='mm', stroke_width=7, stroke_fill=(24, 20, 24, 255))
    for x in (45, W - 45): d.ellipse([x - 20, 28, x + 20, 68], fill=(120, 116, 128, 255), outline=(50, 46, 52, 255), width=6)
    im.save(f); r = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(r); m = P.toon('l_pesa', HUESO, img=bpy.data.images.load(f), cast=False, edge=-.3)
    s = lambda p: np.minimum(box(p, (0, 0, -.115), (.0700, .0085, .1150), .003), np.minimum.reduce([box(p, (0, 0, -.0285 - .067 * i - .0265), (.0585, .0155, .0265), .003) for i in range(3)]))
    ob, v = P.mesh_from(n + '_m', s, (-.08, -.025, -.24), (.08, .025, .01), .0024); textura(ob, v, -.070, .070, -.230, 0); ob.data.materials.append(m); P.outline(ob, .0026); ob.parent = r; return r


# ---------- poses ----------
D = lambda **k: {a.replace('_', '.', 1) if a[:3] != 'pul' else a: b for a, b in k.items()}
PIES = D(muslo_L=(.10, -.02, -1), muslo_R=(-.10, -.02, -1), pierna_L=(.06, .04, -1), pierna_R=(-.06, .04, -1))
QUIETO = dict(dirs=D(brazo_L=(.30, .02, -1), brazo_R=(-.30, .02, -1), antebrazo_L=(.12, -.18, -1), antebrazo_R=(-.12, -.18, -1), mano_L=(.03, -.14, -1), mano_R=(-.03, -.14, -1), **PIES), curl=(.45, .45))
# guardia de Lee: una mano extendida con la palma arriba, la otra a la espalda
GUARDIA = dict(dirs=D(brazo_L=(.55, -1, -.28), antebrazo_L=(.12, -1, .22), mano_L=(.05, -.75, .70), brazo_R=(-.45, .62, -.75), antebrazo_R=(.85, .42, -.12), mano_R=(.9, .2, .1), muslo_L=(.34, -.36, -1), pierna_L=(.12, .16, -1), muslo_R=(-.42, .16, -1), pierna_R=(-.18, .20, -1), pie_L=(.25, -1, -.33), pie_R=(-.75, -.75, -.33)), rot={'torso': ((0, 0, 1), -16), 'cabeza': ((0, 0, 1), 10)}, curl=(.04, .8), root=(0, .0, -.045))
PULGAR = dict(dirs=D(brazo_L=(.55, -.85, -.35), antebrazo_L=(.02, -1, .34), mano_L=(.0, -1, .10), brazo_R=(-.90, .20, -.75), antebrazo_R=(.82, -.36, -.40), mano_R=(.5, -.8, -.2), muslo_L=(.20, -.05, -1), muslo_R=(-.20, .02, -1), pierna_L=(.10, .05, -1), pierna_R=(-.10, .05, -1)), rot={'cabeza': ((0, 1, 0), 7), 'mano.L': ((0, 1, 0), 48)}, curl=(1, 1), pul='L')
PATADA = dict(dirs=D(brazo_L=(.75, .35, -.10), antebrazo_L=(.45, -.75, .35), mano_L=(.2, -.8, .5), brazo_R=(-.80, .30, -.55), antebrazo_R=(-.55, -.60, .10), mano_R=(-.3, -.8, .3), muslo_L=(1, -.35, .42), pierna_L=(1, -.25, .50), pie_L=(.55, -.35, 1), muslo_R=(-.06, -.05, -1), pierna_R=(.03, .12, -1), pie_R=(-.7, -.8, -.33)), rot={'torso': ((0, 1, 0), -20), 'pecho': ((0, 1, 0), -12), 'cabeza': ((0, 1, 0), 26)}, curl=(1, 1), root=(-.02, 0, -.005), root_rot=((0, 1, 0), -12))
CUELGA = dict(dirs=D(brazo_L=(.62, -.62, -.42), antebrazo_L=(.02, -.72, .75), mano_L=(.05, -1, -.10), brazo_R=(-.62, -.62, -.42), antebrazo_R=(-.02, -.72, .75), mano_R=(-.05, -1, -.10), **PIES), curl=(.75, .75))


def posa(rig, pul=None, **p):
    P.pose(rig, **p)
    for s in pul or '':                                  # pulgar arriba con el puno cerrado
        for b in ('pul_a.', 'pul_b.'): rig.pose.bones[b + s].matrix_basis = Matrix.Identity(4)
        M = rig.pose.bones['mano.' + s].matrix.to_3x3() @ rig.data.bones['mano.' + s].matrix_local.to_3x3().inverted(); ac = M @ Vector((0, -1, 0)); pb = rig.pose.bones['pul_a.' + s]; bpy.context.view_layer.update(); m = pb.matrix.copy(); y = m.to_3x3().col[1].normalized()
        q = Quaternion().slerp(y.rotation_difference(ac), .85); pb.matrix = Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ Matrix.Translation(-m.translation) @ m
    bpy.context.view_layer.update()


C = (0, 0, .84, 1.82); K = 1.480
TOMAS = {'frente': (C, QUIETO, 'firme'), 'tres': ((36, 3, *C[2:]), QUIETO, 'firme'), 'lado': ((90, 0, *C[2:]), QUIETO, 'firme'), 'atras': ((180, 0, *C[2:]), QUIETO, 'firme'), 'guardia': ((18, -3, .80, 1.90), GUARDIA, 'firme'), 'pulgar': ((6, -5, 1.24, 1.08), PULGAR, 'sonrisa'), 'patada': ((-8, -8, .88, 2.10), PATADA, 'esfuerzo'), 'pesas': ((0, 0, 1.24, 1.02), CUELGA, 'firme'), 'dupla': ((-4, 0, .88, 2.05), QUIETO, 'firme'),
         **{f'c_{e}': ((a, -2, K, .52), QUIETO, e) for e, a in dict(firme=-14, sonrisa=16, esfuerzo=-12, llanto=8, sorpresa=-6, feliz=12).items()}}

if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None)
    bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); rig = build(out); print('modelo', round(time.time() - t, 1), 's', flush=True); sc, cam = H.setup((R, R)); extra = []
    for n in a:
        c, p, e = TOMAS[n]; posa(rig, **p); cara_l(e, out); rig.location = (0, 0, 0)
        for o in extra: o.hide_render = True
        if n == 'dupla': otro = P.build(tex=out); P.pose(otro, **H.IDLE); P.set_face('decidido', out); otro.location = (.40, 0, 0); rig.location = (-.40, 0, 0); extra += list(otro.children)
        if n == 'pesas':
            for s in 'LR': w = pesas(out, 'pesa' + s); b = rig.matrix_world @ rig.pose.bones[f'd1a.{s}'].tail; w.location = b + Vector((0, -.012, -.012)); w.scale = (1.25,) * 3; extra += list(w.children)
        H.shoot(sc, cam, *c); sc.render.resolution_x = int(R * .62) if n in ('frente', 'tres', 'lado', 'atras') else R; sc.render.filepath = f'{os.path.abspath(out)}/{n}.png'; bpy.ops.render.render(write_still=True); print(n, flush=True)
    if blend: posa(rig, **QUIETO); cara_l('firme', out); rig.location = (0, 0, 0); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
