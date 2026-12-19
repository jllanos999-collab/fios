"""Fia 3D para Fi.OS: personaje estilo anime (toon) y tres escenarios.

Uso (con el módulo bpy de Blender 5.x, `pip install bpy`):
  python3 fia_build.py --scene lobby --out render.png [--res 1080x1920] [--blend fia.blend]
Escenarios: lobby (sala holográfica), panel (finanzas con el teléfono), boveda (metas y ahorro).
"""
import bpy, bmesh, math, sys, os, argparse
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
HZ = 1.62          # centro de la cabeza
HR = 0.5           # radio de la cabeza

# ---------------------------------------------------------------- utilidades
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def hexc(h, a=1.0):
    h = h.lstrip('#'); r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)

MATS = {}
def toon(name, base, shade=None, rim=None, rim_w=0.35, emit=0.0):
    """Material toon: dos tonos + borde brillante opcional (estilo anime)."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    dif = N.new('ShaderNodeBsdfDiffuse')
    s2r = N.new('ShaderNodeShaderToRGB')
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = hexc(shade or base)
    cr.elements[1].position = 0.12; cr.elements[1].color = hexc(base)
    Lk.new(dif.outputs[0], s2r.inputs[0]); Lk.new(s2r.outputs[0], ramp.inputs[0])
    col = ramp.outputs[0]
    if rim:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = rim_w
        r2 = N.new('ShaderNodeValToRGB'); r2.color_ramp.interpolation = 'CONSTANT'
        r2.color_ramp.elements[0].color = (0, 0, 0, 1); r2.color_ramp.elements[1].position = 0.55
        r2.color_ramp.elements[1].color = (1, 1, 1, 1)
        Lk.new(lw.outputs['Facing'], r2.inputs[0])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        Lk.new(r2.outputs[0], mix.inputs[0]); Lk.new(col, mix.inputs[6])
        mix.inputs[7].default_value = hexc(rim); col = mix.outputs[2]
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0 + emit
    Lk.new(col, em.inputs[0]); Lk.new(em.outputs[0], out.inputs[0])
    MATS[name] = m; return m

def glow(name, c, s=4.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission')
    e.inputs[0].default_value = hexc(c); e.inputs[1].default_value = s
    m.node_tree.links.new(e.outputs[0], o.inputs[0]); MATS[name] = m; return m

def glass(name, c, a=0.35, s=0.6):
    """Panel holográfico semitransparente."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; Lk = m.node_tree.links; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); t = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = a
    e.inputs[0].default_value = hexc(c); e.inputs[1].default_value = s
    Lk.new(t.outputs[0], mx.inputs[1]); Lk.new(e.outputs[0], mx.inputs[2]); Lk.new(mx.outputs[0], o.inputs[0])
    m.surface_render_method = 'BLENDED'; MATS[name] = m; return m

def outline_mat():
    if 'outline' in MATS: return MATS['outline']
    m = glow('outline', '#050a1c', 1.0); m.use_backface_culling = True; return m

def setmat(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

def outline(o, t=0.012):
    """Contorno de anime con la técnica de casco invertido."""
    if o.type != 'MESH': return o
    o.data.materials.append(outline_mat())
    md = o.modifiers.new('outline', 'SOLIDIFY'); md.thickness = -t; md.offset = 1
    md.use_flip_normals = True; md.material_offset = len(o.data.materials) - 1; md.use_rim = False
    return o

def smooth(o, lv=2):
    for p in o.data.polygons: p.use_smooth = True
    if lv:
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = lv; s.render_levels = lv
    return o

def link(o, col=None):
    (col or bpy.context.scene.collection).objects.link(o); return o

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))

def sphere(name, loc, scl, mat, seg=32, ring=16, sub=1):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1)
    o = mesh_obj(name, bm); o.location = loc; o.scale = scl; setmat(o, mat); smooth(o, sub); return o

def cyl(name, loc, r1, r2, d, mat, seg=32, rot=(0, 0, 0), sub=1, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r1, radius2=r2, depth=d)
    o = mesh_obj(name, bm); o.location = loc; o.rotation_euler = rot; setmat(o, mat); smooth(o, sub); return o

def box(name, loc, size, mat, bev=0.02, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    o = mesh_obj(name, bm); o.location = loc; o.scale = size; o.rotation_euler = rot; setmat(o, mat)
    if bev:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bev; b.segments = 3; b.limit_method = 'NONE'
    return o

def text(name, body, loc, size, mat, rot=(math.pi / 2, 0, 0), align='CENTER', bold=True, space=None):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    if space: cu.space_character = space        # separación entre letras
    cu.align_x = align; cu.align_y = 'CENTER'
    f = os.path.join(HERE, 'font-bold.otf')
    if bold and os.path.exists(f): cu.font = bpy.data.fonts.load(f, check_existing=True)
    o = link(bpy.data.objects.new(name, cu)); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat); return o

def curve_tube(name, pts, r, mat, taper=True, res=6, radii=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.resolution_u = res
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    n = len(pts)
    for i, (p, bp) in enumerate(zip(pts, sp.bezier_points)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = radii[i] if radii else ((1 - i / (n - 1)) ** 0.8 if taper else 1.0)
        if taper and i == n - 1: bp.radius = 0.02
    cu.use_fill_caps = True
    o = link(bpy.data.objects.new(name, cu)); o.data.materials.append(mat)
    return o

def to_mesh(o):
    """Convierte curva/texto a malla (para poder ponerle contorno)."""
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    n = bpy.data.objects.new(o.name + '_m', me); n.matrix_world = o.matrix_world.copy()
    link(n); bpy.data.objects.remove(o); return n

def parent(ch, pa):
    bpy.context.view_layer.update()
    mw = ch.matrix_world.copy(); ch.parent = pa; ch.matrix_world = mw; return ch

def look_rot(normal):
    return Vector((0, -1, 0)).rotation_difference(Vector(normal).normalized()).to_euler()

# ---------------------------------------------------------------- paleta Fia
C = dict(skin='#ffe3d6', skin_s='#f2b9a8', hair='#2563eb', hair_s='#1239a8', hair_r='#7cc4ff',
         navy='#0b1430', navy_s='#05091a', blue='#1a6dff', glow='#2f8bff', white='#ffffff',
         iris='#1d4ed8', iris_d='#0b1f6b', mouth='#7a1f3a', tongue='#ff7a93', blush='#ff9fb0')

# ---------------------------------------------------------------- el personaje
def build_fia(expr='happy', pose='idle', root_loc=(0, 0, 0), root_rot=0.0):
    M = dict(
        skin=toon('skin', C['skin'], C['skin_s'], rim='#fff2ea', rim_w=0.2),
        hair=toon('hair', C['hair'], C['hair_s'], rim=C['hair_r'], rim_w=0.42),
        navy=toon('navy', '#121d3d', C['navy_s'], rim='#2b55c8', rim_w=0.3),
        blue=toon('blue', C['blue'], '#0f3fae', rim='#7fb2ff', rim_w=0.3),
        white=glow('white', C['white'], 1.0), glowm=glow('glow', C['glow'], 6.0),
        iris=toon('iris', '#2a63f0', C['iris_d']), pupil=glow('pupil', '#06103a', 1.0),
        lash=glow('lash', '#0a0f2a', 1.0), mouth=glow('mouth', C['mouth'], 1.0),
        tongue=glow('tongue', C['tongue'], 1.0), blush=glass('blush', C['blush'], 0.45, 1.0),
        boot=toon('boot', '#0e1734', '#050a1a', rim='#3a6dff', rim_w=0.3),
    )
    root = link(bpy.data.objects.new('Fia', None)); root.empty_display_size = 0.3
    parts = []
    def P(o, ol=0.012):
        parts.append(o)
        if ol: outline(o, ol)
        return o

    # cabeza (mentón un poco más fino, estilo anime)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=HR)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0:
            k = 1 + 0.3 * z / HR          # se estrecha hacia la barbilla
            v.co.x *= k; v.co.y *= (1 + 0.18 * z / HR)
            if y < 0: v.co.z *= 1.02
        v.co.y *= 0.94
    head = mesh_obj('head', bm); head.location = (0, 0, HZ); setmat(head, M['skin']); smooth(head, 2); P(head, 0.01)

    def surf(x, z, off=0.0):
        """Punto sobre la cara (coordenadas del mundo) y su normal."""
        ok, loc, nor, _ = head.ray_cast(Vector((x, -2, z - HZ)), Vector((0, 1, 0)))
        if not ok: return Vector((x, -HR, z)), Vector((0, -1, 0))
        w = head.matrix_world @ loc; n = (head.matrix_world.to_3x3() @ nor).normalized()
        if n.y > 0: n = -n
        return w + n * off, n

    # ojos grandes
    for sx in (-1, 1):
        ex, ez = 0.18 * sx, HZ - 0.07
        p, n = surf(ex, ez, 0.0)
        closed = (expr == 'wink' and sx == -1) or expr == 'closed'
        if closed:
            q = [surf(ex + d * 0.11, ez - 0.01 + (1 - d * d) * 0.035, 0.012)[0] for d in (-1, -0.5, 0, 0.5, 1)]
            o = curve_tube('eye_closed', q, 0.016, M['lash'], taper=False, radii=[0.5, 1, 1, 1, 0.5])
            P(to_mesh(o), 0)
            continue
        e = sphere('eye_w', p, (0.11, 0.02, 0.145), M['white'], sub=1); e.rotation_euler = look_rot(n); P(e, 0.008)
        p2, _ = surf(ex + 0.004 * sx, ez - 0.01, 0.012)
        ir = sphere('iris', p2, (0.088, 0.02, 0.128), M['iris'], sub=1); ir.rotation_euler = look_rot(n); P(ir, 0)
        p3, _ = surf(ex + 0.004 * sx, ez - 0.02, 0.022)
        pu = sphere('pupil', p3, (0.042, 0.015, 0.06), M['pupil'], sub=1); pu.rotation_euler = look_rot(n); P(pu, 0)
        for (hx, hz, hs) in ((-0.03, 0.035, 0.026), (0.03, -0.045, 0.012)):
            p4, _ = surf(ex + hx, ez + hz, 0.034)
            P(sphere('hl', p4, (hs, hs * 0.6, hs * 1.2), M['white'], sub=0), 0)
        # pestañas superiores
        q = [surf(ex + d * 0.118, ez - 0.01 + 0.15 * math.sqrt(max(0, 1 - (d * 0.93) ** 2)) + (0.03 if d * sx > 0.9 else 0), 0.024)[0]
             for d in (-1, -0.6, -0.2, 0.2, 0.6, 1.08)] if sx > 0 else \
            [surf(ex + d * 0.118, ez - 0.01 + 0.15 * math.sqrt(max(0, 1 - (d * 0.93) ** 2)) + (0.03 if d * sx > 0.9 else 0), 0.024)[0]
             for d in (-1.08, -0.6, -0.2, 0.2, 0.6, 1)]
        o = curve_tube('lash', q, 0.017, M['lash'], taper=False, radii=([0.5, 1, 1.1, 1.1, 1, 0.5] )); P(to_mesh(o), 0)
        # ceja
        q = [surf(ex + d * 0.08, ez + 0.27 + (1 - d * d) * 0.025, 0.015)[0] for d in (-1, 0, 1)]
        o = curve_tube('brow', q, 0.007, M['lash'], taper=False, radii=[0.5, 1, 0.5]); P(to_mesh(o), 0)
        # rubor
        p5, n5 = surf(0.27 * sx, HZ - 0.17, 0.01)
        b = sphere('blush', p5, (0.075, 0.01, 0.035), M['blush'], sub=0); b.rotation_euler = look_rot(n5); P(b, 0)

    # boca (sonrisa abierta)
    mp, mn = surf(0, HZ - 0.24, 0.004)
    if expr in ('happy', 'wink', 'talk'):
        bm = bmesh.new(); w = 0.075; h = 0.06 if expr != 'talk' else 0.045
        vs = [bm.verts.new((math.cos(a) * w, 0, -math.sin(a) * h)) for a in [i * math.pi / 12 for i in range(13)]]
        bm.faces.new(vs)
        mo = mesh_obj('mouth', bm); mo.location = mp; mo.rotation_euler = look_rot(mn); setmat(mo, M['mouth']); P(mo, 0.006)
        t = sphere('tongue', mp + Vector((0, -0.003, -0.035)), (0.045, 0.006, 0.02), M['tongue'], sub=0)
        t.rotation_euler = look_rot(mn); P(t, 0)
    else:
        q = [surf(d * 0.05, HZ - 0.235 - (1 - d * d) * 0.015, 0.008)[0] for d in (-1, 0, 1)]
        P(to_mesh(curve_tube('smile', q, 0.008, M['mouth'], taper=False)), 0)

    # cabello: casquete + mechones (corte bob)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=HR * 1.1)
    dele = [v for v in bm.verts if (v.co.y < -0.05 and v.co.z < 0.2) or v.co.z < -0.3]
    bmesh.ops.delete(bm, geom=dele, context='VERTS')
    for v in bm.verts: v.co.y *= 0.98
    cap = mesh_obj('hair_cap', bm); cap.location = (0, 0.01, HZ + 0.035); setmat(cap, M['hair'])
    sol = cap.modifiers.new('th', 'SOLIDIFY'); sol.thickness = 0.03; smooth(cap, 2); P(cap, 0.012)

    def strand(az, el0, el1, r0, r1, drop=0.0, width=0.085, name='lock', flare=0.0):
        pts = []
        for i in range(6):
            t = i / 5; el = math.radians(el0 + (el1 - el0) * t); r = r0 + (r1 - r0) * t + flare * t * t
            a = math.radians(az)
            pts.append(Vector((math.sin(a) * math.cos(el) * r, -math.cos(a) * math.cos(el) * r,
                               HZ + math.sin(el) * r - drop * t * t)))
        o = curve_tube(name, pts, width, M['hair']); return P(to_mesh(o), 0.008)

    # flequillo
    for az, ln, w in ((-56, 8, .08), (-40, 14, .085), (-24, 10, .09), (-8, 20, .085), (8, 12, .09),
                      (24, 18, .085), (40, 12, .08), (56, 6, .075), (-16, 26, .06), (16, 24, .06)):
        strand(az, 62, ln, HR * 1.09, HR * 1.06, width=w * 1.25, name='bang')
    # mechones laterales largos hasta la barbilla
    for sx in (-1, 1):
        strand(70 * sx, 40, -48, HR * 1.08, HR * 1.12, drop=0.12, width=0.09, name='side')
        strand(85 * sx, 35, -55, HR * 1.1, HR * 1.18, drop=0.1, width=0.1, name='side2')
    # parte de atrás (volumen del bob)
    for az in range(100, 261, 20):
        strand(az, 50, -45, HR * 1.12, HR * 1.22, drop=0.06, width=0.13, name='back', flare=0.04)
    for az in (-100, 100):
        strand(az, 45, -45, HR * 1.12, HR * 1.2, drop=0.06, width=0.12, name='back')
    # mechón rebelde arriba
    q = [Vector((0.02, -0.05, HZ + 0.55)), Vector((0.08, -0.02, HZ + 0.66)), Vector((0.16, 0.04, HZ + 0.64))]
    P(to_mesh(curve_tube('ahoge', q, 0.03, M['hair'])), 0.006)

    # audífonos Fi con borde brillante
    for sx in (-1, 1):
        cup = cyl('cup', (0.6 * sx, 0.04, HZ - 0.02), 0.16, 0.15, 0.13, M['navy'], rot=(0, math.pi / 2, 0)); P(cup, 0.01)
        ring = bpy.data.meshes.new('ring'); bmr = bmesh.new()
        bmesh.ops.create_circle(bmr, cap_ends=False, segments=32, radius=0.155)
        bmr.to_mesh(ring); bmr.free()
        r = link(bpy.data.objects.new('cupring', ring)); r.location = (0.67 * sx, 0.04, HZ - 0.02)
        r.rotation_euler = (0, math.pi / 2, 0)
        sk = r.modifiers.new('sk', 'SKIN'); setmat(r, M['glowm'])
        for v in r.data.skin_vertices[0].data: v.radius = (0.012, 0.012)
        parts.append(r)
        tx = text('cupfi', 'Fi', (0.675 * sx, 0.04, HZ - 0.02), 0.13, M['white'], rot=(math.pi / 2, 0, math.pi / 2 * sx))
        parts.append(tx)
        horn = box('horn', (0.42 * sx, 0.06, HZ + 0.42), (0.09, 0.14, 0.2), M['navy'], bev=0.02,
                   rot=(0, math.radians(-28 * sx), 0)); P(horn, 0.01)
        hs = box('hornglow', (0.452 * sx, 0.06, HZ + 0.44), (0.012, 0.145, 0.16), M['glowm'], bev=0.004,
                 rot=(0, math.radians(-28 * sx), 0)); parts.append(hs)
    # micrófono hacia la boca (lado izquierdo de la pantalla)
    q = [Vector((-0.56, -0.02, HZ - 0.1)), Vector((-0.45, -0.32, HZ - 0.2)), Vector((-0.2, -0.47, HZ - 0.24))]
    P(to_mesh(curve_tube('mic', q, 0.011, M['navy'], taper=False)), 0.004)
    parts.append(sphere('mictip', (-0.18, -0.48, HZ - 0.24), (0.025, 0.025, 0.02), M['glowm'], sub=0))

    # cuello y hombros descubiertos
    P(cyl('neck', (0, 0.02, HZ - 0.58), 0.085, 0.08, 0.3, M['skin'], sub=1), 0.008)
    for sx in (-1, 1):
        P(sphere('shoulder', (0.24 * sx, 0.03, 0.9), (0.1, 0.09, 0.075), M['skin']), 0.008)
    # torso: blusa sin mangas, cuello alto y corbata
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.25, radius2=0.2, depth=0.62)
    for v in bm.verts:
        z = v.co.z
        if z > 0.1: v.co.x *= 1.0 + (z - 0.1) * 0.9   # hombros
        v.co.y *= 0.72
        if v.co.y < 0 and -0.05 < z < 0.2: v.co.y *= 1.12     # pecho
    torso = mesh_obj('torso', bm); torso.location = (0, 0.03, 0.66); setmat(torso, M['navy']); smooth(torso, 2); P(torso, 0.012)
    P(cyl('collar', (0, 0.02, 1.0), 0.11, 0.1, 0.09, M['navy']), 0.008)
    for sx in (-1, 1):
        bm = bmesh.new()
        a = bm.verts.new((0.0 * sx, -0.11, 1.03)); b = bm.verts.new((0.13 * sx, -0.08, 1.02)); c = bm.verts.new((0.05 * sx, -0.15, 0.92))
        bm.faces.new((a, b, c) if sx > 0 else (a, c, b))
        f = mesh_obj('collarflap', bm); setmat(f, M['navy']); s = f.modifiers.new('t', 'SOLIDIFY'); s.thickness = 0.015
        P(f, 0.008)
        q = [Vector((0.0 * sx, -0.115, 1.03)), Vector((0.06 * sx, -0.16, 0.95)), Vector((0.05 * sx, -0.15, 0.92))]
        parts.append(to_mesh(curve_tube('collarglow', [Vector((0.13 * sx, -0.08, 1.02)), Vector((0.05 * sx, -0.155, 0.92))],
                                       0.006, M['glowm'], taper=False)))
        # bordes brillantes de la sisa
        q = [Vector((0.13 * sx, -0.09, 1.0)), Vector((0.24 * sx, -0.13, 0.86)), Vector((0.26 * sx, -0.08, 0.72))]
        parts.append(to_mesh(curve_tube('armglow', q, 0.008, M['glowm'], taper=False)))
    # corbata
    P(box('knot', (0, -0.145, 0.95), (0.06, 0.04, 0.06), M['blue'], bev=0.015), 0.006)
    bm = bmesh.new(); pts = [(-0.035, 0.92), (0.035, 0.92), (0.06, 0.52), (0, 0.46), (-0.06, 0.52)]
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]; bm.faces.new(vs)
    tie = mesh_obj('tie', bm); tie.location = (0, -0.175, 0); setmat(tie, M['blue'])
    s = tie.modifiers.new('t', 'SOLIDIFY'); s.thickness = 0.02; P(tie, 0.006)
    parts.append(text('tiefi', 'Fi', (0, -0.2, 0.6), 0.07, M['white']))
    parts.append(text('chest', 'Fi.OS', (0.13, -0.17, 0.72), 0.055, M['white'], rot=(math.pi / 2, 0, math.radians(-10))))
    # falda corta con borde brillante
    P(cyl('skirt', (0, 0.03, 0.29), 0.36, 0.22, 0.2, M['navy'], seg=16, sub=1), 0.01)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=32, radius=1)
    hem = mesh_obj('hem', bm); hem.location = (0, 0.03, 0.19); hem.scale = (0.355, 0.355 * 0.72 + 0.1, 1)
    sk = hem.modifiers.new('sk', 'SKIN'); setmat(hem, M['glowm'])
    for v in hem.data.skin_vertices[0].data: v.radius = (0.012, 0.012)
    parts.append(hem)
    # piernas y botas
    for sx in (-1, 1):
        P(cyl('leg', (0.1 * sx, 0.03, -0.02), 0.07, 0.085, 0.42, M['skin'], sub=1), 0.008)
        P(cyl('boot', (0.1 * sx, 0.03, -0.42), 0.075, 0.08, 0.42, M['boot'], sub=1), 0.01)
        P(sphere('sole', (0.1 * sx, -0.02, -0.64), (0.085, 0.13, 0.05), M['boot'], sub=1), 0.008)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=24, radius=0.085)
        r = mesh_obj('bootglow', bm); r.location = (0.1 * sx, 0.03, -0.21); setmat(r, M['glowm'])
        r.modifiers.new('sk', 'SKIN')
        for v in r.data.skin_vertices[0].data: v.radius = (0.01, 0.01)
        parts.append(r)

    # brazos (cada uno cuelga de un pivote en el hombro, para poder posar)
    poses = {
        'idle':  {1: (0, -8, 0), -1: (0, 8, 0)},
        'cheek': {1: (0, 150, -10), -1: (0, 8, 0)},
        'wave':  {1: (0, -150, 0), -1: (0, 8, 0)},
        'point': {1: (-20, -68, 0), -1: (0, 8, 0)},
        'offer': {1: (-15, -55, 0), -1: (0, 8, 0)},
    }[pose]
    for sx in (-1, 1):
        piv = link(bpy.data.objects.new('shoulder_piv', None)); piv.location = (0.31 * sx, 0.03, 0.92)
        arm = []
        arm.append(P(cyl('upper', (0.31 * sx, 0.03, 0.75), 0.055, 0.065, 0.32, M['skin'], sub=1), 0.008))
        band = cyl('armband', (0.31 * sx, 0.03, 0.66), 0.075, 0.075, 0.07, M['navy'], sub=1); arm.append(P(band, 0.006))
        arm.append(text('bandfi', 'Fi', (0.31 * sx, -0.05, 0.66), 0.05, M['glowm']))
        sl = cyl('sleeve', (0.31 * sx, 0.03, 0.42), 0.13, 0.08, 0.42, M['navy'], seg=24, sub=1, caps=False)
        sol = sl.modifiers.new('th', 'SOLIDIFY'); sol.thickness = 0.015; sol.offset = 0
        sl.modifiers.move(len(sl.modifiers) - 1, 0); arm.append(P(sl, 0.01))
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=24, radius=0.13)
        cf = mesh_obj('cuff', bm); cf.location = (0.31 * sx, 0.03, 0.21); setmat(cf, M['glowm'])
        cf.modifiers.new('sk', 'SKIN')
        for v in cf.data.skin_vertices[0].data: v.radius = (0.01, 0.01)
        arm.append(cf); parts.append(cf)
        arm.append(P(sphere('hand', (0.31 * sx, 0.02, 0.15), (0.05, 0.035, 0.075), M['skin']), 0.008))
        th = sphere('thumb', (0.31 * sx - 0.035 * sx, -0.02, 0.17), (0.018, 0.018, 0.035), M['skin'], sub=1)
        arm.append(P(th, 0.005))
        for a in arm: parent(a, piv)
        rx, ry, rz = poses[sx]
        piv.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)))
        parts.append(piv)

    for o in parts:
        if o.parent is None: parent(o, root)
    head_tilt = {'wink': 8, 'happy': 4, 'talk': 0, 'closed': 0}.get(expr, 0)
    # inclinación coqueta de la cabeza
    hp = link(bpy.data.objects.new('head_piv', None)); hp.location = (0, 0, HZ - 0.5); parent(hp, root)
    for o in list(root.children):
        if o.type != 'EMPTY' and o.matrix_world.translation.z > HZ - 0.62 and o.name.split('.')[0] not in ('neck',):
            if o.name.startswith(('shoulder', 'torso', 'collar', 'knot', 'tie', 'chest', 'armglow')): continue
            parent(o, hp)
    hp.rotation_euler = (0, math.radians(head_tilt), 0)
    root.location = root_loc; root.rotation_euler = (0, 0, math.radians(root_rot))
    return root

# ---------------------------------------------------------------- escenarios
def panel(name, loc, w, h, rot=(math.pi / 2, 0, 0), fill='#0b2a6b', a=0.55, border='#3b8bff'):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    p = mesh_obj(name, bm); p.location = loc; p.rotation_euler = rot; p.scale = (w, h, 1)
    setmat(p, glass('pan_' + fill, fill, a, 0.8))
    bv = p.modifiers.new('bev', 'BEVEL'); bv.affect = 'VERTICES'; bv.width = 0.06; bv.segments = 6; bv.limit_method = 'NONE'
    # borde
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    b = mesh_obj(name + '_b', bm); b.location = loc; b.rotation_euler = rot; b.scale = (w, h, 1)
    setmat(b, glow('brd_' + border, border, 5))
    bv = b.modifiers.new('bev', 'BEVEL'); bv.affect = 'VERTICES'; bv.width = 0.06; bv.segments = 6; bv.limit_method = 'NONE'
    wf = b.modifiers.new('wf', 'WIREFRAME'); wf.thickness = 0.012; wf.use_boundary = True; wf.use_replace = True
    return p

def grid_floor(z=-0.68, col='#1a6dff', size=24):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=size, y_segments=size, size=size / 2 * 0.8)
    g = mesh_obj('grid', bm); g.location = (0, 3, z + 0.002)
    setmat(g, glow('gridm', col, 1.6)); wf = g.modifiers.new('wf', 'WIREFRAME'); wf.thickness = 0.012
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    f = mesh_obj('floor', bm); f.location = (0, 3, z); setmat(f, glow('floorm', '#030817', 1.0))
    # halo bajo los pies
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=0.75)
    h = mesh_obj('halo', bm); h.location = (0, 0, z + 0.004); setmat(h, glass('halom', '#2f8bff', 0.4, 1.5))
    for r in (0.8, 1.05):
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=64, radius=r)
        c = mesh_obj('ring', bm); c.location = (0, 0, z + 0.006); setmat(c, glow('ringm', '#4aa3ff', 6))
        sk = c.modifiers.new('sk', 'SKIN')
        for v in c.data.skin_vertices[0].data: v.radius = (0.008, 0.008)

def world(col='#020617', strength=1.0):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = hexc(col); bg.inputs[1].default_value = strength

def backdrop(col_top='#0a2150', col_bot='#020617'):
    """Pared curva de fondo con degradado azul."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    p = mesh_obj('back', bm); p.location = (0, 6, 2.5); p.rotation_euler = (math.pi / 2, 0, 0); p.scale = (14, 7, 1)
    m = bpy.data.materials.new('backm'); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = hexc(col_bot); ramp.color_ramp.elements[1].color = hexc(col_top)
    ramp.color_ramp.elements[0].position = 0.1; ramp.color_ramp.elements[1].position = 0.75
    Lk.new(tc.outputs['Generated'], sep.inputs[0]); Lk.new(sep.outputs[1], ramp.inputs[0])
    Lk.new(ramp.outputs[0], e.inputs[0]); Lk.new(e.outputs[0], o.inputs[0]); setmat(p, m)

def cubes(n=26, seed=3, area=(-3.5, 3.5, 1.5, 5.5, -0.3, 4.2)):
    import random; R = random.Random(seed)
    for i in range(n):
        s = R.uniform(0.04, 0.16); loc = (R.uniform(area[0], area[1]), R.uniform(area[2], area[3]), R.uniform(area[4], area[5]))
        if abs(loc[0]) < 1.0 and loc[1] < 3: continue
        b = box('cube', loc, (s, s, s), glass('cubem', '#2f6bff', 0.5, 2.5), bev=0.01,
                rot=(R.random() * 3, R.random() * 3, R.random() * 3))

def ui_menu(loc, rot_z=-18):
    """Panel con el menú de la app (como en la imagen de Fia)."""
    rz = math.radians(rot_z); rot = (math.pi / 2, 0, rz)
    panel('menu', loc, 0.9, 1.9, rot=rot)
    items = ['Planificación', 'Cuentas', 'Movimientos', 'Configuración']
    d = Vector((math.cos(rz), math.sin(rz), 0)); nrm = Vector((math.sin(rz), -math.cos(rz), 0))
    for i, t in enumerate(items):
        z = loc[2] + 0.62 - i * 0.43
        p = Vector((loc[0], loc[1], z)) + nrm * 0.02
        text('mi', t, p - Vector((0, 0, 0.11)), 0.085, glow('uitext', '#dbe8ff', 2.5), rot=rot)
        ic = text('ic', ['▮▮▮', '▭', '↗', '⚙'][i] if i != 0 else 'lll', p + Vector((0, 0, 0.08)), 0.12,
                  glow('uiic', '#4aa3ff', 5), rot=rot)
        if i < 3:
            bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
            sep = mesh_obj('sep', bm); sep.location = p - Vector((0, 0, 0.215)); sep.rotation_euler = rot; sep.scale = (0.7, 0.006, 1)
            setmat(sep, glow('sepm', '#2a4f9a', 2))

def logo_panel(loc, size=1.0, rot_z=18):
    rz = math.radians(rot_z); rot = (math.pi / 2, 0, rz); nrm = Vector((math.sin(rz), -math.cos(rz), 0))
    panel('logo', loc, size, size, rot=rot, fill='#071a45', a=0.75)
    text('logofi', 'Fi', Vector(loc) + nrm * 0.03, size * 0.55, glow('logot', '#ffffff', 3), rot=rot)
    dot = sphere('logodot', Vector(loc) + nrm * 0.03 + Vector((math.cos(rz), math.sin(rz), 0)) * size * 0.2 + Vector((0, 0, size * 0.18)),
                 (size * 0.045,) * 3, glow('dotm', '#2f8bff', 8), sub=0)
    t = text('logotxt', 'Fi.OS', Vector(loc) + nrm * 0.03 - Vector((0, 0, size * 0.75)), size * 0.38,
             glow('logot2', '#ffffff', 3), rot=rot)

def bubble(loc, lines, rot_z=15, w=1.5, h=0.75):
    rz = math.radians(rot_z); rot = (math.pi / 2, 0, rz); nrm = Vector((math.sin(rz), -math.cos(rz), 0))
    panel('bubble', loc, w, h, rot=rot, fill='#0a2a6b', a=0.7)
    for i, t in enumerate(lines):
        text('bt', t, Vector(loc) + nrm * 0.03 + Vector((0, 0, h * 0.16 - i * 0.18)), 0.1 if i == 0 else 0.075,
             glow('bubt', '#ffffff' if i == 0 else '#cfe0ff', 2.6), rot=rot)

def phone(loc, img, rot_z=-20, h=2.6):
    """Teléfono flotante con una captura real de la app en pantalla."""
    rz = math.radians(rot_z); w = h * 390 / 844
    body = box('phone', loc, (w + 0.12, 0.08, h + 0.14), toon('phonem', '#0d1630', '#060b1c', rim='#4a86ff', rim_w=0.2),
               bev=0.09, rot=(0, 0, rz)); outline(body, 0.01)
    nrm = Vector((math.sin(rz), -math.cos(rz), 0))
    bm = bmesh.new(); bm.loops.layers.uv.new('UVMap'); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    sc = mesh_obj('screen', bm); sc.location = Vector(loc) + nrm * 0.045; sc.rotation_euler = (math.pi / 2, 0, rz); sc.scale = (w, h, 1)
    m = bpy.data.materials.new('screenm'); m.use_nodes = True; N = m.node_tree.nodes; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); t = N.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(img); e.inputs[1].default_value = 1.15
    m.node_tree.links.new(t.outputs[0], e.inputs[0]); m.node_tree.links.new(e.outputs[0], o.inputs[0]); setmat(sc, m)
    return body

def bars(loc, vals, col='#2f8bff'):
    for i, v in enumerate(vals):
        b = box('bar', (loc[0] + i * 0.3, loc[1], loc[2] + v / 2), (0.2, 0.2, v), glass('barm', col, 0.75, 3.0), bev=0.02)
        top = box('bartop', (loc[0] + i * 0.3, loc[1], loc[2] + v), (0.21, 0.21, 0.02), glow('bartopm', '#9fd0ff', 6), bev=0.005)
    q = [Vector((loc[0] + i * 0.3, loc[1] - 0.15, loc[2] + v + 0.25)) for i, v in enumerate(vals)]
    curve_tube('trend', q, 0.02, glow('trendm', '#2ecc71', 6), taper=False)
    for p in q: sphere('tp', p, (0.045,) * 3, glow('tpm', '#7dffb0', 8), sub=0)

def coin(loc, rot=(math.pi / 2, 0, 0), r=0.18):
    c = cyl('coin', loc, r, r, 0.04, toon('gold', '#ffc83d', '#c98a12', rim='#fff2b0', rim_w=0.3), rot=rot, sub=0)
    outline(c, 0.008)
    t = text('coint', '$', Vector(loc) + Vector((0, -0.025, 0)), r * 1.2, glow('coinm', '#fff6d0', 1.4), rot=(math.pi / 2, 0, 0))

def vault(loc, r=1.4):
    """Puerta de bóveda/candado holográfico para las metas."""
    for i, (rr, th, c) in enumerate(((r, 0.05, '#2f8bff'), (r * 0.78, 0.03, '#4aa3ff'), (r * 0.5, 0.06, '#7cc4ff'))):
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=96, radius=rr)
        ring = mesh_obj('vring', bm); ring.location = loc; ring.rotation_euler = (math.pi / 2, 0, 0)
        setmat(ring, glow('vr%d' % i, c, 5)); ring.modifiers.new('sk', 'SKIN')
        for v in ring.data.skin_vertices[0].data: v.radius = (th / 2, th / 2)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=r)
    d = mesh_obj('vdisc', bm); d.location = Vector(loc) + Vector((0, 0.05, 0)); d.rotation_euler = (math.pi / 2, 0, 0)
    setmat(d, glass('vdm', '#082357', 0.7, 0.7))
    for k in range(12):
        a = k * math.pi / 6
        p = Vector(loc) + Vector((math.cos(a) * r * 0.89, -0.02, math.sin(a) * r * 0.89))
        box('bolt', p, (0.1, 0.05, 0.1), glow('boltm', '#9fd0ff', 4), bev=0.02, rot=(0, -a, 0))
    # candado
    bx = box('lockb', Vector(loc) + Vector((0, -0.1, -0.12)), (0.42, 0.14, 0.34), toon('lockm', '#1a6dff', '#0e3c9c', rim='#9fd0ff'), bev=0.05)
    outline(bx, 0.01)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=32, radius=0.14)
    sh = mesh_obj('shackle', bm); sh.location = Vector(loc) + Vector((0, -0.1, 0.08)); sh.rotation_euler = (math.pi / 2, 0, 0)
    sh.modifiers.new('sk', 'SKIN'); setmat(sh, toon('shm', '#9fb7e0', '#5a6f99', rim='#ffffff'))
    for v in sh.data.skin_vertices[0].data: v.radius = (0.035, 0.035)
    sphere('keyhole', Vector(loc) + Vector((0, -0.18, -0.1)), (0.04, 0.02, 0.05), glow('kh', '#020617', 1), sub=0)

def goal_bars(loc, rows, W=1.3):
    panel('goals', (loc[0] + 0.1, loc[1] + 0.05, loc[2] - 0.38), W + 0.6, 1.35, fill='#071a45', a=0.6)
    text('gt', 'Mis metas', (loc[0] - W / 2, loc[1] - 0.02, loc[2] + 0.12), 0.11, glow('glt0', '#ffffff', 3), align='LEFT')
    for i, (lbl, pct, col) in enumerate(rows):
        z = loc[2] - 0.2 - i * 0.34
        text('gl', lbl, (loc[0] - W / 2, loc[1] - 0.02, z + 0.11), 0.075, glow('glt', '#dbe8ff', 2.5), align='LEFT')
        box('gbg', (loc[0], loc[1], z), (W, 0.05, 0.07), glass('gbgm', '#0b2a6b', 0.6, 0.8), bev=0.025)
        box('gfg', (loc[0] - W / 2 + W / 2 * pct, loc[1] - 0.03, z), (W * pct, 0.05, 0.07), glow('g' + col, col, 4), bev=0.025)
        text('gp', '%d%%' % round(pct * 100), (loc[0] + W / 2 + 0.06, loc[1] - 0.02, z), 0.075, glow('glt', '#dbe8ff', 2.5), align='LEFT')

def scene_lobby():
    backdrop(); grid_floor(); cubes()
    build_fia('wink', 'cheek', root_loc=(0, 0, 0), root_rot=0)
    logo_panel((-1.25, 1.6, 2.75), 0.8, rot_z=20)
    bubble((-1.3, 1.2, 1.35), ['¡Hola! Soy Fia', '¿En qué te ayudo hoy?'], rot_z=18, w=1.05, h=0.55)
    ui_menu((1.32, 1.5, 1.75), rot_z=-20)
    return dict(cam=(0, -5.0, 1.25), tgt=(0, 0.4, 1.12), lens=36)

def scene_panel():
    backdrop('#0b2a6b'); grid_floor(); cubes(18, seed=7)
    build_fia('happy', 'point', root_loc=(-0.62, 0, 0), root_rot=-12)
    img = os.environ.get('FIA_SCREEN') or os.path.join(HERE, 'screen-home.png')
    phone((0.95, 0.9, 1.55), img, rot_z=-14, h=2.3)
    bars((-1.75, 2.4, -0.68), [0.45, 0.7, 0.6, 1.0, 1.35])
    for p in ((-1.25, 0.8, 2.85), (-1.7, 1.4, 2.35), (1.6, 0.5, 3.05)): coin(p, r=0.15)
    return dict(cam=(0, -5.0, 1.3), tgt=(0, 0.4, 1.15), lens=36)

def scene_boveda():
    backdrop('#08204a'); grid_floor(col='#2ecc71' if False else '#1a6dff'); cubes(16, seed=11)
    vault((0.95, 2.4, 1.55), 1.25)
    build_fia('happy', 'offer', root_loc=(-0.55, -0.1, 0), root_rot=-8)
    goal_bars((-0.75, 1.4, 3.72), [('Fondo de emergencia', 0.62, '#2ecc71'), ('Viaje', 0.35, '#2f8bff'), ('Laptop', 0.8, '#ffb020')])
    for p in ((-1.55, 0.8, 1.6), (-1.35, 0.5, 0.9), (1.7, 0.6, 0.2)): coin(p, r=0.14)
    return dict(cam=(0, -5.0, 1.35), tgt=(0, 0.4, 1.2), lens=36)

def scene_retrato():
    backdrop(); cubes(20, seed=5, area=(-2, 2, 1, 4, 0.5, 3.5))
    build_fia('happy', 'idle')
    return dict(cam=(0, -3.0, 1.45), tgt=(0, 0, 1.35), lens=50)

SCENES = dict(lobby=scene_lobby, panel=scene_panel, boveda=scene_boveda, retrato=scene_retrato)

def setup_render(cfg, res, out, samples=32):
    sc = bpy.context.scene
    world('#020617', 1.0)
    cam = bpy.data.cameras.new('cam'); cam.lens = cfg['lens']
    co = link(bpy.data.objects.new('cam', cam)); co.location = cfg['cam']
    d = Vector(cfg['tgt']) - Vector(cfg['cam']); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; sun.use_shadow = False
    so = link(bpy.data.objects.new('sun', sun)); so.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-30))
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = 'Standard'
    w, h = res; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    # brillo (glare) en el compositor
    try:
        tree = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); sc.compositing_node_group = tree
        N = tree.nodes; rl = N.new('CompositorNodeRLayers'); gl = N.new('CompositorNodeGlare')
        gl.inputs['Type'].default_value = 'Bloom'
        try:
            gl.inputs['Threshold'].default_value = 0.9; gl.inputs['Strength'].default_value = 0.55; gl.inputs['Size'].default_value = 0.5
        except Exception: pass
        out_n = tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        go = N.new('NodeGroupOutput')
        tree.links.new(rl.outputs['Image'], gl.inputs['Image']); tree.links.new(gl.outputs['Image'], go.inputs[0])
    except Exception as e:
        print('sin compositor:', e)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--scene', default='lobby'); ap.add_argument('--out', default='/tmp/fia.png')
    ap.add_argument('--res', default='1080x1920'); ap.add_argument('--blend'); ap.add_argument('--samples', type=int, default=32)
    a = ap.parse_args(argv)
    reset(); cfg = SCENES[a.scene]()
    setup_render(cfg, tuple(int(x) for x in a.res.split('x')), a.out, a.samples)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)
    bpy.ops.render.render(write_still=True); print('RENDER OK', a.out)
