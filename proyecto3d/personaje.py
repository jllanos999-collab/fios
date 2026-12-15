import bpy, math
from mathutils import Vector, Euler
def _mat(name, hexs, rough=0.9):
    if name in bpy.data.materials: return bpy.data.materials[name]
    h=hexs.lstrip('#'); c=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=rough
    return m
def build_character(origin=(0,0,0), name="Mascota"):
    C={"skin":_mat("c_skin","#F2C9A0"),"hair":_mat("c_hair","#BFC0D2",.7),"red":_mat("c_red","#9E1F24",.75),
       "red2":_mat("c_red2","#7E161B",.75),"black":_mat("c_black","#1C1C22"),"pants":_mat("c_pants","#25252C"),
       "boot":_mat("c_boot","#141418",.6),"grey":_mat("c_grey","#6B6E78",.4),"silver":_mat("c_silver","#C9CDD6",.3),
       "eye":_mat("c_eye","#111111",.5)}
    parts=[]
    def reg(o,bone,mat):
        o.data.materials.append(C[mat]); vg=o.vertex_groups.new(name=bone); vg.add(range(len(o.data.vertices)),1.0,'REPLACE'); parts.append(o); return o
    def limb(p1,p2,r1,r2,bone,mat,v=6):
        p1,p2=Vector(p1),Vector(p2); d=p2-p1
        bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r1,radius2=r2,depth=d.length,location=(p1+p2)/2)
        o=bpy.context.object; o.rotation_euler=Vector((0,0,1)).rotation_difference(d).to_euler(); return reg(o,bone,mat)
    def box(loc,size,bone,mat,rot=(0,0,0)):
        bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.scale=[s/2 for s in size]; return reg(o,bone,mat)
    def ico(loc,r,scale,bone,mat,sub=1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r,location=loc); o=bpy.context.object; o.scale=scale; return reg(o,bone,mat)
    J={"hips":(0,0,.95),"chest":(0,0,1.18),"neck":(0,0,1.43),"head":(0,0,1.52),"headtop":(0,0,1.80)}
    for s,sx in (("L",1),("R",-1)):
        J["sh"+s]=(sx*.24,0,1.38); J["el"+s]=(sx*.33,0,1.10); J["wr"+s]=(sx*.40,-.01,.86); J["hd"+s]=(sx*.43,-.015,.74)
        J["hp"+s]=(sx*.11,0,.9); J["kn"+s]=(sx*.13,0,.5); J["an"+s]=(sx*.15,0,.1); J["to"+s]=(sx*.15,-.18,.06)
    # torso / jacket
    t=limb((0,0,.84),(0,0,1.41),.2,.235,"chest","red",8); t.scale.y=.6
    limb((0,0,.95),(0,0,1.40),.18,.215,"chest","black",8).scale.y=.6   # shirt core
    box((0,-.128,1.2),(.19,.02,.42),"chest","black")
    box((0,-.13,1.385),(.06,.02,.05),"chest","skin",(0,0,0))
    for sx in (1,-1):
        box((sx*.105,-.135,1.33),(.05,.02,.16),"chest","red2",(0,sx*math.radians(25),0))   # lapels
        box((sx*.09,-.07,1.46),(.09,.025,.12),"chest","red",(math.radians(-12),0,sx*math.radians(-35)))  # popped collar
    box((0,-.128,.95),(.2,.03,.05),"hips","boot"); box((0,-.146,.95),(.06,.012,.04),"hips","grey")
    limb((0,0,.86),(0,0,.98),.19,.2,"hips","pants",8).scale.y=.6
    # neck + head
    limb(J["neck"],(0,0,1.53),.045,.045,"neck","skin",6)
    ico((0,-.005,1.62),.13,(1,.95,1.15),"head","skin")
    for sx in (1,-1): box((sx*.048,-.122,1.63),(.05,.012,.012),"head","eye",(0,sx*math.radians(-16),0))
    # hair
    ico((0,.015,1.70),.145,(1.05,1.05,.85),"head","hair")
    import random; random.seed(3)
    for i,ang in enumerate(range(-150,151,30)):
        a=math.radians(ang); bx=math.sin(a)*.13; by=-math.cos(a)*.13+.01
        if abs(ang)<=60: tip=(bx*1.1,by-.02,1.55+random.uniform(-.02,.02)); base=(bx*.8,by*.7,1.76)   # bangs
        else: tip=(bx*1.25,by*1.15+.02,1.50+random.uniform(-.03,.02)); base=(bx*.85,by*.8,1.72)
        limb(base,tip,.055,.0,"head","hair",4)
    for k in range(5): limb((random.uniform(-.06,.06),.02,1.76),(random.uniform(-.12,.12),random.uniform(-.05,.1),1.86),.05,0,"head","hair",4)
    # headphones
    for i in (0,1,7,8):
        a=math.radians(-90+i*22.5); box((math.sin(a)*.158,.01,1.63+math.cos(a)*.175),(.07,.035,.03),"head","boot",(0,a+math.pi/2,0))
    for sx in (1,-1):
        c=limb((sx*.135,0,1.62),(sx*.185,0,1.62),.06,.06,"head","silver",10); limb((sx*.18,0,1.62),(sx*.195,0,1.62),.04,.04,"head","grey",10)
    # arms
    for s,sx in (("L",1),("R",-1)):
        limb(J["sh"+s],J["el"+s],.08,.07,"upperarm."+s,"red",6)
        e=Vector(J["el"+s]); w=Vector(J["wr"+s]); cuff=e+(w-e)*.25
        limb(e-(w-e)*.08,cuff,.085,.082,"forearm."+s,"red2",6)
        limb(cuff,w,.05,.045,"forearm."+s,"skin",6)
        limb(w-(w-Vector(J["el"+s]))*.15,J["hd"+s],.06,.055,"hand."+s,"black",6)
        h=Vector(J["hd"+s]); limb(h,h+(h-w).normalized()*.06,.045,.025,"hand."+s,"skin",5)
        ico(J["sh"+s],.09,(1,1,1),"chest","red")
    # legs
    for s,sx in (("L",1),("R",-1)):
        limb(J["hp"+s],J["kn"+s],.13,.11,"thigh."+s,"pants",6); limb(J["kn"+s],(J["an"+s][0],0,.13),.11,.125,"shin."+s,"pants",6)
        box((J["an"+s][0],-.05,.07),(.17,.32,.14),"foot."+s,"boot")
    # join
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join(); body=bpy.context.object; body.name=name+"_body"
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    # armature
    bpy.ops.object.armature_add(enter_editmode=True,location=(0,0,0)); arm=bpy.context.object; arm.name=name; ad=arm.data
    eb=ad.edit_bones; eb.remove(eb[0])
    def bone(n,h,t,parent=None):
        b=eb.new(n); b.head=h; b.tail=t
        if parent: b.parent=eb[parent]; b.use_connect=False
    bone("hips",(0,0,.88),J["hips"]); bone("spine",J["hips"],J["chest"],"hips"); bone("chest",J["chest"],J["neck"],"spine")
    bone("neck",J["neck"],J["head"],"chest"); bone("head",J["head"],J["headtop"],"neck")
    for s in "LR":
        bone("upperarm."+s,J["sh"+s],J["el"+s],"chest"); bone("forearm."+s,J["el"+s],J["wr"+s],"upperarm."+s); bone("hand."+s,J["wr"+s],J["hd"+s],"forearm."+s)
        bone("thigh."+s,J["hp"+s],J["kn"+s],"hips"); bone("shin."+s,J["kn"+s],J["an"+s],"thigh."+s); bone("foot."+s,J["an"+s],J["to"+s],"shin."+s)
    bpy.ops.object.mode_set(mode='OBJECT')
    body.parent=arm; m=body.modifiers.new("arm","ARMATURE"); m.object=arm
    arm.location=origin
    return arm, body
if __name__=="__main__":
    import sys
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm,body=build_character()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
