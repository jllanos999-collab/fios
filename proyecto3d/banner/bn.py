import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--")+1:]
mode = a[0]  # still / anim
cx, cy, cz, tx, ty, tz, lens, frame = map(float, a[1:9])
S = bpy.context.scene
cd = bpy.data.cameras.new("BN"); cd.lens = lens
c = bpy.data.objects.new("BN", cd); S.collection.objects.link(c)
c.location = (cx, cy, cz)
d = Vector((tx, ty, tz)) - c.location
c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
for m in list(S.timeline_markers): S.timeline_markers.remove(m)
S.camera = c
S.render.resolution_x = 1800; S.render.resolution_y = 600
S.eevee.taa_render_samples = 16
if mode == "still":
    S.render.resolution_percentage = int(a[9])
    S.frame_set(int(frame)); S.render.filepath = a[10]
    bpy.ops.render.render(write_still=True)
else:
    S.render.resolution_percentage = 100
    S.frame_start, S.frame_end = int(a[9]), int(a[10])
    S.render.filepath = "//anim/a_"; S.render.use_overwrite = False; S.render.use_placeholder = True
    bpy.ops.render.render(animation=True)
