"""Parecido de Fia con la ilustración (tiempo real): cara, ojos, boca, rubor, sombras pintadas y audífonos hexagonales."""
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import fia_build as F
import fia4 as A

SKIN_TINT = (1.08, 0.940, 0.965)      # piel clara y rosada, medida en la ilustración (el visor la ajusta a la luz de cada escenario)
BROW = '#1668cf'                       # cejas del color del pelo

# ------------------------------------------------------------------ cara
def islands(me, mi):
    """Grupos de vértices conectados de un material."""
    par = {}
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for p in me.polygons:
        if p.material_index != mi: continue
        for v in p.vertices: par.setdefault(v, v)
        for v in p.vertices[1:]: par[f(v)] = f(p.vertices[0])
    g = {}
    for v in par: g.setdefault(f(v), []).append(v)
    return list(g.values())

def face_detail(face):
    """Pestaña superior gruesa y entera (en la base casi toda quedaba escondida bajo la piel), con rabillo; ojos que no
    asoman por fuera del párpado al cerrarse; y sin dientes de abajo (en la ilustración solo se ven los de arriba).
    Se aplica a todas las formas de la cara (guiño, parpadeo, bocas...)."""
    me = face.data; K = me.shape_keys.key_blocks; base = [d.co.copy() for d in K[0].data]
    mat = [m.name if m else '' for m in me.materials]; idx = lambda pre: next(i for i, n in enumerate(mat) if n.startswith(pre))
    skin = [tuple(p.vertices) for p in me.polygons if mat[p.material_index].startswith('Face_00')]
    move, lash = {}, set()                      # vértice -> desplazamiento (el mismo en todas las formas)
    for vs in islands(me, idx('FaceEyeline')):
        if len(vs) < 20: continue               # (los pequeños son la línea del párpado)
        sx = 1 if base[vs[0]].x > 0 else -1; c = Vector((0.0445 * sx, 0, 1.442)); lash.update(vs)
        # el ojo se agrandó pero el hueco de la piel no: la pestaña vuelve a apoyarse justo en el borde del párpado
        for kb in K:
            for v in vs: q = kb.data[v].co; kb.data[v].co = Vector((c.x + (q.x - c.x) / 1.08, q.y, c.z + (q.z - c.z) / 1.27))
        for v in vs: base[v] = K[0].data[v].co.copy()
        P = {v: (math.atan2((base[v].z - c.z) / 0.8, (base[v].x - c.x) * sx), math.hypot((base[v].x - c.x), (base[v].z - c.z) / 0.8)) for v in vs}
        for v in vs:
            a, r = P[v]; near = sorted((w for w in vs if w != v), key=lambda w: abs(P[w][0] - a))[:4]
            up = r > sum(P[w][1] for w in near) / len(near); p = base[v]           # up: borde de fuera de la pestaña
            out = max(0.0, (p.x * sx - 0.052) / 0.018); rad = Vector((math.cos(a) * sx, 0, math.sin(a) * 0.9))     # out: 0 en el centro, 1 en el rabillo
            d = rad * (0.0018 + 0.0008 * min(1.0, out)) if up else rad * -(0.0008 * max(0.0, 1 - out * 1.2))
            if out > 0.75: d += Vector((0.0022 * sx, 0.0006, 0.0010)) * (out - 0.75) * 4 * (1 if a > 0 else 0.3)
            move[v] = d
    # brillos: el grande arriba y a la derecha de la pantalla, como en la ilustración; los pequeños, abajo al otro lado
    iris = {1: [], -1: []}
    for p in me.polygons:
        if p.material_index == idx('EyeIris'):
            for v in p.vertices: iris[1 if base[v].x > 0 else -1].append(base[v])
    for sx, q in iris.items():
        ext = [(min(p[k] for p in q), max(p[k] for p in q)) for k in (0, 2)]; cx, cz = (sum(e) / 2 for e in ext); rx, rz = ((e[1] - e[0]) / 2 for e in ext)
        dots = sorted((vs for vs in islands(me, idx('EyeHighlight')) if base[vs[0]].x * sx > 0), key=lambda vs: min(base[v].x for v in vs) - max(base[v].x for v in vs))
        for vs, (dx, dz, sc) in zip(dots, ((.46, .34, 1.75), (-.44, -.40, 1.25), (-.22, -.62, .9))):
            m = sum((base[v] for v in vs), Vector()) / len(vs); c = Vector((cx + dx * rx, 0, cz + dz * rz)); y = min(q, key=lambda p: (p.x - c.x) ** 2 + (p.z - c.z) ** 2).y - 0.0008
            for v in vs: g = base[v] - m; move[v] = Vector((c.x + g.x * sc, y + g.y, c.z + g.z * sc * .85)) - base[v]
    mouth = idx('FaceMouth'); uv = me.uv_layers.active.data; vmax = {}
    for p in me.polygons:
        if p.material_index == mouth:
            for l in p.loop_indices: vmax[me.loops[l].vertex_index] = uv[l].uv.y
    low = [v for vs in islands(me, mouth) if len(vs) == 65 and max(vmax[v] for v in vs) < 0.75 for v in vs]
    eye = {v for p in me.polygons if mat[p.material_index].startswith(('EyeWhite', 'EyeIris', 'EyeHighlight')) for v in p.vertices}
    y0 = Vector((0, 1, 0))
    for kb in K:
        for v, d in move.items(): kb.data[v].co = kb.data[v].co + d
        for v in low: kb.data[v].co = Vector((0, -0.03, 1.385))
        # ojo cerrado: la pestaña es una curva gruesa que se afina en las puntas
        for vs in (vs for vs in islands(me, idx('FaceEyeline')) if len(vs) >= 20):
            if max(K[0].data[v].co.z - kb.data[v].co.z for v in vs) < 0.010: continue      # (en esta forma, ese ojo sigue abierto)
            xs = [kb.data[v].co.x for v in vs]; xm, hw = (min(xs) + max(xs)) / 2, (max(xs) - min(xs)) / 2
            for v in vs:
                q = kb.data[v].co; nb = [kb.data[w].co.z for w in vs if abs(kb.data[w].co.x - q.x) < 0.004]
                if q.z > (min(nb) + max(nb)) / 2: kb.data[v].co = q + Vector((0, 0, 0.0015 * max(0.0, 1 - ((q.x - xm) / hw) ** 2)))
        co = [d.co.copy() for d in kb.data]; sk = BVHTree.FromPolygons(co, skin)
        for v in eye | lash:                    # la pestaña siempre por delante de la piel; el ojo, siempre por detrás
            p = co[v]; h = sk.ray_cast(Vector((p.x, -0.5, p.z)), y0, 1.0)[0]
            if h is None: continue
            y = min(p.y, h.y - 0.0013) if v in lash else max(p.y, h.y + 0.0012)
            if y != p.y: kb.data[v].co = Vector((p.x, y, p.z))
    for i, v in enumerate(me.vertices): v.co = K[0].data[i].co
    me.update()

def soft_blush(img, face, pts_uv, **_):
    """Rubor suave y difuminado, sin rayas."""
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    yy, xx = np.mgrid[0:h, 0:w]; u, v = (xx + .5) / w, (yy + .5) / h
    for cu, cv in pts_uv:
        d = ((u - cu) / 0.085) ** 2 + ((v - cv - 0.004) / 0.05) ** 2; k = (np.exp(-d * 1.9) * 0.22)[..., None]
        px[..., :3] = px[..., :3] * (1 - k) + np.array((1.0, 0.47, 0.46)) * k
    img.pixels.foreach_set(px.ravel()); img.update(); img.pack()

# ------------------------------------------------------------------ texturas: sombras suaves, iris y boca
def texels(o, pre, size, co=None, keep=None):
    """Qué punto del cuerpo pinta cada píxel de la textura: posición, normal y si está cubierto. size = (alto, ancho)."""
    me = o.data; h, w = size; P = np.zeros((h, w, 3), np.float32); N = P.copy(); K = np.zeros((h, w), bool); uv = me.uv_layers.active.data
    me.calc_loop_triangles(); mats = {i for i, m in enumerate(me.materials) if m and m.name.startswith(pre)}; co = co or [v.co for v in me.vertices]
    for t in me.loop_triangles:
        if t.material_index not in mats: continue
        q = np.array([co[i][:] for i in t.vertices], np.float32)
        if keep and not keep(q.mean(0)): continue
        n = np.array([me.vertices[i].normal[:] for i in t.vertices], np.float32); a = np.array([(uv[l].uv.x * w - .5, (1 - uv[l].uv.y) * h - .5) for l in t.loops])
        x0, y0 = np.maximum(np.floor(a.min(0)) - 1, 0).astype(int); x1, y1 = np.minimum(np.ceil(a.max(0)) + 2, (w, h)).astype(int)
        d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
        if abs(d) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; b1 = ((xx - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (yy - a[0, 1])) / d; b2 = ((a[1, 0] - a[0, 0]) * (yy - a[0, 1]) - (xx - a[0, 0]) * (a[1, 1] - a[0, 1])) / d
        b = np.stack([1 - b1 - b2, b1, b2], -1); e = .75 * max(np.abs(a - a[[1, 2, 0]]).max(), 1) / abs(d); m = (b > -e).all(-1) & ((b > 0).all(-1) | ~K[y0:y1, x0:x1])
        P[y0:y1, x0:x1][m] = (b @ q)[m]; N[y0:y1, x0:x1][m] = (b @ n)[m]; K[y0:y1, x0:x1] |= m
    return P, N, K

def smooth_map(S, K, px):
    """Difumina el mapa solo con los píxeles cubiertos y lo extiende un poco por fuera (para que no se vean las costuras)."""
    k = np.exp(-(np.arange(-3 * px, 3 * px + 1) / px) ** 2 / 2); k /= k.sum()
    f = lambda a: np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 0, np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 1, a))
    w = f(K.astype(np.float32)); return np.where(w > 1e-3, f(S * K) / np.maximum(w, 1e-3), 0)

def grow_to(S, h):
    """Amplía el mapa al tamaño de la textura (interpolación lineal)."""
    n = S.shape[0]; t = np.clip((np.arange(h) + .5) * n / h - .5, 0, n - 1); i = np.minimum(t.astype(int), n - 2); f = (t - i).astype(np.float32)
    a = S[i] * (1 - f)[:, None] + S[i + 1] * f[:, None]; return a[:, i] * (1 - f) + a[:, i + 1] * f

def cast_shade(P, N, K, trees, dirs):
    """Cuánta sombra (0 a 1) dejan otras piezas en cada punto: rayos hacia la luz. trees: [(árbol, alcance)]."""
    S = np.zeros(K.shape, np.float32)
    for y, x in zip(*np.nonzero(K)):
        n = Vector(N[y, x].tolist()); p = Vector(P[y, x].tolist()) + n * 0.0015; s = 0.0
        for d in dirs:
            for tree, reach in trees:
                h = tree.ray_cast(p, d, reach)
                if h[0] is not None: s += 1 - 0.55 * (h[3] / reach); break
        S[y, x] = s / len(dirs)
    return S

def light_cone(d, spread, n=9):
    d = Vector(d).normalized(); a = d.orthogonal().normalized(); b = d.cross(a); r = math.tan(math.radians(spread))
    return [d] + [(d + (a * math.cos(2.4 * k) + b * math.sin(2.4 * k)) * r * math.sqrt((k + .5) / (n - 1))).normalized() for k in range(n - 1)]

def soft_shadows(body, face, locks):
    """Sombras de la ilustración, pintadas en la piel: la del flequillo en la frente y las sienes, y la de la cara y el pelo
    en el cuello. Devuelve lo que multiplica (en lineal) a cada textura: {material: (alto, alto, 3)}."""
    tree = lambda os, pre=None: BVHTree.FromPolygons(*collect(os, pre))
    hair = tree(locks); head = tree([face], 'fia_face'); out = {}
    P, N, K = texels(face, 'fia_face', (352, 352), keep=lambda p: p[1] < 0.03 and p[2] > 1.36)
    S = smooth_map(cast_shade(P, N, K, [(hair, 0.075)], light_cone((0.10, -0.80, 0.62), 11)), K, 2)
    out['fia_face'] = (grow_to(S, 1024), (0.76, 0.545, 0.57))
    P, N, K = texels(body, 'fia_skin', (1024, 1024), keep=lambda p: abs(p[0]) < 0.10 and 1.22 < p[2] < 1.45)
    S = cast_shade(P, N, K, [(head, 0.16), (hair, 0.12)], light_cone((0.06, -0.72, 0.72), 17, 12)); S = smooth_map(S, K, 3)
    out['fia_skin'] = (grow_to(S, 2048), (0.70, 0.52, 0.56)); return out

def collect(objs, pre=None):
    V, T = [], []
    for o in objs:
        me = o.data; b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in me.vertices]
        T += [tuple(b + i for i in p.vertices) for p in me.polygons if pre is None or (me.materials[p.material_index] and me.materials[p.material_index].name.startswith(pre))]
    return V, T

def shade_texture(lin, sh):
    """lin: textura en lineal · sh = (mapa 0 a 1, color que multiplica en plena sombra)."""
    S, c = sh; return lin * (1 - S[..., None] * (1 - np.array(c, np.float32)))

def hexs(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)

def paint_iris(face, a):
    """Iris de la ilustración: azul profundo arriba, celeste abajo, pupila redonda con un reflejo y aro oscuro. a: textura sRGB."""
    P, _, K = texels(face, 'fia_iris', a.shape[:2], keep=lambda p: p[0] > 0); x, z = P[..., 0][K], P[..., 2][K]
    cx, cz, rx, rz = (x.max() + x.min()) / 2, (z.max() + z.min()) / 2, (x.max() - x.min()) / 2, (z.max() - z.min()) / 2
    u, v = (x - cx) / rx, (z - cz) / rz; r = np.hypot(u, v); st = lambda e0, e1, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - e0) / (e1 - e0), 0, 1))
    stops = ((-1, '#b4e3ff'), (-.62, '#79c8ff'), (-.30, '#43a4fb'), (.0, '#1c78e6'), (.28, '#1355bd'), (.6, '#0d3a90'), (1, '#0a2a6b'))
    t = v + 0.10 * (1 - u * u); c = np.stack([np.interp(t, [q for q, _ in stops], [hexs(h)[k] for _, h in stops]) for k in range(3)], -1)
    mix = lambda c, col, k: c * (1 - k[:, None]) + hexs(col) * k[:, None]
    th = np.arctan2(v, u); c = c * (1 + (0.05 * np.sin(th * 23) + 0.04 * np.sin(th * 41 + 1.3)) * st(.32, .6, r) * (1 - st(.8, 1, r)))[:, None]      # estrías
    c = mix(c, '#0b2f86', (1 - st(.34, .60, np.hypot(u, v - .05))) * .75)                                           # halo de la pupila
    c = mix(c, '#07133c', 1 - st(.27, .36, np.hypot(u, (v - .05) / 1.08)))                                          # pupila
    c = mix(c, '#2f7fe0', (1 - st(.05, .15, np.hypot(u / 1.1, (v + .10) / .8))) * .55)                               # luz dentro de la pupila
    c = mix(c, '#8fd0ff', (1 - st(.05, .13, np.hypot((u - .02) / 1.0, (v - .20) / 1.0))) * .9)                       # reflejo de arriba
    c = mix(c, '#0a2260', st(.80, .97, r) * (.92 - .35 * st(-.2, -.8, v)))                                          # aro
    img = np.zeros(a.shape[:2] + (3,), np.float32); img[:] = hexs('#0a2260'); img[K] = np.clip(c, 0, 1); a[..., :3] = img; return a

def paint_mouth(a):
    """Boca de la ilustración: fondo rojo oscuro arriba, lengua rosada clara y dientes blancos. a: textura sRGB."""
    h, w = a.shape[:2]; l = a[..., :3].mean(-1)
    def ramp_(box, stops):
        y, x = box; q = l[y, x]; lo, hi = np.percentile(q, 4), np.percentile(q, 96); t = np.clip((q - lo) / max(hi - lo, 1e-4), 0, 1)
        a[y, x, :3] = np.stack([np.interp(t, [p for p, _ in stops], [hexs(c)[k] for _, c in stops]) for k in range(3)], -1)
    ramp_((slice(h // 2, h), slice(0, w)), ((0, '#7a3338'), (.5, '#a9575a'), (1, '#c4706f')))
    ramp_((slice(0, h // 2), slice(w // 2, w)), ((0, '#cf7f7b'), (.45, '#e4928c'), (1, '#f0a59d')))
    return a

def scalp_front(body):
    """Quita del casquete de la base el borde dentado sobre la frente: ahí nacen los mechones nuevos."""
    me = body.data; mi = next(i for i, m in enumerate(me.materials) if m and m.name.startswith(('HairBack', 'fia_hairback')))
    bm = bmesh.new(); bm.from_mesh(me); kill = []
    for f in bm.faces:
        if f.material_index != mi: continue
        c = f.calc_center_median(); a = abs(math.degrees(math.atan2(c.x, -(c.y - 0.012))))
        if a < 84 and c.z < 1.556 + 0.012 * (1 - a / 84): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()

# ------------------------------------------------------------------ audífonos
def fi_logo(name, m4, size, M):
    """"Fi" blanco con el punto de la i celeste, como en la ilustración."""
    t = F.text(name, 'F\u0131', (0, 0, 0), size, M['white'], rot=(0, 0, 0)); bpy.context.view_layer.update()
    e = t.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); xs = [v.co.x for v in me.vertices]
    # la ı es un rectángulo: las dos últimas x son sus lados; el punto llega justo a la altura de la F
    x0, x1 = sorted(set(round(x, 6) for x in xs))[-2:]; cap = max(v.co.y for v in me.vertices); e.to_mesh_clear(); r = (x1 - x0) * 0.62
    t.matrix_world = m4
    dot = A.prism(name + 'dot', [(math.cos(2 * math.pi * k / 12) * r, math.sin(2 * math.pi * k / 12) * r) for k in range(12)], 0, 0.0004, M['hpdot'], bev=0)
    dot.matrix_world = m4 @ Matrix.Translation(((x0 + x1) / 2, cap - r, 0)); return [t, dot]

def hexpoly(r, rot=0.0, sq=1.0): return [(r * math.cos(math.radians(90 + rot + 60 * k)), r * sq * math.sin(math.radians(90 + rot + 60 * k))) for k in range(6)]

def hex_unit(name, c, n, up, r, d, M, logo=0.0, rot=0.0):
    """Bloque hexagonal: cuerpo negro, banda azul en la cintura, tapa negra biselada y filo de luz."""
    Rm = Matrix.Translation(c) @ A.frame_m(n, up); P = []
    for nm, rr, z0, z1, mat, bev in (('base', r * 0.97, -d * 0.62, -d * 0.16, M['dark'], 0.0028), ('band', r * 1.02, -d * 0.16, d * 0.12, M['hpband'], 0.0008),
                                     ('top', r, d * 0.12, d * 0.5, M['dark'], 0.0032), ('line', r * 1.012, d * 0.085, d * 0.13, M['hpedge'], 0)):
        o = A.prism(name + nm, hexpoly(rr, rot), z0, z1, mat, bev=bev); o.matrix_world = Rm; P.append(o)
        for pl in o.data.polygons: pl.use_smooth = False
    if logo: P += fi_logo(name + 'fi', Rm @ Matrix.Translation((0, 0, d * 0.5 + 0.0009)), logo, M)
    return P

def glows(M):
    M['hpedge'] = F.glow('fia_hpedge', '#36a3ff', 3.0); M['hpband'] = F.glow('fia_hpband', '#1f86f2', 0.9); M['hpdot'] = F.glow('fia_hpdot', '#38c6ff', 1.6)
    M['hpled'] = F.glow('fia_hpled', '#5cc0ff', 3.6); M['hpmic'] = F.glow('fia_hpmic', '#0c3f9e', 0.35)

def headset(M):
    """Audífonos de la ilustración: almohadilla redonda sobre la oreja, dos bloques hexagonales apilados al costado
    (el de abajo, más grande y con el Fi hacia delante) y el micrófono con dos luces."""
    glows(M); P = []
    for sx in (-1, 1):
        c = Vector((0.128 * sx, 0.016, 1.430)); n = Vector((sx, -0.10, 0.02)).normalized(); Rm = Matrix.Translation(c) @ A.frame_m(n, Vector((0, 0, 1)))
        prof = [(0.030, -0.024), (0.0395, -0.021), (0.0425, -0.012), (0.0415, -0.003), (0.037, 0.001), (0.0385, 0.004), (0.0385, 0.013), (0.035, 0.0175), (0.027, 0.019), (0.0, 0.0195)]
        bm = bmesh.new(); NS = 32; rows = [[bm.verts.new((r * math.cos(2 * math.pi * k / NS), r * 1.08 * math.sin(2 * math.pi * k / NS), z)) for k in range(NS)] for r, z in prof[:-1]]
        for a, b in zip(rows, rows[1:]):
            for k in range(NS): bm.faces.new((a[k], a[(k + 1) % NS], b[(k + 1) % NS], b[k]))
        bm.faces.new(rows[-1]); cup = F.mesh_obj('hp_cup', bm); F.setmat(cup, M['dark']); F.smooth(cup, 0); cup.matrix_world = Rm; P.append(cup)
        ring = [Rm @ Vector((0.0365 * math.cos(2 * math.pi * k / 32), 0.0365 * 1.08 * math.sin(2 * math.pi * k / 32), 0.0028)) for k in range(32)]
        P.append(A.tube_line('hp_cupring', ring, 0.0011, M['hpedge']))
        # bloque de abajo (Fi) y bloque de arriba, unidos por un puente
        lo, hi = Vector((0.143 * sx, -0.006, 1.512)), Vector((0.119 * sx, 0.004, 1.575))
        P += hex_unit('hp_lo', lo, (0.80 * sx, -0.60, 0.10), (-0.18 * sx, 0.05, 1.0), 0.039, 0.036, M, logo=0.040)
        P += hex_unit('hp_hi', hi, (0.70 * sx, -0.32, 0.60), (-0.62 * sx, 0.10, 0.75), 0.032, 0.036, M)
        P.append(A.tube_line('hp_arm', [Vector((0.139 * sx, 0.018, 1.452)), Vector((0.141 * sx, 0.012, 1.475)), Vector((0.137 * sx, 0.006, 1.50))], 0.0075, M['dark'], closed=False))
        P.append(A.tube_line('hp_arm', [lo.lerp(hi, 0.3) + Vector((-0.012 * sx, 0.004, 0)), lo.lerp(hi, 0.7) + Vector((-0.012 * sx, 0.004, 0))], 0.010, M['hpband'], closed=False))
    # micrófono (a su derecha) hasta la comisura
    q = [Vector(p) for p in ((-0.136, -0.018, 1.412), (-0.122, -0.052, 1.388), (-0.086, -0.084, 1.374), (-0.054, -0.094, 1.371))]
    P.append(A.tube_line('hp_mic', A.F2_smooth(q), 0.0027, M['dark'], closed=False))
    tipm = Matrix.Translation(Vector((-0.047, -0.0955, 1.3705))) @ A.frame_m(Vector((-0.12, -1, 0.05)), Vector((0.12, 0, 1)))
    o = A.prism('hp_mictip', A.rounded_rect(0.0205, 0.0125, 0.0045), -0.0045, 0.0045, M['hpmic'], bev=0.0012); o.matrix_world = tipm; P.append(o)
    for dx in (-0.0042, 0.0042):
        o = A.prism('hp_led', [(dx + 0.0024 * math.cos(2 * math.pi * k / 8), 0.0024 * math.sin(2 * math.pi * k / 8)) for k in range(8)], 0.0045, 0.0052, M['hpled'], bev=0); o.matrix_world = tipm; P.append(o)
    for o in P: A.bone_parent(o, 'J_Bip_C_Head')
    return P

def clip(M):
    """Pasador "Fi" sobre su sien izquierda (derecha de la pantalla), apoyado en el mechón que haya debajo."""
    best = None; dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if not o.name.startswith('lockh') or o.name.startswith('lockh_shell'): continue
        ok, loc, nor, _ = o.evaluated_get(dg).ray_cast(Vector((0.0655, -0.5, 1.527)), Vector((0, 1, 0)))
        if ok and (best is None or loc.y < best[0].y): best = (loc.copy(), nor.copy())
    p, n = best or (Vector((0.066, -0.075, 1.527)), Vector((0.55, -0.8, 0.2)))
    n = (n.normalized() + Vector((0.62, -0.75, 0.22)).normalized() * 1.5).normalized(); Rm = Matrix.Translation(p + n * 0.0022) @ A.frame_m(n, Vector((0.10, 0, 1)))
    P = []
    for nm, w, h, z0, z1, mat in (('fia_clip', 0.0215, 0.0265, -0.002, 0.0016, M['dark']), ('fia_cliprim', 0.0226, 0.0276, -0.0004, 0.0004, M['hpedge'])):
        o = A.prism(nm, A.rounded_rect(w, h, 0.0035), z0, z1, mat, bev=0.0007 if nm == 'fia_clip' else 0); o.matrix_world = Rm; P.append(o)
    P += fi_logo('fia_clipfi', Rm @ Matrix.Translation((0, 0, 0.0021)), 0.0185, M)
    for o in P: A.bone_parent(o, 'J_Bip_C_Head')
    return P
