"""Fia v2 en estilo anime 3D tipo MMD: proporciones reales, ojos pintados, cabello por mechones,
sombras suaves y fondo desenfocado.

  python3 fia2.py --shot busto --expr happy --out fia.png [--res 1080x1920] [--samples 48]
Tomas: busto, selfie, cuerpo, panel, boveda. Expresiones: happy, wink, closed, neutral, talk_a/o/e/smile.
Las texturas de la cara se generan con face_tex.py (se crean solas si faltan).
"""
import bpy, bmesh, math, os, sys, argparse, random
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fia_build as F
from fia_build import hexc, mesh_obj, link, setmat, outline, smooth, text, glow, glass, parent

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.environ.get('FIA_TEX') or os.path.join(HERE, 'tex')
HZ, R = 5.3, 0.5

# ------------------------------------------------------------------ materiales
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree.nodes, m.node_tree.links

def soft_ramp(N, Lk, src, shade, base, p0=0.32, p1=0.5, extra=None):
    s2r = N.new('ShaderNodeShaderToRGB'); Lk.new(src, s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); Lk.new(s2r.outputs[0], bw.inputs[0])
    r = N.new('ShaderNodeValToRGB'); ce = r.color_ramp.elements
    ce[0].position = p0; ce[0].color = hexc(shade); ce[1].position = p1; ce[1].color = hexc(base)
    if extra:
        e = ce.new(extra[0]); e.color = hexc(extra[1])
    Lk.new(bw.outputs[0], r.inputs[0]); return r.outputs[0]

def m_toon(name, base, shade, rim=None, rim_w=0.25, p0=0.3, p1=0.5, gloss=0.0):
    if name in F.MATS: return F.MATS[name]
    m, N, Lk = node_mat(name)
    out = N.new('ShaderNodeOutputMaterial'); dif = N.new('ShaderNodeBsdfDiffuse')
    col = soft_ramp(N, Lk, dif.outputs[0], shade, base, p0, p1)
    if gloss:
        g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.25
        s2 = N.new('ShaderNodeShaderToRGB'); Lk.new(g.outputs[0], s2.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'; mx.inputs[0].default_value = gloss
        Lk.new(col, mx.inputs[6]); Lk.new(s2.outputs[0], mx.inputs[7]); col = mx.outputs[2]
    if rim:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = rim_w
        rr = N.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].position = 0.5; rr.color_ramp.elements[0].color = (0, 0, 0, 1)
        rr.color_ramp.elements[1].position = 0.75; rr.color_ramp.elements[1].color = (1, 1, 1, 1)
        Lk.new(lw.outputs['Facing'], rr.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(rr.outputs[0], mx.inputs[0])
        Lk.new(col, mx.inputs[6]); mx.inputs[7].default_value = hexc(rim); col = mx.outputs[2]
    em = N.new('ShaderNodeEmission'); Lk.new(col, em.inputs[0]); Lk.new(em.outputs[0], out.inputs[0])
    F.MATS[name] = m; return m

def m_face(img_path):
    """Piel con la cara pintada proyectada de frente."""
    name = 'face_' + os.path.basename(img_path)
    if name in F.MATS: return F.MATS[name]
    m, N, Lk = node_mat(name)
    out = N.new('ShaderNodeOutputMaterial'); dif = N.new('ShaderNodeBsdfDiffuse')
    skin = soft_ramp(N, Lk, dif.outputs[0], '#f3b8aa', '#ffe9df', 0.3, 0.5)
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs[0])
    ax = N.new('ShaderNodeMath'); ax.operation = 'ADD'; ax.inputs[1].default_value = 0.5; Lk.new(sep.outputs[0], ax.inputs[0])
    az = N.new('ShaderNodeMath'); az.operation = 'ADD'; az.inputs[1].default_value = 0.65; Lk.new(sep.outputs[2], az.inputs[0])
    cmb = N.new('ShaderNodeCombineXYZ'); Lk.new(ax.outputs[0], cmb.inputs[0]); Lk.new(az.outputs[0], cmb.inputs[1])
    it = N.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(img_path, check_existing=True); it.extension = 'CLIP'
    it.interpolation = 'Cubic'; Lk.new(cmb.outputs[0], it.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'LESS_THAN'; fr.inputs[1].default_value = -0.05; Lk.new(sep.outputs[1], fr.inputs[0])
    al = N.new('ShaderNodeMath'); al.operation = 'MULTIPLY'; Lk.new(it.outputs['Alpha'], al.inputs[0]); Lk.new(fr.outputs[0], al.inputs[1])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(al.outputs[0], mx.inputs[0]); Lk.new(skin, mx.inputs[6]); Lk.new(it.outputs['Color'], mx.inputs[7])
    em = N.new('ShaderNodeEmission'); Lk.new(mx.outputs[2], em.inputs[0]); Lk.new(em.outputs[0], out.inputs[0])
    F.MATS[name] = m; return m

def m_hair():
    if 'hair2' in F.MATS: return F.MATS['hair2']
    m, N, Lk = node_mat('hair2')
    out = N.new('ShaderNodeOutputMaterial'); dif = N.new('ShaderNodeBsdfDiffuse')
    s2r = N.new('ShaderNodeShaderToRGB'); Lk.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); Lk.new(s2r.outputs[0], bw.inputs[0])
    lit = N.new('ShaderNodeMapRange'); lit.inputs[1].default_value = 0.25; lit.inputs[2].default_value = 0.5; Lk.new(bw.outputs[0], lit.inputs[0])
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(uv.outputs[0], sep.inputs[0])
    # degradado de raíz (azul profundo) a puntas (azul claro)
    gl = N.new('ShaderNodeValToRGB'); e = gl.color_ramp.elements
    e[0].position = 0.0; e[0].color = hexc('#2459e6'); e[1].position = 1.0; e[1].color = hexc('#5aa9ff')
    Lk.new(sep.outputs[0], gl.inputs[0])
    gs = N.new('ShaderNodeValToRGB'); e = gs.color_ramp.elements
    e[0].position = 0.0; e[0].color = hexc('#122d8f'); e[1].position = 1.0; e[1].color = hexc('#2a66d8')
    Lk.new(sep.outputs[0], gs.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(lit.outputs[0], mx.inputs[0]); Lk.new(gs.outputs[0], mx.inputs[6]); Lk.new(gl.outputs[0], mx.inputs[7])
    # brillo del cabello (banda especular suave)
    g = N.new('ShaderNodeBsdfAnisotropic') if hasattr(bpy.types, 'ShaderNodeBsdfAnisotropic') else N.new('ShaderNodeBsdfGlossy')
    try: g.inputs['Roughness'].default_value = 0.32
    except Exception: pass
    s2 = N.new('ShaderNodeShaderToRGB'); Lk.new(g.outputs[0], s2.inputs[0])
    b2 = N.new('ShaderNodeRGBToBW'); Lk.new(s2.outputs[0], b2.inputs[0])
    sp = N.new('ShaderNodeMapRange'); sp.inputs[1].default_value = 0.18; sp.inputs[2].default_value = 0.6
    sp.inputs[3].default_value = 0; sp.inputs[4].default_value = 0.55; Lk.new(b2.outputs[0], sp.inputs[0])
    ad = N.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'SCREEN'; Lk.new(sp.outputs[0], ad.inputs[0])
    Lk.new(mx.outputs[2], ad.inputs[6]); ad.inputs[7].default_value = hexc('#c9ecff')
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.3
    rr = N.new('ShaderNodeMapRange'); rr.inputs[1].default_value = 0.55; rr.inputs[2].default_value = 0.9; rr.inputs[4].default_value = 0.45
    Lk.new(lw.outputs['Facing'], rr.inputs[0])
    rim = N.new('ShaderNodeMix'); rim.data_type = 'RGBA'; rim.blend_type = 'SCREEN'; Lk.new(rr.outputs[0], rim.inputs[0])
    Lk.new(ad.outputs[2], rim.inputs[6]); rim.inputs[7].default_value = hexc('#7fc8ff')
    em = N.new('ShaderNodeEmission'); Lk.new(rim.outputs[2], em.inputs[0]); Lk.new(em.outputs[0], out.inputs[0])
    F.MATS['hair2'] = m; return m

def M():
    return dict(
        skin=m_toon('skin2', '#ffe9df', '#f3b8aa', rim='#fff4ee', rim_w=0.15),
        cloth=m_toon('cloth', '#1b2547', '#0a0f24', rim='#3e6be0', rim_w=0.22, gloss=0.25),
        cloth2=m_toon('cloth2', '#232f5c', '#0e1530', rim='#5a86ff', rim_w=0.2, gloss=0.2),
        tie=m_toon('tie2', '#1f6bff', '#123fae', rim='#8fc2ff', rim_w=0.2, gloss=0.35),
        dark=m_toon('dark2', '#141a30', '#070a16', rim='#4a7dff', rim_w=0.25, gloss=0.4),
        glow=glow('glow2', '#3b95ff', 7.0), glow_s=glow('glow2s', '#7cc4ff', 4.0), white=glow('white2', '#ffffff', 1.2),
        hair=m_hair(),
    )

# ------------------------------------------------------------------ geometría
def loft(name, rings, mat, cap_top=False, cap_bot=False, seg=40):
    """Superficie a partir de anillos elípticos: (z, rx, ry, cy[, cx])."""
    bm = bmesh.new(); prev = None; first = last = None
    for k, rg in enumerate(rings):
        z, rx, ry, cy = rg[:4]; cx = rg[4] if len(rg) > 4 else 0
        ring = [bm.verts.new((cx + rx * math.cos(2 * math.pi * i / seg), cy + ry * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
        if prev:
            for i in range(seg):
                bm.faces.new((prev[i], prev[(i + 1) % seg], ring[(i + 1) % seg], ring[i]))
        else: first = ring
        prev = ring
    last = prev
    if cap_bot: bm.faces.new(first[::-1])
    if cap_top: bm.faces.new(last)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm); setmat(o, mat); return o

def tube(name, pts, radii, mat, seg=20, sub=2, caps=True):
    """Tubo suave por una lista de puntos (brazos, piernas, dedos)."""
    pts = [Vector(p) for p in pts]; bm = bmesh.new(); rings = []
    up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(up if abs(t.dot(up)) < 0.95 else Vector((1, 0, 0))).normalized(); b = t.cross(a).normalized()
        r = radii[i]; rx, ry = (r, r) if not isinstance(r, tuple) else r
        rings.append([bm.verts.new(p + a * math.cos(2 * math.pi * j / seg) * rx + b * math.sin(2 * math.pi * j / seg) * ry) for j in range(seg)])
    for k in range(len(rings) - 1):
        for j in range(seg):
            bm.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j]))
    c0 = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * radii[0] * 0.6 if not isinstance(radii[0], tuple) else pts[0])
    c1 = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * (radii[-1] if not isinstance(radii[-1], tuple) else radii[-1][0]) * 0.6)
    for j in range(seg):
        if caps: bm.faces.new((rings[0][(j + 1) % seg], rings[0][j], c0)); bm.faces.new((rings[-1][j], rings[-1][(j + 1) % seg], c1))
    if not caps: bm.verts.remove(c0); bm.verts.remove(c1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm); setmat(o, mat); smooth(o, sub); return o

def head_mesh(mat):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=R)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0.04:
            t = min(1.0, (0.04 - z) / 0.5)
            front = max(0.0, min(1.0, (-y + 0.1) / 0.35))
            k = 1 - (0.4 * t ** 1.6) * (0.35 + 0.65 * front)
            v.co.x = x * k
            v.co.z = 0.04 - (0.04 - z) * (1 + 0.12 * front)       # cara un poco más larga
            if y < 0: v.co.y = y * (1 - 0.12 * t) - 0.02 * t * front  # barbilla apenas hacia delante
        if y < -0.25:
            v.co.y = -0.25 + (y + 0.25) * 0.72                         # cara más plana (anime)
        v.co.x *= 0.95
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj('head', bm); setmat(o, mat); smooth(o, 2); o.location = (0, 0, HZ); return o

def ribbon(name, pts, widths, mat, lift=0.012, thick=0.012, normals=None, center=None):
    """Mechón de cabello: cinta curva que sigue los puntos, con UV a lo largo (raíz 0 -> punta 1)."""
    pts = [Vector(p) for p in pts]; n = len(pts); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    rows = []
    c = Vector(center) if center else Vector((0, 0, HZ))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nr = (normals[i] if normals else (p - c)).normalized()
        w = t.cross(nr).normalized(); hw = widths[i] / 2
        rows.append([bm.verts.new(p - w * hw), bm.verts.new(p + nr * lift * (widths[i] / max(widths))), bm.verts.new(p + w * hw)])
    for i in range(n - 1):
        for j in range(2):
            f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = (ii / (n - 1), jj / 2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm)
    if o.data.polygons and o.data.polygons[0].normal.dot(pts[0] - c) < 0:
        for p in o.data.polygons: p.flip()
    setmat(o, mat)
    sol = o.modifiers.new('th', 'SOLIDIFY'); sol.thickness = thick; sol.offset = -1
    smooth(o, 2); return o

def sph(az, el, r, cz=HZ, cy=0.0):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e) * r, cy - math.cos(a) * math.cos(e) * r, cz + math.sin(e) * r))

def lock(name, az0, el0, az1, el1, r0, r1, w, mat, hang=0.0, hang_out=0.0, curl=0.0, n=9, wtip=0.0, center_y=0.0):
    """Mechón desde la coronilla siguiendo el cráneo; luego cae (hang) separándose un poco (hang_out)."""
    pts, ws, nor = [], [], []
    for i in range(n):
        t = i / (n - 1); tt = t
        az = az0 + (az1 - az0) * tt + curl * math.sin(math.pi * t)
        el = el0 + (el1 - el0) * tt
        r = r0 + (r1 - r0) * tt
        p = sph(az, el, r, cy=center_y)
        if hang and t > 0.55:
            k = (t - 0.55) / 0.45
            out = Vector((p.x, p.y - center_y, 0)).normalized()
            p = p + Vector((0, 0, -hang * k * k)) + out * hang_out * k
        pts.append(p); nor.append((p - Vector((0, center_y, HZ))))
        ws.append(w * (1 - t ** 1.6) + wtip * t + 0.004)
    return ribbon(name, pts, ws, mat, normals=nor)

def build_hair(mat):
    parts = []
    # casquete base (evita huecos entre mechones)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=28, radius=R * 1.06)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y < -0.12 and v.co.z < 0.18) or v.co.z < -0.32], context='VERTS')
    cap = mesh_obj('hair_cap', bm); cap.location = (0, 0.015, HZ + 0.03); setmat(cap, mat)
    uvl = cap.data.uv_layers.new(name='UVMap')
    for lp in cap.data.loops:
        z = cap.data.vertices[lp.vertex_index].co.z; uvl.data[lp.index].uv = (max(0, 0.45 - z) * 0.6, 0)
    smooth(cap, 2); parts.append(cap)
    # volumen del bob (relleno liso debajo de los mechones)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=28, radius=R * 1.1)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y < 0.02 and v.co.z < 0.2) or v.co.z < -0.5], context='VERTS')
    for v in bm.verts:
        if v.co.z < -0.15:
            f = 1 + (-0.15 - v.co.z) * 0.2; v.co.x *= f; v.co.y *= f
    bob = mesh_obj('hair_bob', bm); bob.location = (0, 0.03, HZ + 0.0); setmat(bob, mat)
    uvb = bob.data.uv_layers.new(name='UVMap')
    for lp in bob.data.loops:
        z = bob.data.vertices[lp.vertex_index].co.z; uvb.data[lp.index].uv = (min(1, max(0, (0.5 - z) / 1.1)), 0)
    bob.modifiers.new('th', 'SOLIDIFY').thickness = 0.03; smooth(bob, 2); parts.append(bob)
    # flequillo en capas, puntiagudo, con apertura entre los ojos
    bangs = [(-62, 4, .17), (-48, 0, .17), (-35, 8, .16), (-22, 2, .17), (-10, 12, .14), (2, 6, .15), (13, 14, .13),
             (26, 3, .17), (39, 9, .16), (52, 1, .17), (64, 6, .16), (-28, 18, .1), (20, 20, .1), (-5, 22, .09)]
    for az, el1, w in bangs:
        parts.append(lock('bang', az * 0.55, 78, az, el1, R * 1.07, R * 1.075, w * 1.3, mat, curl=-az * 0.06))
    # mechones laterales delante de las orejas (llegan a la barbilla)
    for sx in (-1, 1):
        parts.append(lock('side', 40 * sx, 70, 70 * sx, -20, R * 1.07, R * 1.1, 0.22, mat, hang=0.5, hang_out=0.03, curl=4 * sx, wtip=0.1))
        parts.append(lock('side', 52 * sx, 72, 80 * sx, -22, R * 1.08, R * 1.12, 0.24, mat, hang=0.45, hang_out=0.05, wtip=0.11))
        parts.append(lock('side', 64 * sx, 74, 92 * sx, -22, R * 1.09, R * 1.15, 0.26, mat, hang=0.4, hang_out=0.0, wtip=0.12))
    # parte de atrás: corte bob a la altura de la nuca, con las puntas hacia dentro
    for k, az in enumerate(range(84, 277, 9)):
        parts.append(lock('back', az * 0.3 + 120 * 0.7 if False else 180 + (az - 180) * 0.4, 80, az, -18 - (k % 3) * 4,
                          R * 1.08, R * 1.18, 0.26, mat, hang=0.3, hang_out=-0.04, center_y=0.0, wtip=0.14))
    for k, az in enumerate(range(-88, 89, 22)):
        if abs(az) < 60: continue
        parts.append(lock('mid', az * 0.7, 75, az * 1.1, 5, R * 1.08, R * 1.12, 0.2, mat))
    # capa superior (da volumen y brillo)
    for az in range(0, 360, 30):
        parts.append(lock('top', az, 86, az + 8, 40, R * 1.075, R * 1.1, 0.2, mat))
    # mechón rebelde
    q = [Vector((0.03, -0.02, HZ + R * 1.07)), Vector((0.1, -0.06, HZ + R * 1.25)), Vector((0.2, -0.02, HZ + R * 1.28)), Vector((0.26, 0.04, HZ + R * 1.2))]
    parts.append(ribbon('ahoge', q, [0.07, 0.06, 0.04, 0.005], mat, normals=[Vector((0, -1, 0.3))] * 4))
    for p in parts: outline(p, 0.0045)
    return parts

def headphones(Mt):
    parts = []
    for sx in (-1, 1):
        cx = 0.53 * sx
        cup = F.cyl('cup2', (cx, 0.02, HZ - 0.06), 0.15, 0.14, 0.11, Mt['dark'], seg=6, rot=(0, math.pi / 2, 0), sub=0)
        bv = cup.modifiers.new('bev', 'BEVEL'); bv.width = 0.025; bv.segments = 3; bv.limit_method = 'ANGLE'
        outline(cup, 0.005); parts.append(cup)
        ring = F.cyl('cupglow', (cx + 0.058 * sx, 0.02, HZ - 0.06), 0.118, 0.118, 0.01, Mt['glow'], seg=6, rot=(0, math.pi / 2, 0), sub=0)
        inner = F.cyl('cupin', (cx + 0.062 * sx, 0.02, HZ - 0.06), 0.1, 0.1, 0.012, Mt['dark'], seg=6, rot=(0, math.pi / 2, 0), sub=0)
        parts += [ring, inner]
        parts.append(text('cupfi2', 'Fi', (cx + 0.07 * sx, 0.02, HZ - 0.06), 0.1, Mt['white'], rot=(math.pi / 2, 0, math.pi / 2 * sx)))
        # pieza angular sobre la oreja (como en el diseño de Fia)
        blk = F.box('hp_blk', (0.47 * sx, 0.06, HZ + 0.3), (0.08, 0.13, 0.24), Mt['dark'], bev=0.02, rot=(0, math.radians(-22 * sx), 0))
        outline(blk, 0.004); parts.append(blk)
        parts.append(F.box('hp_glow', (0.508 * sx, 0.06, HZ + 0.31), (0.008, 0.135, 0.2), Mt['glow'], bev=0.003, rot=(0, math.radians(-22 * sx), 0)))
        parts.append(text('hpfi', 'Fi', (0.512 * sx, 0.06, HZ + 0.31), 0.065, Mt['white'], rot=(math.pi / 2, math.radians(-22 * sx) * 0, math.pi / 2 * sx)))
    # micrófono
    q = [Vector((-0.58, -0.02, HZ - 0.12)), Vector((-0.5, -0.26, HZ - 0.3)), Vector((-0.3, -0.38, HZ - 0.38)), Vector((-0.17, -0.4, HZ - 0.4))]
    parts.append(tube('mic2', q, [0.012, 0.011, 0.01, 0.01], Mt['dark'], seg=10, sub=1))
    parts.append(F.sphere('mictip2', (-0.15, -0.405, HZ - 0.4), (0.03, 0.024, 0.022), Mt['glow'], sub=1))
    return parts

ARM_POSES = {
    # puntos: hombro, codo, muñeca (relativos a la articulación del hombro, con el lado sx aplicado en x)
    'idle':  [(0, 0, 0), (0.1, 0.02, -0.68), (0.14, -0.05, -1.32)],
    'peace': [(0, 0, 0), (0.18, -0.25, -0.55), (0.02, -0.55, -0.05)],     # mano cerca del pecho haciendo la V
    'point': [(0, 0, 0), (0.5, -0.3, -0.4), (1.0, -0.55, -0.2)],
    'reach': [(0, 0, 0), (0.2, -0.6, -0.28), (0.3, -1.25, -0.12)],         # brazo hacia la cámara (selfie)
    'wave':  [(0, 0, 0), (0.45, -0.05, 0.25), (0.55, -0.15, 0.9)],
}

def hand(name, wrist, dir_v, up_v, sx, Mt, gesture='open'):
    """Mano estilizada con dedos (tubos)."""
    parts = []; d = Vector(dir_v).normalized(); u = Vector(up_v).normalized(); s = d.cross(u).normalized() * sx
    w = Vector(wrist)
    palm = tube(name + '_palm', [w, w + d * 0.07, w + d * 0.13], [(0.042, 0.022), (0.05, 0.024), (0.048, 0.022)], Mt['skin'], seg=16, sub=2)
    parts.append(palm)
    fingers = [(-0.033, 0.075), (-0.011, 0.085), (0.011, 0.08), (0.032, 0.065)]
    for i, (off, ln) in enumerate(fingers):
        base = w + d * 0.13 + s * off
        ext = gesture == 'open' or (gesture == 'peace' and i in (0, 1)) or (gesture == 'point' and i == 0)
        if ext:
            spread = s * (off * 0.6 if gesture == 'peace' else off * 0.15)
            q = [base, base + d * ln * 0.5 + spread * 0.5, base + d * ln + spread]
        else:
            q = [base, base + d * 0.035 - u * 0.02, base + d * 0.03 - u * 0.05]
        parts.append(tube(name + '_f', q, [0.011, 0.01, 0.009], Mt['skin'], seg=10, sub=1))
    th = w + d * 0.04 - s * 0.045
    tq = [th, th + d * 0.03 - s * 0.03 - u * 0.02, th + d * 0.06 - s * 0.035 - u * 0.03] if gesture != 'open' else [th, th + d * 0.02 - s * 0.04, th + d * 0.05 - s * 0.06]
    parts.append(tube(name + '_th', tq, [0.013, 0.012, 0.01], Mt['skin'], seg=10, sub=1))
    for p in parts: outline(p, 0.003)
    return parts

def arm(sx, pose, Mt, gesture='open'):
    parts = []; S0 = Vector((0.44 * sx, 0.02, HZ - 0.83))
    P = [S0 + Vector((p[0] * sx, p[1], p[2])) for p in ARM_POSES[pose]]
    sh, el, wr = P
    up = sh + (el - sh) * 0.5; fo = el + (wr - el) * 0.5
    a = tube('arm', [sh + Vector((0, 0, 0.02)), up, el, fo, wr], [0.085, 0.07, 0.055, 0.052, 0.038], Mt['skin'], seg=20)
    outline(a, 0.004); parts.append(a)
    # brazalete Fi y manga separada (negra con borde brillante)
    ab = up + (el - up) * 0.2; dirv = (el - sh).normalized()
    band = F.cyl('band', ab, 0.078, 0.078, 0.07, Mt['cloth'], seg=24, sub=1)
    band.rotation_euler = dirv.to_track_quat('Z', 'Y').to_euler(); outline(band, 0.003); parts.append(band)
    d2 = (wr - el).normalized(); L = (wr - el).length
    sl_c = el + d2 * (L * 0.55)
    sl = F.cyl('sleeve2', sl_c, 0.14, 0.075, L * 0.95, Mt['cloth'], seg=28, sub=1, caps=False)
    sl.rotation_euler = (-d2).to_track_quat('Z', 'Y').to_euler()
    so = sl.modifiers.new('th', 'SOLIDIFY'); so.thickness = 0.012; sl.modifiers.move(len(sl.modifiers) - 1, 0)
    outline(sl, 0.004); parts.append(sl)
    cuff = F.cyl('cuff2', sl_c + d2 * (L * 0.47), 0.142, 0.142, 0.018, Mt['glow'], seg=28, sub=0, caps=False)
    cuff.rotation_euler = d2.to_track_quat('Z', 'Y').to_euler(); parts.append(cuff)
    upv = Vector((0, -1, 0)) if pose in ('idle',) else Vector((0, 0, 1))
    parts += hand('hand', wr, d2, (d2.cross(Vector((sx, 0, 0))).normalized() if pose != 'idle' else Vector((0, -1, 0))), sx, Mt, gesture)
    return parts

def body(Mt, pose_r='idle', pose_l='idle', gest_r='open', gest_l='open'):
    parts = []
    # cuello
    n = tube('neck2', [(0, 0.05, HZ - 0.35), (0, 0.045, HZ - 0.55), (0, 0.035, HZ - 0.72)], [0.12, 0.118, 0.13], Mt['skin'], seg=24)
    outline(n, 0.004); parts.append(n)
    z0 = HZ - 0.68
    rings = [(z0 + 0.02, 0.1, 0.09, 0.035), (z0 - 0.04, 0.2, 0.12, 0.03), (z0 - 0.09, 0.38, 0.15, 0.02), (z0 - 0.14, 0.47, 0.17, 0.02),
             (z0 - 0.22, 0.47, 0.18, 0.02), (z0 - 0.34, 0.41, 0.2, 0.0), (z0 - 0.5, 0.37, 0.215, -0.02), (z0 - 0.66, 0.35, 0.21, -0.015),
             (z0 - 0.82, 0.3, 0.18, 0.0), (z0 - 1.0, 0.27, 0.16, 0.01), (z0 - 1.18, 0.32, 0.18, 0.01), (z0 - 1.38, 0.39, 0.2, 0.01),
             (z0 - 1.55, 0.4, 0.2, 0.01), (z0 - 1.68, 0.36, 0.19, 0.01)]
    sk = loft('torso_skin', rings, Mt['skin'], cap_bot=True); smooth(sk, 2); outline(sk, 0.004); parts.append(sk)
    # blusa sin mangas: misma forma un poco más grande, sin hombros
    halter = [0.13, 0.17, 0.24, 0.31, 0.38]
    cl = [(z, (halter[i] if i < len(halter) else rx * 1.03 + 0.008), ry * 1.05 + 0.01, cy) for i, (z, rx, ry, cy) in enumerate(rings[0:11])]
    top = loft('top2', cl, Mt['cloth'])
    so = top.modifiers.new('th', 'SOLIDIFY'); so.thickness = 0.01; smooth(top, 2); outline(top, 0.004); parts.append(top)
    # cuello alto de la blusa con solapas
    col = F.cyl('collar2', (0, 0.03, z0 + 0.0), 0.11, 0.105, 0.09, Mt['cloth'], seg=32, sub=1); outline(col, 0.004); parts.append(col)
    parts.append(F.cyl('collarglow2', (0, 0.03, z0 + 0.046), 0.112, 0.112, 0.008, Mt['glow'], seg=32, sub=0, caps=False))
    for sx in (-1, 1):
        bm = bmesh.new()
        a = bm.verts.new((0.005 * sx, -0.115, z0 + 0.03)); b = bm.verts.new((0.13 * sx, -0.07, z0 + 0.02)); c = bm.verts.new((0.07 * sx, -0.165, z0 - 0.1))
        bm.faces.new((a, b, c) if sx > 0 else (a, c, b)); f = mesh_obj('lapel', bm); setmat(f, Mt['cloth2'])
        f.modifiers.new('t', 'SOLIDIFY').thickness = 0.012; outline(f, 0.004); parts.append(f)
        parts.append(tube('lapglow', [(0.13 * sx, -0.075, z0 + 0.02), (0.07 * sx, -0.17, z0 - 0.1)], [0.005, 0.005], Mt['glow'], seg=6, sub=0))
        # bordes brillantes de la sisa
        q = [(0.12 * sx, -0.135, z0 - 0.02), (0.2 * sx, -0.175, z0 - 0.15), (0.3 * sx, -0.19, z0 - 0.27), (0.37 * sx, -0.14, z0 - 0.37)]
        parts.append(tube('armhole', q, [0.006] * 4, Mt['glow'], seg=6, sub=1))
    # corbata
    k = F.box('knot2', (0, -0.15, z0 - 0.05), (0.055, 0.035, 0.06), Mt['tie'], bev=0.015); outline(k, 0.003); parts.append(k)
    bm = bmesh.new(); pts = [(-0.03, z0 - 0.07), (0.03, z0 - 0.07), (0.065, z0 - 0.62), (0, z0 - 0.7), (-0.065, z0 - 0.62)]
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]; bm.faces.new(vs)
    tie = mesh_obj('tie2', bm); tie.location = (0, -0.29, 0); setmat(tie, Mt['tie'])
    tie.modifiers.new('t', 'SOLIDIFY').thickness = 0.015; outline(tie, 0.003); parts.append(tie)
    parts.append(text('tiefi2', 'Fi', (0, -0.33, z0 - 0.52), 0.07, Mt['white'], rot=(math.radians(82), 0, 0)))
    parts.append(text('chest2', 'Fi.OS', (0.19, -0.235, z0 - 0.42), 0.06, Mt['white'], rot=(math.radians(88), 0, math.radians(-14))))
    # falda tableada
    sk_r = []
    for i, (zz, r) in enumerate(((z0 - 1.1, 0.3), (z0 - 1.25, 0.4), (z0 - 1.45, 0.52), (z0 - 1.62, 0.6))):
        sk_r.append((zz, r, r * 0.75, 0.01))
    bm = bmesh.new(); seg = 48; prev = None
    for zz, rx, ry, cy in sk_r:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; pleat = 1 + (0.06 if i % 2 else -0.02) * ((z0 - 1.1 - zz) / 0.52)
            ring.append(bm.verts.new((rx * pleat * math.cos(a), cy + ry * pleat * math.sin(a), zz)))
        if prev:
            for i in range(seg): bm.faces.new((prev[i], prev[(i + 1) % seg], ring[(i + 1) % seg], ring[i]))
        prev = ring
    skirt = mesh_obj('skirt2', bm); setmat(skirt, Mt['cloth']); skirt.modifiers.new('t', 'SOLIDIFY').thickness = 0.012
    smooth(skirt, 1); outline(skirt, 0.004); parts.append(skirt)
    hem = F.cyl('hem2', (0, 0.01, z0 - 1.615), 0.62, 0.62, 0.016, Mt['glow'], seg=48, sub=0, caps=False); hem.scale = (1, 0.77, 1); parts.append(hem)
    # piernas y botas
    for sx in (-1, 1):
        lg = tube('leg2', [(0.17 * sx, 0.01, z0 - 1.5), (0.16 * sx, 0.0, z0 - 2.3), (0.14 * sx, -0.01, z0 - 2.95), (0.13 * sx, 0.01, z0 - 3.55), (0.12 * sx, 0.03, z0 - 4.15)],
                  [0.19, 0.15, 0.105, 0.115, 0.07], Mt['skin'], seg=20); outline(lg, 0.004); parts.append(lg)
        bt = tube('boot2', [(0.14 * sx, -0.01, z0 - 2.85), (0.13 * sx, 0.01, z0 - 3.55), (0.12 * sx, 0.03, z0 - 4.15), (0.12 * sx, 0.03, z0 - 4.3)],
                  [0.125, 0.128, 0.085, 0.09], Mt['dark'], seg=20); outline(bt, 0.005); parts.append(bt)
        ft = tube('foot2', [(0.12 * sx, 0.06, z0 - 4.32), (0.12 * sx, -0.08, z0 - 4.36), (0.12 * sx, -0.2, z0 - 4.39)], [(0.085, 0.06), (0.08, 0.055), (0.055, 0.035)], Mt['dark'], seg=16)
        outline(ft, 0.005); parts.append(ft)
        parts.append(F.cyl('bootglow2', (0.14 * sx, -0.01, z0 - 2.86), 0.128, 0.128, 0.014, Mt['glow'], seg=24, sub=0, caps=False))
    parts += arm(1, pose_r, Mt, gest_r); parts += arm(-1, pose_l, Mt, gest_l)
    return parts

def build_fia2(expr='happy', pose_r='idle', pose_l='idle', gest_r='open', gest_l='open', tilt=(0, 0, 0), loc=(0, 0, 0), rot_z=0):
    Mt = M()
    face_img = os.path.join(TEX, 'face_%s.png' % expr)
    if not os.path.exists(face_img):
        import subprocess; subprocess.run([sys.executable, os.path.join(HERE, 'face_tex.py'), TEX], check=True)
    root = link(bpy.data.objects.new('Fia2', None))
    hp = link(bpy.data.objects.new('head_piv2', None)); hp.location = (0, 0.03, HZ - 0.55)
    head = head_mesh(m_face(face_img)); outline(head, 0.004)
    hparts = [head] + build_hair(Mt['hair']) + headphones(Mt)
    for sx in (-1, 1):
        ear = F.sphere('ear', (0.455 * sx, 0.03, HZ - 0.1), (0.035, 0.06, 0.08), Mt['skin'], sub=1); hparts.append(ear)
    for p in hparts: parent(p, hp)
    bparts = body(Mt, pose_r, pose_l, gest_r, gest_l)
    for p in bparts: parent(p, root)
    parent(hp, root)
    hp.rotation_euler = Euler([math.radians(a) for a in tilt])
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rot_z))
    return root, hp

# ------------------------------------------------------------------ escenas
def bokeh_bg(seed=1, n=70, y=(3, 9), spread=4.5, zr=(1.5, 8)):
    rnd = random.Random(seed)
    for i in range(n):
        p = (rnd.uniform(-spread, spread), rnd.uniform(*y), rnd.uniform(*zr)); s = rnd.uniform(0.03, 0.12)
        c = rnd.choice(['#2f8bff', '#4aa3ff', '#7cc4ff', '#1a6dff', '#9fd0ff'])
        F.sphere('bk', p, (s, s, s), glow('bk' + c, c, rnd.uniform(2, 6)), sub=0)

def room(theme='lobby'):
    F.backdrop('#0d2a66', '#030a1f')
    bpy.data.objects['back'].location = (0, 9, 4); bpy.data.objects['back'].scale = (18, 9, 1)
    bokeh_bg()
    # paneles de la app al fondo (salen desenfocados)
    F.logo_panel((-1.9, 4.2, 6.1), 1.2, rot_z=18)
    F.ui_menu((2.1, 4.4, 5.0), rot_z=-18)
    F.bubble((-2.0, 3.6, 4.2), ['¡Hola! Soy Fia', '¿En qué te ayudo hoy?'], rot_z=16, w=1.6, h=0.8)
    g = F.grid_floor(z=0.0)

def camera(loc, tgt, lens=50, focus=None, fstop=2.0):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam'); cam.lens = lens
    co = link(bpy.data.objects.new('cam', cam)); co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    if focus is not None:
        cam.dof.use_dof = True; cam.dof.focus_distance = (Vector(focus) - Vector(loc)).length; cam.dof.aperture_fstop = fstop
    return co

def lights():
    sc = bpy.context.scene; F.world('#1b2a55', 0.9)
    sun = bpy.data.lights.new('key', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(0.6); sun.color = (1.0, 0.97, 0.95)
    s = link(bpy.data.objects.new('key', sun)); s.rotation_euler = (math.radians(48), math.radians(-12), math.radians(-28))

def render_setup(res, out, samples):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = out
    try:
        sc.eevee.use_shadows = True; sc.eevee.shadow_resolution_scale = 1.0
    except Exception: pass
    tree = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); sc.compositing_node_group = tree
    N = tree.nodes; rl = N.new('CompositorNodeRLayers'); gl = N.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Bloom'
    for k, v in (('Threshold', 0.85), ('Strength', 0.5), ('Size', 0.55)):
        try: gl.inputs[k].default_value = v
        except Exception: pass
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); go = N.new('NodeGroupOutput')
    tree.links.new(rl.outputs['Image'], gl.inputs['Image']); tree.links.new(gl.outputs['Image'], go.inputs[0])

SHOTS = {
    # nombre: (pose der, pose izq, gesto der, gesto izq, inclinación cabeza, cámara, objetivo, lente, apertura)
    'busto':  ('idle', 'idle', 'open', 'open', (0, 6, 0), (0.25, -3.4, HZ - 0.3), (0, 0, HZ - 0.45), 55, 2.2),
    'selfie': ('peace', 'reach', 'peace', 'open', (-6, 10, 0), (-0.25, -2.5, HZ + 0.35), (0, 0, HZ - 0.4), 40, 2.0),
    'cuerpo': ('wave', 'idle', 'open', 'open', (0, 6, 0), (0.0, -9.0, 3.4), (0, 0, 3.0), 45, 4.0),
    'panel':  ('point', 'idle', 'point', 'open', (0, -5, -10), (0.6, -4.6, HZ - 0.7), (0.4, 0, HZ - 0.9), 45, 2.8),
}

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--shot', default='busto'); ap.add_argument('--expr', default='happy')
    ap.add_argument('--out', default='/tmp/fia2.png'); ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=48); ap.add_argument('--blend')
    a = ap.parse_args(argv)
    F.reset(); F.MATS.clear()
    pr, pl, gr, gl_, tilt, cl, ct, lens, fs = SHOTS[a.shot]
    root, hp = build_fia2(a.expr, pr, pl, gr, gl_, tilt=tilt)
    room(); lights()
    if a.shot == 'panel':
        F.phone((1.75, 0.5, HZ - 1.0), os.path.join(HERE, 'screen-home.png'), rot_z=-26, h=1.75)
    camera(cl, ct, lens, focus=(0, -0.3, HZ - 0.2) if a.shot != 'cuerpo' else (0, 0, 3.2), fstop=fs)
    render_setup(tuple(int(x) for x in a.res.split('x')), a.out, a.samples)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)
    bpy.ops.render.render(write_still=True); print('RENDER OK', a.out)
