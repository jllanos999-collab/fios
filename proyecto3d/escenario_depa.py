import bpy, math, random, sys
from mathutils import Vector
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def mat(name, col, rough=0.8, emit=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=rough
    if emit: b.inputs["Emission Color"].default_value=(*col,1); b.inputs["Emission Strength"].default_value=emit
    return m
def hexc(h): h=h.lstrip('#'); return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
M={k:mat(k,hexc(v[0]),v[1],v[2] if len(v)>2 else 0) for k,v in {
 "wall":("#F3E3C8",.9),"wall2":("#E9D2AE",.9),"floor":("#B9835A",.7),"rug":("#2F6F73",.95),
 "sofa":("#2B3A55",.9),"cushion":("#F2B544",.9),"wood":("#8A5A3B",.6),"woodl":("#C08A5E",.6),
 "metal":("#C9CED6",.3),"dark":("#1E2128",.5),"screen":("#7FD1FF",.4,2.5),"mug":("#FFFFFF",.4),
 "orange":("#F07C2A",.5),"plant":("#3E8E4E",.8),"pot":("#D9644A",.7),"sky":("#FFB979",1,1.2),
 "bld":("#6E7FA8",.9),"bld2":("#55658C",.9),"win":("#FFE2A6",1,3.0),"frame":("#FFFFFF",.6),
 "lamp":("#FFD27A",.5,6.0),"book1":("#D94F4F",.8),"book2":("#3E7CB1",.8),"book3":("#F2B544",.8),
 "money":("#2ECC71",.7)}.items()}
def box(name,loc,size,m,bev=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name
    o.scale=(size[0]/2,size[1]/2,size[2]/2); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(M[m])
    if bev:
        b=o.modifiers.new("b","BEVEL"); b.width=bev; b.segments=2
    return o
def cyl(name,loc,r,h,m,v=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=h,location=loc); o=bpy.context.object; o.name=name
    o.data.materials.append(M[m]); return o
# room: x right, y back, z up. Back wall at y=3, left wall x=-3
box("floor",(0,0,-.05),(8,8,.1),"floor")
box("rug",(0.3,0.2,0.01),(3.2,2.2,.02),"rug")
# back wall with window hole: build from pieces
W=3.0
box("wb_l",(-2.125,W,1.6),(2.75,.2,3.2),"wall"); box("wb_r",(2.475,W,1.6),(2.05,.2,3.2),"wall")
box("wb_b",(0.35,W,.35),(2.2,.2,.7),"wall"); box("wb_t",(0.35,W,2.85),(2.2,.2,.7),"wall")
box("wl",(-3.5,0,1.6),(.2,8,3.2),"wall2"); box("ceil",(0,0,3.25),(8,8,.1),"wall")
# window frame
for n,l,s in [("fl",(-0.75,W-.05,1.6),(.08,.3,1.8)),("fr",(1.45,W-.05,1.6),(.08,.3,1.8)),("fm",(0.35,W-.05,1.6),(.06,.25,1.8)),
              ("fb",(0.35,W-.12,.72),(2.3,.35,.08)),("ft",(0.35,W-.05,2.5),(2.3,.3,.08))]: box(n,l,s,"frame")
# sky + city outside
box("sky",(0.35,W+6,2),(14,.1,8),"sky")
for i in range(14):
    x=-3.5+i*0.62+random.uniform(-.1,.1); h=random.uniform(1.5,4.5)
    by=W+random.uniform(2.5,4.5); b=box(f"bld{i}",(x,by,h/2-0.3),(random.uniform(.4,.6),.5,h),random.choice(["bld","bld2"]))
    for j in range(int(h/0.45)):
        if random.random()<.45: box(f"w{i}_{j}",(x+random.uniform(-.12,.12),by-.26,0.2+j*0.42),(.1,.02,.14),"win")
# sofa (left), facing right-ish towards camera
box("sofa_base",(-1.6,1.2,.25),(2.2,.9,.5),"sofa",.06); box("sofa_back",(-1.6,1.6,.75),(2.2,.25,.7),"sofa",.06)
box("arm_l",(-2.75,1.2,.45),(.22,.9,.5),"sofa",.05); box("arm_r",(-.45,1.2,.45),(.22,.9,.5),"sofa",.05)
box("cush1",(-2.1,1.45,.75),(.45,.15,.45),"cushion",.06)
# desk right with laptop & mug
box("desk",(1.9,1.5,.74),(1.6,.75,.06),"woodl",.01)
for dx in (-.7,.7):
    for dy in (-.3,.3): box(f"leg{dx}{dy}",(1.9+dx,1.5+dy,.37),(.05,.05,.74),"dark")
box("lap_base",(1.75,1.45,.785),(.5,.34,.025),"dark",.008)
lid=box("lap_lid",(1.75,1.62,.95),(.5,.02,.33),"dark",.008); lid.rotation_euler.x=math.radians(-12)
scr=box("lap_scr",(1.75,1.605,.95),(.45,.005,.28),"screen"); scr.rotation_euler.x=math.radians(-12)
cyl("mug",(2.25,1.35,.82),.05,.11,"mug"); cyl("mugband",(2.25,1.35,.83),.052,.035,"orange")
box("chair_seat",(1.85,0.85,.45),(.5,.5,.06),"wood",.02); box("chair_back",(1.85,0.62,.75),(.5,.05,.55),"wood",.02)
# plant, lamp, shelf with books, coffee table, frames
cyl("pot",(-.3,2.6,.2),.18,.4,"pot",10)
for k in range(5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.22,location=(-.3+random.uniform(-.15,.15),2.6+random.uniform(-.1,.1),.55+k*.12)); o=bpy.context.object; o.data.materials.append(M["plant"])
cyl("lamp_pole",(2.9,2.5,.8),.025,1.6,"dark"); bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=.25,radius2=.12,depth=.3,location=(2.9,2.5,1.65)); bpy.context.object.data.materials.append(M["lamp"])
box("shelf",(-3.35,-.4,1.5),(.25,1.4,.05),"wood")
for i in range(8): box(f"bk{i}",(-3.3,-1.0+i*.16,1.66),(.18,.1,random.uniform(.2,.3)),random.choice(["book1","book2","book3"]))
box("ctable",(-1.4,.2,.22),(1.1,.6,.06),"woodl",.02)
for dx in (-.48,.48):
    for dy in (-.24,.24): box(f"cl{dx}{dy}",(-1.4+dx,.2+dy,.1),(.05,.05,.2),"woodl")
box("frame1",(-3.39,1.2,1.9),(.04,.8,.6),"frame"); box("art1",(-3.37,1.2,1.9),(.02,.7,.5),"money")
# placeholder character (to be replaced by the GLB)
ph=[]
def keep(o): ph.append(o); return o
keep(cyl("ph_legs",(-1.3,1.05,.55),.17,.5,"dark",10))
keep(cyl("ph_body",(-1.3,1.2,1.0),.22,.65,"book1",10))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.2,location=(-1.3,1.2,1.5)); keep(bpy.context.object).data.materials.append(M["wall"])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.23,location=(-1.3,1.25,1.58)); h=keep(bpy.context.object); h.scale=(1,1,.7); h.data.materials.append(M["metal"])
for s in (-1,1): keep(cyl(f"ph_hp{s}",(-1.3+s*.21,1.2,1.5),.08,.06,"dark",10)).rotation_euler.y=math.radians(90)
for o in ph: o["placeholder"]=True
# lights
bpy.ops.object.light_add(type='SUN',location=(0,8,6)); sun=bpy.context.object; sun.data.energy=4.5; sun.data.color=(1,.78,.55)
sun.rotation_euler=(math.radians(55),0,math.radians(180)); sun.data.angle=math.radians(3)
bpy.ops.object.light_add(type='AREA',location=(0,-3,3)); a=bpy.context.object; a.data.energy=350; a.data.size=5; a.data.color=(1,.93,.85); a.rotation_euler=(math.radians(55),0,0)
bpy.ops.object.light_add(type='POINT',location=(2.9,2.5,1.5)); bpy.context.object.data.energy=60; bpy.context.object.data.color=(1,.8,.5)
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(1,.85,.7,1); w.node_tree.nodes["Background"].inputs[1].default_value=.35
# camera
bpy.ops.object.camera_add(); cam=bpy.context.object; S.camera=cam; cam.data.lens=28
S.render.resolution_x=1080; S.render.resolution_y=1920
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
