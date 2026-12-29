"""La Orden de la Ultima Luz: cada armadura crece desde la estrella que su caballero lleva en el pecho. Disenos originales del canal.
python orden.py SALIDA chispa|caballero|supernova toma... [--res N] [--blend ARCHIVO]"""
import tiburon as TB
from tiburon import *
from mathutils.bvhtree import BVHTree

HO = P.hood_outer; ab = np.abs; _rd = lambda f: lambda *q: f.reduce(np.broadcast_arrays(*q)); mx, mn = _rd(np.maximum), _rd(np.minimum)
AZUL = ((226, 244, 255), (92, 134, 184), (54, 84, 138), (22, 34, 78)); AZUL2 = ((240, 250, 255), (148, 184, 220), (96, 128, 178), (44, 60, 112)); CLARO = ((255, 255, 255), (222, 232, 246), (166, 182, 214), (92, 104, 150)); NOCHE_ = ((120, 140, 190), (48, 54, 92), (32, 36, 68), (16, 16, 38))
NOVA = ((150, 210, 255), (52, 74, 156), (34, 46, 116), (18, 20, 66)); NOVA2 = ((255, 255, 255), (150, 236, 250), (84, 180, 226), (46, 92, 170))
LUZ_T = (92, 246, 232); LUZ_N = (236, 255, 255)


def placas(luz_, base, filo, pre):
    """Metal de la Orden: filo claro, junta de tinta y canales de luz."""
    k = [('raya', (16, 14, 34)), ('junta', (16, 18, 42)), ('filo', filo), ('canal', luz_)]; return metal(pre + '_placa', base, k), metal(pre + '_claro', filo, [('raya', (16, 14, 34)), ('junta', (60, 70, 112)), ('canal', luz_)]), metal(pre + '_hueso', NOCHE_, [('raya', (10, 8, 24)), ('filo', base), ('canal', luz_)])


def estrella(t, c, r, luz_, borde, pesos, alto=.020, puntas=4):
    """Nucleo: engaste facetado y un cristal de cuatro puntas, el emblema de la Orden."""
    c = np.array(c, float); m = P.solid(t.pre + '_nucleo', lin(*luz_)); mb = P.solid(t.pre + '_nucleo_b', lin(255, 255, 255))
    for n, k, al, mat, th in (('engaste', 1.34, alto * .55, borde, t.th), ('cristal', 1., alto, m, .0012), ('brillo', .46, alto * 1.18, mb, 0)):
        V = [c + [0, -al * 1.5, 0]] + [c + A3(q * math.sin(a) * (1 if i % 4 == 0 else .74 if i % 2 == 0 else 1), -.004, q * math.cos(a) * (1.25 if i % 4 == 0 else .74 if i % 2 == 0 else 1)) for i, a in enumerate(np.arange(2 * puntas) * math.pi / puntas) for q in [r * k * (1 if i % 2 == 0 else .40)]] + [c + [0, .03, 0]]
        F = [(0, 1 + (i + 1) % (2 * puntas), 1 + i) for i in range(2 * puntas)] + [(1 + 2 * puntas, 1 + i, 1 + (i + 1) % (2 * puntas)) for i in range(2 * puntas)]; me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V], [], F); ob = bpy.data.objects.new(f'{t.pre}_{n}', me); bpy.context.collection.objects.link(ob); [P.attr(ob, a, -np.ones(len(V))) for a in ('filo', 'raya', 'junta', 'canal')]; t._pon(ob, mat, pesos, th)


def escamas(u, v, w, h):
    """Filas de dientes: lineas en zigzag, anchas para que la malla las lea enteras."""
    q = v / h - .42 * sierra(u / w); return .0029 - ab(q - np.round(q)) * h * .62


_G = np.random.default_rng(11).uniform((-.72, -.40, -.05), (.72, .30, 2.0), (1500, 3))
def grietas(v, w=.0034):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(_G).query(np.asarray(v) + .012 * np.sin(np.asarray(v)[:, [1, 2, 0]] * 60), k=2); return w - (d[:, 1] - d[:, 0]) * .5


def empuna(rig, lado, pose, eje=(0, 0, 1), cara=(1, 0, 0)):
    """Marco del arma en reposo para que, en esa pose, la cana apunte a `eje` y el plano del arma a `cara`. -> (origen, x, y, z)"""
    from mathutils import Vector as Ve
    P.pose(rig, **pose); bpy.context.view_layer.update(); b = rig.pose.bones[f'mano.{lado}']; M = (b.matrix @ b.bone.matrix_local.inverted()).to_3x3().inverted(); s = 1 if lado == 'L' else -1
    ey = Ve(eje).normalized(); ex = Ve(cara); ex = (ex - ex.dot(ey) * ey).normalized(); ez = ex.cross(ey); d = (WR - EL) / np.linalg.norm(WR - EL); o = (WR + d * .086 + np.array(F_PALM) / np.linalg.norm(F_PALM) * .034) * [s, 1, 1]; return (o, *(np.array(M @ q) for q in (ex, ey, ez)))


def arma(t, n, f, lado, marco, caja, mat, h=.0052, marcas=None, th=None):
    """Pieza definida en el marco del arma: f(q) con q = (x, y a lo largo de la cana, z)."""
    lo, hi = zip(*caja); ob, q = P.mesh_from(f'{t.pre}_{n}', f, lo, hi, h); v = q @ np.array(marco[1:]) + marco[0]; ob.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); ob.data.update()
    for a in ('filo', 'raya', 'junta', 'canal'): P.attr(ob, a, (marcas or {}).get(a, lambda q: -np.ones(len(q)))(q))
    return t._pon(ob, mat, {f'mano.{lado}': 1}, t.th if th is None else th)


def ancla(t, mat, claro, luz_, pose, lado='L'):
    """El arma: un ancla que se planta como baston."""
    ma = empuna(t.rig, lado, pose, (.0, .0, 1), (1, -.55, 0)); y0 = -1.02
    def cuerpo(q):
        x, y, z = q[..., 0], q[..., 1], q[..., 2]; cana = np.maximum(np.hypot(x, z) - .017, ab(y + .30) - .72); ar = np.hypot(np.hypot(x, y - .49) - .066, z) - .015; m = np.stack([ab(x), y - y0, z], -1)
        br = curva(m, [(0, -.03, 0), (.12, -.005, 0), (.215, .075, 0), (.255, .19, 0)], .036, .016); ce = np.maximum(ab(y - .36) - .020, np.maximum(ab(x) - .125, ab(z) - .020)); ma_ = ell(m, (0, -.01, 0), (.062, .070, .040)); po = np.minimum(ell(q, (.125, .36, 0), (.028,) * 3), ell(q, (-.125, .36, 0), (.028,) * 3))
        return mn(cana, ar, smin(br, ma_, .02), ce, po)
    arma(t, 'ancla', cuerpo, lado, ma, ((-.30, .30), (y0 - .10, .59), (-.06, .06)), mat, marcas=dict(canal=lambda q: .0060 - ab(q[:, 0]) - 9 * (ab(q[:, 1] + .41) > .44)))
    for s in (1, -1): arma(t, f'una{s}', lambda q, s=s: hoja(np.stack([q[..., 0] * s, q[..., 1] - y0, q[..., 2]], -1), [(.175, .135, 0), (.290, .345, 0), (.345, .095, 0)], .020, .003, .035)[0], lado, ma, (tuple(sorted((.15 * s, .37 * s))), (y0 + .05, y0 + .38), (-.04, .04)), claro, .0040, dict(filo=lambda q: q[:, 0] * 0 - 1))
    arma(t, 'gema', lambda q: ell(q, (0, y0 - .01, 0), (.024, .036, .050)), lado, ma, ((-.04, .04), (y0 - .07, y0 + .05), (-.07, .07)), P.solid(t.pre + '_gema', lin(*luz_)), .004)


def tiburon_armadura(rig, etapa, buff=.7):
    c = Humano(buff); nova = etapa == 'supernova'; lz = LUZ_N if nova else LUZ_T; m, cl, hu = placas(lz, NOVA if nova else AZUL, NOVA2 if nova else AZUL2, 'tb'); di = metal('tb_diente', COLMILLO, [('raya', (60, 50, 80))]); t = Taller(rig, c, 'tb', m, .0030); I = A3(-1, 1, 1); out = -np.array(F_PALM) / np.linalg.norm(F_PALM); todo = etapa != 'chispa'; PE = {'pecho': 1}
    if nova:
        _p = t.placa
        def placa(n, *a, **k):
            if k.get('mat') is not di: q = dict(k.get('marcas') or {}); c0 = q.get('canal'); q['canal'] = lambda v: np.maximum(grietas(v), c0(v) + .0016 if c0 else -1); q.pop('junta', None); k['marcas'] = q
            return _p(n, *a, **k)
        t.placa = placa
    no = lambda v: -np.ones(len(v)); fy = -.172 - .022 * buff
    # ---- brazo derecho: lo primero que despierta
    lados = todo; ref = (lambda p: p) if todo else (lambda p: p * I); caj = lambda lo, hi: (lo, hi) if todo else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])); h_ = lambda s: s if todo else s.replace('*', 'R')
    ga = lambda v: (lambda x, a: mx(.0024 - ab(x - .42) * .27, .0024 - ab(x - .66) * .27, np.where((x > .16) & (x < .92), .0036 - ab(a), -1)))(tr(ref(v), EL, WR), (ref(v) - EL) @ F_ACROSS)
    t.placa('brazal', lambda p: cap(ref(p), EL, WR, c.ra[0] + .008, c.ra[1] + .004), lambda p: (lambda q: np.maximum(.10 - .22 * np.clip((q - EL) @ out / .07, -1, 1) - tr(q, EL, WR), tr(q, EL, WR) - .98) * .27)(ref(p)), caj((.22, -.16, .90), (.70, .16, 1.42)), {h_('antebrazo.*'): 1}, g=.014, borde=.008, lados=lados, marcas=dict(canal=ga, junta=lambda v: (lambda x: mx(.0022 - ab(x - .42) * .27, .0022 - ab(x - .66) * .27))(tr(ref(v), EL, WR))))
    b0, b1 = EL + (WR - EL) * .10 + out * .074, EL + (WR - EL) * .84 + out * .070; pts = [(tuple(b1), None), (tuple(b0), tuple(b0 + out * .05 + (WR - EL) * .02)), (tuple(b0 + out * .165 - (WR - EL) * .22), tuple(b0 + out * .135 + (WR - EL) * .42))]; sg = 1 if todo else -1
    aleta(t, 'filo_brazo', [(tuple(np.array(p) * [sg, 1, 1]), None if q is None else tuple(np.array(q) * [sg, 1, 1])) for p, q in pts], .010, {h_('antebrazo.*'): 1}, cl, todo)
    # guantelete: solo el dorso, los dedos quedan libres
    t.placa('dorso', lambda p: P.sdf_hand(ref(p)), lambda p: (lambda q: mx((tr(q, EL, WR) - 1.36) * .27, (.98 - tr(q, EL, WR)) * .27, -((q - WR) @ out) + .002))(ref(p)), caj((.48, -.12, .78), (.74, .12, 1.05)), {h_('mano.*'): 1}, h=.0032, g=.009, borde=.004, lados=lados)
    # ---- hombrera derecha: morro de tiburon con dientes; izquierda: tres laminas
    S0 = A3(.222, .012, 1.392); n = A3(.80, 0, -.60); hw = {'hombro.R': .55, 'brazo.R': .45}
    mo = lambda p: smin(ell(p * I, S0 + A3(.030, 0, .010), (.140, .136, .104)), cap(p * I, S0 + A3(.060, 0, .020), S0 + A3(.215, 0, .012), .078, .034), .05); rim = lambda p: S0[2] - .026 - .10 * np.clip((p * I)[..., 0] - .30, 0, .2)
    oj = lambda v: 1 - ((((v * I)[:, 0] - .318) / .030)**2 + ((v[:, 2] - 1.424 + .35 * ((v * I)[:, 0] - .318)) / .010)**2)
    t.placa('morro', mo, lambda p: np.maximum(rim(p) - p[..., 2], .118 - (p * I)[..., 0] - .5 * np.clip(p[..., 2] - 1.45, 0, 1)), ((-.52, -.17, 1.28), (-.09, .19, 1.56)), hw, h=.0036, g=.012, borde=.009, marcas=dict(canal=lambda v: oj(v) * .01, junta=lambda v: mx(np.where(oj(v) > -.9, .002, -1), np.max([.0026 - ab((v * I)[:, 0] - .236 + .020 * i + .5 * (v[:, 2] - 1.43)) - 9 * (ab(v[:, 1] - .012) < .07) for i in range(3)], 0))))
    def muelas(p):
        q = p * I; d = 9.
        for a in np.linspace(-1.75, 1.75, 11): c_, s_ = math.cos(a), math.sin(a); x = .252 + (.150 + .035 * max(0, c_)**6) * c_ * (1 if c_ > 0 else .5); y = .012 + .112 * s_ * (1 - .45 * max(0, c_)**2); z = S0[2] - .020 - .10 * np.clip(x - .30, 0, .2); d = np.minimum(d, cap(q, (x, y, z), (x - .012 * c_, y - .010 * s_, z - .062), .019, .0025))
        return d
    t.suelta('muelas', muelas, ((-.48, -.15, 1.24), (-.12, .17, 1.41)), hw, di, .0034)
    aleta(t, 'morro_a', [((-.170, .020, 1.485), None), ((-.345, .020, 1.470), (-.325, .020, 1.62)), ((-.175, .030, 1.675 + .05 * nova), (-.225, .025, 1.55))], .010, hw, cl)
    if not todo: y = np.linspace(-.30, 0, 1500); y0 = y[np.argmax(P.sdf_body(np.stack([y * 0, y, y * 0 + 1.262], -1), buff) < 0)]; estrella(t, (0, y0 - .002, 1.262), .046, lz, hu, PE, .010); return t
    hl = {'hombro.L': .55, 'brazo.L': .45}
    for i, (k, e, w) in enumerate(((.012, .118, 0), (.058, .110, .016), (.104, .100, .030))):
        t.placa(f'lamina{i}', lambda p, i=i, e=e: ell(p, S0 + n * .030 * i, (e + .020, e + .016, e)), lambda p, k=k, w=w, i=i: np.maximum(np.maximum((p - S0) @ n - k - .012 * np.cos((p[..., 1] - .012) * 26), .124 + .02 * i - p[..., 0]), 1.28 - .05 * i - p[..., 2]), ((.09, -.17, 1.14), (.46, .19, 1.56)), hl, h=.0040, g=.012 - .001 * i, borde=.009, marcas=dict(canal=lambda v: .0032 - ab(v[:, 1] - .012), junta=no))
    # ---- torso
    ce = A3(0, 0, 1.262); esc = lambda v: np.where((ab(v[:, 0]) > .062) & (v[:, 1] < .03) & (v[:, 2] > 1.16), escamas(ab(v[:, 0]) - .062, v[:, 2], .058, .042), -1)
    ray = lambda v: np.where(v[:, 1] < 0, mx(.0036 - ab(v[:, 0]) - 9 * (v[:, 2] > 1.21), .0036 - ab(v[:, 2] - 1.262 - .62 * (ab(v[:, 0]) - .05)) - 9 * (ab(v[:, 0]) < .05), .0030 - ab(v[:, 2] - 1.262 + .52 * (ab(v[:, 0]) - .05)) - 9 * (ab(v[:, 0]) < .05)), -1)
    t.placa('peto', c.torso, lambda p: mx(np.interp(ang(p), [0, .35, .9, 1.6, 3.15], [1.085, 1.115, 1.150, 1.130, 1.100]) - p[..., 2], .098 - np.hypot(p[..., 0], p[..., 1] - .012) - np.clip(1.40 - p[..., 2], 0, 9) * 1.6, (ab(p[..., 0]) - np.interp(p[..., 2], [1.10, 1.22, 1.30, 1.40], [.260, .216, .190, .180])) * .9), ((-.29, -.24, 1.04), (.29, .23, 1.46)), ['pecho', 'torso'], h=.0042, g=.018, borde=.011, alto=.005, marcas=dict(canal=ray, junta=esc))
    estrella(t, (0, fy - .010, 1.262), .056, lz, hu, PE, .020)
    for i, z in enumerate((1.112, 1.054, .996)): t.placa(f'abd{i}', c.torso, lambda p, z=z: np.maximum(ab(p[..., 2] - z - .018 * np.cos(ang(p) * 2.2)) - .034, -9.), ((-.26, -.23, z - .07), (.26, .22, z + .07)), ['pecho', 'torso', 'cadera'], g=.013 - .002 * i, borde=.007, mat=m if i % 2 == 0 else hu, marcas=dict(canal=lambda v, z=z: np.where((ang(v) > .85) & (ang(v) < 1.35), .0036 - ab(v[:, 2] - z - .3 * (ang(v) - 1.1) * .08), -1), junta=no))
    # gola con branquias de luz
    t.placa('gola', lambda p: np.hypot(np.hypot(p[..., 0], (p[..., 1] - .012) * 1.04) - .004, 0) - (.118 + .22 * (p[..., 2] - 1.40)), lambda p: np.maximum(1.372 - p[..., 2] - .03 * np.cos(ang(p)), p[..., 2] - 1.440 - .020 * np.cos(ang(p) + math.pi)), ((-.19, -.19, 1.33), (.19, .19, 1.49)), {'pecho': 1}, g=.012, borde=.007, marcas=dict(canal=lambda v: np.max([.0030 - ab(ab(v[:, 0]) - .062 - .020 * i + .3 * (v[:, 2] - 1.41)) for i in range(3)], 0) - 9 * (v[:, 1] > 0), junta=no))
    # ---- cadera: cinturon y faldones con borde de dientes
    t.placa('cinto', c.torso, lambda p: ab(p[..., 2] - .930 - .012 * np.cos(ang(p))) - .026, ((-.25, -.22, .87), (.25, .21, .99)), {'cadera': 1}, g=.016, borde=.007, mat=hu, marcas=dict(junta=no, canal=no)); estrella(t, (0, -.176, .942), .026, lz, cl, {'cadera': 1}, .010)
    hip = lambda p: smin(ell(p, (.100, .010, .860), (.150, .146, .150)), cap(p, HP, KN, c.rm[0] + .014, c.rm[1] + .010), .05)
    t.placa('faldon', hip, lambda p: (lambda a: mx(p[..., 2] - .900, np.interp(a, [-1.4, -.5, .4, 1.5, 2.6], [.80, .735, .650, .625, .72]) + .030 * diente(a * 2.3) - p[..., 2], .035 - p[..., 0]))(np.arctan2(p[..., 0] - .10, -(p[..., 1] - .01))), ((.01, -.20, .56), (.31, .20, .94)), {'cadera': .45, 'muslo.*': .55}, h=.0040, g=.016, borde=.010, alto=.005, lados=True, marcas=dict(junta=lambda v: np.where(v[:, 2] > .70, escamas(np.arctan2(ab(v[:, 0]) - .10, -(v[:, 1] - .01)) * .14, v[:, 2], .062, .044), -1), canal=lambda v: -np.ones(len(v))))
    # ---- piernas
    pi_ = lambda p: cap(p, KN, AN, *c.rp); fr = lambda p: np.arctan2(p[..., 0] - .127, -(p[..., 1] - .005))
    t.placa('greba', pi_, lambda p: np.maximum(p[..., 2] - np.interp(ab(fr(p)), [0, 1.2, 3.15], [.500, .425, .385]), np.interp(ab(fr(p)), [0, 1.2, 3.15], [.120, .165, .20]) - p[..., 2]), ((.0, -.13, .12), (.26, .14, .53)), {'pierna.*': 1}, g=.015, borde=.009, lados=True, marcas=dict(canal=lambda v: np.where(v[:, 1] < 0, .0036 - ab(ab(v[:, 0]) - .127) - 9 * (v[:, 2] > .43), -1), junta=lambda v: mx(.0022 - ab(v[:, 2] - .335 - .05 * np.cos(fr(v * [np.sign(v[:, :1]), 1, 1] if 0 else np.c_[ab(v[:, 0]), v[:, 1:]]))), .0022 - ab(v[:, 2] - .245 - .05 * np.cos(fr(np.c_[ab(v[:, 0]), v[:, 1:]]))))))
    a = A3(.215, .030, .39); aleta(t, 'filo_pierna', [(tuple(a), None), (tuple(a + [.000, .010, -.20]), tuple(a + [.090, .05, -.10])), (tuple(a + [.105, .070, .035]), tuple(a + [.040, .03, .000]))], .010, {'pierna.*': 1}, cl, True)
    t.placa('rodilla', lambda p: smin(cap(p, HP, KN, *c.rm), cap(p, KN, AN, *c.rp), .03), lambda p: np.maximum(np.hypot(p[..., 0] - KN[0], (p[..., 2] - KN[2] - .040) *   .72) - .084 + .020 * ab(np.sin(2.5 * np.arctan2(p[..., 0] - KN[0], p[..., 2] - KN[2]))), p[..., 1] + .02), ((.01, -.20, .36), (.25, .05, .68)), {'pierna.*': .5, 'muslo.*': .5}, g=.020, borde=.008, lados=True, mat=cl, marcas=dict(junta=no, canal=no))
    # chanclas blindadas: tira de placas y punta con dientes
    t.placa('chancla', lambda p: P.sdf_strap(p), lambda p: 0 * p[..., 0] - 1, ((.02, -.30, .0), (.27, .10, .16)), {'pie.*': 1}, h=.0036, g=.011, borde=.004, lados=True, marcas=dict(canal=lambda v: .0040 - ab(ab(v[:, 0]) - .145), junta=no)); t.placa('suela', lambda p: P.sdf_sole(p), lambda p: 0 * p[..., 0] - 1, ((.01, -.33, -.03), (.28, .14, .09)), {'pie.*': 1}, h=.0040, g=.007, borde=.004, lados=True, mat=hu, marcas=dict(canal=lambda v: -np.ones(len(v)), junta=no))
    # ---- capucha: casco por fuera con los colmillos a la vista
    t.placa('casco', HO, lambda p: mx(np.minimum(-P.mouth_cut(p) + .012, 1.716 - p[..., 2]), 1.555 + .18 * np.clip(-p[..., 1], -.2, .3) - p[..., 2], ab(p[..., 0]) * .0 - 1), ((-.21, -.38, 1.42), (.21, .27, 1.92)), {'cabeza': 1}, h=.0044, g=.012, borde=.010, alto=.005, marcas=dict(canal=lambda v: np.where(v[:, 2] > 1.66, .0036 - ab(v[:, 0]), -1), junta=lambda v: np.where((v[:, 1] > -.02) & (ab(v[:, 0]) > .02), escamas(np.arctan2(v[:, 0], v[:, 2] - 1.62) * .15, v[:, 1], .070, .050), -1)))
    aleta(t, 'dorsal', [((0, -.060, 1.790), None), ((0, .200, 1.670), (0, .19, 1.83)), ((0, .300 + .04 * nova, 2.000 + .08 * nova), (0, .080, 1.985))], .014, {'cabeza': 1}, cl, False)
    aleta(t, 'dorso_a', [((0, .150, 1.370), None), ((0, .150, 1.040), (0, .26, 1.09)), ((0, .430 + .05 * nova, 1.060), (0, .350, 1.330))], .016, {'pecho': 1}, cl, False)
    ancla(t, hu, cl, lz, HEROE)
    if nova:                                                # cristales de luz que revientan la armadura desde dentro
        ml = P.solid('tb_nova', lin(220, 255, 255)); g = np.random.default_rng(4)
        for i, (p, d, l, h) in enumerate([((s * .17, .13, 1.40 - .07 * j), (s * (.80 + .1 * j), .30, .95 - .46 * j), .56 - .08 * j, 'pecho') for s in (-1, 1) for j in range(4)] + [((s * .175, -.10, .47), (s * .5, -.5, .9), .11, f'pierna.{q}') for s, q in ((1, 'L'), (-1, 'R'))]):
            p, d = np.array(p, float), np.array(d, float); d /= np.linalg.norm(d); a = np.cross(d, (0, 1, .1)); a /= np.linalg.norm(a); b = np.cross(d, a); w = l * .11; V = [p - d * .02] + [p + d * l * .32 + (a * math.cos(q) + b * math.sin(q) * .6) * w for q in np.arange(5) * 2 * math.pi / 5] + [p + d * l]; me = bpy.data.meshes.new('nv'); me.from_pydata([tuple(v) for v in V], [], [(0, 1 + (j + 1) % 5, 1 + j) for j in range(5)] + [(6, 1 + j, 1 + (j + 1) % 5) for j in range(5)]); ob = bpy.data.objects.new(f'tb_nova{i}', me); bpy.context.collection.objects.link(ob); t._pon(ob, ml if i % 3 else metal('tb_nova_c', ((255, 255, 255), (190, 246, 255), (120, 214, 240), (72, 160, 214)), cast=False), {h: 1}, .0030)
    return t


ETAPAS = dict(chispa=.35, caballero=.7, supernova=.9)
_c = TB.crea
def crea(tipo, tex, expr='decidido'):
    if tipo not in ETAPAS: return _c(tipo, tex, expr)
    rig = P.build(expr, ETAPAS[tipo], tex); return rig, tiburon_armadura(rig, tipo, ETAPAS[tipo])


HEROE = dict(dirs=D(brazo_L=(.85, -.10, -.60), antebrazo_L=(.55, -.70, .16), mano_L=(.55, -.70, .16), brazo_R=(-.62, .05, -.85), antebrazo_R=(-.22, -.42, -1), mano_R=(-.05, -.4, -1), muslo_L=(.24, -.10, -1), muslo_R=(-.24, .02, -1), pierna_L=(.08, .05, -1), pierna_R=(-.10, .06, -1), pie_L=(.25, -1, -.32), pie_R=(-.30, -1, -.32), cola1=(0, 1, -.25), cola2=(0, 1, .02)), curl=(1, .9))
EP = {'frente': (0, 0), 'tres': (34, 3), 'tresd': (-34, 3), 'lado': (90, 0), 'atras3': (214, 5)}

if __name__ == '__main__':
    out, tipo = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None); os.makedirs(out, exist_ok=True); tex = f'{out}/tex_{tipo}_{a[0] if a else "x"}'
    bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); rig, _ = crea(tipo, tex); print(tipo, 'modelo', round(time.time() - t0, 1), 's', flush=True); sc, cam = H.setup((R, R), 8); sc.cycles.use_light_tree = False
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
    for n in a:
        P.pose(rig, **HEROE); P.set_face('decidido', tex); az, el = EP.get(n, (-24, -3)); luz_sigue(az)
        if n == 'busto': H.shoot(sc, cam, az, el, 1.45, 1.05); sc.render.resolution_x = R
        else: H.shoot(sc, cam, az, el, 1.10, 2.62); sc.render.resolution_x = int(R * .92)
        sc.render.filepath = f'{os.path.abspath(out)}/{tipo}_{n}.png'; bpy.ops.render.render(write_still=True)
    print(tipo, 'listo', round(time.time() - t0, 1), 's', flush=True)
    if blend: P.pose(rig, **HEROE); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
