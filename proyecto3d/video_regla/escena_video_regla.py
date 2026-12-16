# Video completo "Regla 25/15/50/10": una sola línea de tiempo sincronizada con la voz (12 fps).
import bpy, math, sys, itertools, random
from mathutils import Vector, Matrix
B3D = "/tmp/claude-0/s/947719347072/scratchpad/b3d"
sys.path.insert(0, B3D)
random.seed(3)
bpy.ops.wm.open_mainfile(filepath=B3D + "/apt.blend")
for o in [o for o in bpy.data.objects if o.get("placeholder")]: bpy.data.objects.remove(o)
for n in ("chair_seat", "chair_back", "mug", "mugband"):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
from character import build_character
S = bpy.context.scene
FPS = 12
DUR = 66.3
def F(t): return int(round(t * FPS)) + 1
FONT = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf")

# ---------- materiales ----------
def hexc(h): h = h.lstrip('#'); return tuple((int(h[i:i+2], 16)/255)**2.2 for i in (0, 2, 4))
def mat(name, hx, rough=.6, emit=0, alpha=1.0, metal=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; c = hexc(hx)
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
    return m
JAR = [("CRECIMIENTO", "#3DBE5C", "25%"), ("ESTABILIDAD", "#3E8EE8", "15%"),
       ("NECESIDADES", "#B8BEC9", "50%"), ("DISFRUTE", "#F5C431", "10%")]
MJ = [mat(f"jar{i}", c, .5) for i, (_, c, _) in enumerate(JAR)]
M = {"glass": mat("glass", "#DDF2FF", .05, alpha=.28), "gold": mat("gold", "#F4B92E", .3, metal=.6, emit=.25),
     "white": mat("whitex", "#FFFFFF", .5), "txt": mat("txt", "#FFFFFF", .5, emit=1.0),
     "phone": mat("phone", "#16181D", .3), "pscr": mat("pscr", "#1D2B4F", .4, emit=1.2),
     "card": mat("card", "#FFFFFF", .5, emit=.8), "green": mat("greent", "#1FA64A", .5, emit=.6),
     "dark": mat("darkt", "#222428", .5), "leather": mat("leather", "#7A4A2A", .8), "leather2": mat("leather2", "#5A3520", .8),
     "moth": mat("moth", "#9A9488", .9), "bill": mat("bill", "#69C97A", .7), "bill2": mat("bill2", "#2E8B47", .7, emit=.2),
     "leaf": mat("leaf", "#3DBE5C", .7), "stem": mat("stem", "#2F7A3A", .7), "roof": mat("roof", "#D9534F", .7),
     "red": mat("redx", "#E53935", .5, emit=.8), "ui": mat("ui", "#0F1830", .5, emit=1.0), "uibg": mat("uibg", "#2A3550", .5, emit=.8)}
for i in range(4): M[f"ui{i}"] = mat(f"uifill{i}", JAR[i][1], .5, emit=1.6)
scrm = bpy.data.objects["lap_scr"].data.materials[0]
scrm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hexc("#0F1830"), 1)
scrm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*hexc("#0F1830"), 1)

# ---------- ayudantes ----------
def add(o, m=None, parent=None, name=None):
    if m: o.data.materials.append(m)
    if parent: o.parent = parent
    if name: o.name = name
    return o
def cyl(r, h, loc, m, v=12, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc); return add(bpy.context.object, m, parent)
def cube(size, loc, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = [s/2 for s in size]; return add(o, m, parent)
def ico(r, loc, m, parent=None, sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc); return add(bpy.context.object, m, parent)
def text(body, size, loc, m, parent=None, rot=(math.pi/2, 0, 0), align='CENTER'):
    cu = bpy.data.curves.new("t", 'FONT'); cu.body = body; cu.font = FONT; cu.size = size
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = size * .06
    o = bpy.data.objects.new("txt_" + body[:8], cu); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.data.materials.append(m)
    if parent: o.parent = parent
    return o
def empty(loc, name="e"):
    o = bpy.data.objects.new(name, None); S.collection.objects.link(o); o.location = loc; return o
def k(o, path, f, val):
    setattr(o, path, val) if not isinstance(val, (tuple, list)) else setattr(o, path, val)
    o.keyframe_insert(path, frame=f)
def show(o, t_on, t_off=None, recursive=True):
    objs = [o] + (list(o.children_recursive) if recursive else [])
    for x in objs:
        x.hide_render = True; x.keyframe_insert("hide_render", frame=1)
        x.hide_render = False; x.keyframe_insert("hide_render", frame=F(t_on))
        if t_off is not None: x.hide_render = True; x.keyframe_insert("hide_render", frame=F(t_off))
def hide_during(o, t0, t1):
    for x in [o] + list(o.children_recursive):
        x.hide_render = False; x.keyframe_insert("hide_render", frame=1)
        x.hide_render = True; x.keyframe_insert("hide_render", frame=F(t0))
        x.hide_render = False; x.keyframe_insert("hide_render", frame=F(t1))
def pop(o, t, s=1.0):
    f = F(t); o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=max(1, f-1))
    o.scale = (s*1.25,)*3; o.keyframe_insert("scale", frame=f+2); o.scale = (s,)*3; o.keyframe_insert("scale", frame=f+4)
def set_interp(kind):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = kind

# ---------- personaje ----------
arm, body = build_character(origin=(0, 0, 0))
pb = arm.pose.bones
for b in pb: b.rotation_mode = 'XYZ'
def tailw(n): bpy.context.view_layer.update(); return arm.matrix_world @ pb[n].tail
def solve(side, target):
    best = None; sg = 1 if side == "L" else -1
    for ux, uz, fx in itertools.product(range(-60, 21, 10), range(-60, 11, 10), range(-150, -19, 10)):
        pb[f"upperarm.{side}"].rotation_euler = (math.radians(ux), 0, math.radians(-uz*sg if side == "L" else uz))
        pb[f"forearm.{side}"].rotation_euler = (math.radians(fx), 0, 0)
        d = (tailw(f"hand.{side}") - Vector(target)).length
        if best is None or d < best[0]: best = (d, ux, -uz*sg if side == "L" else uz, fx)
    pb[f"upperarm.{side}"].rotation_euler = (0, 0, 0); pb[f"forearm.{side}"].rotation_euler = (0, 0, 0)
    return best[1:]
R_LOW = solve("R", (-0.30, -0.22, 1.02)); R_SIP = solve("R", (-0.06, -0.22, 1.50))
R_TOAST = solve("R", (-0.18, -0.42, 1.40)); L_WAG = solve("L", (0.20, -0.30, 1.40))
L_REST = (0, 18, -15)
print("poses", R_LOW, R_SIP, R_TOAST, L_WAG)
# taza en la mano derecha
mug = cyl(.055, .12, (0, 0, 0), M["white"]); bnd = cyl(.057, .035, (0, 0, 0), bpy.data.materials["orange"], parent=mug)
bpy.ops.mesh.primitive_torus_add(major_radius=.032, minor_radius=.008, major_segments=8, minor_segments=4, location=(.062, 0, 0), rotation=(math.pi/2, 0, 0))
add(bpy.context.object, M["white"], mug)
ROOT = Vector((0.55, 2.15, 0)); ROTZ = math.radians(-15)
arm.location = ROOT; arm.rotation_euler = (0, 0, ROTZ)
pb["upperarm.R"].rotation_euler = (math.radians(R_LOW[0]), 0, math.radians(R_LOW[1])); pb["forearm.R"].rotation_euler = (math.radians(R_LOW[2]), 0, 0)
bpy.context.view_layer.update()
ht = arm.matrix_world @ pb["hand.R"].tail
mw = Matrix.Translation(ht + Vector((0.0, -0.05, 0.02))) @ Matrix.Rotation(ROTZ, 4, 'Z')
mug.parent = arm; mug.parent_type = 'BONE'; mug.parent_bone = "hand.R"; bpy.context.view_layer.update(); mug.matrix_world = mw
def pose(t, r=R_LOW, l=L_REST, yaw=0, pitch=0, chest=0, lwag=0):
    f = F(t)
    pb["upperarm.R"].rotation_euler = (math.radians(r[0]), 0, math.radians(r[1])); pb["forearm.R"].rotation_euler = (math.radians(r[2]), 0, 0)
    pb["upperarm.L"].rotation_euler = (math.radians(l[0]), 0, math.radians(l[1] + lwag)); pb["forearm.L"].rotation_euler = (math.radians(l[2]), 0, 0)
    pb["head"].rotation_euler = (math.radians(pitch), math.radians(yaw), 0); pb["chest"].rotation_euler = (math.radians(chest), 0, 0)
    for n in ("upperarm.R", "forearm.R", "upperarm.L", "forearm.L", "head", "chest"): pb[n].keyframe_insert("rotation_euler", frame=f)
# C (4.95-8.6): mira por la ventana, voltea, sorbe café
pose(4.95, yaw=-50); pose(5.6, yaw=-45, chest=1); pose(6.3, yaw=0, pitch=-4)
pose(7.0, r=R_SIP, pitch=-8); pose(7.8, r=R_SIP, pitch=-12, chest=-2); pose(8.6, r=R_LOW)
# I (39.1-44.2): niega con el dedo y la cabeza
pose(39.1, yaw=5); pose(40.2, l=L_WAG, yaw=0, pitch=2)
t = 41.8; s = 1
while t < 43.4:
    pose(t, l=L_WAG, yaw=14*s, pitch=2, lwag=10*s); t += 0.25; s = -s
pose(43.6, l=L_WAG, yaw=0); pose(44.2, yaw=0)
# L (53.5-54.5): brinda con la taza hacia la cámara
pose(53.4, r=R_LOW); pose(53.9, r=R_TOAST, pitch=-3, chest=2); pose(54.5, r=R_TOAST, pitch=-3, chest=2)
# N (62.1-66.3): de espaldas, viendo el atardecer, sorbo lento
pose(62.1, r=R_LOW, pitch=4); pose(64.0, r=R_SIP, pitch=-6); pose(65.6, r=R_SIP, pitch=-8); pose(66.3, r=R_LOW, pitch=0)
arm.rotation_euler = (0, 0, ROTZ); arm.keyframe_insert("rotation_euler", frame=1)
arm.keyframe_insert("rotation_euler", frame=F(62.0))
arm.rotation_euler = (0, 0, math.radians(165)); arm.keyframe_insert("rotation_euler", frame=F(62.1))
arm.location = ROOT; arm.keyframe_insert("location", frame=F(62.0))
arm.location = ROOT + Vector((0, 0.3, 0)); arm.keyframe_insert("location", frame=F(62.1))
for f in range(1, F(DUR)+1, 18):  # respiración
    pb["spine"].rotation_euler = (math.radians(1.5*math.sin(f/18*math.pi)), 0, 0); pb["spine"].keyframe_insert("rotation_euler", frame=f)

# ---------- celular (A) en la mesa de centro ----------
TOP = .25
ph = empty((-1.45, .18, TOP), "phone"); ph.rotation_euler.z = math.radians(-12)
cube((.085, .17, .012), (0, 0, .006), M["phone"], parent=ph)
cube((.075, .155, .002), (0, 0, .0125), M["pscr"], parent=ph)
card = empty((0, .02, .016), "card"); card.parent = ph
cube((.072, .05, .003), (0, .03, 0), M["card"], parent=card)
text("Depósito recibido", .0085, (0, .041, .003), M["dark"], parent=card, rot=(0, 0, 0))
text("+$1,000", .019, (0, .024, .003), M["green"], parent=card, rot=(0, 0, 0))
text("09:41", .022, (0, -.05, .003), M["txt"], parent=card, rot=(0, 0, 0))
pop(card, 0.35)
set_interp('LINEAR')
for i, tt in enumerate([x/12 for x in range(2, 14)]):
    ph.rotation_euler.z = math.radians(-12 + (3 if i % 2 else -3)); ph.keyframe_insert("rotation_euler", frame=F(tt))
ph.rotation_euler.z = math.radians(-12); ph.keyframe_insert("rotation_euler", frame=F(1.25))
set_interp('BEZIER')
# ---------- cartera vacía con polilla (B) ----------
wal = empty((-1.05, .25, TOP), "wallet"); wal.rotation_euler.z = math.radians(15)
cube((.2, .14, .012), (0, -.065, .006), M["leather"], parent=wal)
back = cube((.2, .012, .14), (0, .005, .07), M["leather2"], parent=wal); back.rotation_euler.x = math.radians(-20)
cube((.18, .004, .11), (0, -.002, .065), M["dark"], parent=wal).rotation_euler.x = math.radians(-20)
moth = empty((-1.05, .2, TOP + .03), "moth")
ico(.012, (0, 0, 0), M["moth"], parent=moth).scale = (1, 2.2, 1)
wings = []
for sx in (-1, 1):
    w = empty((sx*.008, 0, 0), "wing"); w.parent = moth
    cube((.05, .035, .002), (sx*.025, 0, 0), M["moth"], parent=w); wings.append((w, sx))
set_interp('LINEAR')
for f in range(F(2.6), F(5.0)):
    for w, sx in wings:
        w.rotation_euler.y = math.radians(sx*(50 if f % 2 else -25)); w.keyframe_insert("rotation_euler", frame=f)
set_interp('BEZIER')
for tt, loc in ((2.6, (-1.05, .2, TOP+.03)), (3.4, (-1.0, .15, TOP+.22)), (4.2, (-1.12, .1, TOP+.4)), (5.0, (-.95, .05, TOP+.6))):
    moth.location = loc; moth.keyframe_insert("location", frame=F(tt))

# ---------- frascos sobre el escritorio ----------
DT = .77; JY = 1.32
JP = [Vector((1.73, 1.26, DT)), Vector((2.09, 1.26, DT)), Vector((1.73, 1.6, DT + .14)), Vector((2.09, 1.6, DT + .14))]
JX = [p.x for p in JP]
stand = cube((.66, .3, .14), (1.91, 1.6, DT + .07), bpy.data.materials["wood"])
jars = []
for i, (lab, col, pct) in enumerate(JAR):
    j = empty(JP[i], f"jar{i}")
    cyl(.1, .24, (0, 0, .12), M["glass"], v=14, parent=j)
    cyl(.102, .03, (0, 0, .015), MJ[i], v=14, parent=j)
    cyl(.104, .02, (0, 0, .235), MJ[i], v=14, parent=j)
    cube((.15, .004, .07), (0, -.101, .12), MJ[i], parent=j)
    text(pct, .055, (0, -.105, .118), M["txt"], parent=j)
    jars.append(j)
for i, tt in enumerate((13.10, 13.90, 14.40, 15.10)): pop(jars[i], tt)
# monedas: 4 montoncitos que se separan en "divide" (11.62) y luego más monedas caen a cada frasco
def coin(loc): c = cyl(.032, .009, loc, M["gold"], v=10); return c
stacks = []
for i in range(4):
    st = empty((1.91, 1.26, DT), f"stack{i}")
    for n in range(3): coin((random.uniform(-.004, .004), random.uniform(-.004, .004), .035 + n*.0095)).parent = st
    stacks.append(st)
show_t = 8.5
for i, st in enumerate(stacks):
    st.location = (1.91 + (i-1.5)*.07, 1.18, DT); st.keyframe_insert("location", frame=F(11.5))
    st.location = JP[i]; st.keyframe_insert("location", frame=F(12.2))
FALLS = [(19.40, 10), (32.45, 6), (44.50, 18), (50.60, 4)]
set_interp('LINEAR')
for i, (t0, n) in enumerate(FALLS):
    for c in range(n):
        x = JP[i].x + random.uniform(-.03, .03); y = JP[i].y + random.uniform(-.03, .03); z = JP[i].z + .035 + (3+c)*.0095
        cc = coin((x, y, z + .55)); cc.rotation_euler = (random.uniform(-.6, .6), random.uniform(-.6, .6), 0)
        f0 = F(t0) + c*2 if n < 12 else F(t0) + c
        cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=1); cc.keyframe_insert("scale", frame=f0-1)
        cc.scale = (1, 1, 1); cc.keyframe_insert("scale", frame=f0)
        cc.location = (x, y, z + .55); cc.keyframe_insert("location", frame=f0); cc.keyframe_insert("rotation_euler", frame=f0)
        cc.location = (x, y, z); cc.keyframe_insert("location", frame=f0 + 4)
        cc.rotation_euler = (0, 0, random.uniform(0, 3)); cc.keyframe_insert("rotation_euler", frame=f0 + 4)
set_interp('BEZIER')
# símbolos sobre cada frasco
plant = empty(JP[0] + Vector((0, 0, .12)), "plant")
cyl(.008, .22, (0, 0, .11), M["stem"], v=6, parent=plant)
for a, z, r in ((0, .2, .05), (2.1, .15, .04), (4.2, .23, .045), (1, .25, .05)):
    ico(r, (math.cos(a)*.045, math.sin(a)*.045, z), M["leaf"], parent=plant).scale = (1.3, .8, .6)
pop(plant, 21.5, 1.0)
plant.scale = (1, 1, 1); plant.keyframe_insert("scale", frame=F(28.6))
plant.scale = (2.4, 2.4, 2.4); plant.keyframe_insert("scale", frame=F(31.6)); plant.keyframe_insert("scale", frame=F(32.1))
plant.scale = (1.0, 1.0, 1.0); plant.keyframe_insert("scale", frame=F(32.2))
shield = empty(JP[1] + Vector((0, 0, .38)), "shield"); shield.rotation_euler.x = math.radians(90)
cyl(.07, .02, (0, 0, 0), MJ[1], v=6, parent=shield).scale = (1, 1.25, 1)
cyl(.045, .025, (0, 0, 0), M["white"], v=6, parent=shield).scale = (1, 1.25, 1)
pop(shield, 33.9)
shield.scale = (1, 1, 1); shield.keyframe_insert("scale", frame=F(39.0))
shield.scale = (.6, .6, .6); shield.keyframe_insert("scale", frame=F(39.1))
house = empty(JP[2] + Vector((0, 0, .36)), "house")
cube((.1, .09, .08), (0, 0, 0), M["white"], parent=house)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.09, depth=.07, location=(0, 0, .075), rotation=(0, 0, math.pi/4)); add(bpy.context.object, M["roof"], house)
cube((.025, .005, .045), (0, -.046, -.018), M["dark"], parent=house)
pop(house, 45.96)
cup = empty(JP[3] + Vector((0, 0, .34)), "cup")
cyl(.04, .07, (0, 0, 0), M["white"], parent=cup); cyl(.041, .02, (0, 0, .005), MJ[3], parent=cup)
pop(cup, 51.86)
for o, t0 in ((shield, 33.9), (house, 45.96), (cup, 51.86)):
    o.rotation_euler.z = 0; o.keyframe_insert("rotation_euler", frame=F(t0))
    o.rotation_euler.z = math.radians(40); o.keyframe_insert("rotation_euler", frame=F(t0) + 70)
# billete de $1,000 (E)
bill = empty((1.91, 1.35, DT + .75), "bill")
cube((.34, .15, .006), (0, 0, 0), M["bill"], parent=bill)
cube((.3, .12, .002), (0, 0, .004), M["bill2"], parent=bill)
text("$1,000", .055, (0, 0, .007), M["txt"], parent=bill, rot=(0, 0, 0))
bill.rotation_euler = (math.radians(70), 0, math.radians(-8))
pop(bill, 15.55)
bill.location = (1.91, 1.35, DT + .75); bill.keyframe_insert("location", frame=F(15.55))
bill.location = (1.91, 1.3, DT + .6); bill.keyframe_insert("location", frame=F(17.4))
bill.rotation_euler = (math.radians(75), 0, math.radians(6)); bill.keyframe_insert("rotation_euler", frame=F(17.4))
show(bill, 15.5, 17.7)

# ---------- laptop: transferencias automáticas (M) ----------
for n in ("lap_base", "lap_lid", "lap_scr"): bpy.data.objects.remove(bpy.data.objects[n])
LAPP = Vector((1.85, 1.5, DT))
lapE = empty(LAPP, "laptop")
cube((.5, .34, .025), (0, 0, .0125), bpy.data.materials["dark"], parent=lapE)
hinge = empty((0, .16, .025), "hinge"); hinge.parent = lapE; hinge.rotation_euler.x = math.radians(-14)
cube((.5, .02, .33), (0, 0, .165), bpy.data.materials["dark"], parent=hinge)
cube((.46, .004, .29), (0, -.011, .165), scrm, parent=hinge)
ui = empty((0, -.012, .165), "ui"); ui.parent = hinge
lap = [lapE]
text("AUTOMÁTICO · DÍA DE PAGO", .018, (0, -.006, .105), M["txt"], parent=ui)
for i, (lab, col, pct) in enumerate(JAR):
    z = .055 - i*.05
    text(pct, .022, (-.17, -.006, z), M["txt"], parent=ui)
    cube((.28, .002, .028), (.03, -.004, z), M["uibg"], parent=ui)
    fe = empty((-.11, -.007, z), "fill"); fe.parent = ui
    cube((.28, .002, .028), (.14, 0, 0), M[f"ui{i}"], parent=fe)
    fe.scale = (0.001, 1, 1); fe.keyframe_insert("scale", frame=F(57.2 + i*.45))
    fe.scale = (1, 1, 1); fe.keyframe_insert("scale", frame=F(57.2 + i*.45) + 7)
    chk = text("✓", .03, (.21, -.008, z), M["green"], parent=ui); pop(chk, 57.2 + i*.45 + .7)
for o in lap: hide_during(o, 8.5, 54.4)
show(ui, 54.4, 62.1)
for j in jars: show(j, 8.5, 54.4)
for st in stacks: show(st, 8.5, 54.4)
for c in [o for o in bpy.data.objects if o.name.startswith("Cylinder") and o.parent is None and o.material_slots and o.material_slots[0].material == M["gold"]]:
    show(c, 8.5, 54.4, recursive=False)
for o in (plant, shield, house, cup, stand): show(o, 8.5, 54.4)

# ---------- atardecer (N) ----------
sky = bpy.data.materials["sky"].node_tree.nodes["Principled BSDF"]
sun = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][0]
wb = S.world.node_tree.nodes["Background"]
def lightkey(f, skyc, sunc, sune, worldc):
    sky.inputs["Base Color"].default_value = (*hexc(skyc), 1); sky.inputs["Emission Color"].default_value = (*hexc(skyc), 1)
    sky.inputs["Base Color"].keyframe_insert("default_value", frame=f); sky.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
    sun.data.color = hexc(sunc); sun.data.energy = sune; sun.data.keyframe_insert("color", frame=f); sun.data.keyframe_insert("energy", frame=f)
    wb.inputs[0].default_value = (*hexc(worldc), 1); wb.inputs[0].keyframe_insert("default_value", frame=f)
lightkey(F(62.0), "#8FCBF2", "#FFC88C", 4.5, "#FFD9B3")
lightkey(F(62.1), "#FF9A62", "#FF8A4C", 3.0, "#FFB38A")
lightkey(F(66.3), "#F2708A", "#FF7A45", 2.6, "#FFA07A")

# ---------- cámaras por toma ----------
def cam(name, lens, keys):
    cd = bpy.data.cameras.new(name); cd.lens = lens; c = bpy.data.objects.new(name, cd); S.collection.objects.link(c)
    for t, loc, tgt in keys:
        c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        c.keyframe_insert("location", frame=F(t)); c.keyframe_insert("rotation_euler", frame=F(t))
    return c
P = Vector((-1.45, .18, TOP)); Wv = Vector((-1.05, .25, TOP))
CH = ROOT + Vector((0, 0, 1.25))
jt = lambda i, dz=.13: JP[i] + Vector((0, 0, dz))
def jc(i, t0, t1, n):
    if i < 2: return cam(n, 35, [(t0, JP[i] + Vector((-.08, -.62, .34)), jt(i, .16)), (t1, JP[i] + Vector((-.05, -.5, .28)), jt(i, .17))])
    sx = -1 if i == 2 else 1
    return cam(n, 35, [(t0, JP[i] + Vector((sx*.22, -.6, .5)), jt(i, .17)), (t1, JP[i] + Vector((sx*.18, -.5, .44)), jt(i, .18))])
SC = Vector((1.91, 1.42, .9)); SCR = Vector((1.85, 1.70, .955))
SHOTS = [
 (0.00, cam("A_cel", 40, [(0, P + Vector((.03, -.2, .3)), P), (1.5, P + Vector((.02, -.15, .24)), P)])),
 (1.45, cam("B_cartera", 40, [(1.45, Wv + Vector((0, -.32, .34)), Wv + Vector((0, .02, .06))), (4.95, Wv + Vector((0, -.45, .55)), Wv + Vector((0, 0, .35)))])),
 (4.95, cam("C_cafe", 32, [(4.95, (1.55, -.35, 1.5), (.45, 2.1, 1.25)), (8.6, (1.35, .15, 1.45), (.45, 2.1, 1.25))])),
 (8.60, cam("D_frascos", 30, [(8.6, (1.91, .25, 1.38), SC), (15.5, (1.91, .38, 1.32), SC)])),
 (15.5, cam("E_billete", 30, [(15.5, (1.91, .3, 1.4), (1.91, 1.4, 1.12)), (17.6, (1.91, .36, 1.36), (1.91, 1.4, 1.1))])),
 (17.6, jc(0, 17.6, 27.0, "F_verde")),
 (27.0, cam("G_arbol", 35, [(27.0, JP[0] + Vector((-.1, -.6, .4)), jt(0, .28)), (32.2, JP[0] + Vector((-.12, -1.0, .65)), jt(0, .55))])),
 (32.2, jc(1, 32.2, 39.1, "H_azul")),
 (39.1, cam("I_no", 35, [(39.1, (.2, .75, 1.5), CH + Vector((0, 0, .1))), (44.2, (.25, .95, 1.5), CH + Vector((0, 0, .12)))])),
 (44.2, jc(2, 44.2, 50.2, "J_gris")),
 (50.2, jc(3, 50.2, 53.5, "K_amarillo")),
 (53.5, cam("L_brindis", 35, [(53.5, (.15, .85, 1.45), CH + Vector((0, 0, .15))), (54.5, (.2, 1.0, 1.45), CH + Vector((0, 0, .15)))])),
 (54.5, cam("M_laptop", 30, [(54.5, (1.85, .55, 1.25), SCR), (62.1, (1.85, 1.0, 1.1), SCR)])),
 (62.1, cam("N_atardecer", 30, [(62.1, (.75, .7, 1.45), (.45, 3.0, 1.55)), (66.3, (.7, 1.05, 1.5), (.45, 3.0, 1.6))])),
]
for t, c in SHOTS:
    m = S.timeline_markers.new(c.name, frame=F(t)); m.camera = c
S.camera = SHOTS[0][1]
S.frame_start = 1; S.frame_end = F(DUR); S.render.fps = FPS
S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 67
S.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/s/947719347072/scratchpad/v3d/video.blend")
print("OK frames", S.frame_end)
