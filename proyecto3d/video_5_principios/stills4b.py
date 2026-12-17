import bpy, sys
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/s/947719347072/scratchpad/v4/video4b.blend")
S=bpy.context.scene; S.render.resolution_percentage=int(sys.argv[-2]); S.eevee.taa_render_samples=4
for t in [float(x) for x in sys.argv[-1].split(",")]:
    f=int(round(t*12))+1; S.frame_set(f); S.render.filepath=f"/tmp/claude-0/s/947719347072/scratchpad/v4/st2/{t:05.1f}.png"
    bpy.ops.render.render(write_still=True)
