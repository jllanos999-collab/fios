"""Parecido de Fia con la ilustración (tiempo real): cara, ojos, cejas, rubor y audífonos hexagonales."""
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import fia_build as F
import fia4 as A

SKIN_TINT = (1.08, 0.985, 0.93)       # piel clara y cálida (antes 0.94, 0.83, 0.79: salía apagada)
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
        d = ((u - cu) / 0.085) ** 2 + ((v - cv - 0.004) / 0.05) ** 2; k = (np.exp(-d * 1.9) * 0.31)[..., None]
        px[..., :3] = px[..., :3] * (1 - k) + np.array((1.0, 0.47, 0.46)) * k
    img.pixels.foreach_set(px.ravel()); img.update(); img.pack()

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
    e = t.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); xs = [v.co.x for v in me.vertices]; mid = (min(xs) + max(xs)) / 2
    # la i es el grupo de puntos de la derecha: empieza tras el hueco más ancho
    s_ = sorted(set(round(x, 5) for x in xs)); gap = max((b - a, b) for a, b in zip(s_, s_[1:]) if b > mid)[1]; I = [v.co.copy() for v in me.vertices if v.co.x >= gap - 1e-5]; e.to_mesh_clear()
    x0, x1, top = min(q.x for q in I), max(q.x for q in I), max(q.y for q in I); r = (x1 - x0) * 0.62
    t.matrix_world = m4
    dot = A.prism(name + 'dot', [(math.cos(2 * math.pi * k / 12) * r, math.sin(2 * math.pi * k / 12) * r) for k in range(12)], 0, 0.0004, M['hpdot'], bev=0)
    dot.matrix_world = m4 @ Matrix.Translation(((x0 + x1) / 2, top + r * 1.15, 0)); return [t, dot]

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
    o = A.prism('hp_mictip', A.rounded_rect(0.022, 0.0135, 0.0045), -0.0045, 0.0045, M['dark'], bev=0.0012); o.matrix_world = tipm; P.append(o)
    for dx in (-0.0042, 0.0042):
        o = A.prism('hp_led', [(dx + 0.0024 * math.cos(2 * math.pi * k / 8), 0.0024 * math.sin(2 * math.pi * k / 8)) for k in range(8)], 0.0045, 0.0052, M['led'], bev=0); o.matrix_world = tipm; P.append(o)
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
