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
    """Asi llega frente a Ocaso: sin armadura, el mono rasgado, vendas y un solo brazal de bronce rajado."""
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


