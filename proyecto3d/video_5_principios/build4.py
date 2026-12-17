# Video 4 "5 principios honestos para construir riqueza" (12 fps).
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
DUR = 85.6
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

X0 = C0 + Vector((0, .05, 0))
M.update({"cookie": mat("cookie", "#C98A4B", .8), "choc": mat("choc", "#4A2C1A", .7), "sand": mat("sand", "#F2C46B", .7, emit=.3),
          "vault": mat("vault", "#5B6270", .35, metal=.6), "door": mat("doorm", "#8D5A3B", .7), "cap": mat("cap", "#1E2230", .6),
          "screen": mat("scr4", "#1D2B4F", .4, emit=1.0), "greyp": mat("greyp", "#9EA3AD", .7), "greenp": mat("greenp", "#2E9E5B", .55)})
# ================= A: desde cero (0-5.26) =================
mA = mascot(X0 + Vector((0, 0, 0)), 1.4); pop(mA, 0.1, 1.4)
la1 = label("SIN CONTACTOS", .032, X0 + Vector((-.06, -.02, .50)), M["grey"]); pop(la1, 1.75)
la2 = label("SIN CAPITAL", .032, X0 + Vector((.07, -.02, .41)), M["grey"]); pop(la2, 2.75)
la3 = label("SIN TÍO RICO", .032, X0 + Vector((-.05, -.02, .32)), M["grey"]); pop(la3, 3.73)
ok = label("BIEN.", .045, X0 + Vector((.11, -.06, .22)), M["gr2"]); pop(ok, 5.0)
hop(mA, 5.0, X0 + Vector((0, 0, 0)), .08, .3)
grp("A", 0, 5.26, mA, la1, la2, la3, ok)
# ================= C: afila tu hacha (10.37-17.96) =================
axe = empty(X0 + Vector((-.08, 0, .02)), "axe"); axe.rotation_euler = (0, math.radians(-20), 0)
cyl(.014, .5, (0, 0, .25), M["leather"], v=8, parent=axe)
blade = empty((0, 0, .44), "blade"); blade.parent = axe
cube((.06, .03, .1), (.04, 0, 0), M["steel"], parent=blade)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.07, depth=.03, location=(.1, 0, 0), rotation=(math.pi/2, 0, math.radians(30))); add(bpy.context.object, M["steel"], blade)
pop(axe, 10.5)
keys(axe, "rotation_euler", [(10.5, (0, math.radians(-20), 0)), (11.2, (0, math.radians(-20), 0)), (12.4, (0, math.radians(-20), math.radians(360)))])
sparks = []
for j in range(8):
    sp = ico(.012, X0 + Vector((-.02 + random.uniform(-.06, .1), -.05, .42 + random.uniform(-.08, .1))), M["bulb"], sub=1)
    pop(sp, 11.3 + j*.12); sp.scale = (1, 1, 1); sp.keyframe_insert("scale", frame=F(11.3 + j*.12) + 5)
    sp.scale = (0, 0, 0); sp.keyframe_insert("scale", frame=F(11.3 + j*.12) + 8); sparks.append(sp)
shop = house3(X0 + Vector((.19, 0, 0)), 1.6); pop(shop, 12.6, 1.6)
wait = label("AÚN NO", .03, X0 + Vector((.18, -.06, .32)), M["redc"]); pop(wait, 13.3)
hb = label("1-2 HABILIDADES", .036, X0 + Vector((0, -.06, .62)), M["gr2"]); pop(hb, 14.1)
grp("C", 10.37, 17.96, axe, shop, wait, hb, *sparks)
# ================= D: habilidades -> puertas (17.96-26.88) =================
SK = [("EDICIÓN DE VIDEO", M["ora"], 17.96), ("VENTAS", M["blue"], 19.11), ("PROGRAMACIÓN", M["purp"], 19.86), ("COPYWRITING", M["teal"], 21.18)]
blocks = []
for i, (w, mm, t0) in enumerate(SK):
    bl = empty(X0 + Vector((-.11, 0, .09*i)), "blk"); cube((.34, .12, .085), (0, 0, .0425), mm, parent=bl)
    text(w, .03, (0, -.062, .042), M["txt"], parent=bl)
    drop(bl, t0, bl.location.z + .5, bl.location.z); blocks.append(bl)
dfr = empty(X0 + Vector((.19, .02, 0)), "doorf")
cube((.02, .04, .36), (-.1, 0, .18), M["woodl"], parent=dfr); cube((.02, .04, .36), (.1, 0, .18), M["woodl"], parent=dfr)
cube((.22, .04, .02), (0, 0, .37), M["woodl"], parent=dfr); cube((.19, .01, .34), (0, -.03, .17), M["bulb"], parent=dfr)
hinge = empty((-.095, -.03, 0), "hinge"); hinge.parent = dfr
cube((.19, .02, .34), (.095, -.012, .17), M["door"], parent=hinge); cyl(.01, .02, (.17, -.03, .17), M["gold"], parent=hinge).rotation_euler.x = math.pi/2
pop(dfr, 22.5)
keys(hinge, "rotation_euler", [(23.5, (0, 0, 0)), (24.1, (0, 0, math.radians(100)))])
cts = []
for j in range(3):
    p = pawn(X0 + Vector((.19, .06, 0)), M["blue"], M["goldt"], 1.0); show(p, 24.9 + j*.35)
    keys(p, "location", [(24.9 + j*.35, X0 + Vector((.19, .06, 0))), (25.6 + j*.35, X0 + Vector((.06 + j*.07, -.12, 0)))]); cts.append(p)
lc = label("CONTACTOS", .034, X0 + Vector((.08, -.08, .5)), M["blue"]); pop(lc, 25.7)
grp("D", 17.96, 26.88, dfr, lc, *blocks)
for p in cts:
    for x in [p] + list(p.children_recursive): x.hide_render = True; x.keyframe_insert("hide_render", frame=F(26.88))
# ================= E: torre de galletas (26.88-35.31) =================
tower = empty(X0 + Vector((0, 0, 0)), "tower"); ck = []
for i in range(7):
    c = empty((random.uniform(-.008, .008), random.uniform(-.008, .008), .012 + i*.026), "ck"); c.parent = tower
    cyl(.07, .024, (0, 0, 0), M["cookie"], v=14, parent=c)
    for j in range(4):
        a = j*1.7 + i; ico(.009, (math.cos(a)*.04, math.sin(a)*.04, .012), M["choc"], parent=c, sub=1)
    pop(c, 27.0 + i*.12); ck.append(c)
lt = label("NO SE TOCA", .034, X0 + Vector((0, -.05, .42)), M["redc"]); pop(lt, 28.4)
keys(tower, "rotation_euler", [(32.3, (0, 0, 0)), (32.6, (0, math.radians(6), 0)), (32.9, (0, math.radians(-7), 0)), (33.2, (0, math.radians(8), 0)), (33.5, (0, math.radians(-9), 0)), (33.8, (0, 0, 0))])
for i, c in enumerate(ck):
    l0 = c.location.copy(); keys(c, "location", [(34.1, l0)])
    end = Vector((random.uniform(-.25, .25), random.uniform(-.1, .1), .012))
    keys(c, "location", [(34.1 + i*.03, l0), (34.6 + i*.03, end)])
    keys(c, "rotation_euler", [(34.1, (0, 0, 0)), (34.6 + i*.03, (random.uniform(-.3, .3), random.uniform(-.3, .3), random.uniform(0, 3)))])
grp("E", 26.88, 35.31, tower, lt)
# ================= F: activos a largo plazo + bóveda (35.31-42.83) =================
hF = house3(X0 + Vector((-.25, .02, 0)), 1.3); pop(hF, 35.4, 1.3)
stk = empty(X0 + Vector((-.08, .02, 0)), "stk")
for i in range(6): coin((0, 0, .005 + i*.01), parent=stk)
pop(stk, 35.7)
arF = arrow_up(X0 + Vector((-.17, .1, 0)), M["gr2"], 1.4); pop(arF, 36.5, 1.4)
lp = label("LARGO PLAZO", .032, X0 + Vector((-.17, -.04, .48)), M["gr2"]); pop(lp, 36.9)
vault = empty(X0 + Vector((.2, .02, 0)), "vault"); cube((.2, .18, .2), (0, 0, .1), M["vault"], parent=vault)
vd = empty((-.1, -.092, 0), "vd"); vd.parent = vault
cube((.2, .015, .2), (.1, 0, .1), M["vault"], parent=vd); cyl(.035, .012, (.1, -.012, .1), M["gold"], parent=vd).rotation_euler.x = math.pi/2
pop(vault, 37.9)
keys(vd, "rotation_euler", [(37.9, (0, 0, math.radians(-110))), (39.1, (0, 0, math.radians(-110))), (39.6, (0, 0, 0))])
fly = []
for j in range(3):
    c = coin(X0 + Vector((-.08, .02, .1))); c.rotation_euler.x = math.pi/2; show(c, 38.3 + j*.2, 39.5)
    keys(c, "location", [(38.3 + j*.2, X0 + Vector((-.08, .02, .1 + j*.03))), (38.75 + j*.2, X0 + Vector((.2, .02, .1)))]); fly.append(c)
lv = label("COMO SI NO FUERA TUYO", .026, X0 + Vector((.06, -.08, .36)), M["dark"]); pop(lv, 39.7)
mF = mascot(X0 + Vector((.0, -.12, 0)), 1.0); pop(mF, 40.4)
for j in range(3): hop(mF, 40.8 + j*.5, X0 + Vector((.0, -.12, 0)), .06, .3)
lpr = label("A PRODUCIR", .03, X0 + Vector((0, -.15, .26)), M["ora"]); pop(lpr, 41.7)
grp("F", 35.31, 42.83, hF, stk, arF, lp, vault, lv, mF, lpr)
# ================= G: reloj de arena (42.83-48.82) =================
hg = empty(X0 + Vector((0, .03, 0)), "hg")
cyl(.13, .02, (0, 0, .01), M["woodl"], parent=hg); cyl(.13, .02, (0, 0, .47), M["woodl"], parent=hg)
for a in (0, 2.1, 4.2): cyl(.008, .46, (math.cos(a)*.115, math.sin(a)*.115, .24), M["woodl"], parent=hg)
for z, rot in ((.13, 0), (.35, math.pi)):
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=.1, radius2=.012, depth=.22, location=(0, 0, z), rotation=(rot, 0, 0)); add(bpy.context.object, M["glassl"], hg)
sandT = empty((0, 0, .3), "sandT"); sandT.parent = hg
bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=.085, radius2=.01, depth=.14, location=(0, 0, .04), rotation=(math.pi, 0, 0)); add(bpy.context.object, M["sand"], sandT)
sandB = empty((0, 0, .02), "sandB"); sandB.parent = hg
bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=.09, radius2=.0, depth=.1, location=(0, 0, .05)); add(bpy.context.object, M["sand"], sandB)
cyl(.004, .2, (0, 0, .14), M["sand"], v=6, parent=hg)
keys(sandT, "scale", [(43.0, (1, 1, 1)), (48.8, (.45, .45, .45))], 'LINEAR'); keys(sandB, "scale", [(43.0, (.4, .4, .4)), (48.8, (1, 1, 1))], 'LINEAR')
pop(hg, 43.0)
l20 = label("20 AÑOS", .04, X0 + Vector((0, -.08, .56)), M["blue"]); pop(l20, 46.1); show(l20, 46.1, 47.6)
ltv = label("TIEMPO = VENTAJA", .032, X0 + Vector((0, -.08, .56)), M["gr2"]); pop(ltv, 47.6)
grp("G", 42.83, 48.82, hg, ltv)
# ================= H: el qué dirán / fracasar = experimentar (48.82-55.47) =================
mH = mascot(X0 + Vector((0, 0, 0)), 1.3)
crowd = []; SYMH = ["¿Y SI FALLA?", "JA JA", "¿QUÉ DIRÁN?"]
for j, dx in enumerate((-.2, .2, -.13, .13)):
    p = pawn(X0 + Vector((dx, .12 - (j//2)*.06, 0)), M["greyp"], M["greyp"], 1.1); pop(p, 48.9 + j*.15, 1.1); crowd.append(p)
bbs = []
for j, (s, pos) in enumerate(zip(SYMH, ((-.22, .36), (.22, .4), (0, .55)))):
    b = label(s, .028, X0 + Vector((pos[0], -.02, pos[1])), M["white"], M["dark"]); pop(b, 49.3 + j*.3); show(b, 49.3 + j*.3, 51.0, True); bbs.append(b)
keys(mH, "rotation_euler", [(49.9, (0, 0, 0)), (50.1, (0, math.radians(5), 0)), (50.3, (0, math.radians(-5), 0)), (50.5, (0, math.radians(5), 0)), (50.7, (0, 0, 0)),
                             (51.4, (0, 0, 0)), (51.7, (0, math.radians(80), 0)), (52.9, (0, math.radians(80), 0)), (53.3, (0, 0, 0))])
lf = label("FRACASAR", .034, X0 + Vector((0, -.06, .42)), M["redc"]); show(lf, 51.5, 53.9); pop(lf, 51.5)
lx = label("= EXPERIMENTAR ✓", .034, X0 + Vector((0, -.06, .42)), M["gr2"]); pop(lx, 53.9)
grp("H", 48.82, 55.47, mH, lx, *crowd)
for p in crowd + bbs + [lf]:
    for x in [p] + list(p.children_recursive): x.hide_render = True; x.keyframe_insert("hide_render", frame=F(55.47))
# ================= I: estudiante eterno + Dunning-Kruger (55.47-64.44) =================
mI = mascot(X0 + Vector((-.24, 0, 0)), 1.2); pop(mI, 55.6, 1.2)
cap = empty(X0 + Vector((-.24, 0, .4)), "cap")
cube((.1, .1, .008), (0, 0, 0), M["cap"], parent=cap); cyl(.03, .025, (0, 0, -.013), M["cap"], parent=cap); cyl(.004, .04, (.04, .04, -.02), M["goldt"], v=6, parent=cap)
keys(cap, "location", [(56.3, X0 + Vector((-.24, 0, .45))), (56.7, X0 + Vector((-.24, 0, .205)))]); show(cap, 56.3)
lse = label("ESTUDIANTE ETERNO", .03, X0 + Vector((0, -.08, .56)), M["blue"]); pop(lse, 56.7); show(lse, 56.7, 58.2)
dk = []; N = 40
def dkh(u): return .05 + .32*math.exp(-((u-.2)/.1)**2) + .25*max(0, (u-.45))/.55*.9 + .02
for i in range(N):
    u = i/(N-1); h = dkh(u)
    d_ = empty(X0 + Vector((-.13 + u*.44, .02, h)), "dk"); cube((.017, .017, .017), (0, 0, 0), M["ora"] if u < .35 else (M["grey"] if u < .5 else M["gr2"]), parent=d_)
    pop(d_, 58.3 + i*.035); dk.append(d_)
pk = label("¡YA SÉ TODO!", .026, X0 + Vector((-.03, -.05, .48)), M["ora"]); pop(pk, 59.7)
dkl = label("EFECTO DUNNING-KRUGER", .028, X0 + Vector((0, -.08, .6)), M["purp"]); pop(dkl, 62.2)
grp("I", 55.47, 64.44, mI, cap, pk, dkl, *dk)
for o in (lse, mI, cap): pass
# ================= J: libros, videos, mentores / obsoleto (64.44-70.89) =================
mJ = mascot(X0 + Vector((0, -.06, 0)), 1.2)
capJ = empty(X0 + Vector((0, -.06, .205)), "capJ")
cube((.1, .1, .008), (0, 0, 0), M["cap"], parent=capJ); cyl(.03, .025, (0, 0, -.013), M["cap"], parent=capJ)
books = empty(X0 + Vector((-.25, .03, 0)), "books")
for i, mm in enumerate((M["redc"], M["blue"], M["yel"], M["teal"])):
    cube((.16 - i*.01, .11, .03), (0, 0, .015 + i*.031), mm, parent=books)
drop(books, 64.44, .5, X0.z)
tab = empty(X0 + Vector((0, .1, .36)), "tab"); cube((.22, .012, .15), (0, 0, 0), M["dark"], parent=tab); cube((.2, .004, .13), (0, -.007, 0), M["screen"], parent=tab)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.035, depth=.004, location=(0, -.01, 0), rotation=(math.pi/2, 0, math.radians(-90))); add(bpy.context.object, M["white"], tab)
pop(tab, 65.24)
men = pawn(X0 + Vector((.2, .02, 0)), M["blue"], M["goldt"], 1.6); pop(men, 66.26, 1.6)
lm = label("MENTOR", .028, X0 + Vector((.17, -.04, .34)), M["goldt"]); pop(lm, 66.4)
for o in (books, tab, men, lm):
    for x in [o] + list(o.children_recursive): x.hide_render = False; x.keyframe_insert("hide_render", frame=F(67.5)); x.hide_render = True; x.keyframe_insert("hide_render", frame=F(67.6))
dust = empty(X0 + Vector((0, -.06, 0)), "dust"); cube((.16, .16, .26), (0, 0, .13), M["greyp"], parent=dust)
DM = mat("dustm", "#9EA3AD", .9, alpha=.75)
for x in dust.children_recursive:
    if x.type == "MESH": x.data.materials[0] = DM
pop(dust, 68.4)
lob = label("OBSOLETO", .04, X0 + Vector((0, -.12, .4)), M["redc"]); pop(lob, 69.6)
grp("J", 64.44, 70.89, mJ, capJ, dust, lob)
grp("Jx", 64.44, 67.6, books, tab, men, lm)
# ================= K: tu círculo (70.89-80.84) =================
K0 = X0 + Vector((0, .02, 0))
mK = mascot(K0, 1.2); pop(mK, 71.0, 1.2)
ringK = empty(K0, "ringK")
bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.006, major_segments=40, minor_segments=4, location=(0, 0, .004)); add(bpy.context.object, M["goldt"], ringK)
pop(ringK, 71.9)
greys, greens = [], []
for j in range(6):
    a = math.radians(j*60 + 30); pos = K0 + Vector((math.cos(a)*.2, math.sin(a)*.15, 0))
    g = pawn(pos, M["greyp"], M["greyp"], 1.0); pop(g, 71.2 + j*.1); g.hide_render = False
    for x in [g] + list(g.children_recursive): x.hide_render = False; x.keyframe_insert("hide_render", frame=F(73.6)); x.hide_render = True; x.keyframe_insert("hide_render", frame=F(73.7))
    gr = pawn(pos, M["greenp"], M["silv"], 1.0); pop(gr, 73.7 + j*.06)
    cc = coin(pos + Vector((0, 0, .2))); cc.rotation_euler.x = math.pi/2; pop(cc, 74.3 + j*.08)
    keys(cc, "rotation_euler", [(74.3, (math.pi/2, 0, 0)), (80.8, (math.pi/2, 0, math.radians(900)))], 'LINEAR')
    greys.append(g); greens += [gr, cc]
lai = label("AHORRAN E INVIERTEN", .03, K0 + Vector((0, -.08, .5)), M["gr2"]); pop(lai, 74.1)
cM = coin(K0 + Vector((0, 0, .26))); cM.rotation_euler.x = math.pi/2; pop(cM, 76.95)
keys(cM, "rotation_euler", [(76.95, (math.pi/2, 0, 0)), (80.8, (math.pi/2, 0, math.radians(700)))], 'LINEAR')
keys(ringK, "scale", [(78.4, (1, 1, 1)), (79.9, (1.6, 1.6, 1))])
arK = arrow_up(K0 + Vector((.3, .1, 0)), M["gr2"], 1.4); pop(arK, 79.5, 1.4)
lcr = label("GENTE QUE QUIERE CRECER", .028, K0 + Vector((0, -.1, .62)), M["blue"]); pop(lcr, 78.6)
grp("K", 70.89, 80.84, mK, ringK, lai, cM, arK, lcr, *greens)
for g in greys: show(g, 70.89, 73.7)

# ---------- personaje: B (5.26-10.37) y S (80.84-85.6) ----------
pose(5.26, r=R_LOW, yaw=-10); pose(6.2, r=R_SIP, pitch=-8); pose(7.0, r=R_SIP, pitch=-12, chest=-2); pose(7.8, r=R_LOW, pitch=0)
pose(8.6, yaw=8, pitch=5); pose(9.4, yaw=8, pitch=-3); pose(10.37, yaw=0)
pose(80.84, r=R_LOW, pitch=4); pose(82.2, r=R_SIP, pitch=-6); pose(84.0, r=R_SIP, pitch=-8); pose(85.6, r=R_LOW)
arm.rotation_euler = (0, 0, ROTZ); arm.keyframe_insert("rotation_euler", frame=1); arm.keyframe_insert("rotation_euler", frame=F(80.74))
arm.rotation_euler = (0, 0, math.radians(165)); arm.keyframe_insert("rotation_euler", frame=F(80.84))
arm.location = ROOT; arm.keyframe_insert("location", frame=F(80.74))
arm.location = ROOT + Vector((0, 0.3, 0)); arm.keyframe_insert("location", frame=F(80.84))
for f in range(1, F(DUR)+1, 18):
    pb["spine"].rotation_euler = (math.radians(1.5*math.sin(f/18*math.pi)), 0, 0); pb["spine"].keyframe_insert("rotation_euler", frame=f)
for name, (t0, t1, objs) in G.items():
    for o in objs: show(o, t0, t1)
sky = bpy.data.materials["sky"].node_tree.nodes["Principled BSDF"]
sun = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][0]
wb = S.world.node_tree.nodes["Background"]
def lightkey(f, skyc, sunc, sune, worldc):
    sky.inputs["Base Color"].default_value = (*hexc(skyc), 1); sky.inputs["Emission Color"].default_value = (*hexc(skyc), 1)
    sky.inputs["Base Color"].keyframe_insert("default_value", frame=f); sky.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
    sun.data.color = hexc(sunc); sun.data.energy = sune; sun.data.keyframe_insert("color", frame=f); sun.data.keyframe_insert("energy", frame=f)
    wb.inputs[0].default_value = (*hexc(worldc), 1); wb.inputs[0].keyframe_insert("default_value", frame=f)
lightkey(F(80.74), "#8FCBF2", "#FFC88C", 4.5, "#FFD9B3")
lightkey(F(80.84), "#FF9A62", "#FF8A4C", 3.0, "#FFB38A")
lightkey(F(85.6), "#F2708A", "#FF7A45", 2.6, "#FFA07A")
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
 (0.0, dc("A_cero", 0, 5.26, C0 + V(0, .05, .25), 1.0, .85, .2, .18)),
 (5.26, cam("B_cafe", 32, [(5.26, (1.55, -.35, 1.5), (.45, 2.1, 1.25)), (10.37, (1.35, .15, 1.45), (.45, 2.1, 1.25))])),
 (10.37, dc("C_hacha", 10.37, 17.96, C0 + V(0, .05, .3), 1.15, 1.0, .2, .18)),
 (17.96, dc("D_puertas", 17.96, 26.88, C0 + V(0, .05, .22), 1.1, .95, .3, .28)),
 (26.88, dc("E_galletas", 26.88, 35.31, C0 + V(0, .05, .17), .9, .75, .3, .26)),
 (35.31, dc("F_boveda", 35.31, 42.83, C0 + V(0, .05, .2), 1.1, .98, .35, .32)),
 (42.83, dc("G_arena", 42.83, 48.82, C0 + V(0, .05, .3), 1.05, .9, .15, .12)),
 (48.82, dc("H_quediran", 48.82, 55.47, C0 + V(0, .05, .25), 1.05, .92, .25, .22)),
 (55.47, dc("I_dk", 55.47, 64.44, C0 + V(0, .05, .3), 1.15, 1.02, .2, .18)),
 (64.44, dc("J_aprender", 64.44, 70.89, C0 + V(0, .05, .2), 1.0, .88, .3, .26)),
 (70.89, dc("K_circulo", 70.89, 80.84, C0 + V(0, .05, .25), 1.0, 1.1, .55, .62)),
 (80.84, cam("S_atardecer", 30, [(80.84, (.75, .7, 1.45), (.45, 3.0, 1.55)), (85.6, (.7, 1.05, 1.5), (.45, 3.0, 1.6))])),
]
for t, c in SHOTS:
    m = S.timeline_markers.new(c.name, frame=F(t)); m.camera = c
S.camera = SHOTS[0][1]
S.frame_start = 1; S.frame_end = F(DUR); S.render.fps = FPS
S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 67
S.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/s/947719347072/scratchpad/v4/video4c.blend")
print("OK frames", S.frame_end)
