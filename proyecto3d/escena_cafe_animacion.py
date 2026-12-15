import bpy, math, sys, itertools
from mathutils import Vector
sys.path.insert(0,".")
bpy.ops.wm.open_mainfile(filepath="apt.blend")
for o in [o for o in bpy.data.objects if o.get("placeholder")]: bpy.data.objects.remove(o)
from character import build_character, _mat
arm,body=build_character(origin=(0,0,0))
S=bpy.context.scene; pb=arm.pose.bones
for b in pb: b.rotation_mode='XYZ'
def tailw(n): bpy.context.view_layer.update(); return arm.matrix_world@pb[n].tail
def solve(target, fixed={}):
    best=None
    for ux,uz,fx in itertools.product(range(-60,21,10),range(-60,11,10),range(-150,-19,10)):
        pb["upperarm.R"].rotation_euler=(math.radians(ux),0,math.radians(uz)); pb["forearm.R"].rotation_euler=(math.radians(fx),0,0)
        d=(tailw("hand.R")-Vector(target)).length
        if best is None or d<best[0]: best=(d,ux,uz,fx)
    return best
# poses in armature-local space (armature at origin, unrotated, facing -y)
P_low=solve((-0.30,-0.22,1.02)); P_sip=solve((-0.06,-0.22,1.50))
print("low",P_low,"sip",P_sip)
for b in pb: b.rotation_euler=(0,0,0)
# mug parented to right hand
def cylo(r,h,m,loc=(0,0,0),v=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=h,location=loc); o=bpy.context.object; o.data.materials.append(m); return o
mug=cylo(.055,.12,bpy.data.materials["mug"]); band=cylo(.057,.035,bpy.data.materials["orange"]); band.parent=mug
bpy.ops.mesh.primitive_torus_add(major_radius=.032,minor_radius=.008,major_segments=8,minor_segments=4,location=(.062,0,0),rotation=(math.pi/2,0,0)); h=bpy.context.object; h.data.materials.append(bpy.data.materials["mug"]); h.parent=mug
# place character near the window, facing camera a bit
arm.location=(0.55,2.15,0); arm.rotation_euler=(0,0,math.radians(-15))
def key(f, ux,uz,fx, head_yaw, head_pitch=0, chest=0):
    S.frame_set(f)
    pb["upperarm.R"].rotation_euler=(math.radians(ux),0,math.radians(uz)); pb["forearm.R"].rotation_euler=(math.radians(fx),0,0)
    pb["head"].rotation_euler=(math.radians(head_pitch),math.radians(head_yaw),0)
    pb["chest"].rotation_euler=(math.radians(chest),0,0)
    pb["upperarm.L"].rotation_euler=(0,0,math.radians(18)); pb["forearm.L"].rotation_euler=(math.radians(-15),0,0)
    for n in ("upperarm.R","forearm.R","head","chest","upperarm.L","forearm.L"): pb[n].keyframe_insert("rotation_euler",frame=f)
_,lx,lz,lf=P_low; _,sx,sz,sf=P_sip
from mathutils import Matrix
pb["upperarm.R"].rotation_euler=(math.radians(lx),0,math.radians(lz)); pb["forearm.R"].rotation_euler=(math.radians(lf),0,0)
bpy.context.view_layer.update()
hw=arm.matrix_world@pb["hand.R"].matrix; ht=arm.matrix_world@pb["hand.R"].tail
mw=Matrix.Translation(ht+Vector((0.0,-0.05,0.02)))@Matrix.Rotation(math.radians(-15)+arm.rotation_euler.z,4,'Z')
mug.parent=arm; mug.parent_type='BONE'; mug.parent_bone="hand.R"; bpy.context.view_layer.update(); mug.matrix_world=mw
key(1,lx,lz,lf,-55,0,0); key(18,lx,lz,lf,-55,0,1); key(36,lx,lz,lf,0,-4,0)
key(60,sx,sz,sf,0,-6,0); key(76,sx,sz,sf,0,-12,-2); key(98,lx,lz,lf,0,0,0); key(120,lx,lz,lf,8,4,1)
# breathing via hips z
for f in range(1,121,12):
    pb["spine"].rotation_euler=(math.radians(1.5*math.sin(f/12*math.pi)),0,0); pb["spine"].keyframe_insert("rotation_euler",frame=f)
for fc in arm.animation_data.action.fcurves if hasattr(arm.animation_data.action,"fcurves") else []:
    for k in fc.keyframe_points: k.interpolation='BEZIER'
# camera dolly
cam=S.camera; cam.data.lens=32
tgt=Vector((0.45,2.1,1.25))
for f,loc in ((1,(1.55,-0.35,1.5)),(120,(1.35,0.15,1.45))):
    cam.location=loc; cam.rotation_euler=(tgt-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert("location",frame=f); cam.keyframe_insert("rotation_euler",frame=f)
S.frame_start=1; S.frame_end=120; S.render.fps=24
S.render.engine="CYCLES"; S.cycles.samples=16; S.cycles.use_denoising=True; S.cycles.device='CPU'
S.cycles.max_bounces=4; S.render.use_persistent_data=True
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
S.render.resolution_x=1080; S.render.resolution_y=1920; S.render.resolution_percentage=50
bpy.ops.wm.save_as_mainfile(filepath="anim.blend")
