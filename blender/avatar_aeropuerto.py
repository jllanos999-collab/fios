"""
Avatar + escenarios de aeropuerto para Blender (5.x).

Genera un .blend con 5 escenas:
  Avatar     - presentación del personaje (rig incluido)
  CheckIn    - mostradores de check-in
  Gate       - puerta de embarque con ventanal y avión afuera
  Rampa      - en tierra, debajo del avión (belt loader, carretón, conos)
  Podcast    - set de podcast con mesa, sillones y micrófonos

Uso:
  blender -b -P avatar_aeropuerto.py -- --out DIR [--render] [--samples N]
  (o con el módulo bpy: python avatar_aeropuerto.py --out DIR --render)
"""
import math
import os
import random
import sys

import bpy  # noqa: E402 (bpy antes que bmesh)
import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- argumentos
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.dirname(os.path.abspath(__file__))
RENDER = "--render" in argv
SAMPLES = 48
RES = (1280, 720)
if "--out" in argv:
    OUT = argv[argv.index("--out") + 1]
if "--samples" in argv:
    SAMPLES = int(argv[argv.index("--samples") + 1])
if "--res" in argv:
    w, h = argv[argv.index("--res") + 1].split("x")
    RES = (int(w), int(h))
os.makedirs(OUT, exist_ok=True)

random.seed(7)
D = bpy.data


# ---------------------------------------------------------------- utilidades
def srgb(c):
    """Convierte un color sRGB (0-1) a lineal."""
    def f(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


_mats = {}


def mat(name, color, rough=0.5, metal=0.0, emit=0.0, emit_color=None,
        transmission=0.0, sss=0.0, alpha=1.0):
    if name in _mats:
        return _mats[name]
    m = D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = srgb(emit_color or color)
        b.inputs["Emission Strength"].default_value = emit
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
        b.inputs["IOR"].default_value = 1.45
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.01
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = srgb(color)
    _mats[name] = m
    return m


def _finish(name, bm, coll, material, smooth, loc=(0, 0, 0)):
    me = D.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    if material:
        me.materials.append(material)
    ob = D.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    return ob


def sphere(coll, name, loc, scale, material, seg=32, rings=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return _finish(name, bm, coll, material, True, loc)


def box(coll, name, loc, size, material, bevel=0.0, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _finish(name, bm, coll, material, False, loc)
    if rot:
        ob.rotation_euler = [math.radians(a) for a in rot]
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = "ANGLE"
        for p in ob.data.polygons:
            p.use_smooth = True
        mod.harden_normals = False
    return ob


def seg(coll, name, p1, p2, r1, r2, material, n=24, caps=True):
    """Cilindro/cono entre dos puntos."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=n,
                          radius1=r1, radius2=r2, depth=d.length)
    ob = _finish(name, bm, coll, material, True, (p1 + p2) / 2)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return ob


def cyl(coll, name, loc, r, depth, material, axis="Z", n=32, scale=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=depth)
    if scale:
        bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    ob = _finish(name, bm, coll, material, True, loc)
    if axis == "X":
        ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90), 0, 0)
    return ob


def add_torus(bm, R, r, mtx, seg_n=14, ring_n=7):
    verts = []
    for i in range(seg_n):
        a = 2 * math.pi * i / seg_n
        row = []
        for j in range(ring_n):
            b = 2 * math.pi * j / ring_n
            p = Vector(((R + r * math.cos(b)) * math.cos(a),
                        (R + r * math.cos(b)) * math.sin(a),
                        r * math.sin(b)))
            row.append(bm.verts.new(mtx @ p))
        verts.append(row)
    for i in range(seg_n):
        for j in range(ring_n):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg_n][j],
                          verts[(i + 1) % seg_n][(j + 1) % ring_n], verts[i][(j + 1) % ring_n]))


def torus(coll, name, loc, R, r, material, rot=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    add_torus(bm, R, r, Matrix.Identity(4), 32, 12)
    ob = _finish(name, bm, coll, material, True, loc)
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.scale = scale
    return ob


def hexa(coll, name, pts, material, smooth=False):
    """Prisma de 8 puntos: 4 de una cara + 4 de la opuesta (mismo orden)."""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in pts]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, coll, material, smooth)


def text(coll, name, body, loc, size, material, extrude=0.005, rot=(90, 0, 0), align="CENTER"):
    cu = D.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = D.objects.new(name, cu)
    ob.data.materials.append(material)
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    coll.objects.link(ob)
    return ob


def subsurf(ob, lv=2):
    m = ob.modifiers.new("Subdiv", "SUBSURF")
    m.levels = lv
    m.render_levels = lv
    return ob


def camera(scene, coll, loc, target, lens=35, name="Camara"):
    cd = D.cameras.new(name)
    cd.lens = lens
    ob = D.objects.new(name, cd)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = ob
    return ob


def light(coll, name, kind, loc, energy, color=(1, 1, 1), size=1.0, target=None, rot=None):
    ld = D.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
    elif kind == "SUN":
        ld.angle = math.radians(1.5)
    else:
        ld.shadow_soft_size = size
    ob = D.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    if target:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if rot:
        ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def new_scene(name):
    sc = D.scenes.new(name)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.unit_settings.system = "METRIC"
    return sc


def world(sc, color=(0.6, 0.65, 0.7), strength=0.6, sky=False, sun_elev=40, sun_rot=120):
    w = D.worlds.new(sc.name + "_Mundo")
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    if sky:
        s = nt.nodes.new("ShaderNodeTexSky")
        try:
            s.sky_type = "MULTIPLE_SCATTERING"
        except TypeError:
            pass
        try:
            s.sun_elevation = math.radians(sun_elev)
            s.sun_rotation = math.radians(sun_rot)
            s.altitude = 50
        except AttributeError:
            pass
        nt.links.new(s.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = strength
    else:
        bg.inputs[0].default_value = srgb(color)
        bg.inputs[1].default_value = strength
    sc.world = w


# ---------------------------------------------------------------- materiales
SKIN = mat("Piel", (0.45, 0.27, 0.18), rough=0.45, sss=0.15)
SKIN_D = mat("Labios", (0.36, 0.2, 0.15), rough=0.4)
HAIR = mat("Pelo", (0.045, 0.03, 0.022), rough=0.7)
EYE_W = mat("Ojo_blanco", (0.92, 0.9, 0.88), rough=0.1)
IRIS = mat("Iris", (0.17, 0.09, 0.05), rough=0.05)
SHIRT = mat("Camisa_celeste", (0.60, 0.73, 0.84), rough=0.75)
SHIRT_D = mat("Camisa_costura", (0.48, 0.6, 0.72), rough=0.75)
PANTS = mat("Pantalon_azul_marino", (0.06, 0.07, 0.11), rough=0.8)
BLACK = mat("Negro", (0.03, 0.03, 0.03), rough=0.35)
LEATHER = mat("Cuero", (0.04, 0.035, 0.03), rough=0.3)
METAL = mat("Metal", (0.8, 0.8, 0.82), rough=0.25, metal=1.0)
GOLD = mat("Dorado", (0.85, 0.68, 0.35), rough=0.25, metal=1.0)
LANYARD = mat("Cinta_azul", (0.08, 0.38, 0.78), rough=0.6)
BADGE = mat("Carnet", (0.96, 0.96, 0.96), rough=0.3)
LOGO = mat("Logo_azul", (0.12, 0.25, 0.62), rough=0.5)
BEADS = mat("Pulsera", (0.08, 0.06, 0.05), rough=0.3)
VEST = mat("Chaleco_reflectivo", (0.80, 0.95, 0.05), rough=0.6, emit=0.15, emit_color=(0.8, 0.95, 0.05))
REFLECT = mat("Cinta_reflectiva", (0.75, 0.76, 0.78), rough=0.15, metal=0.6)
MUFF = mat("Orejeras", (0.9, 0.75, 0.05), rough=0.5)


# ---------------------------------------------------------------- AVATAR
BONES = [
    # nombre, cabeza, cola, padre
    ("root", (0, 0, 0), (0, 0.25, 0), None),
    ("hips", (0, 0, 0.92), (0, 0, 1.05), "root"),
    ("spine", (0, 0, 1.05), (0, 0, 1.48), "hips"),
    ("neck", (0, 0, 1.48), (0, 0, 1.60), "spine"),
    ("head", (0, 0, 1.60), (0, 0, 1.86), "neck"),
    ("upper_arm.L", (0.215, 0, 1.45), (0.255, 0.0, 1.17), "spine"),
    ("forearm.L", (0.255, 0.0, 1.17), (0.275, -0.03, 0.93), "upper_arm.L"),
    ("hand.L", (0.275, -0.03, 0.93), (0.28, -0.035, 0.80), "forearm.L"),
    ("upper_arm.R", (-0.215, 0, 1.45), (-0.255, 0.0, 1.17), "spine"),
    ("forearm.R", (-0.255, 0.0, 1.17), (-0.275, -0.03, 0.93), "upper_arm.R"),
    ("hand.R", (-0.275, -0.03, 0.93), (-0.28, -0.035, 0.80), "forearm.R"),
    ("thigh.L", (0.1, 0, 0.93), (0.1, 0, 0.5), "hips"),
    ("shin.L", (0.1, 0, 0.5), (0.1, 0, 0.09), "thigh.L"),
    ("thigh.R", (-0.1, 0, 0.93), (-0.1, 0, 0.5), "hips"),
    ("shin.R", (-0.1, 0, 0.5), (-0.1, 0, 0.09), "thigh.R"),
]


def build_avatar(coll, tag, vest=False, muffs=False):
    """Construye el avatar en la colección `coll`. Devuelve el objeto Armature."""
    arm_d = D.armatures.new(f"Rig_{tag}")
    arm = D.objects.new(f"Avatar_{tag}", arm_d)
    coll.objects.link(arm)
    arm.show_in_front = True
    # edit bones (requiere modo edición)
    sc = next(s for s in D.scenes if coll.name in [c.name for c in s.collection.children_recursive])
    vl = sc.view_layers[0]
    vl.objects.active = arm
    with bpy.context.temp_override(scene=sc, view_layer=vl, active_object=arm, object=arm,
                                   selected_objects=[arm]):
        bpy.ops.object.mode_set(mode="EDIT")
        for name, h, t, parent in BONES:
            eb = arm_d.edit_bones.new(name)
            eb.head, eb.tail = h, t
            eb.roll = 0
            if parent:
                eb.parent = arm_d.edit_bones[parent]
                eb.use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT")

    parts = []

    def P(ob, bone):
        parts.append((ob, bone))
        return ob

    # --- piernas / pantalón
    for s, side in ((1, "L"), (-1, "R")):
        x = 0.1 * s
        P(seg(coll, f"Muslo.{side}_{tag}", (x, 0, 0.97), (x, 0, 0.5), 0.088, 0.066, PANTS), f"thigh.{side}")
        P(sphere(coll, f"Rodilla.{side}_{tag}", (x, 0, 0.5), (0.066, 0.068, 0.07), PANTS), f"shin.{side}")
        P(seg(coll, f"Pierna.{side}_{tag}", (x, 0, 0.5), (x, 0, 0.1), 0.064, 0.058, PANTS), f"shin.{side}")
        P(seg(coll, f"Basta.{side}_{tag}", (x, 0, 0.16), (x, 0, 0.085), 0.06, 0.062, PANTS), f"shin.{side}")
        sh = P(box(coll, f"Zapato.{side}_{tag}", (x, -0.045, 0.045), (0.105, 0.28, 0.09), LEATHER, bevel=0.035), f"shin.{side}")
        P(box(coll, f"Suela.{side}_{tag}", (x, -0.045, 0.008), (0.11, 0.285, 0.016), BLACK, bevel=0.006), f"shin.{side}")
    P(sphere(coll, f"Cadera_{tag}", (0, 0, 0.97), (0.19, 0.12, 0.13), PANTS), "hips")
    P(cyl(coll, f"Cinturon_{tag}", (0, 0, 1.03), 1.0, 0.045, LEATHER, scale=(0.197, 0.127, 1)), "hips")
    P(box(coll, f"Hebilla_{tag}", (0, -0.128, 1.03), (0.045, 0.01, 0.035), METAL, bevel=0.004), "hips")

    # --- torso / camisa
    torso = P(sphere(coll, f"Torso_{tag}", (0, 0, 1.26), (0.20, 0.128, 0.285), SHIRT), "spine")
    P(sphere(coll, f"Pecho_{tag}", (0, -0.01, 1.36), (0.205, 0.125, 0.15), SHIRT), "spine")
    P(box(coll, f"Tapeta_{tag}", (0, -0.126, 1.24), (0.028, 0.012, 0.42), SHIRT_D, bevel=0.004, rot=(-4, 0, 0)), "spine")
    for i in range(5):
        z = 1.45 - i * 0.095
        yb = -0.124 - 0.006 * (1 - abs(z - 1.3) * 3)
        P(cyl(coll, f"Boton{i}_{tag}", (0, yb - 0.006, z), 0.006, 0.004, BADGE, axis="Y", n=12), "spine")
    if not vest:
        for s, side in ((1, "L"), (-1, "R")):
            x = 0.095 * s
            P(box(coll, f"Bolsillo.{side}_{tag}", (x, -0.124, 1.31), (0.085, 0.012, 0.1), SHIRT, bevel=0.006, rot=(-12, 0, 0)), "spine")
            P(box(coll, f"Solapa.{side}_{tag}", (x, -0.133, 1.355), (0.09, 0.014, 0.035), SHIRT_D, bevel=0.005, rot=(-14, 0, 0)), "spine")
        lg = P(text(coll, f"Logo_{tag}", "Assist Air", (0.095, -0.142, 1.395), 0.018, LOGO, extrude=0.001, rot=(76, 0, 0)), "spine")
    # cuello de la camisa
    P(torus(coll, f"Cuello_camisa_{tag}", (0, -0.005, 1.52), 0.074, 0.02, SHIRT, rot=(-12, 0, 0), scale=(1.15, 1.0, 1.2)), "spine")
    for s in (1, -1):
        P(box(coll, f"Punta_cuello{s}_{tag}", (0.035 * s, -0.085, 1.49), (0.05, 0.01, 0.05), SHIRT, bevel=0.004, rot=(-30, 0, 25 * s)), "spine")
    # hombros + charreteras
    for s, side in ((1, "L"), (-1, "R")):
        P(sphere(coll, f"Hombro.{side}_{tag}", (0.19 * s, 0, 1.43), (0.075, 0.075, 0.07), SHIRT), "spine")
        P(box(coll, f"Charretera.{side}_{tag}", (0.15 * s, 0, 1.495), (0.11, 0.035, 0.008), SHIRT_D, bevel=0.003, rot=(0, -18 * s, 0)), "spine")

    # --- brazos
    for s, side in ((1, "L"), (-1, "R")):
        sh = Vector((0.215 * s, 0, 1.45))
        el = Vector((0.255 * s, 0.0, 1.17))
        wr = Vector((0.275 * s, -0.03, 0.93))
        mid = sh.lerp(el, 0.62)
        P(seg(coll, f"Manga.{side}_{tag}", sh, mid, 0.068, 0.062, SHIRT), f"upper_arm.{side}")
        P(seg(coll, f"Brazo.{side}_{tag}", mid, el, 0.046, 0.042, SKIN), f"upper_arm.{side}")
        P(sphere(coll, f"Codo.{side}_{tag}", el, (0.041, 0.041, 0.041), SKIN), f"forearm.{side}")
        P(seg(coll, f"Antebrazo.{side}_{tag}", el, wr, 0.041, 0.031, SKIN), f"forearm.{side}")
        P(sphere(coll, f"Mano.{side}_{tag}", wr + Vector((0.004 * s, -0.003, -0.07)), (0.022, 0.043, 0.065), SKIN), f"hand.{side}")
        P(seg(coll, f"Pulgar.{side}_{tag}", wr + Vector((0, -0.03, -0.02)), wr + Vector((-0.002 * s, -0.05, -0.07)), 0.011, 0.009, SKIN), f"hand.{side}")
    # pulsera de cuentas (muñeca izquierda) y anillo
    bm = bmesh.new()
    wr = Vector((0.275, -0.03, 0.945))
    for i in range(18):
        a = 2 * math.pi * i / 18
        c = wr + Vector((0.035 * math.cos(a), 0.035 * math.sin(a), 0))
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0075,
                                  matrix=Matrix.Translation(c))
    P(_finish(f"Pulsera_{tag}", bm, coll, BEADS, True), "forearm.L")
    P(torus(coll, f"Anillo_{tag}", (-0.282, -0.04, 0.83), 0.011, 0.004, GOLD, rot=(0, 0, 0)), "hand.R")

    # --- cuello y cabeza
    P(seg(coll, f"Cuello_{tag}", (0, 0, 1.47), (0, 0.005, 1.63), 0.064, 0.058, SKIN), "neck")
    HC = Vector((0, 0.0, 1.705))
    # cabeza: piezas fusionadas con Remesh + Smooth para una cara orgánica
    bm = bmesh.new()
    def blob(c, sc_):
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0,
                                  matrix=Matrix.Translation(HC + Vector(c)) @ Matrix.Diagonal((*sc_, 1)))
    blob((0, 0, 0), (0.09, 0.105, 0.118))                 # cráneo
    blob((0, -0.03, -0.065), (0.07, 0.07, 0.06))          # mandíbula
    blob((0, -0.078, -0.095), (0.028, 0.022, 0.022))      # mentón
    blob((0, -0.078, -0.058), (0.035, 0.022, 0.025))      # boca
    blob((0, -0.088, 0.026), (0.07, 0.02, 0.014))         # arco de cejas
    for s in (1, -1):
        blob((0.044 * s, -0.06, -0.03), (0.027, 0.021, 0.025))   # mejillas
        blob((0.09 * s, 0.005, -0.005), (0.012, 0.022, 0.032))    # orejas
        blob((0.014 * s, -0.102, -0.031), (0.011, 0.01, 0.009))   # aletas nariz
    blob((0, -0.1, -0.004), (0.011, 0.012, 0.02))         # puente nariz
    blob((0, -0.111, -0.027), (0.017, 0.014, 0.013))      # punta nariz
    head = _finish(f"Cabeza_{tag}", bm, coll, SKIN, True)
    rm = head.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.0028
    sm = head.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.9
    sm.iterations = 6
    P(head, "head")
    for s in (1, -1):
        e = HC + Vector((0.034 * s, -0.086, 0.008))
        P(sphere(coll, f"Ojo{s}_{tag}", e, (0.0155, 0.012, 0.0135), EYE_W), "head")
        P(sphere(coll, f"Iris{s}_{tag}", e + Vector((0, -0.0095, -0.001)), (0.0085, 0.004, 0.0085), IRIS), "head")
        P(box(coll, f"Parpado{s}_{tag}", e + Vector((0, -0.003, 0.0128)), (0.034, 0.013, 0.006), SKIN, bevel=0.003, rot=(-12, 0, 0)), "head")
        P(box(coll, f"Ceja{s}_{tag}", HC + Vector((0.036 * s, -0.104, 0.031)), (0.036, 0.008, 0.0065), HAIR, bevel=0.003, rot=(0, 7 * s, 0)), "head")
    P(sphere(coll, f"Labio_sup_{tag}", HC + Vector((0, -0.097, -0.057)), (0.018, 0.0055, 0.0045), SKIN_D), "head")
    P(sphere(coll, f"Labio_inf_{tag}", HC + Vector((0, -0.095, -0.066)), (0.016, 0.0055, 0.0052), SKIN_D), "head")
    P(box(coll, f"Bigote_{tag}", HC + Vector((0, -0.105, -0.047)), (0.034, 0.006, 0.004), HAIR, bevel=0.003), "head")

    # pelo rizado: gorro + rizos (toros) en un solo mesh
    P(sphere(coll, f"Pelo_base_{tag}", HC + Vector((0, 0.008, 0.022)), (0.097, 0.11, 0.118), HAIR, seg=48, rings=24), "head")
    bm = bmesh.new()
    rad = Vector((0.097, 0.112, 0.122))
    count = 0
    while count < 700:
        v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        front = v.y < -0.45
        side = abs(v.x) > 0.6
        if front and v.z < 0.3:
            continue
        if side and v.z < 0.05:
            continue
        if v.z < -0.5:
            continue
        if not front and not side and v.y > 0 and v.z < -0.5:
            continue
        lift = 1.06 + 0.22 * max(0.0, v.z) + random.uniform(0, 0.06)
        p = HC + Vector((v.x * rad.x, v.y * rad.y, v.z * rad.z)) * lift + Vector((0, 0.008, 0.02))
        rot = Matrix.Rotation(random.uniform(0, 6.28), 4, Vector((random.random(), random.random(), random.random())).normalized())
        R = random.uniform(0.011, 0.018)
        add_torus(bm, R, R * 0.5, Matrix.Translation(p) @ rot)
        count += 1
    # flequillo rizado sobre la frente
    for i in range(55):
        x = random.uniform(-0.075, 0.075)
        z = random.uniform(0.045, 0.09) - 0.1 * (x * x) * 4
        p = HC + Vector((x, -0.108 + 0.15 * x * x * 4 - random.uniform(0, 0.01), z))
        rot = Matrix.Rotation(random.uniform(0, 6.28), 4, Vector((random.random(), random.random(), random.random())).normalized())
        R = random.uniform(0.012, 0.018)
        add_torus(bm, R, R * 0.45, Matrix.Translation(p) @ rot)
    P(_finish(f"Pelo_rizos_{tag}", bm, coll, HAIR, True), "head")

    # --- cinta y carnet
    lan_off = -0.03 if vest else 0.0
    pts = [Vector((0.05, -0.055, 1.53)), Vector((0.04, -0.142 + lan_off, 1.40)), Vector((0.012, -0.152 + lan_off, 1.15))]
    pts2 = [Vector((-0.05, -0.055, 1.53)), Vector((-0.02, -0.142 + lan_off, 1.40)), Vector((0.0, -0.152 + lan_off, 1.15))]
    for k, pl in enumerate((pts, pts2)):
        for i in range(2):
            P(seg(coll, f"Cinta{k}{i}_{tag}", pl[i], pl[i + 1], 0.007, 0.007, LANYARD, n=8), "spine")
    P(box(coll, f"Carnet_{tag}", (0.006, -0.158 + lan_off, 1.09), (0.058, 0.006, 0.085), BADGE, bevel=0.004), "spine")
    P(box(coll, f"Carnet_franja_{tag}", (0.006, -0.162 + lan_off, 1.115), (0.058, 0.002, 0.02), LANYARD), "spine")
    P(box(coll, f"Carnet_foto_{tag}", (-0.008, -0.162 + lan_off, 1.08), (0.018, 0.002, 0.024), LOGO), "spine")

    # --- chaleco reflectivo + orejeras (rampa)
    if vest:
        P(sphere(coll, f"Chaleco_{tag}", (0, 0, 1.27), (0.215, 0.146, 0.235), VEST), "spine")
        for z in (1.17, 1.30):
            P(cyl(coll, f"Reflectivo{z}_{tag}", (0, 0, z), 1.0, 0.035, REFLECT, scale=(0.219, 0.15, 1)), "spine")
    if muffs:
        P(torus(coll, f"Diadema_{tag}", HC + Vector((0, 0.005, 0.02)), 0.135, 0.009, BLACK, rot=(90, 0, 90), scale=(1, 0.85, 1.05)), "head")
        for s in (1, -1):
            P(cyl(coll, f"Orejera{s}_{tag}", HC + Vector((0.11 * s, 0.005, -0.005)), 0.042, 0.045, MUFF, axis="X"), "head")

    # --- emparentar al rig (bone parenting con inversa de reposo)
    for ob, bname in parts:
        bone = arm_d.bones[bname]
        mb = ob.matrix_basis.copy()
        ob.parent = arm
        ob.parent_type = "BONE"
        ob.parent_bone = bname
        ob.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
        ob.matrix_basis = mb
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


def pose_rot(arm, bname, axis, deg):
    """Rota un hueso alrededor de un eje del espacio del rig (en reposo)."""
    bone = arm.data.bones[bname]
    R = Matrix.Rotation(math.radians(deg), 3, axis)
    B = bone.matrix_local.to_3x3()
    arm.pose.bones[bname].rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()


def pose_relaxed(arm):
    pose_rot(arm, "upper_arm.L", "Y", -4)
    pose_rot(arm, "upper_arm.R", "Y", 4)
    pose_rot(arm, "forearm.L", "X", -12)
    pose_rot(arm, "forearm.R", "X", -12)


def pose_seated(arm, seat_z=0.47):
    for s in "LR":
        pose_rot(arm, f"thigh.{s}", "X", -88)
        pose_rot(arm, f"shin.{s}", "X", 82)
    pose_rot(arm, "thigh.L", "Z", 6)
    pose_rot(arm, "thigh.R", "Z", -6)
    pose_rot(arm, "spine", "X", 6)
    pose_rot(arm, "upper_arm.L", "X", -28)
    pose_rot(arm, "upper_arm.R", "X", -28)
    pose_rot(arm, "forearm.L", "X", -62)
    pose_rot(arm, "forearm.R", "X", -62)
    pose_rot(arm, "head", "Z", 8)
    arm.location.z += seat_z - 0.93


def place(arm, x, y, z=0.0, rot_z=0.0):
    arm.location = (x, y, arm.location.z + z)
    arm.rotation_euler = (0, 0, math.radians(rot_z))


# ---------------------------------------------------------------- props
def suitcase(coll, name, loc, size, color, rot_z=0):
    m = mat(f"Maleta_{name}", color, rough=0.35)
    b = box(coll, name, loc, size, m, bevel=0.03)
    b.rotation_euler.z = math.radians(rot_z)
    hb = box(coll, name + "_manija", (0, 0, size[2] / 2 + 0.025), (size[0] * 0.35, 0.02, 0.025), BLACK, bevel=0.008)
    hb.parent = b
    for sx in (-1, 1):
        w = cyl(coll, name + f"_rueda{sx}", (sx * size[0] * 0.38, size[1] * 0.3, -size[2] / 2 - 0.02), 0.025, 0.02, BLACK, axis="X")
        w.parent = b
    return b


def airplane(coll, origin=(0, 0, 0), cargo_open=False):
    """Avión de pasillo único genérico (sin aerolínea real). Eje del fuselaje en X."""
    WHITE = mat("Avion_blanco", (0.93, 0.94, 0.95), rough=0.25)
    BLUE = mat("Avion_azul", (0.08, 0.22, 0.55), rough=0.3)
    GREY = mat("Avion_gris", (0.55, 0.57, 0.6), rough=0.4, metal=0.5)
    DARK = mat("Avion_ventanas", (0.02, 0.03, 0.05), rough=0.05)
    TIRE = mat("Neumatico", (0.02, 0.02, 0.02), rough=0.8)
    o = Vector(origin)
    zc = 3.2
    fus = seg(coll, "Fuselaje", o + Vector((-14, 0, zc)), o + Vector((12, 0, zc)), 2.0, 2.0, WHITE, n=48, caps=False)
    sphere(coll, "Nariz", o + Vector((12, 0, zc - 0.15)), (5.0, 2.0, 1.95), WHITE, seg=48, rings=24)
    tail = seg(coll, "Cola", o + Vector((-14, 0, zc)), o + Vector((-23, 0, zc + 1.2)), 2.0, 0.35, WHITE, n=48)
    # franja azul inferior
    seg(coll, "Franja", o + Vector((-14, 0, zc - 0.55)), o + Vector((12, 0, zc - 0.55)), 2.012, 2.012, BLUE, n=48, caps=False).scale = (1, 1, 0.08)
    # ventanas de cabina
    for s in (1, -1):
        hexa(coll, f"Cabina{s}", [
            o + Vector((14.4, 0.95 * s, zc + 0.75)), o + Vector((15.4, 0.55 * s, zc + 0.62)),
            o + Vector((15.35, 0.55 * s, zc + 0.95)), o + Vector((14.35, 0.98 * s, zc + 1.12)),
            o + Vector((14.4, 1.12 * s, zc + 0.75)), o + Vector((15.4, 0.70 * s, zc + 0.62)),
            o + Vector((15.35, 0.70 * s, zc + 0.95)), o + Vector((14.35, 1.13 * s, zc + 1.12))], DARK)
    # ventanillas de pasajeros (un mesh)
    bm = bmesh.new()
    for s in (1, -1):
        for i in range(44):
            x = -12.5 + i * 0.53
            if 9.4 < x < 10.5:
                continue
            m = Matrix.Translation(o + Vector((x, 1.96 * s, zc + 0.35))) @ Matrix.Rotation(math.radians(90), 4, "X")
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.15, radius2=0.15, depth=0.12,
                                  matrix=m @ Matrix.Diagonal((0.75, 1.0, 1.0, 1.0)))
    _finish("Ventanillas", bm, coll, DARK, True)
    # puertas
    for s in (1, -1):
        box(coll, f"Puerta_del{s}", o + Vector((10.0, 1.99 * s, zc + 0.05)), (0.85, 0.04, 1.85), GREY, bevel=0.1)
        box(coll, f"Puerta_tras{s}", o + Vector((-13.2, 1.99 * s, zc + 0.05)), (0.75, 0.04, 1.75), GREY, bevel=0.1)
    # alas
    for s in (1, -1):
        hexa(coll, f"Ala{s}", [
            o + Vector((4.5, 1.6 * s, 1.85)), o + Vector((-2.5, 1.6 * s, 1.85)),
            o + Vector((-8.8, 17 * s, 2.95)), o + Vector((-6.6, 17 * s, 2.95)),
            o + Vector((4.5, 1.6 * s, 2.35)), o + Vector((-2.5, 1.6 * s, 2.45)),
            o + Vector((-8.8, 17 * s, 3.05)), o + Vector((-6.6, 17 * s, 3.08))], WHITE)
        hexa(coll, f"Winglet{s}", [
            o + Vector((-6.6, 17 * s, 3.0)), o + Vector((-8.8, 17 * s, 3.0)),
            o + Vector((-9.6, 17.3 * s, 5.0)), o + Vector((-8.7, 17.3 * s, 5.0)),
            o + Vector((-6.6, 17.12 * s, 3.0)), o + Vector((-8.8, 17.12 * s, 3.0)),
            o + Vector((-9.6, 17.38 * s, 5.0)), o + Vector((-8.7, 17.38 * s, 5.0))], BLUE)
        # motores
        y = 5.8 * s
        seg(coll, f"Motor{s}", o + Vector((6.8, y, 1.45)), o + Vector((2.2, y, 1.45)), 1.02, 0.85, BLUE, n=40)
        seg(coll, f"Escape{s}", o + Vector((2.3, y, 1.45)), o + Vector((1.0, y, 1.45)), 0.6, 0.35, GREY, n=32)
        cyl(coll, f"Toma{s}", o + Vector((6.82, y, 1.45)), 0.9, 0.02, mat("Toma_oscura", (0.05, 0.05, 0.06), rough=0.3), axis="X")
        torus(coll, f"Labio{s}", o + Vector((6.8, y, 1.45)), 0.96, 0.07, GREY, rot=(0, 90, 0))
        cyl(coll, f"Spinner{s}", o + Vector((6.6, y, 1.45)), 0.18, 0.3, GREY, axis="X")
        box(coll, f"Pilon{s}", o + Vector((3.6, y, 2.3)), (4.0, 0.25, 0.8), WHITE, bevel=0.08)
        # tren principal
        gy = 3.6 * s
        seg(coll, f"Tren{s}", o + Vector((-1.2, gy, 2.0)), o + Vector((-1.2, gy, 0.55)), 0.13, 0.11, GREY)
        for dy in (-0.35, 0.35):
            cyl(coll, f"Rueda{s}{dy}", o + Vector((-1.2, gy + dy, 0.57)), 0.57, 0.36, TIRE, axis="Y")
            cyl(coll, f"Rin{s}{dy}", o + Vector((-1.2, gy + dy * 1.03, 0.57)), 0.3, 0.37, GREY, axis="Y")
    # estabilizadores
    for s in (1, -1):
        hexa(coll, f"Estab{s}", [
            o + Vector((-18.3, 0.6 * s, 4.15)), o + Vector((-21.6, 0.6 * s, 4.15)),
            o + Vector((-23.3, 6.3 * s, 4.65)), o + Vector((-22.0, 6.3 * s, 4.65)),
            o + Vector((-18.3, 0.6 * s, 4.45)), o + Vector((-21.6, 0.6 * s, 4.45)),
            o + Vector((-23.3, 6.3 * s, 4.72)), o + Vector((-22.0, 6.3 * s, 4.72))], WHITE)
    hexa(coll, "Deriva", [
        o + Vector((-15.2, -0.18, 4.9)), o + Vector((-21.8, -0.18, 4.9)),
        o + Vector((-23.6, -0.08, 11.0)), o + Vector((-21.3, -0.08, 11.0)),
        o + Vector((-15.2, 0.18, 4.9)), o + Vector((-21.8, 0.18, 4.9)),
        o + Vector((-23.6, 0.08, 11.0)), o + Vector((-21.3, 0.08, 11.0))], BLUE)
    # tren de nariz
    seg(coll, "Tren_nariz", o + Vector((10.3, 0, 1.4)), o + Vector((10.3, 0, 0.38)), 0.09, 0.08, GREY)
    for dy in (-0.22, 0.22):
        cyl(coll, f"Rueda_nariz{dy}", o + Vector((10.3, dy, 0.37)), 0.37, 0.24, TIRE, axis="Y")
    # bodega abierta (lado -Y)
    if cargo_open:
        box(coll, "Bodega_hueco", o + Vector((8.6, -1.62, 1.85)), (1.8, 0.8, 1.2), mat("Bodega_int", (0.15, 0.15, 0.16), rough=0.9))
        d = box(coll, "Bodega_puerta", o + Vector((8.6, -1.95, 2.85)), (1.8, 0.06, 1.2), WHITE, bevel=0.05)
        d.rotation_euler.x = math.radians(-65)
    return fus


def cone_traffic(coll, name, loc):
    OR = mat("Cono_naranja", (0.95, 0.35, 0.05), rough=0.5)
    WH = mat("Cono_blanco", (0.95, 0.95, 0.95), rough=0.3)
    x, y = loc
    box(coll, name + "_base", (x, y, 0.015), (0.38, 0.38, 0.03), OR, bevel=0.02)
    seg(coll, name, (x, y, 0.03), (x, y, 0.72), 0.15, 0.03, OR)
    seg(coll, name + "_banda", (x, y, 0.38), (x, y, 0.5), 0.088, 0.072, WH, caps=False).scale = (1.02, 1.02, 1)


def plant(coll, name, loc, h=1.0):
    POT = mat("Maceta", (0.85, 0.82, 0.76), rough=0.6)
    LEAF = mat("Hoja", (0.12, 0.38, 0.14), rough=0.5)
    x, y = loc
    seg(coll, name + "_maceta", (x, y, 0), (x, y, 0.4), 0.16, 0.2, POT)
    bm = bmesh.new()
    for i in range(22):
        a = random.uniform(0, 6.28)
        t = random.uniform(0.2, 1)
        p = Vector((x + math.cos(a) * 0.25 * t, y + math.sin(a) * 0.25 * t, 0.4 + h * (0.3 + 0.7 * random.random())))
        m = Matrix.Translation(p) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(random.uniform(0.3, 1.0), 4, "X") @ Matrix.Diagonal((0.06, 0.2, 0.01, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0, matrix=m)
    _finish(name, bm, coll, LEAF, True)


# ================================================================ ESCENAS
base = bpy.context.scene
for ob in list(base.objects):
    D.objects.remove(ob)


# ---------------------------------------------------------------- 1. Avatar
sc = base
sc.name = "Avatar"
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (900, 1200)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
world(sc, (0.75, 0.8, 0.88), 0.5)
c = D.collections.new("Avatar_Presentacion")
sc.collection.children.link(c)
STUDIO = mat("Estudio_fondo", (0.82, 0.86, 0.92), rough=0.6)
cyl(c, "Plataforma", (0, 0, -0.03), 0.6, 0.06, mat("Plataforma", (0.2, 0.3, 0.5), rough=0.3))
bg = box(c, "Fondo", (0, 6, 0), (30, 0.1, 30), STUDIO)
box(c, "Piso", (0, 0, -0.07), (30, 30, 0.02), STUDIO)
a = build_avatar(c, "Principal")
pose_relaxed(a)
place(a, 0, 0, rot_z=-18)
camera(sc, c, (0.6, -4.2, 1.25), (0, 0, 0.98), lens=45)
light(c, "Key", "AREA", (-2.0, -2.5, 3.0), 600, size=2.0, target=(0, 0, 1.2))
light(c, "Fill", "AREA", (2.5, -2.0, 1.5), 180, (0.85, 0.9, 1.0), size=2.0, target=(0, 0, 1.2))
light(c, "Rim", "AREA", (0.5, 2.5, 2.8), 400, (1.0, 0.92, 0.8), size=1.5, target=(0, 0, 1.4))
text(c, "Titulo", "AVATAR", (-1.6, 3.5, 2.4), 0.5, mat("Titulo", (0.15, 0.3, 0.6), rough=0.4), extrude=0.03)


# ---------------------------------------------------------------- 2. Check-in
sc = new_scene("CheckIn")
world(sc, (0.7, 0.72, 0.75), 0.35)
c = D.collections.new("CheckIn_Escenario")
sc.collection.children.link(c)
FLOOR = mat("Piso_terrazo", (0.86, 0.84, 0.8), rough=0.18)
WALL = mat("Pared", (0.88, 0.89, 0.9), rough=0.7)
WOOD = mat("Madera_clara", (0.72, 0.55, 0.38), rough=0.5)
DESK = mat("Mostrador", (0.94, 0.94, 0.95), rough=0.3)
DESK_B = mat("Mostrador_azul", (0.08, 0.27, 0.6), rough=0.35)
SIGN = mat("Letrero", (0.05, 0.1, 0.22), rough=0.4)
SIGN_T = mat("Letrero_texto", (1, 1, 1), emit=6.0)
SIGN_Y = mat("Letrero_amarillo", (1.0, 0.8, 0.1), emit=6.0)
SCREEN = mat("Pantalla", (0.3, 0.6, 1.0), emit=2.0, rough=0.1)
LIGHTS = mat("Luz_techo", (1.0, 0.97, 0.9), emit=8.0)
BELT = mat("Banda", (0.04, 0.04, 0.045), rough=0.6)
box(c, "Piso", (0, 0, -0.05), (40, 30, 0.1), FLOOR)
for i in range(-10, 11):
    box(c, f"Junta{i}", (i * 1.2, 0, 0.001), (0.01, 30, 0.002), mat("Junta", (0.7, 0.68, 0.64), rough=0.4))
box(c, "Pared_fondo", (0, 4.2, 3), (40, 0.2, 6), WALL)
box(c, "Pared_madera", (0, 4.08, 3.2), (40, 0.05, 1.6), WOOD)
box(c, "Techo", (0, 0, 6), (40, 30, 0.1), WALL)
for i in range(-4, 5):
    box(c, f"Lampara{i}", (i * 3.2, -1, 5.93), (0.25, 14, 0.04), LIGHTS)
text(c, "Salidas", "SALIDAS  ·  DEPARTURES", (0, 4.05, 4.6), 0.5, SIGN_T, extrude=0.02)
for k, x in enumerate((-3.4, 0.0, 3.4)):
    n = k + 1
    box(c, f"Mostrador{n}", (x, 1.15, 0.52), (1.9, 0.75, 1.04), DESK, bevel=0.03)
    box(c, f"Mostrador_franja{n}", (x, 0.77, 0.45), (1.9, 0.02, 0.18), DESK_B)
    box(c, f"Mostrador_top{n}", (x, 0.85, 1.1), (2.0, 0.4, 0.05), mat("Granito", (0.15, 0.15, 0.17), rough=0.15), bevel=0.01)
    box(c, f"Monitor{n}", (x - 0.35, 1.35, 1.32), (0.5, 0.04, 0.32), BLACK, bevel=0.01, rot=(-10, 0, 180))
    seg(c, f"Monitor_pie{n}", (x - 0.35, 1.38, 1.05), (x - 0.35, 1.38, 1.2), 0.02, 0.02, METAL)
    box(c, f"Impresora{n}", (x + 0.55, 1.25, 1.1), (0.3, 0.3, 0.12), mat("Impresora", (0.3, 0.3, 0.32), rough=0.5), bevel=0.02)
    # letrero colgante
    box(c, f"Letrero{n}", (x, 1.0, 2.75), (1.6, 0.08, 0.45), SIGN, bevel=0.02)
    text(c, f"Letrero_txt{n}", f"CHECK-IN  {n}", (x, 0.955, 2.75), 0.22, SIGN_T, extrude=0.003)
    for sx in (-0.6, 0.6):
        seg(c, f"Cable{n}{sx}", (x + sx, 1.0, 2.97), (x + sx, 1.0, 6), 0.004, 0.004, METAL)
    box(c, f"Pantalla_vuelo{n}", (x, 3.9, 2.2), (1.2, 0.06, 0.7), SCREEN, bevel=0.01)
    text(c, f"Pantalla_txt{n}", ["SDQ → MIA", "SDQ → MAD", "SDQ → JFK"][k], (x, 3.86, 2.2), 0.16, SIGN_Y, extrude=0.002)
# balanzas / bandas de equipaje entre mostradores
for x in (-1.7, 1.7):
    box(c, f"Balanza{x}", (x, 1.0, 0.22), (0.9, 0.95, 0.44), DESK, bevel=0.02)
    box(c, f"Balanza_banda{x}", (x, 1.0, 0.45), (0.82, 0.9, 0.03), BELT)
    box(c, f"Balanza_panel{x}", (x, 1.5, 0.9), (0.9, 0.05, 0.9), DESK, bevel=0.02)
    box(c, f"Balanza_display{x}", (x, 0.6, 0.6), (0.25, 0.05, 0.12), mat("LCD", (0.2, 1.0, 0.4), emit=3.0))
# filas (postes con cinta)
for i, x in enumerate((-4.5, -2.5, -0.5, 1.5, 3.5)):
    for y in (-1.2, -2.6):
        cyl(c, f"Poste_base{i}{y}", (x, y, 0.01), 0.17, 0.02, METAL)
        seg(c, f"Poste{i}{y}", (x, y, 0.02), (x, y, 0.98), 0.025, 0.025, METAL)
        if i < 4:
            box(c, f"Cinta_fila{i}{y}", (x + 1.0, y, 0.92), (2.0, 0.008, 0.05), DESK_B)
# maletas y personaje
suitcase(c, "Maleta1", (1.2, 0.2, 0.36), (0.42, 0.26, 0.62), (0.75, 0.12, 0.12), rot_z=20)
suitcase(c, "Maleta2", (-2.4, -0.3, 0.3), (0.38, 0.24, 0.52), (0.1, 0.1, 0.12), rot_z=-10)
suitcase(c, "Maleta3", (-1.7, 1.0, 0.62), (0.7, 0.3, 0.3), (0.15, 0.4, 0.55), rot_z=90)
plant(c, "Planta_ci", (-6.5, 3.4), 1.2)
plant(c, "Planta_ci2", (6.5, 3.4), 1.2)
a = build_avatar(c, "CheckIn")
pose_relaxed(a)
place(a, 0.15, 1.75, rot_z=8)
camera(sc, c, (1.9, -3.9, 1.7), (0.0, 1.3, 1.4), lens=30)
light(c, "Techo_area", "AREA", (0, 0, 5.8), 2500, (1.0, 0.97, 0.92), size=10)
light(c, "Key_ci", "AREA", (2.5, -2.5, 3.2), 500, size=2.5, target=(0, 1.7, 1.4))


# ---------------------------------------------------------------- 3. Gate
sc = new_scene("Gate")
world(sc, strength=0.3, sky=True, sun_elev=35, sun_rot=200)
c = D.collections.new("Gate_Escenario")
sc.collection.children.link(c)
CARPET = mat("Alfombra", (0.28, 0.32, 0.4), rough=0.95)
GLASS = mat("Vidrio", (0.85, 0.92, 0.95), rough=0.02, transmission=1.0)
FRAME = mat("Marco", (0.3, 0.32, 0.35), rough=0.3, metal=0.7)
SEAT = mat("Asiento", (0.1, 0.11, 0.13), rough=0.4)
SEAT_FRAME = mat("Asiento_metal", (0.7, 0.72, 0.75), rough=0.3, metal=1.0)
TARMAC = mat("Asfalto", (0.33, 0.33, 0.34), rough=0.85)
GREEN = mat("Verde_LED", (0.2, 1.0, 0.4), emit=6.0)
box(c, "Alfombra", (0, -2, -0.05), (30, 16, 0.1), CARPET)
box(c, "Plataforma_ext", (0, 60, -6.0), (400, 100, 0.1), TARMAC)
box(c, "Techo", (0, -2, 5.5), (30, 16, 0.1), WALL)
box(c, "Pared_lat", (-12, -2, 2.75), (0.2, 16, 5.5), WALL)
box(c, "Pared_tras", (0, -10, 2.75), (30, 0.2, 5.5), WALL)
for i in range(-3, 4):
    box(c, f"Lampara{i}", (i * 3.5, -2, 5.43), (0.2, 12, 0.04), LIGHTS)
# ventanal
box(c, "Vidrio", (0, 6, 2.75), (30, 0.03, 5.5), GLASS)
for i in range(-7, 8):
    box(c, f"Montante{i}", (i * 2.0, 6, 2.75), (0.08, 0.15, 5.5), FRAME)
for z in (0.35, 3.6, 5.45):
    box(c, f"Travesano{z}", (0, 6, z), (30, 0.15, 0.08), FRAME)
box(c, "Zocalo", (0, 6, 0.15), (30, 0.3, 0.3), FRAME)
# avión afuera (más abajo, el gate está en segundo piso)
pl = D.collections.new("Gate_Avion")
sc.collection.children.link(pl)
airplane(pl)
pl_empty = D.objects.new("Avion_Gate_Control", None)
pl.objects.link(pl_empty)
for ob in list(pl.objects):
    if ob.parent is None and ob is not pl_empty:
        ob.parent = pl_empty
pl_empty.location = (6, 26, -6.0)
pl_empty.rotation_euler.z = math.radians(-70)
# manga (jet bridge)
box(c, "Manga", (6.5, 12, 2.3), (3.0, 12, 2.8), mat("Manga", (0.75, 0.77, 0.8), rough=0.4, metal=0.3))
box(c, "Puerta_manga", (6.5, 5.9, 1.3), (2.0, 0.2, 2.6), mat("Puerta_gris", (0.4, 0.42, 0.45), rough=0.3))
box(c, "Marco_puerta", (6.5, 5.85, 2.75), (2.4, 0.25, 0.3), SIGN)
text(c, "Puerta_txt", "A5", (6.5, 5.71, 2.75), 0.22, SIGN_Y, extrude=0.003)
# podio
box(c, "Podio", (2.5, 3.6, 0.55), (2.2, 0.7, 1.1), DESK, bevel=0.03)
box(c, "Podio_frente", (2.5, 3.24, 0.55), (2.2, 0.02, 0.5), DESK_B)
box(c, "Podio_top", (2.5, 3.5, 1.12), (2.3, 0.8, 0.05), mat("Granito", (0.15, 0.15, 0.17)), bevel=0.01)
box(c, "Monitor_gate", (2.1, 3.8, 1.33), (0.5, 0.04, 0.32), BLACK, bevel=0.01, rot=(-10, 0, 180))
box(c, "Lector_pase", (3.6, 3.0, 1.0), (0.25, 0.25, 1.0), DESK, bevel=0.03)
box(c, "Lector_luz", (3.6, 3.0, 1.505), (0.2, 0.2, 0.01), GREEN)
# pantalla de puerta
seg(c, "Pantalla_poste", (2.5, 4.3, 0), (2.5, 4.3, 2.2), 0.06, 0.06, FRAME)
box(c, "Pantalla_gate", (2.5, 4.3, 2.8), (2.2, 0.12, 1.2), SIGN, bevel=0.03)
text(c, "Gate_txt", "GATE A5", (2.5, 4.23, 3.08), 0.36, SIGN_T, extrude=0.003)
text(c, "Gate_vuelo", "SDQ → MIA   10:45", (2.5, 4.23, 2.7), 0.16, SIGN_Y, extrude=0.002)
text(c, "Gate_estado", "ABORDANDO · BOARDING", (2.5, 4.23, 2.42), 0.13, GREEN, extrude=0.002)


def seat_row(coll, name, x0, y, n, facing=1):
    for i in range(n):
        x = x0 + i * 0.62
        box(coll, f"{name}_asiento{i}", (x, y, 0.46), (0.52, 0.5, 0.07), SEAT, bevel=0.025)
        b = box(coll, f"{name}_respaldo{i}", (x, y + 0.27 * facing, 0.76), (0.52, 0.07, 0.55), SEAT, bevel=0.025)
        b.rotation_euler.x = math.radians(-10 * facing)
        box(coll, f"{name}_brazo{i}", (x - 0.31, y, 0.63), (0.05, 0.45, 0.04), SEAT_FRAME, bevel=0.01)
    box(coll, f"{name}_brazo_fin", (x0 + (n - 1) * 0.62 + 0.31, y, 0.63), (0.05, 0.45, 0.04), SEAT_FRAME, bevel=0.01)
    box(coll, f"{name}_viga", (x0 + (n - 1) * 0.31, y + 0.05 * facing, 0.36), ((n - 1) * 0.62 + 0.4, 0.08, 0.08), SEAT_FRAME)
    for xx in (x0, x0 + (n - 1) * 0.62):
        box(coll, f"{name}_pata{xx}", (xx, y, 0.18), (0.06, 0.45, 0.36), SEAT_FRAME)


seat_row(c, "FilaA", -7.5, 0.4, 8, facing=-1)
seat_row(c, "FilaB", -7.5, -0.8, 8, facing=1)
seat_row(c, "FilaC", -7.5, -3.2, 8, facing=-1)
seat_row(c, "FilaD", -7.5, -4.4, 8, facing=1)
suitcase(c, "Maleta_g1", (-5.2, 1.2, 0.3), (0.38, 0.24, 0.52), (0.55, 0.12, 0.45), rot_z=15)
suitcase(c, "Maleta_g2", (-2.9, -2.0, 0.3), (0.38, 0.24, 0.52), (0.9, 0.7, 0.15), rot_z=-30)
plant(c, "Planta_g", (-10.8, 4.8), 1.3)
a = build_avatar(c, "Gate")
pose_relaxed(a)
place(a, 0.9, 2.4, rot_z=-30)
camera(sc, c, (-4.8, -6.8, 1.8), (1.2, 2.6, 1.6), lens=28)
light(c, "Sol_gate", "SUN", (0, 0, 20), 2.5, (1.0, 0.95, 0.88), rot=(55, 0, 160))
light(c, "Techo_gate", "AREA", (-2, -2, 5.3), 1800, (1.0, 0.97, 0.92), size=10)
light(c, "Key_gate", "AREA", (-1.5, -1.5, 3.0), 400, size=2.5, target=(0.9, 2.4, 1.4))


# ---------------------------------------------------------------- 4. Rampa
sc = new_scene("Rampa")
world(sc, strength=0.22, sky=True, sun_elev=50, sun_rot=60)
c = D.collections.new("Rampa_Escenario")
sc.collection.children.link(c)
CONC = mat("Concreto_rampa", (0.52, 0.52, 0.5), rough=0.85)
PAINT_Y = mat("Pintura_amarilla", (0.95, 0.75, 0.05), rough=0.6)
PAINT_W = mat("Pintura_blanca", (0.92, 0.92, 0.9), rough=0.6)
PAINT_R = mat("Pintura_roja", (0.8, 0.1, 0.08), rough=0.6)
GSE = mat("Equipo_tierra", (0.95, 0.65, 0.05), rough=0.45)
GSE_W = mat("Equipo_blanco", (0.9, 0.9, 0.88), rough=0.45)
RUB = mat("Goma", (0.03, 0.03, 0.03), rough=0.8)
box(c, "Plataforma", (0, 0, -0.05), (300, 300, 0.1), CONC)
for i in range(-20, 21):
    box(c, f"Losa_x{i}", (i * 5.0, 0, 0.001), (0.03, 300, 0.002), mat("Junta_losa", (0.3, 0.3, 0.3), rough=0.9))
    box(c, f"Losa_y{i}", (0, i * 5.0, 0.001), (300, 0.03, 0.002), mat("Junta_losa", (0.3, 0.3, 0.3), rough=0.9))
box(c, "Linea_central", (0, 0, 0.003), (120, 0.18, 0.004), PAINT_Y)
box(c, "Linea_pare", (17.5, 0, 0.003), (0.3, 6, 0.004), PAINT_Y)
box(c, "Linea_seguridad", (0, -9, 0.003), (60, 0.15, 0.004), PAINT_R)
box(c, "Linea_blanca", (0, 9, 0.003), (60, 0.15, 0.004), PAINT_W)
airplane(c, cargo_open=True)
# calzos
for x in (9.85, 10.75):
    hexa(c, f"Calzo{x}", [(x - 0.12, -0.45, 0), (x + 0.12, -0.45, 0), (x + 0.03, -0.45, 0.2), (x - 0.03, -0.45, 0.2),
                         (x - 0.12, 0.45, 0), (x + 0.12, 0.45, 0), (x + 0.03, 0.45, 0.2), (x - 0.03, 0.45, 0.2)], PAINT_Y)
# conos
for p in ((13.5, -2.2), (13.5, 2.2), (4.0, -8.2), (2.0, -4.5), (-4.5, -18.5), (-12, 0.0)):
    cone_traffic(c, f"Cono{p}", p)
# belt loader hacia la bodega
bl = D.collections.new("Belt_Loader")
sc.collection.children.link(bl)
box(bl, "BL_chasis", (5.5, -5.0, 0.55), (1.5, 4.6, 0.5), GSE, bevel=0.06)
for dx in (-0.7, 0.7):
    for dy in (-6.6, -3.4):
        cyl(bl, f"BL_rueda{dx}{dy}", (5.5 + dx, dy + 1.6, 0.32), 0.32, 0.22, RUB, axis="X")
box(bl, "BL_cabina", (6.15, -6.6, 1.25), (0.6, 0.9, 1.0), GSE, bevel=0.06)
box(bl, "BL_parabrisas", (6.15, -6.6, 1.55), (0.62, 0.92, 0.35), mat("Vidrio_cab", (0.1, 0.15, 0.2), rough=0.05))
p1, p2 = Vector((5.5, -7.1, 0.9)), Vector((5.5, -2.05, 2.05))
mid = (p1 + p2) / 2
L = (p2 - p1).length
conv = box(bl, "BL_banda", mid, (0.75, L, 0.14), GSE_W, bevel=0.02)
conv.rotation_euler.x = math.atan2(p2.z - p1.z, p2.y - p1.y)
belt = box(bl, "BL_banda_goma", mid + Vector((0, 0, 0.08)), (0.62, L, 0.02), RUB)
belt.rotation_euler.x = conv.rotation_euler.x
for s in (-1, 1):
    rail = box(bl, f"BL_baranda{s}", mid + Vector((0.38 * s, 0, 0.25)), (0.03, L, 0.03), GSE)
    rail.rotation_euler.x = conv.rotation_euler.x
seg(bl, "BL_soporte", (5.5, -4.0, 0.8), (5.5, -3.6, 1.65), 0.06, 0.06, METAL)
# maletas en la banda
for k, t in enumerate((0.25, 0.5, 0.75)):
    q = p1.lerp(p2, t) + Vector((0, 0, 0.25))
    m = suitcase(bl, f"Maleta_banda{k}", q, (0.45, 0.3, 0.25), [(0.1, 0.1, 0.12), (0.7, 0.1, 0.1), (0.1, 0.35, 0.6)][k])
    m.rotation_euler.x = conv.rotation_euler.x
# carretón de equipaje
ct = D.collections.new("Carreton")
sc.collection.children.link(ct)
box(ct, "Carreton_base", (1.5, -6.6, 0.55), (3.2, 1.7, 0.12), GSE_W, bevel=0.03)
for dx in (-1.2, 1.2):
    for dy in (-0.7, 0.7):
        cyl(ct, f"Carreton_rueda{dx}{dy}", (1.5 + dx, -6.6 + dy, 0.25), 0.25, 0.16, RUB, axis="Y")
for dx in (-1.55, 1.55):
    box(ct, f"Carreton_marco{dx}", (1.5 + dx, -6.6, 1.15), (0.06, 1.7, 1.2), GSE_W)
box(ct, "Carreton_techo", (1.5, -6.6, 1.78), (3.3, 1.8, 0.06), mat("Lona", (0.15, 0.3, 0.6), rough=0.7))
seg(ct, "Carreton_lanza", (3.1, -6.6, 0.5), (4.1, -6.6, 0.4), 0.04, 0.04, GSE_W)
cols = [(0.1, 0.1, 0.12), (0.55, 0.1, 0.1), (0.15, 0.4, 0.2), (0.2, 0.2, 0.45), (0.7, 0.5, 0.2), (0.3, 0.3, 0.32)]
k = 0
for ix in range(4):
    for iz in range(2):
        suitcase(ct, f"Maleta_c{ix}{iz}", (0.4 + ix * 0.72, -6.55 + random.uniform(-0.2, 0.2), 0.78 + iz * 0.45),
                 (0.6, 0.42, 0.36), cols[k % len(cols)], rot_z=random.uniform(-8, 8))
        k += 1
# tractor (tug)
box(c, "Tug", (-1.6, -6.6, 0.55), (2.2, 1.4, 0.7), GSE, bevel=0.08)
box(c, "Tug_asiento", (-2.0, -6.6, 1.1), (0.5, 0.6, 0.5), BLACK, bevel=0.05)
for dx in (-0.75, 0.75):
    for dy in (-0.65, 0.65):
        cyl(c, f"Tug_rueda{dx}{dy}", (-1.6 + dx, -6.6 + dy, 0.33), 0.33, 0.22, RUB, axis="Y")


def shift(objs, d):
    for ob in list(objs):
        if ob.parent is None:
            ob.location += Vector(d)


shift(bl.objects, (3.1, 0, 0))                     # belt loader -> bodega delantera
shift(ct.objects, (5.0, -3.0, 0))                  # carretón junto al belt loader
shift([o for o in c.objects if o.name.startswith("Tug")], (5.0, -3.0, 0))
a = build_avatar(c, "Rampa", vest=True, muffs=True)
pose_relaxed(a)
place(a, 10.1, -6.3, rot_z=35)
camera(sc, c, (16.5, -11.0, 1.5), (8.6, -4.0, 1.7), lens=28)
light(c, "Sol", "SUN", (0, 0, 30), 3.0, (1.0, 0.96, 0.9), rot=(40, 0, 35))


# ---------------------------------------------------------------- 5. Podcast
sc = new_scene("Podcast")
world(sc, (0.05, 0.05, 0.07), 0.2)
c = D.collections.new("Podcast_Escenario")
sc.collection.children.link(c)
WOODF = mat("Piso_madera", (0.45, 0.3, 0.2), rough=0.4)
DARKW = mat("Pared_oscura", (0.13, 0.13, 0.15), rough=0.8)
FOAM_A = mat("Espuma_gris", (0.2, 0.2, 0.23), rough=1.0)
FOAM_B = mat("Espuma_acento", (0.12, 0.25, 0.45), rough=1.0)
SLAT = mat("Listones", (0.55, 0.38, 0.24), rough=0.5)
VELVET = mat("Terciopelo", (0.78, 0.45, 0.12), rough=0.8)
TABLE = mat("Mesa_nogal", (0.3, 0.18, 0.1), rough=0.3)
MIC = mat("Microfono", (0.06, 0.06, 0.07), rough=0.35, metal=0.6)
NEON_P = mat("Neon_rosa", (1.0, 0.2, 0.6), emit=18.0)
NEON_C = mat("Neon_cian", (0.1, 0.8, 1.0), emit=12.0)
RED_ON = mat("On_air", (1.0, 0.08, 0.05), emit=10.0)
RUG = mat("Alfombra_pod", (0.22, 0.24, 0.3), rough=1.0)
box(c, "Piso", (0, 0, -0.05), (10, 10, 0.1), WOODF)
for i in range(-25, 26):
    box(c, f"Tabla{i}", (i * 0.2, 0, 0.0005), (0.004, 10, 0.001), mat("Junta_madera", (0.25, 0.16, 0.1)))
box(c, "Pared_fondo", (0, 2.6, 2), (10, 0.1, 4), DARKW)
box(c, "Pared_izq", (-3.2, 0, 2), (0.1, 10, 4), DARKW)
box(c, "Pared_der", (3.2, 0, 2), (0.1, 10, 4), DARKW)
# paneles acústicos en la pared del fondo
for ix in range(-6, 7):
    for iz in range(4):
        x = ix * 0.42
        z = 1.2 + iz * 0.42
        if -1.4 < x < 1.4 and z > 2.0:
            continue
        mm = FOAM_B if (ix + iz) % 3 == 0 else FOAM_A
        b = box(c, f"Panel{ix}_{iz}", (x, 2.53, z), (0.38, 0.06, 0.38), mm, bevel=0.03)
# listones de madera en pared derecha
for i in range(28):
    box(c, f"Liston{i}", (3.13, -2.4 + i * 0.16, 2), (0.04, 0.07, 4), SLAT)
# neón y ON AIR
text(c, "Neon_podcast", "PODCAST", (0, 2.5, 2.62), 0.42, NEON_P, extrude=0.02)
text(c, "Neon_sub", "· desde la rampa ·", (0, 2.5, 2.27), 0.14, NEON_C, extrude=0.01)
box(c, "OnAir_caja", (2.3, 2.5, 3.2), (0.6, 0.1, 0.24), BLACK, bevel=0.02)
text(c, "OnAir", "ON AIR", (2.3, 2.44, 3.2), 0.12, RED_ON, extrude=0.005)
box(c, "LED_tira", (0, 2.5, 0.95), (6, 0.02, 0.03), mat("LED_morado", (0.6, 0.2, 1.0), emit=15.0))
# alfombra, mesa, sillones
cyl(c, "Alfombra", (0, 0.2, 0.006), 1.9, 0.012, RUG, n=64)
cyl(c, "Mesa_tope", (0, 0.35, 0.73), 0.62, 0.045, TABLE, n=64)
seg(c, "Mesa_pie", (0, 0.35, 0.05), (0, 0.35, 0.71), 0.06, 0.06, BLACK)
cyl(c, "Mesa_base", (0, 0.35, 0.03), 0.32, 0.04, BLACK, n=48)


def armchair(coll, name, loc, rot_z):
    root = D.objects.new(name, None)
    coll.objects.link(root)
    parts = [
        box(coll, name + "_base", (0, 0, 0.2), (0.82, 0.78, 0.3), VELVET, bevel=0.06),
        box(coll, name + "_cojin", (0, -0.03, 0.41), (0.62, 0.66, 0.14), VELVET, bevel=0.06),
        box(coll, name + "_respaldo", (0, 0.32, 0.72), (0.82, 0.16, 0.75), VELVET, bevel=0.07),
        box(coll, name + "_brazoL", (0.36, 0.0, 0.52), (0.12, 0.76, 0.32), VELVET, bevel=0.05),
        box(coll, name + "_brazoR", (-0.36, 0.0, 0.52), (0.12, 0.76, 0.32), VELVET, bevel=0.05),
    ]
    for dx in (-0.33, 0.33):
        for dy in (-0.3, 0.3):
            parts.append(seg(coll, name + f"_pata{dx}{dy}", (dx, dy, 0.05), (dx * 1.05, dy * 1.05, -0.0), 0.025, 0.02, GOLD))
    for p in parts:
        p.parent = root
    root.location = loc
    root.rotation_euler.z = math.radians(rot_z)
    return root


armchair(c, "Sillon_host", (-1.25, 0.15, 0.0), 55)
armchair(c, "Sillon_invitado", (1.25, 0.15, 0.0), -55)


def desk_mic(coll, name, base, top, facing):
    base, top = Vector(base), Vector(top)
    cyl(coll, name + "_base", base + Vector((0, 0, 0.01)), 0.07, 0.02, MIC)
    seg(coll, name + "_poste", base, base + Vector((0, 0, 0.22)), 0.01, 0.01, MIC)
    seg(coll, name + "_brazo", base + Vector((0, 0, 0.22)), top, 0.008, 0.008, MIC)
    m = seg(coll, name + "_capsula", top, top + Vector(facing) * 0.17, 0.028, 0.026, MIC)
    sphere(coll, name + "_rejilla", top + Vector(facing) * 0.17, (0.027, 0.027, 0.027), mat("Rejilla", (0.2, 0.2, 0.22), rough=0.5, metal=0.8))


desk_mic(c, "Mic_host", (-0.25, 0.35, 0.755), (-0.45, 0.3, 1.02), (-0.85, -0.25, 0.25))
desk_mic(c, "Mic_inv", (0.25, 0.35, 0.755), (0.45, 0.3, 1.02), (0.85, -0.25, 0.25))
# laptop, tazas, audífonos
box(c, "Laptop_base", (0.05, 0.55, 0.765), (0.34, 0.23, 0.015), METAL, bevel=0.004)
lt = box(c, "Laptop_pantalla", (0.05, 0.665, 0.88), (0.34, 0.012, 0.23), METAL, bevel=0.004)
lt.rotation_euler.x = math.radians(-15)
for k, (x, y) in enumerate(((-0.35, 0.05), (0.38, 0.1))):
    seg(c, f"Taza{k}", (x, y, 0.755), (x, y, 0.86), 0.04, 0.043, mat("Taza", (0.95, 0.95, 0.95), rough=0.2))
torus(c, "Audifonos_diadema", (0.3, 0.45, 0.79), 0.08, 0.01, BLACK, rot=(90, 0, 20))
for s in (-1, 1):
    cyl(c, f"Audifono{s}", (0.3 + 0.075 * s * 0.94, 0.45 + 0.075 * s * 0.34, 0.77), 0.04, 0.03, BLACK)
# repisa, libros, plantas, lámpara
for z in (1.3, 1.85):
    box(c, f"Repisa{z}", (-3.0, -0.6, z), (0.3, 1.6, 0.04), SLAT)
    for i in range(9):
        h = random.uniform(0.18, 0.3)
        box(c, f"Libro{z}{i}", (-3.0, -1.3 + i * 0.13 + random.uniform(-0.01, 0.01), z + 0.02 + h / 2), (0.22, 0.05, h),
            mat(f"Libro{i % 5}", [(0.7, 0.2, 0.15), (0.15, 0.3, 0.55), (0.85, 0.7, 0.2), (0.2, 0.5, 0.3), (0.9, 0.9, 0.85)][i % 5], rough=0.6))
plant(c, "Planta_p1", (-2.6, 2.1), 1.0)
plant(c, "Planta_p2", (2.6, 2.1), 1.3)
seg(c, "Lampara_pie", (2.4, -0.6, 0), (2.4, -0.6, 1.6), 0.015, 0.015, GOLD)
cyl(c, "Lampara_base", (2.4, -0.6, 0.01), 0.15, 0.02, GOLD)
seg(c, "Lampara_pantalla", (2.4, -0.6, 1.5), (2.4, -0.6, 1.78), 0.2, 0.13, mat("Pantalla_lampara", (1.0, 0.85, 0.6), rough=0.8, emit=3.0, emit_color=(1.0, 0.75, 0.45)))
cyl(c, "Colgante", (0, 0.35, 3.3), 0.25, 0.25, mat("Colgante", (0.05, 0.05, 0.05), rough=0.4, metal=0.6))
seg(c, "Colgante_cable", (0, 0.35, 3.4), (0, 0.35, 4), 0.005, 0.005, BLACK)
a = build_avatar(c, "Podcast")
pose_seated(a, seat_z=0.50)
place(a, -1.2, 0.17, rot_z=55)
camera(sc, c, (0.1, -4.1, 1.4), (0.0, 0.5, 1.15), lens=30)
light(c, "Key_pod", "AREA", (-1.0, -2.0, 2.6), 280, (1.0, 0.92, 0.82), size=1.5, target=(-1.1, 0.2, 1.1))
light(c, "Fill_pod", "AREA", (2.0, -2.2, 1.8), 120, (0.75, 0.82, 1.0), size=1.5, target=(0, 0.3, 1.0))
light(c, "Colgante_luz", "POINT", (0, 0.35, 3.1), 200, (1.0, 0.8, 0.55), size=0.15)
light(c, "Lampara_luz", "POINT", (2.4, -0.6, 1.62), 60, (1.0, 0.75, 0.45), size=0.1)
light(c, "Rim_pod", "AREA", (-1.5, 2.0, 2.4), 150, (0.6, 0.4, 1.0), size=1.0, target=(-1.2, 0.2, 1.3))

# ---------------------------------------------------------------- guardar / render
if bpy.context.window:
    bpy.context.window.scene = D.scenes["Avatar"]
blend = os.path.join(OUT, "avatar_aeropuerto.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
print("Guardado:", blend)

if RENDER:
    only = None
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].split(",")
    for s in D.scenes:
        if only and s.name not in only:
            continue
        s.render.filepath = os.path.join(OUT, "renders", f"{s.name}.png")
        s.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True, scene=s.name)
        print("Render:", s.render.filepath)
