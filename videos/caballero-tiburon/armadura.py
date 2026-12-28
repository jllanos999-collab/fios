"""Taller de armaduras: placas de metal con filo en relieve sobre el cuerpo de cada personaje. Todo por SDF, con los huesos del protagonista."""
import os, sys, math
import numpy as np
import bpy
AQUI = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(AQUI, '..', d)) for d in ('entrenamiento-100-dias', '100-dias-rock-lee')]
import personaje as P, lee as L, arte as AR
from personaje import smin, ell, cap, box, SH, EL, WR, HP, KN, AN, ARM, F_PALM, F_ACROSS

lin = L.lin; mir = L.mir; U = (EL - SH) / np.linalg.norm(EL - SH); V = (AN - KN) / np.linalg.norm(AN - KN); T_ = (KN - HP) / np.linalg.norm(KN - HP)
smax = lambda a, b, k: -smin(-a, -b, k); A3 = lambda *q: np.array(q, float)
ang = lambda p, y0=.01: np.arctan2(np.abs(p[..., 0]), -(p[..., 1] - y0))                    # 0 al frente, pi atras
tr = lambda p, a, b: ((p - a) @ (b - a)) / ((b - a) @ (b - a))
sierra = lambda u: 1 - 2 * np.abs(u - np.floor(u) - .5)                                      # 0..1..0
diente = lambda u: np.clip(1.15 * sierra(u), 0, 1)


def hoja(p, pts, th, r=.004, filo=.05):
    """Aleta plana: poligono convexo en 3D (puntos en orden), gruesa al centro y afilada en el borde."""
    q = np.array(pts, float); o = q[0]; ex = q[1] - o; ex /= np.linalg.norm(ex); n = np.cross(ex, q[2] - o); n /= np.linalg.norm(n); ey = np.cross(n, ex)
    w = p - o; a, b, c = w @ ex, w @ ey, w @ n; t = np.c_[(q - o) @ ex, (q - o) @ ey]; ar = sum(t[i, 0] * t[(i + 1) % len(t), 1] - t[(i + 1) % len(t), 0] * t[i, 1] for i in range(len(t)))
    if ar < 0: t = t[::-1]
    d = np.full(a.shape, 9.); D = np.ones(a.shape, bool)
    for i in range(len(t)):
        u, v = t[i], t[(i + 1) % len(t)]; e = v - u; wx, wy = a - u[0], b - u[1]; k = np.clip((wx * e[0] + wy * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(wx - k * e[0], wy - k * e[1])); D &= e[0] * wy - e[1] * wx > 0
    d2 = np.where(D, -d, d); g = th * np.clip(-d2 / filo, .18, 1); return np.maximum(d2, (np.abs(c) - g) * .9) - r, -d2


def curva(p, pts, r0, r1, k=.004):
    """Cuerno o aleta redonda que sigue una curva y se afina."""
    q = np.array(pts, float); n = len(q) - 1; d = 9.
    for i in range(n): d = np.minimum(d, cap(p, q[i], q[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n)) if i == 0 else smin(d, cap(p, q[i], q[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n), k)
    return d


# ---------- metal ----------
def metal(name, c, capas=(), alma=None, brillo=(.93, .60), cast=True, cromo=None):
    """c: (brillo, luz, medio, sombra) sRGB. capas: [(atributo, 4 colores | 1 color plano)]. Cortes duros y un reflejo aparte, como el metal pintado del anime."""
    s = P.NT(name); g = s.n('ShaderNodeNewGeometry')
    def dot(v): d = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); s.l(g.outputs['Normal'], d.inputs[0]); d.inputs[1].default_value = v; return d.outputs['Value']
    from mathutils import Vector
    d = dot(P.LIGHT); e = dot(Vector((.62, -.55, .10)).normalized())
    if cast:
        r = s.n('ShaderNodeRaycast'); o = s.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); s.l(g.outputs['Normal'], o.inputs[0]); o.inputs[1].default_value = (.010,) * 3; s.l(g.outputs['Position'], o.inputs[2]); o2 = s.n('ShaderNodeVectorMath', operation='ADD'); s.l(o.outputs[0], o2.inputs[0]); o2.inputs[1].default_value = P.LIGHT * .035
        s.l(o2.outputs[0], r.inputs['Position']); r.inputs['Direction'].default_value = P.LIGHT; r.inputs['Length'].default_value = 1.2; d = s.val('SUBTRACT', d, s.val('MULTIPLY', r.outputs[0], .55))
    b = s.val('MULTIPLY', s.step(e, .86, .010), s.val('SUBTRACT', 1, s.step(e, .955, .010)))                       # segundo reflejo: una cinta en el lado de sombra
    def tono(c):
        if not isinstance(c[0], (tuple, list)): return lin(*c)
        c = [lin(*q) for q in c]; x = s.mix(s.step(d, -.12, .012), c[3], c[2]); x = s.mix(s.step(d, .34, .012), x, c[1]); x = s.mix(s.step(d, brillo[0], .008), x, c[0])
        for q0, q1, tn in cromo or (): x = s.mix(s.val('MULTIPLY', s.step(d, q0, .010), s.val('SUBTRACT', 1, s.step(d, q1, .010))), x, c[tn])
        return s.mix(s.val('MULTIPLY', b, brillo[1]), x, c[1])
    out = tono(c)
    for a, k in capas: t = s.n('ShaderNodeAttribute', attribute_name=a); out = s.mix(s.step(t.outputs['Fac'], .0006, .0004), out, tono(k))
    em = s.n('ShaderNodeEmission'); o = s.n('ShaderNodeOutputMaterial'); s.l(out, em.inputs[0]); s.l(em.outputs[0], o.inputs[0]); return s.m


BRONCE = ((255, 236, 206), (206, 142, 96), (160, 98, 66), (98, 56, 48)); ACERO = ((255, 255, 255), (196, 208, 222), (138, 152, 176), (78, 88, 116)); ORO = ((255, 252, 214), (248, 194, 58), (206, 128, 30), (124, 64, 30)); ORO2 = ((255, 255, 240), (255, 232, 148), (232, 178, 74), (164, 100, 40))
GEMA = ((255, 220, 214), (226, 44, 52), (164, 20, 40), (92, 10, 34)); GEMA_A = ((230, 250, 255), (60, 170, 236), (26, 104, 186), (16, 54, 116)); RAYA = (44, 26, 30); COLMILLO = ((255, 255, 255), (250, 246, 232), (214, 206, 196), (150, 140, 148))


# ---------- cuerpos sin arrugas, para calzar placas ----------
class Humano:
    """El mono de tiburon: acolchado. buff = musculo ganado."""
    def __init__(s, buff=0.): s.b = buff; s.rb = (.076 + .02 * buff, .066 + .012 * buff); s.ra = (.066, .062); s.rm = (.112, .098); s.rp = (.098, .098)
    def torso(s, p0):
        p = mir(p0); b = s.b; d = ell(p, (0, .010, 1.215), (.190 + .03 * b, .128 + .02 * b, .215)); d = smin(d, ell(p, (0, -.004, 1.030), (.176 - .02 * b, .146 - .03 * b, .190)), .07); d = smin(d, ell(p, (0, .008, .890), (.180, .142, .140)), .06)
        return smin(d, cap(p, (0, .02, 1.36), (.15, .015, 1.350), .070, .066 + .015 * b), .05)
class Atleta:
    """El cuerpo delgado (Lee): sirve para Seiya y Thanatos."""
    def __init__(s): s.rb = (.050, .040); s.ra = (.040, .032); s.rm = (.073, .052); s.rp = (.050, .038)
    def torso(s, p0):
        """Pecho de una sola pieza, plano y ancho."""
        p = mir(p0); d = ell(p, (0, .008, 1.255), (.142, .088, .165)); d = smin(d, ell(p, (0, .008, 1.065), (.102, .077, .160)), .07); d = smin(d, ell(p, (0, .008, .940), (.115, .088, .100)), .05)
        return smin(smin(d, cap(p, (0, .020, 1.365), (.145, .015, 1.345), .042, .042), .05), ell(p, (0, -.040, 1.300), (.122, .062, .078)), .035)


def _limb(c, k, a, b, r): return lambda p: cap(p, a, b, *r)


# ---------- armado ----------
class Taller:
    def __init__(s, rig, cuerpo, pre, mat, tinta=.0028): s.rig, s.c, s.pre, s.mat, s.th, s.obs = rig, cuerpo, pre, mat, tinta, []
    def _pon(s, ob, mat, pesos, th):
        for h, w in pesos.items(): ob.vertex_groups.new(name=h).add(range(len(ob.data.vertices)), w, 'REPLACE')
        ob.data.materials.append(mat); ob.parent = s.rig; ob.modifiers.new('rig', 'ARMATURE').object = s.rig; th and P.outline(ob, th); s.obs.append(ob); return ob
    def placa(s, n, base, reg, caja, pesos, h=.0042, g=.012, piso=.001, borde=.009, alto=.0035, mas=None, marcas=None, mat=None, suave=.004, lados=False, piel=False):
        """Cascara de `base` donde reg < 0, con filo de `borde`. mas(p) -> SDF que se le funde. marcas: {atributo: f(v)}. lados: hace la pareja izquierda/derecha."""
        def f(p):
            b = base(p); r = reg(p); t = g + alto * np.clip((r + borde) / (h * 1.1) + 1, 0, 1); d = smax(np.maximum(b - t, piso - b), r, suave)
            return smin(d, mas(p), .006) if mas else d
        out = []
        for k, sg in ((('L', 1), ('R', -1)) if lados else (('', 1),)):
            lo, hi = np.array(caja[0], float), np.array(caja[1], float)
            if sg < 0: lo, hi = np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])
            M = np.array([sg, 1, 1]); ob, v = AR.malla(f'{s.pre}_{n}{"." + k if k else ""}', (lambda p: f(p * M)), lo, hi, h, 1); v = v * M; r = reg(v); enc = base(v) < g + alto + .004 if mas else True
            P.attr(ob, 'filo', np.where(enc, r + borde, -1)); P.attr(ob, 'raya', np.where(enc, .0013 - np.abs(r + borde + .0016), -1))
            for a, q in (marcas or {}).items(): P.attr(ob, a, q(v))
            w = {x.replace('*', k): y for x, y in pesos.items()} if isinstance(pesos, dict) else None
            if w is None: P.set_weights(ob, v * M, [x.replace('*', k) for x in pesos]); w = {}
            out.append(s._pon(ob, mat or s.mat, w, s.th))
        return out
    def suelta(s, n, f, caja, pesos, mat, h=.004, marcas=None, lados=False, th=None):
        """Pieza maciza."""
        for k, sg in ((('L', 1), ('R', -1)) if lados else (('', 1),)):
            lo, hi = np.array(caja[0], float), np.array(caja[1], float)
            if sg < 0: lo, hi = np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])
            M = np.array([sg, 1, 1]); ob, v = P.mesh_from(f'{s.pre}_{n}{"." + k if k else ""}', (lambda p: f(p * M)), lo, hi, h); v = v * M
            for a in ('filo', 'raya'): (marcas or {}).get(a) is None and P.attr(ob, a, -np.ones(len(v)))
            for a, q in (marcas or {}).items(): P.attr(ob, a, q(v))
            s._pon(ob, mat, {x.replace('*', k): y for x, y in pesos.items()}, s.th if th is None else th)


def _curva_cerrada(pts, n):
    """Contorno por tramos: (punto, punto de control) -> curvas cuadraticas; sin control, recta."""
    o = []; m = len(pts)
    for i in range(m):
        a, c = pts[i]; b = pts[(i + 1) % m][0]; a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        o.append(a * (1 - t) + b * t if c is None else a * (1 - t)**2 + 2 * np.array(c, float) * t * (1 - t) + b * t**2)
    return np.vstack(o)


def aleta(t, n, pts, th, pesos, mat, lados=False, filo=.16, radios=0, k=10, nervio=None):
    """Aleta de metal con bisel: el contorno curvo, un filo claro y el lomo grueso. pts: [((x, y, z), control)]; el primer tramo es la raiz."""
    Q = _curva_cerrada(pts, k); m = len(Q); c = Q.mean(0) * .55 + Q[:k].mean(0) * .45; nr = np.zeros(3)
    for i in range(m): nr += np.cross(Q[i] - c, Q[(i + 1) % m] - c)
    nr /= np.linalg.norm(nr)
    for x, sg in ((('L', 1), ('R', -1)) if lados else (('', 1),)):
        S = [(1.0, 0.), (1 - filo * .92, .62), (1 - filo, .50), (.45, 1.), (.0, 1.05)]; V, F, fl, ra = [], [], [], []
        for cara_ in (1, -1):
            for e, g in S:
                for i in range(m): V.append((c + (Q[i] - c) * e + nr * cara_ * (th * g + (.0012 if e == 1 else 0))) * [sg, 1, 1]); fl.append(1 if e > 1 - filo else -1); ra.append(-1)
        w = len(S) * m
        for h in (0, 1):
            for j in range(len(S) - 1):
                for i in range(m): a = h * w + j * m; i2 = (i + 1) % m; F.append((a + i, a + i2, a + m + i2, a + m + i))
        for i in range(m): F.append((i, w + i, w + (i + 1) % m, (i + 1) % m))
        me = bpy.data.meshes.new(n); me.from_pydata([tuple(q) for q in V], [], F); ob = bpy.data.objects.new(f'{t.pre}_{n}{"." + x if x else ""}', me); bpy.context.collection.objects.link(ob)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        v = np.array([q.co for q in me.vertices]) * [sg, 1, 1]; e = np.array([_radio(q, c, Q) for q in v]); P.attr(ob, 'filo', np.where(e > 1 - filo * .96, 1, -1)); P.attr(ob, 'raya', -np.ones(len(v)))
        me.polygons.foreach_set('use_smooth', [False] * len(me.polygons)); t._pon(ob, mat, {q.replace('*', x): y for q, y in pesos.items()}, t.th)
        if radios:                                       # nervios de la aleta: de la raiz al borde
            V, F = [], []; alt = lambda e: th * np.interp(e, [0, .45, 1 - filo, 1 - filo * .92, 1], [1.05, 1.0, .50, .62, 0]); B = [Q[int(round(q)) % m] for q in np.linspace(k + (m - k) * .10, m - (m - k) * .10, radios)]; R0 = [Q[k - 1] * (1 - q) + Q[0] * q for q in np.linspace(.12, .88, radios)]
            for cara_ in (1, -1):
                for b, a in zip(B, R0):
                    b = c + (b - c) * (1 - filo * 1.35); u = np.linspace(.10, 1, 14); L_ = [a * (1 - q) + b * q for q in u]; d = np.cross(b - a, nr); d /= np.linalg.norm(d); k0 = len(V)
                    for i, q in enumerate(L_):
                        w = .0030 * math.sin(math.pi * (.10 + .85 * i / 13)); z = nr * cara_ * (alt(_radio(q, c, Q)) + .0026); V += [tuple((q + d * w + z) * [sg, 1, 1]), tuple((q - d * w + z) * [sg, 1, 1])]
                        if i: F.append((k0 + 2 * i - 2, k0 + 2 * i - 1, k0 + 2 * i + 1, k0 + 2 * i))
            me = bpy.data.meshes.new(n + '_n'); me.from_pydata(V, [], F); ob = bpy.data.objects.new(f'{t.pre}_{n}_n{x}', me); bpy.context.collection.objects.link(ob); t._pon(ob, P.solid('a_raya', lin(*(nervio or (120, 62, 28)))), {q.replace('*', x): y for q, y in pesos.items()}, 0)


def _radio(q, c, Q): d = Q - c; w = q - c; L_ = np.linalg.norm(w); return 0 if L_ < 1e-6 else float(np.max([L_ / np.linalg.norm(x) * (np.dot(x, w) / np.linalg.norm(x) / L_ > .9995) for x in d]))


def quita(rig, *ns):
    for o in list(rig.children):
        if o.name.split('.')[0] in ns: bpy.data.objects.remove(o)


# ---------- la armadura del Tiburon ----------
def tiburon(rig, oro=False, buff=0.):
    """Bronce: peto, hombreras, brazales, cinto, espinilleras y diadema; se queda con sus chanclas. Oro: placas dobles, yelmo entero, aletas de espalda y chanclas de oro."""
    c = Humano(buff); K = ORO if oro else BRONCE; F = ORO2 if oro else ACERO
    m = metal('a_oro' if oro else 'a_bronce', K, [('raya', RAYA), ('filo', F), ('surco', RAYA), ('blanco', COLMILLO), ('gema', GEMA_A if oro else GEMA)]); t = Taller(rig, c, 'tb', m); fl = metal('a_oro2' if oro else 'a_acero', F, [('surco', RAYA)])
    # peto: el borde de abajo es una mandibula
    def r_peto(p):
        a = ang(p); x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; bajo = np.interp(a, [0, .35, .9, 1.5, 2.2, 3.15], [1.085, 1.105, 1.150, 1.185, 1.165, 1.150] if oro else [1.125, 1.140, 1.175, 1.205, 1.195, 1.185])
        cuello = .128 - np.hypot(x, y - .005) - np.clip(1.335 - z, 0, 9) * 1.3; sisa = (x - np.interp(z, [1.15, 1.24, 1.32, 1.42], [.230, .185, .168, .150]) - .02 * c.b) * .9
        return np.maximum(np.maximum((bajo - z) * .9, cuello), sisa)
    bra = lambda v: np.max([.0034 - np.abs(np.abs(v[:, 0]) - (.105 + .020 * k) - .35 * (v[:, 2] - 1.26)) for k in range(3)], 0) - 10 * ((np.abs(v[:, 2] - 1.255 + .3 * (np.abs(v[:, 0]) - .12)) > .034) | (v[:, 1] > -.02))
    pec = lambda p: smin(c.torso(p), ell(p, (0, -.070 - .012 * c.b, 1.285), (.150, .078, .090)), .04)
    t.placa('peto', pec, r_peto, ((-.27, -.19, 1.06), (.27, .19, 1.43)), ['pecho', 'torso', 'cadera'], h=.0036, g=.015, marcas=dict(surco=bra))
    # colmillos del peto
    N = 11; aa = np.linspace(-1.12, 1.12, N)
    def colm(p):
        d = 9.
        for a in aa:
            z = np.interp(abs(a), [0, .35, .9, 1.5], [1.085, 1.105, 1.150, 1.185] if oro else [1.125, 1.140, 1.175, 1.205]); ra = 1 / math.hypot(math.sin(a) / (.196 + .02 * buff), math.cos(a) / (.158 if not oro else .156)); q = A3(math.sin(a) * ra, .008 - math.cos(a) * ra, z + .006); d = np.minimum(d, cap(p, q, q * [1.0, 1.0, 1] + [0, -.006, -.036], .0115, .0015))
        return d
    t.suelta('colmillos', colm, ((-.25, -.22, 1.03), (.25, .06, 1.24)), {'pecho': .5, 'torso': .5}, metal('a_colmillo', COLMILLO, cast=False), .0030)
    ge = lambda p: ell(p, (0, -.150 - .010 * c.b, 1.305), (.022, .016, .026)); t.suelta('gema', ge, ((-.03, -.18, 1.27), (.03, -.12, 1.34)), {'pecho': 1}, metal('a_gema', GEMA_A if oro else GEMA, cast=False, brillo=(.80, .3)), .0020, th=.0022)
    # hombreras
    S0 = A3(.212 + .012 * buff, .012, 1.372); n = A3(.78, 0, -.62)
    niveles = [(1.0, .030, .118), (.93, .078, .106), (.86, .120, .094)] if oro else [(1.0, .042, .112)]
    for i, (e, corte, R) in enumerate(niveles):
        b = lambda p, R=R, i=i: ell(p, S0 + n * .022 * i, (R + .010 * buff, R + .006, R - .012)); reg = lambda p, k=corte, i=i: np.maximum(np.maximum((p - S0) @ n - k - .010 * np.cos(ang(p - S0) * 2) * 0, .128 + .03 * i - p[..., 0]), 1.30 - .06 * i - p[..., 2] - .10 * np.abs(p[..., 1]))
        q = [(.150, .02, 1.435), (.300, .02, 1.420), (.370, .10, 1.560)] if oro else [(.180, .015, 1.440), (.285, .015, 1.420), (.300, .085, 1.505)]
        t.placa(f'hombro{i}', b, reg, ((.10, -.15, 1.16), (.42, .16, 1.60)), {'hombro.*': .55, 'brazo.*': .45}, g=.010, borde=.011, lados=True)
    q = [((.165, .020, 1.415), None), ((.335, .020, 1.400), (.345, .040, 1.500)), ((.400, .120, 1.610), (.250, .070, 1.550))] if oro else [((.180, .015, 1.430), None), ((.300, .015, 1.420), (.300, .030, 1.480)), ((.335, .085, 1.555), (.225, .050, 1.510))]; aleta(t, 'hombro_f', q, .012, {'hombro.*': .55, 'brazo.*': .45}, m, True)
    # brazales con aleta
    fa = lambda p: cap(p, EL, WR, c.ra[0] + .004, c.ra[1] - .006); out = -F_PALM
    pt = lambda a, d, y=0.: EL + (WR - EL) * a + out * d + A3(0, y, 0)
    reg = lambda p: np.maximum(.10 - tr(p, EL, WR) - .10 * np.clip((p - EL) @ out / .07, -1, 1), tr(p, EL, WR) - (.90 + .05 * np.clip((p - EL) @ out / .07, -1, 1))) * .27
    ale = [(pt(.82, .050), None), (pt(.06, .050), pt(-.12, .075)), (pt(-.46 if oro else -.26, .205 if oro else .160), pt(.30, .175 if oro else .135))]; aleta(t, 'brazal_f', ale, .010, {'antebrazo.*': 1}, m, True)
    t.placa('brazal', fa, reg, ((.24, -.14, .92), (.66, .14, 1.36)), {'antebrazo.*': 1}, g=.011, lados=True, marcas=dict(surco=lambda v: np.max([.0034 - np.abs(tr(v, EL, WR) - q) * .27 for q in (.36, .46, .56)], 0) - 10 * ((v - EL) @ out < .052) - 10 * ((v - EL) @ out > .082)))
    # cinto
    zb, za = (.905, .985)
    r_cin = lambda p: np.maximum(np.interp(ang(p), [0, .30, .8, 3.15], [.880, .905, .925, .930]) - p[..., 2], p[..., 2] - np.interp(ang(p), [0, .5, 3.15], [.995, .990, .985]))
    t.placa('cinto', c.torso, r_cin, ((-.24, -.21, .85), (.24, .20, 1.02)), {'cadera': 1}, g=.014)
    f = lambda p: np.minimum.reduce([ell(p, (0, -.162, .945), (.040, .018, .034))] + [cap(p, (s_ * x, -.172, .930), (s_ * x * .9, -.178, .930 - l), .0085, .0012) for s_ in (-1, 1) for x, l in ((.010, .040), (.029, .030))]); t.suelta('hebilla', f, ((-.05, -.20, .87), (.05, -.13, .99)), {'cadera': 1}, fl, .0024)
    if oro:                                              # faldar: placas que caen del cinto
        for i, (a0, w, zb) in enumerate(((.0, .17, .770), (.62, .22, .735), (1.28, .27, .715), (2.05, .33, .730))):
            b = lambda p: c.torso(p * [1, 1, 0] + A3(0, 0, .93)) - .010 - .30 * (.95 - p[..., 2]); reg = lambda p, a0=a0, w=w, zb=zb: np.maximum(np.maximum((np.abs((np.arctan2(p[..., 0], -(p[..., 1] - .01)) if a0 else ang(p)) - a0) - w * (1 - .55 * np.clip((.86 - p[..., 2]) / (.86 - zb), 0, 1)**2)) * .17, zb - p[..., 2]), p[..., 2] - .915)
            t.placa(f'falda{i}', b, reg, ((-.05 if not a0 else .0, -.33, .69), (.36, .33, .94)) if a0 else ((-.10, -.33, .72), (.10, -.10, .94)), {'cadera': .62, 'muslo.*': .38} if a0 else {'cadera': 1}, g=.009, lados=bool(a0), borde=.008)
    # piernas
    pp = lambda p: cap(p, KN, AN, c.rp[0] + .003, c.rp[1] - .012); fr = lambda p: np.clip(-(p[..., 1] - .01) / .09, -1, 1)
    reg = lambda p: np.maximum((.02 if oro else .10) - tr(p, KN, AN) - .13 * fr(p), tr(p, KN, AN) - .80 - .04 * fr(p)) * .37
    ap = [((.137, .080, .20), None), ((.135, .080, .42), (.138, .110, .47)), ((.150, .235 if oro else .180, .52 if oro else .46), (.146, .205 if oro else .160, .33))]; aleta(t, 'greba_f', ap, .009, {'pierna.*': 1}, m, True)
    t.placa('greba', pp, reg, ((.00, -.16, .13), (.26, .26, .57)), {'pierna.*': 1}, g=.012, lados=True, marcas=dict(surco=lambda v: np.max([.0034 - np.abs(v[:, 2] - q + .25 * np.abs(v[:, 0] - .127)) for q in (.36, .325, .29)], 0) - 10 * (v[:, 1] > -.05)))
    t.suelta('rodilla', lambda p: smin(ell(p, KN + A3(0, -.080, .005), (.058, .040, .062)), cap(p, KN + A3(0, -.100, .03), KN + A3(0, -.118, .115 if oro else .090), .022, .003), .02), ((.04, -.18, .40), (.21, -.02, .63)), {'pierna.*': .6, 'muslo.*': .4}, fl, .0034, lados=True)
    if oro:
        mu = lambda p: cap(p, HP, KN, c.rm[0] + .003, c.rm[1]); reg = lambda p: np.maximum(np.maximum(.36 - tr(p, HP, KN), tr(p, HP, KN) - .80 + .06 * fr(p)) * .39, (.035 - p[..., 0]))
        t.placa('muslera', mu, reg, ((.00, -.16, .54), (.27, .16, .78)), {'muslo.*': 1}, g=.010, lados=True)
        for o in rig.children:
            if o.name.startswith(('suela', 'tira')): o.data.materials[0] = metal('a_chancla', ORO, cast=False)
        t.suelta('empeine', lambda p: np.maximum(P.sdf_sock(p) - .016, np.maximum(np.maximum(-(P.sdf_sock(p) - .001), .070 - p[..., 2]), p[..., 1] + .010)), ((.06, -.20, .05), (.21, .02, .19)), {'pie.*': 1}, m, .0032, lados=True)
    # la aleta de tela de la espalda cede su lugar a una de metal
    import bmesh
    for o in rig.children:
        if o.name.startswith('aletas'): b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > .985], context='VERTS'); b.to_mesh(o.data); b.free()
    if not oro: aleta(t, 'dorsal', [((0, .135, 1.330), None), ((0, .130, 1.150), (0, .190, 1.180)), ((0, .330, 1.170), (0, .270, 1.330))], .013, {'pecho': 1}, m)
    # cabeza
    from personaje import hood_outer, mouth_cut
    al = lambda p: np.abs(p[..., 0]); top = P.MZ + P.MT
    def boca(p): d = mouth_cut(p); return np.where(p[..., 2] > top - .012, np.maximum(np.hypot(p[..., 0], p[..., 2] - top + .012) - .004, d), d)
    if oro:
        reg = lambda p: np.maximum(np.maximum(-boca(p) + .012, 1.452 + .20 * np.clip(-p[..., 1], 0, 1) - p[..., 2]), -9)
        ojo = lambda v: .0195 - np.hypot((v[:, 1] + .125 + .25 * (v[:, 2] - 1.79)) * .85, (v[:, 2] - 1.790) * 1.5); gi = lambda v: np.max([.0026 - np.abs(v[:, 1] - (.070 + .030 * k) - .25 * (v[:, 2] - 1.56)) for k in range(3)], 0) - 10 * ((np.abs(v[:, 2] - 1.565) > .036) | (np.abs(v[:, 0]) < .06))
        t.placa('yelmo', hood_outer, reg, ((-.20, -.37, 1.42), (.20, .24, 1.92)), {'cabeza': 1}, h=.0040, g=.011, borde=.010, marcas=dict(gema=lambda v: ojo(v) - 10 * (np.abs(v[:, 0]) < .05), surco=lambda v: np.maximum(gi(v), np.minimum(.0030 - np.abs(ojo(v)), 1) - 10 * (np.abs(v[:, 0]) < .05))))
        quita(rig, 'ojos_tib', 'brillo_tib')
        aleta(t, 'cresta', [((0, -.110, 1.785), None), ((0, .150, 1.735), (0, .190, 1.900)), ((0, .330, 2.060), (0, .080, 2.020))], .014, {'cabeza': 1}, m)
        aleta(t, 'sien', [((.140, -.030, 1.720), None), ((.145, .080, 1.590), (.190, .130, 1.680)), ((.275, .235, 1.840), (.175, .050, 1.800))], .010, {'cabeza': 1}, m, True)
        # aletas pectorales a la espalda: sus alas
        aleta(t, 'ala', [((.050, .150, 1.350), None), ((.105, .150, 1.150), (.330, .230, 1.250)), ((.900, .440, 1.700), (.400, .270, 1.860))], .017, {'pecho': 1}, m, True, .12, k=18)
        aleta(t, 'ala2', [((.055, .155, 1.200), None), ((.090, .150, 1.060), (.250, .210, 1.070)), ((.640, .370, 1.200), (.340, .240, 1.400))], .013, {'pecho': 1}, m, True, .14, k=16)
        t.suelta('mochila', lambda p: ell(mir(p), (.070, .150, 1.215), (.052, .036, .125)), ((-.13, .10, 1.07), (.13, .20, 1.36)), {'pecho': 1}, fl, .0040)
    else:
        def reg(p):                                      # diadema: punta en el hocico y bandas que bajan por las sienes
            x, y, z = al(p), p[..., 1], p[..., 2]; nariz = np.maximum(np.maximum(x - np.interp(y, [-.24, -.16, -.03, .08], [.012, .030, .046, .030]), -.245 - y), np.maximum(y - .10, 1.70 - z)); banda = np.maximum(np.maximum(np.abs(y - .040 + .55 * (1.80 - z)) - .021, 1.560 - z), .02 - x); return np.minimum(nariz, banda)
        t.placa('diadema', hood_outer, reg, ((-.19, -.30, 1.53), (.19, .16, 1.88)), {'cabeza': 1}, h=.0036, g=.010, borde=.0065)
        aleta(t, 'cresta', [((0, -.040, 1.785), None), ((0, .110, 1.770), (0, .130, 1.850)), ((0, .215, 1.950), (0, .060, 1.930))], .011, {'cabeza': 1}, fl)
    return t


# ---------- laminas curvas con adornos ----------
def _cat(P_, v):
    """Curva suave por los puntos dados, evaluada en v (0-1)."""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    q = np.array(P_, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return (CubicSpline if len(q) > 2 else PchipInterpolator)(d / d[-1], q)(v)


def tira(C, W, lat=None, comba=.12, frente=(0, -1, 0)):
    """Superficie que sigue la curva C con ancho W (interpolado). lat: direccion del ancho, fija, por tramos o perpendicular a la curva."""
    from scipy.interpolate import PchipInterpolator
    w = PchipInterpolator(np.linspace(0, 1, len(W)) if not isinstance(W, dict) else list(W), list(W.values()) if isinstance(W, dict) else W)
    def S(u, v):
        c = _cat(C, v); t = _cat(C, np.clip(v + .01, 0, 1)) - _cat(C, np.clip(v - .01, 0, 1)); t /= np.linalg.norm(t, axis=-1)[..., None]
        if lat is None: l = np.cross(t, A3(*frente))
        else: a = np.array(lat, float); l = a * np.ones_like(t) if a.ndim == 1 else a[0] * (1 - v[..., None]) + a[1] * v[..., None]
        l /= np.linalg.norm(l, axis=-1)[..., None]; n = np.cross(l, t); n *= np.sign((n @ A3(*frente)) + 1e-9)[..., None]; W_ = np.maximum(w(v), .001)[..., None]; k = (2 * u - 1)[..., None]
        return c + l * W_ * k / 2 + n * comba * W_ * (1 - k**2)
    return S


def voluta(u0, v0, r, a0, giros, asp=1., m=26, cola=None):
    """Espiral en (u, v); asp = ancho / largo de la pieza. cola: punto desde el que llega el trazo."""
    q = np.linspace(0, 1, m); a = a0 + giros * 2 * math.pi * q; R = r * (1 - .86 * q); P_ = np.c_[u0 + R * np.cos(a), v0 + R * np.sin(a) * asp]
    if cola is not None: h = np.linspace(0, 1, 14, endpoint=False)[:, None]; c = np.array(cola, float); t = P_[0] - P_[1]; t = P_[0] + t / np.linalg.norm(t / [1, asp]) * .22; P_ = np.vstack([c * (1 - h)**2 + 2 * t * h * (1 - h) + P_[0] * h * h, P_])
    return P_


def manto(t, n, S, pesos, mat, th=.006, filo=.010, alto=.0025, adornos=(), lados=False, nu=40, nv=90, bordes=(1, 1, 1, 1), lomo=0):
    """Lamina gruesa S(u, v) con filo en relieve y adornos incrustados [(puntos uv, ancho)]. bordes: cuales llevan filo (u0, u1, v0, v1)."""
    import bmesh
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); X = S(u, v); gu = np.gradient(X, axis=0); gv = np.gradient(X, axis=1); N = np.cross(gu, gv); N /= np.maximum(np.linalg.norm(N, axis=-1), 1e-9)[..., None]
    ac = lambda D, e: np.concatenate([np.zeros_like(np.take(D, [0], e)), np.cumsum(D, e)], e); su = ac(np.linalg.norm(np.diff(X, axis=0), axis=-1), 0); sv = ac(np.linalg.norm(np.diff(X, axis=1), axis=-1), 1)
    B = [su, su[-1:] - su, sv, sv[:, -1:] - sv]; d = np.min([b if k else b * 0 + 9 for b, k in zip(B, bordes)], 0); fi = filo - d; ad = np.full(d.shape, -1.)
    from scipy.spatial import cKDTree
    for pts, w in adornos:
        q = _cat(pts, np.linspace(0, 1, 40)) if len(pts) < 8 else np.array(pts, float); f = np.linspace(0, 1, 90); g = np.linspace(0, 1, len(q)); q = np.c_[np.interp(f, g, q[:, 0]), np.interp(f, g, q[:, 1])]; L3 = S(np.clip(q[:, 0], 0, 1), np.clip(q[:, 1], 0, 1)); D, I_ = cKDTree(L3).query(X.reshape(-1, 3)); ad = np.maximum(ad, (w * (.12 + .88 * np.sin(np.pi * np.clip(f, .02, .98))**.8)[I_] - D).reshape(d.shape))
    if lomo: ra = lomo - np.abs(su - su[-1:] / 2)
    else: ra = .0014 - np.abs(fi + .0018)
    g = th / 2 * np.clip(d / .006 + .25, .25, 1) + alto * np.clip(fi / .003 + 1, 0, 1) + .0012 * np.clip(ad / .002 + 1, 0, 1); I = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1); M = I.size
    a, b, c, e = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); F = np.r_[np.c_[a, b, c, e], np.c_[e, c, b, a] + M]; an = np.r_[I[:, 0], I[-1, 1:], I[-2::-1, -1], I[0, -2:0:-1]]; k = np.roll(an, -1); F = np.r_[F, np.c_[an + M, k + M, k, an]]
    for x, sg in ((('L', 1), ('R', -1)) if lados else (('', 1),)):
        V = np.r_[(X + N * g[..., None]).reshape(-1, 3), (X - N * g[..., None]).reshape(-1, 3)] * [sg, 1, 1]; me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F.tolist()); ob = bpy.data.objects.new(f'{t.pre}_{n}{"." + x if x else ""}', me); bpy.context.collection.objects.link(ob)
        for nom, val in (('filo', fi), ('raya', ra), ('adorno', ad)): P.attr(ob, nom, np.r_[val.ravel(), val.ravel()])
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); w = {q.replace('*', x): y for q, y in pesos.items()} if isinstance(pesos, dict) else {}
        if not w: P.set_weights(ob, np.array([q.co for q in me.vertices]), [q.replace('*', x) for q in pesos])
        t._pon(ob, mat, w, t.th)


# ---------- entrenamiento, batalla final, totem y caja ----------
CUERO = ((206, 150, 104), (150, 92, 58), (112, 64, 42), (70, 38, 30)); VENDA = ((255, 252, 240), (240, 230, 208), (206, 190, 168), (150, 132, 122))


def _vendas(t, n, lados, c, pasos=9):
    """Venda en espiral del antebrazo."""
    m = metal('a_venda', VENDA, [('surco', (128, 108, 98)), ('filo', VENDA)], brillo=(2, 0)); out = -F_PALM
    esp = lambda v: .0030 - np.abs(((tr(v, EL, WR) * pasos + .5 * np.arctan2((v - EL) @ out, (v - EL) @ F_ACROSS) / math.pi) % 1) - .5) * .03
    t.placa(n, lambda p: cap(p, EL, WR, c.ra[0] + .006, c.ra[1] - .003), lambda p: np.maximum(.16 - tr(p, EL, WR), tr(p, EL, WR) - .93) * .27, ((.24, -.14, .92), (.66, .14, 1.36)), {'antebrazo.*': 1}, g=.006, borde=.003, alto=.001, lados=lados, mat=m, marcas=dict(surco=esp))


def aprendiz(rig, buff):
    """Equipo de aspirante: peto de cuero cruzado, una hombrera, vendas, cinturon y rodilleras remendadas."""
    c = Humano(buff); m = metal('a_cuero', CUERO, [('raya', RAYA), ('filo', ((224, 178, 128), (186, 128, 84), (140, 86, 56), (84, 48, 36))), ('surco', RAYA)], brillo=(2, 0)); t = Taller(rig, c, 'ap', m); ac = metal('a_acero', ACERO)
    banda = lambda p: np.abs((p[..., 0] - .02) * .72 + (p[..., 2] - 1.215) * .70) - .034
    t.placa('banda', c.torso, lambda p: np.maximum(banda(p), .98 - p[..., 2]), ((-.27, -.21, .96), (.27, .20, 1.44)), ['pecho', 'torso', 'cadera'], g=.010, borde=.007)
    t.suelta('hebilla_b', lambda p: ell(p, (.010, -.158 - .010 * buff, 1.215), (.026, .014, .026)), ((-.03, -.19, 1.17), (.05, -.12, 1.26)), {'pecho': 1}, ac, .0024)
    S0 = A3(.212 + .012 * buff, .012, 1.372); n = A3(.78, 0, -.62); I = A3(-1, 1, 1)
    for i, (k, R) in enumerate(((.030, .112), (.074, .100))):
        reg = lambda p, k=k, i=i: np.maximum(np.maximum((p * I - S0) @ n - k, .128 + .03 * i + p[..., 0]), 1.30 - .06 * i - p[..., 2]); t.placa(f'hombro{i}', lambda p, i=i, R=R: ell(p * I, S0 + n * .022 * i, (R + .01 * buff, R + .006, R - .012)), reg, ((-.42, -.15, 1.16), (-.10, .16, 1.56)), {'hombro.R': .55, 'brazo.R': .45}, g=.010, borde=.009)
    _vendas(t, 'venda', True, c)
    t.placa('cinto', c.torso, lambda p: np.maximum(.925 - p[..., 2], p[..., 2] - .975), ((-.24, -.21, .90), (.24, .20, 1.0)), {'cadera': 1}, g=.012, borde=.007)
    t.suelta('hebilla', lambda p: np.maximum(box(p, (0, -.168, .950), (.030, .010, .026), .006), -box(p, (0, -.17, .950), (.017, .03, .013), .003)), ((-.05, -.20, .90), (.05, -.13, 1.0)), {'cadera': 1}, ac, .0024)
    t.placa('rodillera', lambda p: smin(cap(p, HP, KN, *c.rm), cap(p, KN, AN, *c.rp), .03), lambda p: np.maximum(np.hypot(p[..., 0] - KN[0], (p[..., 2] - KN[2]) * .85) - .070, p[..., 1] + .02), ((.02, -.17, .38), (.24, .05, .62)), {'pierna.*': .5, 'muslo.*': .5}, g=.011, borde=.008, lados=True)
    return t


def batalla(rig, buff):
    """Asi llega a los Campos Eliseos: sin armadura, el mono rasgado, vendas y un solo brazal de bronce rajado."""
    from mathutils.bvhtree import BVHTree
    c = Humano(buff); m = metal('a_bronce', BRONCE, [('raya', RAYA), ('filo', ACERO), ('surco', RAYA)]); t = Taller(rig, c, 'ba', m); out = -F_PALM; _vendas(t, 'venda', True, c)
    gr = lambda v: np.max([.0030 - np.abs(tr(v, EL, WR) - .55 - k * .16 + .05 * np.sin(((v - EL) @ F_ACROSS) * 150 + k)) * .27 for k in (-1, .2, 1)], 0); I = A3(-1, 1, 1)
    reg = lambda p: np.maximum(.30 - tr(p * I, EL, WR) + .07 * sierra(((p * I - EL) @ F_ACROSS) * 16), tr(p * I, EL, WR) - .84 + .06 * sierra(((p * I - EL) @ out) * 15 + .3)) * .22
    t.placa('brazal', lambda p: cap(p * I, EL, WR, c.ra[0] + .010, c.ra[1] + .002), reg, ((-.66, -.14, .92), (-.24, .14, 1.36)), {'antebrazo.R': 1}, g=.011, marcas=dict(surco=lambda v: gr(v * I)))
    cu = max((o for o in rig.children if not o.name.startswith('ba_') and o.data.polygons and min(q.co.z for q in o.data.vertices) < .4 and max(q.co.z for q in o.data.vertices) > 1.2), key=lambda o: len(o.data.vertices)); bv = BVHTree.FromPolygons([v.co[:] for v in cu.data.vertices], [p.vertices[:] for p in cu.data.polygons])
    T = [([(-.10, -.4, 1.30), (-.02, -.4, 1.24), (.07, -.4, 1.20)], .030), ([(-.08, -.4, 1.24), (.00, -.4, 1.18), (.06, -.4, 1.14)], .024), ([(.09, -.4, 1.34), (.13, -.4, 1.29), (.15, -.4, 1.23)], .020), ([(.08, -.4, .74), (.12, -.4, .69), (.17, -.4, .66)], .034), ([(-.17, -.4, .62), (-.13, -.4, .56), (-.09, -.4, .53)], .028), ([(-.15, -.4, .82), (-.11, -.4, .79), (-.06, -.4, .78)], .022), ([(.10, -.4, .36), (.13, -.4, .33), (.16, -.4, .32)], .020)]
    for nom, k, col, dz in (('rasgado_t', 1.55, (34, 26, 38), 0), ('rasgado', 1., (150, 98, 72), .0120)):
        ob = AR.cintas(nom, [(p, (0, 1, 0), w * k) for p, w in T], bv); v = np.array([q.co for q in ob.data.vertices]); v[:, 1] -= dz + .001; ob.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); ob.data.update(); P.set_weights(ob, v, ['cadera', 'torso', 'pecho'] + [f'{b}.{s}' for b in ('muslo', 'pierna') for s in 'LR']); ob.data.materials.append(P.solid('a_' + nom, lin(*col))); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig
    return t


def _soporte(n):
    arm = bpy.data.armatures.new(n); rig = bpy.data.objects.new(n, arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); e = arm.edit_bones.new('todo'); e.head, e.tail = (0, 0, 0), (0, 0, .5); bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True; return rig


def totem(oro=True):
    """La armadura desarmada: un tiburon que salta sobre su pedestal, hecho con las mismas placas. Nariz hacia -y."""
    rig = _soporte('totem'); K = ORO if oro else BRONCE; F = ORO2 if oro else ACERO; m = metal('to_m', K, [('raya', RAYA), ('filo', F), ('surco', RAYA), ('gema', GEMA_A if oro else GEMA)]); fl = metal('to_f', F, [('surco', RAYA)]); t = Taller(rig, Humano(0), 'to', m); W = {'todo': 1}
    S = [((0, -.66, 1.10), .070), ((0, -.46, 1.07), .135), ((0, -.20, .98), .178), ((0, .06, .90), .172), ((0, .32, .86), .118), ((0, .56, .90), .066), ((0, .74, 1.00), .040)]
    def cuerpo(p):
        d = 9.
        for (a, r), (b, q) in zip(S, S[1:]): x = cap(p, A3(*a), A3(*b), r, q); d = x if np.isscalar(d) else smin(d, x, .05)
        d = smin(d, cap(p, A3(0, -.28, .850), A3(0, -.600, .895), .085, .044), .03)
        g = (p - A3(0, -.62, .985)) @ A3(0, .30, 1); boca = np.maximum(np.maximum(np.abs(g) - .046 * np.clip((-.30 - p[..., 1]) / .30, 0, 1), p[..., 1] + .32), -9); return smax(d, -boca, .008)
    y = lambda v, q: np.abs(v[:, 1] - q - .22 * (v[:, 2] - .95))
    t.suelta('cuerpo', cuerpo, ((-.22, -.78, .66), (.22, .82, 1.30)), W, m, .0055, marcas=dict(filo=lambda v: np.max([.011 - y(v, q) for q in (-.13, .13, .36, .58)], 0), surco=lambda v: np.maximum(np.max([.0036 - np.abs(v[:, 1] + .290 - .035 * k - .15 * (v[:, 2] - 1.0)) for k in range(3)], 0) - 10 * (np.abs(v[:, 2] - .99) > .06), np.max([.0034 - np.abs(y(v, q) - .013) for q in (-.13, .13, .36, .58)], 0)), gema=lambda v: .020 - np.hypot(v[:, 1] + .520, (v[:, 2] - 1.115) * 1.3)))
    def dientes(p):
        d = 9.
        for i in range(8):
            for s in (-1, 1):
                q = i / 7; yy = -.67 + .24 * q; x = s * (.030 + .075 * q**.7); a = .046 * np.clip((-.30 - yy) / .30, 0, 1); z0 = .985 - .30 * (yy + .62); d = np.minimum(d, np.minimum(cap(p, (x, yy, z0 + a + .010), (x, yy, z0 + a - .032), .0125, .001), cap(p, (x, yy + .012, z0 - a - .010), (x, yy + .012, z0 - a + .028), .011, .001)))
        return d
    t.suelta('dientes', dientes, ((-.14, -.72, .85), (.14, -.38, 1.10)), W, metal('to_d', COLMILLO, cast=False), .0034)
    NV = (124, 72, 24)
    aleta(t, 'dorsal', [((0, -.16, 1.13), None), ((0, .14, 1.04), (0, .14, 1.20)), ((0, .26, 1.44), (0, .00, 1.38))], .016, W, m, False, .15, 2, k=14, nervio=NV)
    aleta(t, 'pectoral', [((.13, -.22, .93), None), ((.13, .02, .86), (.30, .06, .76)), ((.60, .20, .66), (.34, -.16, .82))], .015, W, m, True, .15, 3, k=14, nervio=NV)
    aleta(t, 'cola_a', [((0, .66, .93), None), ((0, .78, .98), (0, .86, 1.12)), ((0, 1.02, 1.42), (0, .74, 1.20))], .014, W, m, False, .16, 2, k=14, nervio=NV); aleta(t, 'cola_b', [((0, .78, .99), None), ((0, .68, .92), (0, .74, .78)), ((0, .92, .66), (0, .84, .82))], .013, W, m, False, .18, k=12)
    pi = metal('to_p', ((235, 236, 240), (184, 186, 198), (134, 136, 156), (84, 86, 108)), [('surco', (70, 72, 92))], brillo=(2, 0)); t.suelta('base', lambda p: np.minimum(box(p, (0, 0, .05), (.30, .42, .05), .012), np.minimum(box(p, (0, 0, .13), (.24, .35, .04), .010), cap(p, (0, .02, .14), (0, .04, .78), .075, .045))), ((-.34, -.46, -.02), (.34, .46, .86)), W, pi, .0070)
    return rig


def caja(oro=True):
    """Caja de Pandora con el tiburon en relieve."""
    rig = _soporte('caja'); K = ORO if oro else BRONCE; F = ORO2 if oro else ACERO; m = metal('ca_m', K, [('raya', RAYA), ('surco', RAYA), ('filo', F)], cast=False); fl = metal('ca_f', F, [('surco', RAYA)], cast=False); t = Taller(rig, Humano(0), 'ca', m); W = {'todo': 1}; h = .34
    t.suelta('cubo', lambda p: box(p, (0, 0, h), (h - .02, h - .02, h - .02), .012), ((-.36, -.36, -.02), (.36, .36, .70)), W, m, .0075)
    def marco(p): a = np.abs(p - A3(0, 0, h)); s = np.sort(a, -1); return np.maximum(np.maximum(s[..., 2] - h, h - .060 - s[..., 1]), h - .060 - s[..., 2]) * .9
    t.suelta('marco', marco, ((-.37, -.37, -.03), (.37, .37, .71)), W, fl, .0070)
    def tib(p, giro):
        q = p if not giro else np.stack([-p[..., 1], p[..., 0], p[..., 2]], -1) * A3(-1, 1, 1); x, y, z = q[..., 0], q[..., 1], q[..., 2] - h; u = np.stack([x, z - .35 * x * x * 3 + .02], -1)
        A_ = _pol(u, [(-.235, .010), (-.150, .062), (-.040, .080), (.000, .185), (.055, .072), (.140, .036), (.200, .125), (.215, .010), (.195, -.075), (.135, -.012), (.030, -.045), (.040, -.150), (-.055, -.062), (-.150, -.048), (-.130, -.018), (-.205, -.022)]); return np.maximum(A_, np.abs(y + h - .012) - .020) * .8
    g = lambda v: np.maximum(np.maximum(.010 - np.hypot(v[:, 0] + .165, v[:, 2] - h - .030), .010 - np.hypot(v[:, 1] + .165, v[:, 2] - h - .030)), -1)
    t.suelta('relieve', lambda p: np.minimum(tib(p, False), tib(p, True)), ((-.38, -.38, .12), (.38, .38, .58)), W, fl, .0050, marcas=dict(surco=g))
    t.suelta('correas', lambda p: np.minimum.reduce([box(p, (s * .15, .335, h), (.022, .030, .27), .006) for s in (-1, 1)]), ((-.2, .28, .04), (.2, .39, .64)), W, metal('a_cuero2', CUERO, cast=False, brillo=(2, 0)), .0070); return rig


def _pol(u, pts):
    q = np.array(pts); d = np.full(u.shape[:-1], 9.); s = np.zeros(u.shape[:-1], bool); x, z = u[..., 0], u[..., 1]
    for i in range(len(q)):
        a, b = q[i], q[i - 1]; e = b - a; k = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - k * e[0], z - a[1] - k * e[1])); c = (a[1] > z) != (b[1] > z); s ^= c & (x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return np.where(s, -d, d)
