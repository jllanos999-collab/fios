import bpy, sys
a, b = int(sys.argv[-2]), int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/s/947719347072/scratchpad/v4/video4c.blend")
S=bpy.context.scene; S.render.filepath="/tmp/claude-0/s/947719347072/scratchpad/v4/framesA/f_####"
S.render.use_overwrite=False; S.render.use_placeholder=True; S.frame_start=a; S.frame_end=b
bpy.ops.render.render(animation=True)
