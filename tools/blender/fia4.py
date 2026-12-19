"""Fia v4: Fia en 3D sobre una base anime profesional (VRoid) con su ropa, pelo y accesorios.

La base es el modelo de ejemplo "VRM1_Constraint_Twist_Sample" de pixiv (three-vrm).
Licencia del modelo (metadatos VRM 1.0): uso para todos, uso comercial permitido,
modificación y redistribución permitidas, sin obligación de dar crédito.
El script lo descarga solo la primera vez (tools/blender/base/, ignorado por git).

Sobre esa base el script hace a Fia: pelo corto azul tipo bob, ojos azules, rubor,
uniforme negro sin mangas con cuello, corbata azul, mangas sueltas acampanadas con
borde azul, logos Fi / Fi.OS, audífonos hexagonales con micrófono, pose de selfie
con guiño y fondo de la app.

  python3 fia4.py --out fia4.png [--res 1080x1080] [--samples 64] [--cam selfie|cara|cuerpo] [--blend fia4.blend]
"""
import bpy, bmesh, math, os, sys, argparse, random, subprocess
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fia_build as F
import fia2 as F2
import fia3 as F3
from fia_build import hexc, link, mesh_obj, setmat, smooth

BASE_URL = 'https://raw.githubusercontent.com/pixiv/three-vrm/dev/packages/three-vrm/examples/models/VRM1_Constraint_Twist_Sample.vrm'
BASE = os.environ.get('FIA_BASE') or os.path.join(HERE, 'base', 'fia_base.glb')
HZ = F2.HZ
S = 4.6            # escala de la base (metros VRoid) a las unidades de las escenas anteriores
EYEZ = 1.443       # altura de los ojos en la base
ARM = None

def W(p):
    """Punto de la base (metros) a la escena final."""
    return Vector((p[0] * S, p[1] * S, (p[2] - EYEZ) * S + HZ - 0.12))

def get_base():
    if os.path.exists(BASE): return BASE
    os.makedirs(os.path.dirname(BASE), exist_ok=True)
    subprocess.run(['curl', '-sSLo', BASE, BASE_URL], check=True)
    return BASE

# ------------------------------------------------------------------ materiales anime (toon suave)
def toon(name, img=None, col=None, shade=(0.82, 0.72, 0.85), recolor=None, rim=(0.25, 0.55, 1.0), rim_s=0.35,
         lo=0.04, hi=0.5, emit=None, emit_s=0.0, spec=None, light_mix=0.35, gloss=0.0, tint=None):
    """Color = textura (o color) con sombra suave tipo anime, luz de borde azul y un poco del color de las luces."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    if img is not None:
        t = N.new('ShaderNodeTexImage'); t.image = img; C = t.outputs['Color']
        if recolor:
            lo_, hi_, stops = recolor
            bw = N.new('ShaderNodeRGBToBW'); L.new(C, bw.inputs[0])
            mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo_; mr.inputs['From Max'].default_value = hi_
            L.new(bw.outputs[0], mr.inputs['Value'])
            cr = N.new('ShaderNodeValToRGB'); E = cr.color_ramp; E.interpolation = 'EASE'
            for i, (p, c) in enumerate(stops):
                el = E.elements[i] if i < 2 else E.elements.new(p)
                el.position = p; el.color = hexc(c)
            L.new(mr.outputs['Result'], cr.inputs['Fac']); C = cr.outputs['Color']
    else:
        rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = hexc(col); C = rgb.outputs[0]
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    lum = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs['Color'], lum.inputs[0])
    st = N.new('ShaderNodeMapRange'); st.interpolation_type = 'SMOOTHSTEP'
    st.inputs['From Min'].default_value = lo; st.inputs['From Max'].default_value = hi
    L.new(lum.outputs[0], st.inputs['Value'])
    sh = N.new('ShaderNodeMix'); sh.data_type = 'RGBA'; sh.blend_type = 'MULTIPLY'; sh.inputs['Factor'].default_value = 1.0
    L.new(C, sh.inputs['A']); sh.inputs['B'].default_value = (*shade, 1)
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    L.new(st.outputs['Result'], mx.inputs['Factor']); L.new(sh.outputs['Result'], mx.inputs['A']); L.new(C, mx.inputs['B'])
    # un poco del color de las luces (azules del fondo) sobre la piel y la ropa
    lc = N.new('ShaderNodeMix'); lc.data_type = 'RGBA'; lc.blend_type = 'MULTIPLY'; lc.inputs['Factor'].default_value = light_mix
    L.new(mx.outputs['Result'], lc.inputs['A'])
    nrm = N.new('ShaderNodeMix'); nrm.data_type = 'RGBA'; nrm.blend_type = 'DIVIDE'; nrm.inputs['Factor'].default_value = 1.0
    L.new(s2r.outputs['Color'], nrm.inputs['A']); nrm.inputs['B'].default_value = (0.6, 0.6, 0.6, 1)
    L.new(nrm.outputs['Result'], lc.inputs['B'])
    col_out = lc.outputs['Result']
    # luz de borde
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2; L.new(lw.outputs['Facing'], pw.inputs[0])
    pw2 = N.new('ShaderNodeMath'); pw2.operation = 'MULTIPLY'; pw2.inputs[1].default_value = rim_s; L.new(pw.outputs[0], pw2.inputs[0])
    rm = N.new('ShaderNodeMix'); rm.data_type = 'RGBA'; rm.blend_type = 'ADD'
    L.new(pw2.outputs[0], rm.inputs['Factor']); L.new(col_out, rm.inputs['A']); rm.inputs['B'].default_value = (*rim, 1)
    col_out = rm.outputs['Result']
    if spec is not None:    # brillo del pelo (anillo de luz)
        ts = N.new('ShaderNodeTexImage'); ts.image = spec
        sp = N.new('ShaderNodeMix'); sp.data_type = 'RGBA'; sp.blend_type = 'SCREEN'
        sf = N.new('ShaderNodeMath'); sf.operation = 'MULTIPLY'; sf.inputs[1].default_value = 0.9
        bw2 = N.new('ShaderNodeRGBToBW'); L.new(ts.outputs['Color'], bw2.inputs[0]); L.new(bw2.outputs[0], sf.inputs[0])
        sl = N.new('ShaderNodeMath'); sl.operation = 'MULTIPLY'; L.new(sf.outputs[0], sl.inputs[0]); L.new(st.outputs['Result'], sl.inputs[1])
        L.new(sl.outputs[0], sp.inputs['Factor']); L.new(col_out, sp.inputs['A']); sp.inputs['B'].default_value = hexc('#bfe8ff')
        col_out = sp.outputs['Result']
    if tint:
        tn = N.new('ShaderNodeMix'); tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; tn.inputs['Factor'].default_value = 1.0
        L.new(col_out, tn.inputs['A']); tn.inputs['B'].default_value = (*tint, 1); col_out = tn.outputs['Result']
    em = N.new('ShaderNodeEmission'); L.new(col_out, em.inputs['Color'])
    shader = em.outputs[0]
    if emit:
        e2 = N.new('ShaderNodeEmission'); e2.inputs['Color'].default_value = hexc(emit); e2.inputs['Strength'].default_value = emit_s
        ad = N.new('ShaderNodeAddShader'); L.new(shader, ad.inputs[0]); L.new(e2.outputs[0], ad.inputs[1]); shader = ad.outputs[0]
    if gloss:     # reflejo brillante (tela satinada, plástico)
        g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.42
        fr = N.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = gloss
        ms = N.new('ShaderNodeAddShader'); gm = N.new('ShaderNodeMixShader')
        L.new(fr.outputs['Fresnel'], gm.inputs[0]); L.new(g.outputs[0], gm.inputs[2])
        tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0, 0, 0, 1); L.new(tr.outputs[0], gm.inputs[1])
        L.new(shader, ms.inputs[0]); L.new(gm.outputs[0], ms.inputs[1]); shader = ms.outputs[0]
    L.new(shader, out.inputs['Surface'])
    return m

def glowm(name, col, s): return F.glow(name, col, s)

def tex_of(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image: return n.image
    return None

def paint_blush(img, face, pts_uv, rad=(0.075, 0.05), col=(1.0, 0.45, 0.52), a=0.42):
    w, h = img.size; px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    yy, xx = np.mgrid[0:h, 0:w]; u = (xx + 0.5) / w; v = (yy + 0.5) / h
    for (cu, cv) in pts_uv:
        d = ((u - cu) / rad[0]) ** 2 + ((v - cv) / rad[1]) ** 2
        k = (np.exp(-d * 2.2) * a)[..., None]
        # rayitas de rubor como en los dibujos anime
        hatch = ((np.abs(((u - cu) * 0.8 + (v - cv) * 0.35) * w) % 14 < 2.2) & (d < 0.55))[..., None] * 0.22
        px[..., :3] = px[..., :3] * (1 - k - hatch * 0.6) + np.array(col) * k + np.array((0.93, 0.35, 0.42)) * hatch * 0.6
    img.pixels.foreach_set(px.ravel()); img.update(); img.pack()

def uv_at(obj, mat_name, p):
    """UV del punto de la malla (de la cara) más cercano a p."""
    me = obj.data; mi = [m.name for m in me.materials].index(mat_name); uvl = me.uv_layers.active.data
    best, bd = None, 1e9
    for poly in me.polygons:
        if poly.material_index != mi: continue
        for li in poly.loop_indices:
            d = (me.vertices[me.loops[li].vertex_index].co - p).length
            if d < bd: bd, best = d, uvl[li].uv.copy()
    return best

def materials(objs):
    body, face, hair = objs['Body'], objs['Face'], objs['Hair']
    skin_sh = (0.93, 0.70, 0.74)
    new = {}
    def rep(o, old, m):
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name == old: o.material_slots[i].material = m
    blue_hair = (0.2, 0.43, [(0.0, '#1a5fe0'), (0.4, '#2f97ff'), (0.8, '#62c1ff'), (1.0, '#b5e6ff')])
    for o in (body, face, hair):
        for s in o.material_slots:
            m = s.material
            if m is None or m.name in new: continue
            img = tex_of(m); n = m.name
            if n.startswith('Hair_00'):
                spe = bpy.data.images.get('Hair_00_spe')
                nm = toon('fia_hair', img, shade=(0.68, 0.76, 1.0), recolor=blue_hair, rim=(0.35, 0.7, 1.0), rim_s=0.5, spec=spe, lo=-0.06, hi=0.3)
            elif n.startswith('HairBack'):
                nm = toon('fia_hairback', img, shade=(0.55, 0.62, 0.9), recolor=(0.24, 0.34, blue_hair[2]), rim_s=0.4)
            elif n.startswith('EyeIris'):
                nm = toon('fia_iris', img, shade=(1, 1, 1), recolor=(0.0, 0.6, [(0.0, '#06123f'), (0.12, '#0e3a9e'), (0.4, '#2a7ff0'), (0.7, '#62bdff'), (1.0, '#dff4ff')]),
                          rim_s=0.0, lo=-1, hi=-0.5, light_mix=0.0)
            elif n.startswith(('EyeWhite', 'EyeHighlight', 'FaceEyeline', 'FaceBrow', 'FaceMouth')):
                sh = (0.9, 0.86, 0.92) if 'Mouth' in n else (1, 1, 1)
                nm = toon('fia_' + n, img, shade=sh, rim_s=0.0, lo=-1, hi=-0.5, light_mix=0.1)
            elif n.startswith('Face_00'):
                nm = toon('fia_face', img, shade=skin_sh, rim=(0.3, 0.55, 1.0), rim_s=0.18, lo=0.02, hi=0.42, light_mix=0.25, tint=(0.97, 0.9, 0.86))
            elif n.startswith('Body_00'):
                nm = toon('fia_skin', img, shade=skin_sh, rim=(0.3, 0.55, 1.0), rim_s=0.3, lo=0.02, hi=0.42, light_mix=0.25, tint=(0.97, 0.9, 0.86))
            elif n.startswith('Bottoms'):
                nm = toon('fia_bottoms', None, col='#101522', shade=(0.6, 0.65, 0.85), rim_s=0.4)
            elif n.startswith('Shoes'):
                nm = toon('fia_shoes', img, shade=(0.6, 0.65, 0.85), recolor=(0.0, 1.0, [(0.0, '#06080f'), (0.6, '#1d2433'), (1.0, '#3fa0ff')]))
            else:
                nm = m
            new[n] = nm
    for o in (body, face, hair):
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name in new: s.material = new[s.material.name]
    # rubor en las mejillas
    fimg = tex_of(new['Face_00_SKIN'])
    if fimg is not None:
        pts = [uv_at(face, 'fia_face', Vector((sx * 0.047, -0.08, 1.413))) for sx in (-1, 1)]
        if all(p is not None for p in pts): paint_blush(fimg, face, [(p.x, 1 - p.y) for p in pts] if False else [(p.x, p.y) for p in pts])
    M = {}
    M['skin'] = toon('fia_skinflat', None, col='#fbe6da', shade=skin_sh, rim=(0.3, 0.55, 1.0), rim_s=0.3, lo=0.02, hi=0.42, light_mix=0.25, tint=(0.97, 0.9, 0.86))
    M['cloth'] = toon('fia_cloth', None, col='#141a27', shade=(0.55, 0.6, 0.8), rim=(0.2, 0.5, 1.0), rim_s=0.55, lo=0.03, hi=0.5, gloss=0.3)
    M['cloth2'] = toon('fia_cloth2', None, col='#1b2232', shade=(0.55, 0.6, 0.8), rim=(0.2, 0.5, 1.0), rim_s=0.5, gloss=0.5)
    M['tie'] = toon('fia_tie', None, col='#1f7cf2', shade=(0.55, 0.62, 0.9), rim=(0.4, 0.75, 1.0), rim_s=0.45, gloss=0.4)
    M['trim'] = glowm('fia_trim', '#2a8cff', 3.2)
    M['white'] = toon('fia_white', None, col='#f4f8ff', shade=(0.8, 0.85, 0.95), rim_s=0.0, emit='#ffffff', emit_s=0.5)
    M['dark'] = toon('fia_dark', None, col='#0d1018', shade=(0.6, 0.65, 0.8), rim=(0.3, 0.6, 1.0), rim_s=0.5, gloss=0.6)
    M['glow'] = glowm('fia_glow', '#36a3ff', 5.0)
    if os.environ.get('FIA_DEBUG'):
        M['skin'] = glowm('dbg_red', '#ff2020', 1.0); M['cloth'] = glowm('dbg_green', '#20ff40', 1.0)
    M['led'] = glowm('fia_led', '#7fd0ff', 8.0)
    return M

# ------------------------------------------------------------------ preparar la base
def merge_groups(o, mapping):
    """Pasa el peso de huesos de 'giro' (que sin las restricciones VRM no se mueven) a los huesos principales."""
    vg = o.vertex_groups
    for src, targets in mapping.items():
        if src not in vg: continue
        si = vg[src].index
        for t, _ in targets:
            if t not in vg: vg.new(name=t)
        for v in o.data.vertices:
            for g in v.groups:
                if g.group == si and g.weight > 0:
                    for t, f in targets: vg[t].add([v.index], g.weight * f, 'ADD')
        vg.remove(vg[src])

def twist_map():
    m = {}
    for s in ('L', 'R'):
        m.update({
            f'J_Aim_{s}_Shoulder': [(f'J_Bip_{s}_Shoulder', 0.5), (f'J_Bip_{s}_UpperArm', 0.5)],
            f'J_Roll_{s}_UpperArm': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Roll_{s}_Elbow': [(f'J_Bip_{s}_UpperArm', 0.5), (f'J_Bip_{s}_LowerArm', 0.5)],
            f'J_Roll_{s}_LowerArm': [(f'J_Bip_{s}_LowerArm', 1.0)],
            f'J_Roll_{s}_Hand': [(f'J_Bip_{s}_LowerArm', 1.0)],
            f'J_Aim_{s}_TopsUpperArm': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Sec_{s}_TopsUpperArmInside': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Sec_{s}_TopsUpperArmOutside': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Aim_{s}_UpperLeg': [(f'J_Bip_{s}_UpperLeg', 1.0)],
            f'J_Roll_{s}_UpperLeg': [(f'J_Bip_{s}_UpperLeg', 1.0)],
            f'J_Sec_{s}_TopsUpperLegFront': [(f'J_Bip_{s}_UpperLeg', 1.0)],
            f'J_Sec_{s}_TopsUpperLegBack': [(f'J_Bip_{s}_UpperLeg', 1.0)],
            f'J_Sec_{s}_TopsUpperLegSide': [(f'J_Bip_{s}_UpperLeg', 1.0)],
        })
    return m

def delete_material_faces(o, names):
    me = o.data; idx = {i for i, m in enumerate(me.materials) if m and m.name in names}
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in idx], context='FACES')
    bm.to_mesh(me); bm.free()

def bob_hair(o, z0=1.46, zend=1.36, zlow=1.03, flare=0.2):
    """Convierte el pelo largo en un bob: sube las puntas hasta la mandíbula y las abre un poco hacia fuera."""
    me = o.data; k = (z0 - zend) / (z0 - zlow); c = Vector((0.0, 0.012))
    for v in me.vertices:
        z = v.co.z
        if z >= z0: continue
        d = (z0 - z) / (z0 - zlow)
        v.co.z = z0 - (z0 - z) * k
        xy = Vector((v.co.x, v.co.y)) - c
        f = 1 + flare * d ** 1.5
        # hacia el frente no abrimos tanto (para no tapar la cara)
        if xy.y < 0: f = 1 + (f - 1) * (0.55 + 0.45 * abs(xy.x) / max(1e-6, xy.length))
        xy *= f; v.co.x, v.co.y = c.x + xy.x, c.y + xy.y
    me.update()

def import_base():
    bpy.ops.import_scene.gltf(filepath=get_base(), bone_heuristic='TEMPERANCE')
    for n in ('Icosphere', 'secondary'):
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    objs = {o.name: o for o in bpy.data.objects}
    global ARM; ARM = objs['Root']
    tm = twist_map()
    for n in ('Body', 'Face', 'Hair'): merge_groups(objs[n], tm)
    bob_hair(objs['Hair'])
    return objs

# ------------------------------------------------------------------ pegar piezas nuevas al cuerpo
_KD = {}
def body_kd(body):
    if body.name in _KD: return _KD[body.name]
    me = body.data; kd = KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(body.matrix_world @ v.co, v.index)
    kd.balance(); _KD[body.name] = kd; return kd

def bind(o, body, clamp=None):
    """Copia los pesos de hueso del vértice del cuerpo más cercano, para que la pieza se doble con la pose."""
    kd = body_kd(body); names = [g.name for g in body.vertex_groups]
    groups = {}
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        if clamp: p = clamp(p)
        _, i, _ = kd.find(p)
        for g in body.data.vertices[i].groups:
            if g.weight < 0.01: continue
            n = names[g.group]
            if n not in groups: groups[n] = o.vertex_groups.new(name=n)
            groups[n].add([v.index], g.weight, 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = ARM
    o.parent = ARM; return o

def bone_parent(o, bone):
    """Pega una pieza rígida a un hueso conservando su posición actual."""
    if o.type == 'MESH' and o.parent is None:
        o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    upd(); pb = ARM.pose.bones[bone]
    pm = ARM.matrix_world @ pb.matrix @ Matrix.Translation((0, ARM.data.bones[bone].length, 0))
    o.parent = ARM; o.parent_type = 'BONE'; o.parent_bone = bone
    o.matrix_parent_inverse = pm.inverted(); return o

def region_copy(body, name, keep, off, mat, src='fia_skin', xform=None, grow=False):
    """Copia una zona de la piel, la infla un poco y la vuelve ropa ajustada."""
    o = body.copy(); o.data = body.data.copy(); o.name = name; bpy.context.scene.collection.objects.link(o)
    o.modifiers.clear()
    me = o.data; skin = [i for i, m in enumerate(me.materials) if m and m.name.startswith(src)]
    bm = bmesh.new(); bm.from_mesh(me)
    test = any if grow else all
    dele = [f for f in bm.faces if f.material_index not in skin or not test(keep(o.matrix_world @ v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.normal_update()
    if xform:
        for v in bm.verts: v.co = xform(v.co)
        bm.normal_update()
    for v in bm.verts: v.co += v.normal * off(v.co)
    for f in bm.faces: f.material_index = 0
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(mat)
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = ARM
    return o

def boundary_loops(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    be = [e for e in bm.edges if e.is_boundary]; used = set(); loops = []
    adj = {}
    for e in be:
        for v in e.verts: adj.setdefault(v.index, []).append(e)
    for e0 in be:
        if e0.index in used: continue
        loop = [e0.verts[0].index, e0.verts[1].index]; used.add(e0.index); cur = e0.verts[1].index
        while True:
            nxt = [e for e in adj.get(cur, []) if e.index not in used]
            if not nxt: break
            e = nxt[0]; used.add(e.index); cur = e.other_vert(bm.verts[cur]).index
            if cur == loop[0]: break
            loop.append(cur)
        loops.append([o.matrix_world @ bm.verts[i].co.copy() for i in loop])
    bm.free(); return loops

def tube_line(name, pts, r, mat, closed=True, seg=8):
    """Tubo fino a lo largo de una línea (ribetes azules)."""
    bm = bmesh.new(); rings = []; n = len(pts)
    for i, p in enumerate(pts):
        a = pts[(i + 1) % n] if (closed or i < n - 1) else p; b = pts[i - 1] if (closed or i > 0) else p
        t = (a - b).normalized() if (a - b).length > 1e-9 else Vector((0, 0, 1))
        u = t.orthogonal().normalized(); w = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    o = mesh_obj(name, bm); setmat(o, mat); smooth(o, 0); return o

def smooth_pts(pts, it=3):
    for _ in range(it):
        pts = [(pts[i - 1] + pts[i] * 2 + pts[(i + 1) % len(pts)]) / 4 for i in range(len(pts))]
    return pts

# ------------------------------------------------------------------ ropa de Fia
def ray_front(o, x, z, y0=-1.0):
    """Punto de la superficie de o visto de frente (en reposo)."""
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg)
    inv = o.matrix_world.inverted()
    ok, loc, nor, _ = oe.ray_cast(inv @ Vector((x, y0, z)), inv.to_3x3() @ Vector((0, 1, 0)))
    if not ok: return None, None
    return o.matrix_world @ loc, (o.matrix_world.to_3x3() @ nor).normalized()

def outfit(objs, M):
    body = objs['Body']; P = []
    # top negro sin mangas: cubre justo donde la base no tiene piel; los hombros quedan descubiertos
    me = body.data; sk = {i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')}
    sbvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons if p.material_index in sk])
    # ¿hay piel debajo de cada punto de la camiseta? (rayo hacia dentro)
    tops_i = [i for i, m in enumerate(me.materials) if m and m.name.startswith('Tops_01')]
    bmt = bmesh.new(); bmt.from_mesh(me); bmt.normal_update(); covered = {}
    for f in bmt.faces:
        if f.material_index not in tops_i: continue
        for v in f.verts:
            if v.index in covered: continue
            hit = sbvh.ray_cast(v.co - v.normal * 0.0005, -v.normal, 0.07)
            covered[v.index] = hit[0] is not None
            key = (round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)); covered[key] = covered[v.index]
    bmt.free()
    def halter(x, z):
        if z < 1.17: return x < 0.135
        return x < 0.118 - (z - 1.17) / (1.326 - 1.17) * 0.07
    def keep_top(p):
        x, z = abs(p.x), p.z
        if z < 0.93 or z > 1.326 or x > 0.21: return False
        if z < 1.115: return x < 0.2
        if halter(x, z): return True
        return not covered.get((round(p.x, 5), round(p.y, 5), round(p.z, 5)), False)
    tight = tightener(body)
    top = region_copy(body, 'fia_top', keep_top, lambda co: 0.0006, M['cloth'], src='Tops_01', xform=tight, grow=True)
    delete_material_faces(body, {'Tops_01_CLOTH'})
    sol = top.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.002; sol.offset = 1
    top.modifiers.move(1, 0) if len(top.modifiers) > 1 else None
    smooth(top, 1); P.append(top)
    bpy.context.view_layer.update()
    # ribetes azules en las sisas y en el cuello
    for k, lp in enumerate(boundary_loops(top)):
        zs = [p.z for p in lp]
        if max(zs) < 1.0 or len(lp) < 8: continue
        tr = tube_line('fia_toptrim%d' % k, smooth_pts(lp, 2), 0.0016, M['trim'])
        P.append(bind(tr, body))
    # cuello de camisa
    P += collar(body, M)
    P += tie(top, body, M)
    for sx in (-1, 1): P += sleeve(body, sx, M)
    return P

def lerp_tab(z, tab):
    if z <= tab[0][0]: return tab[0][1]
    for (z0, a), (z1, b) in zip(tab, tab[1:]):
        if z <= z1: return a + (b - a) * (z - z0) / (z1 - z0)
    return tab[-1][1]

def tightener(body):
    """Ajusta la camiseta ancha de la base al cuerpo (cintura entallada, pecho y espalda más cerca)."""
    me = body.data; skin = {i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')}
    vs = [v.co.copy() for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons if p.material_index in skin]
    bvh = BVHTree.FromPolygons(vs, polys)
    def f(p):
        q = p.copy(); w = min(1.0, max(0.0, (1.115 - p.z) / 0.05))
        if w > 0:
            loc, nor, _, d = bvh.find_nearest(p, 0.12)
            if loc is not None:
                if nor.dot(p - loc) < 0: nor = -nor
                q = p.lerp(loc + nor * 0.0035, w)
        q.x *= lerp_tab(q.z, [(1.06, 1.0), (1.11, 0.9), (1.15, 0.83), (1.21, 0.84), (1.27, 0.93), (1.33, 1.0)])
        if q.y > -0.01: q.y = -0.01 + (q.y + 0.01) * lerp_tab(q.z, [(1.06, 1.0), (1.12, 0.78), (1.21, 0.8), (1.29, 1.0)])
        return q
    return f

def neck_ring(body, z, n=48):
    me = body.data; vs = [body.matrix_world @ v.co for v in me.vertices]
    ring = [p for p in vs if abs(p.z - z) < 0.006 and abs(p.x) < 0.07 and -0.06 < p.y < 0.1]
    cy = sum(p.y for p in ring) / len(ring); r = max(math.hypot(p.x, p.y - cy) for p in ring)
    return cy, r

def collar(body, M):
    P = []; cy, r = neck_ring(body, 1.315)
    r += 0.004
    # banda que rodea el cuello
    bm = bmesh.new(); rows = []
    angs = [math.radians(a) for a in range(-160, 161, 8)]
    for a in angs:
        d = Vector((math.sin(a), -math.cos(a), 0))
        rows.append([bm.verts.new(Vector((0, cy, 1.302)) + d * (r + 0.003)), bm.verts.new(Vector((0, cy, 1.334)) + d * (r - 0.001))])
    for A, B in zip(rows, rows[1:]): bm.faces.new((A[0], B[0], B[1], A[1]))
    band = mesh_obj('fia_collarband', bm); setmat(band, M['cloth2'])
    band.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0025; smooth(band, 1); P.append(bind(band, body))
    # solapas puntiagudas dobladas hacia abajo, con borde azul
    for sx in (-1, 1):
        bm = bmesh.new(); rows = []; edge = []
        steps = 12
        for i in range(steps + 1):
            t = i / steps
            a = math.radians(10 + 110 * t) * sx
            d = Vector((math.sin(a), -math.cos(a), 0))
            top_p = Vector((0, cy, 1.333)) + d * (r + 0.002)
            depth = 0.016 + 0.024 * (1 - t) ** 1.6
            out = 0.010 + 0.006 * (1 - t)
            low = Vector((0, cy, 1.333 - depth)) + d * (r + out)
            if t == 0: low.x = 0.012 * sx; low.y = cy - r - 0.016; low.z = 1.333 - 0.045
            rows.append([bm.verts.new(top_p), bm.verts.new(low)]); edge.append(low.copy())
        for A, B in zip(rows, rows[1:]): bm.faces.new((A[0], B[0], B[1], A[1]))
        fl = mesh_obj('fia_collar', bm); setmat(fl, M['cloth2'])
        fl.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0025; smooth(fl, 1); P.append(bind(fl, body))
        P.append(bind(tube_line('fia_collartrim', edge, 0.0013, M['trim'], closed=False), body))
    return P

def tie(top, body, M):
    P = []
    # nudo
    _, _ = None, None
    cy, r = neck_ring(body, 1.30)
    knot_c = Vector((0, cy - r - 0.006, 1.297))
    kn = F.sphere('fia_knot', knot_c, (0.011, 0.007, 0.012), M['tie'], sub=2); P.append(bind(kn, top))
    # hoja de la corbata, pegada al pecho
    bm = bmesh.new(); rows = []
    nz = 30; zs = [1.288 - i * 0.0079 for i in range(nz)]
    front = None
    for i, z in enumerate(zs):
        t = i / (nz - 1)
        w = 0.010 + 0.012 * min(1, t * 1.6)
        if t > 0.88: w *= max(0.0, (1 - t) / 0.12)
        xs = [w * (k / 2 - 1) for k in range(5)]
        # la corbata cuelga: va por delante del pecho y debajo del busto no se mete hacia dentro
        sf = []
        for x in (-0.024, -0.012, 0.0, 0.012, 0.024):
            p, n = ray_front(top, x, z)
            if p is not None: sf.append(-p.y)
        f = (max(sf) if sf else 0.12) + 0.005
        if front is not None: f = max(f, front - 0.3 * 0.0079)
        front = f
        rows.append([bm.verts.new(Vector((x, -f, z))) for x in xs])
    for A, B in zip(rows, rows[1:]):
        for k in range(4): bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
    o = mesh_obj('fia_tie', bm); setmat(o, M['tie']); o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.002; smooth(o, 1)
    P.append(bind(o, top))
    # logo Fi en la corbata, Fi.OS en el pecho y tres marcas
    def label(txt, x, z, size, mat, dy=-0.0075, surf=top, rotz=0.0):
        p, n = ray_front(surf, x, z)
        if p is None: return None
        t = F.text('fia_lbl', txt, p + Vector((0, dy, 0)), size, mat, rot=(math.pi / 2 - 0.25 * (n.z if n else 0), 0, rotz))
        t = F.to_mesh(t) if hasattr(F, 'to_mesh') else t
        return bind(t, top)
    for it in (label('Fi', 0.0, 1.11, 0.02, M['white'], surf=o, dy=-0.006),
               label('Fi.OS', 0.058, 1.178, 0.015, M['white'], dy=-0.014)):
        if it: P.append(it)
    for k in range(3):
        p, n = ray_front(top, -0.072 + k * 0.009, 1.175)
        if p is None: continue
        b = F.box('fia_mark', p + Vector((0, -0.003, 0)), (0.0035, 0.001, 0.0025), M['glow'], bev=0)
        P.append(bind(b, top))
    return P

def sleeve(body, sx, M):
    """Manga suelta acampanada desde la mitad del brazo hasta pasar la muñeca."""
    me = body.data; skin = [i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')]
    vs = set()
    for p in me.polygons:
        if p.material_index in skin: vs.update(p.vertices)
    pts = [body.matrix_world @ me.vertices[i].co for i in vs]
    arm_pts = [p for p in pts if p.x * sx > 0.17 and abs(p.z - 1.274) < 0.07 and abs(p.y - 0.025) < 0.07]
    x0, xe, xw = 0.175, 0.55, 0.53
    rings, nseg, nr = [], 28, 22
    bm = bmesh.new()
    for i in range(nr):
        t = i / (nr - 1); x = x0 + (xe - x0) * t
        sl = [p for p in arm_pts if abs(p.x * sx - min(x, xw)) < 0.012]
        if sl:
            cy_ = sum(p.y for p in sl) / len(sl); cz = sum(p.z for p in sl) / len(sl)
            ra = max(math.hypot(p.y - cy_, p.z - cz) for p in sl)
        else:
            cy_, cz, ra = 0.025, 1.274, 0.03
        fl = 0.006 + 0.04 * max(0.0, (t - 0.2) / 0.8) ** 1.8
        r = ra + fl
        ring = []
        for k in range(nseg):
            a = 2 * math.pi * k / nseg
            # la campana cae más por abajo
            drop = (0.5 - 0.5 * math.sin(a)) * fl * 0.6
            ring.append(bm.verts.new(Vector((x * sx, cy_ + math.cos(a) * r, cz + math.sin(a) * r - drop))))
        rings.append(ring)
    ring_co = [[v.co.copy() for v in r_] for r_ in rings]
    for A, B in zip(rings, rings[1:]):
        for k in range(nseg): bm.faces.new((A[k], A[(k + 1) % nseg], B[(k + 1) % nseg], B[k]))
    o = mesh_obj('fia_sleeve', bm); setmat(o, M['cloth'])
    bmesh.ops if False else None
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0025; smooth(o, 1)
    clamp = lambda p: Vector((sx * min(abs(p.x), 0.5), 0.025 + (p.y - 0.025) * 0.4, 1.274 + (p.z - 1.274) * 0.4))
    P = [bind(o, body, clamp)]
    # ribete y banda arriba, puño azul abajo
    for idx, rr in ((0, 0.0018), (2, 0.0016), (nr - 1, 0.0022)):
        ring = ring_co[idx]
        P.append(bind(tube_line('fia_sleevetrim', ring, rr, M['trim']), body, clamp))
    # parche Fi en la manga (por fuera)
    xp = 0.215
    sl = [p for p in arm_pts if abs(p.x * sx - xp) < 0.012]
    ztop = max(p.z for p in sl) if sl else 1.3
    pt = Vector((xp * sx, 0.012, ztop + 0.009))
    patch = F.box('fia_patch', pt, (0.016, 0.014, 0.0015), M['dark'], bev=0)
    bone = 'J_Bip_%s_UpperArm' % ('L' if sx > 0 else 'R')
    P.append(bone_parent(patch, bone))
    t = F.text('fia_patchfi', 'Fi', pt + Vector((0, 0, 0.002)), 0.016, M['white'], rot=(0, 0, 0))
    t = F.to_mesh(t) if hasattr(F, 'to_mesh') else t
    P.append(bone_parent(t, bone))
    return P

# ------------------------------------------------------------------ audífonos
def hexp(name, loc, r, d, mat, axis_x=True):
    o = F.cyl(name, loc, r, r, d, mat, seg=6, rot=(0, math.pi / 2, 0) if axis_x else (0, 0, 0), sub=0)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = r * 0.12; b.segments = 3; b.limit_method = 'ANGLE'
    return o

def headphones(M):
    P = []
    for sx in (-1, 1):
        n0 = len(P)
        cup = Vector((0.132 * sx, 0.012, 1.43))
        P.append(hexp('hp_cup', cup, 0.034, 0.03, M['dark']))
        P.append(hexp('hp_cuprim', cup + Vector((0.0155 * sx, 0, 0)), 0.035, 0.003, M['glow']))
        P.append(hexp('hp_cupface', cup + Vector((0.017 * sx, 0, 0)), 0.029, 0.003, M['dark']))
        for k, (dz, dy, r, tilt) in enumerate(((0.07, 0.004, 0.031, -14), (0.13, 0.018, 0.025, -26))):
            c = cup + Vector((-(0.006 + 0.012 * k) * sx, dy, dz))
            blk = hexp('hp_blk', c, r, 0.02, M['dark']); blk.rotation_euler = Euler((math.radians(tilt), math.pi / 2, 0)); P.append(blk)
            rim = hexp('hp_rim', c + Vector((0.0105 * sx, 0, 0)), r * 1.03, 0.0025, M['glow']); rim.rotation_euler = blk.rotation_euler; P.append(rim)
            fc = hexp('hp_face', c + Vector((0.012 * sx, 0, 0)), r * 0.86, 0.0025, M['dark']); fc.rotation_euler = blk.rotation_euler; P.append(fc)
            t = F.text('hp_fi', 'Fi', c + Vector((0.0145 * sx, 0, -0.001)), r * 0.95, M['white'], rot=(math.pi / 2 + math.radians(tilt) * 0, 0, math.pi / 2 * sx))
            P.append(t)
        rot = Matrix.Translation(cup) @ Matrix.Rotation(math.radians(-32 * sx), 4, 'Z') @ Matrix.Translation(-cup)
        upd()
        for o in P[n0:]: o.matrix_world = rot @ o.matrix_world
    band = [Vector((math.sin(a) * 0.13, 0.02, 1.47 + math.cos(a) * 0.16)) for a in [math.radians(-75 + i * 12.5) for i in range(13)]]
    q = [Vector(p) for p in ((-0.13, -0.005, 1.415), (-0.115, -0.05, 1.388), (-0.085, -0.08, 1.373), (-0.05, -0.09, 1.37))]
    P.append(tube_line('hp_mic', F2_smooth(q), 0.0026, M['dark'], closed=False))
    P.append(F.sphere('hp_mictip', (-0.046, -0.089, 1.37), (0.01, 0.006, 0.0065), M['dark'], sub=2))
    for dx in (-0.05, -0.043):
        P.append(F.sphere('hp_led', (dx, -0.0955, 1.3705), (0.0022, 0.001, 0.0022), M['led'], sub=0))
    for o in P: bone_parent(o, 'J_Bip_C_Head')
    return P

def F2_smooth(q, n=16):
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(q) - 1); k = min(int(t), len(q) - 2); f = t - k
        p0, p1, p2, p3 = q[max(k - 1, 0)], q[k], q[k + 1], q[min(k + 2, len(q) - 1)]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3))
    return out

# ------------------------------------------------------------------ pose
def upd(): bpy.context.view_layer.update()

def seg_local(bone, child):
    b = ARM.data.bones[bone]; c = ARM.data.bones[child]
    return (b.matrix_local.to_3x3().inverted() @ (c.head_local - b.head_local)).normalized()

def aim(bone, child, d, palm_local=None, palm_target=None, twist=0.0):
    """Gira el hueso para que apunte hacia d (espacio del esqueleto), con la palma hacia palm_target."""
    upd(); pb = ARM.pose.bones[bone]; M = pb.matrix.copy(); cur = M.to_3x3().normalized()
    a1 = seg_local(bone, child); d = Vector(d).normalized()
    if palm_local is None:
        q = (cur @ a1).rotation_difference(d); R = q.to_matrix() @ cur
    else:
        a2 = (palm_local - palm_local.project(a1)).normalized(); a3 = a1.cross(a2)
        pt = Vector(palm_target); b2 = (pt - pt.project(d)).normalized(); b3 = d.cross(b2)
        A = Matrix((a1, a2, a3)).transposed(); B = Matrix((d, b2, b3)).transposed()
        R = B @ A.inverted() @ Matrix.Identity(3)
        R = R @ ARM.data.bones[bone].matrix_local.to_3x3().inverted() @ ARM.data.bones[bone].matrix_local.to_3x3()
    if twist: R = Quaternion(d, math.radians(twist)).to_matrix() @ R
    pb.matrix = Matrix.Translation(M.translation) @ R.to_4x4(); upd()

def local_rot(bone, axis_arm, ang):
    """Rotación local alrededor de un eje dado en el espacio del esqueleto (en reposo)."""
    b = ARM.data.bones[bone]; ax = (b.matrix_local.to_3x3().inverted() @ Vector(axis_arm)).normalized()
    pb = ARM.pose.bones[bone]; pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion(ax, math.radians(ang)) @ pb.rotation_quaternion

def curl(side, fingers, angs, axis=(0, 1, 0)):
    s = 'L' if side > 0 else 'R'
    for f in fingers:
        for j, a in zip((1, 2, 3), angs):
            local_rot(f'J_Bip_{s}_{f}{j}', Vector(axis) * (1 if side > 0 else -1), a)

def hand_palm_local(side):
    """La palma en reposo (pose en T) mira hacia abajo."""
    s = 'L' if side > 0 else 'R'; b = ARM.data.bones[f'J_Bip_{s}_Hand']
    return (b.matrix_local.to_3x3().inverted() @ Vector((0, 0, -1))).normalized()

def pose_selfie():
    # brazos: el derecho de Fia (lado -x, izquierda de la pantalla) estirado hacia la cámara
    curl(-1, ('Middle', 'Ring', 'Little'), (-12, -18, -10)); curl(-1, ('Index',), (-6, -8, -6))
    aim('J_Bip_R_UpperArm', 'J_Bip_R_LowerArm', (-0.36, -0.72, -0.48))
    aim('J_Bip_R_LowerArm', 'J_Bip_R_Hand', (0.16, -0.97, 0.14))
    aim('J_Bip_R_Hand', 'J_Bip_R_Middle1', (-0.1, -0.96, 0.25), hand_palm_local(-1), (0.35, -0.3, -0.88))
    # el izquierdo junto a la mejilla, con el índice arriba (los demás dedos doblados)
    curl(1, ('Middle', 'Ring', 'Little'), (75, 85, 55)); curl(1, ('Index',), (0, 0, 0))
    aim('J_Bip_L_UpperArm', 'J_Bip_L_LowerArm', (0.42, -0.3, -0.86))
    aim('J_Bip_L_LowerArm', 'J_Bip_L_Hand', (-0.27, -0.24, 0.93))
    aim('J_Bip_L_Hand', 'J_Bip_L_Middle1', (-0.12, -0.12, 0.98), hand_palm_local(1), (-0.55, -0.8, 0.0))
    # pulgar doblado sobre los otros dedos
    aim('J_Bip_L_Thumb1', 'J_Bip_L_Thumb2', (0.3, -0.75, 0.55))
    aim('J_Bip_L_Thumb2', 'J_Bip_L_Thumb3', (0.75, -0.55, 0.3))
    # cabeza ladeada y un poquito hacia la cámara
    local_rot('J_Bip_C_Head', (0, 1, 0), 11); local_rot('J_Bip_C_Head', (0, 0, 1), -5); local_rot('J_Bip_C_Head', (1, 0, 0), 4)
    local_rot('J_Bip_C_Neck', (0, 1, 0), 4)
    local_rot('J_Bip_C_UpperChest', (0, 0, 1), -6); local_rot('J_Bip_C_Spine', (0, 0, 1), -4)
    upd()

def expression(face, kind='wink'):
    kb = face.data.shape_keys.key_blocks
    def k(n, v):
        n = 'Face_Blendshape.Fcl_' + n
        if n in kb: kb[n].value = v
    for b in kb: b.value = 0.0 if b.name != 'Basis' else b.value
    if kind == 'wink':
        k('EYE_Close_R', 1.0); k('EYE_Fun_L', 0.2); k('BRW_Fun', 0.6); k('MTH_Fun', 0.65); k('MTH_A', 0.45); k('MTH_Joy', 0.25)
    elif kind == 'happy':
        k('EYE_Joy', 1.0); k('BRW_Fun', 0.6); k('MTH_Fun', 0.8); k('MTH_A', 0.5)
    elif kind == 'talk':
        k('BRW_Fun', 0.4); k('MTH_A', 0.6); k('EYE_Fun', 0.15)

# ------------------------------------------------------------------ escena
def place_root():
    ARM.scale = (S, S, S); ARM.location = (0, 0, HZ - 0.12 - EYEZ * S); upd()

def build4(expr='wink', pose=True):
    objs = import_base()
    M = materials(objs)
    parts = outfit(objs, M) + headphones(M)
    expression(objs['Face'], expr)
    if pose: pose_selfie()
    place_root()
    return objs, M

def cameras(kind):
    if kind.startswith('b:'):      # b:HUESO:distancia  -> primer plano de un hueso (para revisar detalles)
        _, bn, dist = kind.split(':'); upd()
        pb = ARM.pose.bones[bn]; c = ARM.matrix_world @ pb.head
        F2.camera(tuple(c + Vector((0, -float(dist), 0))), tuple(c), lens=50)
    elif kind == 'cara':
        F2.camera(tuple(W((0.0, -0.75, 1.445))), tuple(W((0.0, 0, 1.425))), lens=60, focus=tuple(W((0.0, -0.08, 1.44))), fstop=2.8)
    elif kind == 'cuerpo':
        F2.camera(tuple(W((0.0, -2.6, 1.0))), tuple(W((0.0, 0, 0.95))), lens=40, focus=tuple(W((0.0, -0.05, 1.2))), fstop=4)
    else:
        F2.camera(tuple(W((-0.06, -0.6, 1.40))), tuple(W((0.0, 0, 1.32))), lens=26, focus=tuple(W((0.0, -0.08, 1.43))), fstop=2.0)

def lights4():
    sc = bpy.context.scene; F.world('#0b1a40', 0.35)
    def area(name, loc, tgt, power, size, col):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = power; L.size = size; L.color = col[:3]
        o = link(bpy.data.objects.new(name, L)); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    area('key', (-1.6, -2.8, HZ + 1.5), (0, 0, HZ - 0.3), 150, 2.5, (1.0, 0.93, 0.86))
    area('fill', (2.0, -2.2, HZ - 0.3), (0, 0, HZ - 0.3), 45, 3.0, hexc('#a9ccff'))
    area('rimL', (-1.8, 1.8, HZ + 0.9), (0, 0, HZ - 0.2), 260, 1.4, hexc('#3b8bff'))
    area('rimR', (1.9, 1.6, HZ + 0.6), (0, 0, HZ - 0.3), 280, 1.4, hexc('#2f7bff'))
    area('top', (0.2, 0.4, HZ + 2.4), (0, 0, HZ), 60, 1.8, hexc('#cfe4ff'))

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/fia4.png'); ap.add_argument('--res', default='1080x1080')
    ap.add_argument('--samples', type=int, default=64); ap.add_argument('--expr', default='wink'); ap.add_argument('--blend')
    ap.add_argument('--cam', default='selfie'); ap.add_argument('--nopose', action='store_true'); ap.add_argument('--nobg', action='store_true')
    a = ap.parse_args(argv)
    F.reset(); F.MATS.clear()
    build4(a.expr, not a.nopose)
    if not a.nobg: F3.bg_panels()
    lights4(); cameras(a.cam)
    F3.render3(tuple(int(x) for x in a.res.split('x')), a.out, a.samples)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)
    bpy.ops.render.render(write_still=True); print('RENDER OK', a.out)

if __name__ == '__main__':
    main()
