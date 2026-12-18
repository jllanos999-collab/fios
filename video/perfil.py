"""Foto de perfil 1080x1080 (composición segura para recorte circular)."""
import os, sys
sys.argv = [sys.argv[0], "--only", "NINGUNA"]
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "render_tomas.py")).read())
sc = D.scenes["Podcast"]
arm = next(o for o in sc.collection.all_objects if o.type == "ARMATURE")
pose(arm, POSES["brazos"])
sc.view_layers[0].update()
hw = arm.matrix_world @ arm.pose.bones["head"].head + Vector((0, 0, 0.1))
cam = set_cam(sc, "Perfil", rel(arm, 1.15, 0.12, 0.0, base=hw), rel(arm, 0, 0, -0.17, base=hw), 50)
cam.data.dof.aperture_fstop = 2.0
sc.camera = cam
sc.render.resolution_x = sc.render.resolution_y = 1080
sc.cycles.samples = 64
sc.render.filepath = os.path.join(HERE, "perfil_canal.png")
bpy.ops.render.render(write_still=True, scene=sc.name)
