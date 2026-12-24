"""Jonathan (el maestro): mismo estilo y mismos huesos que el protagonista, 1.95 m. Uso: python jonathan.py SALIDA toma..."""
import os, sys, math
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cara, personaje as P
from personaje import smin, ell, cap, box, mesh_from, attr, toon, solid, ARM, F_ACROSS, F_PALM

C = dict(piel=(.86, .56, .335), azul=(.125, .185, .56), pelo=(.020, .024, .150), gris=(.27, .275, .31), cuero=(.27, .108, .055), hombrera=(.47, .235, .175),
         cinto=(.42, .085, .045), oro=(.80, .50, .09), suela=(.07, .035, .03))
DZ = .215; K = 1.18                                      # altura de la cabeza y escala de la mano
UP = (P.EL - P.SH) / np.linalg.norm(P.EL - P.SH)
SH = np.array([.245, .020, 1.570]); EL = SH + UP * .315; WR = EL + ARM * .285
HP, KN, AN = np.array([.108, .010, .985]), np.array([.150, -.012, .540]), np.array([.168, .020, .120])
FT = np.array([.190, -.170, .045]); ESC = (1 / 1.4, 1, 1 / 1.16)
FRONT = np.array([0, -1., 0])
up_t = lambda t, f=0, o=0: SH + (EL - SH) * t + FRONT * f + np.array([.715, 0, .70]) * o      # brazo: t largo, f al frente, o afuera
fo_t = lambda t, f=0, o=0: EL + (WR - EL) * t + FRONT * f + np.array([.70, 0, .70]) * o


def mir(p):
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]); return q


def sdf_torso(p0):
    p = mir(p0)
    d = ell(p, (0, .025, 1.430), (.205, .145, .215))
    d = smin(d, ell(p, (.170, .040, 1.440), (.082, .100, .150)), .05)
    d = smin(d, ell(p, (0, .005, 1.180), (.156, .116, .230)), .06)
    d = smin(d, cap(p, (.135, .030, 1.380), (.095, .010, 1.100), .092, .060), .05)
    d = smin(d, ell(p, (0, .012, 1.030), (.158, .122, .100)), .05)
    d = smin(d, cap(p, (0, .030, 1.655), (.190, .025, 1.600), .062, .055), .05)
    d = smin(d, cap(p, (0, .022, 1.60), (0, .014, 1.76), .066, .055), .045)
    d = smin(d, ell(p, (.092, -.080, 1.472), (.112, .074, .080)), .022)
    for i, w in enumerate((.040, .038, .036)):
        d = smin(d, ell(p, (.037, -.098 + .004 * i, 1.330 - .078 * i), (w, .024, .037)), .012)
    d = smin(d, ell(p, (.105, -.055, 1.170), (.045, .050, .110)), .03)
    d = smin(d, ell(p, SH + [.012, 0, -.012], (.110, .108, .108)), .045)
    arm = cap(p, SH, EL, .096, .064)
    arm = smin(arm, cap(p, up_t(.40, .036), up_t(.74, .032), .078, .062), .018)
    arm = smin(arm, cap(p, up_t(.30, -.040, .010), up_t(.68, -.036, .006), .078, .062), .020)
    arm = smin(arm, cap(p, EL, WR, .063, .044), .02)
    arm = smin(arm, cap(p, fo_t(.08, .012, .014), fo_t(.42, .004, .008), .070, .054), .025)
    d = smin(d, arm, .030)
    return d - .007 * np.clip(shirt(p0) / .004, 0, 1)


def shirt(p):
    """Camiseta sin mangas, rota por abajo. Positivo = dentro."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; th = np.arctan2(p[..., 0], -y)
    hole = np.interp(z, [1.30, 1.40, 1.50, 1.64, 1.75], [.30, .235, .190, .158, .14]) - x
    neck = np.where(y < .02, 1.588 + 6.5 * x**2, 1.628 + .25 * x) - z
    tri = lambda a: np.abs((a % 1) - .5) * 2
    hem = z - (1.150 + .026 * tri(th * 1.9 + .2) + .016 * tri(th * 4.3) + .035 * np.sin(th + .6))
    return np.minimum(np.minimum(hole, neck), hem)


def sdf_pants(p0):
    p = mir(p0)
    d = smin(ell(p, (0, .012, 1.015), (.156, .126, .105)), ell(p, (.075, .055, .965), (.095, .090, .100)), .04)
    leg = cap(p, HP, KN, .106, .086)
    leg = smin(leg, cap(p, HP + [.024, -.030, -.15], KN + [.016, -.022, .15], .112, .082), .03)
    leg = smin(leg, cap(p, HP + [-.012, .040, -.12], KN + [0, .028, .14], .092, .066), .03)
    leg = smin(leg, cap(p, KN, KN - [0, 0, .12], .082, .070), .03)
    leg = np.maximum(leg, .40 - p[..., 2]); leg = leg + P.folds(p, HP, KN, 4, .0032, [(.93, .14, 1), (.12, .10, .6)])
    return np.maximum(smin(d, leg, .04), p[..., 2] - 1.062)


def sdf_boot(p):
    top = .445 + .02 * np.sin(np.arctan2(p[..., 0] - .155, -p[..., 1]) * 2 + .5)
    d = smin(cap(p, KN - [0, 0, .10], AN + [0, 0, .02], .094, .066), cap(p, KN + [0, .03, -.15], KN + [0, .025, -.24], .078, .068), .04)
    d = d + P.folds(p, KN - [0, 0, .1], AN, 5, .0060, [(.78, .22, 1)])
    d = np.maximum(d, p[..., 2] - top)
    cuff = np.maximum(cap(p, KN - [0, 0, .06], KN - [0, 0, .20], .126, .112), np.maximum(p[..., 2] - top - .012, top - .098 + .02 * np.sin(p[..., 0] * 60) - p[..., 2]))
    d = smin(d, cuff, .008)
    foot = smin(cap(p, AN + [0, .012, -.045], AN + [.006, -.06, -.050], .060, .054), cap(p, AN + [.006, -.06, -.055], FT + [0, 0, .004], .050, .040), .03)
    return np.maximum(smin(d, foot, .035), .024 - p[..., 2])


def sdf_bsole(p):
    yaw = math.radians(6); R = np.array([[math.cos(yaw), math.sin(yaw), 0], [-math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
    return np.minimum(box(p, (.186, -.125, .013), (.050, .095, .013), .010, R), box(p, (.170, .035, .016), (.044, .046, .018), .008, R))


def sdf_hand(p):
    return P.sdf_hand((p - WR) / K + P.WR) * K


def sdf_gaunt(p):
    """Guante de cuero vuelto: se abre hacia el codo."""
    t = ((p - EL) @ (WR - EL)) / ((WR - EL) @ (WR - EL)); L = np.linalg.norm(WR - EL)
    w = p - EL - t[..., None] * (WR - EL); r = np.linalg.norm(w, axis=-1); th = np.arctan2(w[..., 1], w[..., 2])
    R = np.interp(t, [.28, .55, .62, .95, 1.06], [.112, .084, .072, .054, .054]) + .004 * np.sin(th * 5)
    lo = .30 + .045 * np.sin(th * 2 + .7)
    return np.maximum(np.maximum((r - R) * .8, (R - .010 - r) * .8), np.maximum((lo - t) * L, (t - 1.05) * L))


def sdf_pad(p):
    c = SH + [.026, 0, .030]; o = ell(p, c, (.134, .134, .108)); n = np.array([.50, 0, .87])
    h = (p - c) @ n; rim = np.maximum(np.abs(h + .010) - .013, np.maximum(o - .008, -(o + .012)))
    return np.minimum(np.maximum(np.maximum(o, -(o + .010)), -.012 - h), rim)


def sdf_head(p0):
    """Cara larga en V: craneo estrecho, pomulo alto, mandibula que baja en diagonal al menton."""
    p = mir(p0)
    d = ell(p, (0, .022, 1.640), (.083, .110, .100))
    d = smin(d, ell(p, (0, -.012, 1.578), (.0715, .086, .078)), .035)
    d = smin(d, ell(p, (0, -.040, 1.512), (.050, .054, .040)), .025)
    d = smin(d, cap(p, (.046, .000, 1.532), (.013, -.076, 1.481), .019, .013), .022)
    d = smin(d, ell(p, (0, -.083, 1.480), (.0165, .018, .0155)), .015)
    d = smin(d, ell(p, (.043, -.052, 1.580), (.022, .031, .017)), .030)
    d = smin(d, ell(p, (.028, -.084, 1.624), (.032, .018, .009)), .018)
    d = smin(d, cap(p, (0, -.092, 1.612), (0, -.1145, 1.556), .0050, .0072), .012)
    d = smin(d, ell(p, (.0075, -.099, 1.549), (.0065, .009, .0060)), .006)
    d = smin(d, ell(p, (0, -.090, 1.508), (.019, .011, .010)), .010)
    d = smin(d, ell(p, (.081, .020, 1.585), (.0085, .021, .032)), .006)
    return smin(d, cap(p, (0, .022, 1.53), (0, .020, 1.40), .054, .056), .022)


def locks():
    """Mechones finos: (raiz, direccion, largo, radio, giro). a: azimut (0 frente, + su izquierda), e: elevacion."""
    rng = np.random.RandomState(23); J = lambda k: rng.uniform(-k, k); out = []

    def add(a, e, L, r, v, turn, base=(.084, .108, .098)):
        a, e = math.radians(a), math.radians(e); n = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        q = np.array([0, .024, 1.638]) + n * base; v = np.array(v, float); v /= np.linalg.norm(v); pts = [q - v * r]
        for i in range(8): pts.append(pts[-1] + v * L / 8); v = v + np.array(turn, float) * .22; v /= np.linalg.norm(v)
        out.append((np.array(pts), r * np.array([.7, .95, 1, .95, .84, .68, .48, .28, .09])))
    sn = lambda a: math.sin(math.radians(a))
    # frente: nace en la linea del pelo, se levanta poco y cae hacia atras y a su izquierda
    for a in range(-68, 69, 11): add(a + J(4), 21 + 6 * math.cos(math.radians(a * 2)) + J(2), .150 + J(.028), .0170, (sn(a) * .55 + .28 + J(.2), -.62, .95), (sn(a) * .28 + .12 + J(.35), .95, -.20 + J(.15)))
    for a in range(-84, 85, 15): add(a + J(6), 40 + J(5), .150 + J(.03), .0190, (sn(a) * .70 + .22 + J(.25), -.12, .85), (sn(a) * .35 + .10 + J(.4), .75, -.25 + J(.3)))
    for a in range(-160, 161, 32): add(a + J(9), 64 + J(6), .135 + J(.03), .0200, (sn(a) * .6 + .20 + J(.3), .55, .70), (sn(a) * .4 + J(.4), .40, -.10 + J(.45)))
    # lados y atras: puntas cortas hacia fuera, que se levantan
    for a in list(range(-170, -84, 17)) + list(range(86, 181, 17)):
        add(a + J(5), 34 + J(5), .120 + J(.015), .0180, (sn(a) * .80, .75, .42), (sn(a) * .5, .1, .30 + J(.3)))
        add(a + J(5), 12 + J(4), .098 + J(.014), .0165, (sn(a) * .70, .75, -.05), (sn(a) * .5, .1, .45 + J(.3)))
        add(a + J(5), -9 + J(4), .088 + J(.012), .0155, (sn(a) * .45, .60, -.60), (sn(a) * .6, .1, .45), (.079, .102, .092))
    # nuca larga: asoma a los lados del cuello
    for a in (-160, -138, -118, 118, 138, 160, 180): add(a, -34 + J(3), .092 + J(.012), .0135, (sn(a) * .25, .16, -1), (sn(a) * .75, .1, .10), (.072, .088, .092))
    # sienes, patillas y mechones sueltos en la frente
    for s in (-1, 1):
        add(s * 70, 22, .062, .0085, (s * .75, -.35, -.35), (s * .4, 0, .75)); add(s * 78, 10, .056, .0085, (s * .55, -.35, -.75), (s * .4, 0, .6))
        add(s * 80, 4, .072, .0088, (s * .02, -.10, -1), (0, -.10, -.1), (.082, .100, .098))
    for a, L, t in ((-62, .080, -.35), (-50, .072, .30), (-36, .066, -.5), (-20, .052, .5), (-6, .058, -.55), (9, .048, .6), (24, .064, .5), (38, .072, -.35), (52, .078, .35), (64, .084, .5)): add(a, 26, L, .0088, (t * .45, -.70, -.35), (t * .7, .16, -.42), (.088, .114, .100))
    return out


LOCKS = locks()


def sdf_hair(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    line = 1.664 - .005 * np.cos(p[..., 0] * 95) - np.clip(y + .060, 0, .13) * 1.35 + .30 * np.clip(x - .045, 0, .03)
    d = np.maximum(ell(p, (0, .026, 1.642), (.0885, .1155, .1055)), line - z)
    plano = p.ndim == 3
    for pts, rr in LOCKS:
        if plano and not (pts[:, 0].min() - .035 < p[0, 0, 0] < pts[:, 0].max() + .035): continue
        s = np.full(p.shape[:-1], 1e9)
        for i in range(8): s = np.minimum(s, cap(p, pts[i], pts[i + 1], rr[i], rr[i + 1]))
        d = smin(d, s, .0010)
    return d


# ---------- cara ----------
EXPR = {'serio': dict(up=.0056, lo=.0036, tilt=.0050, brow=0, mouth='firme'), 'sonrie': dict(up=.0056, lo=.0030, tilt=.0014, brow=.0028, mouth='sonrisa'),
        'grito': dict(up=.0074, lo=.0044, tilt=.0068, brow=-.001, mouth='grito'), 'calma': dict(up=0, lo=0, tilt=.0014, brow=.0016, mouth='firme', shut=True)}


def face(expr='serio', out=None):
    """Sombras y luces dibujadas en la cara, como en la lamina del anime."""
    e = EXPR[expr]; W, H, Q, INK = cara.W, cara.H, cara.P, cara.INK; curve, stroke, poly = cara.curve, cara.stroke, cara.poly
    im = Image.new('RGBA', (W, H), (190, 134, 92, 0)); dr = ImageDraw.Draw(im); SK = (150, 90, 58, 255); SO = (212, 160, 118, 255); LU = (252, 226, 194, 255); ez, ex, hw = 1.5985, .0335, .0185
    pl = lambda pts, c: poly(dr, pts, c)
    sv = lambda pts, c: poly(dr, curve(list(pts) + [pts[0]]), c)                    # mancha de bordes suaves
    for s in (-1, 1):
        g = lambda *q: [(s * a, b) for a, b in q]
        sv(g((.082, 1.566), (.070, 1.548), (.056, 1.526), (.046, 1.506), (.054, 1.506), (.070, 1.522), (.084, 1.546)), SO)                 # hueco de la mejilla
        sv(g((.0085, 1.612), (.030, 1.616), (.052, 1.612), (.054, 1.603), (.034, 1.598), (.013, 1.594), (.0075, 1.588)), SO)                               # cuenca del ojo
        sv(g((.054, 1.5885), (.062, 1.584), (.052, 1.574), (.038, 1.571), (.030, 1.5755), (.042, 1.580)), LU)                                 # luz del pomulo
    sv([(.0036, 1.604), (.0082, 1.594), (.0070, 1.574), (.0108, 1.553), (.0060, 1.5455), (.0046, 1.562)], SO)                                # sombra de la nariz
    sv([(-.0018, 1.602), (.0012, 1.602), (.0018, 1.570), (.0002, 1.558), (-.0020, 1.570)], LU)
    sv([(-.0042, 1.5405), (.0042, 1.5405), (.0026, 1.5290), (-.0026, 1.5290)], SO)
    for s in (-1, 1):
        f = lambda x, z: (s * (ex + x), ez + z)
        if e.get('shut'):
            stroke(dr, [f(-hw, .0008), f(-.004, -.0034), f(.009, -.0030), f(hw + .003, .0020)], .0046); stroke(dr, [f(-.010, .0052), f(.004, .0046), f(.015, .0062)], .0014, SK)
        else:
            up, lo = e['up'], e['lo']
            tp = [f(-hw, -.0030), f(-.010, up * .62), f(.002, up), f(.012, up * .98), f(hw, .0032)]; top = curve(tp)
            bot = curve([f(hw, .0032), f(.012, -lo * .55), f(.001, -lo), f(-.010, -lo * .95), f(-hw, -.0030)])
            mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([Q(*q) for q in np.vstack([top, bot])], fill=255)
            ir = Image.new('RGBA', (W, H), (247, 246, 244, 255)); d3 = ImageDraw.Draw(ir); r = .0072; cx, cz = f(-.0005, .0012)               # iris cortado por el parpado
            for rr, col in ((r, (18, 40, 54)), (r * .82, (62, 132, 146)), (r * .40, (10, 18, 28))): d3.ellipse([Q(cx - rr, cz + rr), Q(cx + rr, cz - rr)], fill=col + (255,))
            d3.ellipse([Q(cx - r * .55, cz + r * .45), Q(cx - r * .10, cz)], fill=(255, 255, 255, 255))
            poly(d3, np.vstack([top + [0, .004], (top - [0, .0016])[::-1]]), (146, 142, 156, 255)); im.paste(ir, (0, 0), mk); dr = ImageDraw.Draw(im)
            stroke(dr, tp[:-1] + [f(hw + .001, .0036), f(hw + .0055, .0020)], .0046, taper=(.45, .15))
            stroke(dr, [f(hw + .001, .0026), f(.011, -lo * .62), f(.001, -lo), f(-.008, -lo)], .0020, taper=(.5, .1))
            stroke(dr, [f(-.012, up + .0026), f(.003, up + .0042), f(.016, up + .0030)], .0013, SK); stroke(dr, [f(-.013, -lo - .0050), f(-.002, -lo - .0062), f(.008, -lo - .0050)], .0012, SK)
        # ceja gruesa, pegada al ojo, con quiebre alto y cola afilada
        bz, t = .0128 + e['brow'], e['tilt']
        hi = curve([f(-.0235, bz + .0010 - t), f(-.012, bz + .0050 - t * .5), f(.006, bz + .0098), f(.0165, bz + .0106), f(.0310, bz - .0010)])
        lw = curve([f(.0310, bz - .0010), f(.0170, bz + .0050), f(.004, bz + .0010), f(-.012, bz - .0042 - t * .5), f(-.0220, bz - .0062 - t)])
        pl(np.vstack([hi, lw]), (17, 15, 40, 255))
        for k in (.0, .006): stroke(dr, [f(-.0225 + k, bz - .002 - t * .9 + k * .3), f(-.0245 + k, bz + .0045 - t * .9 + k * .4)], .0022, (17, 15, 40, 255))
        stroke(dr, [(s * .0082, 1.5444), (s * .0040, 1.5452)], .0024)
    stroke(dr, [(.0062, 1.602), (.0072, 1.586), (.0060, 1.570)], .0018, SK); stroke(dr, [(-.0040, 1.617), (-.0048, 1.609)], .0015, SK); stroke(dr, [(.0040, 1.617), (.0048, 1.609)], .0015, SK)
    b, m = 1.5090, e['mouth']; LIP = (214, 146, 112, 255); LUP = (178, 108, 82, 255)
    if m == 'grito':
        sh = [(-.0190, b + .0060), (0, b + .0085), (.0190, b + .0060), (.0150, b - .0120), (0, b - .0165), (-.0150, b - .0120), (-.0190, b + .0060)]; c = curve(sh)
        lay = Image.new('RGBA', (W, H), (92, 24, 30, 255)); dl = ImageDraw.Draw(lay); dl.ellipse([Q(-.011, b - .008), Q(.011, b - .026)], fill=(200, 92, 88, 255))
        poly(dl, [(-.03, b + .02), (.03, b + .02), (.019, b + .0018), (0, b + .0012), (-.019, b + .0018)], (250, 248, 242, 255)); mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([Q(*q) for q in c], fill=255)
        im.paste(lay, (0, 0), mk); dr = ImageDraw.Draw(im); stroke(dr, sh, .0024, taper=(1, 1)); cz = -.0070
    else:
        k = .0042 if m == 'sonrisa' else -.0008; cz = 0
        pl(curve([(-.0165, b + k * .6), (-.0050, b + .0052), (0, b + .0038), (.0050, b + .0052), (.0165, b + k * .6), (0, b - .0004), (-.0165, b + k * .6)]), LUP)
        pl(curve([(-.0145, b - .0008), (-.0060, b - .0082), (.0060, b - .0082), (.0145, b - .0008), (0, b - .0012), (-.0145, b - .0008)]), LIP)
        pl(curve([(-.0060, b - .0030), (0, b - .0040), (.0060, b - .0030), (0, b - .0058), (-.0060, b - .0030)]), LU)
        stroke(dr, [(-.0205, b + k), (-.0090, b + .0004), (0, b - .0008), (.0090, b + .0004), (.0205, b + k)], .0024)
        if m == 'sonrisa': stroke(dr, [(.0222, b + k + .0034), (.0236, b + k), (.0224, b + k - .003)], .0014)
    pl(curve([(-.0100, b - .0105 + cz), (0, b - .0118 + cz), (.0100, b - .0105 + cz), (0, b - .0165 + cz), (-.0100, b - .0105 + cz)]), SO)
    im = im.resize((W // 2, H // 2), Image.LANCZOS)
    if out: im.save(out)
    return im


def bones():
    h = lambda q: tuple((np.array(q) - P.WR) * K + WR); z = lambda q: (q[0], q[1], q[2] + DZ)
    B = [('cadera', None, (0, .01, 1.02)), ('torso', 'cadera', (0, .01, 1.15)), ('pecho', 'torso', (0, .015, 1.34)), ('cuello', 'pecho', (0, .02, 1.615)), ('cabeza', 'cuello', z((0, .012, 1.49)))]
    end = [b[2] for b in B[1:]] + [z((0, .012, 1.74))]; B = [(a, b, c, e) for (a, b, c), e in zip(B, end)]
    for b in P.bones():
        n = b[0].split('.')[0]
        if '.' not in b[0]: continue
        s = 1 if b[0].endswith('L') else -1; mm = lambda q: (s * q[0], q[1], q[2])
        own = {'hombro': ((.05, .02, 1.58), SH), 'brazo': (SH, EL), 'antebrazo': (EL, WR), 'muslo': (HP, KN), 'pierna': (KN, AN), 'pie': (AN, FT)}
        a, e = own.get(n) or (h(mm(b[2])), h(mm(b[3])))
        B.append((b[0], b[1], mm(a), mm(e)))
    return B


FR = lambda f, pts, w: ('f', [tuple(np.array(f(t, 0, o))[[0, 2]]) for t, o in pts], w)
BK = lambda f, pts, w: ('b', [tuple(np.array(f(t, 0, o))[[0, 2]]) for t, o in pts], w)
MUSC = [FR(up_t, [(.30, .055), (.42, .030), (.60, .022), (.78, .028)], 0.0095), FR(up_t, [(.36, -.045), (.52, -.040), (.70, -.036)], 0.0068), FR(up_t, [(.88, -.02), (.93, .002), (.92, .022)], 0.0065),
        FR(fo_t, [(.05, .010), (.16, .012), (.27, .006)], 0.0076), BK(up_t, [(.34, .045), (.48, .015), (.66, .010), (.82, .020)], 0.0091), BK(up_t, [(.40, -.03), (.58, -.022), (.72, -.016)], 0.0068),
        ('f', [(.030, 1.700), (.020, 1.668), (.012, 1.640)], 0.0065),
        ('f', [(.118, 1.160), (.100, 1.115), (.070, 1.075)], 0.0084), ('f', [(.010, 1.140), (.034, 1.132), (.062, 1.138)], 0.0068)]
TELA = [('f', [(.004, 1.438), (.045, 1.398), (.105, 1.390), (.172, 1.425)], .0150), ('f', [(0, 1.530), (0, 1.480), (0, 1.428)], .0100), ('f', [(.012, 1.360), (.070, 1.335), (.130, 1.350)], .0060), ('f', [(.010, 1.250), (.060, 1.262), (.120, 1.300)], .0066), ('f', [(.060, 1.180), (.100, 1.215), (.140, 1.262)], .0060), ('f', [(0, 1.390), (0, 1.310), (0, 1.200)], .0040),
        ('f', [(.012, 1.292), (.040, 1.286), (.068, 1.295)], .0040), ('f', [(.012, 1.214), (.040, 1.208), (.066, 1.216)], .0040), ('f', [(.082, 1.360), (.088, 1.290), (.080, 1.210)], .0036),
        ('f', [(.170, 1.350), (.140, 1.330), (.120, 1.300)], .0036), ('f', [(.168, 1.310), (.140, 1.290), (.122, 1.260)], .0034), ('f', [(.150, 1.500), (.120, 1.520), (.080, 1.525)], .0030),
        ('b', [(0, 1.560), (0, 1.380), (0, 1.190)], .0050), ('b', [(.040, 1.520), (.105, 1.470), (.120, 1.400), (.070, 1.350)], .0048), ('b', [(.150, 1.330), (.110, 1.280), (.060, 1.250)], .0040)]
PANT = [('f', [(.010, .925), (.060, .955), (.120, .975)], .0100), ('f', [(.020, .890), (.070, .905), (.115, .900)], .0080), ('f', [(.200, .960), (.170, .900), (.165, .820)], .0085), ('f', [(.090, .860), (.105, .770), (.118, .680)], .0040),
        ('f', [(.095, .600), (.130, .582), (.175, .598)], .0085), ('f', [(.215, .565), (.180, .545), (.145, .550)], .0040), ('f', [(.105, .530), (.135, .512), (.165, .516)], .0036),
        ('b', [(.012, .930), (.060, .888), (.130, .888), (.180, .915)], .0054), ('b', [(.100, .570), (.150, .555), (.200, .568)], .0044), ('b', [(.120, .840), (.135, .740), (.140, .650)], .0036)]


def build(expr='serio', tex=None):
    tex = tex or os.path.join(HERE, 'out'); os.makedirs(tex, exist_ok=True); BN = bones()
    arm = bpy.data.armatures.new('rig_j'); rig = bpy.data.objects.new('rig_j', arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in BN:
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True

    def add(ob, mat, th=.0034):
        ob.data.materials.append(mat); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig
        if th: P.outline(ob, th)
        return ob

    def rigid(ob, **w):
        for b, k in w.items(): ob.vertex_groups.new(name=b.replace('_L', '.L').replace('_R', '.R')).add(range(len(ob.data.vertices)), k, 'REPLACE')
    W8 = lambda ob, v, names, s=7.: P.set_weights(ob, v, names, s, BN, ESC)
    # torso y brazos: piel con la camiseta encima
    ob, v = mesh_from('j_torso', sdf_torso, (-.75, -.20, .96), (.75, .22, 1.78), .0070); s = shirt(v)
    attr(ob, 'borde', s + .0030); attr(ob, 'camisa', s)
    a = np.arctan2(v[:, 0] - .088, v[:, 2] - 1.628); rr = np.hypot(v[:, 0] - .088, v[:, 2] - 1.628); star = .0215 * (.62 + .38 * np.abs((a * 5 / (2 * np.pi)) % 1 - .5) * 2) - rr
    attr(ob, 'estrella', np.where(v[:, 1] > .03, star, -1))
    nm = ['cadera', 'torso', 'pecho'] + [f'{b}.{q}' for b in ('hombro', 'brazo', 'antebrazo') for q in 'LR']; W = W8(ob, v, nm)
    add(ob, toon('j_piel', C['piel'], [('estrella', (.42, .13, .24)), ('borde', (.012, .012, .03)), ('camisa', C['azul'])], edge=.10))
    P.creases(ob, v, W, nm, add, MUSC, solid('j_trazo_piel', (.17, .055, .045))); P.creases(ob, v, W, nm, add, TELA, solid('j_trazo_tela', (.010, .014, .075)))
    ob, v = mesh_from('j_pantalon', sdf_pants, (-.31, -.20, .33), (.31, .24, 1.09), .0070); nm = ['cadera'] + [f'{b}.{q}' for b in ('muslo', 'pierna') for q in 'LR']; W = W8(ob, v, nm)
    add(ob, toon('j_pant', C['gris'])); P.creases(ob, v, W, nm, add, PANT, solid('j_trazo_pant', (.050, .050, .075)))
    f = lambda p: np.maximum(np.maximum(ell(p, (0, .012, 1.035), (.181, .146, .30)), -ell(p, (0, .012, 1.035), (.150, .115, .30))), np.abs(p[..., 2] - 1.050 + p[..., 1] * .06) - .021)
    ob, v = mesh_from('j_cinto', f, (-.20, -.17, 1.00), (.20, .19, 1.10), .0045); rigid(ob, cadera=1); add(ob, toon('j_cinto', C['cinto']))
    f = lambda p: np.minimum(np.maximum(np.max([(p[..., 0] * math.sin(q) + (p[..., 2] - 1.055) * math.cos(q)) - .031 for q in np.arange(5) * 2 * math.pi / 5 + math.pi / 5], 0), np.abs(p[..., 1] + .139) - .007), np.minimum(ell(mir(p), (.014, -.149, 1.057), (.010, .006, .014)), box(p, (0, -.147, 1.057), (.004, .006, .030), .003)))
    ob, v = mesh_from('j_hebilla', f, (-.05, -.16, 1.01), (.05, -.11, 1.10), .0022); rigid(ob, cadera=1); add(ob, toon('j_oro', C['oro']), .0022)
    # cabeza (se modela en el sitio de la del protagonista y se sube)
    up = np.array([0, 0, DZ])
    def head(name, f, lo, hi, h, mat, th):
        ob, v = mesh_from(name, f, lo, hi, h); return ob, v
    ob, v = mesh_from('j_cabeza', sdf_head, (-.13, -.17, 1.38), (.13, .16, 1.76), .0036)
    uv = ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT'); q = np.zeros_like(v); q[:, 0] = (v[:, 0] - cara.X0) / (cara.X1 - cara.X0); q[:, 1] = (v[:, 2] - cara.Z0) / (cara.Z1 - cara.Z0); uv.data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1])
    attr(ob, 'luz', np.minimum(np.minimum(-v[:, 1] - .030, v[:, 2] - 1.468 - .55 * np.clip(np.abs(v[:, 0]) - .012, 0, None)), .078 - np.abs(v[:, 0])))
    path = os.path.join(tex, f'jon_{expr}.png')
    if not os.path.exists(path): face(expr, path)
    rigid(ob, cabeza=1); add(ob, toon('j_cara', C['piel'], img=bpy.data.images.load(path), edge=.10, cast=False, luz='luz'), .0022); ob.data.transform(__import__('mathutils').Matrix.Translation(up))
    ob, v = mesh_from('j_pelo', sdf_hair, (-.25, -.24, 1.42), (.25, .32, 1.94), .0032); rigid(ob, cabeza=1); add(ob, toon('j_pelo', C['pelo'], hair=True, cast=False, gloss=(.085, .100, .42), brillo=.90), .0017); ob.data.transform(__import__('mathutils').Matrix.Translation(up))

    def both(name, f, lo, hi, h, mat, bn, th=.0030, layer=None):
        for s_, q in ((1, 'L'), (-1, 'R')):
            l, u = (lo, hi) if s_ > 0 else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]))
            ob, v = mesh_from(f'{name}.{q}', lambda p: f(p * [s_, 1, 1]), l, u, h)
            if layer: attr(ob, layer[0], layer[1](v * [s_, 1, 1]))
            if isinstance(bn, dict): rigid(ob, **{f'{k}_{q}': w for k, w in bn.items()})
            else: P.set_weights(ob, v, [f'{b}.{q}' for b in bn], 7., BN)
            add(ob, mat, th)
    fb = ['antebrazo', 'mano', 'pul_a', 'pul_b'] + [f'd{i}{k}' for i in range(4) for k in 'ab']
    lo, hi = WR - [.10, .15, .22], WR + [.21, .09, .10]
    glove = lambda v: .098 * K - ((v - WR) @ ARM)                                       # mitones: dedos al aire
    both('j_mano', sdf_hand, lo, hi, .0030, toon('j_mano', C['piel'], [('guante', C['cuero'])]), fb, .0026, ('guante', glove))
    def studs(p):
        d = np.full(p.shape[:-1], 1e9)
        for b, _, _ in P.FING: d = np.minimum(d, ell(p, (P.hpt(.066, b * .97, -.0135) - P.WR) * K + WR, (.0085,) * 3))
        return d
    both('j_tachas', studs, WR + [0, -.06, -.10], WR + [.12, .06, .02], .0022, bpy.data.materials['j_oro'], {'mano': 1}, .0016)
    both('j_guante', sdf_gaunt, EL - [.06, .13, .30], WR + [.10, .13, .12], .0045, toon('j_cuero', C['cuero']), {'antebrazo': 1})
    both('j_hombrera', sdf_pad, (.10, -.15, 1.46), (.42, .17, 1.74), .0050, toon('j_hombrera', C['hombrera']), {'hombro': .55, 'brazo': .45})
    both('j_bota', sdf_boot, (.02, -.24, .015), (.31, .16, .49), .0055, bpy.data.materials['j_cuero'], ['pierna', 'pie'])
    both('j_suela', sdf_bsole, (.10, -.24, -.01), (.26, .10, .05), .0040, toon('j_suela', C['suela']), ['pie'])
    return rig


def set_face(e, tex=None):
    P.set_face(e, tex, 'j_cara', 'jon', face)


LEGS = {'muslo.L': (.17, -.03, -1), 'pierna.L': (.10, .06, -1), 'muslo.R': (-.20, .02, -1), 'pierna.R': (-.10, .05, -1), 'pie.L': (.35, -1, -.35), 'pie.R': (-.45, -1, -.35)}
JARRAS = dict(dirs={'brazo.L': (.62, .22, -.80), 'antebrazo.L': (-.66, -.42, -.62), 'mano.L': (-.75, -.62, -.25), 'brazo.R': (-.62, .22, -.80), 'antebrazo.R': (.66, -.42, -.62), 'mano.R': (.75, -.62, -.25), **LEGS}, curl=(.55, .55))
FIRME = dict(dirs={'brazo.L': (.42, .02, -1), 'brazo.R': (-.42, .02, -1), 'antebrazo.L': (.22, -.25, -1), 'antebrazo.R': (-.22, -.25, -1), 'mano.L': (.05, -.2, -1), 'mano.R': (-.05, -.2, -1)}, curl=(.45, .45))
PUNO = dict(dirs={'brazo.L': (.35, -1, -.02), 'antebrazo.L': (-.10, -1, .06), 'mano.L': (-.1, -1, .05), 'brazo.R': (-.60, .60, -.70), 'antebrazo.R': (.12, -.75, .30), 'mano.R': (.1, -.8, .2),
                  'muslo.L': (.20, -.62, -.85), 'pierna.L': (.05, .12, -1), 'muslo.R': (-.30, .45, -1), 'pierna.R': (-.1, .45, -1), 'pie.L': (.1, -1, -.35), 'pie.R': (-.5, -.8, -.45)}, rot={'pecho': ((0, 0, 1), -18), 'cabeza': ((0, 0, 1), 6)}, curl=(1, 1), root=(0, 0, -.075))
SHOTS = {'j_frente': ((0, 0, 1.02, 2.25), JARRAS, 'serio'), 'j_tres': ((38, 4, 1.02, 2.25), FIRME, 'serio'), 'j_lado': ((90, 0, 1.02, 2.25), FIRME, 'serio'), 'j_atras': ((180, 0, 1.02, 2.25), FIRME, 'serio'),
         'j_puno': ((52, -4, 1.0, 2.25), PUNO, 'grito'), 'j_mano': ((40, 0, 1.52, .55, .10), PUNO, 'grito'),
         **{f'jc_{e}': ((a, -4, 1.815, .56), JARRAS, e) for e, a in dict(serio=-18, sonrie=16, grito=-22, calma=14).items()}}


if __name__ == '__main__':
    import hoja
    out = sys.argv[1]; H = 700; a = sys.argv[2:]; blend = None
    if '--res' in a: i = a.index('--res'); H = int(a[i + 1]); del a[i:i + 2]
    if '--blend' in a: i = a.index('--blend'); blend = a[i + 1]; del a[i:i + 2]
    os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
    two = 'dupla' in a; rig = build(tex=out); sc, cam = hoja.setup((H, H))
    for n in a:
        if n == 'dupla': continue
        c, p, e = SHOTS[n]; P.pose(rig, **p); set_face(e, out); hoja.shoot(sc, cam, *c)
        sc.render.resolution_x = H if n.startswith('jc_') or n in ('j_puno', 'j_mano') else int(H * .62); sc.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)
    P.pose(rig, **JARRAS); set_face('serio', out)
    if blend: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    if two:                                              # los dos juntos, a escala real
        P.pose(rig, **JARRAS, ); rig.location.x = .52; r2 = P.build('susto', tex=out); P.pose(r2, **{**hoja.IDLE, 'rot': {'cabeza': [((0, 0, 1), 28), ((1, 0, 0), -10)]}}); r2.location.x = -.50; r2.location.y = -.05
        hoja.shoot(sc, cam, 0, 1, 1.0, 2.2); sc.render.resolution_x = H; sc.render.filepath = f'{out}/dupla.png'; bpy.ops.render.render(write_still=True)
