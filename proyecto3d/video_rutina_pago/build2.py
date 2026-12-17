# Video 2 "Rutina para cada día de pago": línea de tiempo sincronizada con la voz (12 fps).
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
DUR = 81.9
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
M.update({"wood": bpy.data.materials["wood"], "woodl": bpy.data.materials["woodl"], "paper": mat("paper", "#F7F4EC", .8),
          "line": mat("line", "#9AA3B5", .8), "blue": mat("blue2", "#3E8EE8", .5), "grey": mat("grey2", "#8A93A3", .5),
          "redc": mat("redc", "#E53935", .4), "ora": mat("ora", "#FF8A2F", .4), "yel": mat("yel", "#F5C431", .4),
          "bulb": mat("bulb", "#FFE27A", .3, emit=2.0), "metal": mat("metal2", "#6E7480", .35, metal=.5),
          "steel": mat("steel", "#A9B0BB", .3, metal=.6), "pink": mat("pink", "#F06C9B", .6), "btc": mat("btc", "#F7931A", .35, metal=.3, emit=.3),
          "col": mat("col", "#ECE6DA", .7), "gr2": mat("gr2", "#3DBE5C", .5, emit=1.4), "dk": bpy.data.materials["dark"]})
DT = .77; C0 = Vector((1.91, 1.45, DT))

# ---------- personaje: C (3.8-7.3) y O (74.9-81.9) ----------
pose(3.8, yaw=-40); pose(4.0, yaw=8, pitch=2); pose(4.25, yaw=-8, pitch=2); pose(4.5, yaw=8, pitch=2); pose(4.75, yaw=0)
pose(5.4, r=R_LOW, pitch=-3); pose(6.0, r=R_SIP, pitch=-8); pose(6.7, r=R_SIP, pitch=-12, chest=-2); pose(7.3, r=R_LOW)
pose(74.9, r=R_LOW, pitch=4); pose(77.0, r=R_SIP, pitch=-6); pose(79.5, r=R_SIP, pitch=-8); pose(81.9, r=R_LOW)
arm.rotation_euler = (0, 0, ROTZ); arm.keyframe_insert("rotation_euler", frame=1); arm.keyframe_insert("rotation_euler", frame=F(74.8))
arm.rotation_euler = (0, 0, math.radians(165)); arm.keyframe_insert("rotation_euler", frame=F(74.9))
arm.location = ROOT; arm.keyframe_insert("location", frame=F(74.8))
arm.location = ROOT + Vector((0, 0.3, 0)); arm.keyframe_insert("location", frame=F(74.9))
for f in range(1, F(DUR)+1, 18):
    pb["spine"].rotation_euler = (math.radians(1.5*math.sin(f/18*math.pi)), 0, 0); pb["spine"].keyframe_insert("rotation_euler", frame=f)

def coin(loc, parent=None): return cyl(.032, .009, loc, M["gold"], v=10, parent=parent)
def drop(obj, t, z_from, z_to, dur_f=4):
    set_interp('LINEAR'); f0 = F(t)
    obj.scale = (0, 0, 0); obj.keyframe_insert("scale", frame=1); obj.keyframe_insert("scale", frame=f0-1)
    obj.scale = (1, 1, 1); obj.keyframe_insert("scale", frame=f0)
    l = obj.location.copy(); obj.location = (l.x, l.y, z_from); obj.keyframe_insert("location", frame=f0)
    obj.location = (l.x, l.y, z_to); obj.keyframe_insert("location", frame=f0 + dur_f); set_interp('BEZIER')

# ---------- A: celular ----------
TOP = .25
ph = empty((-1.45, .18, TOP), "phone"); ph.rotation_euler.z = math.radians(-12)
cube((.085, .17, .012), (0, 0, .006), M["phone"], parent=ph); cube((.075, .155, .002), (0, 0, .0125), M["pscr"], parent=ph)
card = empty((0, .02, .016), "card"); card.parent = ph
cube((.072, .05, .003), (0, .03, 0), M["card"], parent=card)
text("Depósito recibido", .0085, (0, .041, .003), M["dark"], parent=card, rot=(0, 0, 0))
text("+$1,000", .019, (0, .024, .003), M["green"], parent=card, rot=(0, 0, 0))
text("QUINCENA", .016, (0, -.05, .003), M["txt"], parent=card, rot=(0, 0, 0))
pop(card, 0.3)
set_interp('LINEAR')
for i, tt in enumerate([x/12 for x in range(2, 13)]):
    ph.rotation_euler.z = math.radians(-12 + (3 if i % 2 else -3)); ph.keyframe_insert("rotation_euler", frame=F(tt))
ph.rotation_euler.z = math.radians(-12); ph.keyframe_insert("rotation_euler", frame=F(1.15))
set_interp('BEZIER')
# ---------- B: cartera de la que se escapan monedas ----------
Wv = Vector((-1.05, .25, TOP))
wal = empty(Wv, "wallet"); wal.rotation_euler.z = math.radians(15)
cube((.2, .14, .012), (0, -.065, .006), M["leather"], parent=wal)
back = cube((.2, .012, .14), (0, .005, .07), M["leather2"], parent=wal); back.rotation_euler.x = math.radians(-20)
cube((.18, .004, .11), (0, -.002, .065), M["dark"], parent=wal).rotation_euler.x = math.radians(-20)
for c in range(8):
    cc = coin(Wv + Vector((0, -.05, .03))); f0 = F(1.6 + c*.18)
    cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=1); cc.keyframe_insert("scale", frame=f0-1)
    cc.scale = (1, 1, 1); cc.keyframe_insert("scale", frame=f0)
    cc.location = Wv + Vector((0, -.05, .03)); cc.keyframe_insert("location", frame=f0)
    a = random.uniform(-1.2, 1.2); cc.location = Wv + Vector((math.sin(a)*.35, -.05 + random.uniform(-.1, .15), .45 + random.uniform(0, .2)))
    cc.keyframe_insert("location", frame=f0 + 10)
    cc.rotation_euler = (0, 0, 0); cc.keyframe_insert("rotation_euler", frame=f0)
    cc.rotation_euler = (random.uniform(3, 8), random.uniform(2, 6), 0); cc.keyframe_insert("rotation_euler", frame=f0 + 10)
    cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=f0 + 11)
moth = empty(Wv + Vector((0, -.05, .03)), "moth")
ico(.012, (0, 0, 0), M["moth"], parent=moth).scale = (1, 2.2, 1)
wings = []
for sx in (-1, 1):
    w = empty((sx*.008, 0, 0), "wing"); w.parent = moth
    cube((.05, .035, .002), (sx*.025, 0, 0), M["moth"], parent=w); wings.append((w, sx))
set_interp('LINEAR')
for f in range(F(2.5), F(3.9)):
    for w, sx in wings: w.rotation_euler.y = math.radians(sx*(50 if f % 2 else -25)); w.keyframe_insert("rotation_euler", frame=f)
set_interp('BEZIER')
for tt, d in ((2.5, (0, -.05, .03)), (3.1, (.05, -.1, .22)), (3.8, (-.07, -.12, .42))):
    moth.location = Wv + Vector(d); moth.keyframe_insert("location", frame=F(tt))

# ---------- D: tablero con los 5 pasos ----------
board = empty(C0 + Vector((0, .05, 0)), "board")
cube((.52, .03, .64), (0, 0, .32), M["woodl"], parent=board)
STEPS = [("1", "NECESIDADES", M["grey"]), ("2", "EMERGENCIA", M["blue"]), ("3", "DEUDAS", M["redc"]), ("4", "INVERSIÓN", M["gr2"]), ("5", "RIESGO", M["ora"])]
for i, (n, w, mm) in enumerate(STEPS):
    row = empty((0, -.02, .55 - i*.115), f"row{i}"); row.parent = board
    cube((.085, .012, .085), (-.18, 0, 0), mm, parent=row); text(n, .06, (-.18, -.008, -.002), M["txt"], parent=row)
    cube((.3, .01, .07), (.05, 0, 0), M["paper"], parent=row); text(w, .036, (.05, -.007, -.001), M["dark"], parent=row)
    pop(row, 7.9 + i*.5)
# ---------- E/F: extractos y bandejas NECESITO / QUIERO ----------
trays = []
for sx, lab, mm in ((-1, "NECESITO", M["blue"]), (1, "QUIERO", M["pink"])):
    tr = empty(C0 + Vector((sx*.19, .05, 0)), "tray" + lab)
    cube((.32, .24, .015), (0, 0, .0075), mm, parent=tr)
    for dx, dy, sz in ((0, -.115, (.32, .01, .05)), (0, .115, (.32, .01, .05)), (-.155, 0, (.01, .24, .05)), (.155, 0, (.01, .24, .05))):
        cube(sz, (dx, dy, .025), mm, parent=tr)
    sign = empty((0, -.127, .028), "sign"); sign.parent = tr
    cube((.2, .006, .04), (0, 0, 0), M["dark"], parent=sign); text(lab, .028, (0, -.005, -.001), M["txt"], parent=sign)
    pop(tr, 12.0 if sx < 0 else 13.6); trays.append(tr)
papers = empty(C0 + Vector((0, -.2, 0)), "papers")
for k in range(6):
    p = empty((random.uniform(-.01, .01), random.uniform(-.01, .01), .004 + k*.004), f"paper{k}"); p.parent = papers
    p.rotation_euler.z = random.uniform(-.15, .15)
    cube((.14, .18, .003), (0, 0, 0), M["paper"], parent=p)
    for j in range(4): cube((.1, .012, .001), (0, .05 - j*.03, .002), M["line"], parent=p)
    drop(p, 15.0 + k*.18, .5, p.location.z)
# objetos que caen en cada bandeja
def house_obj(loc):
    h = empty(loc, "house"); cube((.09, .08, .07), (0, 0, .035), M["white"], parent=h)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.08, depth=.06, location=(0, 0, .1), rotation=(0, 0, math.pi/4)); add(bpy.context.object, M["roof"], h)
    cube((.022, .005, .04), (0, -.041, .02), M["dark"], parent=h); return h
def bulb_obj(loc):
    b = empty(loc, "bulb"); ico(.04, (0, 0, .07), M["bulb"], parent=b, sub=2); cyl(.022, .035, (0, 0, .02), M["steel"], parent=b); return b
def shield_obj(loc, s=.6):
    sh = empty(loc, "shield"); x = cyl(.07*s, .02, (0, 0, .07*s*1.25), M["blue"], v=6, parent=sh); x.rotation_euler.x = math.radians(90); x.scale = (1, 1.25, 1)
    y = cyl(.045*s, .025, (0, -.002, .07*s*1.25), M["white"], v=6, parent=sh); y.rotation_euler.x = math.radians(90); y.scale = (1, 1.25, 1); return sh
def pad_obj(loc):
    g = empty(loc, "pad"); cube((.12, .07, .025), (0, 0, .0125), M["dark"], parent=g)
    for dx, mm in ((.035, M["redc"]), (.05, M["yel"])): cyl(.008, .006, (dx, -.01 if mm == M["redc"] else .01, .027), mm, parent=g)
    cube((.025, .008, .004), (-.035, 0, .027), M["steel"], parent=g); cube((.008, .025, .004), (-.035, 0, .027), M["steel"], parent=g); return g
def bag_obj(loc):
    b = empty(loc, "bag"); cube((.08, .045, .09), (0, 0, .045), M["pink"], parent=b)
    bpy.ops.mesh.primitive_torus_add(major_radius=.022, minor_radius=.004, major_segments=10, minor_segments=4, location=(0, 0, .095), rotation=(math.pi/2, 0, 0))
    add(bpy.context.object, M["dark"], b); return b
L0 = trays[0].location; R0 = trays[1].location
items = [(house_obj(L0 + Vector((-.08, 0, .015))), 17.39), (bulb_obj(L0 + Vector((.01, .02, .015))), 18.01), (shield_obj(L0 + Vector((.09, -.02, .015))), 18.87),
         (pad_obj(R0 + Vector((-.05, 0, .015))), 19.5), (bag_obj(R0 + Vector((.07, .02, .015))), 19.9)]
for o, t0 in items: drop(o, t0, o.location.z + .45, o.location.z)
half = text("≤ 50%", .075, L0 + Vector((0, -.02, .26)), M["blue"]); pop(half, 21.6)
# ---------- G/H: caja fuerte y banco ----------
safe = empty(C0 + Vector((-.15, .02, 0)), "safe")
cube((.26, .24, .28), (0, 0, .14), M["metal"], parent=safe); cube((.22, .01, .24), (0, -.122, .14), M["steel"], parent=safe)
d = cyl(.035, .015, (.05, -.13, .16), M["dark"], parent=safe); d.rotation_euler.x = math.radians(90)
cube((.012, .012, .07), (-.07, -.132, .14), M["dark"], parent=safe); cube((.1, .03, .006), (0, 0, .283), M["dark"], parent=safe)
text("20%", .06, (0, -.13, .075), M["txt"], parent=safe)
pop(safe, 23.3)
for c in range(10):
    cc = coin(safe.location + Vector((random.uniform(-.02, .02), 0, .55))); f0 = F(26.1) + c*2
    set_interp('LINEAR')
    cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=1); cc.keyframe_insert("scale", frame=f0-1)
    cc.scale = (1, 1, 1); cc.keyframe_insert("scale", frame=f0); cc.rotation_euler = (math.radians(90), 0, 0)
    cc.location.z = DT + .65; cc.keyframe_insert("location", frame=f0); cc.location.z = DT + .29; cc.keyframe_insert("location", frame=f0 + 4)
    cc.scale = (1, 1, 1); cc.keyframe_insert("scale", frame=f0 + 4); cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=f0 + 5)
    set_interp('BEZIER')
bank = empty(C0 + Vector((.2, .08, 0)), "bank")
cube((.34, .22, .03), (0, 0, .015), M["col"], parent=bank); cube((.3, .18, .02), (0, 0, .04), M["col"], parent=bank)
for xx in (-.11, -.037, .037, .11): cyl(.018, .2, (xx, -.06, .15), M["white"], v=8, parent=bank)
cube((.3, .16, .03), (0, 0, .265), M["col"], parent=bank)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.18, depth=.17, location=(0, 0, .32), rotation=(math.radians(90), 0, 0))
roof = add(bpy.context.object, M["col"], bank); roof.scale = (1, .45, 1)
text("BANCO", .035, (0, -.082, .265), M["dark"], parent=bank)
pop(bank, 29.6)
meses = text("META: 3–6 MESES", .055, C0 + Vector((0, -.05, .47)), M["dark"]); pop(meses, 33.2)
# ---------- I/J: tarjetas y método avalancha ----------
CARDS = [("28%", M["ora"]), ("45%", M["redc"]), ("12%", M["yel"])]
cards = []
X0 = [-.24, 0, .24]
for i, (pct, mm) in enumerate(CARDS):
    cd = empty(C0 + Vector((X0[i], 0, 0)), "card" + pct)
    body = empty((0, 0, .09), "cb"); body.parent = cd; body.rotation_euler.x = math.radians(-12)
    cube((.2, .012, .13), (0, 0, 0), mm, parent=body); cube((.2, .002, .025), (0, -.007, .035), M["dark"], parent=body)
    cube((.035, .002, .025), (-.06, -.007, -.005), M["yel"] if mm != M["yel"] else M["steel"], parent=body)
    text(pct, .045, (.035, -.009, -.03), M["txt"] if mm != M["yel"] else M["dark"], parent=body)
    cube((.1, .06, .03), (0, .02, .015), M["dark"], parent=cd)
    pop(cd, 38.44 + i*.25); cards.append(cd)
order = [1, 0, 2]   # 45, 28, 12 de izquierda a derecha
for slot, ci in enumerate(order):
    cd = cards[ci]; cd.keyframe_insert("location", frame=F(41.3))
    cd.location = C0 + Vector((X0[slot], 0, 0)); cd.keyframe_insert("location", frame=F(42.1))
for k, (ci, t0) in enumerate(((1, 42.9), (0, 43.8), (2, 44.6))):
    cd = cards[ci]; f0 = F(t0)
    set_interp('LINEAR')
    for j in range(4): cd.rotation_euler.y = math.radians(8 if j % 2 else -8); cd.keyframe_insert("rotation_euler", frame=f0 - 4 + j)
    cd.scale = (1, 1, 1); cd.keyframe_insert("scale", frame=f0); cd.scale = (1.3, .2, 0); cd.keyframe_insert("scale", frame=f0 + 2)
    set_interp('BEZIER')
fount = []
for c in range(14):
    cc = coin(C0 + Vector((0, 0, .02))); f0 = F(45.8) + (c % 5)
    set_interp('LINEAR')
    cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=1); cc.keyframe_insert("scale", frame=f0 - 1)
    cc.scale = (1.3, 1.3, 1.3); cc.keyframe_insert("scale", frame=f0)
    cc.location = C0 + Vector((0, 0, .02)); cc.keyframe_insert("location", frame=f0)
    a = c / 14 * 2 * math.pi; cc.location = C0 + Vector((math.cos(a)*.18, math.sin(a)*.12, .42 + (c % 3)*.06)); cc.keyframe_insert("location", frame=f0 + 6)
    cc.location = C0 + Vector((math.cos(a)*.3, math.sin(a)*.2, .01 + c*.001)); cc.keyframe_insert("location", frame=f0 + 12)
    cc.rotation_euler = (0, 0, 0); cc.keyframe_insert("rotation_euler", frame=f0); cc.rotation_euler = (6, 4, 0); cc.keyframe_insert("rotation_euler", frame=f0 + 12)
    set_interp('BEZIER'); fount.append(cc)
# ---------- K/L: laptop con S&P 500 y aportes automáticos ----------
for n in ("lap_base", "lap_lid", "lap_scr"): bpy.data.objects.remove(bpy.data.objects[n])
lapE = empty(Vector((1.85, 1.5, DT)), "laptop")
cube((.5, .34, .025), (0, 0, .0125), M["dk"], parent=lapE)
hinge = empty((0, .16, .025), "hinge"); hinge.parent = lapE; hinge.rotation_euler.x = math.radians(-14)
cube((.5, .02, .33), (0, 0, .165), M["dk"], parent=hinge); cube((.46, .004, .29), (0, -.011, .165), scrm, parent=hinge)
ui1 = empty((0, -.013, .165), "ui1"); ui1.parent = hinge
text("FONDO INDEXADO", .02, (0, -.005, .115), M["txt"], parent=ui1)
cube((.36, .002, .004), (0, -.003, -.1), M["uibg"], parent=ui1)
H = [.04, .06, .05, .08, .1, .09, .13, .16, .19]
for i, h in enumerate(H):
    be = empty((-.16 + i*.04, -.005, -.098), "bar"); be.parent = ui1
    cube((.026, .002, h), (0, 0, h/2), M["gr2"], parent=be)
    be.scale = (1, 1, .001); be.keyframe_insert("scale", frame=F(48.4 + i*.45)); be.scale = (1, 1, 1); be.keyframe_insert("scale", frame=F(48.4 + i*.45) + 5)
sp = text("S&P 500 ▲", .032, (-.07, -.007, .045), M["gr2"], parent=ui1); pop(sp, 54.3)
ui2 = empty((0, -.013, .165), "ui2"); ui2.parent = hinge
text("APORTE AUTOMÁTICO", .02, (0, -.005, .11), M["txt"], parent=ui2)
MES = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]
for i, m_ in enumerate(MES):
    x = -.15 + (i % 4)*.1; z = .05 - (i // 4)*.065
    cube((.085, .002, .05), (x, -.003, z), M["uibg"], parent=ui2)
    tile = empty((x, -.005, z), "tile"); tile.parent = ui2
    cube((.085, .002, .05), (0, 0, 0), M["gr2"], parent=tile); text(m_ + " ✓", .016, (0, -.003, 0), M["txt"], parent=tile)
    pop(tile, 56.1 + i*.22)
uis = set([ui1, ui2] + list(ui1.children_recursive) + list(ui2.children_recursive))
for x in [lapE] + list(lapE.children_recursive):
    if x not in uis: show(x, 47.3, 61.7, recursive=False)
show(ui1, 47.3, 55.95); show(ui2, 55.95, 61.7)
# ---------- M/N: negocio propio y Bitcoin ----------
stall = empty(C0 + Vector((0, .05, 0)), "stall")
cube((.3, .16, .12), (0, 0, .06), M["wood"], parent=stall)
for sx in (-1, 1): cube((.015, .015, .2), (sx*.14, -.07, .22), M["wood"], parent=stall); cube((.015, .015, .2), (sx*.14, .07, .22), M["wood"], parent=stall)
aw = empty((0, -.02, .33), "awning"); aw.parent = stall; aw.rotation_euler.x = math.radians(18)
for j in range(6): cube((.055, .2, .012), (-.1375 + j*.055, 0, 0), M["redc"] if j % 2 == 0 else M["white"], parent=aw)
sg = empty((0, -.082, .09), "sg"); sg.parent = stall
cube((.2, .006, .05), (0, 0, 0), M["paper"], parent=sg); text("MI NEGOCIO", .026, (0, -.004, -.001), M["dark"], parent=sg)
for k_ in range(3): coin((-.05 + k_*.05, -.02, .125 + 0), parent=stall)
pop(stall, 65.3)
btc = empty(C0 + Vector((0, .05, .22)), "btc")
bc = cyl(.11, .022, (0, 0, 0), M["btc"], v=24, parent=btc); bc.rotation_euler.x = math.radians(90)
text("₿", .13, (0, -.013, -.005), M["txt"], parent=btc)
pop(btc, 69.1)
btc.rotation_euler.z = 0; btc.keyframe_insert("rotation_euler", frame=F(69.1)); btc.rotation_euler.z = math.radians(360); btc.keyframe_insert("rotation_euler", frame=F(70.2))
btc.scale = (1, 1, 1); btc.keyframe_insert("scale", frame=F(72.8)); btc.scale = (.55, .55, .55); btc.keyframe_insert("scale", frame=F(73.6))
five = text("MÁX. 5%", .05, C0 + Vector((0, 0, .02)), M["ora"]); five.rotation_euler = (math.radians(70), 0, 0); pop(five, 69.1)

# visibilidad de cada grupo
show(board, 7.3, 11.1)
for o in trays + [papers, half] + [o for o, _ in items]: show(o, 11.1, 23.1)
show(safe, 23.1, 35.6); show(bank, 29.4, 35.6); show(meses, 29.4, 35.6)
for o in cards: show(o, 35.6, 47.3)
for o in fount: show(o, 35.6, 47.3, recursive=False)
show(stall, 61.7, 68.1); show(btc, 68.1, 74.9); show(five, 68.1, 74.9)
for c in [o for o in bpy.data.objects if o.name.startswith("Cylinder") and o.parent is None and o.material_slots and o.material_slots[0].material == M["gold"] and o not in fount]:
    if (c.location - Wv).length < .2 or c.location.z < .9 and abs(c.location.x + 1.05) < .5: show(c, 0, 3.8, recursive=False)
    else: show(c, 23.1, 35.6, recursive=False)

# ---------- atardecer ----------
sky = bpy.data.materials["sky"].node_tree.nodes["Principled BSDF"]
sun = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][0]
wb = S.world.node_tree.nodes["Background"]
def lightkey(f, skyc, sunc, sune, worldc):
    sky.inputs["Base Color"].default_value = (*hexc(skyc), 1); sky.inputs["Emission Color"].default_value = (*hexc(skyc), 1)
    sky.inputs["Base Color"].keyframe_insert("default_value", frame=f); sky.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
    sun.data.color = hexc(sunc); sun.data.energy = sune; sun.data.keyframe_insert("color", frame=f); sun.data.keyframe_insert("energy", frame=f)
    wb.inputs[0].default_value = (*hexc(worldc), 1); wb.inputs[0].keyframe_insert("default_value", frame=f)
lightkey(F(74.8), "#8FCBF2", "#FFC88C", 4.5, "#FFD9B3")
lightkey(F(74.9), "#FF9A62", "#FF8A4C", 3.0, "#FFB38A")
lightkey(F(81.9), "#F2708A", "#FF7A45", 2.6, "#FFA07A")

# ---------- cámaras ----------
def cam(name, lens, keys):
    cd = bpy.data.cameras.new(name); cd.lens = lens; c = bpy.data.objects.new(name, cd); S.collection.objects.link(c)
    for t, loc, tgt in keys:
        c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        c.keyframe_insert("location", frame=F(t)); c.keyframe_insert("rotation_euler", frame=F(t))
    return c
def dc(name, t0, t1, tgt, d0=.95, d1=.75, h0=.42, h1=.36, lens=32):
    tgt = Vector(tgt)
    return cam(name, lens, [(t0, tgt + Vector((0, -d0, h0)), tgt), (t1, tgt + Vector((0, -d1, h1)), tgt)])
P = Vector((-1.45, .18, TOP)); CH = ROOT + Vector((0, 0, 1.25)); SCR = Vector((1.85, 1.70, .955))
SHOTS = [
 (0.0, cam("A_cel", 40, [(0, P + Vector((.03, -.2, .3)), P), (1.4, P + Vector((.02, -.15, .24)), P)])),
 (1.4, cam("B_cartera", 40, [(1.4, Wv + Vector((0, -.4, .3)), Wv + Vector((0, 0, .12))), (3.8, Wv + Vector((0, -.55, .5)), Wv + Vector((0, 0, .3)))])),
 (3.8, cam("C_cafe", 32, [(3.8, (1.55, -.35, 1.5), (.45, 2.1, 1.25)), (7.3, (1.35, .15, 1.45), (.45, 2.1, 1.25))])),
 (7.3, dc("D_tablero", 7.3, 11.1, C0 + Vector((0, .05, .32)), 1.1, .95, .12, .1)),
 (11.1, dc("E_extractos", 11.1, 17.3, C0 + Vector((0, -.02, .08)), 1.0, .85, .5, .45)),
 (17.3, dc("F_bandejas", 17.3, 23.1, C0 + Vector((0, .03, .08)), 1.0, .9, .6, .55)),
 (23.1, dc("G_caja", 23.1, 29.4, safe.location + Vector((0, 0, .18)), .85, .7, .3, .25)),
 (29.4, dc("H_banco", 29.4, 35.6, C0 + Vector((.03, .05, .22)), 1.05, .95, .3, .28)),
 (35.6, dc("I_tarjetas", 35.6, 40.7, C0 + Vector((0, 0, .1)), 1.3, 1.15, .35, .3)),
 (40.7, dc("J_avalancha", 40.7, 47.3, C0 + Vector((0, 0, .15)), 1.3, 1.2, .4, .36)),
 (47.3, cam("K_sp500", 30, [(47.3, (1.85, .6, 1.2), SCR), (55.95, (1.85, .95, 1.1), SCR)])),
 (55.95, cam("L_auto", 30, [(55.95, (1.85, 1.0, 1.08), SCR), (61.7, (1.85, 1.1, 1.05), SCR)])),
 (61.7, dc("M_negocio", 61.7, 68.1, C0 + Vector((0, .05, .18)), .95, .8, .25, .22)),
 (68.1, dc("N_bitcoin", 68.1, 74.9, C0 + Vector((0, .05, .2)), .8, .65, .1, .08)),
 (74.9, cam("O_atardecer", 30, [(74.9, (.75, .7, 1.45), (.45, 3.0, 1.55)), (81.9, (.7, 1.05, 1.5), (.45, 3.0, 1.6))])),
]
for t, c in SHOTS:
    m = S.timeline_markers.new(c.name, frame=F(t)); m.camera = c
S.camera = SHOTS[0][1]
S.frame_start = 1; S.frame_end = F(DUR); S.render.fps = FPS
S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 67
S.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/s/947719347072/scratchpad/v2/video2.blend")
print("OK frames", S.frame_end)
