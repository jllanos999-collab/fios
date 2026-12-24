"""Jonathan (el maestro): mismo estilo y mismos huesos que el protagonista, 1.95 m. Uso: python jonathan.py SALIDA toma..."""
import os, sys, math
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cara, personaje as P
from personaje import smin, ell, cap, box, mesh_from, attr, toon, solid, ARM, F_ACROSS, F_PALM

C = dict(piel=(.80, .47, .30), azul=(.060, .095, .39), pelo=(.022, .034, .165), gris=(.27, .275, .31), cuero=(.235, .098, .058), hombrera=(.33, .165, .115),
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
    d = smin(d, cap(p, (0, .022, 1.60), (0, .012, 1.76), .080, .068), .035)
    d = smin(d, ell(p, (.092, -.080, 1.472), (.112, .074, .080)), .022)
    for i, w in enumerate((.040, .038, .036)):
        d = smin(d, ell(p, (.037, -.098 + .004 * i, 1.330 - .078 * i), (w, .024, .037)), .012)
    d = smin(d, ell(p, (.105, -.055, 1.170), (.045, .050, .110)), .03)
    d = smin(d, ell(p, SH + [.012, 0, -.012], (.110, .108, .108)), .045)
    arm = cap(p, SH, EL, .090, .062)
    arm = smin(arm, cap(p, up_t(.40, .036), up_t(.74, .032), .068, .056), .018)
    arm = smin(arm, cap(p, up_t(.30, -.040, .010), up_t(.68, -.036, .006), .070, .056), .020)
    arm = smin(arm, cap(p, EL, WR, .063, .044), .02)
    arm = smin(arm, cap(p, fo_t(.08, .012, .014), fo_t(.42, .004, .008), .070, .054), .025)
    d = smin(d, arm, .030)
    return d - .007 * np.clip(shirt(p0) / .004, 0, 1)


def shirt(p):
    """Camiseta sin mangas, rota por abajo. Positivo = dentro."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; th = np.arctan2(p[..., 0], -y)
    hole = np.interp(z, [1.30, 1.40, 1.50, 1.64, 1.75], [.30, .235, .190, .158, .14]) - x
    neck = np.where(y < .02, 1.608 + 1.6 * x**1.5, 1.625 + .25 * x) - z
    tri = lambda a: np.abs((a % 1) - .5) * 2
    hem = z - (1.150 + .026 * tri(th * 1.9 + .2) + .016 * tri(th * 4.3) + .035 * np.sin(th + .6))
    return np.minimum(np.minimum(hole, neck), hem)


def sdf_pants(p0):
    p = mir(p0)
    d = smin(ell(p, (0, .012, 1.015), (.160, .128, .105)), ell(p, (.075, .055, .965), (.095, .090, .100)), .04)
    leg = cap(p, HP, KN, .120, .086)
    leg = smin(leg, cap(p, HP + [.018, -.030, -.10], KN + [.014, -.022, .13], .108, .080), .03)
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
    p = mir(p0)
    d = ell(p, (0, .020, 1.630), (.094, .114, .103))
    d = smin(d, ell(p, (0, -.018, 1.560), (.079, .087, .088)), .04)
    d = smin(d, box(p, (0, -.030, 1.520), (.066, .062, .036), .030), .030)              # mandibula cuadrada
    d = smin(d, ell(p, (.050, -.052, 1.572), (.028, .036, .018)), .022)                 # pomulo
    d = smin(d, ell(p, (0, -.088, 1.483), (.027, .024, .022)), .022)
    d = smin(d, ell(p, (.034, -.088, 1.618), (.036, .020, .010)), .016)                 # arco de la ceja
    d = smin(d, cap(p, (0, -.100, 1.610), (0, -.121, 1.562), .0085, .0115), .014)
    d = smin(d, ell(p, (.0115, -.104, 1.555), (.0085, .011, .0085)), .008)
    d = smin(d, ell(p, (0, -.099, 1.516), (.026, .014, .012)), .014)
    d = smin(d, ell(p, (.094, .020, 1.580), (.012, .024, .034)), .008)                  # oreja
    return smin(d, cap(p, (0, .02, 1.53), (0, .02, 1.40), .064, .070), .03)


def sdf_hair(p):
    """Melena corta revuelta: mechones largos en S que nacen de la frente y van hacia arriba y atras."""
    rng = np.random.RandomState(5); y = p[..., 1]
    d = np.maximum(ell(p, (0, .028, 1.640), (.107, .126, .112)), 1.655 - p[..., 2] - np.clip(y + .045, 0, .12) * 1.6)

    def lock(a, e, L, r, v, turn, base=.096):
        """a: azimut (0 = frente), e: elevacion, v: direccion inicial, turn: hacia donde se curva."""
        nonlocal d
        a, e = math.radians(a), math.radians(e); n = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        q = np.array([0, .028, 1.632]) + n * base * [1, 1.12, 1]; v = n * .35 + np.array(v, float); v /= np.linalg.norm(v); pts = [q - v * r * .5]
        for i in range(6): pts.append(pts[-1] + v * L / 6); v = v + np.array(turn, float) * .30; v /= np.linalg.norm(v)
        rr = r * np.array([.90, 1, .95, .80, .58, .32, .04]); s = np.full(p.shape[:-1], 1e9)
        for i in range(6): s = np.minimum(s, cap(p, pts[i], pts[i + 1], rr[i], rr[i + 1]))
        d = smin(d, s, .0015)
    J = lambda k: rng.uniform(-k, k)
    for a in (-62, -38, -14, 12, 36, 60): lock(a + J(5), 38 + J(5), .135 + J(.018), .027, (math.sin(math.radians(a)) * .55 + J(.2), -.30, 1), (J(.35), .85, -.18))
    for a in (-80, -50, -20, 15, 45, 78): lock(a + J(6), 62 + J(6), .135 + J(.02), .029, (math.sin(math.radians(a)) * .55 + J(.2), .25, 1), (J(.4), .70, -.30))
    for a in (-155, -115, 115, 155, 180): lock(a, 55 + J(6), .125 + J(.015), .029, (math.sin(math.radians(a)) * .6, .7, .65), (J(.4), .35, -.35))
    for a in (-160, -130, -100, 100, 130, 160, 180): lock(a, 20 + J(6), .105 + J(.015), .027, (math.sin(math.radians(a)) * .5, .85, .05), (J(.3), .1, -.30 + J(.5)))
    for a in (-160, -130, -104, 104, 130, 160, 180): lock(a, -10 + J(4), .092 + J(.012), .023, (math.sin(math.radians(a)) * .25, .45, -.75), (0, .45, .25), .094)
    for a, L, t in ((-56, .090, -.5), (-36, .104, -.5), (-17, .112, .45), (2, .094, .7), (20, .108, .5), (40, .098, .4), (58, .088, .5)): lock(a, 36, L, .0175, (t * .4, -.62, -.62), (t * .8, .16, -.55), .102)
    for a in (-86, 86): lock(a, 14, .085, .0135, (0, -.12, -1), (0, .1, 0), .093)
    return d


# ---------- cara ----------
EXPR = {'serio': dict(up=.0074, lo=.0040, tilt=.0048, brow=0, mouth='firme'), 'sonrie': dict(up=.0070, lo=.0036, tilt=.0010, brow=.003, mouth='sonrisa'),
        'grito': dict(up=.0098, lo=.0050, tilt=.0070, brow=-.002, mouth='grito'), 'calma': dict(up=0, lo=0, tilt=.0015, brow=.001, mouth='firme', shut=True)}


def face(expr='serio', out=None):
    e = EXPR[expr]; W, H, Q, INK = cara.W, cara.H, cara.P, cara.INK; curve, stroke, poly = cara.curve, cara.stroke, cara.poly
    im = Image.new('RGBA', (W, H), (150, 88, 66, 0)); dr = ImageDraw.Draw(im); SK = (166, 98, 74, 255); ez, ex, hw = 1.594, .0370, .0215
    for s in (-1, 1):
        f = lambda x, z: (s * (ex + x), ez + z)
        # cuenca sombreada
        poly(dr, curve([f(-.021, .010), f(0, .013), f(.022, .009), f(.012, .004), f(-.012, .003), f(-.021, .010)]), (186, 118, 88, 255))
        if e.get('shut'):
            stroke(dr, [f(-hw, 0), f(-.004, -.0042), f(.009, -.0040), f(hw + .004, .001)], .0052)
        else:
            up, lo = e['up'], e['lo']
            tp = [f(-hw, -.0035), f(-.011, up * .75), f(.002, up), f(.013, up * .85), f(hw, .0018)]; top = curve(tp)
            bot = curve([f(hw, .0018), f(.011, -lo * .8), f(-.002, -lo), f(-.012, -lo), f(-hw, -.0035)])
            mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([Q(*q) for q in np.vstack([top, bot])], fill=255)
            ir = Image.new('RGBA', (W, H), (250, 248, 246, 255)); d3 = ImageDraw.Draw(ir); r = .0084; cx, cz = f(-.001, .0010)
            for rr, col in ((r, (14, 22, 58)), (r * .80, (46, 98, 196)), (r * .42, (8, 10, 28))): d3.ellipse([Q(cx - rr, cz + rr), Q(cx + rr, cz - rr)], fill=col + (255,))
            d3.ellipse([Q(cx - r * .6, cz + r * .7), Q(cx - r * .1, cz + r * .2)], fill=(255, 255, 255, 255))
            poly(d3, np.vstack([top + [0, .004], (top - [0, .0020])[::-1]]), (150, 150, 184, 255))
            im.paste(ir, (0, 0), mk); dr = ImageDraw.Draw(im)
            stroke(dr, tp[:-1] + [f(hw + .005, .0035)], .0056, taper=(.35, .3)); stroke(dr, [f(hw, .001), f(.008, -lo * .95), f(-.006, -lo)], .0022)
            stroke(dr, [f(-.014, -lo - .0055), f(0, -lo - .0070), f(.012, -lo - .0045)], .0015, SK)
        bz, t = .0165 + e['brow'], e['tilt']
        c = curve([f(-.0225, bz - .0035 - t), f(-.005, bz + .0008 - t * .3), f(.013, bz + .0050 + t * .4), f(.0300, bz - .0010 + t * .4)]); n = np.linspace(0, 1, len(c))
        th = .0070 * (1 - n**2.4 * .92) * np.minimum(1, .6 + n * 4); poly(dr, np.vstack([c + np.c_[0 * th, th], (c - np.c_[0 * th, th])[::-1]]), (15, 18, 48, 255))
        stroke(dr, [(s * .0150, 1.560), (s * .0178, 1.5545), (s * .0140, 1.5495)], .0020); stroke(dr, [(s * .0100, 1.5488), (s * .0050, 1.5500)], .0026)
        stroke(dr, [(s * .056, 1.560), (s * .046, 1.540), (s * .043, 1.522)], .0026, SK)                                                      # pomulo
    stroke(dr, [(.0060, 1.604), (.0085, 1.588), (.0080, 1.572)], .0028, SK); stroke(dr, [(-.0045, 1.609), (-.0055, 1.603)], .0018, SK); stroke(dr, [(.0045, 1.609), (.0055, 1.603)], .0018, SK)
    b, m = 1.5160, e['mouth']; LIP = (198, 124, 98, 255)
    if m == 'grito':
        sh = [(-.024, b + .006), (0, b + .0085), (.024, b + .006), (.019, b - .016), (0, b - .0215), (-.019, b - .016), (-.024, b + .006)]; c = curve(sh)
        lay = Image.new('RGBA', (W, H), (84, 20, 28, 255)); dl = ImageDraw.Draw(lay); dl.ellipse([Q(-.014, b - .010), Q(.014, b - .032)], fill=(200, 86, 86, 255))
        poly(dl, [(-.03, b + .02), (.03, b + .02), (.024, b + .0015), (0, b + .001), (-.024, b + .0015)], (250, 248, 242, 255)); mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([Q(*q) for q in c], fill=255)
        im.paste(lay, (0, 0), mk); dr = ImageDraw.Draw(im); stroke(dr, sh, .0030, taper=(1, 1)); cz = -.011
    else:
        k = .0055 if m == 'sonrisa' else -.0018; cz = 0
        poly(dr, curve([(-.017, b), (-.0055, b + .0050), (0, b + .0036), (.0055, b + .0050), (.017, b), (0, b - .0005), (-.017, b)]), (176, 104, 84, 255))
        poly(dr, curve([(-.016, b - .001), (-.007, b - .0085), (.007, b - .0085), (.016, b - .001), (0, b - .001), (-.016, b - .001)]), LIP)
        stroke(dr, [(-.0285, b + k), (-.012, b - .0002), (0, b - .0010), (.012, b - .0002), (.0285, b + k)], .0030)
        if m == 'sonrisa':
            for s in (-1, 1): stroke(dr, [(s * .0265, b + k + .004), (s * .0285, b + k), (s * .0270, b + k - .004)], .0018)
    stroke(dr, [(-.008, 1.5000 + cz), (.008, 1.5000 + cz)], .0024, SK); stroke(dr, [(0, 1.489 + cz * .5), (.0004, 1.481 + cz * .5)], .0020, SK)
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
MUSC = [FR(up_t, [(.30, .055), (.42, .030), (.60, .022), (.78, .028)], .0050), FR(up_t, [(.36, -.045), (.52, -.040), (.70, -.036)], .0036), FR(up_t, [(.88, -.02), (.93, .002), (.92, .022)], .0034),
        FR(fo_t, [(.05, .010), (.16, .012), (.27, .006)], .0040), BK(up_t, [(.34, .045), (.48, .015), (.66, .010), (.82, .020)], .0048), BK(up_t, [(.40, -.03), (.58, -.022), (.72, -.016)], .0036),
        ('f', [(.030, 1.700), (.020, 1.668), (.012, 1.640)], .0034),
        ('f', [(.118, 1.160), (.100, 1.115), (.070, 1.075)], .0044), ('f', [(.010, 1.140), (.034, 1.132), (.062, 1.138)], .0036)]
TELA = [('f', [(.004, 1.440), (.050, 1.402), (.110, 1.398), (.168, 1.425)], .0060), ('f', [(0, 1.530), (0, 1.480), (0, 1.435)], .0044), ('f', [(0, 1.390), (0, 1.310), (0, 1.200)], .0040),
        ('f', [(.012, 1.292), (.040, 1.286), (.068, 1.295)], .0040), ('f', [(.012, 1.214), (.040, 1.208), (.066, 1.216)], .0040), ('f', [(.082, 1.360), (.088, 1.290), (.080, 1.210)], .0036),
        ('f', [(.170, 1.350), (.140, 1.330), (.120, 1.300)], .0036), ('f', [(.168, 1.310), (.140, 1.290), (.122, 1.260)], .0034), ('f', [(.150, 1.500), (.120, 1.520), (.080, 1.525)], .0030),
        ('b', [(0, 1.560), (0, 1.380), (0, 1.190)], .0050), ('b', [(.040, 1.520), (.105, 1.470), (.120, 1.400), (.070, 1.350)], .0048), ('b', [(.150, 1.330), (.110, 1.280), (.060, 1.250)], .0040)]
PANT = [('f', [(.010, .925), (.060, .955), (.120, .975)], .0050), ('f', [(.020, .890), (.070, .905), (.115, .900)], .0040), ('f', [(.200, .960), (.170, .900), (.165, .820)], .0044), ('f', [(.090, .860), (.105, .770), (.118, .680)], .0040),
        ('f', [(.095, .600), (.130, .582), (.175, .598)], .0046), ('f', [(.215, .565), (.180, .545), (.145, .550)], .0040), ('f', [(.105, .530), (.135, .512), (.165, .516)], .0036),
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
    f = lambda p: np.minimum(box(p, (0, -.139, 1.057), (.036, .008, .027), .006), np.minimum(ell(mir(p), (.014, -.149, 1.057), (.010, .006, .014)), box(p, (0, -.147, 1.057), (.004, .006, .030), .003)))
    ob, v = mesh_from('j_hebilla', f, (-.05, -.16, 1.01), (.05, -.11, 1.10), .0022); rigid(ob, cadera=1); add(ob, toon('j_oro', C['oro']), .0022)
    # cabeza (se modela en el sitio de la del protagonista y se sube)
    up = np.array([0, 0, DZ])
    def head(name, f, lo, hi, h, mat, th):
        ob, v = mesh_from(name, f, lo, hi, h); return ob, v
    ob, v = mesh_from('j_cabeza', sdf_head, (-.13, -.17, 1.38), (.13, .16, 1.76), .0036)
    uv = ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT'); q = np.zeros_like(v); q[:, 0] = (v[:, 0] - cara.X0) / (cara.X1 - cara.X0); q[:, 1] = (v[:, 2] - cara.Z0) / (cara.Z1 - cara.Z0); uv.data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1])
    path = os.path.join(tex, f'jon_{expr}.png')
    if not os.path.exists(path): face(expr, path)
    rigid(ob, cabeza=1); add(ob, toon('j_cara', C['piel'], img=bpy.data.images.load(path), edge=.02, cast=False), .0024); ob.data.transform(__import__('mathutils').Matrix.Translation(up))
    ob, v = mesh_from('j_pelo', sdf_hair, (-.25, -.24, 1.46), (.25, .32, 1.95), .0036); rigid(ob, cabeza=1); add(ob, toon('j_pelo', C['pelo'], hair=True, gloss=(.060, .095, .34), brillo=.955), .0024); ob.data.transform(__import__('mathutils').Matrix.Translation(up))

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
