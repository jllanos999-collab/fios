"""Traje de playa de Fia (tiempo real): bañador deportivo de dos piezas, chaqueta transparente, chanclas y accesorios.

  - top deportivo de cuello alto y short de baño negros, con borde azul, logo Fi y lazos;
  - chaqueta transparente caída de los hombros: dos mangas anchas y un paño por la espalda, de brazo a brazo, que en el
    visor de Fi.OS se mueven como tela (fia3d/src/drape.js); filos azules y banda "Fi.OS" en su brazo derecho;
  - muslera con hebilla Fi, coletero azul en la muñeca, tobillera de cuentas y chanclas con dedos modelados
    (la base trae el pie liso, sin dedos).
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import fia_build as F
import fia4 as A
import fia_look as L

UP = Vector((0, 0, 1))
Z_TOP = 1.076                       # borde de abajo del top
Z_WAIST, Z_LEG = 0.957, 0.765       # short: cintura y pierna
SLEEVE_X = (0.205, 0.488)           # la chaqueta cae de los hombros: la manga empieza a medio brazo y llega antes de la muñeca
SOLE = 0.0160                       # alto de la plantilla de la chancla (el pie de la base ya está a esa altura)

# ------------------------------------------------------------------ utilidades
def bake_xf(o):
    if o.matrix_basis != Matrix.Identity(4): o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    return o

def put_weights(o, ws_of):
    """Pesos por vértice: ws_of(posición) -> {hueso: peso}."""
    bake_xf(o); groups = {}
    for v in o.data.vertices:
        for n, w in ws_of(v.co).items():
            if w < 0.004: continue
            if n not in groups: groups[n] = o.vertex_groups.new(name=n)
            groups[n].add([v.index], w, 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = A.ARM; o.parent = A.ARM; return o

def mean_weights(body, p, k=10):
    """Pesos medios de la piel alrededor de un punto (para piezas rígidas que siguen a la piel sin deformarse)."""
    names = [g.name for g in body.vertex_groups]; acc = {}
    for _, i, d in A.body_kd(body).find_n(p, k):
        for g in body.data.vertices[i].groups: acc[names[g.group]] = acc.get(names[g.group], 0.0) + g.weight / (d + 0.006)
    top = sorted(acc.items(), key=lambda q: -q[1])[:4]; t = sum(w for _, w in top) or 1.0
    return {n: w / t for n, w in top}

def stick(o, body, p, k=10):
    if o.type != 'MESH': o = F.to_mesh(o)
    bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    ws = mean_weights(body, p, k); return put_weights(o, lambda _: ws)

def loft(name, rings, mat, closed=True, cap=False):
    """Une anillos de puntos (mismo número en cada uno). cap: cierra también el primero con el último."""
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rings]; n = len(rings[0]); R = list(zip(V, V[1:])) + ([(V[-1], V[0])] if cap else [])
    for a, b in R:
        for k in range(n if closed else n - 1): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = F.mesh_obj(name, bm); F.setmat(o, mat); F.smooth(o, 0); return o

def surface(objs):
    """Superficie de varias piezas (tal como se exportan: sin subdividir) para apoyar cosas encima."""
    for o in objs:
        for md in o.modifiers:
            if md.type in ('SUBSURF', 'ARMATURE'): md.show_viewport = False
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V, P = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); b = len(V); V += [o.matrix_world @ v.co for v in me.vertices]; P += [tuple(i + b for i in p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P)

def dice(o, step):
    """Corta una malla plana (texto) en una cuadrícula fina para poder curvarla."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for ax in (0, 1):
        lo, hi = min(v.co[ax] for v in bm.verts), max(v.co[ax] for v in bm.verts); k = math.ceil(lo / step)
        while k * step < hi:
            co, no = Vector(), Vector(); co[ax] = k * step; no[ax] = 1; k += 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def decal(parts, tree, n, off=0.0014, step=0.0045):
    """Apoya un texto o logo plano sobre una superficie curva."""
    out = []; n = Vector(n).normalized()
    for o in parts:
        o = dice(F.to_mesh(o) if o.type != 'MESH' else o, step)
        bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
        for v in o.data.vertices:
            h = tree.ray_cast(v.co + n * 0.05, -n, 0.12)[0]
            if h is not None: v.co = h + n * off
        out.append(o)
    return out

def fios(name, m4, size, M):
    """"Fi.OS" blanco con el punto celeste."""
    t = F.to_mesh(F.text(name, 'Fi.OS', (0, 0, 0), size, M['white'], rot=(0, 0, 0))); me = t.data; me.materials.append(M['hpdot'])
    par = list(range(len(me.vertices)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for p in me.polygons:
        for v in p.vertices[1:]: par[f(v)] = f(p.vertices[0])
    top = {}
    for v in me.vertices: r = f(v.index); top[r] = max(top.get(r, -9), v.co.y)
    dot = min(top, key=top.get)                 # la pieza más baja es el punto
    for p in me.polygons: p.material_index = 1 if f(p.vertices[0]) == dot else 0
    t.matrix_world = m4; return dice(t, 0.006)

# ------------------------------------------------------------------ bañador
def span(verts, amount, dz=0.007, front=None):
    """Tensa la tela: a cada altura, lo que queda hundido se lleva hacia la envolvente de su corte (como una tela de verdad,
    que cruza por encima de los huecos). amount(co) = cuánto (0 a 1)."""
    H = {}; key = lambda z: int(round(z / 0.004)); A2 = [v.co.copy() for v in verts]
    for v in verts:
        w = amount(v.co)
        if w <= 0: continue
        k = key(v.co.z)
        if k not in H: H[k] = A.hull2d([(q.x, q.y) for q in A2 if abs(q.z - k * 0.004) < dz])
        h = H[k]; best = None
        if len(h) < 6: continue
        for (x0, y0), (x1, y1) in zip(h, h[1:] + h[:1]):            # punto más cercano del contorno
            dx, dy = x1 - x0, y1 - y0; t = max(0.0, min(1.0, ((v.co.x - x0) * dx + (v.co.y - y0) * dy) / (dx * dx + dy * dy or 1e-9))); qx, qy = x0 + dx * t, y0 + dy * t; d = (qx - v.co.x) ** 2 + (qy - v.co.y) ** 2
            if best is None or d < best[0]: best = (d, qx, qy)
        v.co.x += (best[1] - v.co.x) * w; v.co.y += (best[2] - v.co.y) * w

def taut(top, z0=1.082, z1=1.315, X=0.135, w=0.88):
    """Top deportivo: la tela de delante se tensa de un lado al otro (sin hundirse en el centro)."""
    import numpy as np
    me = top.data; tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); xs = np.arange(-X, X + 1e-6, 0.005); zs = np.arange(z0 - 0.02, z1 + 0.021, 0.005); Y = np.full((len(zs), len(xs)), np.nan)
    for i, z in enumerate(zs):
        for j, x in enumerate(xs):
            h = tree.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))[0]
            if h is not None and h.y < 0.03: Y[i, j] = h.y
    E = Y.copy()
    for i in range(len(zs)):                                 # envolvente (lo más adelantado) de cada fila
        ok = [j for j in range(len(xs)) if not np.isnan(Y[i, j])]; up = []
        for j in ok:
            while len(up) > 1 and (xs[up[-1]] - xs[up[-2]]) * (Y[i, j] - Y[i, up[-2]]) - (Y[i, up[-1]] - Y[i, up[-2]]) * (xs[j] - xs[up[-2]]) <= 0: up.pop()
            up.append(j)
        if len(up) > 1: E[i, ok] = np.interp(xs[ok], xs[up], Y[i, up])
    D = np.where(np.isnan(E), 0.0, Y - E); D = np.nan_to_num(D)     # cuánto hay que adelantar cada punto
    g = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2); g /= g.sum()
    for ax in (0, 1): D = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 4, mode='edge'), g, 'valid'), ax, D)
    for v in me.vertices:
        if v.co.y > -0.01 or not z0 - 0.01 < v.co.z < z1 or abs(v.co.x) > X: continue
        fx, fz = (v.co.x + X) / 0.005, (v.co.z - zs[0]) / 0.005; j, i = min(len(xs) - 2, int(fx)), min(len(zs) - 2, int(fz)); fx -= j; fz -= i
        d = (D[i, j] * (1 - fx) + D[i, j + 1] * fx) * (1 - fz) + (D[i + 1, j] * (1 - fx) + D[i + 1, j + 1] * fx) * fz
        v.co.y -= d * w * A._sstep(z1, z1 - 0.045, v.co.z) * A._sstep(-0.01, -0.035, v.co.y)
    me.update()

def flat_back(top, z0=1.085, z1=1.30, X=0.105):
    """Espalda del top lisa: la camiseta de la base trae un pliegue y una costura marcados que aquí quedarían a la vista."""
    import numpy as np
    me = top.data; bm = bmesh.new(); bm.from_mesh(me); bm.to_mesh(me); small = [set(l) for l in A.boundary_loops(top, idx=True) if sum((me.vertices[a].co - me.vertices[b].co).length for a, b in zip(l, l[1:])) < 0.1]; bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and any(e.verts[0].index in q and e.verts[1].index in q for q in small)], sides=0); bm.to_mesh(me); bm.free(); me.update(); A._KD.clear()
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); st = 0.005; xs = np.arange(-X - 0.03, X + 0.031, st); zs = np.arange(z0 - 0.03, z1 + 0.031, st); Y = np.full((len(zs), len(xs)), np.nan)
    for i, z in enumerate(zs):
        for j, x in enumerate(xs):
            h = tree.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0)))[0]
            if h is not None and h.y > 0.0: Y[i, j] = h.y
    W_ = (~np.isnan(Y)).astype(float); V = np.nan_to_num(Y); g = np.exp(-0.5 * (np.arange(-7, 8) / 2.8) ** 2)
    blur = lambda a: np.apply_along_axis(lambda r: np.convolve(np.pad(r, 7, mode='edge'), g, 'valid'), 0, np.apply_along_axis(lambda r: np.convolve(np.pad(r, 7, mode='edge'), g, 'valid'), 1, a))
    S = blur(V * W_) / np.maximum(blur(W_), 1e-6)
    rim = A.boundary_loops(top); kd = KDTree(sum(len(l) for l in rim)); n = 0
    for l in rim:
        for q in l: kd.insert(q, n); n += 1
    kd.balance()
    for v in me.vertices:
        if v.co.y < 0.0 or not z0 < v.co.z < z1 + 0.02 or abs(v.co.x) > X + 0.02: continue
        fx, fz = (v.co.x - xs[0]) / st, (v.co.z - zs[0]) / st; j, i = min(len(xs) - 2, int(fx)), min(len(zs) - 2, int(fz)); fx -= j; fz -= i
        y = (S[i, j] * (1 - fx) + S[i, j + 1] * fx) * (1 - fz) + (S[i + 1, j] * (1 - fx) + S[i + 1, j + 1] * fx) * fz
        v.co.y += (y + 0.0015 - v.co.y) * A._sstep(0.004, 0.022, kd.find(v.co)[2]) * A._sstep(X + 0.02, X - 0.01, abs(v.co.x))
    me.update()

def follow_skin(body, top, trims):
    """El borde de las sisas toma los pesos de la piel que tiene al lado: al mover los brazos, el hombro no se le monta encima."""
    kd = KDTree(sum(len(l) for l in A.boundary_loops(top))); n = 0
    for l in A.boundary_loops(top):
        for q in l: kd.insert(q, n); n += 1
    kd.balance(); names = [g.name for g in top.vertex_groups]; put = lambda n_: top.vertex_groups.get(n_) or top.vertex_groups.new(name=n_)
    for v in top.data.vertices:
        if v.co.z < 1.16: continue
        f = A._sstep(0.045, 0.012, kd.find(v.co)[2]) * A._sstep(0.045, 0.075, abs(v.co.x))
        if f <= 0: continue
        old = {names[g.group]: g.weight for g in v.groups}; new = mean_weights(body, v.co, 4); t = sum(old.values()) or 1.0; acc = {k: old.get(k, 0) / t * (1 - f) + new.get(k, 0) * f for k in {*old, *new}}
        for i in [g.group for g in v.groups]: top.vertex_groups[i].remove([v.index])
        for k, w in acc.items():
            if w > 0.004: put(k).add([v.index], w, 'REPLACE')
        names = [g.name for g in top.vertex_groups]
    for t in trims: t.vertex_groups.clear(); t.modifiers.clear(); A.bind(t, top, k=3)

def hide_under(body, top, m=0.012):
    """Piel de hombros y espalda tapada por el top: se quita, y la que queda junto al borde se hunde un poco."""
    me = body.data; sk = {i for i, q in enumerate(me.materials) if q and q.name.startswith('fia_skin')}; tree = BVHTree.FromPolygons([v.co.copy() for v in top.data.vertices], [tuple(p.vertices) for p in top.data.polygons])
    rim = A.boundary_loops(top); kd = KDTree(sum(len(l) for l in rim)); n = 0
    for l in rim:
        for q in l: kd.insert(q, n); n += 1
    kd.balance(); bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); D = {}
    for v in {v for f in bm.faces if f.material_index in sk for v in f.verts}:
        if not 1.17 < v.co.z < 1.34 or abs(v.co.x) > 0.17: continue
        if tree.ray_cast(v.co - v.normal * 0.004, v.normal, 0.05)[0] is not None: D[v] = kd.find(v.co)[2]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in sk and all(D.get(v, 0) > m for v in f.verts)], context='FACES')
    for v, d in D.items():
        if v.is_valid: v.co -= v.normal * 0.0045 * min(1.0, d / 0.008)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free(); me.update(); A._KD.clear()

def drop(verts, amount, bin=0.008):
    """La tela cae recta: en cada franja vertical, por delante y por detrás, los huecos entre dos salientes se saltan."""
    C = {}
    for v in verts: C.setdefault((round(v.co.x / bin), v.co.y > 0.0), []).append(v)
    pts = {k: [(v.co.z, abs(v.co.y)) for v in vs] for k, vs in C.items()}
    for (i, back), vs in C.items():
        near = sorted({(z, d) for j in (-1, 0, 1) for z, d in pts.get((i + j, back), [])}); up = []
        for p in near:                                       # envolvente superior de (altura, saliente)
            while len(up) > 1 and (up[-1][0] - up[-2][0]) * (p[1] - up[-2][1]) - (up[-1][1] - up[-2][1]) * (p[0] - up[-2][0]) >= 0: up.pop()
            up.append(p)
        for v in vs:
            w = amount(v.co)
            for (z0, d0), (z1, d1) in zip(up, up[1:]):
                if z0 <= v.co.z <= z1 and z1 > z0:
                    d = d0 + (d1 - d0) * (v.co.z - z0) / (z1 - z0)
                    if d > abs(v.co.y): v.co.y += (d - abs(v.co.y)) * w * (1 if back else -1)
                    break

def shorts(body, M):
    """Short de baño: tela lisa y con algo de cuerpo (no marca el cuerpo), cintura y raya lateral azules, borde azul en la pierna."""
    P = []; o = A.region_copy(body, 'fia_swim', lambda p: 0.70 < p.z < 1.0, lambda co: 0.0034, M['cloth'], grow=True, weld=True)
    A.cut_plane(o, (0, 0, Z_WAIST), (0, 0, 1))
    for sx in (-1, 1): A.cut_plane(o, (0.09 * sx, 0, Z_LEG), (0.16 * sx, 0, -1), keep=lambda c, s=sx: c.x * s > 0 and c.z < 0.82)
    me = body.data; sk = {i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')}
    skin = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons if p.material_index in sk])
    bm = bmesh.new(); bm.from_mesh(o.data); edge = {v for e in bm.edges if e.is_boundary for v in e.verts}; inner = [v for v in bm.verts if v not in edge]
    for it in range(4):                          # se alisa y se vuelve a separar de la piel
        for _ in range(5 if it < 3 else 1): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for v in inner:
            q, n, _, _ = skin.find_nearest(v.co)
            if q is not None and (v.co - q).dot(n) < 0.0034: v.co = q + n * 0.0034
        if it < 3: span(inner, lambda p: 0.9 * A._sstep(0.868, 0.900, p.z)); drop(inner, lambda p: 0.85 * A._sstep(0.02, 0.045, abs(p.y)))
    for v in bm.verts:                          # y algo suelto hacia el borde de la pierna
        q, n, _, _ = skin.find_nearest(v.co); d = 0.0034 + 0.0040 * A._sstep(0.93, 0.80, v.co.z) * A._sstep(0.025, 0.05, abs(v.co.x))
        if q is not None and (v.co - q).dot(n) < d: v.co += Vector((n.x, n.y, 0)) * (d - (v.co - q).dot(n))
    for v in bm.verts:                          # entrepierna: la tela de las dos perneras se toca en el centro, sin hueco a la vista
        x = abs(v.co.x); v.co.x *= 1 - 0.86 * A._sstep(0.052, 0.020, x) * A._sstep(0.866, 0.838, v.co.z)
    # cintura y raya lateral azules: son parte de la misma tela
    def cut(co, no, keep):
        fs = [f for f in bm.faces if keep(f.calc_center_median())]
        bmesh.ops.bisect_plane(bm, geom=list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs, plane_co=co, plane_no=no)
    cut((0, 0, Z_WAIST - 0.013), (0, 0, 1), lambda c: c.z > 0.92)
    for y in (0.004, 0.020): cut((0, y, 0), (0, 1, 0), lambda c: abs(c.x) > 0.095 and -0.03 < c.y < 0.05)
    for f in bm.faces:
        c = f.calc_center_median(); f.material_index = 1 if c.z > Z_WAIST - 0.013 or (abs(c.x) > 0.1 and 0.004 < c.y < 0.020) else 0
    bm.to_mesh(o.data); bm.free(); o.data.materials.append(M['tie']); o.data.update(); F.smooth(o, 0)
    o.vertex_groups.clear(); o.modifiers.clear(); A.bind(o, body, k=5); P.append(o); mw = o.matrix_world; o.data.materials.append(M['dark'])
    for li in A.boundary_loops(o, idx=True):
        lp = [mw @ o.data.vertices[i].co for i in li]
        if len(lp) < 8: continue
        s = A.smooth_pts(A.resample_loop(lp, 0.004), 16)
        P.append(A.bind(A.tube_line('fia_swimtrim', s, 0.0018, M['trim']), o, k=3))
    bm = bmesh.new(); bm.from_mesh(o.data)
    ex = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])['geom']; nv = [g for g in ex if isinstance(g, bmesh.types.BMVert)]
    for g in ex:
        if isinstance(g, bmesh.types.BMFace): g.material_index = 2
    for v in nv: q, n, _, _ = skin.find_nearest(v.co); v.co = q - n * 0.0022 + Vector((0, 0, 0.002 if v.co.z < 0.86 else -0.002))
    bm.to_mesh(o.data); bm.free(); o.data.update(); F.smooth(o, 0); return o, P

def hide_skin(body):
    """Quita la piel tapada por el short y hunde un poco la que queda junto al borde (así nunca asoma al doblar las piernas)."""
    me = body.data; sk = {i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')}; bm = bmesh.new(); bm.from_mesh(me); H = 0.009
    leg = lambda q: Z_LEG + 0.16 * (abs(q.x) - 0.09)
    def cut(co, no, keep):
        fs = [f for f in bm.faces if f.material_index in sk and keep(f.calc_center_median())]
        bmesh.ops.bisect_plane(bm, geom=list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs, plane_co=co, plane_no=no)
    for d in (0.0, H):
        for sx in (-1, 1): cut((0.09 * sx, 0, Z_LEG + d), (0.16 * sx, 0, -1), lambda c, s=sx: c.x * s > 0 and 0.70 < c.z < 0.83 and abs(c.x) < 0.2)
    cut((0, 0, Z_WAIST - H), (0, 0, 1), lambda c: c.z > 0.9)
    e = 1e-5; kill = [f for f in bm.faces if f.material_index in sk and all(abs(v.co.x) < 0.2 and leg(v.co) + H - e < v.co.z < Z_WAIST - H + e for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.normal_update()
    sv = {v for f in bm.faces if f.material_index in sk for v in f.verts}
    for v in sv:
        if abs(v.co.x) < 0.2 and (leg(v.co) + H * 0.5 < v.co.z < 0.86 or Z_WAIST - H - e < v.co.z < Z_WAIST - H * 0.5): v.co -= v.normal * 0.0035
    bm.to_mesh(me); bm.free(); me.update(); A._KD.clear()

def bow(name, c, n, up, w, M, tail=0.05, spread=0.22):
    """Lazo: dos hojas abombadas, nudo y dos colas de cinta."""
    Rm = Matrix.Translation(Vector(c)) @ A.frame_m(n, up); P = []
    for s in (-1, 1):
        pts = []; ang = math.radians(16)
        for i in range(8):
            t = i / 7; pts.append((t * w * 0.5 * s, (0.30 + 0.70 * math.sin(min(1.0, t * 1.12) * math.pi * 0.62)) * w * 0.17 * (1.0 if t < 0.86 else 0.72), t))
        rings = []
        for x, h, t in pts:
            cy = abs(x) * math.tan(ang); b = w * 0.075 * math.sin(math.pi * min(1.0, 0.12 + t * 0.88) ** 0.8) + 0.0006
            rings.append([Vector((x, cy + h * math.cos(a), 0.0012 + b * (0.9 * math.sin(a) + 0.5))) for a in (2 * math.pi * k / 8 for k in range(8))])
        o = loft(name + 'hoja', rings, M['tie']); o.matrix_world = Rm; P.append(o)
        # cola: cinta que cae, con el corte en pico
        L_ = tail; tw = w * 0.15; q = []
        for i in range(6):
            t = i / 5; q.append((Vector((s * (0.12 * w + spread * L_ * t), -0.03 * w - L_ * t, 0.0016 + 0.0025 * math.sin(t * 5 + s))), tw * (0.65 + 0.5 * t)))
        r = [[p + Vector((-hw / 2, 0, 0)), p + Vector((hw / 2, 0, 0)), p + Vector((hw / 2, 0, 0.0011)), p + Vector((-hw / 2, 0, 0.0011))] for p, hw in q]
        r[-1][0].y += 0.18 * tw * (1 if s > 0 else -2); r[-1][3].y = r[-1][0].y; r[-1][1].y += 0.18 * tw * (-2 if s > 0 else 1); r[-1][2].y = r[-1][1].y
        o = loft(name + 'cola', r, M['tie']); o.matrix_world = Rm; P.append(o)
    k = F.sphere(name + 'nudo', (0, 0, 0), (w * 0.085, w * 0.105, w * 0.075), M['tie'], seg=10, ring=6, sub=0)
    k.matrix_world = Rm @ Matrix.Translation((0, 0, 0.003)) @ Matrix.Diagonal((w * 0.085, w * 0.105, w * 0.075, 1)); P.append(k); return P

# ------------------------------------------------------------------ accesorios
def thigh_strap(body, M, sx=-1, z=0.692):
    """Muslera negra en la pierna derecha con hebilla Fi."""
    P = []; cx, cy = A.leg_center(body, sx, z); n = 40; h = 0.0085
    tilt = lambda pts: pts
    lo, hi = A.ring_probe(body, cx, cy, z - h, n, 0.0), A.ring_probe(body, cx, cy, z + h, n, 0.0); lo, hi = A.smooth_pts(lo, 2), A.smooth_pts(hi, 2)
    out = lambda p, d: p + Vector((p.x - cx, p.y - cy, 0)).normalized() * d
    o = loft('fia_strap', [[out(p, 0.0002) for p in lo], [out(p, 0.0030) for p in lo], [out(p, 0.0030) for p in hi], [out(p, 0.0002) for p in hi]], M['dark']); P.append(A.bind(o, body, k=4))
    for ring in (lo, hi): P.append(A.bind(A.tube_line('fia_straptrim', [out(p, 0.0030) for p in ring], 0.0010, M['trim'], seg=5), body, k=4))
    th = math.radians(10 * sx); d = Vector((math.sin(th), -math.cos(th), 0)); k = int(round((th % (2 * math.pi)) / (2 * math.pi) * n)) % n
    c = (lo[k] + hi[k]) / 2 + d * 0.0032; Rm = Matrix.Translation(c) @ A.frame_m(d, UP); q = []
    for nm, w, z0, z1, mat, bev in (('rim', 0.0400, -0.001, 0.0034, M['hpband'], 0.0010), ('', 0.0338, 0.0010, 0.0046, M['dark'], 0.0010)):
        b = A.prism('fia_buckle' + nm, A.rounded_rect(w, w * 0.92, 0.006), z0, z1, mat, bev=bev); b.matrix_world = Rm; q.append(b)
    q += L.fi_logo('fia_bucklefi', Rm @ Matrix.Translation((0, 0, 0.0049)), 0.0300, M)
    return P + [stick(b, body, c, 14) for b in q]

def scrunchie(body, M, sx=1, x=0.514):
    """Coletero azul fruncido en la muñeca izquierda."""
    kd = A.body_kd(body); pts = [body.matrix_world @ v.co for v in body.data.vertices]
    sl = [p for p in pts if abs(p.x * sx - x) < 0.010 and abs(p.z - 1.274) < 0.06]; cy, cz = sum(p.y for p in sl) / len(sl), sum(p.z for p in sl) / len(sl)
    R = max(math.hypot(p.y - cy, p.z - cz) for p in sl) + 0.0060; rings = []; NU, NV = 84, 12
    for i in range(NU):                      # frunces finos, torcidos y desiguales (tela recogida, no cuentas)
        a = 2 * math.pi * i / NU; ring = []
        for j in range(NV):
            b = 2 * math.pi * j / NV; tw = 0.55 * math.sin(b + 0.6); out = 0.5 + 0.5 * math.cos(b)
            f = 0.75 * math.cos(14 * a + 3 * tw) + 0.45 * math.cos(9 * a - 2 * tw + 1.3) + 0.30 * math.cos(5 * a + tw + 0.4)
            r = 0.0116 * (1 + 0.17 * f * (0.35 + 0.65 * out)); rr = R + r * 0.92 * math.cos(b); xx = r * 1.22 * math.sin(b) + 0.0016 * math.sin(7 * a + 1)
            ring.append(Vector(((x + xx) * sx, cy + rr * math.cos(a), cz + rr * math.sin(a))))
        rings.append(ring)
    o = loft('fia_scrunchie', rings, M['tie'], cap=True); return [stick(o, body, Vector((x * sx, cy, cz)), 24)]

def anklet(body, M, sx=1, z=0.128):
    """Tobillera de cuentas azules con dos gotas, en el tobillo izquierdo."""
    cx, cy = A.leg_center(body, sx, z); n = 26; ring = A.smooth_pts(A.ring_probe(body, cx, cy, z, n, 0.0030), 1); P = []
    P.append(A.tube_line('fia_ankletcord', ring, 0.0009, M['hpband'], seg=5))
    for col, idx, r in ((M['hpband'], [i for i in range(n) if i % 3 != 2], 0.0040), (M['hpdot'], range(2, n, 6), 0.0033), (M['white'], range(5, n, 6), 0.0031)):
        bm = bmesh.new()
        for i in idx: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(ring[i]))
        o = F.mesh_obj('fia_bead', bm); F.setmat(o, col); F.smooth(o, 0); P.append(o)
    for k, l in ((1, 0.017), (n - 3, 0.013)):           # gotas que cuelgan por delante
        p = ring[k] + Vector((ring[k].x - cx, ring[k].y - cy, 0)).normalized() * 0.002; prof = [(0.0006, 0), (0.0009, -0.35), (0.0030, -0.72), (0.0026, -0.90), (0.0004, -1.0)]
        P.append(loft('fia_drop', [[p + Vector((r * math.cos(2 * math.pi * j / 7), r * math.sin(2 * math.pi * j / 7), h * l)) for j in range(7)] for r, h in prof], M['drop']))
    c = Vector((cx, cy, z)); return [stick(o, body, c, 30) for o in P]

# ------------------------------------------------------------------ pies y chanclas
#          x del dedo, y de la punta, radio (pie izquierdo; el derecho es su espejo)
TOES = ((0.0574, -0.1290, 0.0100), (0.0737, -0.1285, 0.0070), (0.0862, -0.1222, 0.0064), (0.0975, -0.1138, 0.0060), (0.1078, -0.1030, 0.0056))

def toes(body, M):
    """La base trae el pie liso: se recoge la punta y se modelan los cinco dedos, con la misma piel."""
    me = body.data; mw = body.matrix_world; P = []; uvl = me.uv_layers.active.data; uv = {}
    for p in me.polygons:
        for li in p.loop_indices: uv.setdefault(me.loops[li].vertex_index, uvl[li].uv.copy())
    skin = next(m for m in me.materials if m and m.name.startswith('fia_skin'))
    front = [(v.index, (mw @ v.co).copy()) for v in me.vertices if (mw @ v.co).z < 0.06 and (mw @ v.co).y < -0.05]
    y0 = -0.086
    for i, p in front:                  # la punta lisa se mete hacia atrás y adelgaza: queda escondida entre los dedos
        if p.y < y0:
            t = min(1.0, (y0 - p.y) / 0.03); zc = 0.0290; me.vertices[i].co = mw.inverted() @ Vector((p.x, y0 + (p.y - y0) * 0.36, zc + (p.z - zc) * (1 - 0.22 * t)))
    for sx in (-1, 1):
        for k, (x, ty, r) in enumerate(TOES):
            bx = x + (0.079 - x) * 0.10; B = Vector((bx * sx, -0.080, 0.0300)); T = Vector((x * sx, ty + r, SOLE + r * 1.02)); NS, bm = 10, bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); rows = []
            K = [(0.0, 1.06), (0.28, 1.0), (0.52, 0.98), (0.72, 0.93), (0.88, 1.0), (1.0, 1.03)]
            for t, f in K:              # del pie a la yema; el nudillo sube un poco
                c = B.lerp(T, t); c.z += 0.0035 * math.sin(math.pi * t) * (1 if k else 0.5); rz = r * f * (1.10 - 0.16 * t); rows.append((c, r * f, rz, 0.0))
            for a in (32, 60, 80): c = T + Vector((0, -math.sin(math.radians(a)) * r * 0.98, -0.0008)); q = math.cos(math.radians(a)); rows.append((c, r * 1.03 * q, r * 0.94 * q, 0.0))
            V = []
            for c, rx, rz, _ in rows: V.append([bm.verts.new(Vector((c.x + rx * math.cos(2 * math.pi * j / NS), c.y, max(SOLE + 0.0002, c.z + rz * math.sin(2 * math.pi * j / NS))))) for j in range(NS)])
            for a, b in zip(V, V[1:]):
                for j in range(NS): bm.faces.new((a[j], a[(j + 1) % NS], b[(j + 1) % NS], b[j]))
            bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            for f in bm.faces:
                for lp in f.loops: q = min(front, key=lambda e: (e[1] - lp.vert.co).length_squared); lp[ul].uv = uv[q[0]]
            o = F.mesh_obj('toe', bm); F.setmat(o, skin); F.smooth(o, 0); g = o.vertex_groups.new(name='J_Bip_%s_ToeBase' % ('L' if sx > 0 else 'R')); g.add(range(len(o.data.vertices)), 1.0, 'REPLACE'); P.append(o)
            # uña
            bm = bmesh.new(); c = T + Vector((0, -r * 0.22, r * 0.94)); nn = Vector((0, -0.42, 1)).normalized(); R = A.frame_m(nn, Vector((0, -1, 0)))
            bm.faces.new([bm.verts.new(c + R @ Vector((r * 0.60 * math.cos(a), r * 0.66 * math.sin(a), -0.0016 * math.cos(a) ** 2 + 0.0003))) for a in (2 * math.pi * j / 10 for j in range(10))])
            u = F.mesh_obj('fia_nail', bm); F.setmat(u, M['nail']); NAILS.append(put_weights(u, lambda _, s=sx: {'J_Bip_%s_ToeBase' % ('L' if s > 0 else 'R'): 1.0}))
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in P: o.select_set(True)
    body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); body.data.update(); A._KD.clear()

NAILS = []

def flipflops(body, M):
    """Chanclas: suela azul de dos tonos, plantilla negra y tiras en V con el Fi."""
    P = []; me = body.data; pts = [body.matrix_world @ v.co for v in me.vertices]
    tree = BVHTree.FromPolygons(pts, [tuple(p.vertices) for p in me.polygons])
    for sx in (-1, 1):
        S = 'L' if sx > 0 else 'R'; ft, tb = f'J_Bip_{S}_Foot', f'J_Bip_{S}_ToeBase'
        ws = lambda p: (lambda t: {tb: t, ft: 1 - t})(A._sstep(-0.058, -0.098, p.y))        # la suela se dobla por la bola del pie
        hull = A.hull2d([(p.x, p.y) for p in pts if p.z < 0.06 and p.x * sx > 0]); lp = A.smooth_pts(A.resample_loop([Vector((x, y, 0)) for x, y in hull], 0.006), 5)
        c = sum(lp, Vector()) / len(lp); n = len(lp)
        def outline(g):
            out = []
            for i, p in enumerate(lp): t = (lp[(i + 1) % n] - lp[i - 1]).normalized(); nn = Vector((t.y, -t.x, 0)); nn = nn if nn.dot(p - c) > 0 else -nn; out.append(p + nn * g)
            return out
        lift = lambda y: 0.0042 * A._sstep(-0.01, 0.055, y)          # el talón apoya un poco más alto
        def slab(nm, g, z0, z1, mat, inset=0.0012, tl=0.0, bl=0.0):
            rows = [[Vector((p.x, p.y, z)) + (Vector((0, 0, lift(p.y) * k))) for p in outline(gg)] for gg, z, k in ((g - inset, z0, bl), (g, z0 + 0.0014, bl), (g, z1 - 0.0014, tl), (g - inset, z1, tl))]
            o = loft(nm, rows, mat); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            m = len(rows[0])
            for r0, up in ((0, False), (3, True)):           # tapas: abanico por filas para que se doble bien
                ring = [bm.verts[r0 * m + i] for i in range(m)]; e = [bm.edges.get((ring[i], ring[(i + 1) % m])) for i in range(m)]
                bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=[x for x in e if x], normal=(0, 0, 1 if up else -1))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); return put_weights(o, ws)
        P.append(slab('fia_flipsole', 0.0085, 0.0, 0.0078, M['flip2'], bl=0.0, tl=0.35)); P.append(slab('fia_flipmid', 0.0092, 0.0072, 0.0122, M['flip'], bl=0.35, tl=0.7)); P.append(slab('fia_flipbed', 0.0068, 0.0116, SOLE - 0.0002, M['dark'], bl=0.7, tl=1.0))
        # tiras: del poste entre los dos primeros dedos a cada lado del pie, por encima del empeine
        post = Vector((0.0658 * sx, -0.0965, 0.0)); cxy = lambda y: Vector((A.lerp_tab(y, [(-0.10, 0.079), (-0.06, 0.080), (-0.02, 0.080), (0.02, 0.078)]) * sx, y, 0.030))
        for side in (-1, 1):                                 # -1: lado del dedo gordo, 1: lado de fuera
            path = []; NP = 13; y1 = -0.006 if side < 0 else 0.0
            for i in range(NP):
                t = i / (NP - 1); y = post.y + 0.004 + (y1 - post.y) * t ** 0.92; a0 = math.atan2(0.022, (0.0658 - 0.079)); a1 = math.radians(188 if side < 0 else -8)      # ángulo alrededor del pie (0 = fuera, 90 = arriba)
                a = a0 + (a1 - a0) * (0.16 * t + 0.84 * t ** 1.7); d = Vector((math.cos(a) * sx, 0, math.sin(a))); o_ = cxy(y); h, nor, _, _ = tree.ray_cast(o_, d, 0.09)
                q = (h if h is not None else o_ + d * 0.03) + d * 0.0016; q.z = max(q.z, SOLE - 0.003); path.append((q, d))
            for _ in range(2): path = [path[0]] + [((path[i - 1][0] + path[i][0] * 2 + path[i + 1][0]) / 4 + path[i][1] * 0.0003, path[i][1]) for i in range(1, NP - 1)] + [path[-1]]
            rings = []
            for i, (q, d) in enumerate(path):
                t = i / (NP - 1); T = (path[min(i + 1, NP - 1)][0] - path[max(i - 1, 0)][0]).normalized(); nn = (d - T * d.dot(T)).normalized(); s = T.cross(nn).normalized(); w = 0.0046 + 0.0042 * A._sstep(0.0, 0.35, t) ; e = 0.0022
                rings.append([q + s * (w * math.cos(b)) * (1 if abs(math.cos(b)) < 0.8 else 1.0) + nn * (e * (0.35 + math.sin(b) * 0.9)) for b in (2 * math.pi * j / 8 for j in range(8))])
            P.append(put_weights(loft('fia_flipstrap', rings, M['dark']), ws))
        top = path[0][0]; P.append(put_weights(A.tube_line('fia_flippost', [Vector((post.x, post.y, SOLE - 0.002)), Vector((post.x, post.y + 0.001, 0.028)), top + Vector((0, 0.002, 0.0006))], 0.0029, M['dark'], closed=False), ws))
        # placa con el Fi donde se juntan las tiras
        y = -0.081; o_ = cxy(y); h, nor, _, _ = tree.ray_cast(Vector((0.0700 * sx, y, 0.12)), Vector((0, 0, -1)), 0.2); q = h + nor * 0.0036; up = Vector((0, 1, 0.25)); Rm = Matrix.Translation(q) @ A.frame_m(nor, up)
        b = A.prism('fia_flipplate', A.rounded_rect(0.0200, 0.0165, 0.0055), -0.0022, 0.0012, M['dark'], bev=0.0008); b.matrix_world = Rm; parts = [b] + L.fi_logo('fia_flipfi', Rm @ Matrix.Translation((0, 0, 0.0015)), 0.0155, dict(M, white=M['hpdot']))
        for o in parts:
            o = F.to_mesh(o) if o.type != 'MESH' else o; bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); w0 = ws(q); P.append(put_weights(o, lambda _, w=w0: w))
    return P

# ------------------------------------------------------------------ chaqueta transparente
def arm_axis(body, sx):
    """Centro y radio del brazo a lo largo (alisados)."""
    me = body.data; skin = {i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')}; vi = {i for p in me.polygons if p.material_index in skin for i in p.vertices}
    pts = [body.matrix_world @ me.vertices[i].co for i in vi]; pts = [p for p in pts if p.x * sx > 0.16 and abs(p.z - 1.274) < 0.07 and abs(p.y - 0.025) < 0.07]
    X = [0.18 + 0.01 * i for i in range(37)]; T = []
    for x in X:
        s = [p for p in pts if abs(p.x * sx - min(x, 0.53)) < 0.012]; cy, cz = sum(p.y for p in s) / len(s), sum(p.z for p in s) / len(s); T.append((cy, cz, max(math.hypot(p.y - cy, p.z - cz) for p in s)))
    for _ in range(8): T = [T[0]] + [tuple((T[i - 1][k] + 2 * T[i][k] + T[i + 1][k]) / 4 for k in range(3)) for i in range(1, len(T) - 1)] + [T[-1]]
    def f(x):
        q = min(len(X) - 1.001, max(0.0, (x - X[0]) / 0.01)); i = int(q); t = q - i; return tuple(T[i][k] * (1 - t) + T[i + 1][k] * t for k in range(3))
    return f

def flare(x):
    """Holgura de la manga alrededor del brazo: amplia desde arriba y más abierta en el puño."""
    x0, x1 = SLEEVE_X; return 0.0145 + 0.012 * A._sstep(x0, x0 + 0.09, x) + 0.022 * max(0.0, (x - 0.31) / (x1 - 0.31)) ** 1.15

def sleeve(body, sx, M):
    ax = arm_axis(body, sx); x0, x1 = SLEEVE_X; NS, NR = 32, 29; P = []
    def pt(x, a, off=0.0): cy, cz, r = ax(x); r += flare(x) + off; return Vector((x * sx, cy + math.cos(a) * r, cz + math.sin(a) * r))
    ring = lambda x, off=0.0, n=NS: [pt(x, 2 * math.pi * k / n, off) for k in range(n)]
    P.append(A.bind_along(loft('fia_sleeve_sheer', [ring(x0 + (x1 - x0) * i / (NR - 1)) for i in range(NR)], M['sheer']), body, sx))
    # filos: cuello grueso arriba (caído del hombro) y dos líneas en el puño
    P.append(A.bind_along(A.tube_line('fia_sleevetrim_c', ring(x0), 0.0058, M['tie'], seg=8), body, sx)); P.append(A.bind_along(A.tube_line('fia_sleevetrim_e', ring(x1), 0.0023, M['tie'], seg=6), body, sx))
    P.append(A.bind_along(loft('fia_sleevetrim_b', [ring(x1 - 0.054, 0.0009), ring(x1 - 0.047, 0.0009), ring(x1 - 0.040, 0.0009)], M['tie']), body, sx))
    if sx < 0:                                           # banda negra con "Fi.OS" (manga derecha)
        xa, xb = 0.232, 0.292; P.append(A.bind_along(loft('fia_sleeveband', [ring(xa + (xb - xa) * i / 6, 0.0011) for i in range(7)], M['dark']), body, sx))
        # el texto se curva alrededor de la manga; se lee con el brazo caído: arriba = hacia el hombro, mirando hacia fuera y al frente
        t = fios('fia_sleevefios', Matrix.Identity(4), 0.047, M); xm = (xa + xb) / 2; a_mid = math.radians(136); rm = ax(xm)[2] + flare(xm)
        for v in t.data.vertices: u, w = v.co.x, v.co.y; v.co = pt(xm - w, a_mid + u / rm, 0.0024)
        t.matrix_world = Matrix.Identity(4); P.append(A.bind_along(t, body, sx))
    return P

CAPE = {}                  # rejilla del paño de la espalda (la lee fia_rt.cape_rig)
PHI = (18, 65, 112, 160)   # dónde se cose el paño al aro de la manga: 0 = delante, 90 = abajo (lado del torso), 180 = detrás

def bw(t): s = 1 - t; return (s ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6)

def bspline(G, u, v):
    """Mismo suavizado que hace el visor (B-spline cúbica con borde extrapolado)."""
    NR, NA = len(G), len(G[0]); iu, iv = min(NA - 2, max(0, int(u))), min(NR - 2, max(0, int(v))); wu, wv = bw(u - iu), bw(v - iv)
    def col(i, j):
        if j < 0: return G[i][0] * 2 - G[i][1]
        if j >= NA: return G[i][NA - 1] * 2 - G[i][NA - 2]
        return G[i][j]
    def at(i, j):
        if i < 0: return col(0, j) * 2 - col(1, j)
        if i >= NR: return col(NR - 1, j) * 2 - col(NR - 2, j)
        return col(i, j)
    p = Vector()
    for a in range(4):
        for b in range(4): p += at(iv - 1 + a, iu - 1 + b) * (wv[a] * wu[b])
    return p

def cape(body, M):
    """Paño de la espalda: va cosido al aro de cada manga y cuelga entre los dos brazos hasta la cadera, abierto por delante."""
    x0 = SLEEVE_X[0]; AX = {s: arm_axis(body, s) for s in (-1, 1)}; NB, NR = 9, 9; top = []; pins = {}
    def rim(sx, deg): a = math.radians(deg); cy, cz, r = AX[sx](x0); r += flare(x0); return Vector((x0 * sx, cy - r * math.cos(a), cz - r * math.sin(a)))
    for d in PHI: pins[len(top)] = -1; top.append(rim(-1, d))
    a, b = rim(-1, PHI[-1]), rim(1, PHI[-1]); sag = 0.105
    for i in range(1, NB + 1):                           # el cuello cae en curva por la espalda
        t = i / (NB + 1); q = 2 * t - 1; p = a.lerp(b, t); p.z -= sag * (1 - q * q); p.y += 0.030 * (1 - q ** 4); top.append(p)
    for d in PHI[::-1]: pins[len(top)] = 1; top.append(rim(1, d))
    NA = len(top); G = []
    for i in range(NR):
        row = []
        for j, p in enumerate(top): q = abs(2 * j / (NA - 1) - 1); L_ = 0.27 + 0.085 * A._sstep(0.25, 0.8, q); row.append(p + Vector((0, 0.004 * i * (1 - q), -L_ * i / (NR - 1))))
        G.append(row)
    CAPE.clear(); CAPE.update(G=G, pins=pins)
    # malla fina sobre la rejilla y sus filos azules
    KU, KV = 3, 3; nu, nv = (NA - 1) * KU + 1, (NR - 1) * KV + 1; S = lambda i, j: (bspline(G, j / KU, i / KV), (j / KU, i / KV))
    bm = bmesh.new(); V = []; CU = []
    for i in range(nv):
        row = []
        for j in range(nu): p, uv = S(i, j); row.append(bm.verts.new(p)); CU.append(uv)
        V.append(row)
    for r, q in zip(V, V[1:]):
        for j in range(nu - 1): bm.faces.new((r[j], q[j], q[j + 1], r[j + 1]))
    o = F.mesh_obj('fia_cape_sheer', bm); F.setmat(o, M['sheer']); F.smooth(o, 0); mark(o, CU); P = [o]
    def edge(nm, uvs, r, seg=6):
        pts = [bspline(G, *q) for q in uvs]; t = A.tube_line(nm, pts, r, M['tie'], closed=False, seg=seg); mark(t, [q for q in uvs for _ in range(seg)]); P.append(t)
    edge('fia_capetrim_c', [(j / KU, 0) for j in range(nu)], 0.0056, 8); edge('fia_capetrim_b', [(j / KU, NR - 1) for j in range(nu)], 0.0021)
    for u in (0, NA - 1): edge('fia_capetrim_f', [(u, i / KV) for i in range(nv)], 0.0044, 8)
    return [put_weights(o, cape_weights) for o in P]

def mark(o, uvs):
    at = o.data.attributes.new('CU', 'FLOAT_VECTOR', 'POINT')
    for d, (u, v) in zip(at.data, uvs): d.vector = (u, v, 1.0)

def cape_weights(p):
    """Pesos del paño para otros visores (en el de Fi.OS lo mueve la tela): los lados van con los brazos; el resto, con la espalda."""
    s = 1 if p.x > 0 else -1; f = min(119.999, max(0.0, (SLEEVE_X[0] - 0.14) / 0.36 * 120)); arm = A._ALONG[s][int(f)]
    k = A._sstep(0.05, SLEEVE_X[0] - 0.01, abs(p.x)) * (1 - 0.35 * A._sstep(1.2, 0.95, p.z)); ws = {n: a * k for n, a in arm.items()}
    B = A.ARM.data.bones; zs = [(B[n].head_local.z, n) for n in ('J_Bip_C_Hips', 'J_Bip_C_Spine', 'J_Bip_C_Chest', 'J_Bip_C_UpperChest')]
    i = max([j for j, (z, _) in enumerate(zs) if z <= p.z] or [0]); j = min(i + 1, 3); t = 0.0 if i == j else min(1.0, max(0.0, (p.z - zs[i][0]) / (zs[j][0] - zs[i][0])))
    for n, w in ((zs[i][1], 1 - t), (zs[j][1], t)): ws[n] = ws.get(n, 0.0) + w * (1 - k)
    top = sorted(ws.items(), key=lambda q: -q[1])[:4]; tt = sum(w for _, w in top); return {n: w / tt for n, w in top}

# ------------------------------------------------------------------ todo el traje
def outfit(objs, M):
    body = objs['Body']; L.glows(M); NAILS.clear()
    M['nail'] = A.toon('fia_nail', None, col='#ffc4b2', shade=(0.95, 0.74, 0.72), rim_s=0.0); M['drop'] = A.toon('fia_drop', None, col='#dff0ff', shade=(0.6, 0.75, 0.95)); M['sheer'] = A.toon('fia_sheer', None, col='#d6ecff')
    M['flip'] = A.toon('fia_flip', None, col='#1f86ee', shade=(0.55, 0.65, 0.9)); M['flip2'] = A.toon('fia_flip2', None, col='#1460c4', shade=(0.55, 0.65, 0.9))
    top, P = A.base_top(body, M, zcut=Z_TOP)
    taut(top); flat_back(top); follow_skin(body, top, P[1:]); hide_under(body, top)
    toes(body, M); P += NAILS
    sw, q = shorts(body, M); P += q
    # logos: en el pecho (su derecha) y en la pierna izquierda del short
    st = surface([top]); c = Vector((-0.066, -0.17, 1.186)); n = Vector((-0.14, -1, 0.06)).normalized()
    P += [A.bind(o, top, k=3) for o in decal(L.fi_logo('fia_topfi', Matrix.Translation(c) @ A.frame_m(n, UP), 0.066, M), st, n, 0.0018)]
    ss = surface([sw]); c = Vector((0.104, -0.13, 0.802)); n = Vector((0.24, -1, 0)).normalized()
    P += [A.bind(o, sw, k=3) for o in decal(L.fi_logo('fia_swimfi', Matrix.Translation(c) @ A.frame_m(n, UP), 0.044, M), ss, n, 0.0018)]
    # lazos: uno en el centro del top y uno en cada lado de la cintura
    h = next(q for q in (st.ray_cast(Vector((0, -0.5, Z_TOP + 0.002 * k)), Vector((0, 1, 0)))[0] for k in range(1, 30)) if q is not None and q.y < -0.04); P += [stick(o, body, Vector((0, h.y, Z_TOP)), 12) for o in bow('fia_bowt', h + Vector((0, -0.002, 0)), (0, -1, 0.1), UP, 0.058, M, tail=0.036)]
    for sx in (-1, 1):
        d = Vector((sx, -0.42, 0)).normalized(); h, nor, _, _ = ss.ray_cast(d * 0.4 + Vector((0, 0, Z_WAIST - 0.007)), -d)
        P += [stick(o, body, h, 12) for o in bow('fia_bows', h + d * 0.0015, d, UP, 0.062, M, tail=0.066, spread=0.12)]
    P += thigh_strap(body, M) + anklet(body, M) + scrunchie(body, M) + flipflops(body, M)
    for sx in (-1, 1): P += sleeve(body, sx, M)
    P += cape(body, M); hide_skin(body); return P
