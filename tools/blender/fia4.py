"""Fia v4: Fia en 3D sobre una base anime profesional (VRoid) con su ropa, pelo y accesorios.

La base es el modelo de ejemplo "VRM1_Constraint_Twist_Sample" de pixiv (three-vrm).
Licencia del modelo (metadatos VRM 1.0): uso para todos, uso comercial permitido,
modificación y redistribución permitidas, sin obligación de dar crédito.
El script lo descarga solo la primera vez (tools/blender/base/, ignorado por git).

Sobre esa base el script hace a Fia: pelo corto azul tipo bob, ojos azules, rubor,
cuerpo con pecho, cintura y muslos como la referencia, blusa negra entallada sin mangas
con cuello, faldón, costuras azules y botones, corbata azul, falda plisada en campana,
medias largas, botines, mangas sueltas acampanadas con borde azul, logos Fi / Fi.OS,
audífonos con micrófono, pose de selfie con guiño y fondo de la app.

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
         lo=0.04, hi=0.5, emit=None, emit_s=0.0, spec=None, light_mix=0.35, gloss=0.0, tint=None,
         ao=0.0, ao_dist=0.12, ao_col=(0.35, 0.42, 0.75), hair_spec=0.0, vgrad=None):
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
    if ao:   # oclusión ambiental: oscurece los huecos (entre mechones, bajo el cuello, pliegues)
        an = N.new('ShaderNodeAmbientOcclusion'); an.inputs['Distance'].default_value = ao_dist; an.samples = 8
        af = N.new('ShaderNodeMath'); af.operation = 'POWER'; af.inputs[1].default_value = 1.0
        L.new(an.outputs['AO'], af.inputs[0])
        am = N.new('ShaderNodeMix'); am.data_type = 'RGBA'; am.blend_type = 'MULTIPLY'
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(af.outputs[0], inv.inputs[1])
        k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = ao; L.new(inv.outputs[0], k.inputs[0])
        L.new(k.outputs[0], am.inputs['Factor']); L.new(col_out, am.inputs['A']); am.inputs['B'].default_value = (*ao_col, 1)
        col_out = am.outputs['Result']
    if vgrad:   # degradado vertical: las puntas del pelo un poco más oscuras que la coronilla (da volumen)
        z_lo, z_hi, dk = vgrad
        tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sx.inputs[0])
        vm = N.new('ShaderNodeMapRange'); vm.interpolation_type = 'SMOOTHSTEP'
        vm.inputs['From Min'].default_value = z_lo; vm.inputs['From Max'].default_value = z_hi
        vm.inputs['To Min'].default_value = 1.0; vm.inputs['To Max'].default_value = 0.0; L.new(sx.outputs['Z'], vm.inputs['Value'])
        vg = N.new('ShaderNodeMix'); vg.data_type = 'RGBA'; vg.blend_type = 'MULTIPLY'
        L.new(vm.outputs['Result'], vg.inputs['Factor']); L.new(col_out, vg.inputs['A']); vg.inputs['B'].default_value = (*dk, 1)
        col_out = vg.outputs['Result']
    if hair_spec and img is not None:   # brillo de luz sobre el pelo, cortado en mechones (como en el anime 3D)
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.32
        g2 = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], g2.inputs[0])
        gb = N.new('ShaderNodeRGBToBW'); L.new(g2.outputs['Color'], gb.inputs[0])
        gm = N.new('ShaderNodeMapRange'); gm.interpolation_type = 'SMOOTHSTEP'
        gm.inputs['From Min'].default_value = 0.08; gm.inputs['From Max'].default_value = 0.4; L.new(gb.outputs[0], gm.inputs['Value'])
        tb = N.new('ShaderNodeRGBToBW'); L.new(t.outputs['Color'], tb.inputs[0])
        tm = N.new('ShaderNodeMapRange'); tm.inputs['From Min'].default_value = 0.06; tm.inputs['From Max'].default_value = 0.14
        L.new(tb.outputs[0], tm.inputs['Value'])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(gm.outputs['Result'], mu.inputs[0]); L.new(tm.outputs['Result'], mu.inputs[1])
        mu2 = N.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = hair_spec; L.new(mu.outputs[0], mu2.inputs[0])
        hs = N.new('ShaderNodeMix'); hs.data_type = 'RGBA'; hs.blend_type = 'SCREEN'
        L.new(mu2.outputs[0], hs.inputs['Factor']); L.new(col_out, hs.inputs['A']); hs.inputs['B'].default_value = hexc('#d9f4ff')
        col_out = hs.outputs['Result']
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
    skin_sh = (0.94, 0.72, 0.72)
    skin_t = (0.94, 0.83, 0.79)
    new = {}
    def rep(o, old, m):
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name == old: o.material_slots[i].material = m
    # (rangos en valores lineales: la textura llega al shader ya convertida desde sRGB)
    blue_hair = (0.045, 0.15, [(0.0, '#0a56a6'), (0.35, '#1886e4'), (0.7, '#2aa0f6'), (1.0, '#62c2ff')])
    for o in (body, face, hair):
        for s in o.material_slots:
            m = s.material
            if m is None or m.name in new: continue
            img = tex_of(m); n = m.name
            if n.startswith('Hair_00'):
                spe = bpy.data.images.get('Hair_00_spe')
                nm = toon('fia_hair', img, shade=(0.4, 0.56, 0.88), recolor=blue_hair, rim=(0.4, 0.8, 1.0), rim_s=0.42, spec=None, lo=-0.1, hi=0.35, light_mix=0.08,
                          ao=0.7, ao_dist=0.09, ao_col=(0.2, 0.4, 0.85), hair_spec=0.55, vgrad=(1.36, 1.58, (0.46, 0.6, 0.88)))
            elif n.startswith('HairBack'):
                nm = toon('fia_hairback', img, shade=(0.6, 0.7, 0.95), recolor=(0.047, 0.095, blue_hair[2]), rim_s=0.4, ao=0.6, ao_dist=0.18)
            elif n.startswith('EyeIris'):
                nm = toon('fia_iris', img, shade=(1, 1, 1), recolor=(0.0, 0.3, [(0.0, '#061646'), (0.07, '#0c3794'), (0.22, '#1a69dc'), (0.45, '#3a9dff'), (0.75, '#8fd2ff'), (1.0, '#e8f8ff')]),
                          rim_s=0.0, lo=-1, hi=-0.5, light_mix=0.0)
            elif n.startswith(('EyeWhite', 'EyeHighlight', 'FaceEyeline', 'FaceBrow', 'FaceMouth')):
                sh = (0.9, 0.86, 0.92) if 'Mouth' in n else (1, 1, 1)
                tn = {'FaceEyeline': (0.34, 0.34, 0.5), 'FaceBrow': (0.45, 0.62, 1.0)}.get(n.split('_')[0])
                nm = toon('fia_' + n, img, shade=sh, rim_s=0.0, lo=-1, hi=-0.5, light_mix=0.1, tint=tn)
            elif n.startswith('Face_00'):
                nm = toon('fia_face', img, shade=skin_sh, rim=(0.3, 0.55, 1.0), rim_s=0.16, lo=0.05, hi=1.1, light_mix=0.2, tint=skin_t,
                          ao=0.35, ao_dist=0.1, ao_col=(0.85, 0.55, 0.6))
            elif n.startswith('Body_00'):
                nm = toon('fia_skin', img, shade=skin_sh, rim=(0.3, 0.6, 1.0), rim_s=0.35, lo=-0.02, hi=0.6, light_mix=0.2, tint=skin_t,
                          ao=0.45, ao_dist=0.12, ao_col=(0.8, 0.5, 0.58))
            elif n.startswith('Bottoms'):
                nm = toon('fia_bottoms', None, col='#171d2c', shade=(0.5, 0.56, 0.78), rim=(0.25, 0.55, 1.0), rim_s=0.6, lo=0.0, hi=0.65,
                          gloss=0.3, ao=0.6, ao_dist=0.15, ao_col=(0.3, 0.35, 0.55))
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
    M['hair_tex'] = new.get('Hair_00_HAIR')
    M['skin'] = toon('fia_skinflat', None, col='#fbe6da', shade=skin_sh, rim=(0.3, 0.55, 1.0), rim_s=0.3, lo=-0.02, hi=0.6, light_mix=0.2, tint=skin_t)
    M['cloth'] = toon('fia_cloth', None, col='#1a2132', shade=(0.5, 0.56, 0.78), rim=(0.25, 0.55, 1.0), rim_s=0.6, lo=0.0, hi=0.65, gloss=0.35,
                      ao=0.6, ao_dist=0.15, ao_col=(0.3, 0.35, 0.55))
    M['cloth2'] = toon('fia_cloth2', None, col='#1d2536', shade=(0.55, 0.6, 0.8), rim=(0.25, 0.55, 1.0), rim_s=0.5, gloss=0.5, ao=0.5)
    M['skirt'] = toon('fia_skirtm', None, col='#161c2c', shade=(0.6, 0.66, 0.9), rim=(0.25, 0.55, 1.0), rim_s=0.5, lo=0.0, hi=0.7, gloss=0.1,
                      ao=0.55, ao_dist=0.12, ao_col=(0.3, 0.35, 0.6), light_mix=0.1, tint=(0.86, 0.92, 1.0))   # falda: negro azulado, sin brillo marrón
    M['tie'] = toon('fia_tie', None, col='#2189ea', shade=(0.5, 0.62, 0.9), rim=(0.45, 0.8, 1.0), rim_s=0.45, gloss=0.4, lo=0.0, hi=0.65, ao=0.5)
    M['trim'] = glowm('fia_trim', '#2a8cff', 1.7)
    M['stock'] = toon('fia_stock', None, col='#10141f', shade=(0.45, 0.5, 0.75), rim=(0.3, 0.6, 1.0), rim_s=0.8, lo=0.0, hi=0.6, gloss=0.55,
                      ao=0.4, ao_dist=0.12, ao_col=(0.3, 0.35, 0.55))
    M['boot'] = toon('fia_boot', None, col='#121722', shade=(0.5, 0.55, 0.78), rim=(0.3, 0.6, 1.0), rim_s=0.6, lo=0.0, hi=0.6, gloss=0.6, ao=0.5)
    M['sole'] = glowm('fia_sole', '#2f9bff', 2.6)
    M['lace'] = toon('fia_lace', None, col='#3b4b6b', shade=(0.6, 0.65, 0.85), rim=(0.3, 0.6, 1.0), rim_s=0.4)      # ribete azul (brilla menos que antes: tela, no neón)
    M['white'] = toon('fia_white', None, col='#f4f8ff', shade=(0.8, 0.85, 0.95), rim_s=0.0, emit='#ffffff', emit_s=0.5)
    M['dark'] = toon('fia_dark', None, col='#0d1018', shade=(0.6, 0.65, 0.8), rim=(0.3, 0.6, 1.0), rim_s=0.5, gloss=0.6)
    M['glow'] = glowm('fia_glow', '#36a3ff', 5.0)
    M['hairflat'] = toon('fia_hairflat', None, col='#2296f0', shade=(0.52, 0.7, 0.92), rim=(0.4, 0.8, 1.0), rim_s=0.5, lo=-0.1, hi=0.35, light_mix=0.08)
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

def bob_hair(o, z0=1.465, zend=1.352, p=2.1, puff=0.028, tuck=0.005, vol=0.075):
    """Convierte el pelo largo en un bob: cada mechón cae recto desde la altura de las sienes
    (ya no se abre hacia los lados como coletas), con un poco de volumen a media altura y las
    puntas metidas hacia dentro, como un bob de verdad. Largos un poco distintos para que se vean capas."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); comp = []
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        comps.append(comp)
    bm.free()
    c = Vector((0.0, 0.012)); NB = 16
    for comp in comps:
        vs = [me.vertices[k] for k in comp]
        zmin = min(v.co.z for v in vs)
        if zmin >= z0: continue
        tip = min(vs, key=lambda v: v.co.z).co
        jit = 0.011 * math.sin(41 * tip.x + 29 * tip.y + 1.3) + 0.006 * math.sin(97 * tip.x - 63 * tip.y)
        front = tip.y < -0.02
        end = zend + jit + (0.004 if front else 0.0)
        L = z0 - zmin; Ln = max(0.02, z0 - end)
        low = [v for v in vs if v.co.z < z0]
        ref = [v.co for v in vs if abs(v.co.z - z0) < 0.012] or [tip]
        R = Vector((sum(q.x for q in ref) / len(ref), sum(q.y for q in ref) / len(ref)))
        # línea central del mechón (media por tramos de altura)
        acc = [[0.0, 0.0, 0] for _ in range(NB)]
        for v in low:
            t = (z0 - v.co.z) / L; i = min(NB - 1, int(t * NB))
            acc[i][0] += v.co.x; acc[i][1] += v.co.y; acc[i][2] += 1
        cen = []
        for i in range(NB):
            if acc[i][2]: cen.append(Vector((acc[i][0] / acc[i][2], acc[i][1] / acc[i][2])))
            else: cen.append(cen[-1] if cen else R.copy())
        def cl(t):
            u = min(NB - 1.0, max(0.0, t * NB - 0.5)); i = int(u); j = min(NB - 1, i + 1); f = u - i
            return cen[i].lerp(cen[j], f)
        d = R - c; d = d.normalized() if d.length > 1e-6 else Vector((0, 1))
        side = abs(d.x); fr = max(0.0, -d.y)
        a_puff = puff * (0.35 + 0.65 * side) * (1 - 0.6 * fr)
        for v in low:
            t = (z0 - v.co.z) / L
            off = Vector((v.co.x, v.co.y)) - cl(t)
            q = t ** p                       # posición nueva a lo largo del mechón (0 arriba, 1 punta)
            r = a_puff * math.sin(math.pi * min(1.0, q)) * (1 - 0.3 * q) - tuck * q ** 3
            xy = R + off * 0.8 + d * r
            v.co.x, v.co.y = xy.x, xy.y
            v.co.z = z0 - Ln * q
    # más volumen: inflar el pelo desde el centro de la cabeza (menos por delante, para no tapar la cara)
    hc = Vector((0.0, 0.015, 1.47))
    for v in me.vertices:
        d = v.co - hc
        if d.length < 1e-6: continue
        front = max(0.0, -d.normalized().y)
        side = 1.0 - front
        crown = min(1.0, max(0.0, (v.co.z - 1.5) / 0.07))
        k = 1.0 + (vol * side + 0.015 * front) * (1.0 if v.co.z < 1.56 else max(0.3, 1 - (v.co.z - 1.56) / 0.06)) + 0.045 * crown * (0.4 + 0.6 * side)
        v.co = hc + d * k
    me.update()

def import_base():
    bpy.ops.import_scene.gltf(filepath=get_base(), bone_heuristic='TEMPERANCE')
    for n in ('Icosphere', 'secondary'):
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    objs = {o.name: o for o in bpy.data.objects}
    global ARM; ARM = objs['Root']
    tm = twist_map()
    for n in ('Body', 'Face', 'Hair'): merge_groups(objs[n], tm)
    thick_legs(objs['Body'])
    bust(objs['Body'])
    bob_hair(objs['Hair'])
    face_reshape(objs['Face'])
    return objs

LEG_GAIN = [(0.08, 0.0), (0.2, 0.02), (0.33, 0.1), (0.44, 0.03), (0.52, 0.06), (0.6, 0.3), (0.68, 0.42),
            (0.76, 0.42), (0.84, 0.3), (0.91, 0.14), (0.97, 0.03), (1.02, 0.0)]

def thick_legs(body, gain=LEG_GAIN, w_in=0.75):
    """Muslos y caderas más gruesos (como la referencia): cada pierna se ensancha alrededor de su hueso,
    sobre todo hacia fuera y por delante/detrás; hacia dentro solo un poco, sin cruzar el centro.
    Solo se mueve lo que pesa en caderas/piernas (las manos y la cintura no cambian)."""
    me = body.data; mw = body.matrix_world; inv = mw.inverted()
    legs = {'J_Bip_C_Hips'} | {f'J_Bip_{s}_{b}' for s in 'LR' for b in ('UpperLeg', 'LowerLeg', 'Foot')}
    legs |= {f'J_{k}_{s}_UpperLeg' for s in 'LR' for k in ('Aim', 'Roll')}      # huesos de giro (si no se fusionaron)
    gi = {g.index for g in body.vertex_groups if g.name in legs}
    bones = ARM.data.bones; am = ARM.matrix_world
    def line(b):
        return am @ bones[b].head_local, am @ bones[b].tail_local
    up_h, up_t = line('J_Bip_L_UpperLeg'); lo_h, lo_t = line('J_Bip_L_LowerLeg')
    def center(z):
        a, b = (up_h, up_t) if z >= lo_h.z else (lo_h, lo_t)
        t = min(1.0, max(0.0, (a.z - z) / (a.z - b.z)))
        return a.lerp(b, t)
    for v in me.vertices:
        w = sum(g.weight for g in v.groups if g.group in gi)
        if w < 0.01: continue
        p = mw @ v.co; g_ = lerp_tab(p.z, gain) * min(1.0, w)
        if g_ <= 0: continue
        s = 1.0 if p.x >= 0 else -1.0; c = center(p.z)
        dx = p.x - s * c.x; dy = p.y - c.y
        wx = 1.0 if dx * s >= 0 else w_in * _sstep(0.0, 0.035, abs(p.x))
        front = lerp_tab(p.z, [(0.78, 0.85), (0.88, 0.1)])          # la barriga no crece
        wy = front if dy < 0 else 0.8
        nx = p.x + dx * g_ * wx
        if nx * s < min(p.x * s, 0.005): nx = s * min(p.x * s, 0.005)
        v.co = inv @ Vector((nx, p.y + dy * g_ * wy, p.z))
    me.update()

def bust(body, g=0.72, R=0.13, drop=0.013):
    """Pecho más grande (como la referencia). Mueve la piel y la camiseta de la base a la vez, así la
    camiseta queda ajustada al pecho nuevo. Cada lado crece alrededor de un centro dentro del pecho,
    solo por delante; entre los dos casi no crece (sin 'monopecho') y cae un poco por su peso."""
    me = body.data; mw = body.matrix_world; inv = mw.inverted()
    chest = {'J_Bip_C_UpperChest', 'J_Bip_C_Chest', 'J_Bip_C_Spine'} | {f'J_Sec_{s}_Bust{k}' for s in 'LR' for k in (1, 2)}
    gi = {g_.index for g_ in body.vertex_groups if g_.name in chest}
    for v in me.vertices:
        wm = sum(g_.weight for g_ in v.groups if g_.group in gi)
        if wm < 0.05: continue
        p = mw @ v.co; dsp = Vector()
        for s in (-1, 1):
            C = Vector((0.058 * s, -0.06, 1.178)); r = p - C; d = r.length
            if d >= R: continue
            w = (1 - (d / R) ** 2) ** 1.5 * _sstep(-0.04, -0.09, p.y) * _sstep(-0.01, 0.03, p.x * s) * min(1.0, wm)
            dsp += r * g * w + Vector((0.006 * s, 0.0, -drop)) * w
        if dsp.length_squared > 0: v.co = inv @ (p + dsp)
    me.update()

def face_reshape(face, eye_s=(1.19, 1.29), chin=0.93, cheek=0.04, nose=0.006):
    """Ojos más grandes, nariz más pequeña, barbilla más corta y mejillas más llenas (más parecida a la referencia).
    Se aplica igual a todas las formas de la cara (guiño, bocas...), para que sigan funcionando."""
    me = face.data; names = [m.name if m else '' for m in me.materials]
    eye_m = {i for i, n in enumerate(names) if n.startswith(('EyeWhite', 'EyeIris', 'EyeHighlight', 'FaceEyeline'))}
    eye_v = set()
    for pl in me.polygons:
        if pl.material_index in eye_m: eye_v.update(pl.vertices)
    white = {i for pl in me.polygons if names[pl.material_index].startswith('EyeWhite') for i in pl.vertices}
    cen = {}
    for sd in (-1, 1):
        pts = [me.vertices[i].co for i in white if me.vertices[i].co.x * sd > 0]
        cen[sd] = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, 0, (min(p.z for p in pts) + max(p.z for p in pts)) / 2))
    zc = 1.385
    def T(i, p):
        q = p.copy()
        if i in eye_v:
            c = cen[1 if q.x > 0 else -1]
            q.x = c.x + (q.x - c.x) * eye_s[0]; q.z = c.z + (q.z - c.z) * eye_s[1]
        if q.z < zc: q.z = zc - (zc - q.z) * chin
        if 1.35 < q.z < 1.44 and q.y < 0.02:
            w = math.sin(math.pi * (q.z - 1.35) / 0.09) * min(1.0, (0.02 - q.y) / 0.06)
            q.x *= 1 + cheek * w
        if q.y < -0.07 and i not in eye_v:      # nariz más pequeña (estilo anime: casi solo un punto)
            q.y += nose * math.exp(-(q.x / 0.008) ** 2 - ((q.z - 1.408) / 0.007) ** 2)
        return q
    for kb in me.shape_keys.key_blocks:
        for i, d in enumerate(kb.data): d.co = T(i, d.co)
    basis = me.shape_keys.key_blocks[0]
    for i, v in enumerate(me.vertices): v.co = basis.data[i].co
    me.update()

# ------------------------------------------------------------------ pegar piezas nuevas al cuerpo
_KD = {}
def body_kd(body):
    if body.name in _KD: return _KD[body.name]
    me = body.data; kd = KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(body.matrix_world @ v.co, v.index)
    kd.balance(); _KD[body.name] = kd; return kd

def bind(o, body, clamp=None, k=1):
    """Copia los pesos de hueso del cuerpo cercano, para que la pieza se doble con la pose.
    Con k > 1 promedia varios vértices (la pieza se dobla suave, sin escalones)."""
    if o.parent is None and o.type == 'MESH' and o.matrix_basis != Matrix.Identity(4):
        o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)      # posición real antes de copiar pesos
    kd = body_kd(body); names = [g.name for g in body.vertex_groups]
    groups = {}
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        if clamp: p = clamp(p)
        acc = {}; tot = 0.0
        for _, i, dist in (kd.find_n(p, k) if k > 1 else [kd.find(p)]):
            wd = 1.0 / (dist + 0.004); tot += wd
            for g in body.data.vertices[i].groups:
                acc[g.group] = acc.get(g.group, 0.0) + g.weight * wd
        for gi, w in acc.items():
            w /= tot
            if w < 0.01: continue
            n = names[gi]
            if n not in groups: groups[n] = o.vertex_groups.new(name=n)
            groups[n].add([v.index], w, 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = ARM
    o.parent = ARM; return o

_ALONG = {}
def bind_along(o, body, sx, sig=0.011):
    """Pesos de una manga: dependen solo de la posición a lo largo del brazo (promedio de la piel de esa altura)."""
    if sx not in _ALONG:
        skin = {i for i, m in enumerate(body.data.materials) if m and m.name.startswith('fia_skin')}
        vi = {i for p in body.data.polygons if p.material_index in skin for i in p.vertices}
        names = [g.name for g in body.vertex_groups]; pts = []
        for i in vi:
            v = body.data.vertices[i]; q = body.matrix_world @ v.co
            if q.x * sx > 0.12 and abs(q.z - 1.274) < 0.07 and abs(q.y - 0.025) < 0.07: pts.append((q.x * sx, {names[g.group]: g.weight for g in v.groups}))
        tab = []
        for k in range(121):
            x = 0.14 + 0.36 * k / 120; acc = {}; tot = 0.0
            for px, ws in pts:
                w = math.exp(-((px - x) / sig) ** 2)
                if w < 1e-4: continue
                tot += w
                for n, a in ws.items(): acc[n] = acc.get(n, 0.0) + a * w
            top = sorted(((a / max(tot, 1e-9), n) for n, a in acc.items()), reverse=True)[:4]; t = sum(a for a, _ in top) or 1.0
            tab.append({n: a / t for a, n in top})
        _ALONG[sx] = tab
    if o.matrix_basis != Matrix.Identity(4): o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    groups = {}
    for v in o.data.vertices:
        f = min(119.999, max(0.0, (v.co.x * sx - 0.14) / 0.36 * 120)); i = int(f); t = f - i; ws = {}
        for tb, k in ((_ALONG[sx][i], 1 - t), (_ALONG[sx][i + 1], t)):
            for n, a in tb.items(): ws[n] = ws.get(n, 0.0) + a * k
        for n, a in ws.items():
            if a < 0.004: continue
            if n not in groups: groups[n] = o.vertex_groups.new(name=n)
            groups[n].add([v.index], a, 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = ARM; o.parent = ARM; return o

def bone_parent(o, bone):
    """Pega una pieza rígida a un hueso conservando su posición actual."""
    if o.type == 'MESH' and o.parent is None:
        o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    upd(); pb = ARM.pose.bones[bone]
    pm = ARM.matrix_world @ pb.matrix @ Matrix.Translation((0, ARM.data.bones[bone].length, 0))
    o.parent = ARM; o.parent_type = 'BONE'; o.parent_bone = bone
    o.matrix_parent_inverse = pm.inverted(); return o

def region_copy(body, name, keep, off, mat, src='fia_skin', xform=None, grow=False, weld=False):
    """Copia una zona de la piel, la infla un poco y la vuelve ropa ajustada."""
    o = body.copy(); o.data = body.data.copy(); o.name = name; bpy.context.scene.collection.objects.link(o)
    o.modifiers.clear()
    me = o.data; skin = [i for i, m in enumerate(me.materials) if m and m.name.startswith(src)]
    bm = bmesh.new(); bm.from_mesh(me)
    test = any if grow else all
    dele = [f for f in bm.faces if f.material_index not in skin or not test(keep(o.matrix_world @ v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if weld: bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=6e-4)    # costuras cerradas (sin rendijas)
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

def boundary_loops(o, idx=False):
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
        loops.append(list(loop) if idx else [o.matrix_world @ bm.verts[i].co.copy() for i in loop])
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

def resample_loop(pts, step):
    """Reparte los puntos de un lazo cerrado a distancia fija (quita los dientes del borde de la malla)."""
    L = sum((pts[(i + 1) % len(pts)] - pts[i]).length for i in range(len(pts)))
    n = max(8, int(L / step)); return resample(pts + [pts[0]], n + 1)[:-1]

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

def base_top(body, M, zcut=None):
    """Top negro ajustado sin mangas (sale de la camiseta de la base), con ribetes azules en los bordes.
    zcut: altura a la que se corta por abajo (traje de playa); sin ella llega a la cintura, bajo el faldón."""
    P = []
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
        if z < 0.975 or z > 1.326 or x > 0.21: return False
        if z < 1.115: return x < 0.2
        if halter(x, z): return True
        return not covered.get((round(p.x, 5), round(p.y, 5), round(p.z, 5)), False)
    tight = tightener(body)
    top = region_copy(body, 'fia_top', keep_top, lambda co: 0.0006, M['cloth'], src='Tops_01', xform=tight, grow=True, weld=bool(zcut))
    delete_material_faces(body, {'Tops_01_CLOTH', 'fia_bottoms', 'fia_shoes'})   # sin short ni zapatos de la base
    if zcut: cut_plane(top, (0, 0, zcut), (0, 0, -1))
    sol = top.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.002; sol.offset = 1
    top.modifiers.move(1, 0) if len(top.modifiers) > 1 else None
    smooth(top, 1); P.append(top)
    bpy.context.view_layer.update()
    # bordes de las sisas y el cuello: se alisan (sin dientes) y llevan ribete azul encima
    mw = top.matrix_world; inv = mw.inverted(); tv = top.data.vertices; trims = []
    for k, li in enumerate(boundary_loops(top, idx=True)):
        lp = [mw @ tv[i].co for i in li]
        if len(lp) < 8 or sum((a - b).length for a, b in zip(lp, lp[1:])) < 0.1: continue      # (agujeritos: sin ribete)
        if sum(q.z for q in lp) / len(lp) < 1.05: continue          # borde de abajo: queda bajo el faldón
        S = smooth_pts(resample_loop(lp, 0.004), 40)
        kd = KDTree(len(S))
        for j, q in enumerate(S): kd.insert(q, j)
        kd.balance()
        for i in li: tv[i].co = inv @ kd.find(mw @ tv[i].co)[0]
        trims.append(tube_line('fia_toptrim%d' % k, S, 0.0017, M['trim']))
    top.data.update()
    # el ribete toma los pesos de la propia camiseta: sigue su borde exacto al levantar los brazos (sin ondas)
    for tr in trims: P.append(bind(tr, top, k=3))
    return top, P

def outfit(objs, M):
    body = objs['Body']; top, P = base_top(body, M)
    # falda plisada, medias largas y botines (como la referencia de cuerpo entero)
    under = region_copy(body, 'fia_under', lambda p: 0.82 < p.z < 0.99, lambda co: 0.0015, M['cloth2'])
    smooth(under, 0); P.append(under)
    sk = skirt(body, M); P += sk
    P += vest(top, body, [o for o in sk if o.name.startswith(('fia_skirt', 'fia_waistband'))], M)
    P += stockings(body, M)
    P += boots(body, M)
    # cuello de camisa
    P += collar(body, top, M)
    P += tie(top, body, M)
    for sx in (-1, 1): P += sleeve(body, sx, M)
    return P

# ------------------------------------------------------------------ falda, medias y botines
def ring_probe(o, cx, cy, z, n=32, out=0.0):
    """Puntos de la superficie de o alrededor de un eje vertical (cx, cy) a la altura z."""
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); inv = o.matrix_world.inverted(); mw = o.matrix_world
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n; d = Vector((math.sin(a), -math.cos(a), 0.0))
        st = Vector((cx, cy, z))                 # desde dentro hacia fuera: nunca toca la otra pierna
        ok, loc, nor, _ = oe.ray_cast(inv @ st, inv.to_3x3() @ d, distance=0.2)
        if ok: pts.append(mw @ loc + d * out); continue
        pts.append(None)
    for k in range(n):                     # huecos: promedio de los vecinos
        if pts[k] is None:
            a_ = next((pts[(k - j) % n] for j in range(1, n) if pts[(k - j) % n] is not None), None)
            b_ = next((pts[(k + j) % n] for j in range(1, n) if pts[(k + j) % n] is not None), None)
            pts[k] = (a_ + b_) / 2 if a_ and b_ else Vector((cx, cy, z))
    return pts

def band_mesh(name, lo, hi, mat):
    """Banda entre dos anillos de puntos (mismo número de puntos)."""
    bm = bmesh.new(); A = [bm.verts.new(p) for p in lo]; B = [bm.verts.new(p) for p in hi]; n = len(A)
    for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    o = mesh_obj(name, bm); setmat(o, mat); smooth(o, 0); return o

def leg_center(body, sx, z):
    me = body.data; mw = body.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    sl = [p for p in pts if abs(p.z - z) < 0.012 and p.x * sx > 0.005]
    return (sum(p.x for p in sl) / len(sl), sum(p.y for p in sl) / len(sl)) if sl else (0.09 * sx, 0.0)

def skirt(body, M):
    """Falda plisada que cae con peso: pliegues anchos tipo cuchillo (panel liso + pliegue hacia dentro),
    silueta de campana (se abre rápido sobre la cadera y luego cae casi recta, no en cono), el bajo se
    abre un poco donde la rodilla derecha empuja, banda azul ancha y línea fina abajo, segunda capa debajo
    que asoma con su borde azul, pretina y marcas azules delante."""
    P = []; cy = 0.0; zw = 1.0; N = 22; CP = 4
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg)
    def body_r(th, z):
        d = Vector((math.sin(th), -math.cos(th), 0)); st = Vector((0, cy, z)) + d * 0.4
        ok, loc, nor, _ = be.ray_cast(st, -d)
        if not ok: return None
        v = Vector((loc.x, loc.y - cy))
        return v.length if v.dot(d.xy) > 0 else None
    cols = N * CP; ths = [2 * math.pi * j / cols for j in range(cols)]
    zs = [zw - 0.005 * k for k in range(50)]
    base = []
    for th in ths:                         # radio de la cadera hacia abajo (nunca se estrecha)
        m = 0.0; col = []
        for z in zs:
            r = body_r(th, z)
            if r: m = max(m, r)
            col.append(m)
        base.append(col)
    for _ in range(4):                     # sin escalones entre columnas
        base = [[(base[j - 1][k] + 2 * base[j][k] + base[(j + 1) % cols][k]) / 4 for k in range(len(zs))] for j in range(cols)]
    def rb(j, z):
        k = min(len(zs) - 1, max(0, int((zw - z) / 0.005))); return base[j % cols][k]
    PROF = (1.0, 0.42, -0.25, -0.9)        # panel que baja de la arista hacia dentro y vuelve de golpe (pliegue)
    FL = 0.088; AMP = 0.016; ZH = 0.795
    def ang(th): return ((th + math.pi) % (2 * math.pi)) - math.pi
    def knee(th): return math.exp(-((ang(th) + 0.42) / 0.55) ** 2)      # delante a su derecha (rodilla adelantada)
    def amp_at(amp, s_): return amp * (0.12 + 0.88 * _sstep(0.12, 1.0, s_))      # pliegues cosidos arriba, abiertos abajo
    def R(j, z, zh, flare, amp, under=False):
        s_ = min(1.0, max(0.0, (zw - z) / (zw - zh)))
        # pegada a la cadera bajo la blusa, se abre desde ahí y abajo cae casi recta (peso de la tela)
        th = ths[j]; r0 = rb(j, z) + 0.006 + flare * _sstep(0.26, 1.05, s_) + 0.011 * s_ * knee(th)
        if under:          # la capa de abajo siempre por dentro de los pliegues de la de arriba
            so = min(1.0, max(0.0, (zw - z) / (zw - hem_z(th, ZH))))
            r0 = min(r0, rb(j, z) + 0.006 + FL * _sstep(0.26, 1.05, so) + 0.011 * so * knee(th) - amp_at(AMP, so) * 0.95 - 0.0028)
        return r0 + amp_at(amp, s_) * PROF[j % CP]
    def hem_z(th, zhem):
        a = ang(th)
        return zhem + 0.007 * (1 - math.cos(a)) / 2 + 0.006 * knee(th)      # detrás cubre más; la rodilla la levanta
    def layer(name, zhem, flare, amp, mat, under=False, ztop=zw, rows=18, hems=((0.0, 0.0095), (0.021, 0.0032)), woven=False):
        # woven: las franjas azules son parte de la propia tela (filas a su altura exacta), así nunca se hunden en los pliegues
        cuts = sorted({u for up, h_ in hems for u in (up, up + h_)}, reverse=True) if woven else []
        if woven: rows += len(cuts) - 1
        shift = 0.0
        bm = bmesh.new(); grid = []
        for i in range(rows + 1):
            s_ = i / rows; row = []
            for j in range(cols):
                th = ths[j] + shift; zh = hem_z(th, zhem)
                n_ = rows - len(cuts) + 1
                z = ztop - (ztop - zh) * s_ if not woven else zh + cuts[i - n_] if i >= n_ else ztop - (ztop - zh - cuts[0]) * i / n_
                R_ = R(j, z, zh, flare, amp, under)
                row.append(Vector((math.sin(th) * R_, cy - math.cos(th) * R_, z)))
            grid.append(row)
        V = [[bm.verts.new(p) for p in row] for row in grid]
        for i in range(rows):
            for j in range(cols):
                f = bm.faces.new((V[i][j], V[i][(j + 1) % cols], V[i + 1][(j + 1) % cols], V[i + 1][j]))
                if woven and i >= rows - len(cuts) + 1 and any(abs(cuts[i - rows + len(cuts) - 1] - up - h_) < 1e-6 for up, h_ in hems): f.material_index = 1
        bm.normal_update()
        if sum((f.normal.xy.dot(f.calc_center_median().xy) for f in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        # aristas de los pliegues marcadas (solo las verticales de cada pliegue); los paneles quedan lisos
        sharp = [bm.edges.get((V[i][j], V[i + 1][j])) for i in range(rows) for j in range(cols) if j % CP in (0, CP - 1)]
        sharp = [e for e in sharp if e is not None]
        bmesh.ops.split_edges(bm, edges=sharp)
        mi = [f.material_index for f in bm.faces]
        o = mesh_obj(name, bm); setmat(o, mat); smooth(o, 0); P.append(o)
        if woven:
            o.data.materials.append(M['trim'])
            for f, m_ in zip(o.data.polygons, mi): f.material_index = m_
        o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0016
        # bandas azules (siguen los pliegues)
        for k, (up, hgt) in enumerate(() if woven else hems):
            lo_r = []; hi_r = []
            for j in range(cols):
                th = ths[j] + shift; zh = hem_z(th, zhem)
                for z_, lst in ((zh + up, lo_r), (zh + up + hgt, hi_r)):
                    R_ = R(j, z_, zh, flare, amp, under) + 0.0019
                    lst.append(Vector((math.sin(th) * R_, cy - math.cos(th) * R_, z_)))
            P.append(band_mesh(name + 'band%d' % k, lo_r, hi_r, M['trim']))
        return o
    layer('fia_skirt_under', 0.776, FL, 0.005, M['cloth2'], under=True, ztop=0.9, rows=10, hems=((0.0, 0.0045),))
    layer('fia_skirt', ZH, FL, AMP, M['skirt'], rows=9, woven=True)
    # marcas azules delante: tres barras a un lado, cuatro rayitas al otro (sobre la arista del pliegue más cercano)
    def mark(th, up, w, h):               # rectángulo apoyado en el panel del pliegue, a la altura up sobre el borde
        j = int(round(th / (2 * math.pi) * cols / CP)) * CP % cols; th0, th1 = ths[j], ths[j] + 2 * math.pi / cols; zb = hem_z(ths[j], ZH) + up
        def at(a, z):
            f = R(j, z, hem_z(ths[j], ZH), FL, AMP) * (1 - a) + R((j + 1) % cols, z, hem_z(ths[j], ZH), FL, AMP) * a; t = th0 + (th1 - th0) * a
            return Vector((math.sin(t) * f, cy - math.cos(t) * f, z))
        half = min(0.42, w / 2 / max(1e-6, (at(1, zb) - at(0, zb)).length)); q = [at(0.5 - half, zb), at(0.5 + half, zb), at(0.5 + half, zb + h), at(0.5 - half, zb + h)]
        n = (q[1] - q[0]).cross(q[3] - q[0]).normalized(); n = n if n.x * q[0].x + n.y * (q[0].y - cy) > 0 else -n
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p + n * 0.0022) for p in q]); bm.normal_update()
        if f.normal.dot(n) < 0: f.normal_flip()
        o = mesh_obj('fia_skmark', bm); setmat(o, M['trim']); P.append(o)
    for k in range(3): mark(math.radians(-42 + k * 5.0), 0.031, 0.0062, 0.015)
    for k in range(4): mark(math.radians(26 + k * 5.2), 0.031, 0.0085, 0.0042)
    for o in P: bone_parent(o, 'J_Bip_C_Hips')
    return P

def outer_r(objs, th, z, cy=0.0, far=0.45):
    """Radio de la superficie más exterior de varios objetos en un ángulo y altura (rayo de fuera hacia dentro)."""
    d = Vector((math.sin(th), -math.cos(th), 0.0)); st = Vector((0, cy, z)) + d * far; best = 0.0
    for oe, mw, inv in objs:
        ok, loc, nor, _ = oe.ray_cast(inv @ st, inv.to_3x3() @ (-d), distance=far)
        if ok:
            w = mw @ loc; best = max(best, math.hypot(w.x, w.y - cy))
    return best

def front_hit(objs, x, z):
    """El punto más delantero de varios objetos visto de frente."""
    best = (None, None)
    for o in objs:
        p, n = ray_front(o, x, z)
        if p is not None and (best[0] is None or p.y < best[0].y): best = (p, n)
    return best

def vest(top, body, sk, M):
    """Faldón de la blusa entallada: baja desde la cintura sobre la falda y acaba en punta delante
    (como un chaleco a la medida), con ribete azul abajo, costuras azules delante que bajan por el
    lado del pecho hasta el borde, y tres botones."""
    P = []; dg = bpy.context.evaluated_depsgraph_get()
    ev = lambda objs: [(o.evaluated_get(dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in objs]
    T = ev([top]); SK = ev(sk)
    n = 96; rows = 16; z_top = 1.065
    ths = [2 * math.pi * k / n for k in range(n)]
    def ang(th): return ((th + math.pi) % (2 * math.pi)) - math.pi
    def hem(th):
        a = ang(th); return 0.914 - 0.03 * math.exp(-(a / 0.3) ** 2) + 0.004 * (1 - math.cos(a)) / 2
    Z = [[z_top - (z_top - hem(th)) * i / rows for th in ths] for i in range(rows + 1)]
    Rin = []
    for i in range(rows + 1):
        row = []
        for k, th in enumerate(ths):
            z = Z[i][k]; r = 0.0
            if z >= 0.983: r = max(r, outer_r(T, th, z))
            if z <= 1.004: r = max(r, outer_r(SK, th, z))
            row.append(r if r > 0 else (row[-1] if row else 0.12))
        if Z[i][0] <= 1.004: row = [max(row[(k + d) % n] for d in range(-3, 4)) for k in range(n)]   # por encima de los pliegues
        for _ in range(4): row = [(row[k - 1] + 2 * row[k] + row[(k + 1) % n]) / 4 for k in range(n)]
        Rin.append(row)
    bm = bmesh.new(); V = []
    for i in range(rows + 1):
        rv = []
        for k, th in enumerate(ths):
            z = Z[i][k]; t = max(0.0, (1.0 - z) / (1.0 - hem(th)))
            R_ = Rin[i][k] + 0.0006 + 0.0034 * _sstep(0.0, 4.0, i) + 0.005 * t ** 1.6      # nace pegada a la blusa; se abre apenas abajo
            rv.append(bm.verts.new(Vector((math.sin(th) * R_, -math.cos(th) * R_, z))))
        V.append(rv)
    for i in range(rows):
        for k in range(n): bm.faces.new((V[i][k], V[i][(k + 1) % n], V[i + 1][(k + 1) % n], V[i + 1][k]))
    bm.normal_update()
    if sum((f.normal.xy.dot(f.calc_center_median().xy) for f in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    hem_pts = [v.co.copy() for v in V[-1]]
    vs = mesh_obj('fia_vest', bm); setmat(vs, M['cloth']); vs.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0018; smooth(vs, 1)
    clamp = lambda p: Vector((p.x * 0.8, p.y * 0.8, max(p.z, 1.02)))            # pesos de la cintura (no de las piernas)
    P.append(bind(vs, body, clamp, k=6)); upd()
    # costuras azules delante (del lado del pecho hasta el borde)
    for s in (-1, 1):
        pts = []; z = 1.215
        while True:
            x = s * lerp_tab(z, [(0.9, 0.076), (1.0, 0.066), (1.08, 0.067), (1.15, 0.084), (1.215, 0.104)])
            th = math.atan2(x, 0.12)
            if z < hem(th) + 0.003: break
            p, nn = front_hit([top, vs], x, z)
            if p is not None: pts.append(p + nn * 0.0012)
            z -= 0.005
        if len(pts) > 4:
            for _ in range(3): pts = [pts[0]] + [(pts[i - 1] + 2 * pts[i] + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
            P.append(bind(tube_line('fia_seam', pts, 0.0015, M['trim'], closed=False), top, k=3))
    # botones bajo la corbata
    for z in (1.028, 0.982, 0.936):
        p, nn = front_hit([top, vs], 0.0, z)
        if p is None: continue
        b = F.cyl('fia_button', p + nn * 0.001, 0.0044, 0.0044, 0.0024, M['dark'], seg=16, rot=(math.pi / 2, 0, 0), sub=0)
        P.append(bind(b, body, clamp, k=6))
    return P

def cut_above(o, z):
    """Corta la malla en un plano horizontal y quita lo de arriba (borde recto y limpio)."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
    bm.to_mesh(me); bm.free(); me.update()

def cut_plane(o, co, no, keep=None):
    """Corta la malla con un plano y quita lo que queda hacia donde apunta no. keep: qué caras participan en el corte."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); fs = [f for f in bm.faces if keep is None or keep(f.calc_center_median())]
    geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_outer=True); bm.to_mesh(me); bm.free(); me.update()

def stockings(body, M, ztop=0.655):
    """Medias negras hasta el muslo: banda azul arriba, línea azul fina y logo Fi en la pierna derecha."""
    P = []
    st = region_copy(body, 'fia_stock', lambda p: 0.03 < p.z < ztop + 0.04, lambda co: 0.0022, M['stock'], grow=True, weld=True)
    cut_above(st, ztop)
    # banda ancha arriba y línea fina: son parte de la misma media (se doblan igual, nunca se separan)
    me = st.data; me.materials.append(M['trim']); bm = bmesh.new(); bm.from_mesh(me)
    for zc in (ztop - 0.017, ztop - 0.025, ztop - 0.0295):
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, zc), plane_no=(0, 0, 1))
    for f in bm.faces:
        zc = f.calc_center_median().z
        if zc > ztop - 0.017 or ztop - 0.0295 < zc < ztop - 0.025: f.material_index = 1
    bm.normal_update()
    for v in bm.verts:              # la banda sobresale un poquito (relieve)
        if v.co.z > ztop - 0.0172: v.co += v.normal * 0.0009
    bm.to_mesh(me); bm.free(); me.update()
    smooth(st, 1); P.append(st)
    # la piel bajo la media se mete un poco hacia dentro: así nunca asoma por la tela
    for v in body.data.vertices:
        z = (body.matrix_world @ v.co).z
        if 0.04 < z < ztop - 0.004: v.co -= v.normal * 0.003
    body.data.update(); upd()
    for sx in (-1, 1):
        cx, cy_ = leg_center(body, sx, ztop - 0.02)
        if sx < 0:              # logo en la pierna derecha, por fuera y un poco de frente
            th = math.radians(-35); z = ztop - 0.06
            cx, cy_ = leg_center(body, sx, z)
            pt = ring_probe(st, cx, cy_, z, 72, 0.0018)[int(round((th % (2 * math.pi)) / (2 * math.pi) * 72)) % 72]
            t = F.text('fia_stockfi', 'Fi', pt, 0.032, M['white'], rot=(math.pi / 2, 0, th))
            t = F.to_mesh(t); P.append(bind(t, body, k=4))
    return P

def hull2d(pts):
    pts = sorted(set((round(p[0], 5), round(p[1], 5)) for p in pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]

def prism(name, poly, z0, z1, mat, bev=0.003):
    bm = bmesh.new(); A = [bm.verts.new((x, y, z0)) for x, y in poly]; B = [bm.verts.new((x, y, z1)) for x, y in poly]; n = len(A)
    bm.faces.new(A[::-1]); bm.faces.new(B)
    for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm); setmat(o, mat)
    if bev:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bev; b.segments = 3; b.limit_method = 'ANGLE'
    smooth(o, 0); return o

def boots(body, M, ztop=0.235):
    """Botines negros gruesos: suela alta azul brillante, collar acolchado, correa con placa Fi."""
    P = []
    up = region_copy(body, 'fia_boot', lambda p: p.z < ztop + 0.04, lambda co: 0.0105 + 0.009 * max(0.0, (0.09 - co.z) / 0.09),
                     M['boot'], grow=True, weld=True)
    cut_above(up, ztop); smooth(up, 1); P.append(up); upd()
    me = body.data; mw = body.matrix_world
    for sx in (-1, 1):
        foot = [mw @ v.co for v in me.vertices if (mw @ v.co).z < 0.075 and (mw @ v.co).x * sx > 0.0]
        hull = hull2d([(p.x, p.y) for p in foot])
        c = Vector((sum(p[0] for p in hull) / len(hull), sum(p[1] for p in hull) / len(hull)))
        def grow(poly, g): return [tuple(c + (Vector(q) - c).normalized() * ((Vector(q) - c).length + g)) for q in poly]
        fb = 'J_Bip_%s_Foot' % ('L' if sx > 0 else 'R')       # piezas rígidas: siguen al pie sin deformarse
        P.append(bone_parent(prism('fia_solebase', grow(hull, 0.0135), 0.0, 0.044, M['dark'], bev=0.003), fb))
        P.append(bone_parent(prism('fia_sole', grow(hull, 0.0172), 0.016, 0.029, M['sole'], bev=0.0015), fb))
        cx, cy_ = leg_center(body, sx, ztop - 0.01)
        top = ring_probe(up, cx, cy_, ztop - 0.005, 32, 0.003)
        P.append(bind(tube_line('fia_bootcollar', smooth_pts(top, 2), 0.0085, M['boot']), body, k=4))
        P.append(bind(tube_line('fia_boottrim', smooth_pts(ring_probe(up, cx, cy_, ztop - 0.022, 32, 0.0012), 2), 0.0016, M['trim']), body, k=4))
        cx, cy_ = leg_center(body, sx, 0.13)
        P.append(bind(band_mesh('fia_bootstrap', ring_probe(up, cx, cy_, 0.118, 32, 0.0018), ring_probe(up, cx, cy_, 0.138, 32, 0.0018), M['dark']), body, k=4))
        # placa Fi delante y un poco por fuera, arriba del tobillo (se ve de frente, como en la referencia)
        zp = 0.168; cx3, cy3 = leg_center(body, sx, zp)
        th = math.radians(32 * sx); d = Vector((math.sin(th), -math.cos(th), 0))
        pt = ring_probe(up, cx3, cy3, zp, 72, 0.0045)[int(round((th % (2 * math.pi)) / (2 * math.pi) * 72)) % 72]
        sb = 'J_Bip_%s_LowerLeg' % ('L' if sx > 0 else 'R')
        P.append(bone_parent(F.box('fia_bootplate', pt, (0.04, 0.004, 0.032), M['dark'], bev=0, rot=(0, 0, th)), sb))
        P.append(bone_parent(F.box('fia_bootplaterim', pt - d * 0.0008, (0.044, 0.003, 0.036), M['trim'], bev=0, rot=(0, 0, th)), sb))
        t = F.text('fia_bootfi', 'Fi', pt + d * 0.0026, 0.027, M['white'], rot=(math.pi / 2, 0, th))
        P.append(bone_parent(F.to_mesh(t), sb))
        # cordones cruzados delante (se doblan con el botín)
        for k in range(5):
            z = 0.072 + 0.024 * k; cx2, cy2 = leg_center(body, sx, z)
            fr = ring_probe(up, cx2, cy2, z, 32, 0.0016)[0]
            for a in (24, -24):
                lc = F.box('fia_lace', fr, (0.019, 0.0025, 0.0036), M['lace'], bev=0, rot=(0, math.radians(a), 0))
                lc.data.transform(lc.matrix_basis); lc.matrix_basis = Matrix.Identity(4)     # posición real antes de copiar pesos
                P.append(bind(lc, body, k=4))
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

def collar(body, top, M):
    """Cuello de camisa: banda alrededor del cuello y dos solapas en punta que se doblan
    sobre la camiseta (apoyadas en su superficie), con borde azul, abiertas en V delante."""
    P = []; cy, r = neck_ring(body, 1.315); r += 0.004
    dg = bpy.context.evaluated_depsgraph_get(); te = top.evaluated_get(dg)
    def surf(d, z):
        st = Vector((0, cy, z)) + d * 0.3
        ok, loc, nor, _ = te.ray_cast(st, -d)
        return loc if ok else Vector((0, cy, z)) + d * (r + 0.02)
    # banda
    bm = bmesh.new(); rows = []
    for a in [math.radians(a) for a in range(-164, 165, 6)]:
        d = Vector((math.sin(a), -math.cos(a), 0))
        rows.append([bm.verts.new(Vector((0, cy, 1.300)) + d * (r + 0.003)), bm.verts.new(Vector((0, cy, 1.331)) + d * (r - 0.0005))])
    for A, B in zip(rows, rows[1:]): bm.faces.new((A[0], B[0], B[1], A[1]))
    band = mesh_obj('fia_collarband', bm); setmat(band, M['cloth2'])
    band.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0025; smooth(band, 1); P.append(bind(band, body))
    # solapas
    for sx in (-1, 1):
        bm = bmesh.new(); cols = []; edge = []
        steps = 22
        for i in range(steps + 1):
            t = i / steps
            a = math.radians(17 + 163 * t) * sx
            d = Vector((math.sin(a), -math.cos(a), 0))
            fold = Vector((0, cy, 1.333)) + d * (r + 0.0025)
            depth = 0.024 + 0.03 * (1 - t) ** 2.2
            low = surf(d, 1.333 - depth) + d * 0.0035
            if i == 0:          # la punta: baja hacia la corbata
                p_, n_ = ray_front(top, 0.03 * sx, 1.268)
                low = (p_ + Vector((0, -0.0035, 0))) if p_ is not None else low
            mid = (fold + low) / 2 + d * 0.0045 + Vector((0, 0, 0.002))
            cols.append([bm.verts.new(fold), bm.verts.new(mid), bm.verts.new(low)]); edge.append(low.copy())
        for A, B in zip(cols, cols[1:]):
            bm.faces.new((A[0], A[1], B[1], B[0])); bm.faces.new((A[1], A[2], B[2], B[1]))
        fl = mesh_obj('fia_collar', bm); setmat(fl, M['cloth2'])
        fl.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0022; smooth(fl, 1); P.append(bind(fl, body))
        f0 = Vector((0, cy, 1.333)) + Vector((math.sin(math.radians(17) * sx), -math.cos(math.radians(17)), 0)) * (r + 0.0025)
        trim = [f0.lerp(edge[0], k / 6) for k in range(6)] + edge
        P.append(bind(tube_line('fia_collartrim', smooth_pts(trim, 1), 0.0015, M['trim'], closed=False), body))
    return P

FIOS_SIZE = 0.02            # tamaño del texto Fi.OS del pecho
FIOS_Z = 1.18               # altura del Fi.OS (sobre el pecho izquierdo de ella)
MARKS_Z = 1.179             # altura de las tres marcas (pecho derecho de ella)
TIE_FI_Z = 1.112            # altura del logo Fi de la corbata
FIOS_SPACE = None           # separación entre letras de Fi.OS (None = la de la fuente)

def tie(top, body, M):
    """Corbata: nudo de verdad (trapecio redondeado) y hoja lisa que cuelga por delante del pecho."""
    P = []
    zs = [1.281 - i * 0.004 for i in range(56)]
    fr = []
    for z in zs:
        sf = []
        for x in (-0.022, -0.011, 0.0, 0.011, 0.022):
            p, n = ray_front(top, x, z)
            if p is not None: sf.append(-p.y)
        fr.append((max(sf) if sf else (fr[-1] if fr else 0.1)) + 0.0045)
    for i in range(1, len(fr)): fr[i] = max(fr[i], fr[i - 1] - 0.0015)      # cuelga: no se mete bajo el pecho
    for _ in range(6): fr = [fr[0]] + [(fr[i - 1] + 2 * fr[i] + fr[i + 1]) / 4 for i in range(1, len(fr) - 1)] + [fr[-1]]
    # hoja
    bm = bmesh.new(); rows = []; nc = 7; n = len(zs)
    for i, z in enumerate(zs):
        t = i / (n - 1)
        w = 0.018 + 0.02 * _sstep(0.0, 0.6, t)
        k = 1.0 if t < 0.88 else max(0.0, (1 - t) / 0.12)
        row = []
        for j in range(nc):
            u = -1 + 2 * j / (nc - 1)
            row.append(bm.verts.new(Vector((u * w * k / 2, -fr[i] - 0.0016 * (1 - u * u), z - (0.004 * (1 - abs(u)) if t >= 0.9 else 0.0)))))
        rows.append(row)
    for A, B in zip(rows, rows[1:]):
        for j in range(nc - 1): bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    o = mesh_obj('fia_tie', bm); setmat(o, M['tie']); o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.002; smooth(o, 1)
    P.append(bind(o, top, k=10))
    # nudo
    cy, r = neck_ring(body, 1.315)
    yb = min(cy - (r + 0.008), -fr[0] + 0.006)          # delante de la banda del cuello
    bm = bmesh.new(); V = {}
    for zi, (z, hw) in enumerate(((1.306, 0.0155), (1.276, 0.009))):
        for yi, yy in enumerate((yb, yb - 0.012)):
            for xi, xx in enumerate((-hw, hw)):
                V[(zi, yi, xi)] = bm.verts.new(Vector((xx * (0.85 if yi == 1 else 1.0), yy, z)))
    for f in (((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
              ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
              ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))):
        bm.faces.new([V[k] for k in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    kno = mesh_obj('fia_knot', bm); setmat(kno, M['tie'])
    bv = kno.modifiers.new('bev', 'BEVEL'); bv.width = 0.003; bv.segments = 3; smooth(kno, 1); P.append(bind(kno, top, k=10))
    # logo Fi en la corbata, Fi.OS en el pecho y tres marcas
    def label(txt, x, z, size, mat, dy=-0.0075, surf=top, rotz=0.0):
        p, n = ray_front(surf, x, z)
        if p is None: return None
        t = F.text('fia_lbl', txt, p + Vector((0, dy, 0)), size, mat, rot=(math.pi / 2 - 0.25 * (n.z if n else 0), 0, rotz),
                   space=FIOS_SPACE if txt == 'Fi.OS' else None)
        t = F.to_mesh(t) if hasattr(F, 'to_mesh') else t
        return bind(t, top, k=10)
    for it in (label('Fi', 0.0, TIE_FI_Z, 0.024, M['white'], surf=o, dy=-0.004),
               label('Fi.OS', 0.06, FIOS_Z, FIOS_SIZE, M['white'], dy=-0.012)):
        if it: P.append(it)
    for k in range(3):
        p, n = ray_front(top, -0.077 + k * 0.0068, MARKS_Z)
        if p is None: continue
        b = F.box('fia_mark', p + Vector((0, -0.0025, 0)), (0.0042, 0.001, 0.0064), M['trim'], bev=0)
        P.append(bind(b, top))
    return P

SLEEVE_XE = (0.55, 0.46)    # largo de cada manga (derecha, izquierda) en x
SLEEVE_FL = 0.035           # cuánto se abre la campana al final
SLEEVE_PROFILE = None       # holgura de la manga según x (None = campana corta; fia_rt.py pone una que se abre desde el codo)
SLEEVE_MESH = (28, 22)      # segmentos alrededor y a lo largo

def sleeve(body, sx, M):
    """Manga suelta acampanada desde la mitad del brazo hasta pasar la muñeca."""
    me = body.data; skin = [i for i, m in enumerate(me.materials) if m and m.name.startswith('fia_skin')]
    vs = set()
    for p in me.polygons:
        if p.material_index in skin: vs.update(p.vertices)
    pts = [body.matrix_world @ me.vertices[i].co for i in vs]
    arm_pts = [p for p in pts if p.x * sx > 0.17 and abs(p.z - 1.274) < 0.07 and abs(p.y - 0.025) < 0.07]
    # la del brazo levantado (izquierdo) queda más corta: cae hacia el codo y se ve el antebrazo
    x0, xe, xw = 0.175, SLEEVE_XE[0 if sx < 0 else 1], 0.53
    rings, (nseg, nr) = [], SLEEVE_MESH
    bm = bmesh.new(); arm = []
    for i in range(nr):
        t = i / (nr - 1); x = x0 + (xe - x0) * t
        sl = [p for p in arm_pts if abs(p.x * sx - min(x, xw)) < 0.012]
        if sl:
            cy_ = sum(p.y for p in sl) / len(sl); cz = sum(p.z for p in sl) / len(sl)
            ra = max(math.hypot(p.y - cy_, p.z - cz) for p in sl)
        else:
            cy_, cz, ra = 0.025, 1.274, 0.03
        arm.append((cy_, cz, ra))
    if SLEEVE_PROFILE:                  # el brazo de la base tiene pocos puntos: su radio se alisa (sin escalones en la tela)
        for _ in range(8): arm = [arm[0]] + [tuple((arm[i - 1][k] + 2 * arm[i][k] + arm[i + 1][k]) / 4 for k in range(3)) for i in range(1, nr - 1)] + [arm[-1]]
    for i in range(nr):
        t = i / (nr - 1); x = x0 + (xe - x0) * t; cy_, cz, ra = arm[i]
        fl = SLEEVE_PROFILE(x, xe) if SLEEVE_PROFILE else 0.006 + SLEEVE_FL * max(0.0, (t - 0.2) / 0.8) ** 1.8
        r = ra + fl
        ring = []
        for k in range(nseg):
            a = 2 * math.pi * k / nseg
            # la campana cae más por abajo
            drop = 0.0 if SLEEVE_PROFILE else (0.5 - 0.5 * math.sin(a)) * fl * 0.6
            ring.append(bm.verts.new(Vector((x * sx, cy_ + math.cos(a) * r, cz + math.sin(a) * r - drop))))
        rings.append(ring)
    ring_co = [[v.co.copy() for v in r_] for r_ in rings]
    for A, B in zip(rings, rings[1:]):
        for k in range(nseg): bm.faces.new((A[k], A[(k + 1) % nseg], B[(k + 1) % nseg], B[k]))
    o = mesh_obj('fia_sleeve', bm); setmat(o, M['cloth'])
    bmesh.ops if False else None
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.0025; smooth(o, 1)
    clamp = lambda p: Vector((sx * min(abs(p.x), 0.5), 0.025 + (p.y - 0.025) * 0.4, 1.274 + (p.z - 1.274) * 0.4))
    if SLEEVE_PROFILE:                  # todo el aro pesa igual y cambia poco a poco a lo largo: el codo se dobla sin dientes
        bind = lambda o_, body_, clamp_: bind_along(o_, body_, sx)
    else: bind = globals()['bind']
    P = [bind(o, body, clamp)]
    # ribete y banda arriba, puño azul abajo
    for idx, rr in ((0, 0.0016), (nr - 1, 0.002)):
        ring = ring_co[idx]
        P.append(bind(tube_line('fia_sleevetrim', ring, rr, M['trim']), body, clamp))
    # banda azul ancha arriba de la manga (como en la referencia)
    bm = bmesh.new(); cA = ring_co[0]; cB = ring_co[1]
    ctr = [sum(r_, Vector()) / len(r_) for r_ in (cA, cB)]
    ra = [bm.verts.new(ctr[0] + (p - ctr[0]) * 1.03) for p in cA]; rb = [bm.verts.new(ctr[1] + (p - ctr[1]) * 1.03) for p in cB]
    for k in range(nseg): bm.faces.new((ra[k], ra[(k + 1) % nseg], rb[(k + 1) % nseg], rb[k]))
    bnd = mesh_obj('fia_sleeveband', bm); setmat(bnd, M['tie']); smooth(bnd, 1); P.append(bind(bnd, body, clamp))
    # parche Fi en la manga (por fuera)
    xp = 0.232
    sl = [p for p in arm_pts if abs(p.x * sx - xp) < 0.012]
    ztop = max(p.z for p in sl) if sl else 1.3
    pt = Vector((xp * sx, 0.012, ztop + 0.009))
    if SLEEVE_PROFILE:
        dg = bpy.context.evaluated_depsgraph_get(); ok, loc, _, _ = o.evaluated_get(dg).ray_cast(Vector((xp * sx, 0.024, 1.5)), Vector((0, 0, -1)))
        if ok: pt = Vector((xp * sx, 0.024, loc.z + 0.0012))
    bone = 'J_Bip_%s_UpperArm' % ('L' if sx > 0 else 'R')
    patch = F.box('fia_patch', pt, (0.04, 0.034, 0.0015), M['dark'], bev=0)
    P.append(bone_parent(patch, bone))
    prim = F.box('fia_patchrim', pt + Vector((0, 0, -0.0004)), (0.0435, 0.0375, 0.0012), M['trim'], bev=0)
    P.append(bone_parent(prim, bone))
    t = F.text('fia_patchfi', 'Fi', pt + Vector((0, 0, 0.0012)), 0.033, M['white'], rot=(0, 0, 0 if sx > 0 else -math.pi / 2))
    t = F.to_mesh(t) if hasattr(F, 'to_mesh') else t
    P.append(bone_parent(t, bone))
    return P

# ------------------------------------------------------------------ audífonos
def hexp(name, loc, r, d, mat, axis_x=True):
    o = F.cyl(name, loc, r, r, d, mat, seg=6, rot=(0, math.pi / 2, 0) if axis_x else (0, 0, 0), sub=0)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = r * 0.12; b.segments = 3; b.limit_method = 'ANGLE'
    return o

def hex_block(name, c, n, r, d, M, up=Vector((0, 0, 1)), logo=True):
    """Bloque hexagonal negro con filo azul y logo Fi, con la cara mirando hacia n."""
    n = Vector(n).normalized(); upv = (Vector(up) - Vector(up).project(n)).normalized(); xv = upv.cross(n)
    Rm = Matrix((xv, upv, n)).transposed().to_4x4()
    P = []
    for nm_, rr, dd, off, mat in (('blk', r, d, 0.0, M['dark']), ('rim', r * 1.04, 0.003, d / 2, M['glow']), ('face', r * 0.86, 0.003, d / 2 + 0.0012, M['dark'])):
        o = F.cyl(name + nm_, (0, 0, 0), rr, rr, dd, mat, seg=6, sub=0)
        b = o.modifiers.new('bev', 'BEVEL'); b.width = rr * 0.1; b.segments = 3; b.limit_method = 'ANGLE'
        o.matrix_world = Matrix.Translation(c + n * off) @ Rm @ Matrix.Rotation(math.radians(30), 4, 'Z'); P.append(o)
    if logo:
        t = F.text(name + 'fi', 'Fi', (0, 0, 0), r * 0.95, M['white'], rot=(0, 0, 0))
        t.matrix_world = Matrix.Translation(c + n * (d / 2 + 0.0035)) @ Rm; P.append(t)
    return P

def rounded_rect(w, h, r, seg=3):
    """Contorno de rectángulo con esquinas redondeadas (centrado en el origen)."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def ring_plate(name, outer, inner, z, mat):
    bm = bmesh.new(); A = [bm.verts.new((x, y, z)) for x, y in outer]; B = [bm.verts.new((x, y, z)) for x, y in inner]; n = len(A)
    for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    o = mesh_obj(name, bm); setmat(o, mat); return o

def frame_m(n, up):
    n = Vector(n).normalized(); up = Vector(up); upv = (up - up.project(n)).normalized(); xv = upv.cross(n)
    return Matrix((xv, upv, n)).transposed().to_4x4()

def hp_unit(name, c, n, up, w, h, d, M, txt='Fi', tsize=None, trot=0.0):
    """Pieza del audífono: bloque negro de esquinas redondeadas, filo azul brillante alrededor
    de la cara, línea azul por dentro y logo Fi."""
    Rm = Matrix.Translation(c) @ frame_m(n, up); r = min(w, h) * 0.26; P = []
    body = prism(name, rounded_rect(w, h, r), -d / 2, d / 2, M['dark'], bev=0.0022)
    for pl in body.data.polygons: pl.use_smooth = False
    rim = prism(name + 'rim', rounded_rect(w + 0.0045, h + 0.0045, r + 0.002), d / 2 - 0.0045, d / 2 - 0.0012, M['glow'], bev=0)
    inner = ring_plate(name + 'line', rounded_rect(w - 0.007, h - 0.007, r * 0.8), rounded_rect(w - 0.0105, h - 0.0105, r * 0.7), d / 2 + 0.0006, M['glow'])
    for o in (body, rim, inner): o.matrix_world = Rm; P.append(o)
    if txt:
        t = F.text(name + 'fi', txt, (0, 0, 0), tsize or min(w, h) * 0.6, M['white'], rot=(0, 0, 0))
        t.matrix_world = Rm @ Matrix.Translation((0, 0, d / 2 + 0.0012)) @ Matrix.Rotation(trot, 4, 'Z'); P.append(t)
    return P

def headphones(M):
    """Audífonos como en la referencia: copa redonda en la oreja (medio tapada por el pelo),
    módulo vertical al lado de la cabeza y bloque arriba, todos negros con filo azul y Fi."""
    P = []
    for sx in (-1, 1):
        # copa redonda
        cup_c = Vector((0.163 * sx, 0.012, 1.43)); n_cup = Vector((sx, -0.12, 0.0)).normalized()
        Rm = Matrix.Translation(cup_c) @ frame_m(n_cup, Vector((0, 0, 1)))
        cup = F.cyl('hp_cup', (0, 0, 0), 0.036, 0.034, 0.024, M['dark'], seg=40, sub=0); cup.matrix_world = Rm; P.append(cup)
        cap = F.cyl('hp_cap', (0, 0, 0), 0.025, 0.025, 0.004, M['cloth2'], seg=40, sub=0)
        cap.matrix_world = Rm @ Matrix.Translation((0, 0, 0.0125)); P.append(cap)
        circ = [Vector((math.cos(2 * math.pi * k / 40) * 0.0335, math.sin(2 * math.pi * k / 40) * 0.0335, 0.0122)) for k in range(40)]
        P.append(tube_line('hp_cupring', [Rm @ q for q in circ], 0.0016, M['glow']))
        # módulo vertical (Fi de lado)
        P += hp_unit('hp_side', Vector((0.161 * sx, 0.018, 1.493)), (sx, -0.25, 0.1), (-0.2 * sx, 0.05, 1.0),
                     0.032, 0.074, 0.018, M, tsize=0.022, trot=math.pi / 2 * -sx)
        # bloque de arriba (Fi de frente)
        P += hp_unit('hp_top', Vector((0.124 * sx, 0.0, 1.575)), (0.55 * sx, -0.72, 0.36), (-0.3 * sx, 0.15, 1.0),
                     0.054, 0.046, 0.026, M, tsize=0.03)
    q = [Vector(p) for p in ((-0.158, -0.014, 1.417), (-0.142, -0.05, 1.39), (-0.096, -0.084, 1.374), (-0.05, -0.092, 1.37))]
    P.append(tube_line('hp_mic', F2_smooth(q), 0.0026, M['dark'], closed=False))
    P.append(F.sphere('hp_mictip', (-0.046, -0.089, 1.37), (0.01, 0.006, 0.0065), M['dark'], sub=2))
    for dx in (-0.05, -0.043):
        P.append(F.sphere('hp_led', (dx, -0.0955, 1.3705), (0.0022, 0.001, 0.0022), M['led'], sub=0))
    for o in P: bone_parent(o, 'J_Bip_C_Head')
    return P

def ribbon(name, pts, widths, mat, thick=0.0015):
    """Cinta curva que se afina (para mechones sueltos)."""
    bm = bmesh.new(); rows = []
    for i, (p, w) in enumerate(zip(pts, widths)):
        a = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        side = a.cross(Vector((0, -1, 0))).normalized()
        rows.append((bm.verts.new(p - side * w / 2), bm.verts.new(p + side * w / 2)))
    for A, B in zip(rows, rows[1:]): bm.faces.new((A[0], B[0], B[1], A[1]))
    o = mesh_obj(name, bm); setmat(o, mat); o.modifiers.new('sol', 'SOLIDIFY').thickness = thick; smooth(o, 1); return o

def _sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def lock_mesh(name, pts, S, N, widths, M, bulge=0.2, cols=7, thick=0.0024):
    """Un mechón grueso: tira curva (más gruesa en el centro que en los bordes), afilada en la punta.
    pts: línea central (raíz -> punta); S: dirección del ancho; N: hacia fuera; widths: ancho en cada punto."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); n = len(pts); grid = []
    for i in range(n):
        t = i / (n - 1); row = []
        for j in range(cols):
            u = -1 + 2 * j / (cols - 1); w = widths[i]
            p = pts[i] + S[i] * (u * w / 2) + N[i] * (bulge * w * (1 - u * u) - 0.06 * w * u * u)
            row.append((bm.verts.new(p), (0.06 + 0.36 * j / (cols - 1), 0.86 - 0.72 * t)))
        grid.append(row)
    for i in range(n - 1):
        for j in range(cols - 1):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            f = bm.faces.new([v for v, _ in q])
            for lp, (_, uv) in zip(f.loops, q): lp[uvl].uv = uv
    bm.normal_update()
    c = sum((f.calc_center_median() for f in bm.faces), Vector()) / len(bm.faces)
    nn = sum((f.normal for f in bm.faces), Vector())
    if nn.dot(sum(N, Vector())) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm); setmat(o, M['hair_tex'])
    sd = o.modifiers.new('sol', 'SOLIDIFY'); sd.thickness = thick
    smooth(o, 1); return o

def resample(pts, n):
    """Reparte n puntos a la misma distancia a lo largo de una línea."""
    d = [0.0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + (b - a).length)
    out = []; k = 0
    for i in range(n):
        s = d[-1] * i / (n - 1)
        while k < len(d) - 2 and d[k + 1] < s: k += 1
        f = (s - d[k]) / max(1e-9, d[k + 1] - d[k]); out.append(pts[k].lerp(pts[k + 1], min(1.0, f)))
    return out

def frames(pts, side_fn, out_fn):
    """Direcciones de ancho (S) y hacia fuera (N) en cada punto, perpendiculares a la línea."""
    S, N = [], []
    for i, p in enumerate(pts):
        T = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        o = out_fn(i, p); o = (o - T * o.dot(T)).normalized()
        sd = T.cross(o).normalized()
        if sd.dot(side_fn(i, p)) < 0: sd = -sd
        S.append(sd); N.append(o)
    return S, N

def leaf(t, root=0.3, peak=0.3, fall=0.5, tipw=0.0):
    """Perfil del ancho: fino en la raíz, ancho al medio, punta afilada."""
    r = root + (1 - root) * math.sin(min(1.0, t / peak) * math.pi / 2)
    f = 1.0 if t < fall else max(0.0, (1 - t) / (1 - fall)) ** 0.8
    return r * f + tipw

def head_probe(o):
    """Radio de la superficie de un objeto alrededor del eje de la cabeza (por ángulo y altura)."""
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); ax = Vector((0.0, 0.012))
    def rad(th, z):
        d = Vector((math.sin(th), -math.cos(th), 0.0)); st = Vector((ax.x, ax.y, z)) + d * 0.4
        ok, loc, nor, _ = oe.ray_cast(st, -d)
        if not ok: return None
        v = Vector((loc.x, loc.y)) - ax
        return v.length if v.dot(d.xy) > 0 else None
    return rad

HAIR_AX = Vector((0.0, 0.012))

def hair_locks(objs, M):
    """Capa de mechones gruesos sobre el bob: le da el volumen esponjoso y los mechones
    anchos de la referencia (el pelo de la base solo queda como relleno por debajo)."""
    hr = head_probe(objs['Hair']); fr = head_probe(objs['Face'])
    TH = [math.radians(a) for a in range(-180, 181, 6)]; ZS = [1.30 + 0.01 * k for k in range(34)]
    G = [[hr(th, z) for z in ZS] for th in TH]
    # envolvente suave: máximo de los vecinos y luego promedio (tapa los pelos sueltos)
    def gv(i, j):
        i %= len(TH) - 1
        return G[i][j] if 0 <= j < len(ZS) else None
    E = []
    for i in range(len(TH)):
        row = []
        for j in range(len(ZS)):
            nb = [gv(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            nb = [x for x in nb if x]
            row.append(max(nb) if nb and G[i][j] else None)
        E.append(row)
    def env(th, z):
        th = (th + math.pi) % (2 * math.pi) - math.pi
        fi = (th - TH[0]) / (TH[1] - TH[0]); i = int(fi); fi -= i; i = min(i, len(TH) - 2)
        fj = (z - ZS[0]) / 0.01; j = int(math.floor(fj)); fj -= j
        vals = []
        for a, wa in ((i, 1 - fi), (i + 1, fi)):
            for b, wb in ((j, 1 - fj), (j + 1, fj)):
                if 0 <= b < len(ZS) and E[a][b]: vals.append((E[a][b], wa * wb))
        if not vals: return None
        return sum(v * w for v, w in vals) / sum(w for _, w in vals)
    P = []
    rnd = random.Random(7)
    def back_lock(thd, W, z_tip, off, puff, flick, name='lock'):
        th = math.radians(thd); d = Vector((math.sin(th), -math.cos(th), 0.0))
        line = []; last = None; z = 1.612
        while z > z_tip:
            R = env(th, z)
            if R is None and last is None: z -= 0.004; continue
            if R is None: R = last - 0.0015          # bajo el pelo base: sigue cayendo y se mete un poco
            last = R
            bump = math.exp(-((z - 1.43) / 0.06) ** 2)
            top = 0.35 + 0.65 * (1 - _sstep(1.5, 1.6, z))     # cerca de la coronilla, más pegado (cabeza redonda)
            line.append(Vector((HAIR_AX.x, HAIR_AX.y, z)) + Vector((d.x, d.y, 0)) * (R + off * top + puff * bump))
            z -= 0.004
        if len(line) < 6: return
        pts = resample(line, 26); n = len(pts)
        for i in range(n):              # puntas: unas hacia fuera y otras hacia dentro
            t = i / (n - 1); k = max(0.0, (t - 0.72) / 0.28) ** 2
            pts[i] += Vector((d.x, d.y, 0)) * flick * k
        S, N = frames(pts, lambda i, p: Vector((math.cos(th), math.sin(th), 0)), lambda i, p: Vector((d.x, d.y, 0.25)))
        ws = [W * leaf(i / (n - 1)) for i in range(n)]
        P.append(lock_mesh(name, pts, S, N, ws, M, bulge=0.22))
    # capa interior: mechones juntos alrededor de la nuca y los lados
    for k, thd in enumerate(list(range(-174, -47, 11)) + list(range(48, 175, 11)) + [180]):
        side = abs(math.sin(math.radians(thd)))
        back_lock(thd + rnd.uniform(-2, 2), 0.05, 1.352 - 0.006 * side + rnd.uniform(-0.008, 0.008),
                  0.003, 0.006, rnd.choice((0.006, -0.004, 0.0)))
    # capa exterior: menos mechones, más anchos y un poco más fuera (volumen esponjoso)
    for k, thd in enumerate(list(range(-168, -50, 22)) + list(range(53, 170, 22))):
        back_lock(thd + rnd.uniform(-3, 3), 0.058, 1.362 + rnd.uniform(-0.01, 0.006), 0.009, 0.01, rnd.choice((0.008, -0.003)))
    # mechones de los lados de la cara (enmarcan las mejillas hasta la barbilla)
    for sx in (-1, 1):
        for th0, th1, W, zt, off in ((52, 38, 0.032, 1.356, 0.012), (62, 50, 0.037, 1.348, 0.016)):
            pts = []
            for i in range(40):
                t = i / 39; z = 1.565 + (zt - 1.565) * t
                th = math.radians(sx * (th0 + (th1 - th0) * t ** 1.2))
                face = max([fr(th, zz) or 0.0 for zz in (z, z + 0.02, z + 0.04, z + 0.06)])
                R = max(env(th, z) or 0.0, face + off) if z > 1.47 else face + off
                d = Vector((math.sin(th), -math.cos(th), 0.0))
                pts.append(Vector((HAIR_AX.x + d.x * R, HAIR_AX.y + d.y * R, z)))
            pts = resample(pts, 26); n = len(pts)
            def outf(i, p): v = Vector((p.x - HAIR_AX.x, p.y - HAIR_AX.y, 0.15)); return v
            S, N = frames(pts, lambda i, p: Vector((-(p.y - HAIR_AX.y), p.x - HAIR_AX.x, 0)) * sx, outf)
            ws = [W * leaf(i / (n - 1), root=0.35, fall=0.4) for i in range(n)]
            P.append(lock_mesh('lock_side', pts, S, N, ws, M, bulge=0.2))
    for o in P: bone_parent(o, 'J_Bip_C_Head')
    return P

def bang_locks(face, hair, M):
    """Mechones gruesos del flequillo: salen de debajo del pelo y bajan pegados a la frente,
    anchos y con punta afilada, como en la referencia."""
    dg = bpy.context.evaluated_depsgraph_get(); fe = face.evaluated_get(dg); he = hair.evaluated_get(dg)
    def fy(x, z):
        ok, loc, nor, _ = fe.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))
        if ok: return loc.y
        ok, loc, nor, _ = he.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))
        return loc.y + 0.016 if ok else -0.05          # sin frente: justo detrás de la superficie del pelo
    P = []
    #   x raíz, x punta, z punta, ancho, separación de la frente (anchos solapados, profundidades alternas)
    locks = [(-0.072, -0.086, 1.47, 0.046, 0.012), (-0.046, -0.056, 1.456, 0.05, 0.0165),
             (-0.020, -0.027, 1.448, 0.048, 0.013), (0.006, 0.008, 1.458, 0.046, 0.0175),
             (0.030, 0.040, 1.466, 0.044, 0.012), (0.054, 0.068, 1.474, 0.04, 0.015)]
    z_root = 1.572                                       # la raíz queda escondida bajo el pelo
    for k, (x0, x1, zt, w, gap) in enumerate(locks):
        pts = []
        for i in range(30):
            t = i / 29; z = z_root + (zt - z_root) * t
            x = x0 + (x1 - x0) * t ** 1.6
            pts.append(Vector((x, fy(x, z) - gap * min(1.0, 0.3 + 2.2 * t) * (1 - 0.2 * t), z)))
        pts = resample(pts, 22); n = len(pts)
        S, N = frames(pts, lambda i, p: Vector((1, 0, 0)), lambda i, p: Vector((p.x * 0.6, -1, 0)))
        ws = [w * leaf(i / (n - 1), root=0.8, peak=0.2, fall=0.35) for i in range(n)]
        P.append(lock_mesh('bang_lock', pts, S, N, ws, M, bulge=0.16))
    for o in P: bone_parent(o, 'J_Bip_C_Head')
    return P

def ahoge(M):
    P = []
    for q, w in ((((0.0, 0.0, 1.6), (0.004, -0.012, 1.632), (0.022, -0.014, 1.652), (0.042, -0.004, 1.648), (0.052, 0.006, 1.636)), 0.011),
                 (((0.006, 0.006, 1.6), (0.002, -0.004, 1.628), (-0.012, -0.006, 1.645), (-0.026, 0.002, 1.646)), 0.008)):
        pts = F2_smooth([Vector(x) for x in q], 14); n = len(pts)
        P.append(ribbon('ahoge', pts, [w * (1 - i / (n - 1)) ** 0.8 + 0.0004 for i in range(n)], M['hairflat']))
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
    aim('J_Bip_L_LowerArm', 'J_Bip_L_Hand', (-0.25, -0.36, 0.9))
    aim('J_Bip_L_Hand', 'J_Bip_L_Middle1', (-0.12, -0.12, 0.98), hand_palm_local(1), (-0.55, -0.8, 0.0))
    # pulgar doblado sobre los dedos encogidos (que solo quede arriba el índice)
    upd(); pb = ARM.pose.bones
    hnd = pb['J_Bip_L_Hand'].head; i1 = pb['J_Bip_L_Index1'].head; l1 = pb['J_Bip_L_Little1'].head
    m1 = pb['J_Bip_L_Middle1'].head; m2 = pb['J_Bip_L_Middle2'].head; r2 = pb['J_Bip_L_Ring2'].head
    pn = (m1 - hnd).cross(l1 - i1).normalized()
    if pn.dot(pb['J_Bip_L_Middle3'].tail - m1) < 0: pn = -pn
    target = (m2 + r2) / 2 + pn * 0.012
    t1 = pb['J_Bip_L_Thumb1'].head
    aim('J_Bip_L_Thumb1', 'J_Bip_L_Thumb2', (t1.lerp(target, 0.5) + pn * 0.01) - t1)
    upd(); t2 = pb['J_Bip_L_Thumb2'].head
    aim('J_Bip_L_Thumb2', 'J_Bip_L_Thumb3', target - t2)
    upd(); t3 = pb['J_Bip_L_Thumb3'].head
    local_rot('J_Bip_L_Thumb3', (0, 0, 1), 0)
    # cabeza ladeada y un poquito hacia la cámara
    local_rot('J_Bip_C_Head', (0, 1, 0), 11); local_rot('J_Bip_C_Head', (0, 0, 1), -5); local_rot('J_Bip_C_Head', (1, 0, 0), 4)
    local_rot('J_Bip_C_Neck', (0, 1, 0), 4)
    local_rot('J_Bip_C_UpperChest', (0, 0, 1), -6); local_rot('J_Bip_C_Spine', (0, 0, 1), -4)
    # piernas: la derecha con la rodilla adelante y hacia dentro y el pie hacia fuera, apoyada en la punta
    local_rot('J_Bip_R_UpperLeg', (1, 0, 0), -16); local_rot('J_Bip_R_UpperLeg', (0, 1, 0), -8)
    local_rot('J_Bip_R_LowerLeg', (1, 0, 0), 34); local_rot('J_Bip_R_LowerLeg', (0, 1, 0), 30)
    local_rot('J_Bip_R_Foot', (1, 0, 0), 14)       # de puntillas: la punta toca el piso
    local_rot('J_Bip_L_UpperLeg', (0, 1, 0), 3)
    upd()

def expression(face, kind='wink'):
    kb = face.data.shape_keys.key_blocks
    def k(n, v):
        n = 'Face_Blendshape.Fcl_' + n
        if n in kb: kb[n].value = v
    for b in kb: b.value = 0.0 if b.name != 'Basis' else b.value
    if kind == 'wink':
        k('EYE_Joy_R', 1.0); k('BRW_Fun', 0.6); k('MTH_Joy', 0.7); k('MTH_A', 0.22)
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
    parts = outfit(objs, M) + headphones(M) + ahoge(M) + bang_locks(objs['Face'], objs['Hair'], M) + hair_locks(objs, M)
    expression(objs['Face'], expr)
    ARM.pose.bones['J_Bip_C_Head'].scale = (1.06, 1.06, 1.06)     # cabeza un poco más grande (proporción anime)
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
        F2.camera(tuple(W((0.06, -1.8, 0.7))), tuple(W((0.0, 0, 0.82))), lens=35, focus=tuple(W((0.0, -0.05, 1.1))), fstop=4)
    else:
        F2.camera(tuple(W((-0.03, -0.5, 1.405))), tuple(W((0.01, 0, 1.335))), lens=26, focus=tuple(W((0.0, -0.08, 1.43))), fstop=1.4)

def haze(name, y, col, a, emit_s):
    """Capa de bruma azul entre Fia y el fondo: da el ambiente claro y brillante de la referencia."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    o = mesh_obj(name, bm); o.location = (0, y, HZ); o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (12, 7, 1)
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = hexc(col)
    e.inputs['Strength'].default_value = emit_s; t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); E = cr.color_ramp.elements; E[0].position = 0.0; E[0].color = (a * 1.6, a * 1.6, a * 1.6, 1)
    E[1].position = 0.8; E[1].color = (a * 0.6, a * 0.6, a * 0.6, 1); L.new(sp.outputs['Y'], cr.inputs[0])
    L.new(cr.outputs['Color'], mx.inputs[0]); L.new(t.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'; setmat(o, m); return o

def bg4():
    F.backdrop('#2f66bf', '#0a2152'); b = bpy.data.objects['back']; b.location = (0, 7, HZ); b.scale = (18, 9, 1)
    F.logo_panel((-2.25, 2.1, HZ + 0.55), 1.25, rot_z=22)
    F.bubble((-2.3, 1.9, HZ - 0.95), ['¡Hola, Manuel!', '¿En qué puedo ayudarte hoy?'], rot_z=22, w=1.6, h=0.9)
    F.ui_menu((2.35, 2.1, HZ - 0.15), rot_z=-22)
    rnd = random.Random(11)
    # paneles pequeños lejanos y luces desenfocadas
    for i in range(10):
        x = rnd.choice((-1, 1)) * rnd.uniform(1.6, 4.5); z = HZ + rnd.uniform(-2.2, 2.4)
        F.panel('far%d' % i, (x, rnd.uniform(3.5, 5.5), z), rnd.uniform(0.4, 1.1), rnd.uniform(0.3, 0.9), rot=(math.pi / 2, 0, math.radians(-15 * (1 if x > 0 else -1))), fill='#123a86', a=0.45)
    for i in range(55):
        q = (rnd.uniform(-5, 5), rnd.uniform(2.5, 6.5), rnd.uniform(HZ - 3, HZ + 3)); r_ = rnd.uniform(0.03, 0.11)
        F.sphere('bk4', q, (r_, r_, r_), glow('bk4' + str(i % 3), ['#5fb4ff', '#8fd0ff', '#3f8fff'][i % 3], rnd.uniform(2, 6)), sub=0)
    for k in range(7):
        F.box('lightbar', (rnd.uniform(-4, 4), rnd.uniform(3, 5.5), HZ - 2.4 + k * 0.12), (rnd.uniform(0.6, 2.0), 0.02, 0.025), glow('lb4', '#4aa8ff', 7), bev=0)
    haze('haze1', 1.2, '#7fb6ff', 0.12, 1.0)
    haze('haze2', 3.0, '#5d9cff', 0.2, 1.0)
    floor4()

def floor4():
    """Piso oscuro con anillos azules de luz y un Fi grande, como la referencia de cuerpo entero."""
    z = W((0, 0, 0)).z
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    fl = mesh_obj('floor', bm); fl.location = (0, 3, z - 0.004); fl.scale = (20, 14, 1); setmat(fl, glow('floorm', '#0b2257', 1.0))
    ring_m = glow('floorring', '#3fa4ff', 4.0)
    for rr, th in ((0.3, 0.012), (0.42, 0.02), (0.62, 0.012), (0.95, 0.028)):
        R_ = rr * S; pts = [Vector((math.cos(2 * math.pi * k / 96) * R_, math.sin(2 * math.pi * k / 96) * R_ + 0.3, z + 0.002)) for k in range(96)]
        tube_line('floorring', pts, th, ring_m)
    t = F.text('floorfi', 'Fi', (0.0, -0.36 * S, z + 0.003), 0.3 * S, glow('floorfi', '#4aa8ff', 2.2), rot=(0, 0, 0))

def glow(name, col, s): return F.glow(name, col, s)

def bloom(th=0.65, st=0.75, size=0.75):
    tree = bpy.context.scene.compositing_node_group
    for n in tree.nodes:
        if n.bl_idname == 'CompositorNodeGlare':
            for k, v in (('Threshold', th), ('Strength', st), ('Size', size)):
                try: n.inputs[k].default_value = v
                except Exception: pass

def lights4():
    sc = bpy.context.scene; F.world('#1a3a78', 0.6)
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
    if not a.nobg: bg4()
    lights4(); cameras(a.cam)
    F3.render3(tuple(int(x) for x in a.res.split('x')), a.out, a.samples); bloom()
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)
    bpy.ops.render.render(write_still=True); print('RENDER OK', a.out)

if __name__ == '__main__':
    main()
