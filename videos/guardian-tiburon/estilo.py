"""La Orden, version limpia: metal pulido, placas grandes, siluetas esbeltas y melenas. Personajes originales.
python estilo.py SALIDA tiburon|ciro|nara|ocaso toma... [--res N] [--blend ARCHIVO]"""
import guardianes as G
from guardianes import *
from guardianes import _curva

ORO_ = ((255, 252, 220), (244, 198, 84), (196, 134, 48), (116, 70, 38)); PLATA = ((255, 255, 255), (214, 220, 234), (152, 162, 188), (84, 92, 126))


def pulido(n, c, filo=ORO_): return metal(n, c, [('raya', (22, 16, 34)), ('junta', (22, 16, 34)), ('filo', filo)], brillo=(.90, .55))


# ---------- rostro anime ----------
def rostro_a(k, expr, out):
    e = dict(ab=1, pu=1, cerrado=0, gi=.006, boca='seria', pest=0); e.update(k); e.update({a: b for a, b in GESTOS[expr].items()}); im = Image.new('RGBA', (cara.W, cara.H), (*k['piel'], 0)); d = ImageDraw.Draw(im); pi_ = np.array(k['piel']); SO = (*(pi_ * (.74, .64, .68)).astype(int), 255); T = lambda p, w, c=NEG, t=(.15, .15): cara.stroke(d, p, w, c, t); pe = (*k['ceja'], 255)
    disc = lambda x, z, r, c, q=1.: d.ellipse([*cara.P(x - r, z + r * q), *cara.P(x + r, z - r * q)], fill=c)
    for s in (-1, 1):
        f = lambda x, z: (s * (.0375 + x), 1.578 + z); g = np.linspace(0, 1, 30); h = .0135 * e['ab']
        sup = [f(-.0200 + .0420 * q, h * (math.sin(math.pi * min(1, .10 + q * .82))**.55) - .0045 + .0055 * q) for q in g]; inf = [f(-.0165 + .0345 * q, -.0085 - .0010 * math.sin(math.pi * q) + .0045 * q * q) for q in g]
        if e['cerrado']: T([f(-.019, -.002), f(-.004, -.0065), f(.010, -.0055), f(.023, .001)], .0050); 
        else:
            cara.poly(d, sup + inf[::-1], (252, 252, 252, 255)); r = .0088 * e['pu']; m = Image.new('L', im.size, 0); cara.poly(ImageDraw.Draw(m), sup + inf[::-1], 255); io = Image.new('RGBA', im.size); q = ImageDraw.Draw(io); el = lambda x, z, a, b, c: q.ellipse([*cara.P(x - a, z + b), *cara.P(x + a, z - b)], fill=c); x0, z0 = s * .0385, 1.5795; ir = np.array(k['iris'])
            el(x0, z0, r, r * 1.42, (*(ir * .42).astype(int), 255)); el(x0, z0 - .0028, r * .80, r * 1.02, (*ir, 255)); el(x0, z0 + .001, r * .42, r * .66, (12, 8, 18, 255)); el(x0 - .0034, z0 + .0058, .0030, .0036, (255, 255, 255, 255)); el(x0 + .0030, z0 - .0060, .0014, .0018, (255, 255, 255, 255))
            som = Image.new('RGBA', im.size); cara.poly(ImageDraw.Draw(som), sup + [(x, z - .0040) for x, z in sup[::-1]], (60, 50, 90, 110)); io.alpha_composite(som); im.paste(io, (0, 0), Image.fromarray((np.array(m, float) * np.array(io)[..., 3] / 255).astype(np.uint8))); d = ImageDraw.Draw(im)
            cara.poly(d, sup + [f(.0290 + .003 * e['pest'], .0050 + .003 * e['pest'])] + [(x, z + .0050 * (.35 + .65 * i / 29)) for i, (x, z) in enumerate(sup)][::-1], NEG); T(inf[12:], .0020, t=(.8, .1))
            if e['pest']: T([f(.018, .0065), f(.026, .010), f(.032, .016)], .0036, t=(.1, .9))
        z = .0255; gi = e['gi']; T([f(-.0200, z - gi * 1.1), f(-.002, z + .0015), f(.014, z + .0050 + gi * .5), f(.0330, z - .001 + gi * .8)], .0058, pe, (.08, .9))
    if e.get('barba'):
        a = np.linspace(-1, 1, 40); cara.poly(d, [(x * .026, 1.4965 - .004 * (1 - x * x)) for x in a] + [(.034, 1.40), (-.034, 1.40)], pe); [T([(s * .002, 1.5215), (s * .014, 1.5195), (s * .027, 1.5080)], .0062, pe, (.1, .8)) for s in (-1, 1)]
    cara.poly(d, [(.0005, 1.5480), (.0070, 1.5395), (-.0015, 1.5375)], SO); z = 1.5080; b = e['boca']
    if b in ('seria', 'sonrisa', 'ladeada'): u, w = dict(seria=(-.001, -.001), sonrisa=(.004, .004), ladeada=(-.001, .006))[b]; T([(-.0165, z + u), (-.004, z), (.005, z), (.0180, z + w)], .0026); T([(-.006, z - .0085), (.006, z - .0085)], .0015, SO)
    elif b == 'aprieta': cara.poly(d, [(-.019, z + .005), (.019, z + .005), (.016, z - .006), (-.016, z - .006)], (252, 250, 246, 255)); [T([(-.020, z + q), (.020, z + q)], w) for q, w in ((.005, .0024), (-.006, .0022), (0, .0010))]
    elif b == 'risa': g = np.linspace(-1, 1, 30); cara.poly(d, [(x * .021, z + .006) for x in g] + [(x * .021, z + .006 - .018 * math.sqrt(1 - x * x)) for x in g[::-1]], (110, 28, 40, 255)); T([(-.022, z + .007), (0, z + .0055), (.022, z + .007)], .0024)
    else: disc(0, z - .003, .0085, NEG, 1.35); disc(0, z - .005, .0055, (130, 40, 50, 255), 1.3)
    im.save(out)


# ---------- pelo por mechones ----------
def melena(t, n, L_, mat, pesos, centro=(0, .02, 1.62), th=.0024):
    """L_: [(puntos, ancho, grosor)]. Cada mechon es una cinta gruesa que se afila."""
    V, F = [], []; c = np.array(centro, float); m, k = 18, 10
    for pts, w, g in L_:
        v = np.linspace(0, 1, m); C = _curva(pts, m); tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; o = C - (c * [1, 1, 0] + C * [0, 0, 1] * (C[:, 2:] < c[2]) + c * [0, 0, 1] * (C[:, 2:] >= c[2])); o -= (o * tg).sum(1)[:, None] * tg; o /= np.maximum(np.linalg.norm(o, axis=1), 1e-6)[:, None]; s = np.cross(tg, o); pf = np.interp(v, [0, .12, .45, .8, 1], [.55, .85, 1, .55, .02]); b = len(V)
        for i in range(m):
            for j in range(k): a = 2 * math.pi * j / k; V.append(C[i] + s[i] * w * pf[i] * math.cos(a) + o[i] * g * pf[i] * math.sin(a) * (1 + .35 * abs(math.sin(a))))
        F += [(b + i * k + j, b + i * k + (j + 1) % k, b + (i + 1) * k + (j + 1) % k, b + (i + 1) * k + j) for i in range(m - 1) for j in range(k)]; F += [tuple(b + j for j in range(k))[::-1], tuple(b + (m - 1) * k + j for j in range(k))]
    import bmesh
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(q) for q in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); ob = bpy.data.objects.new(f'{t.pre}_{n}', me); bpy.context.collection.objects.link(ob)
    if isinstance(pesos, dict): return t._pon(ob, mat, pesos, th)
    P.set_weights(ob, np.array(V), pesos, sharp=5.); return t._pon(ob, mat, {}, th)


def pelo_mat(n, c): c = np.array(c, float); f = lambda k, a=0: tuple(np.clip(c * k + a, 0, 255)); return metal(n, (f(1.15, 70), f(1), f(.72), f(.46)), brillo=(.955, .30), cast=False)


def craneo(t, mat, k=(1, 1, 1), z0=1.50, linea=1.672):
    f = lambda p: np.maximum(np.maximum(ell(mir(p), (0, .026, 1.640), np.array((.099, .118, .112)) * k), np.minimum(np.minimum(.074 - ab(p[..., 0]), linea - .5 * ab(p[..., 0]) - p[..., 2]), -p[..., 1] - .010) * .8), z0 - p[..., 2]); t.suelta('craneo', f, ((-.13, -.14, z0 - .02), (.13, .18, 1.79)), {'cabeza': 1}, mat, .0045)


# ---------- cuerpo base esbelto ----------
def pie(p): return smin(cap(p, AN + [0, 0, .06], AN + [0, .012, -.062], .046, .044), curva(p, [AN + [0, .010, -.050], (.137, -.060, .058), (.145, -.180, .026)], .042, .017, .01), .02)


def base_a(quien, c, traje, k, tex, expr):
    G.CARAS[quien] = {'piel': k['piel'], 'tam': k['tam'], 'pelo': (0, 0, 0), 'iris': k['iris'], 'ce': .005, 'gi': 0, 'ojo': 1, 'boca': 'seria'}; o = G.rostro; G.rostro = lambda q, x, p: rostro_a(k, x, p)
    try: return base(quien, c, traje, tex, expr)
    finally: G.rostro = o


# ---------- armadura limpia ----------
def lineas(f): return dict(junta=f)
def coraza(t, c, abajo=(1.045, 1.095, 1.150, 1.14, 1.09), escote=.100, g=.016, lado=(.226, .196, .168, .158), pec=.016):
    """Peto de una pieza con quilla al centro y una sola linea de diseno."""
    o = c.torso; b = lambda p: o(p) - .010 * np.exp(-(p[..., 0] / .030)**2) * (p[..., 1] < 0) - pec * np.exp(-((ab(p[..., 0]) - .070) / .055)**2 - ((p[..., 2] - 1.285) / .062)**2) * (p[..., 1] < 0)
    c.torso = b; peto(t, c, list(abajo), escote, lado, g, marcas=lineas(lambda v: np.where(v[:, 1] < 0, .0036 - ab(v[:, 2] - 1.205 - .42 * ab(v[:, 0]) + 1.3 * v[:, 0]**2), -1))); y = frente(b, 1.262) - g - .004; c.torso = o; return y


def hombrera(t, c, R=(.128, .118, .096), punta=(.17, .0, .10), rp=.052, capas=2, g=.013, corte=.030, cx=.205, mat=None, mat2=None):
    """Una gran placa lisa que remata en punta, y otra debajo."""
    S0 = A3(cx, .012, 1.392); n = A3(.80, 0, -.60); pu = np.array(punta)
    for i in range(capas):
        e = np.array(R) * (1 - .12 * i); f = (lambda p, e=e: smin(ell(p, S0, e), cap(p, S0 + pu * .30, S0 + pu, rp, -.012), .045)) if i == 0 else (lambda p, e=e: ell(p, S0 + n * .040, e))
        rg = (lambda p: mx(S0[2] - corte - .22 * np.clip(p[..., 0] - .24, 0, 1) - .25 * ab(p[..., 1] - .012) * 0 - p[..., 2], .112 - p[..., 0] - .5 * np.clip(p[..., 2] - 1.45, 0, 1))) if i == 0 else (lambda p: mx((p - S0) @ n - .092 + .55 * ab(p[..., 1] - .012), .15 - p[..., 0]))
        t.placa(f'hombro{i}', f, rg, ((.09, -.20, 1.18), (.48, .22, 1.72)), {'hombro.*': .55, 'brazo.*': .45}, h=.0042, g=g - .002 * i, borde=.009, lados=True, marcas=MB, mat=(mat, mat2)[i])


def brazal_a(t, c, g=.010, pico=.30, r0=.16, marcas=None):
    out = -np.array(F_PALM) / np.linalg.norm(F_PALM); t.placa('brazal', lambda p: cap(p, EL, WR, c.ra[0] + .010, c.ra[1] + .004), lambda p: np.maximum(r0 - pico * np.clip((p - EL) @ out / .055, -1, 1) - tr(p, EL, WR), tr(p, EL, WR) - .96) * .27, ((.18, -.16, .88), (.70, .18, 1.46)), {'antebrazo.*': 1}, h=.0038, g=g, borde=.007, lados=True, marcas=marcas or lineas(lambda v: .0032 - ab(tr(v, EL, WR) - .80) * .27))
    t.placa('dorso', P.sdf_hand, lambda p: mx((tr(p, EL, WR) - 1.36) * .27, (.98 - tr(p, EL, WR)) * .27, -((p - WR) @ out) + .002), ((.48, -.12, .78), (.74, .12, 1.05)), {'mano.*': 1}, h=.0034, g=.007, borde=.004, lados=True, marcas=MB)


def pierna_a(t, c, g=.011, bota=True, mat2=None, rod=True):
    fr = lambda p: np.arctan2(p[..., 0] - .127, -(p[..., 1] - .005)); pi_ = lambda p: cap(p, KN, AN, *c.rp)
    t.placa('greba', pi_, lambda p: np.maximum(p[..., 2] - np.interp(ab(fr(p)), [0, .7, 1.6, 3.15], [.475, .440, .400, .370]), np.interp(ab(fr(p)), [0, 1.4, 3.15], [.085, .110, .130]) - p[..., 2]), ((.0, -.14, .06), (.26, .15, .52)), {'pierna.*': 1}, h=.0042, g=g, borde=.008, lados=True, marcas=lineas(lambda v: np.where(v[:, 1] < 0, .0032 - ab(ab(ab(v[:, 0]) - .127) - .020 - .06 * np.clip(v[:, 2] - .2, 0, 1)) - 9 * (v[:, 2] > .42) - 9 * (v[:, 2] < .13), -1)))
    w = lambda z: np.interp(z, [KN[2] - .085, KN[2] - .02, KN[2] + .035, KN[2] + .150], [.012, .056, .052, .0])
    if rod: t.placa('rodilla', lambda p: smin(cap(p, HP, KN, *c.rm), cap(p, KN, AN, *c.rp), .03), lambda p: mx((ab(p[..., 0] - KN[0]) - w(p[..., 2])) * .8, KN[2] - .085 - p[..., 2], p[..., 1] + .01), ((.03, -.19, .38), (.22, .05, .67)), {'pierna.*': .5, 'muslo.*': .5}, h=.0036, g=g + .012, borde=.007, lados=True, mat=mat2, marcas=MB)
    if bota: t.suelta('bota', pie, ((.05, -.24, -.01), (.24, .11, .22)), {'pie.*': 1}, t.mat, .0046, lados=True)


def falda_a(t, c, largo=.235, g=.012, mat=None):
    """Tres hojas lisas por lado, en punta."""
    hip = lambda p: smin(ell(p, (.092, .010, .860), (.120 * c.ca, .110 * c.ca, .150)), cap(p, HP + [.006, 0, 0], KN + [.02, 0, 0], c.rm[0] + .006, c.rm[1] + .022), .05)
    for i, (a0, w, l) in enumerate(((-.10, .52, .86), (1.05, .60, 1.0), (2.25, .56, .88))): t.placa(f'falda{i}', hip, lambda p, a0=a0, w=w, l=l: (lambda a: mx(p[..., 2] - .915, .915 - largo * l + .22 * ab(a - a0)**1.5 * .55 - p[..., 2], (ab(a - a0) - w) * .13, .012 - p[..., 0]))(np.arctan2(p[..., 0] - .05, -(p[..., 1] - .01))), ((.0, -.20, .60), (.29, .20, .95)), {'cadera': .5, 'muslo.*': .5}, h=.0042, g=g + .006 * (i == 1), borde=.009, lados=True, marcas=MB, mat=mat)


def cinto_a(t, c, mat, luz_, z=.945):
    t.placa('cinto', c.torso, lambda p: ab(p[..., 2] - z + .030 * np.cos(ang(p))) - .020 - .010 * np.clip(np.cos(ang(p)), 0, 1), ((-.28, -.24, z - .10), (.28, .24, z + .08)), {'cadera': 1}, g=.016, borde=.005, mat=mat, marcas=MB); estrella(t, (0, frente(c.torso, z - .028) - .018, z - .028), .026, luz_, mat, {'cadera': 1}, .010)


def gola_a(t, mat, alto=1.462): t.placa('gola', lambda p: np.hypot(p[..., 0], (p[..., 1] - .014) * 1.04) - (.080 + .22 * (p[..., 2] - 1.40)), lambda p: np.maximum(1.372 - p[..., 2] - .02 * np.cos(ang(p)), p[..., 2] - alto + .036 * np.cos(ang(p))), ((-.16, -.16, 1.33), (.16, .17, 1.54)), {'pecho': 1}, h=.0038, g=.009, borde=.006, mat=mat, marcas=MB)


def capa(t, tonos_, filo, largo=.16, ancho=(.34, .50, .66, .84), vuelo=.0, lado=0.):
    cp = metal(t.pre + '_capa', tonos_, [('raya', tuple(np.array(tonos_[3]) * .6)), ('filo', filo)], brillo=(2, 0), cast=False); S = tira([(0, .120, 1.385), (lado * .3, .190, 1.12), (lado * .7, .270 + vuelo * .4, .72), (lado, .340 + vuelo, largo)], list(ancho), lat=(1, 0, 0), comba=-.16, frente=(0, 1, 0))
    S2 = lambda u, v: S(u, v) + np.stack([0 * u, .030 * np.sin(u * 16 + 1.2 * v) * v**1.2, .015 * np.sin(u * 9) * v**4], -1); manto(t, 'capa', S2, ['pecho', 'cadera'], cp, th=.007, filo=.012, bordes=(1, 1, 0, 1), nu=80, nv=90)


def diadema(t, k, mat, luz_, punta=.050, z=1.655):
    """Tiara: cubre sienes y frente, y deja libre la cara y el pelo."""
    f = lambda p: yelmo(p, k); a = lambda p: ang(p, .018); t.placa('tiara', f, lambda p: mx(np.maximum(p[..., 2] - z - .012 - punta * np.clip(1 - a(p) / .42, 0, 1) + .012 * np.clip(a(p), 0, 1), z - .014 - .042 * np.clip(1 - ab(a(p) - 1.28) / .42, 0, 1) - .012 * np.clip(1 - a(p) / .30, 0, 1) - p[..., 2]), p[..., 1] - .058), ((-.15, -.17, 1.52), (.15, .08, 1.78)), {'cabeza': 1}, h=.0026, g=.010, borde=.005, mat=mat, marcas=MB)
    q = frente(f, z + .010); g_ = P.solid(t.pre + '_joya', lin(*luz_)); t.suelta('joya', lambda p: hoja(p, [(-.009, q - .012, z + .012), (0, q - .012, z + .034), (.009, q - .012, z + .012), (0, q - .012, z - .008)], .006, .001, .01)[0], ((-.02, q - .03, z - .02), (.02, q + .01, z + .045)), {'cabeza': 1}, g_, .0020, th=.0018)


FIN = dict(muslo_L=(.17, -.10, -1), muslo_R=(-.20, .03, -1), pierna_L=(.05, .08, -1), pierna_R=(-.05, .08, -1), pie_L=(.20, -1, -.36), pie_R=(-.34, -1, -.36))
FIRMES = D(brazo_L=(.36, .06, -1), brazo_R=(-.36, .06, -1), antebrazo_L=(.14, -.22, -1), antebrazo_R=(-.14, -.22, -1), mano_L=(.03, -.16, -1), mano_R=(-.03, -.16, -1), cola1=(0, 1, -.25), cola2=(0, 1, .02), **FIN)
POSE = dict(tiburon=dict(dirs={**HEROE['dirs']}, curl=(1, .9)), ciro=dict(dirs={**FIRMES, **D(brazo_R=(-.80, -.05, -.70), antebrazo_R=(-.45, -.75, .10), mano_R=(-.45, -.75, .10))}, curl=(.8, 1)), nara=dict(dirs={**FIRMES, **D(brazo_L=(.80, -.05, -.65), antebrazo_L=(.50, -.72, .06), mano_L=(.50, -.72, .06))}, curl=(1, .3)),
    ocaso=dict(dirs={**FIRMES, **D(brazo_R=(-.70, -.25, -.75), antebrazo_R=(-.35, -.80, .55), mano_R=(-.25, -.80, .55), brazo_L=(.40, .05, -1))}, curl=(.35, .15)))


# ---------- personajes ----------
def ciro(tex, expr):
    k = dict(piel=(214, 160, 122), iris=(240, 132, 36), ceja=(92, 24, 26), tam=(.90, .92, .93), gi=.008, boca='ladeada'); c = Cuerpo(1.04, .92, .94, 1.02); rig = base_a('ciro', c, (44, 34, 42), k, tex, expr); lz = (255, 186, 70)
    m = pulido('ci_m', ((255, 214, 190), (188, 44, 40), (134, 24, 38), (70, 12, 32))); o = pulido('ci_o', ORO_, ((255, 255, 240), (255, 228, 140), (222, 170, 72), (150, 94, 44))); t = Taller(rig, c, 'ci', m, .0027); PE = {'pecho': 1}
    y = coraza(t, c); estrella(t, (0, y, 1.262), .036, lz, o, PE, .012); hombrera(t, c, punta=(.230, .02, .120), mat2=o); brazal_a(t, c); pierna_a(t, c, mat2=o); falda_a(t, c); cinto_a(t, c, o, lz); gola_a(t, o); diadema(t, (.96, .96, .96), o, lz, .058)
    # la cola: diez eslabones lisos y un aguijon dorado
    Q, f, lo, hi = cadena(t, 'cola', [(0, .110, 1.00), (0, .300, .900), (0, .540, 1.05), (0, .620, 1.42), (0, .520, 1.80), (0, .300, 2.00)], lambda u: .060 - .024 * u, 12, m, 0); lo[0], hi[0] = -.08, .08; t.suelta('cola', f, (tuple(lo), tuple(hi)), PE, m, .0058, marcas=dict(filo=lambda v: .012 - np.min(np.linalg.norm(v[:, None] - Q[None], axis=-1), 1) + .012))
    e = Q[-1]; aleta(t, 'aguijon', [(tuple(e + [0, .045, .030]), None), (tuple(e + [0, -.010, -.045]), tuple(e + [0, -.110, -.010])), (tuple(e + [0, -.235, -.110]), tuple(e + [0, -.150, .070]))], .020, PE, o)
    pm = pelo_mat('ci_pelo', (120, 26, 34)); craneo(t, pm); g = np.random.default_rng(3); L_ = []
    for i in range(26):                                     # melena corta y rebelde, hacia arriba y atras
        a = (i / 25 - .5) * 5.4; r = i % 3; b = A3(math.sin(a) * .088, .026 - math.cos(a) * .100, 1.665 + .030 * r); s = .13 + .05 * g.random() + .03 * abs(math.sin(a / 2)); d = A3(math.sin(a) * 1.0, .30 - math.cos(a) * (.45 if abs(a) < 1 else .8), .95 - .30 * abs(a) / 2.7); d /= np.linalg.norm(d); L_.append(([b - d * .02, b + d * s * .5 + [0, 0, .020], b + d * s + [math.sin(a) * .02, .03, -.015 - .02 * r]], .026, .016))
    for x, l, dx in ((-.052, .080, -.020), (-.020, .070, .016), (.018, .078, .024), (.052, .072, .016)): L_.append(([(x * .8, -.075, 1.735), (x, -.128, 1.705), (x + dx, -.120, 1.705 - l)], .017, .008))
    melena(t, 'melena', L_, pm, {'cabeza': 1}); ma = empuna(rig, 'R', POSE['ciro'], (-.08, -.05, 1), (1, -.3, 0)); arma(t, 'lanza', lambda q: np.maximum(np.hypot(q[..., 0], q[..., 2]) - .012, ab(q[..., 1] + .18) - .80), 'R', ma, ((-.03, .03), (-1.0, .64), (-.03, .03)), m, .0046, dict(filo=lambda q: .05 - ab(q[:, 1] - .56)))
    arma(t, 'punta', lambda q: hoja(q, [(-.014, .58, 0), (.014, .58, 0), (.050, .70, 0), (0, 1.00, 0), (-.050, .70, 0)], .014, .002, .04)[0], 'R', ma, ((-.07, .07), (.56, 1.02), (-.03, .03)), o, .0040); return rig, (1.0, 1.0, 1.10)


def nara(tex, expr):
    k = dict(piel=(168, 112, 86), iris=(176, 128, 255), ceja=(150, 142, 190), tam=(.86, .90, .92), gi=.0045, boca='seria', pest=1); c = Cuerpo(.86, .80, 1.00, .84); rig = base_a('nara', c, (40, 34, 66), k, tex, expr); lz = (214, 190, 255)
    m = pulido('na_m', ((255, 255, 255), (206, 204, 232), (146, 142, 194), (78, 72, 132))); v_ = pulido('na_v', ((232, 214, 255), (106, 76, 184), (72, 48, 138), (36, 22, 82)), ORO_); t = Taller(rig, c, 'na', m, .0025); PE = {'pecho': 1}
    y = coraza(t, c, (1.075, 1.125, 1.165, 1.15, 1.10), .100, .013, (.196, .170, .146, .136), .004); estrella(t, (0, y, 1.262), .032, lz, v_, PE, .010); hombrera(t, c, (.112, .104, .084), (.150, .03, .035), .044, mat2=v_, cx=.196); brazal_a(t, c, .008); pierna_a(t, c, .009, mat2=v_); falda_a(t, c, .215, .010, v_); cinto_a(t, c, v_, lz); diadema(t, (.93, .94, .95), v_, lz, .040); capa(t, ((150, 120, 230), (84, 58, 156), (58, 38, 116), (32, 20, 70)), PLATA, lado=.10)
    for s in (1, -1): b = A3(s * .104, .000, 1.664); aleta(t, f'ala{s}', [(tuple(b + [0, -.030, .006]), None), (tuple(b + [0, .036, -.006]), tuple(b + [s * .05, .110, .010])), (tuple(b + [s * .060, .165, .095]), tuple(b + [s * .035, .020, .075]))], .009, {'cabeza': 1}, m)
    pm = pelo_mat('na_pelo', (196, 188, 226)); craneo(t, pm); L_ = []; g = np.random.default_rng(5)
    for i in range(18): a = .95 + (i / 17) * (2 * math.pi - 1.9); x, y0 = math.sin(a), -math.cos(a); l = 1.02 + .10 * (i % 3) + .05 * g.random(); L_.append(([(x * .080, .026 + y0 * .095, 1.700), (x * .122, .040 + y0 * .120, 1.560), (x * .135, .085 + max(0, y0) * .105, 1.360), (x * .150 + .03, .135 + max(0, y0) * .110, 1.180), (x * .165 + .07, .170 + max(0, y0) * .12, l)], .030, .013))
    for s in (1, -1): L_ += [([(s * .012, -.070, 1.742), (s * .055, -.120, 1.700), (s * .088, -.098, 1.620), (s * .098, -.070, 1.520), (s * .090, -.090, 1.400)], .018, .008), ([(s * .006, -.078, 1.740), (s * .030, -.126, 1.705), (s * .052, -.128, 1.640)], .015, .007)]
    melena(t, 'melena', L_, pm, ['cabeza', 'pecho'])
    ma = empuna(rig, 'L', POSE['nara'], (.06, .06, 1), (.83, .56, 0)); arma(t, 'arco', lambda q: np.minimum(curva(np.stack([q[..., 0], ab(q[..., 1]), q[..., 2]], -1), [(0, 0, 0), (.030, .16, 0), (.050, .32, 0), (.015, .50, 0), (-.090, .64, 0), (-.150, .66, 0)], .017, .006, .012), box(q, (0, 0, 0), (.017, .070, .015), .006)), 'L', ma, ((-.18, .09), (-.70, .70), (-.03, .03)), m, .0042, dict(filo=lambda q: .010 - ab(ab(q[:, 1]) - .085))); arma(t, 'cuerda', lambda q: cap(q, A3(-.110, -.65, 0), A3(-.110, .65, 0), .0036, .0036), 'L', ma, ((-.125, -.095), (-.67, .67), (-.010, .010)), P.solid('na_cu', lin(236, 226, 255)), .0028, th=.001); return rig, (.96, .96, 1.06)


def ocaso(tex, expr):
    """El que apaga las estrellas, en su forma de dios: marfil y oro, melena de brasa y un eclipse por halo."""
    k = dict(piel=(236, 214, 206), iris=(255, 176, 48), ceja=(120, 34, 26), tam=(.88, .92, .96), gi=.007, ab=.74, boca='seria'); c = Cuerpo(1.08, .92, .94, 1.0); rig = base_a('ocaso', c, (58, 26, 52), k, tex, expr); lz = (255, 206, 96)
    m = pulido('oc_m', ((255, 255, 255), (242, 230, 214), (196, 172, 172), (120, 94, 116))); o = pulido('oc_o', ORO_, ((255, 255, 240), (255, 228, 140), (222, 170, 72), (150, 94, 44))); t = Taller(rig, c, 'oc', m, .0028); PE = {'pecho': 1}
    y = coraza(t, c, (1.010, 1.075, 1.140, 1.14, 1.08)); hombrera(t, c, (.134, .124, .102), (.255, .03, .050), .056, mat2=o); brazal_a(t, c); pierna_a(t, c, mat2=o, rod=False); cinto_a(t, c, o, lz); gola_a(t, o, 1.485); diadema(t, (.95, .95, .97), o, lz, .030)
    estrella(t, (0, y, 1.262), .046, (44, 22, 58), o, PE, .014)             # su estrella esta apagada
    # faldon largo de tela, abierto al frente
    tl = ((206, 96, 96), (150, 44, 72), (108, 28, 66), (56, 14, 48)); cp = metal('oc_tela', tl, [('raya', (40, 8, 34)), ('filo', ORO_)], brillo=(2, 0), cast=False)
    def S(u, v): a = .42 + u * (2 * math.pi - .84); r = .128 + .150 * v**.9 + .016 * np.sin(a * 9) * v; return np.stack([np.sin(a) * r * 1.10, .012 - np.cos(a) * r * (.88 + .1 * v) + .05 * v * v, .950 - .800 * v], -1)
    manto(t, 'faldon', S, {'cadera': 1}, cp, th=.007, filo=.012, bordes=(1, 1, 0, 1), nu=120, nv=60); capa(t, ((255, 190, 110), (232, 112, 62), (176, 62, 74), (92, 28, 74)), ORO_, .10, (.36, .58, .84, 1.08), .10)
    # halo: el eclipse
    H0 = A3(0, .215, 1.640); ro = lambda p: np.hypot(p[..., 0], p[..., 2] - H0[2]); t.suelta('halo', lambda p: np.maximum(np.maximum(ro(p) - .262, .236 - ro(p)), ab(p[..., 1] - H0[1]) - .007), ((-.28, .195, 1.36), (.28, .235, 1.92)), PE, o, .0034)
    for i in range(12): a = 2 * math.pi * i / 12; l = .125 if i % 3 == 0 else .070; u = A3(math.sin(a), 0, math.cos(a)); w = A3(math.cos(a), 0, -math.sin(a)); q = H0 + u * .258; aleta(t, f'rayo{i}', [(tuple(q - w * .022), None), (tuple(q + w * .022), None), (tuple(q + u * l), None)], .007, PE, o, k=3)
    pm = pelo_mat('oc_pelo', (186, 58, 34)); craneo(t, pm); L_ = []; g = np.random.default_rng(8)
    for i in range(22): a = .90 + (i / 21) * (2 * math.pi - 1.8); x, y0 = math.sin(a), -math.cos(a); L_.append(([(x * .080, .026 + y0 * .095, 1.705), (x * .126, .040 + y0 * .120, 1.560), (x * .165, .100 + max(0, y0) * .080, 1.370), (x * .215, .130 + max(0, y0) * .090, 1.150), (x * .250 + .03 * math.sin(i), .160 + max(0, y0) * .10, .86 + .12 * g.random())], .034, .014))
    for s in (1, -1): L_ += [([(s * .010, -.066, 1.748), (s * .050, -.118, 1.715), (s * .092, -.100, 1.630), (s * .110, -.085, 1.480), (s * .125, -.125, 1.300)], .020, .009), ([(s * .005, -.078, 1.745), (s * .026, -.130, 1.712), (s * .062, -.128, 1.630)], .015, .007)]
    melena(t, 'melena', L_, pm, ['cabeza', 'pecho']); return rig, (1.10, 1.10, 1.22)


def tiburon(tex, expr):
    """El protagonista con la armadura completa, sin adornos de mas."""
    c = Cuerpo(1.12, 1.02, 1.02, 1.12); rig = P.build(expr, .5, tex); lz = LUZ_T
    for q in list(rig.children):
        if q.name.split('.')[0] in ('mono', 'trazos'): bpy.data.objects.remove(q)
    ob, v = P.mesh_from('traje', c.todo, (-.66, -.30, .08), (.66, .30, 1.50), .0085); P.set_weights(ob, v, [b[0] for b in P.bones() if not b[0].startswith(('d', 'pul', 'cola', 'mano', 'pie.', 'cabeza', 'cuello'))]); ob.data.materials.append(P.toon('tb_traje', lin(92, 104, 122))); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; P.outline(ob, .0028)
    m = pulido('tb_m', ((240, 250, 255), (74, 128, 190), (42, 82, 146), (18, 34, 84)), PLATA); s_ = pulido('tb_s', PLATA, ((255, 255, 255), (240, 246, 255), (186, 198, 222), (110, 120, 154))); t = Taller(rig, c, 'tb', m, .0028); PE = {'pecho': 1}
    y = coraza(t, c, lado=(.236, .206, .176, .166)); estrella(t, (0, y, 1.262), .042, lz, s_, PE, .014); hombrera(t, c, (.138, .126, .104), (.225, .055, .100), .056, mat2=s_, cx=.212); brazal_a(t, c, .012); pierna_a(t, c, .012, False, s_); falda_a(t, c, .235); cinto_a(t, c, s_, lz)
    out = -np.array(F_PALM) / np.linalg.norm(F_PALM); b0, b1 = EL + (WR - EL) * .16 + out * .052, EL + (WR - EL) * .84 + out * .046; aleta(t, 'filo_brazo', [(tuple(b1), None), (tuple(b0), tuple(b0 + out * .05 + (WR - EL) * .02)), (tuple(b0 + out * .150 - (WR - EL) * .20), tuple(b0 + out * .125 + (WR - EL) * .40))], .010, {'antebrazo.*': 1}, s_, True)
    t.placa('casco', HO, lambda p: mx(np.minimum(-P.mouth_cut(p) + .012, 1.716 - p[..., 2]), 1.500 + .18 * np.clip(-p[..., 1], -.2, .3) - p[..., 2]), ((-.21, -.38, 1.36), (.21, .27, 1.92)), {'cabeza': 1}, h=.0042, g=.011, borde=.010, alto=.004, marcas=lineas(lambda v: np.max([.0026 - ab(v[:, 1] - .045 - .024 * i + .30 * (v[:, 2] - 1.60)) - 9 * (ab(v[:, 2] - 1.600) > .045 - .006 * i) for i in range(3)], 0)))
    ojo = lambda p: hoja(mir(p), [(.080, -.150, 1.775), (.098, -.085, 1.782), (.104, -.080, 1.768)], .03, .003, .02)[0]
    aleta(t, 'dorsal', [((0, -.050, 1.790), None), ((0, .200, 1.670), (0, .19, 1.83)), ((0, .300, 1.990), (0, .080, 1.980))], .014, {'cabeza': 1}, s_)
    t.placa('chancla', P.sdf_strap, lambda p: 0 * p[..., 0] - 1, ((.02, -.30, .0), (.27, .10, .16)), {'pie.*': 1}, h=.0036, g=.010, borde=.004, lados=True, marcas=MB); ancla(t, s_, s_, lz, POSE['tiburon']); return rig, (1.0, 1.0, 1.04)


def itzel(tex, expr):
    k = dict(piel=(206, 148, 108), iris=(30, 176, 160), ceja=(34, 30, 48), tam=(.86, .90, .92), gi=.0050, boca='sonrisa', pest=1); c = Cuerpo(.86, .80, 1.02, .84); rig = base_a('itzel', c, (30, 42, 66), k, tex, expr); lz = (255, 150, 220)
    m = pulido('it_m', ((226, 255, 244), (32, 164, 142), (18, 114, 112), (10, 56, 76))); r_ = pulido('it_r', ((255, 220, 240), (222, 66, 140), (164, 36, 112), (92, 16, 74))); o = pulido('it_o', ORO_, ((255, 255, 240), (255, 228, 140), (222, 170, 72), (150, 94, 44))); t = Taller(rig, c, 'it', m, .0025); PE = {'pecho': 1}
    y = coraza(t, c, (1.075, 1.125, 1.165, 1.15, 1.10), .100, .013, (.196, .170, .146, .136), .004); estrella(t, (0, y, 1.262), .032, lz, o, PE, .010); hombrera(t, c, (.106, .100, .082), (.165, .04, .085), .042, mat2=r_, cx=.196); brazal_a(t, c, .008); pierna_a(t, c, .009, mat2=r_); falda_a(t, c, .200, .010, r_); cinto_a(t, c, o, lz); diadema(t, (.93, .94, .95), o, lz, .050)
    for s in (1, -1):                                       # tres plumas grandes por ala
        for i, (d, l, w) in enumerate((((.62, .42, .95), .74, .066), ((.95, .46, .40), .66, .062), ((1.0, .46, -.18), .52, .054))): pluma(t, f'ala{i}{s}', (s * .060, .110, 1.335 - .035 * i), np.array(d) * [s, 1, 1], l, w, (s * .4, -.1, -.9), (m, m, r_)[i], PE, .008)
    pm = pelo_mat('it_pelo', (52, 48, 78)); craneo(t, pm); g = np.random.default_rng(2); B = A3(0, .130, 1.745); L_ = [([B + [0, -.03, 0], B + [x * .5, .075, .050], B + [x, .170, -.10], B + [x * 1.5, .215, -.36], B + [x * 1.3 + .02, .200, -.66 - .05 * g.random()]], .036, .020) for x in np.linspace(-.075, .075, 7)]
    for s in (1, -1): L_ += [([(s * .012, -.070, 1.742), (s * .056, -.120, 1.700), (s * .090, -.094, 1.610), (s * .092, -.078, 1.500)], .016, .008), ([(s * .004, -.078, 1.740), (s * .030, -.128, 1.700), (s * .050, -.124, 1.640)], .016, .007)]
    melena(t, 'melena', L_, pm, {'cabeza': 1}); t.suelta('liga', lambda p: ell(p, B + [0, .012, .008], (.036, .024, .036)), (tuple(B - .06), tuple(B + .07)), {'cabeza': 1}, o, .0034)
    for L2, x in (('L', .5), ('R', -.5)):
        ma = empuna(rig, L2, POSE['itzel'], (x, -.55, .95), (1, .3 * x, 0)); arma(t, 'daga' + L2, lambda q: hoja(q, [(-.018, .05, 0), (.018, .05, 0), (.024, .14, 0), (0, .46, 0), (-.024, .14, 0)], .009, .002, .02)[0], L2, ma, ((-.04, .04), (.03, .48), (-.02, .02)), pulido('it_h', PLATA, ((255, 255, 255),) * 2 + (PLATA[1], PLATA[2])), .0032); arma(t, 'mango' + L2, lambda q: mn(np.maximum(np.hypot(q[..., 0], q[..., 2]) - .012, ab(q[..., 1]) - .062), box(q, (0, .054, 0), (.042, .008, .010), .004), ell(q, (0, -.066, 0), (.016,) * 3)), L2, ma, ((-.06, .06), (-.10, .08), (-.03, .03)), o, .0032)
    return rig, (.94, .94, 1.02)


def tadeo(tex, expr):
    k = dict(piel=(188, 128, 92), iris=(110, 150, 60), ceja=(78, 48, 34), tam=(.98, .97, .92), gi=.0035, boca='sonrisa'); c = Cuerpo(1.22, 1.18, 1.10, 1.20); rig = base_a('tadeo', c, (50, 44, 40), k, tex, expr); lz = (214, 255, 130)
    m = pulido('ta_m', ((230, 250, 214), (62, 132, 84), (38, 92, 70), (20, 48, 54))); o = pulido('ta_o', ((255, 236, 206), (216, 138, 78), (160, 88, 52), (92, 44, 38)), ((255, 250, 230), (248, 190, 130), (206, 128, 80), (130, 70, 50))); t = Taller(rig, c, 'ta', m, .0030); PE = {'pecho': 1}
    y = coraza(t, c, (1.010, 1.060, 1.120, 1.11, 1.06), .108, .020, (.250, .214, .184, .172)); estrella(t, (0, y, 1.262), .042, lz, o, PE, .014); hombrera(t, c, (.156, .144, .122), (.170, .02, -.010), .072, mat2=o, cx=.222, g=.016); brazal_a(t, c, .014); pierna_a(t, c, .015, mat2=o); falda_a(t, c, .225, .014); cinto_a(t, c, o, lz); gola_a(t, o); diadema(t, (1.02, 1.0, .96), o, lz, .034)
    domo = lambda p, C, R, h: smax(ell(p, C, (R, h, R)), -(ell(p, C, (R, h, R)) + .016), .004); ES = lambda a: dict(filo=lambda q, a=a: a(q))
    C2 = A3(0, .125, 1.170); t.suelta('concha', lambda p: np.maximum(domo(p, C2, .300, .190), .140 - p[..., 1]), ((-.33, .12, .84), (.33, .34, 1.50)), PE, m, .0052, marcas=dict(filo=lambda v: np.maximum(np.hypot(v[:, 0], v[:, 2] - 1.17) - .262, .016 - ab(np.hypot(v[:, 0], v[:, 2] - 1.17) - .140))))
    ma = empuna(rig, 'L', POSE['tadeo'], (0, 0, 1), (1, .25, 0)); ro = lambda q: np.hypot(q[:, 0], q[:, 1]); sg = 1
    arma(t, 'escudo', lambda q: np.maximum(domo(q[..., [0, 2, 1]] + [0, -.045, 0], A3(0, 0, 0), .330, .120), q[..., 2] * -1 + .045 + .0), 'L', ma, ((-.35, .35), (-.35, .35), (.03, .19)), m, .0056, dict(filo=lambda q: np.maximum(ro(q) - .288, .014 - ab(ro(q) - .150)))); arma(t, 'umbo', lambda q: hoja(q, [(0, .105, .165), (.030, 0, .165), (0, -.105, .165), (-.030, 0, .165)], .016, .004, .03)[0], 'L', ma, ((-.05, .05), (-.13, .13), (.13, .20)), o, .0040)
    pm = pelo_mat('ta_pelo', (112, 70, 44)); craneo(t, pm, (1.06, 1.02, .98)); L_ = []; g = np.random.default_rng(6)
    for i in range(20): a = (i / 19 - .5) * 5.0; j = i % 2; b = A3(math.sin(a) * .092, .026 - math.cos(a) * .098, 1.680 + .030 * j); d = A3(math.sin(a) * .7, .75 - .25 * math.cos(a), .50 - .12 * abs(a)); d /= np.linalg.norm(d); l = .12 + .04 * g.random(); L_.append(([b - d * .02, b + d * l * .5 + [0, 0, .022], b + d * l + [0, .01, -.025]], .030, .015))
    melena(t, 'melena', L_, pm, {'cabeza': 1}); return rig, (1.08, 1.08, .98)


def bruno(tex, expr):
    k = dict(piel=(226, 176, 142), iris=(110, 140, 176), ceja=(120, 88, 52), tam=(.98, .97, .97), gi=.009, ab=.80, boca='seria', barba=1); c = Cuerpo(1.36, 1.26, 1.16, 1.36); rig = base_a('bruno', c, (44, 42, 52), k, tex, expr); lz = (255, 206, 90)
    m = pulido('br_m', ((250, 252, 255), (150, 158, 178), (104, 112, 138), (52, 56, 82))); o = pulido('br_o', ORO_, ((255, 255, 240), (255, 228, 140), (222, 170, 72), (150, 94, 44))); hs = pulido('br_h', COLMILLO); t = Taller(rig, c, 'br', m, .0032); PE = {'pecho': 1}
    y = coraza(t, c, (1.020, 1.070, 1.130, 1.12, 1.06), .115, .022, (.262, .226, .194, .180), .020); estrella(t, (0, y, 1.262), .048, lz, o, PE, .016); hombrera(t, c, (.176, .162, .136), (.260, .02, .120), .080, mat2=o, cx=.232, g=.018); brazal_a(t, c, .017); pierna_a(t, c, .017, mat2=o); falda_a(t, c, .245, .016); cinto_a(t, c, o, lz); gola_a(t, o); diadema(t, (1.02, 1.0, 1.0), o, lz, .020)
    capa(t, ((190, 84, 74), (132, 38, 44), (92, 22, 38), (50, 10, 28)), ORO_, .16, (.42, .60, .76, .92), .02)
    t.suelta('cuerno', lambda p: curva(p, [(0, -.105, 1.690), (0, -.185, 1.720), (0, -.235, 1.795), (0, -.240, 1.900)], .034, .001, .01), ((-.05, -.29, 1.63), (.05, -.05, 1.93)), {'cabeza': 1}, hs, .0036)
    pm = pelo_mat('br_pelo', (196, 148, 84)); craneo(t, pm, (1.05, 1.02, 1.0)); L_ = []; g = np.random.default_rng(9)
    for i in range(20): a = .75 + (i / 19) * (2 * math.pi - 1.5); x, y0 = math.sin(a), -math.cos(a); L_.append(([(x * .084, .026 + y0 * .095, 1.715), (x * .140, .050 + y0 * .120, 1.610), (x * .158, .080 + max(-.4, y0) * .100, 1.480), (x * .185, .110 + max(-.2, y0) * .100, 1.37 - .06 * g.random())], .034, .016))
    for i, x in enumerate((-.055, -.02, .02, .055)): L_.append(([(x, -.088, 1.722), (x * 1.25, -.055, 1.768), (x * 1.6, .030, 1.775), (x * 1.8, .120, 1.715), (x * 1.9, .150, 1.600)], .030, .014))
    melena(t, 'melena', L_, pm, ['cabeza', 'pecho']); ma = empuna(rig, 'R', POSE['bruno'], (0, 0, -1), (.83, -.56, 0)); arma(t, 'mazo', lambda q: smax(smax(box(q, (0, .84, 0), (.170, .085, .085), .012), ab(q[..., 1] - .84) + ab(q[..., 2]) - .125, .008), ab(q[..., 0]) - .165, .006), 'R', ma, ((-.19, .19), (.73, .95), (-.11, .11)), m, .0050, dict(filo=lambda q: ab(q[:, 0]) - .125))
    arma(t, 'mango', lambda q: mn(np.maximum(np.hypot(q[..., 0], q[..., 2]) - .018, ab(q[..., 1] - .26) - .52), ell(q, (0, -.27, 0), (.032, .030, .032))), 'R', ma, ((-.05, .05), (-.31, .80), (-.05, .05)), o, .0046); return rig, (1.12, 1.12, 1.16)


POSE['itzel'] = dict(dirs={**FIRMES, **D(brazo_L=(.62, .02, -1), brazo_R=(-.62, .02, -1), antebrazo_L=(.55, -.55, -.55), antebrazo_R=(-.55, -.55, -.55), mano_L=(.5, -.6, -.5), mano_R=(-.5, -.6, -.5))}, curl=(1, 1))
POSE['tadeo'] = dict(dirs={**FIRMES, **D(brazo_L=(.62, -.20, -.85), antebrazo_L=(.10, -.95, .05), mano_L=(.1, -.95, .05), brazo_R=(-.50, .05, -1))}, curl=(1, .9)); POSE['bruno'] = dict(dirs={**FIRMES, **D(brazo_R=(-.80, -.05, -.80), antebrazo_R=(-.45, -.80, -.10), mano_R=(-.45, -.80, -.10), brazo_L=(.55, .05, -1))}, curl=(.9, 1))
GENTE = dict(itzel=itzel, tadeo=tadeo, bruno=bruno, tiburon=tiburon, ciro=ciro, nara=nara, ocaso=ocaso)
def crea_e(q, tex, expr='decidido'):
    rig, e = GENTE[q](tex, expr); P.pose(rig, **POSE[q]); rig.scale = e; return rig, e


if __name__ == '__main__':
    out, q = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None); os.makedirs(out + '/tex', exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); rig, e = crea_e(q, f'{out}/tex/{q}' if q == 'tiburon' else f'{out}/tex'); print(q, 'modelo', round(time.time() - t0, 1), 's', flush=True); sc, cam = H.setup((R, R), 8); sc.cycles.use_light_tree = False
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
    for n in a:
        az, el = EP.get(n, (-24, -3)); luz_sigue(az)
        if n == 'busto': H.shoot(sc, cam, az, el, 1.52 * e[2], .95); sc.render.resolution_x = R
        else: H.shoot(sc, cam, az, el, 1.16, 2.66); sc.render.resolution_x = int(R * .80)
        sc.render.filepath = f'{os.path.abspath(out)}/{q}_{n}.png'; bpy.ops.render.render(write_still=True)
    print(q, 'listo', round(time.time() - t0, 1), 's', flush=True)
    if blend: bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
