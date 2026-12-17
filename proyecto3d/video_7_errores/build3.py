# Video 3 "7 errores que te alejan de ser rico" (12 fps).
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
DUR = 107.4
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
for n in ("lap_base", "lap_lid", "lap_scr"):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
M.update({"silv": mat("silv", "#C9CDD6", .3, metal=.3), "mred": mat("mred", "#C62828", .55), "water": mat("water", "#4FA3E8", .1, alpha=.35),
          "ice": mat("ice", "#EAF6FF", .3, emit=.15), "icebox": mat("icebox", "#BFE6FF", .05, alpha=.4), "mirror": mat("mirror", "#DCE6F0", .04, metal=1.0),
          "glassl": mat("glassl", "#CFEFFF", .05, alpha=.3), "teal": mat("teal", "#26A69A", .5), "purp": mat("purp", "#8E6CEF", .5),
          "rock": mat("rock", "#8C8F96", .9), "sofa": mat("sofa", "#3E7BD6", .8), "food": mat("food", "#F28C38", .7), "goldt": mat("goldt", "#F4B92E", .4, emit=.9)})
def wedge(r, h, a0, a1, m, parent=None, loc=(0, 0, 0), seg=14):
    vs = [(0, 0, 0), (0, 0, h)]
    for i in range(seg+1):
        a = a0 + (a1-a0)*i/seg; vs += [(r*math.cos(a), r*math.sin(a), 0), (r*math.cos(a), r*math.sin(a), h)]
    fs = [(0, 2, 3, 1), (0, 1, 2*seg+3, 2*seg+2)]
    for i in range(seg):
        b = 2 + 2*i; fs += [(b, b+2, b+3, b+1), (0, b+2, b), (1, b+1, b+3)]
    me = bpy.data.meshes.new("wedge"); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new("wedge", me); S.collection.objects.link(o); o.location = loc; return add(o, m, parent)
def pawn(loc, body=None, head=None, s=1.0, mascot=False, name="pawn"):
    p = empty(loc, name); p.scale = (s, s, s)
    cyl(.045, .016, (0, 0, .008), body or M["mred"], v=14, parent=p)
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=.04, radius2=.024, depth=.09, location=(0, 0, .06)); add(bpy.context.object, body or M["mred"], p)
    ico(.032, (0, 0, .128), head or M["silv"], parent=p, sub=2)
    if mascot:
        bpy.ops.mesh.primitive_torus_add(major_radius=.034, minor_radius=.006, major_segments=12, minor_segments=4, location=(0, 0, .13), rotation=(0, math.pi/2, 0))
        add(bpy.context.object, M["dark"], p)
        for sx in (-1, 1): cyl(.012, .012, (sx*.034, 0, .128), M["dark"], parent=p).rotation_euler.y = math.pi/2
        for j in range(5):
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.012, depth=.035, location=(-.02 + j*.01, .012, .162), rotation=(math.radians(-25), math.radians(-30 + j*15), 0))
            add(bpy.context.object, M["silv"], p)
    return p
def mascot(loc, s=1.0): return pawn(loc, M["mred"], M["silv"], s, True, "mini")
def label(body, size, loc, m_bg, m_txt=None, w=None, parent=None, h=None, depth=.008):
    e = empty(loc, "lab_" + body[:6]); e.parent = parent if parent else None
    w = w or (len(body)*size*.68 + size*.8); h = h or size*1.6
    m_bg = {M["gr2"]: M["green"], M["goldt"]: M["gold"]}.get(m_bg, m_bg)
    cube((w, depth, h), (0, 0, 0), m_bg, parent=e); text(body, size, (0, -depth/2-.002, -.001), m_txt or M["txt"], parent=e); return e
def keys(o, path, kv, interp='BEZIER'):
    set_interp(interp)
    for t, v in kv: setattr(o, path, v); o.keyframe_insert(path, frame=F(t))
    set_interp('BEZIER')
def hop(o, t0, to, hgt=.08, dur=.35):
    a = o.location.copy(); b = Vector(to); f0 = F(t0); f1 = F(t0+dur); fm = (f0+f1)//2
    o.location = a; o.keyframe_insert("location", frame=f0)
    o.location = (a+b)/2 + Vector((0, 0, hgt)); o.keyframe_insert("location", frame=fm)
    o.location = b; o.keyframe_insert("location", frame=f1)
def card3(loc, mm, parent=None, rot=0):
    c = empty(loc, "ccard"); c.parent = parent; c.rotation_euler.z = rot
    cube((.16, .1, .006), (0, 0, .003), mm, parent=c); cube((.16, .02, .002), (0, .025, .007), M["dark"], parent=c)
    cube((.03, .022, .002), (-.045, -.01, .007), M["yel"], parent=c); return c
def car(loc, s=1.0):
    c = empty(loc, "car"); c.scale = (s, s, s)
    cube((.3, .13, .045), (0, 0, .045), M["yel"], parent=c); cube((.14, .11, .04), (-.01, 0, .085), M["dark"], parent=c)
    cube((.06, .13, .01), (.15, 0, .05), M["yel"], parent=c)
    cube((.02, .13, .012), (-.15, 0, .1), M["dark"], parent=c); cube((.01, .01, .03), (-.145, .04, .085), M["dark"], parent=c); cube((.01, .01, .03), (-.145, -.04, .085), M["dark"], parent=c)
    for x in (-.09, .09):
        for y in (-.065, .065): w = cyl(.03, .025, (x, y, .03), M["dark"], v=12, parent=c); w.rotation_euler.x = math.pi/2
    for y in (-.04, .04): cube((.005, .02, .012), (.151, y, .05), M["bulb"], parent=c)
    return c
def house3(loc, s=1.0):
    h = house_obj(loc) if False else None
    h = empty(loc, "house"); h.scale = (s, s, s); cube((.09, .08, .07), (0, 0, .035), M["white"], parent=h)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.08, depth=.06, location=(0, 0, .1), rotation=(0, 0, math.pi/4)); add(bpy.context.object, M["roof"], h)
    cube((.022, .005, .04), (0, -.041, .02), M["dark"], parent=h); return h
def bag3(loc, mm=None):
    b = empty(loc, "bag"); cube((.08, .045, .09), (0, 0, .045), mm or M["pink"], parent=b)
    bpy.ops.mesh.primitive_torus_add(major_radius=.022, minor_radius=.004, major_segments=10, minor_segments=4, location=(0, 0, .095), rotation=(math.pi/2, 0, 0))
    add(bpy.context.object, M["dark"], b); return b
def coin(loc, parent=None): return cyl(.032, .009, loc, M["gold"], v=10, parent=parent)
def arrow_up(loc, mm, s=1.0):
    a = empty(loc, "arrow"); a.scale = (s, s, s)
    cube((.04, .03, .14), (0, 0, .07), mm, parent=a)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.06, depth=.07, location=(0, 0, .175), rotation=(0, 0, math.pi/4)); add(bpy.context.object, mm, a); return a
def drop(obj, t, z_from, z_to, dur_f=4):
    set_interp('LINEAR'); f0 = F(t)
    obj.scale = (0, 0, 0); obj.keyframe_insert("scale", frame=1); obj.keyframe_insert("scale", frame=f0-1)
    obj.scale = (1, 1, 1); obj.keyframe_insert("scale", frame=f0)
    l = obj.location.copy(); obj.location = (l.x, l.y, z_from); obj.keyframe_insert("location", frame=f0)
    obj.location = (l.x, l.y, z_to); obj.keyframe_insert("location", frame=f0 + dur_f); set_interp('BEZIER')

G = {}   # grupos de cada toma: nombre -> (objetos, t_on, t_off)
def grp(name, t0, t1, *objs): G.setdefault(name, [t0, t1, []])[2].extend(objs)

# ================= A: el carro del amigo (0-3.55) =================
cA = car(C0 + Vector((-.5, .05, 0)))
keys(cA, "location", [(0.15, C0 + Vector((-.55, .05, 0))), (0.9, C0 + Vector((-.05, .05, 0)))])
keys(cA, "rotation_euler", [(0.85, (0, 0, 0)), (0.95, (0, math.radians(-4), 0)), (1.1, (0, 0, 0))])
bA = bag3(C0 + Vector((.2, .12, 0)), M["purp"]); pop(bA, 1.4)
plate = empty(C0 + Vector((.2, -.1, 0)), "plate"); cyl(.07, .012, (0, 0, .006), M["white"], v=20, parent=plate)
ico(.035, (-.015, 0, .03), M["food"], parent=plate, sub=1); ico(.025, (.025, .01, .025), M["leaf"], parent=plate, sub=1); pop(plate, 2.3)
grp("A", 0, 3.55, cA, bA, plate)
# ================= C: tablero con los 7 errores (7.7-12.3) =================
board = empty(C0 + Vector((0, .05, 0)), "board")
cube((.66, .03, .98), (0, 0, .49), M["woodl"], parent=board)
text("7 ERRORES", .07, (0, -.02, .9), M["redc"], parent=board)
ERR = ["SOLO POR DINERO", "LUJO ANTES DE TIEMPO", "HACERLO TODO SOLO", "MIL OPINIONES", "DEJARTE GUIAR POR EL EGO", "CULPAR A LOS DEMÁS", "ZONA DE CONFORT"]
for i, w in enumerate(ERR):
    row = empty((0, -.02, .78 - i*.11), f"row{i}"); row.parent = board
    cube((.08, .012, .08), (-.26, 0, 0), M["redc"], parent=row); text(str(i+1), .055, (-.26, -.008, -.002), M["txt"], parent=row)
    cube((.46, .01, .075), (.04, 0, 0), M["paper"], parent=row); text(w, .03, (.04, -.007, -.001), M["dark"], parent=row)
    pop(row, 8.3 + i*.4)
grp("C", 7.7, 12.3, board)
# ================= D: camino A, trabajar solo por dinero (12.3-18.85) =================
D0 = C0 + Vector((0, .05, 0))
sgA = label("CAMINO A", .04, D0 + Vector((-.2, .12, .42)), M["grey"]); pop(sgA, 12.5)
case = empty(D0 + Vector((-.2, -.05, 0)), "case")
cube((.17, .06, .12), (0, 0, .06), M["grey"], parent=case); cube((.06, .02, .03), (0, 0, .13), M["dark"], parent=case)
cube((.17, .062, .01), (0, 0, .085), M["dark"], parent=case); pop(case, 13.2)
cA2 = coin(D0 + Vector((-.2, -.05, .2))); cA2.rotation_euler.x = math.pi/2; pop(cA2, 14.2)
keys(cA2, "rotation_euler", [(14.2, (math.pi/2, 0, 0)), (18.8, (math.pi/2, 0, math.radians(720)))], 'LINEAR')
barsA = []
HA = [.06, .11, .15, .16, .16, .16]
for i, h in enumerate(HA):
    be = empty(D0 + Vector((.02 + i*.055, .02, 0)), "barA"); cube((.04, .04, h), (0, 0, h/2), M["grey"], parent=be)
    be.scale = (1, 1, .001); be.keyframe_insert("scale", frame=F(15.3 + i*.35)); be.scale = (1, 1, 1); be.keyframe_insert("scale", frame=F(15.3 + i*.35) + 4)
    barsA.append(be)
est = label("ESTANCADO", .035, D0 + Vector((.16, -.02, .28)), M["redc"]); pop(est, 17.6)
grp("D", 12.3, 18.85, sgA, case, cA2, est, *barsA)
# ================= E: camino B, torre de habilidades (18.85-24.85) =================
E0 = C0 + Vector((0, .05, 0))
sgB = label("CAMINO B", .04, E0 + Vector((0, .1, .62)), M["gr2"]); pop(sgB, 19.0)
SK = [("VENTAS", M["blue"], 21.38), ("PROGRAMACIÓN", M["purp"], 22.22), ("EDICIÓN DE VIDEO", M["ora"], 23.47)]
blocks = []
for i, (w, mm, t0) in enumerate(SK):
    bl = empty(E0 + Vector((0, 0, .1*i)), "blk"); cube((.4, .12, .095), (0, 0, .0475), mm, parent=bl)
    text(w, .035, (0, -.062, .047), M["txt"], parent=bl)
    drop(bl, t0, bl.location.z + .5, bl.location.z); blocks.append(bl)
arrB = arrow_up(E0 + Vector((.27, .02, 0)), M["gr2"], 1.3); pop(arrB, 19.9, 1.3)
mE = mascot(E0 + Vector((-.26, 0, 0)), 1.2); pop(mE, 18.9, 1.2)
hop(mE, 24.1, E0 + Vector((0, 0, .3)), .15, .45)
grp("E", 18.85, 24.85, sgB, arrB, mE, *blocks)
# ================= F: tu parte del negocio (24.85-28.85) =================
F0 = C0 + Vector((0, .05, .25))
pie = empty(F0, "pie"); pie.rotation_euler.x = math.radians(70)
wedge(.2, .05, math.radians(80), math.radians(380), M["blue"], parent=pie)
gw = empty((0, 0, 0), "gw"); gw.parent = pie
wedge(.2, .05, math.radians(20), math.radians(80), M["goldt"], parent=gw)
pop(pie, 25.1)
keys(gw, "location", [(26.7, (.25, .25, .15)), (27.3, (.02, .02, 0))])
gw.scale = (0, 0, 0); gw.keyframe_insert("scale", frame=F(26.6)); gw.scale = (1, 1, 1); gw.keyframe_insert("scale", frame=F(26.7))
neg = label("NEGOCIO", .04, F0 + Vector((0, 0, .32)), M["blue"]); pop(neg, 25.5)
tp = label("TU PARTE", .035, F0 + Vector((.08, -.14, .2)), M["goldt"], M["dark"]); pop(tp, 27.4)
grp("F", 24.85, 28.85, pie, neg, tp)
# ================= G: lujo y deudas (28.85-35.95) =================
G0 = C0 + Vector((0, .05, 0))
cG = car(G0 + Vector((0, 0, 0))); pop(cG, 29.8)
bG = bag3(G0 + Vector((-.24, -.03, 0)), M["purp"]); pop(bG, 30.3)
watch = empty(G0 + Vector((.24, -.04, 0)), "watch"); bpy.ops.mesh.primitive_torus_add(major_radius=.04, minor_radius=.008, location=(0, 0, .04), rotation=(math.pi/2, 0, 0))
add(bpy.context.object, M["gold"], watch); x = cyl(.028, .012, (0, 0, .04), M["goldt"], v=16, parent=watch); x.rotation_euler.x = math.pi/2; pop(watch, 30.7)
debt = []
for k_ in range(14):
    c = card3(G0 + Vector((random.uniform(-.22, .22), random.uniform(-.1, .08), 0)), random.choice([M["redc"], M["redc"], M["ora"]]))
    z = .06 + (k_ % 5)*.025 + (.05 if abs(c.location.x - G0.x) < .15 else 0)
    c.rotation_euler = (random.uniform(-.3, .3), random.uniform(-.3, .3), random.uniform(0, 3))
    c.location.z = G0.z + z; drop(c, 34.2 + k_*.08, c.location.z + .5, c.location.z); debt.append(c)
grp("G", 28.85, 35.95, cG, bG, watch, *debt)
# ================= H: activos que pagan los lujos (35.95-42.4) =================
H0 = C0 + Vector((0, .05, 0))
stack = empty(H0 + Vector((-.24, 0, 0)), "stack")
for j in range(6): cyl(.04, .012, (0, 0, .006 + j*.013), M["gold"], v=14, parent=stack)
pop(stack, 36.5)
arrH = arrow_up(H0 + Vector((-.06, 0, 0)), M["gr2"]); pop(arrH, 37.9)
hH = house3(H0 + Vector((.1, 0, 0)), 1.3); pop(hH, 38.5, 1.3)
ped = empty(H0 + Vector((.3, -.02, 0)), "ped"); cyl(.09, .04, (0, 0, .02), M["white"], v=20, parent=ped)
cH = car(H0 + Vector((.3, -.02, .04)), .45); pop(ped, 40.0); pop(cH, 41.0, .45)
act = label("ACTIVOS", .035, H0 + Vector((-.08, .04, .32)), M["gr2"]); pop(act, 36.8)
flow = []
for c_ in range(8):
    src = [stack, arrH, hH][c_ % 3].location; cc = coin(src + Vector((0, 0, .1)))
    f0 = F(40.1) + c_*2; set_interp('LINEAR')
    cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=1); cc.keyframe_insert("scale", frame=f0-1)
    cc.scale = (1, 1, 1); cc.keyframe_insert("scale", frame=f0); cc.keyframe_insert("location", frame=f0)
    cc.location = (src + cH.location)/2 + Vector((0, 0, .25)); cc.keyframe_insert("location", frame=f0 + 4)
    cc.location = cH.location + Vector((0, 0, .06)); cc.keyframe_insert("location", frame=f0 + 8)
    cc.keyframe_insert("scale", frame=f0 + 8); cc.scale = (0, 0, 0); cc.keyframe_insert("scale", frame=f0 + 9); set_interp('BEZIER'); flow.append(cc)
grp("H", 35.95, 42.4, stack, arrH, hH, ped, cH, act, *flow)
# ================= I: solo contra la roca / equipo (42.4-47.95) =================
I0 = C0 + Vector((0, .05, 0))
rock = ico(.13, I0 + Vector((.08, 0, .13)), M["rock"], sub=1); rock.name = "rock"
mI = mascot(I0 + Vector((-.12, 0, 0))); mI.rotation_euler.z = 0
set_interp('LINEAR')
for j in range(int((46.5-43.5)*6)):
    t_ = 43.5 + j/6; mI.rotation_euler.y = math.radians(12 if j % 2 else 18); mI.keyframe_insert("rotation_euler", frame=F(t_))
set_interp('BEZIER')
keys(rock, "location", [(43.5, rock.location.copy()), (45.5, rock.location + Vector((.015, 0, 0)))])
team = []
for j, (dx, dy, mm) in enumerate(((-.16, .1, M["blue"]), (-.16, -.1, M["teal"]), (-.24, .03, M["purp"]), (-.24, -.06, M["ora"]))):
    p = pawn(I0 + Vector((dx, dy, 0)), mm, M["skin"] if "skin" in M else M["white"]); pop(p, 46.6 + j*.1); team.append(p)
keys(rock, "location", [(47.0, rock.location.copy()), (47.9, rock.location + Vector((.4, 0, 0)))])
keys(rock, "rotation_euler", [(47.0, (0, 0, 0)), (47.9, (0, math.radians(170), 0))])
for o in [mI] + team: keys(o, "location", [(47.0, o.location.copy()), (47.9, o.location + Vector((.25, 0, 0)))])
grp("I", 42.4, 47.95, rock, mI, *team)
# ================= J: red de contactos y delegar (47.95-51.3) =================
J0 = C0 + Vector((0, .05, 0))
mJ = mascot(J0 + Vector((0, 0, 0))); net = [mJ]
for j in range(5):
    a = math.radians(90 + j*72 + 36); pos = J0 + Vector((math.cos(a)*.24, math.sin(a)*.15, 0))
    p = pawn(pos, [M["blue"], M["teal"], M["purp"], M["ora"], M["gr2"]][j], M["white"]); pop(p, 48.2 + j*.12); net.append(p)
    ln = empty(J0 + Vector((0, 0, .06)), "link"); d = pos - J0; L = d.length
    cube((L, .008, .008), (L/2, 0, 0), M["goldt"], parent=ln); ln.rotation_euler.z = math.atan2(d.y, d.x)
    ln.scale = (0, 1, 1); ln.keyframe_insert("scale", frame=F(48.5 + j*.12)); ln.scale = (1, 1, 1); ln.keyframe_insert("scale", frame=F(48.5 + j*.12) + 4); net.append(ln)
task = label("TAREA", .025, J0 + Vector((0, -.02, .22)), M["ora"]); pop(task, 49.2)
tgt = net[3].location
keys(task, "location", [(49.6, task.location.copy()), (50.3, tgt + Vector((0, -.02, .22)))])
grp("J", 47.95, 51.3, task, *net)
# ================= J2: modernizar el negocio del barrio (51.3-54.75) =================
K0 = C0 + Vector((-.12, .05, 0))
stall = empty(K0, "stall")
cube((.3, .16, .12), (0, 0, .06), M["wood"], parent=stall)
for sx in (-1, 1): cube((.015, .015, .2), (sx*.14, -.07, .22), M["wood"], parent=stall); cube((.015, .015, .2), (sx*.14, .07, .22), M["wood"], parent=stall)
aw = empty((0, -.02, .33), "awning"); aw.parent = stall; aw.rotation_euler.x = math.radians(18)
for j in range(6): cube((.055, .2, .012), (-.1375 + j*.055, 0, 0), M["teal"] if j % 2 == 0 else M["white"], parent=aw)
sgn = empty((0, -.082, .09), "sg"); sgn.parent = stall
cube((.2, .006, .05), (0, 0, 0), M["paper"], parent=sgn); text("TIENDITA", .026, (0, -.004, -.001), M["dark"], parent=sgn)
pop(stall, 51.4)
tab = empty(K0 + Vector((.25, -.02, 0)), "tablet"); tb = empty((0, 0, .02), "tb"); tb.parent = tab; tb.rotation_euler.x = math.radians(75)
cube((.2, .28, .012), (0, .14, 0), M["dark"], parent=tb); cube((.18, .25, .002), (0, .14, .007), M["ui"], parent=tb)
text("WEB", .03, (0, .23, .01), M["txt"], parent=tb, rot=(0, 0, 0))
for j in range(3): cube((.14, .04, .002), (0, .17 - j*.05, .009), [M["blue"], M["teal"], M["gr2"]][j], parent=tb)
cube((.12, .03, .004), (0, .03, .01), M["ora"], parent=tb); text("COMPRAR", .016, (0, .03, .013), M["txt"], parent=tb, rot=(0, 0, 0))
pop(tab, 52.5)
plus = label("+ INGRESOS", .03, K0 + Vector((.05, -.05, .5)), M["gr2"]); pop(plus, 53.4)
mJ2 = mascot(K0 + Vector((.24, -.18, 0)), .9); pop(mJ2, 51.6, .9)
grp("J2", 51.3, 54.75, stall, tab, plus, mJ2)
# ================= K: demasiadas opiniones (54.75-60.15) =================
L0_ = C0 + Vector((0, .05, 0))
mK = mascot(L0_, 1.3)
bub = []; SYM = ["?", "!", "$", "?", "NO", "SÍ", "!", "?", "YA", "$", "!!", "??"]
for j in range(12):
    a = math.radians(j*30 + 15); r_ = .22 + (j % 3)*.04
    pos = L0_ + Vector((math.cos(a)*r_, -.02 + (j % 2)*.04, .2 + math.sin(a)*.17 + .05))
    b = empty(pos, "bub"); s_ = ico(.05, (0, 0, 0), M["white"], parent=b, sub=2); s_.scale = (1.3, .5, 1)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.015, depth=.04, location=(-math.cos(a)*.05, 0, -math.sin(a)*.05 - .015), rotation=(0, math.radians(180) - a + math.pi/2, 0))
    add(bpy.context.object, M["white"], b)
    text(SYM[j], .04, (0, -.028, 0), M["dark"], parent=b); pop(b, 55.9 + j*.17); bub.append(b)
icebx = empty(L0_, "icebx"); cube((.14, .14, .22), (0, 0, .11), M["icebox"], parent=icebx); pop(icebx, 59.1)
grp("K", 54.75, 60.15, mK, *bub); grp("Kice", 54.75, 60.15, icebx)
# ================= L: solo mentores y la meta (60.15-65.3) =================
mL = mascot(L0_ + Vector((-.22, 0, 0)), 1.1)
mentors = []
for j, dx in enumerate((-.32, -.12)):
    b = empty(L0_ + Vector((dx, -.01, .3)), "mentor"); s_ = ico(.055, (0, 0, 0), M["goldt"], parent=b, sub=2); s_.scale = (1.5, .5, 1)
    text("MENTOR", .022, (0, -.03, 0), M["dark"], parent=b); pop(b, 60.4 + j*.3); mentors.append(b)
flag = empty(L0_ + Vector((.28, .02, 0)), "flag")
cyl(.006, .32, (0, 0, .16), M["dark"], parent=flag); cube((.13, .006, .08), (.065, 0, .27), M["redc"], parent=flag)
text("META", .03, (.065, -.005, .27), M["txt"], parent=flag); cyl(.04, .015, (0, 0, .0075), M["dark"], parent=flag); pop(flag, 61.4)
dots = []
for j in range(6):
    d_ = cyl(.012, .008, L0_ + Vector((.22 - j*.07, -.04, .004)), M["goldt"], v=10); pop(d_, 61.9 + j*.12); dots.append(d_)
chk = label("APLICA ✓", .035, L0_ + Vector((.05, -.05, .45)), M["gr2"]); pop(chk, 63.35)
grp("L", 60.15, 65.3, mL, flag, chk, *mentors, *dots)
# ================= M: el ego (65.3-67.2) =================
mM = mascot(C0 + Vector((0, .05, 0)), 1.5)
crown = empty(C0 + Vector((0, .05, .27)), "crown")
cyl(.04, .03, (0, 0, .015), M["goldt"], v=10, parent=crown)
for j in range(5):
    a = j*2*math.pi/5; bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.012, depth=.035, location=(math.cos(a)*.035, math.sin(a)*.035, .045))
    add(bpy.context.object, M["goldt"], crown)
pop(crown, 66.4)
keys(crown, "location", [(66.4, crown.location.copy()), (67.0, crown.location + Vector((0, 0, .02)))])
grp("M", 65.3, 67.2, mM, crown)
# ================= M2: iceberg (67.2-70.35) =================
W0 = C0 + Vector((0, .05, 0))
water = cube((.7, .45, .36), W0 + Vector((0, 0, .18)), M["water"])
ib = empty(W0, "iceberg")
tip = ico(.07, (0, 0, .38), M["ice"], parent=ib, sub=1); tip.scale = (1, 1, 1.3)
bulk = ico(.2, (0, 0, .18), M["ice"], parent=ib, sub=1); bulk.scale = (1.3, .9, .85)
ls1 = label("LO QUE SABES", .03, W0 + Vector((.2, -.05, .5)), M["blue"]); pop(ls1, 67.8)
ls2 = label("LO QUE TE FALTA", .03, W0 + Vector((0, -.25, .1)), M["dark"]); pop(ls2, 69.3)
grp("M2", 67.2, 70.35, water, ib, ls1, ls2)
# ================= N: pasos pequeños (70.35-74.7) =================
N0 = C0 + Vector((-.25, .05, 0))
steps = []
for j in range(6):
    st_ = cube((.08, .14, .035*(j+1)), N0 + Vector((j*.08, 0, .0175*(j+1))), M["woodl"]); steps.append(st_)
hm = label("HUMILDAD", .03, N0 + Vector((.2, .06, .42)), M["blue"]); pop(hm, 71.0)
mN = mascot(N0 + Vector((-.08, 0, 0)), .9)
for j in range(6): hop(mN, 72.1 + j*.33, N0 + Vector((j*.08, 0, .035*(j+1))), .06, .28)
grp("N", 70.35, 74.7, mN, hm, *steps)
# ================= O: la lupa que culpa (74.7-82.35) =================
O0 = C0 + Vector((0, .05, 0))
BL = [("GOBIERNO", M["grey"], -.2, 79.2), ("JEFE", M["blue"], 0, 80.45), ("SUERTE", M["purp"], .2, 81.5)]
blame = []
for w, mm, dx, t0 in BL:
    e = label(w, .03, O0 + Vector((dx, .04, .08)), mm, w=.185, h=.12); pop(e, t0); blame.append(e)
mO = mascot(O0 + Vector((0, -.12, 0)), .9); mO.rotation_euler.z = math.pi
lupa = empty(O0 + Vector((-.2, -.06, .17)), "lupa"); lupa.rotation_euler.x = math.radians(90)
bpy.ops.mesh.primitive_torus_add(major_radius=.07, minor_radius=.012, major_segments=20, minor_segments=6, location=(0, 0, 0)); add(bpy.context.object, M["dark"], lupa)
lg = cyl(.065, .006, (0, 0, 0), M["glassl"], v=20, parent=lupa)
hd = cube((.025, .12, .025), (.07, -.07, 0), M["wood"], parent=lupa); hd.rotation_euler.z = math.radians(45)
pop(lupa, 77.9)
keys(lupa, "location", [(78.9, O0 + Vector((-.2, -.06, .17))), (80.2, O0 + Vector((0, -.06, .17))), (81.3, O0 + Vector((.17, -.06, .17)))])
vict = label("VÍCTIMA", .045, O0 + Vector((0, .04, .4)), M["redc"]); pop(vict, 81.9)
grp("O", 74.7, 82.35, mO, lupa, vict, *blame)
# ================= P: el espejo (82.35-87.9) =================
P0 = C0 + Vector((0, .15, 0))
mir = empty(P0, "mirror")
fr = empty((0, 0, .3), "fr"); fr.parent = mir; fr.rotation_euler.x = math.radians(90); fr.scale = (1, 1.35, 1)
bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.02, major_segments=28, minor_segments=6, location=(0, 0, 0)); add(bpy.context.object, M["goldt"], fr)
cyl(.19, .01, (0, 0, 0), M["mirror"], v=28, parent=fr)
cube((.12, .08, .04), (0, 0, .02), M["wood"], parent=mir); cube((.03, .03, .05), (0, 0, .05), M["wood"], parent=mir)
pop(mir, 82.8)
mP = mascot(P0 + Vector((0, -.25, 0)), 1.0); mP.rotation_euler.z = math.pi
hab = label("HÁBITOS", .03, P0 + Vector((-.2, -.1, .2)), M["blue"]); pop(hab, 84.1)
acc = label("ACCIONES", .03, P0 + Vector((.2, -.1, .2)), M["teal"]); pop(acc, 85.2)
ctl = label("TÚ CONTROLAS ✓", .03, P0 + Vector((0, -.12, .62)), M["gr2"]); pop(ctl, 86.6)
grp("P", 82.35, 87.9, mir, mP, hab, acc, ctl)
# ================= Q: zona de confort y prisión (87.9-94.95) =================
Q0 = C0 + Vector((0, .05, 0))
sofa = empty(Q0, "sofa")
cube((.22, .14, .06), (0, 0, .03), M["sofa"], parent=sofa); cube((.22, .04, .14), (0, .05, .07), M["sofa"], parent=sofa)
for sx in (-1, 1): cube((.03, .14, .09), (sx*.11, 0, .045), M["sofa"], parent=sofa)
mQ = mascot(Q0 + Vector((0, -.01, .06)), .9)
ring = empty(Q0, "ring")
bpy.ops.mesh.primitive_torus_add(major_radius=.24, minor_radius=.01, major_segments=36, minor_segments=4, location=(0, 0, .005)); add(bpy.context.object, M["goldt"], ring)
pop(ring, 89.9)
cf = label("ZONA DE CONFORT", .028, Q0 + Vector((0, -.05, .42)), M["sofa"]); pop(cf, 90.3)
cage = empty(Q0 + Vector((0, 0, .5)), "cage")
for j in range(14):
    a = j*2*math.pi/14; cyl(.006, .34, (math.cos(a)*.24, math.sin(a)*.24, .17), M["dark"], v=6, parent=cage)
bpy.ops.mesh.primitive_torus_add(major_radius=.24, minor_radius=.008, major_segments=36, minor_segments=4, location=(0, 0, .34)); add(bpy.context.object, M["dark"], cage)
cage.scale = (0, 0, 0); cage.keyframe_insert("scale", frame=1); cage.keyframe_insert("scale", frame=F(93.2) - 1)
cage.scale = (1, 1, 1); cage.keyframe_insert("scale", frame=F(93.2))
keys(cage, "location", [(93.2, Q0 + Vector((0, 0, .5))), (93.55, Q0)])
grp("Q", 87.9, 94.95, sofa, mQ, ring, cf, cage)
# ================= R: expande tu círculo (94.95-103.15) =================
R0_ = C0 + Vector((0, .05, 0))
mR = mascot(R0_, 1.0)
ring2 = empty(R0_, "ring2")
bpy.ops.mesh.primitive_torus_add(major_radius=.12, minor_radius=.006, major_segments=40, minor_segments=4, location=(0, 0, .004)); add(bpy.context.object, M["goldt"], ring2)
keys(ring2, "scale", [(94.95, (1, 1, 1)), (100.9, (1, 1, 1)), (102.4, (3.0, 3.0, 1))])
rk = label("RIESGO CALCULADO", .034, R0_ + Vector((0, .05, .45)), M["ora"]); pop(rk, 95.4)
of = label("OFICIO", .036, R0_ + Vector((-.17, -.08, .16)), M["blue"]); pop(of, 97.2)
pr = label("PROYECTO", .036, R0_ + Vector((.17, -.08, .16)), M["purp"]); pop(pr, 98.6)
hop(mR, 97.4, R0_ + Vector((-.1, 0, 0)), .06, .3); hop(mR, 98.8, R0_ + Vector((.1, 0, 0)), .06, .35)
hop(mR, 101.6, R0_ + Vector((0, -.05, 0)), .1, .4)
grp("R", 94.95, 103.15, mR, ring2, rk, of, pr)

# ---------- personaje: B (3.55-7.7) y S (103.15-107.4) ----------
pose(3.55, r=R_LOW, yaw=-10); pose(4.4, r=R_SIP, pitch=-8); pose(5.2, r=R_SIP, pitch=-12, chest=-2); pose(5.9, r=R_LOW, pitch=0)
pose(6.4, yaw=8, pitch=5); pose(6.9, yaw=8, pitch=-3); pose(7.7, yaw=0)
pose(103.15, r=R_LOW, pitch=4); pose(104.6, r=R_SIP, pitch=-6); pose(106.2, r=R_SIP, pitch=-8); pose(107.4, r=R_LOW)
arm.rotation_euler = (0, 0, ROTZ); arm.keyframe_insert("rotation_euler", frame=1); arm.keyframe_insert("rotation_euler", frame=F(103.05))
arm.rotation_euler = (0, 0, math.radians(165)); arm.keyframe_insert("rotation_euler", frame=F(103.15))
arm.location = ROOT; arm.keyframe_insert("location", frame=F(103.05))
arm.location = ROOT + Vector((0, 0.3, 0)); arm.keyframe_insert("location", frame=F(103.15))
for f in range(1, F(DUR)+1, 18):
    pb["spine"].rotation_euler = (math.radians(1.5*math.sin(f/18*math.pi)), 0, 0); pb["spine"].keyframe_insert("rotation_euler", frame=f)
# visibilidad de grupos
for name, (t0, t1, objs) in G.items():
    for o in objs: show(o, t0, t1)
# ---------- atardecer ----------
sky = bpy.data.materials["sky"].node_tree.nodes["Principled BSDF"]
sun = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][0]
wb = S.world.node_tree.nodes["Background"]
def lightkey(f, skyc, sunc, sune, worldc):
    sky.inputs["Base Color"].default_value = (*hexc(skyc), 1); sky.inputs["Emission Color"].default_value = (*hexc(skyc), 1)
    sky.inputs["Base Color"].keyframe_insert("default_value", frame=f); sky.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
    sun.data.color = hexc(sunc); sun.data.energy = sune; sun.data.keyframe_insert("color", frame=f); sun.data.keyframe_insert("energy", frame=f)
    wb.inputs[0].default_value = (*hexc(worldc), 1); wb.inputs[0].keyframe_insert("default_value", frame=f)
lightkey(F(103.05), "#8FCBF2", "#FFC88C", 4.5, "#FFD9B3")
lightkey(F(103.15), "#FF9A62", "#FF8A4C", 3.0, "#FFB38A")
lightkey(F(107.4), "#F2708A", "#FF7A45", 2.6, "#FFA07A")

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
V = lambda *a: Vector(a)
SHOTS = [
 (0.0, dc("A_carro", 0, 3.55, C0 + V(0, .05, .08), .95, .8, .45, .4)),
 (3.55, cam("B_cafe", 32, [(3.55, (1.55, -.35, 1.5), (.45, 2.1, 1.25)), (7.7, (1.35, .15, 1.45), (.45, 2.1, 1.25))])),
 (7.7, dc("C_tablero", 7.7, 12.3, C0 + V(0, .05, .5), 1.45, 1.3, .05, .05)),
 (12.3, dc("D_caminoA", 12.3, 18.85, C0 + V(0, .05, .18), 1.1, .95, .35, .3)),
 (18.85, dc("E_caminoB", 18.85, 24.85, C0 + V(0, .05, .3), 1.15, 1.0, .2, .2)),
 (24.85, dc("F_parte", 24.85, 28.85, C0 + V(0, .05, .3), .9, .75, .3, .28)),
 (28.85, dc("G_lujo", 28.85, 35.95, C0 + V(0, .05, .1), .95, .78, .45, .42)),
 (35.95, dc("H_activos", 35.95, 42.4, C0 + V(.03, .05, .15), 1.15, 1.0, .4, .36)),
 (42.4, dc("I_roca", 42.4, 47.95, C0 + V(.1, .05, .12), 1.0, .9, .35, .32)),
 (47.95, dc("J_red", 47.95, 51.3, C0 + V(0, .05, .08), .9, .8, .65, .6)),
 (51.3, dc("J2_tienda", 51.3, 54.75, C0 + V(-.01, .05, .2), 1.0, .85, .3, .28)),
 (54.75, dc("K_opiniones", 54.75, 60.15, C0 + V(0, .05, .25), 1.0, .85, .15, .12)),
 (60.15, dc("L_mentores", 60.15, 65.3, C0 + V(0, .05, .2), 1.05, .95, .25, .22)),
 (65.3, dc("M_ego", 65.3, 67.2, C0 + V(0, .05, .17), .7, .55, .12, .1)),
 (67.2, cam("M2_iceberg", 32, [(67.2, C0 + V(0, -.9, .7), C0 + V(0, .05, .42)), (68.6, C0 + V(0, -.92, .62), C0 + V(0, .05, .38)), (70.35, C0 + V(0, -1.05, .2), C0 + V(0, .05, .22))])),
 (70.35, dc("N_pasos", 70.35, 74.7, C0 + V(-.05, .05, .15), .9, .78, .25, .22)),
 (74.7, dc("O_lupa", 74.7, 82.35, C0 + V(0, .05, .17), 1.05, .97, .3, .28)),
 (82.35, dc("P_espejo", 82.35, 87.9, C0 + V(0, .05, .3), 1.05, .92, .25, .22)),
 (87.9, dc("Q_confort", 87.9, 94.95, C0 + V(0, .05, .15), .95, .8, .45, .4)),
 (94.95, dc("R_circulo", 94.95, 103.15, C0 + V(0, .05, .12), .85, .95, .5, .6)),
 (103.15, cam("S_atardecer", 30, [(103.15, (.75, .7, 1.45), (.45, 3.0, 1.55)), (107.4, (.7, 1.05, 1.5), (.45, 3.0, 1.6))])),
]
for t, c in SHOTS:
    m = S.timeline_markers.new(c.name, frame=F(t)); m.camera = c
S.camera = SHOTS[0][1]
S.frame_start = 1; S.frame_end = F(DUR); S.render.fps = FPS
S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 67
S.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/s/947719347072/scratchpad/v3/video3.blend")
print("OK frames", S.frame_end)
