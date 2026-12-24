"""Herramientas de acabado: malla fina a partir de SDF, lienzos de tinta y tonos que se proyectan
de frente y de espalda sobre el modelo, sombreado de tres tonos y mechones de pelo."""
import math
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt
from skimage.measure import marching_cubes
import personaje as P
from cara import curve


def lin(c):
    """sRGB 0-255 -> lineal, para que el color salga igual que en la referencia."""
    c = np.array(c, float) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055)**2.4))


# ---------- malla ----------
def _ev(f, p, n=400000):
    return np.concatenate([f(p[i:i + n]) for i in range(0, len(p), n)]) if len(p) else np.zeros(0)


def gradiente(f, v, e=6e-4):
    d0 = _ev(f, v); g = np.stack([_ev(f, v + e * np.eye(3)[i]) - d0 for i in range(3)], -1) / e
    return d0, g


def _recorta(v, t, corte, f, h):
    """Corta los triangulos donde corte <= 0. Los vertices casi en el borde se llevan a el: borde suave, sin astillas."""
    c = corte(v).astype(float); cero = np.abs(c) < .28 * h; q = v[cero]
    if len(q):
        n = gradiente(f, q)[1]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; g = gradiente(corte, q)[1]; g -= (g * n).sum(1)[:, None] * n
        v = v.copy(); v[cero] -= np.clip(c[cero] / np.maximum((g * g).sum(1), .05), -h * .6, h * .6)[:, None] * g; c[cero] = 1e-7
    s = c > 0; n = s[t].sum(1); keep = t[(n == 3) & ~cero[t].all(1)]; ed, nv, k0 = {}, [], len(v)

    def parte(a, b):
        if cero[a]: return a
        if cero[b]: return b
        k = (min(a, b), max(a, b))
        if k not in ed: q = c[a] / (c[a] - c[b]); ed[k] = k0 + len(nv); nv.append(v[a] + (v[b] - v[a]) * q)
        return ed[k]
    ex = []
    for tri in t[(n > 0) & (n < 3)]:
        a, b, d = tri
        for _ in range(3):
            if (s[a] and not s[b] and not s[d]) or (not s[a] and s[b] and s[d]): break
            a, b, d = b, d, a
        if s[a]: ex.append((a, parte(a, b), parte(a, d)))
        else: p, q = parte(a, b), parte(a, d); ex += [(p, b, d), (p, d, q)]
    ex = np.array([e for e in ex if len(set(e)) == 3], int).reshape(-1, 3)
    t = np.vstack([keep, ex]); v = np.vstack([v, np.array(nv).reshape(-1, 3)]); u, i = np.unique(t, return_inverse=True); return v[u], i.reshape(-1, 3)


def malla(name, f, lo, hi, h, suave=2, m=4, corte=None):
    """Marching cubes solo cerca de la superficie, luego alisa y reproyecta sobre el SDF: sombras limpias.
    corte(v) > 0 indica la parte que se conserva: deja una lamina abierta (ropa) con borde exacto."""
    lo, hi = np.array(lo, float), np.array(hi, float); H = h * m; n = np.ceil((hi - lo) / H).astype(int)
    ax = [lo[i] + np.arange(n[i] + 1) * H for i in range(3)]
    D = _ev(f, np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)).reshape(n + 1)
    c = np.stack([D[i:n[0] + i, j:n[1] + j, k:n[2] + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    act = (np.abs(c).min(0) < 1.35 * H) | ((c.min(0) < 0) & (c.max(0) > 0)); den = (c.max(0) < 0) & ~act
    vol = np.full(n * m + 1, H, np.float32)
    big = np.repeat(np.repeat(np.repeat(den, m, 0), m, 1), m, 2); vol[:-1, :-1, :-1][big] = -H
    ix = np.argwhere(act); o = np.stack(np.meshgrid(*[np.arange(m + 1)] * 3, indexing='ij'), -1).reshape(-1, 3)
    g = (ix[:, None] * m + o[None]).reshape(-1, 3); key = np.ravel_multi_index(g.T, vol.shape); key = np.unique(key)
    g = np.stack(np.unravel_index(key, vol.shape), -1); vol.reshape(-1)[key] = _ev(f, lo + g * h)
    v, t, _, _ = marching_cubes(vol, 0, spacing=(h,) * 3); v = v + lo; N = len(v)
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (N, N)).tocsr(); A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel()[:, None]
    for _ in range(suave):
        v = v + .55 * (A @ v / deg - v)
    if suave:
        d, gr = gradiente(f, v); k = np.clip(d / np.maximum((gr**2).sum(-1), .25), -h * .6, h * .6); v = v - k[:, None] * gr
    if corte is not None: v, t = _recorta(v, t, corte, f, h)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], t.tolist())
    nn = np.zeros(3 * len(me.polygons)); cc = nn.copy(); me.polygons.foreach_get('normal', nn); me.polygons.foreach_get('center', cc)
    nn, cc = nn.reshape(-1, 3)[::61], cc.reshape(-1, 3)[::61]
    if np.mean(f(cc + nn * h) - f(cc - nn * h)) < 0: me.flip_normals()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob, v


def grosor(ob, g, dentro):
    """Da cuerpo a una lamina abierta; dentro = material del reves."""
    ob.data.materials.append(dentro); m = ob.modifiers.new('grosor', 'SOLIDIFY'); m.thickness = g; m.offset = -1; m.use_rim = True; m.material_offset = 1; m.material_offset_rim = 0


def normales(ob):
    n = np.zeros(3 * len(ob.data.vertices)); ob.data.vertices.foreach_get('normal', n); return n.reshape(-1, 3)


def attr3(ob, name, a):
    x = ob.data.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); x.data.foreach_set('vector', np.asarray(a, np.float32).ravel())


def tabla(z, zs, vs):
    """Interpolacion suave y monotona de una medida a lo largo de la altura."""
    return PchipInterpolator(zs, vs, extrapolate=False)(np.clip(z, zs[0], zs[-1]))


def loft(p, zs, w, f, b, yc=.010, n=2.4):
    """Cuerpo por secciones: medio ancho w, frente f y espalda b en cada altura."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    W, F, B = tabla(z, zs, w), tabla(z, zs, f), tabla(z, zs, b); N = tabla(z, zs, n) if np.ndim(n) else n
    ry = np.where(y < yc, yc - F, B - yc); r = ((x / W)**N + (np.abs(y - yc) / ry)**N)**(1 / N)
    d = (r - 1) * np.minimum(W, ry)
    return np.maximum(d, np.maximum(zs[0] - z, z - zs[-1]))


def musculo(p, a, b, r, r0=.35, pico=.5, lat=None, k=1.):
    """Huso: grueso en el vientre y fino en los tendones; lat y k lo aplanan."""
    a, b = np.array(a, float), np.array(b, float); ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); q = p - a - t[..., None] * ab
    if lat is None: d = np.linalg.norm(q, axis=-1)
    else:
        l = q @ np.array(lat, float); d = np.sqrt((l / k)**2 + np.maximum((q * q).sum(-1) - l * l, 0))
    return d - r * (r0 + (1 - r0) * np.sin(np.pi * t**(math.log(.5) / math.log(pico))))


def smax(a, b, k):
    return -P.smin(-a, -b, k)


# ---------- lienzos ----------
def trazo_poli(pts, w, taper=(.12, .12), n=24):
    """Contorno de un trazo de tinta afilado en las puntas."""
    c = curve(pts, n) if len(pts) > 2 else np.linspace(pts[0], pts[1], n)
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; nn = np.c_[-t[:, 1], t[:, 0]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; s /= s[-1]
    k = np.minimum(1, np.minimum(taper[0] + s * 2.4, taper[1] + (1 - s) * 2.4))[:, None]**.9
    return np.vstack([c + nn * w * k / 2, (c - nn * w * k / 2)[::-1]])


class Lienzo:
    """R: tono (0 sombra, 128 medio, 255 luz). G: tinta. B: donde manda el tono pintado."""
    SS = 2

    def __init__(s, x0, x1, z0, z1, ppm=2000):
        s.win = (x0, x1, z0, z1); s.k = ppm * s.SS; s.sz = (int((x1 - x0) * s.k), int((z1 - z0) * s.k))
        s.im = [Image.new('L', s.sz, c) for c in (128, 0, 0)]; s.dr = [ImageDraw.Draw(i) for i in s.im]

    def _q(s, pts):
        p = np.asarray(pts, float); return [((x - s.win[0]) * s.k, (s.win[3] - z) * s.k) for x, z in p]

    def _lados(s, pts, espejo):
        p = np.asarray(pts, float); yield p
        if espejo: yield p * [-1, 1]

    def tono(s, pts, v, suave=True, espejo=False):
        for p in s._lados(pts, espejo):
            q = s._q(curve(np.vstack([p, p[:1]]), 14) if suave else p)
            s.dr[0].polygon(q, fill={'luz': 255, 'medio': 128, 'sombra': 0}[v]); s.dr[2].polygon(q, fill=255)

    def libre(s, pts, suave=True, espejo=False):
        for p in s._lados(pts, espejo): s.dr[2].polygon(s._q(curve(np.vstack([p, p[:1]]), 14) if suave else p), fill=0)

    def mancha(s, pts, suave=True, espejo=False):
        for p in s._lados(pts, espejo): s.dr[1].polygon(s._q(curve(np.vstack([p, p[:1]]), 14) if suave else p), fill=255)

    def tinta(s, pts, w, taper=(.10, .10), espejo=False):
        for p in s._lados(pts, espejo): s.dr[1].polygon(s._q(trazo_poli(p, w, taper)), fill=255)

    def brillo(s, pts, w, v='luz', taper=(.10, .10), espejo=False):
        """Pincelada de tono, afilada como la tinta."""
        for p in s._lados(pts, espejo): s.tono(trazo_poli(p, w, taper), v, False)

    def rayas(s, a, b, n, largo, w, espejo=False):
        """Rayado de sombra: n trazos cortos entre a y b, con direccion y largo dados."""
        a, b, l = np.array(a, float), np.array(b, float), np.array(largo, float)
        for i in range(n):
            q = a + (b - a) * i / max(1, n - 1); k = .75 + .5 * ((i * 37) % 10) / 10; s.tinta([q, q + l * k * .5 + [0, .0005], q + l * k], w, (.9, .05), espejo)

    def imagen(s, name):
        im = Image.merge('RGB', [i.resize((s.sz[0] // s.SS, s.sz[1] // s.SS), Image.LANCZOS) for i in s.im]); a = np.asarray(im, np.float32)[::-1] / 255
        ix = distance_transform_edt(a[..., 2] < .98, return_distances=False, return_indices=True); a[..., 0] = a[..., 0][tuple(ix)]       # el tono se extiende fuera de la mascara: sin rebordes
        b = bpy.data.images.new(name, im.width, im.height, alpha=False, float_buffer=False, is_data=True); b.colorspace_settings.name = 'Non-Color'
        b.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2], np.float32)]).astype(np.float32).ravel()); b.pack(); return b


def proyecta(ob, v, L, lado=None):
    """Guarda en la malla donde cae cada punto del lienzo y hacia donde miraba en reposo (lado < 0: frente)."""
    x0, x1, z0, z1 = L.win; attr3(ob, 'ruv', np.c_[(v[:, 0] - x0) / (x1 - x0), (v[:, 2] - z0) / (z1 - z0), 0 * v[:, 0]]); n = normales(ob)[:, 1]; P.attr(ob, 'rnn', n); P.attr(ob, 'rny', n if lado is None else lado)


# ---------- material de tres tonos ----------
def tonos(s, v, c):
    """v 0..1 -> sombra, medio, luz."""
    return s.mix(s.step(v, .75, .02), s.mix(s.step(v, .25, .02), lin(c[2]), lin(c[1])), lin(c[0]))


def toon3(name, c, arte=None, capas=(), edge=(.45, .02), cast=True, tinta=(14, 10, 18), fijo=None, extra=None, salto=(.014, .040), borde=(.16, .05), grad=.10):
    """c: (luz, medio, sombra) en sRGB. capas: [(atributo, colores)]. fijo: atributo > 0 donde no hay sombra calculada. grad: cuanto oscurece el volumen."""
    s = P.NT(name); geo = s.n('ShaderNodeNewGeometry'); dot = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    s.l(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = P.LIGHT; d = dot.outputs['Value']; vol = s.val('ADD', s.val('MULTIPLY', d, grad), 1 - .45 * grad)
    if cast:
        rc = s.n('ShaderNodeRaycast'); off = s.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); s.l(geo.outputs['Normal'], off.inputs[0]); off.inputs[1].default_value = (salto[0],) * 3; s.l(geo.outputs['Position'], off.inputs[2])
        o2 = s.n('ShaderNodeVectorMath', operation='ADD'); s.l(off.outputs[0], o2.inputs[0]); o2.inputs[1].default_value = P.LIGHT * salto[1]
        s.l(o2.outputs[0], rc.inputs['Position']); rc.inputs['Direction'].default_value = P.LIGHT; rc.inputs['Length'].default_value = 1.2
        d = s.val('SUBTRACT', d, s.val('MULTIPLY', rc.outputs[0], .75))
    v = s.val('ADD', s.val('MULTIPLY', s.step(d, edge[0], .012), .5), s.val('MULTIPLY', s.step(d, edge[1], .012), .5))
    if fijo:
        a = s.n('ShaderNodeAttribute', attribute_name=fijo); v = s.val('MAXIMUM', v, s.step(a.outputs['Fac'], 0, .001))
    ink = None
    if arte:
        uv = s.n('ShaderNodeAttribute', attribute_name='ruv'); ny = s.n('ShaderNodeAttribute', attribute_name='rny'); nn = s.n('ShaderNodeAttribute', attribute_name='rnn'); R = G = B = None
        for im, sg in zip(arte, (-1, 1)):
            if im is None: continue
            t = s.n('ShaderNodeTexImage', extension='CLIP', interpolation='Cubic'); t.image = im; s.l(uv.outputs['Vector'], t.inputs[0]); q = s.n('ShaderNodeSeparateColor'); s.l(t.outputs[0], q.inputs[0])
            m = s.step(s.val('MULTIPLY', ny.outputs['Fac'], sg), *borde); b = s.val('MULTIPLY', q.outputs[2], m); r = s.val('MULTIPLY', q.outputs[0], b)
            g = s.val('MULTIPLY', q.outputs[1], s.val('MULTIPLY', m, s.step(s.val('MULTIPLY', nn.outputs['Fac'], sg), .16, .08)))          # la tinta no se estira en los costados
            R, G, B = (r, g, b) if R is None else (s.val('ADD', R, r), s.val('ADD', G, g), s.val('ADD', B, b))
        v = s.val('ADD', s.val('MULTIPLY', v, s.val('SUBTRACT', 1, B)), R); ink = s.step(G, .5, .22)
    out = tonos(s, v, c)
    for at, cc in capas:
        a = s.n('ShaderNodeAttribute', attribute_name=at); out = s.mix(s.step(a.outputs['Fac'], 0, .0005), out, tonos(s, v, cc))
    if extra: out = extra(s, out, v, d)
    if ink is not None: out = s.mix(ink, out, lin(tinta))
    em = s.n('ShaderNodeEmission'); o = s.n('ShaderNodeOutputMaterial'); s.l(out, em.inputs[0]); s.l(vol, em.inputs[1]); s.l(em.outputs[0], o.inputs[0])                # leve degradado de volumen
    return s.m


# ---------- mechones ----------
def mechones(name, lista, centro, m=20):
    """Cada mechon: dict(p=puntos 3D, w=ancho, g=grosor, r=perfil de raiz). Hoja con lomo y punta afilada; guarda u (largo) y v (ancho)."""
    V, F, U, Vv, S = [], [], [], [], []; sec = np.array([(-1, 0), (-.62, .62), (0, 1), (.62, .62), (1, 0), (.55, -.55), (-.55, -.55)]); K = len(sec)
    for idx, l in enumerate(lista):
        p = np.array(l['p'], float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
        for i in range(1, len(q) - 2):
            t = np.linspace(0, 1, 16, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
        c = np.vstack(out + [q[-2:-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; s /= s[-1]
        u = np.linspace(0, 1, m); c = np.stack([np.interp(u, s, c[:, k]) for k in range(3)], -1)
        T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        N = np.array(l['n'], float) * np.ones((m, 1)) if 'n' in l else c - np.array(centro); N -= (N * T).sum(1)[:, None] * T; N /= np.linalg.norm(N, axis=1)[:, None]; Bn = np.cross(T, N)
        r0 = l.get('r', .55); pk = l.get('pk', .38); w = np.where(u < pk, r0 + (1 - r0) * np.sin(np.pi / 2 * u / pk), np.cos(np.pi / 2 * np.clip((u - pk) / (1 - pk), 0, 1))**l.get('ex', .85)); w = np.maximum(w, .012) * l['w']; g = np.maximum(w / l['w'], .012)**.8 * l['g']
        k0 = len(V)
        for i in range(m):
            for a, b in sec: V.append(c[i] + Bn[i] * a * w[i] + N[i] * b * g[i]); U.append(u[i]); Vv.append(a); S.append((idx * .618) % 1)
        for i in range(m - 1):
            for j in range(K): F.append((k0 + i * K + j, k0 + i * K + (j + 1) % K, k0 + (i + 1) * K + (j + 1) % K, k0 + (i + 1) * K + j))
        F.append(tuple(k0 + j for j in range(K))[::-1]); F.append(tuple(k0 + (m - 1) * K + j for j in range(K)))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in V], [], F); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for n, a in (('u', U), ('v', Vv), ('sem', S)): P.attr(ob, n, a)
    return ob, np.array(V)


def cintas(name, lista, bvh):
    """Trazos de tinta sobre la malla vistos desde cualquier direccion: (origenes 3D, direccion, ancho)."""
    V, F = [], []
    for pts, dr, w in lista:
        c = np.array(pts, float); q = np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]]); out = []
        for i in range(1, len(q) - 2):
            t = np.linspace(0, 1, 10, endpoint=False)[:, None]; a, b, cc, d = q[i - 1:i + 3]; out.append(.5 * (2 * b + (cc - a) * t + (2 * a - 5 * b + 4 * cc - d) * t**2 + (3 * b - a - 3 * cc + d) * t**3))
        hit = []
        for o in np.vstack(out + [q[-2:-1]]):
            h = bvh.ray_cast(Vector(o), Vector(dr).normalized())
            if h[0]: hit.append((h[0], h[1]))
        for i, (p, n) in enumerate(hit):
            t = (hit[min(i + 1, len(hit) - 1)][0] - hit[max(i - 1, 0)][0]); t = t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)); b = n.cross(t).normalized()
            r = w * .5 * math.sin(math.pi * (.06 + .88 * i / max(1, len(hit) - 1)))**.8; k = len(V); V += [p + b * r + n * .0003, p + n * (.0003 + r * .4), p - b * r + n * .0003]
            if i: F += [(k - 3, k - 2, k + 1, k), (k - 2, k - 1, k + 2, k + 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in V], [], F); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
