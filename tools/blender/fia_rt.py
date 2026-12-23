"""Fia en tiempo real: reconstruye el modelo de fia4 para la web (Three.js / VRM 1.0).

Pasos:
  1. Proporciones de la referencia de cuerpo entero (caderas y muslos más finos, mangas en campana
     grande, texto Fi.OS legible) y construcción con fia4 en pose de reposo (T).
  2. Cada pieza pasa a malla limpia, sin subdivisión, pegada al esqueleto con pesos (nada rígido).
  3. Se juntan por material: Body (piel), Face (cara y ojos), Hair (mechones de fia_hair.py) y
     Outfit (toda la ropa y accesorios en un solo material con atlas de colores).
  4. Huesos secundarios nuevos (física): pelo, falda, mangas y corbata, con pesos suaves.
  5. Se exporta un GLB; vrm_pack.py lo convierte en VRM 1.0 con el esqueleto original.

Uso:
  FIA_BASE=base.glb python3 fia_rt.py --out fia_rt.glb [--blend fia_rt.blend] [--playa]
  (--playa: el mismo personaje con el traje de playa de fia_beach.py)
"""
import os, sys, math, json, argparse
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fia_build as F
import fia4 as A
import fia_hair as H
import fia_look as L
import fia_beach as BE
import fia_boots as BT

# ------------------------------------------------------------------ 1. proporciones
LEG_SCALE = 0.55          # muslos y caderas: un poco más finos que v7 (como la referencia)
A.SLEEVE_XE = (0.565, 0.565)   # las dos mangas pasan la muñeca
A.SLEEVE_FL = 0.044            # campana al final (la tela cae: ver sleeve_rig y fia3d/src/drape.js)
A.SLEEVE_MESH = (32, 34)       # malla fina: los pliegues de la tela se ven redondos
# manga en A: holgada en el brazo y abriéndose poco a poco desde el codo (no de golpe en la muñeca, como una trompeta)
A.SLEEVE_PROFILE = lambda x, xe: 0.007 + 0.006 * A._sstep(0.2, 0.33, x) + A.SLEEVE_FL * max(0.0, (x - 0.31) / (xe - 0.31)) ** 1.12
A.FIOS_SIZE = 0.026            # Fi.OS del pecho más grande
A.FIOS_SPACE = 1.12            # y con las letras separadas (no se lee "FLOS")

# Busto firme y alto (como la ilustración): el volumen sube hacia el pecho superior, debajo de las
# clavículas, y se proyecta un poco hacia delante y arriba. Nada de caída por peso en reposo.
BUST = dict(
    cz=1.212,       # altura del centro de crecimiento (antes 1.178): el vértice pasa de 1.17 a 1.19 m
    cx=0.058,       # separación de cada lado
    R=0.13,         # radio de influencia
    g=0.72,         # cuánto crece hacia fuera
    ku=0.45,        # crecimiento hacia arriba (lleno, sin escalón bajo el cuello)
    kd=0.06,        # crecimiento hacia abajo: casi nada (el pliegue inferior queda en 1.115 m, antes 1.08)
    lift=0.017,     # sube el volumen (antes bajaba 0.013 por "peso")
    fwd=0.009,      # y lo proyecta un poco hacia delante
)
A.FIOS_Z = 1.198               # Fi.OS y marcas siguen al pecho nuevo (parte alta, como en la referencia)
A.MARKS_Z = 1.197
A.TIE_FI_Z = 1.105             # Fi de la corbata en la parte baja, ya sobre la zona plana bajo el pecho

# Física del pecho: rebote firme, corto y elástico (VRMC_springBone). La rigidez de VRM se mide en
# longitudes de hueso por segundo: en un hueso de 5.7 cm, 0.8 ya devuelve el pecho a su sitio en pocos
# cuadros. Sin gravedad: en reposo queda exactamente donde se modeló (con 0.02 ya bajaba 1.4°).
# El cono limita el recorrido (5°) y está inclinado 3° hacia arriba: hacia abajo solo puede bajar 2°,
# hacia arriba y a los lados hasta 8°.
BUST_SPRING = dict(stiff=0.8, grav=0.0, drag=0.6, cone=5.0, up=3.0)
# Corbata: descansa plana sobre el pecho; casi sin gravedad (su forma ya cuelga) y con un cono de 18°
# para que nunca se doble en ángulos forzados.
TIE_SPRING = dict(stiff=2.0, grav=0.02, drag=0.6, hit=0.012, cone=18.0)

REG = {}                  # material -> parámetros con los que se creó (para el atlas y el MToon)

def rt_twist_map():
    """Solo se fusionan los huesos de la ropa original. Los de giro (J_Roll / J_Aim) se quedan:
    en el VRM los mueven sus restricciones (antebrazo, brazo, hombro y muslo sin torceduras)."""
    m = {}
    for s in ('L', 'R'):
        m.update({
            f'J_Aim_{s}_TopsUpperArm': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Sec_{s}_TopsUpperArmInside': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Sec_{s}_TopsUpperArmOutside': [(f'J_Bip_{s}_UpperArm', 1.0)],
            f'J_Sec_{s}_TopsUpperLegFront': [(f'J_Bip_{s}_UpperLeg', 1.0)],
            f'J_Sec_{s}_TopsUpperLegBack': [(f'J_Bip_{s}_UpperLeg', 1.0)],
            f'J_Sec_{s}_TopsUpperLegSide': [(f'J_Bip_{s}_UpperLeg', 1.0)],
        })
    return m

def patch(playa=False):
    A.twist_map = rt_twist_map
    if playa: A.outfit = BE.outfit
    else: A.stockings, A.boots = BT.stockings, BT.boots
    thick = A.thick_legs
    A.thick_legs = lambda body, gain=None, w_in=0.75: thick(body, [(z, g * LEG_SCALE) for z, g in A.LEG_GAIN], w_in)
    A.bust = bust_firm
    # pelo nuevo (fia_hair.py): el de la base solo se usa para sacar su material
    A.hair_locks = lambda objs, M: H.build(M); A.bang_locks = lambda *a: []; A.ahoge = lambda M: []
    # parecido (fia_look.py): cara, rubor y audífonos
    A.headphones = L.headset; A.paint_blush = L.soft_blush; reshape = A.face_reshape
    A.face_reshape = lambda face: (reshape(face), L.face_detail(face))
    toon = A.toon
    def rec_toon(name, img=None, col=None, **kw):
        if name in ('fia_face', 'fia_skin', 'fia_skinflat'): kw['tint'] = L.SKIN_TINT
        m = toon(name, img, col, **kw); REG[m.name] = dict(kind='toon', img=img, col=col, **kw); return m
    A.toon = rec_toon
    glow = F.glow
    def rec_glow(name, c, s=4.0):
        m = glow(name, c, s); REG[m.name] = dict(kind='glow', col=c, s=s); return m
    F.glow = rec_glow

def bust_firm(body, **_):
    """Pecho firme y alto. Como fia4.bust (piel y camiseta de la base se mueven juntas, cada lado crece
    alrededor de un centro dentro del pecho, solo por delante y sin juntarse en el centro), pero el
    crecimiento es asimétrico: hacia arriba lleno, hacia abajo casi nada, y todo sube un poco."""
    b = BUST; me = body.data; mw = body.matrix_world; inv = mw.inverted()
    chest = {'J_Bip_C_UpperChest', 'J_Bip_C_Chest', 'J_Bip_C_Spine'} | {f'J_Sec_{s}_Bust{k}' for s in 'LR' for k in (1, 2)}
    gi = {g_.index for g_ in body.vertex_groups if g_.name in chest}
    for v in me.vertices:
        wm = sum(g_.weight for g_ in v.groups if g_.group in gi)
        if wm < 0.05: continue
        p = mw @ v.co; dsp = Vector()
        for sx in (-1, 1):
            C = Vector((b['cx'] * sx, -0.06, b['cz'])); r = p - C; d = r.length
            if d >= b['R']: continue
            w = (1 - (d / b['R']) ** 2) ** 1.5 * A._sstep(-0.04, -0.09, p.y) * A._sstep(-0.01, 0.03, p.x * sx) * min(1.0, wm)
            grow = Vector((r.x, r.y, r.z * (b['ku'] if r.z > 0 else b['kd'])))
            dsp += grow * b['g'] * w + Vector((0.006 * sx, -b['fwd'], b['lift'])) * w
        if dsp.length_squared > 0: v.co = inv @ (p + dsp)
    me.update()

# ------------------------------------------------------------------ utilidades
def upd(): bpy.context.view_layer.update()

def rest_pose():
    arm = A.ARM
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    arm.scale = (1, 1, 1); arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
    upd()

def tris(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    m.calc_loop_triangles(); n = len(m.loop_triangles); e.to_mesh_clear(); return n

def inspect(tag=''):
    rows = []
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'CURVE', 'FONT') or o.hide_render: continue
        rows.append((o.name, o.type, o.parent_type if o.parent else '-', o.parent_bone or '-',
                     [m.type for m in o.modifiers], [s.material.name if s.material else None for s in o.material_slots]))
    print('INSPECT', tag, len(rows))
    for r in rows: print('  ', r)

# ------------------------------------------------------------------ 2. texturas (el recoloreado de Blender, horneado)
def srgb2lin(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)

def img_array(img):
    """Imagen de Blender -> arreglo (alto, ancho, 4) en sRGB, con la fila de arriba primero."""
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[::-1].copy()

def new_image(name, arr):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1], dtype=np.float32).ravel())
    img.file_format = 'PNG'; img.pack(); return img

def ramp(x, stops):
    """Rampa de color (interpolación EASE como la de Blender); devuelve color lineal."""
    P = np.array([p for p, _ in stops], np.float32); C = np.array([F.hexc(c)[:3] for _, c in stops], np.float32)
    idx = np.clip(np.searchsorted(P, x, side='right') - 1, 0, len(P) - 2)
    t = np.clip((x - P[idx]) / np.maximum(P[idx + 1] - P[idx], 1e-6), 0, 1); t = t * t * (3 - 2 * t)
    out = C[idx] * (1 - t)[..., None] + C[idx + 1] * t[..., None]
    out[x <= P[0]] = C[0]; out[x >= P[-1]] = C[-1]
    return out

def bake(mat, face=None, shadows={}):
    r = REG.get(mat.name, {}); img = A.tex_of(mat); a = img_array(img)
    if mat.name == 'fia_iris': return L.paint_iris(face, a)
    if mat.name.startswith('fia_FaceMouth'): return L.paint_mouth(a)
    lin = srgb2lin(a[..., :3])
    if r.get('recolor'):
        lo, hi, stops = r['recolor']
        bw = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        lin = ramp(np.clip((bw - lo) / (hi - lo), 0, 1), stops)
    if r.get('tint'): lin = lin * np.array(r['tint'], np.float32)
    if mat.name.startswith('fia_FaceBrow'): lin = np.broadcast_to(np.array(F.hexc(L.BROW)[:3], np.float32), lin.shape)
    if mat.name in shadows: lin = L.shade_texture(lin, shadows[mat.name])
    a[..., :3] = lin2srgb(lin)
    return a

# nombre final de cada material (los de la base conservan su nombre VRoid: vrm_pack copia su modo de transparencia)
EXPORT_NAME = {
    'fia_skin': 'Body_00_SKIN', 'fia_hairback': 'HairBack_00_HAIR', 'fia_face': 'Face_00_SKIN',
    'fia_iris': 'EyeIris_00_EYE', 'fia_EyeWhite_00_EYE': 'EyeWhite_00_EYE', 'fia_FaceEyeline_00_FACE': 'FaceEyeline_00_FACE',
    'fia_FaceBrow_00_FACE': 'FaceBrow_00_FACE', 'fia_EyeHighlight_00_EYE': 'EyeHighlight_00_EYE',
    'fia_FaceMouth_00_FACE': 'FaceMouth_00_FACE', 'fia_hair': 'Hair_00_HAIR',
}

def export_material(name, base, emissive=None):
    """Material simple (Principled) que el exportador glTF entiende: color base (+ alfa) y emisivo."""
    if name in bpy.data.materials: bpy.data.materials[name].name = name + '_orig'      # el nombre exacto es para el nuevo
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    t = N.new('ShaderNodeTexImage'); t.image = new_image(name, base)
    L.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    if base[..., 3].min() < 0.99: L.new(t.outputs['Alpha'], bsdf.inputs['Alpha'])
    if emissive is not None:
        te = N.new('ShaderNodeTexImage'); te.image = new_image(name + '_emissive', emissive)
        L.new(te.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 1.0
    return m

# ------------------------------------------------------------------ 3. atlas de colores de la ropa
CELL, GRID = 16, 8
EMAX = 6.0                 # brillo emisivo máximo (el visor lo multiplica por esto)

def cell_colors(name):
    """Color base, de sombra y emisivo (lineales) de un material de la ropa."""
    r = REG.get(name, {})
    if r.get('kind') == 'glow':
        b = np.array(F.hexc(r['col'])[:3], np.float32)
        return b, b * 0.9, b * min(r['s'], EMAX) / EMAX
    b = np.array(F.hexc(r.get('col') or '#808080')[:3], np.float32)
    if r.get('tint'): b = b * np.array(r['tint'], np.float32)
    sh = b * np.array(r.get('shade') or (0.82, 0.72, 0.85), np.float32)
    e = np.zeros(3, np.float32)
    if r.get('emit'): e = np.array(F.hexc(r['emit'])[:3], np.float32) * r.get('emit_s', 0.0) / EMAX
    return b, sh, e

def outfit_atlas(o):
    """Un solo material para toda la ropa: cada material viejo es un cuadrito de color del atlas."""
    names = [s.material.name for s in o.material_slots]
    assert len(names) <= GRID * GRID
    size = CELL * GRID
    base = np.zeros((size, size, 4), np.float32); base[..., 3] = 1
    shade = base.copy(); emis = base.copy(); emis[..., :3] = 0
    uv_of = []
    for i, n in enumerate(names):
        cx, cy = i % GRID, i // GRID
        b, sh, e = cell_colors(n)
        sl = (slice(cy * CELL, (cy + 1) * CELL), slice(cx * CELL, (cx + 1) * CELL))
        base[sl[0], sl[1], :3] = lin2srgb(b); shade[sl[0], sl[1], :3] = lin2srgb(sh); emis[sl[0], sl[1], :3] = lin2srgb(e)
        if n in BT.GRAD:            # cuadrito en degradado: del color base al del brillo pintado (atributo GL de la pieza)
            t = np.linspace(0, 1, CELL, dtype=np.float32)[None, :, None]; hi = np.array(F.hexc(BT.GRAD[n])[:3], np.float32)
            base[sl[0], sl[1], :3] = lin2srgb(b * (1 - t) + hi * t); shade[sl[0], sl[1], :3] = lin2srgb(sh * (1 - t) + hi * 0.72 * t)
        uv_of.append(((cx + 0.5) / GRID, 1 - (cy + 0.5) / GRID))
    me = o.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    uvl = me.uv_layers.active.data; gl = me.attributes['GL'].data if 'GL' in me.attributes else None
    for p in me.polygons:
        u = uv_of[p.material_index]; gr = gl is not None and names[p.material_index] in BT.GRAD
        for li in p.loop_indices: uvl[li].uv = (u[0] + (min(1.0, gl[me.loops[li].vertex_index].value) - 0.5) * (CELL - 1) / size, u[1]) if gr else u
    mat = export_material('Fia_Outfit', base, emis)
    mat['fia_shade'] = 'Fia_Outfit_shade'; new_image('Fia_Outfit_shade', shade)
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons: p.material_index = 0
    return {n: uv_of[i] for i, n in enumerate(names)}

# ------------------------------------------------------------------ 4. piezas -> mallas limpias con pesos
TAGS = (('_skirt', ('fia_skirt', 'fia_skirt_under', 'fia_skirtband', 'fia_skirt_underband', 'fia_skmark')),
        ('_sleeve', ('fia_sleeve', 'fia_sleevetrim')),
        ('_tie', ('fia_tie',)))

# simplificación por pieza (fracción de triángulos que se queda); los ribetes en tubo eran muy densos
DECIM = (('fia_toptrim', 0.2), ('fia_seam', 0.35), ('fia_sleevetrim', 0.35), ('fia_collartrim', 0.4),
         ('fia_boottrim', 0.5), ('fia_lace', 0.5), ('hp_led', 0.3), ('hp_cupring', 0.4),
         ('fia_skirt_under', 0.45), ('fia_skirt', 0.6), ('fia_vest', 0.7))
SINGLE = ('lock', 'bang_lock', 'ahoge')      # mechones de una sola capa (el material del pelo es de doble cara)

def to_skinned_mesh(o):
    """Copia de la pieza en malla (modificadores aplicados salvo subdivisión y esqueleto), en coordenadas
    del mundo y pegada a los huesos con pesos (las piezas rígidas pesan 1 en su hueso)."""
    for md in o.modifiers:
        if md.type in ('SUBSURF', 'ARMATURE'): md.show_viewport = False
        if md.type == 'SOLIDIFY' and o.name.startswith(SINGLE): md.show_viewport = False
    for pre, r in DECIM:
        if o.name.startswith(pre) and o.type == 'MESH':
            d = o.modifiers.new('rt_dec', 'DECIMATE'); d.ratio = r
            o.modifiers.move(len(o.modifiers) - 1, 0); break
    upd(); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
    me.transform(e.matrix_world)
    n = bpy.data.objects.new(o.name + '_rt', me); bpy.context.scene.collection.objects.link(n)
    if o.type == 'MESH' and o.vertex_groups and not (o.parent_type == 'BONE'):
        for g in o.vertex_groups: n.vertex_groups.new(name=g.name)
    if o.parent and o.parent_type == 'BONE':
        g = n.vertex_groups.new(name=o.parent_bone); g.add(range(len(me.vertices)), 1.0, 'REPLACE')
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    for i, l in enumerate(me.uv_layers): l.name = 'UVMap' if i == 0 else l.name
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[1])
    for tag, prefixes in TAGS:
        if o.name.startswith(prefixes):
            g = n.vertex_groups.new(name=tag); g.add(range(len(me.vertices)), 1.0, 'REPLACE')
    if o.name.startswith('fia_lbl_m'):       # el "Fi" de la corbata cuelga con ella
        c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
        if abs(c.x) < 0.02:
            g = n.vertex_groups.new(name='_tie'); g.add(range(len(me.vertices)), 1.0, 'REPLACE')
    if o.name.startswith('fia_skirt') and not o.name.startswith(('fia_skirtband', 'fia_skirt_')):
        g = n.vertex_groups.new(name='_skirt_outer'); g.add(range(len(me.vertices)), 1.0, 'REPLACE')
    return n

def join(objs, name):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
    return o

# ------------------------------------------------------------------ 5. huesos secundarios (física ligera)
SPR = {'bones': [], 'springs': [], 'colliders': [], 'cloth': []}

def cloth_grid(name, root, P, wrap, **kw):
    """Rejilla de tela para el visor (fia3d/src/drape.js): P[fila][columna] en reposo. Devuelve su número."""
    SPR['cloth'].append({'name': name, 'root': root, 'NR': len(P), 'NA': len(P[0]), 'wrap': wrap,
                         'p': [[round(c, 5) for c in p] for row in P for p in row], **kw})
    return len(SPR['cloth']) - 1

def cloth_coord(o, v, grid, u, w, g):
    """Atributo _FC del vértice: columna (+100 por cada rejilla anterior), fila y cuánto lo mueve la tela (0..1)."""
    if '_FC' not in o.data.attributes: o.data.attributes.new('_FC', 'FLOAT_VECTOR', 'POINT')
    o.data.attributes['_FC'].data[v.index].vector = (grid * 100 + u, w, g)

def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def add_bones(defs):
    """defs: [(nombre, padre, cabeza, cola)] en coordenadas del mundo (el esqueleto está en el origen)."""
    arm = A.ARM
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
    for name, parent, head, tail in defs:
        b = eb.new(name); b.head = head; b.tail = tail; b.parent = eb[parent]; b.use_connect = False
        SPR['bones'].append({'name': name, 'parent': parent, 'head': [round(c, 6) for c in head]})
    bpy.ops.object.mode_set(mode='OBJECT')

def chain(prefix, parent, joints):
    """Cadena por los puntos joints (raíz -> punta). El último hueso es el final (sin peso)."""
    defs, names = [], []
    for i, p in enumerate(joints):
        last = i == len(joints) - 1
        nm = f'{prefix}_end' if last else f'{prefix}_{i + 1:02d}'
        tail = (p + (p - joints[i - 1]).normalized() * 0.02) if last else joints[i + 1]
        defs.append((nm, parent if i == 0 else names[-1], p.copy(), tail.copy())); names.append(nm)
    return defs, names

def spring(name, names, stiff, grav, drag, hit, groups, limit=None):
    """limit: {'cone': grados, 'up': grados que se inclina el cono hacia arriba} (VRMC_springBone_limit)."""
    sp = {'name': name, 'joints': names, 'stiffness': stiff, 'gravityPower': grav,
          'dragForce': drag, 'hitRadius': hit, 'colliderGroups': groups}
    if limit: sp['limit'] = limit
    SPR['springs'].append(sp)

def collider(group, bone, shape, offset, radius, tail=None):
    """offset/tail: desde la cabeza del hueso, en coordenadas del mundo (Blender)."""
    c = {'group': group, 'bone': bone, 'shape': shape, 'offset': [round(x, 5) for x in offset], 'radius': round(radius, 5)}
    if tail is not None: c['tail'] = [round(x, 5) for x in tail]
    SPR['colliders'].append(c)

def set_weights(o, v, ws):
    for i in [g.group for g in v.groups]: o.vertex_groups[i].remove([v.index])   # primero los índices: al quitar uno, la lista de Blender cambia
    tot = sum(ws.values()) or 1.0
    for n, w in ws.items():
        if w / tot < 0.005: continue
        if n not in o.vertex_groups: o.vertex_groups.new(name=n)
        o.vertex_groups[n].add([v.index], w / tot, 'REPLACE')

def tagged(o, tag):
    if tag not in o.vertex_groups: return []
    gi = o.vertex_groups[tag].index
    return [v for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]

def hats(s, n):
    """Reparte s (0..1) entre n huesos seguidos, con transición suave en las uniones."""
    w = [max(0.0, 1 - abs(s - (i + 0.5) / n) * n) for i in range(n)]
    if s < 0.5 / n: w[0] = 1.0
    if s > 1 - 0.5 / n: w[-1] = 1.0
    return w

def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi

def skirt_rig(o, K=12, NB=3):
    """12 cadenas alrededor de la falda (3 huesos cada una) colgando de la cadera."""
    outer = [v.co.copy() for v in tagged(o, '_skirt_outer')]
    ztop = max(p.z for p in outer)
    top = [p for p in outer if p.z > ztop - 0.012]
    cx = sum(p.x for p in top) / len(top); cy = sum(p.y for p in top) / len(top)
    ang = lambda p: math.atan2(p.x - cx, -(p.y - cy))       # 0 = delante, positivo hacia +x
    chains = []; defs = []
    for k in range(K):
        th = wrap(2 * math.pi * k / K)
        sec = [p for p in outer if abs(wrap(ang(p) - th)) < math.pi / K]
        zh = min(p.z for p in sec); J = []
        for s in [i / NB for i in range(NB + 1)]:
            z = ztop + (zh - ztop) * s
            near = sorted(sec, key=lambda p: abs(p.z - z))[:12]
            r = sum(math.hypot(p.x - cx, p.y - cy) for p in near) / len(near)
            J.append(Vector((cx + r * math.sin(th), cy - r * math.cos(th), z)))
        d, names = chain(f'J_Sec_Skirt{k:02d}', 'J_Bip_C_Hips', J); defs += d
        chains.append((zh, names))
        spring(f'Skirt{k:02d}', names, 0.9, 0.12, 0.42, 0.018, ['Legs'])
    add_bones(defs)
    for v in tagged(o, '_skirt'):
        p = v.co; f = (ang(p) % (2 * math.pi)) / (2 * math.pi / K)
        k0 = int(math.floor(f)) % K; k1 = (k0 + 1) % K; t = f - math.floor(f)
        zh = chains[k0][0] * (1 - t) + chains[k1][0] * t
        s = min(1.0, max(0.0, (ztop - p.z) / max(ztop - zh, 1e-4)))
        h = max(0.0, 1 - s / 0.14); wv = hats(s, NB)
        ws = {'J_Bip_C_Hips': h * 2.0}
        for i in range(NB):
            ws[chains[k0][1][i]] = ws.get(chains[k0][1][i], 0) + (1 - t) * wv[i] * (1 - h)
            ws[chains[k1][1][i]] = ws.get(chains[k1][1][i], 0) + t * wv[i] * (1 - h)
        set_weights(o, v, ws)
    leg_colliders(); return ztop

def leg_colliders():
    """Piernas (cápsulas) y cadera."""
    B = A.ARM.data.bones; body = bpy.data.objects['Body']
    for S_ in 'LR':
        up, lo, ft = B[f'J_Bip_{S_}_UpperLeg'], B[f'J_Bip_{S_}_LowerLeg'], B[f'J_Bip_{S_}_Foot']
        r_up = leg_radius(body, up.head_local.lerp(lo.head_local, 0.35))
        r_lo = leg_radius(body, lo.head_local.lerp(ft.head_local, 0.3))
        collider('Legs', up.name, 'capsule', (0, 0, -0.04), r_up, tuple(lo.head_local - up.head_local))
        collider('Legs', lo.name, 'capsule', (0, 0, 0), r_lo, tuple((ft.head_local - lo.head_local) * 0.6))
    hp = B['J_Bip_C_Hips']
    collider('Legs', hp.name, 'sphere', (0, 0.01, -0.03), 0.085)

def leg_radius(body, c):
    """Radio de la pierna del cuerpo a la altura de c (percentil 85 de la distancia al eje)."""
    sx = 1 if c.x > 0 else -1
    ds = sorted(math.hypot(v.co.x - c.x, v.co.y - c.y) for v in body.data.vertices
                if abs(v.co.z - c.z) < 0.01 and v.co.x * sx > 0.005 and math.hypot(v.co.x - c.x, v.co.y - c.y) < 0.15)
    return ds[int(len(ds) * 0.85)] if ds else 0.07

def sleeve_rig(objs, NB=3, NA=8):
    """Cada manga: malla de 8 cadenas x 3 huesos alrededor del antebrazo, desde su primer tercio hasta el puño.
    Esos huesos y sus resortes son para otros visores VRM; en el de Fi.OS la mueve una tela de verdad
    (fia3d/src/drape.js) con su propia rejilla fina, que se exporta aquí (cloth_grid).
    objs: mallas con partes de la manga; la forma se mide en la primera."""
    B = A.ARM.data.bones
    for S_, sx in (('L', 1), ('R', -1)):
        VO = [(o, v) for o in objs for v in tagged(o, '_sleeve') if v.co.x * sx > 0.17]; V = [v for o, v in VO if o is objs[0]]
        lo, hd = f'J_Bip_{S_}_LowerArm', f'J_Bip_{S_}_Hand'; xl, xh = B[lo].head_local.x * sx, B[hd].head_local.x * sx
        x0 = xl + 0.3 * (xh - xl)
        x1 = max(v.co.x * sx for v in V)
        def ring(x):
            sl = [v.co for v in V if abs(v.co.x * sx - x) < 0.012] or sorted((v.co for v in V), key=lambda p: abs(p.x * sx - x))[:40]
            cy = sum(p.y for p in sl) / len(sl); cz = sum(p.z for p in sl) / len(sl)
            return cy, cz, sl
        XS = [x0 + (x1 - x0) * i / 40 for i in range(41)]; RC = [ring(x)[:2] for x in XS]
        def center(x):
            f = min(39.999, max(0.0, (x - x0) / (x1 - x0) * 40)); i = int(f); t = f - i
            return RC[i][0] * (1 - t) + RC[i + 1][0] * t, RC[i][1] * (1 - t) + RC[i + 1][1] * t
        defs = []; chains = []
        for j in range(NA):
            a = 2 * math.pi * j / NA + math.pi / 2          # empieza arriba
            J = []
            for s in [i / NB for i in range(NB + 1)]:
                x = x0 + (x1 - 0.006 - x0) * s; cy, cz, sl = ring(x)
                r = sum(math.hypot(p.y - cy, p.z - cz) for p in sl
                        if abs(wrap(math.atan2(p.z - cz, p.y - cy) - a)) < math.pi / NA) / max(1, sum(
                        1 for p in sl if abs(wrap(math.atan2(p.z - cz, p.y - cy) - a)) < math.pi / NA))
                J.append(Vector((x * sx, cy + r * math.cos(a), cz + r * math.sin(a))))
            d, names = chain(f'J_Sec_{S_}_Sleeve{j}', lo, J); defs += d; chains.append((a, names))
            spring(f'Sleeve{S_}{j}', names, 1.1, 0.35, 0.55, 0.012, [f'{S_}Arm', 'Spine', 'UpperChest', 'Legs'], limit={'cone': 32.0})
        add_bones(defs)
        for o, v in VO:
            x = v.co.x * sx
            if x < x0 - 0.01: continue
            s = min(1.0, max(0.0, (x - x0) / (x1 - x0))); g = sstep(-0.04, 0.3, s)
            cy, cz = center(x)
            a = math.atan2(v.co.z - cz, v.co.y - cy) - math.pi / 2
            f = (a % (2 * math.pi)) / (2 * math.pi / NA); j0 = int(f) % NA; j1 = (j0 + 1) % NA; t = f - int(f)
            ws = {o.vertex_groups[gr.group].name: gr.weight * (1 - g) for gr in v.groups if not o.vertex_groups[gr.group].name.startswith('_')}
            wv = hats(s, NB)
            for i in range(NB):
                for jj, tt in ((j0, 1 - t), (j1, t)):
                    n = chains[jj][1][i]; ws[n] = ws.get(n, 0) + g * tt * wv[i]
            set_weights(o, v, ws)
        # rejilla fina para la tela del visor: nace justo después del codo y llega al puño
        CA = 16; c0 = xl + 0.1 * (xh - xl); c1 = x1 - 0.002; CR = max(5, round((c1 - c0) / 0.0266) + 1); G = []
        for i in range(CR):
            x = c0 + (c1 - c0) * i / (CR - 1); cy, cz, sl = ring(x); r = sum(math.hypot(p.y - cy, p.z - cz) for p in sl) / len(sl); row = []
            for j in range(CA):
                a = 2 * math.pi * j / CA + math.pi / 2; row.append(Vector((x * sx, cy + r * math.cos(a), cz + r * math.sin(a))))
            G.append(row)
        gid = cloth_grid(f'sleeve{S_}', lo, G, True, side=S_)
        for o, v in VO:
            x = v.co.x * sx; w = (x - c0) / (c1 - c0) * (CR - 1); g = sstep(-0.1, 0.9, w)
            if g <= 0: continue
            cy, cz, _ = ring(min(max(x, c0), c1)); a = math.atan2(v.co.z - cz, v.co.y - cy) - math.pi / 2
            cloth_coord(o, v, gid, (a % (2 * math.pi)) / (2 * math.pi / CA) % CA, min(w, CR - 1), g)
    # colisionadores de los brazos: los del VRM original (antebrazo y mano), ver vrm_pack.py

def cape_rig(objs):
    """Paño de la chaqueta (fia_beach.cape): cuelga de los aros de las dos mangas; el visor lo mueve como tela."""
    G, pins = BE.CAPE['G'], BE.CAPE['pins']; rim = min(119, int((BE.SLEEVE_X[0] - 0.14) / 0.36 * 120)); skin = []
    for i, row in enumerate(G):
        for j, p in enumerate(row):
            ws = A._ALONG[pins[j]][rim] if i == 0 and j in pins else BE.cape_weights(p); skin.append([[n, round(w, 4)] for n, w in ws.items()])
    gid = cloth_grid('cape', 'J_Bip_C_UpperChest', G, False, pins=sorted(pins), skin=skin)
    for o in objs:
        if 'CU' not in o.data.attributes: continue
        for v, d in zip(o.data.vertices, [tuple(q.vector) for q in o.data.attributes['CU'].data]):
            if d[2] > 0.5: cloth_coord(o, v, gid, d[0], d[1], 1.0)

def tie_rig(o, NB=3):
    """Corbata: 3 huesos desde debajo del nudo hasta la punta, colgando del pecho."""
    V = tagged(o, '_tie'); zt = max(v.co.z for v in V); zb = min(v.co.z for v in V)
    def mid(z):
        sl = [v.co for v in V if abs(v.co.z - z) < 0.006] or [min((v.co for v in V), key=lambda p: abs(p.z - z))]
        return Vector((sum(p.x for p in sl) / len(sl), sum(p.y for p in sl) / len(sl), z))
    s0 = 0.06
    J = [mid(zt + (zb - zt) * (s0 + (1 - s0) * i / NB)) for i in range(NB + 1)]
    J[-1].z = zb
    defs, names = chain('J_Sec_Tie', 'J_Bip_C_UpperChest', J); add_bones(defs)
    T = TIE_SPRING
    spring('Tie', names, T['stiff'], T['grav'], T['drag'], T['hit'], ['Bust'], limit={'cone': T['cone']})
    bust_bones = {f'J_Sec_{s}_Bust{k}' for s in 'LR' for k in (1, 2)}
    for v in V:
        s = min(1.0, max(0.0, (zt - v.co.z) / (zt - zb)))
        g = sstep(s0 * 0.5, s0 + 0.12, s)
        ws = {}
        for gr in v.groups:
            n = o.vertex_groups[gr.group].name
            if n.startswith('_'): continue
            # la corbata no se mueve con el rebote del pecho: lo que venía del pecho pasa al torso
            if n in bust_bones: n = 'J_Bip_C_UpperChest'
            ws[n] = ws.get(n, 0) + gr.weight * (1 - g)
        u = min(1.0, max(0.0, (s - s0) / (1 - s0))); wv = hats(u, NB)
        if g > 0:
            for i in range(NB): ws[names[i]] = ws.get(names[i], 0) + g * wv[i]
        set_weights(o, v, ws)
    # pecho: la corbata no se mete dentro. Las esferas van en los huesos del pecho, así acompañan su
    # rebote, y están 1 cm por dentro de la blusa: la corbata se apoya en el contorno sin hundirse.
    for sn, sx in (('L', 1), ('R', -1)):
        bn = f'J_Sec_{sn}_Bust1'; head = A.ARM.data.bones[bn].head_local
        c = Vector(((BUST['cx'] + 0.004) * sx, -0.072, BUST['cz'] - 0.01))
        collider('Bust', bn, 'sphere', tuple(c - head), 0.078)

def bust_rig():
    """Rebote del pecho: un resorte por lado (Bust1 se mueve, Bust2 es la punta), sin colisiones."""
    B = BUST_SPRING
    for sn in 'LR':
        spring(f'Bust{sn}', [f'J_Sec_{sn}_Bust1', f'J_Sec_{sn}_Bust2'], B['stiff'], B['grav'], B['drag'], 0.0, [],
               limit={'cone': B['cone'], 'up': B['up']})

# ------------------------------------------------------------------ 6. todo junto
def convert(objs, M):
    arm = A.ARM; body, face, hair = objs['Body'], objs['Face'], objs['Hair']
    L.clip(M); L.scalp_front(body)
    # textura de cada material de la base, ya recoloreada
    hair_mat = export_material('Hair_00_HAIR', H.paint()); shadows = L.soft_shadows(body, face, [e['o'] for e in H.LOCKS])
    for o in (body, face):
        for i, sl in enumerate(o.material_slots):
            m = sl.material
            if m is None or m.name not in EXPORT_NAME: continue
            if A.tex_of(m) is None: continue
            o.material_slots[i].material = export_material(EXPORT_NAME[m.name], bake(m, face, shadows))
    # piezas
    hair_parts, outfit_parts, sheer_parts = [], [], []
    for o in list(bpy.data.objects):
        if o.type not in ('MESH', 'CURVE', 'FONT') or o in (body, face, hair) or o.name.endswith('_rt'): continue
        if o.hide_render or o.name.startswith(('floor', 'bg', 'haze')): continue
        if o.name.startswith('lockh'): continue
        (sheer_parts if o.active_material and o.active_material.name == 'fia_sheer' else outfit_parts).append(to_skinned_mesh(o))
    # pelo: cada mechón se mueve entero con sus propias cadenas de física (fia_hair.rig); el de la base se borra
    for i, e in enumerate(H.LOCKS):
        n = e['o']; g = n.vertex_groups.new(name=f'_h{i}'); g.add(range(len(n.data.vertices)), 1.0, 'REPLACE'); n.data.uv_layers[0].name = 'UVMap'
        n.data.materials.clear(); n.data.materials.append(hair_mat); hair_parts.append(n)
    old = hair.data; bpy.data.objects.remove(hair); bpy.data.meshes.remove(old); hair = join(hair_parts, 'Hair')
    outfit = join(outfit_parts, 'Outfit')
    atlas = outfit_atlas(outfit)
    sheer = join(sheer_parts, 'Sheer') if sheer_parts else None
    if sheer:                   # traje de playa: tela transparente aparte (se dibuja al final)
        m = bpy.data.materials.new('Fia_Sheer'); m.use_nodes = True; sheer.data.materials.clear(); sheer.data.materials.append(m)
        leg_colliders(); sleeve_rig([sheer, outfit]); cape_rig([sheer, outfit])
    else: skirt_rig(outfit); sleeve_rig([outfit]); tie_rig(outfit)
    if not sheer: BT.hide(body)
    bust_rig(); H.rig(hair, sys.modules[__name__]); final = {'Body': body, 'Face': face, 'Hair': hair, 'Outfit': outfit, **({'Sheer': sheer} if sheer else {})}
    for o in final.values():
        for g in list(o.vertex_groups):
            if g.name.startswith('_'): o.vertex_groups.remove(g)
    # borrar todo lo demás
    keep = {*final.values(), arm}
    for o in list(bpy.data.objects):
        if o not in keep: bpy.data.objects.remove(o)
    for o in final.values():
        o.parent = arm
        if not any(m.type == 'ARMATURE' for m in o.modifiers):
            md = o.modifiers.new('arm', 'ARMATURE'); md.object = arm
        for md in o.modifiers:
            if md.type == 'ARMATURE': md.object = arm; md.show_viewport = True
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks: kb.value = 0.0
    return final, atlas

def report(final):
    tot = 0
    for n, o in final.items():
        t = tris(o); tot += t
        print('RT', n, 'tris', t, 'verts', len(o.data.vertices), 'mats', [s.material.name for s in o.material_slots])
    print('RT total tris', tot)

def export(final, out):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in list(final.values()) + [A.ARM]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_skins=True,
                              export_morph=True, export_morph_normal=False, export_animations=False, export_apply=False,
                              export_yup=True, export_attributes=True, export_influence_nb=4, export_def_bones=False, export_extras=True,
                              export_materials='EXPORT', export_image_format='AUTO', export_try_sparse_sk=False,
                              export_lights=False, export_cameras=False, export_leaf_bone=False)
    side = os.path.splitext(out)[0] + '_springs.json'
    json.dump(SPR, open(side, 'w'), indent=1)
    # texturas extra (sombra del atlas) para vrm_pack
    for img in bpy.data.images:
        if img.name.endswith('_shade'):
            img.filepath_raw = os.path.splitext(out)[0] + '_' + img.name + '.png'; img.file_format = 'PNG'; img.save()

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/fia_rt.glb'); ap.add_argument('--blend')
    ap.add_argument('--inspect', action='store_true'); ap.add_argument('--playa', action='store_true')
    a = ap.parse_args(argv)
    F.reset(); F.MATS.clear(); patch(a.playa)
    objs, M = A.build4('wink', pose=False)
    rest_pose()
    if not a.inspect:
        final, atlas = convert(objs, M); report(final)
        export(final, a.out)
    if a.inspect:
        inspect('built')
        print('REG', {k: v['kind'] for k, v in REG.items()})
        print('IMAGES', [(i.name, tuple(i.size)) for i in bpy.data.images])
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)

if __name__ == '__main__':
    main()
