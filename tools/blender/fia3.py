"""Fia v3: modelo 3D en Blender con acabado CGI (materiales PBR estilizados, luz de borde azul,
oclusión ambiental, profundidad de campo). Objetivo visual: la imagen de referencia de Fia en 3D.

  python3 fia3.py --out fia3.png [--res 1080x1080] [--samples 64] [--expr wink] [--blend fia3.blend]
"""
import bpy, bmesh, math, os, sys, argparse, random
from mathutils import Vector, Matrix, Euler, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fia_build as F
import fia2 as F2
from fia_build import hexc, mesh_obj, link, setmat, smooth, text, glow, glass, parent

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.environ.get('FIA_TEX') or os.path.join(HERE, 'tex')
HZ, R = F2.HZ, F2.R

# ------------------------------------------------------------------ materiales PBR estilizados
def pbr(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_s=0.0, sss=0.0):
    if name in F.MATS: return F.MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.25
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.3)
        b.inputs['Subsurface Scale'].default_value = 0.04
    if emit: b.inputs['Emission Color'].default_value = hexc(emit); b.inputs['Emission Strength'].default_value = emit_s
    F.MATS[name] = m; return m

def m_skin_face(img):
    name = 'skin3_' + os.path.basename(img)
    if name in F.MATS: return F.MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Subsurface Weight'].default_value = 0.12
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.28); b.inputs['Subsurface Scale'].default_value = 0.05
    b.inputs['Specular IOR Level'].default_value = 0.35
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs[0])
    ax = N.new('ShaderNodeMath'); ax.operation = 'ADD'; ax.inputs[1].default_value = 0.5; Lk.new(sep.outputs[0], ax.inputs[0])
    az = N.new('ShaderNodeMath'); az.operation = 'ADD'; az.inputs[1].default_value = 0.65; Lk.new(sep.outputs[2], az.inputs[0])
    cmb = N.new('ShaderNodeCombineXYZ'); Lk.new(ax.outputs[0], cmb.inputs[0]); Lk.new(az.outputs[0], cmb.inputs[1])
    it = N.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(img, check_existing=True); it.extension = 'CLIP'
    it.interpolation = 'Cubic'; Lk.new(cmb.outputs[0], it.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'LESS_THAN'; fr.inputs[1].default_value = -0.05; Lk.new(sep.outputs[1], fr.inputs[0])
    al = N.new('ShaderNodeMath'); al.operation = 'MULTIPLY'; Lk.new(it.outputs['Alpha'], al.inputs[0]); Lk.new(fr.outputs[0], al.inputs[1])
    # piel con un leve degradado rosado en mejillas
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(al.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = hexc('#f9d9cc'); Lk.new(it.outputs['Color'], mx.inputs[7])
    Lk.new(mx.outputs[2], b.inputs['Base Color'])
    # los ojos pintados se ven húmedos (menos rugosidad) y sin subsuperficie
    rg = N.new('ShaderNodeMapRange'); rg.inputs[3].default_value = 0.5; rg.inputs[4].default_value = 0.12
    Lk.new(al.outputs[0], rg.inputs[0]); Lk.new(rg.outputs[0], b.inputs['Roughness'])
    sg = N.new('ShaderNodeMapRange'); sg.inputs[3].default_value = 0.12; sg.inputs[4].default_value = 0.0
    Lk.new(al.outputs[0], sg.inputs[0]); Lk.new(sg.outputs[0], b.inputs['Subsurface Weight'])
    # un poco de emisión en los ojos para que brillen como en la referencia
    em = N.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; em.inputs[1].default_value = 0.35; Lk.new(al.outputs[0], em.inputs[0])
    Lk.new(it.outputs['Color'], b.inputs['Emission Color']); Lk.new(em.outputs[0], b.inputs['Emission Strength'])
    F.MATS[name] = m; return m

def m_hair3():
    if 'hair3' in F.MATS: return F.MATS['hair3']
    m = bpy.data.materials.new('hair3'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(uv.outputs[0], sep.inputs[0])
    gr = N.new('ShaderNodeValToRGB'); e = gr.color_ramp.elements
    e[0].position = 0.0; e[0].color = hexc('#0f3fc4'); e[1].position = 1.0; e[1].color = hexc('#2f86ff')
    mid = e.new(0.45); mid.color = hexc('#1a62f0')
    Lk.new(sep.outputs[0], gr.inputs[0]); Lk.new(gr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38; b.inputs['Specular IOR Level'].default_value = 0.5
    b.inputs['Coat Weight'].default_value = 0.1; b.inputs['Coat Roughness'].default_value = 0.3
    b.inputs['Sheen Weight'].default_value = 0.08; b.inputs['Sheen Tint'].default_value = hexc('#6fa8ff')
    b.inputs['Subsurface Weight'].default_value = 0.08
    F.MATS['hair3'] = m; return m

def mats():
    return dict(
        skin=pbr('skin3', '#f9d9cc', 0.5, sss=0.25),
        cloth=pbr('cloth3', '#14182a', 0.55, coat=0.15),
        cloth_d=pbr('cloth3d', '#0b0e1a', 0.6),
        trim=pbr('trim3', '#1f7bff', 0.35, emit='#2f8bff', emit_s=2.5),
        tie=pbr('tie3', '#2a7fff', 0.4, coat=0.2),
        dark=pbr('dark3', '#0c0f1c', 0.3, coat=0.5),
        glow=glow('glow3', '#3b9bff', 9.0), white=pbr('white3', '#f4f8ff', 0.4, emit='#ffffff', emit_s=0.6),
        hair=m_hair3(),
    )

# ------------------------------------------------------------------ cabeza
def head3(mat):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=48, radius=R)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0.02:
            t = min(1.0, (0.02 - z) / 0.5); front = max(0.0, min(1.0, (-y + 0.1) / 0.35))
            k = 1 - (0.38 * t ** 1.9) * (0.3 + 0.7 * front)
            v.co.x = x * k
            v.co.z = 0.02 - (0.02 - z) * (1 + 0.05 * front)
            if y < 0: v.co.y = y * (1 - 0.1 * t) - 0.015 * t * front
        if y < -0.27: v.co.y = -0.27 + (y + 0.27) * 0.75
        # mejillas un poco llenas
        if y < -0.2 and -0.36 < v.co.z < -0.08: v.co.x *= 1.0 + 0.05 * math.sin(math.pi * (v.co.z + 0.36) / 0.28)
        v.co.x *= 0.95
        # naricita
        d = math.hypot(v.co.x / 0.03, (v.co.z + 0.27) / 0.05)
        if v.co.y < -0.2 and d < 1: v.co.y -= 0.012 * (1 - d) ** 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj('head3', bm); setmat(o, mat); smooth(o, 2); o.location = (0, 0, HZ); return o

# ------------------------------------------------------------------ ojos con volumen
import face_tex as FT

def _proj_tool(head):
    """Copia evaluada de la cabeza (con subdivisión) para proyectar puntos sobre la piel real."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(head.evaluated_get(dg))
    tmp = bpy.data.objects.new('head_tmp', me); bpy.context.scene.collection.objects.link(tmp); tmp.matrix_world = head.matrix_world.copy()
    bpy.context.view_layer.update()
    def surf(x, z, off=0.0):
        ok, loc, nor, _ = tmp.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
        if not ok: return None, None
        n = nor.normalized()
        if n.y > 0: n = -n
        return tmp.matrix_world @ (loc + n * off), (tmp.matrix_world.to_3x3() @ n).normalized()
    return tmp, surf

def resample(pts, n):
    L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a, b))
    out = []; j = 0
    for i in range(n):
        t = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < t: j += 1
        f = (t - L[j]) / max(1e-9, L[j + 1] - L[j])
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f))
    return out

def lash_strip(name, surf, curve, widths, lift, mat, up=(0, 1)):
    """Pestaña en 3D: franja que sale de la piel siguiendo el párpado."""
    bm = bmesh.new(); rows = []
    for (x, z), w, lf in zip(curve, widths, lift):
        p0, n0 = surf(x, z, 0.002); p1, n1 = surf(x + up[0] * w, z + up[1] * w, 0.002)
        if p0 is None or p1 is None: continue
        rows.append([bm.verts.new(p0 + n0 * 0.001), bm.verts.new(p1 + n1 * lf)])
    for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], b[0], b[1], a[1]))
    o = mesh_obj(name, bm); setmat(o, mat)
    o.modifiers.new('th', 'SOLIDIFY').thickness = 0.004; smooth(o, 1); return o

def inside(pt, poly):
    x, y = pt; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: c = not c
    return c

def cornea(name, surf, top, bot, ic, ir, mat, res=34):
    """Capa curva y brillante sobre el ojo: refleja las luces y da profundidad."""
    shape = top + bot; xs = [p[0] for p in shape]; zs = [p[1] for p in shape]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    bm = bmesh.new(); grid = {}
    for i in range(res + 1):
        for j in range(res + 1):
            x = x0 + (x1 - x0) * i / res; z = z0 + (z1 - z0) * j / res
            if not inside((x, z), shape): continue
            d = 1 - ((x - ic[0]) / ir[0]) ** 2 - ((z - ic[1]) / ir[1]) ** 2
            p, n = surf(x, z, 0.0025 + 0.009 * max(0.0, d) ** 0.7 + 0.002)
            if p is not None: grid[(i, j)] = bm.verts.new(p)
    for (i, j), v in grid.items():
        q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        if all(k in grid for k in q): bm.faces.new([grid[k] for k in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm)
    if o.data.polygons and o.data.polygons[0].normal.y > 0:
        for pl in o.data.polygons: pl.flip()
    setmat(o, mat); smooth(o, 1); return o

def m_cornea():
    if 'cornea' in F.MATS: return F.MATS['cornea']
    m = bpy.data.materials.new('cornea'); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.05
    t = N.new('ShaderNodeBsdfTransparent'); fr = N.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.6
    mx = N.new('ShaderNodeMixShader'); Lk.new(fr.outputs[0], mx.inputs[0]); Lk.new(t.outputs[0], mx.inputs[1]); Lk.new(g.outputs[0], mx.inputs[2])
    ad = N.new('ShaderNodeAddShader'); g2 = N.new('ShaderNodeBsdfGlossy'); g2.inputs['Roughness'].default_value = 0.08
    mx2 = N.new('ShaderNodeMixShader'); mx2.inputs[0].default_value = 0.22; Lk.new(t.outputs[0], mx2.inputs[1]); Lk.new(g2.outputs[0], mx2.inputs[2])
    mx3 = N.new('ShaderNodeMixShader'); mx3.inputs[0].default_value = 0.5; Lk.new(mx.outputs[0], mx3.inputs[1]); Lk.new(mx2.outputs[0], mx3.inputs[2])
    Lk.new(mx3.outputs[0], o.inputs[0])
    m.surface_render_method = 'BLENDED'; m.use_backface_culling = True; F.MATS['cornea'] = m; return m

def eyes3d(head, expr):
    lash = pbr('lash3', '#120c1e', 0.35, coat=0.4)
    tmp, surf = _proj_tool(head); P = []
    for side in (-1, 1):
        cx, cz = FT.EX * side, FT.EZ
        closed = expr == 'closed' or (expr == 'wink' and side == -1)
        if closed:
            arc = resample(FT.eye_closed_curve(cx, cz, side, True), 22)
            n = len(arc); ws = [0.008 + 0.01 * math.sin(math.pi * i / (n - 1)) for i in range(n)]
            P.append(lash_strip('lid_closed', surf, arc, ws, [0.006 + 0.006 * (i / (n - 1)) for i in range(n)], lash, up=(0, -1)))
            # pestañas que salen por la esquina exterior
            ox, oz = arc[-1]
            for k in range(3):
                c = [(ox - side * 0.02 * (2 - k), oz - 0.004 * k), (ox + side * (0.012 + 0.008 * k), oz - 0.02 - 0.006 * k)]
                c = resample(c, 5); P.append(lash_strip('flick', surf, c, [0.006, 0.005, 0.004, 0.003, 0.001], [0.008, 0.01, 0.012, 0.014, 0.016], lash, up=(0, 1)))
            continue
        top, bot, ic, ir = FT.eye_open_curves(cx, cz, side)
        P.append(cornea('cornea', surf, top, bot, ic, ir, m_cornea()))
        t = resample(top, 26); n = len(t)
        ws = [0.006 + 0.016 * (i / (n - 1)) ** 1.3 * (1 if side * (t[i][0] - cx) > -1 else 1) for i in range(n)]
        # el lado exterior es el final de la curva (de dentro hacia fuera)
        lf = [0.004 + 0.016 * (i / (n - 1)) ** 2 for i in range(n)]
        P.append(lash_strip('lash_up', surf, t, ws, lf, lash, up=(0, 1)))
        # ala de la pestaña en la esquina exterior
        ox, oz = top[-1]
        wing = resample([(ox - side * 0.01, oz - 0.005), (ox + side * 0.02, oz + 0.012), (ox + side * 0.045, oz + 0.035)], 8)
        P.append(lash_strip('wing', surf, wing, [0.016, 0.014, 0.012, 0.01, 0.008, 0.006, 0.004, 0.001], [0.01 + 0.004 * i for i in range(8)], lash, up=(0, 1)))
    bpy.data.objects.remove(tmp)
    return P

# ------------------------------------------------------------------ cabello con volumen
def strand(name, pts, widths, mat, center=None, thick=0.022, bulge=0.45, normals=None):
    """Mechón con sección en forma de lente (grueso en el centro, fino en los bordes) y punta afilada."""
    pts = [Vector(p) for p in pts]; n = len(pts); c = Vector(center) if center else Vector((0, 0, HZ))
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    prof = [(-1, 0), (-0.55, 0.75), (0, 1), (0.55, 0.75), (1, 0)]
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nr = (normals[i] if normals else (p - c)).normalized()
        nr = (nr - t * nr.dot(t)).normalized(); w = t.cross(nr).normalized(); hw = widths[i] / 2
        rows.append([bm.verts.new(p + w * hw * a + nr * hw * bulge * b) for a, b in prof])
    for i in range(n - 1):
        for j in range(len(prof) - 1):
            f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = (ii / (n - 1), jj / (len(prof) - 1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm)
    if o.data.polygons and o.data.polygons[len(o.data.polygons) // 2].normal.dot(pts[n // 2] - c) < 0:
        for p in o.data.polygons: p.flip()
    setmat(o, mat)
    so = o.modifiers.new('th', 'SOLIDIFY'); so.thickness = thick; so.offset = -1
    smooth(o, 2); return o

def sph(az, el, r, cy=0.0):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e) * r, cy - math.cos(a) * math.cos(e) * r, HZ + math.sin(e) * r))

def lock3(name, a0, e0, a1, e1, r0, r1, w, mat, hang=0.0, flick=0.0, curl=0.0, n=12, tipw=0.0, sway=0.0):
    pts, ws, nor = [], [], []
    for i in range(n):
        t = i / (n - 1)
        az = a0 + (a1 - a0) * t + curl * math.sin(math.pi * t)
        el = e0 + (e1 - e0) * t
        p = sph(az, el, r0 + (r1 - r0) * t)
        out = Vector((p.x, p.y, 0)).normalized()
        if hang and t > 0.5:
            k = (t - 0.5) / 0.5; p = p + Vector((0, 0, -hang * k * k))
        if flick and t > 0.75:
            k = (t - 0.75) / 0.25; p = p + out * flick * k * k + Vector((0, 0, flick * 0.4 * k * k))
        if sway: p = p + Vector((sway * math.sin(math.pi * t), 0, 0))
        pts.append(p); nor.append(p - Vector((0, 0, HZ)) + Vector((0, 0, 0.0)))
        ws.append(max(0.004, w * (1 - t ** 1.8) * (1 - 0.15 * t) + tipw * t))
    return strand(name, pts, ws, mat, normals=nor)

def hair3(mat):
    P = []
    # base del cráneo
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=56, v_segments=32, radius=R * 1.06)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y < -0.1 and v.co.z < 0.2) or v.co.z < -0.42], context='VERTS')
    for v in bm.verts:
        if v.co.z < -0.1: f = 1 + (-0.1 - v.co.z) * 0.25; v.co.x *= f; v.co.y *= f
    cap = mesh_obj('cap3', bm); cap.location = (0, 0.02, HZ + 0.03); setmat(cap, mat)
    uv = cap.data.uv_layers.new(name='UVMap')
    for lp in cap.data.loops:
        z = cap.data.vertices[lp.vertex_index].co.z; uv.data[lp.index].uv = (min(1, max(0, (0.5 - z) / 1.0)), 0.5)
    smooth(cap, 2); P.append(cap)
    rnd = random.Random(4)
    # flequillo peinado hacia un lado (raya a la izquierda de la pantalla), mechones gruesos y afilados
    bangs = [(-70, -60, 2, .2), (-55, -40, -6, .22), (-42, -18, -2, .22), (-30, 2, -10, .24), (-18, 14, -3, .24),
             (-8, 28, -2, .22), (5, 44, -8, .2), (16, 50, -12, .2), (28, 60, -14, .2), (40, 70, -12, .2),
             (52, 78, -6, .19), (-24, -2, -20, .13), (2, 22, -16, .12)]
    for a0, a1, e1, w in bangs:
        P.append(lock3('bang3', -35 + a0 * 0.25, 82, a1, e1, R * 1.07, R * 1.1, w * 1.05, mat, curl=8, sway=0.0))
    # mechón largo entre los ojos (como en la referencia)
    P.append(lock3('bangc', -24, 84, -6, -30, R * 1.07, R * 1.115, 0.13, mat, curl=6))
    # laterales y parte de atrás: bob con puntas hacia fuera
    for k, az in enumerate(list(range(70, 291, 11))):
        e1 = -40 - (k % 3) * 6 + (8 if 120 < az < 240 else 0)
        P.append(lock3('bob', az * 0.6 + (180 if az > 180 else 0) * 0.4 if False else 180 + (az - 180) * 0.35, 84, az, e1,
                       R * 1.08, R * 1.2, 0.27, mat, hang=0.22, flick=0.09 + rnd.random() * 0.05, tipw=0.0))
    for sx in (-1, 1):
        for k, (az, e1, w) in enumerate(((58, -48, .22), (66, -55, .24), (76, -50, .25))):
            P.append(lock3('side3', 30 * sx, 80, az * sx, e1, R * 1.07, R * 1.14, w, mat, hang=0.3, flick=0.1, curl=3 * sx))
    # capa de arriba para dar volumen y brillo
    for az in range(-160, 181, 24):
        P.append(lock3('top3', -30 + az * 0.1, 88, az, 30, R * 1.075, R * 1.12, 0.24, mat))
    # mechones rebeldes (antenitas)
    for (dx, h, a) in ((0.0, 0.2, 0.3), (0.06, 0.14, -0.4)):
        q = [Vector((dx, 0.0, HZ + R * 1.05)), Vector((dx + 0.06 * a, -0.05, HZ + R * 1.05 + h * 0.6)), Vector((dx + 0.16 * a, -0.02, HZ + R * 1.05 + h))]
        P.append(strand('ahoge3', q, [0.035, 0.02, 0.003], mat, normals=[Vector((0, -1, 0))] * 3, thick=0.008))
    return P

# ------------------------------------------------------------------ audífonos Fi
def hex_prism(name, loc, r, d, mat, rot):
    o = F.cyl(name, loc, r, r, d, mat, seg=6, rot=rot, sub=0)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = r * 0.12; b.segments = 3; b.limit_method = 'ANGLE'
    return o

def headphones3(Mt):
    P = []
    for sx in (-1, 1):
        # copa del oído (casi oculta por el cabello)
        P.append(hex_prism('cup3', (0.54 * sx, 0.03, HZ - 0.08), 0.15, 0.12, Mt['dark'], (0, math.pi / 2, 0)))
        # bloques hexagonales apilados encima, con logo Fi y filo azul
        for k, (dz, dy, ang, r) in enumerate(((0.26, 0.02, -18, 0.13), (0.5, 0.08, -30, 0.1))):
            loc = Vector((0.5 * sx - 0.05 * k * sx, dy, HZ + dz))
            rot = (0, math.pi / 2, 0)
            blk = hex_prism('blk3', loc, r, 0.12, Mt['dark'], rot); blk.rotation_euler = Euler((math.radians(ang), math.pi / 2 * sx, 0), 'XYZ')
            P.append(blk)
            rim = hex_prism('blkrim', loc + Vector((0.062 * sx, 0, 0)), r * 1.02, 0.012, Mt['glow'], rot)
            rim.rotation_euler = blk.rotation_euler; P.append(rim)
            face = hex_prism('blkface', loc + Vector((0.07 * sx, 0, 0)), r * 0.88, 0.012, Mt['dark'], rot)
            face.rotation_euler = blk.rotation_euler; P.append(face)
            t = text('blkfi', 'Fi', loc + Vector((0.08 * sx, 0, 0)), r * 0.95, Mt['white'], rot=(math.pi / 2, 0, math.pi / 2 * sx))
            t.rotation_euler = Euler((math.pi / 2 + math.radians(ang) * 0, 0, math.pi / 2 * sx)); P.append(t)
        # diadema
    band = []
    for i in range(13):
        a = math.radians(-80 + i * (160 / 12))
        band.append((math.sin(a) * R * 1.16, 0.05, HZ + 0.02 + math.cos(a) * R * 1.16))
    P.append(F2.tube('band3', band, [0.022] * 13, Mt['dark'], seg=10, sub=1))
    # micrófono con dos luces azules
    q = [(-0.56, -0.0, HZ - 0.14), (-0.5, -0.24, HZ - 0.3), (-0.34, -0.36, HZ - 0.38), (-0.2, -0.4, HZ - 0.41)]
    P.append(F2.tube('mic3', q, [0.014, 0.012, 0.011, 0.011], Mt['dark'], seg=10, sub=1))
    tip = F2.tube('mictip3', [(-0.21, -0.405, HZ - 0.41), (-0.13, -0.42, HZ - 0.415)], [(0.026, 0.02), (0.026, 0.02)], Mt['dark'], seg=14, sub=1); P.append(tip)
    for dx in (-0.185, -0.155):
        P.append(F.sphere('micled', (dx, -0.442, HZ - 0.41), (0.008, 0.004, 0.008), Mt['glow'], sub=0))
    return P

# ------------------------------------------------------------------ manos y brazos
def finger(base, d, side, up, lens, curl, rad):
    pts = [Vector(base)]; dirv = Vector(d).normalized()
    for L, c in zip(lens, curl):
        q = Quaternion(side, math.radians(-c)); dirv = (q @ dirv).normalized(); pts.append(pts[-1] + dirv * L)
    radii = [rad * (1 - 0.12 * i) for i in range(len(pts))]
    return pts, radii

def hand3(name, wrist, fwd, back, sx, Mt, pose='open', s=1.0):
    """Mano con dedos articulados. fwd: hacia los dedos; back: dorso de la mano."""
    w = Vector(wrist); d = Vector(fwd).normalized(); up = Vector(back).normalized()
    up = (up - d * up.dot(d)).normalized(); side = d.cross(up).normalized() * sx
    P = []
    palm = F2.tube(name + 'palm', [w, w + d * 0.06 * s, w + d * 0.115 * s], [(0.045 * s, 0.024 * s), (0.056 * s, 0.026 * s), (0.055 * s, 0.024 * s)], Mt['skin'], seg=18, sub=2)
    # orientar el tubo de la palma (los radios elípticos siguen ejes propios del tubo) - es suficiente para la vista
    P.append(palm)
    curls = {'open': [(8, 8, 6)] * 4, 'index': [(5, 5, 3), (80, 90, 60), (85, 95, 60), (85, 95, 60)],
             'reach': [(10, 10, 8), (6, 8, 6), (10, 10, 8), (16, 14, 10)], 'peace': [(3, 3, 2), (3, 3, 2), (80, 90, 60), (85, 95, 60)]}[pose]
    spread = {'open': [-10, -3, 4, 12], 'index': [-2, 0, 2, 4], 'reach': [-14, -4, 6, 16], 'peace': [-12, 6, 2, 4]}[pose]
    lens = [(0.042, 0.026, 0.022), (0.047, 0.029, 0.024), (0.044, 0.027, 0.022), (0.035, 0.021, 0.018)]
    for i, off in enumerate((-0.033, -0.011, 0.011, 0.032)):
        base = w + d * 0.115 * s + side * off * s
        dd = Quaternion(up, math.radians(-spread[i] * sx)) @ d
        pts, radii = finger(base, dd, side, up, [L * s for L in lens[i]], curls[i], 0.0155 * s)
        P.append(F2.tube(name + 'f', pts, radii, Mt['skin'], seg=10, sub=1))
    tb = w + d * 0.035 * s - side * 0.04 * s - up * 0.005
    td = (d * 0.6 - side * 0.7 - up * 0.25).normalized()
    tc = (25, 25) if pose in ('open', 'reach') else (40, 45)
    pts, radii = finger(tb, td, up, side, [0.04 * s, 0.028 * s], tc, 0.018 * s)
    P.append(F2.tube(name + 'th', pts, radii, Mt['skin'], seg=10, sub=1))
    return P

def arm3(sx, sh, el, wr, hand_fwd, hand_back, hand_pose, Mt, sleeve=True):
    P = []; sh, el, wr = Vector(sh), Vector(el), Vector(wr)
    up = sh + (el - sh) * 0.5; fo = el + (wr - el) * 0.5
    P.append(F2.tube('arm3', [sh + Vector((0, 0, 0.03)), up, el, fo, wr], [0.088, 0.072, 0.058, 0.054, 0.038], Mt['skin'], seg=22))
    if sleeve:
        # manga separada: empieza en el brazo con banda azul y parche Fi, termina en campana amplia
        d1 = (el - sh).normalized(); s0 = sh + (el - sh) * 0.45
        P.append(F2.tube('sltop', [s0 - d1 * 0.03, s0 + d1 * 0.03], [0.09, 0.09], Mt['trim'], seg=24, sub=1, caps=False))
        d2 = (wr - el).normalized(); L = (wr - el).length
        rings = []
        path = [s0 + d1 * 0.03, el, el + d2 * L * 0.5, wr + d2 * 0.05]
        radii = [0.084, 0.09, 0.13, 0.19]
        sl = F2.tube('sleeve3', path, radii, Mt['cloth'], seg=28, sub=2, caps=False)
        sl.modifiers.new('th', 'SOLIDIFY').thickness = 0.014; sl.modifiers.move(1, 0)
        P.append(sl)
        P.append(F2.tube('slcuff', [wr + d2 * 0.03, wr + d2 * 0.055], [0.196, 0.198], Mt['trim'], seg=28, sub=1, caps=False))
        # parche Fi sobre la manga (mirando hacia fuera/cámara)
        pc = s0 + d1 * 0.12 + Vector((0.0, -0.075, 0.0)) + Vector((0.03 * sx, 0, 0))
        patch = F.box('patch', pc, (0.1, 0.012, 0.09), Mt['dark'], bev=0.01); P.append(patch)
        P.append(text('patchfi', 'Fi', pc + Vector((0, -0.012, 0)), 0.07, Mt['white']))
    P += hand3('hand3', wr, hand_fwd, hand_back, sx, Mt, hand_pose)
    return P

# ------------------------------------------------------------------ torso y ropa
def torso3(Mt):
    P = []; z0 = HZ - 0.68
    P.append(F2.tube('neck3', [(0, 0.05, HZ - 0.35), (0, 0.045, HZ - 0.55), (0, 0.035, z0 - 0.04)], [0.118, 0.116, 0.13], Mt['skin'], seg=24))
    rings = [(z0 + 0.02, 0.1, 0.09, 0.035), (z0 - 0.04, 0.2, 0.12, 0.03), (z0 - 0.09, 0.38, 0.15, 0.02), (z0 - 0.14, 0.47, 0.17, 0.02),
             (z0 - 0.22, 0.47, 0.18, 0.02), (z0 - 0.34, 0.42, 0.2, 0.0), (z0 - 0.5, 0.385, 0.23, -0.025), (z0 - 0.66, 0.36, 0.225, -0.02),
             (z0 - 0.82, 0.31, 0.19, 0.0), (z0 - 1.0, 0.28, 0.17, 0.01), (z0 - 1.18, 0.32, 0.18, 0.01), (z0 - 1.38, 0.38, 0.2, 0.01)]
    sk = F2.loft('torso3', rings, Mt['skin'], cap_bot=True); smooth(sk, 2); P.append(sk)
    halter = [0.12, 0.165, 0.235, 0.305, 0.38]
    cl = [(z, (halter[i] if i < len(halter) else rx * 1.03 + 0.008), ry * 1.05 + 0.012, cy) for i, (z, rx, ry, cy) in enumerate(rings)]
    top = F2.loft('top3', cl, Mt['cloth']); top.modifiers.new('th', 'SOLIDIFY').thickness = 0.012; smooth(top, 2); P.append(top)
    # cuello de camisa con borde azul
    P.append(F2.tube('collar3', [(0, 0.03, z0 - 0.02), (0, 0.03, z0 + 0.07)], [0.128, 0.122], Mt['cloth'], seg=32, sub=1))
    for sx in (-1, 1):
        bm = bmesh.new()
        a = bm.verts.new((0.012 * sx, -0.13, z0 + 0.06)); b = bm.verts.new((0.15 * sx, -0.07, z0 + 0.04)); c = bm.verts.new((0.085 * sx, -0.19, z0 - 0.12))
        bm.faces.new((a, b, c) if sx > 0 else (a, c, b)); f = mesh_obj('lapel3', bm); setmat(f, Mt['cloth'])
        f.modifiers.new('t', 'SOLIDIFY').thickness = 0.016; bv = f.modifiers.new('bev', 'BEVEL'); bv.width = 0.006; bv.segments = 2; P.append(f)
        P.append(F2.tube('lapedge', [(0.15 * sx, -0.075, z0 + 0.04), (0.085 * sx, -0.197, z0 - 0.12), (0.012 * sx, -0.137, z0 + 0.06)], [0.006] * 3, Mt['trim'], seg=6, sub=0))
        # ribete azul de la sisa
        q = [(0.115 * sx, -0.14, z0 - 0.0), (0.2 * sx, -0.18, z0 - 0.14), (0.3 * sx, -0.2, z0 - 0.27), (0.38 * sx, -0.15, z0 - 0.38)]
        P.append(F2.tube('armtrim', q, [0.011] * 4, Mt['trim'], seg=8, sub=1))
    # corbata ancha con logo
    P.append(F.box('knot3', (0, -0.165, z0 - 0.06), (0.075, 0.045, 0.075), Mt['tie'], bev=0.02))
    bm = bmesh.new(); pts = [(-0.04, -0.0), (0.04, -0.0), (0.09, -0.63), (0, -0.73), (-0.09, -0.63)]
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]; bm.faces.new(vs)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.3], cuts=8)
    tie = mesh_obj('tie3', bm); tie.location = (0, -0.275, z0 - 0.09); setmat(tie, Mt['tie'])
    tie.modifiers.new('t', 'SOLIDIFY').thickness = 0.02; bv = tie.modifiers.new('bev', 'BEVEL'); bv.width = 0.006; bv.segments = 2
    # curvar la corbata sobre el pecho
    sd = tie.modifiers.new('bend', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.angle = math.radians(8); sd.deform_axis = 'X'
    P.append(tie)
    P.append(text('tiefi3', 'Fi', (0, -0.335, z0 - 0.6), 0.09, Mt['white'], rot=(math.radians(84), 0, 0)))
    P.append(text('chest3', 'Fi.OS', (0.215, -0.26, z0 - 0.47), 0.075, Mt['white'], rot=(math.radians(86), 0, math.radians(-16))))
    for k in range(3):
        P.append(F.box('mark', (-0.2 + k * 0.032, -0.262, z0 - 0.5), (0.022, 0.006, 0.016), Mt['glow'], bev=0.002, rot=(0, 0, math.radians(14))))
    return P

# ------------------------------------------------------------------ escena
def bg_panels():
    F.backdrop('#0c2560', '#030a1f'); b = bpy.data.objects['back']; b.location = (0, 7, HZ); b.scale = (16, 8, 1)
    F.logo_panel((-1.95, 2.6, HZ + 0.55), 1.15, rot_z=14)
    F.bubble((-1.95, 2.3, HZ - 0.75), ['¡Hola, Manuel!', '¿En qué puedo ayudarte hoy?'], rot_z=14, w=1.45, h=0.8)
    F.ui_menu((2.05, 2.6, HZ - 0.15), rot_z=-14)
    rnd = random.Random(9)
    for i in range(40):
        p = (rnd.uniform(-4, 4), rnd.uniform(3, 6.5), rnd.uniform(HZ - 2.5, HZ + 2.5)); s = rnd.uniform(0.03, 0.09)
        F.sphere('bk3', p, (s, s, s), glow('bk3' + str(i % 3), ['#2f8bff', '#4aa3ff', '#7cc4ff'][i % 3], rnd.uniform(2, 5)), sub=0)
    # suelo/lineas de luz difusas al fondo
    for k in range(5):
        F.box('lightbar', (rnd.uniform(-3, 3), 5.5, HZ - 2.2 + k * 0.15), (rnd.uniform(0.6, 1.6), 0.02, 0.03), glow('lb', '#2f8bff', 6), bev=0)

def lights3():
    sc = bpy.context.scene; F.world('#0b1a40', 0.35)
    def area(name, loc, tgt, power, size, col):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = power; L.size = size; L.color = col[:3]
        o = link(bpy.data.objects.new(name, L)); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    area('key', (-1.4, -2.6, HZ + 1.3), (0, 0, HZ - 0.2), 85, 2.0, (1.0, 0.95, 0.93))
    area('fill', (1.8, -2.0, HZ - 0.4), (0, 0, HZ - 0.3), 30, 2.5, hexc('#9ec8ff'))
    area('rimL', (-1.6, 1.6, HZ + 0.9), (0, 0, HZ - 0.1), 220, 1.2, hexc('#3b8bff'))
    area('rimR', (1.7, 1.5, HZ + 0.6), (0, 0, HZ - 0.2), 240, 1.2, hexc('#2f7bff'))
    area('top', (0.2, 0.4, HZ + 2.2), (0, 0, HZ), 50, 1.5, hexc('#cfe4ff'))
    area('face', (0.15, -2.3, HZ - 0.15), (0, 0, HZ - 0.2), 28, 1.6, (1.0, 0.95, 0.93))

def render3(res, out, samples):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; ee = sc.eevee; ee.taa_render_samples = samples
    for k, v in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True), ('fast_gi_method', 'GLOBAL_ILLUMINATION')):
        try: setattr(ee, k, v)
        except Exception: pass
    try:
        ee.ray_tracing_options.resolution_scale = '2'
    except Exception: pass
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.0
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = out
    tree = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); sc.compositing_node_group = tree
    N = tree.nodes; rl = N.new('CompositorNodeRLayers'); gl = N.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Bloom'
    for k, v in (('Threshold', 0.8), ('Strength', 0.45), ('Size', 0.6)):
        try: gl.inputs[k].default_value = v
        except Exception: pass
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); go = N.new('NodeGroupOutput')
    tree.links.new(rl.outputs['Image'], gl.inputs['Image']); tree.links.new(gl.outputs['Image'], go.inputs[0])

def build3(expr='wink'):
    Mt = mats()
    img = os.path.join(TEX, 'face_%s.png' % expr)
    if not os.path.exists(img):
        import subprocess; subprocess.run([sys.executable, os.path.join(HERE, 'face_tex.py'), TEX], check=True)
    root = link(bpy.data.objects.new('Fia3', None))
    hp = link(bpy.data.objects.new('head3_piv', None)); hp.location = (0, 0.03, HZ - 0.55)
    head = head3(m_skin_face(img))
    hparts = [head] + eyes3d(head, expr) + hair3(Mt['hair']) + headphones3(Mt)
    for sx in (-1, 1): hparts.append(F.sphere('ear3', (0.455 * sx, 0.03, HZ - 0.1), (0.035, 0.06, 0.08), Mt['skin'], sub=1))
    for p in hparts: parent(p, hp)
    bparts = torso3(Mt)
    zS = HZ - 0.83
    # brazo derecho de Fia (izquierda de la pantalla) estirado hacia la cámara
    bparts += arm3(-1, (-0.44, 0.02, zS), (-0.7, -0.55, zS - 0.2), (-0.82, -1.3, zS - 0.22),
                   (-0.45, -0.55, 0.7), (0.1, 0.9, 0.35), 'reach', Mt)
    # brazo izquierdo de Fia (derecha de la pantalla): mano junto a la mejilla con el índice arriba
    bparts += arm3(1, (0.44, 0.02, zS), (0.6, -0.12, zS - 0.5), (0.4, -0.38, HZ - 0.62),
                   (-0.08, -0.05, 1.0), (0.45, 0.85, 0.0), 'index', Mt)
    for p in bparts: parent(p, root)
    parent(hp, root)
    hp.rotation_euler = Euler((math.radians(-4), math.radians(9), math.radians(-6)))
    return root

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/fia3.png'); ap.add_argument('--res', default='1080x1080')
    ap.add_argument('--samples', type=int, default=64); ap.add_argument('--expr', default='wink'); ap.add_argument('--blend'); ap.add_argument('--cam', default='selfie')
    a = ap.parse_args(argv)
    F.reset(); F.MATS.clear()
    build3(a.expr); bg_panels(); lights3()
    if a.cam == 'cara':
        F2.camera((0.0, -1.9, HZ - 0.1), (0.0, 0, HZ - 0.18), lens=55, focus=(0.0, -0.45, HZ - 0.15), fstop=2.8)
    else:
        F2.camera((-0.08, -2.55, HZ - 0.62), (0.02, 0, HZ - 0.42), lens=30, focus=(0.0, -0.4, HZ - 0.15), fstop=1.6)
    render3(tuple(int(x) for x in a.res.split('x')), a.out, a.samples)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)
    bpy.ops.render.render(write_still=True); print('RENDER OK', a.out)
