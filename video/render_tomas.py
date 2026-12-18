"""Renderiza las tomas verticales (720x1280) del video a partir de ../blender/avatar_aeropuerto.blend.
Uso: python render_tomas.py [--samples N] [--only toma1,toma2] [--res 720x1280]"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tomas")
SAMPLES = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 24
ONLY = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
RES = tuple(int(v) for v in argv[argv.index("--res") + 1].split("x")) if "--res" in argv else (720, 1280)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "..", "blender", "avatar_aeropuerto.blend"))
D = bpy.data


def pose(arm, spec):
    """spec: {hueso: [(eje, grados), ...]} rotaciones en el espacio de reposo del rig."""
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
    for bname, rots in spec.items():
        bone = arm.data.bones[bname]
        R = Matrix.Identity(3)
        for axis, deg in rots:
            R = Matrix.Rotation(math.radians(deg), 3, axis) @ R
        B = bone.matrix_local.to_3x3()
        arm.pose.bones[bname].rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()


SEATED = {  # sentado con piernas abiertas y algo inclinado hacia adelante
    "thigh.L": [("X", -88), ("Z", 16)], "thigh.R": [("X", -88), ("Z", -16)],
    "shin.L": [("X", 84), ("Z", -8)], "shin.R": [("X", 84), ("Z", 8)], "spine": [("X", 12)],
}
# antebrazos apoyados sobre los muslos
ARMS_KNEES = {"upper_arm.L": [("X", -22), ("Y", -6)], "upper_arm.R": [("X", -22), ("Y", 6)],
              "forearm.L": [("X", -70), ("Z", 12)], "forearm.R": [("X", -70), ("Z", -12)]}
CROSS = {"upper_arm.L": [("X", -25)], "upper_arm.R": [("X", -25)],
         "forearm.L": [("Y", 95), ("Z", 25)], "forearm.R": [("Y", -88), ("Z", -25)]}
POSES = {
    "habla": {**SEATED, **ARMS_KNEES, "head": [("X", -12)]},
    "habla2": {**SEATED, **ARMS_KNEES, "head": [("X", -12), ("Z", 10)]},
    # explica con la mano abierta y firme hacia adelante
    "gesto": {**SEATED, "upper_arm.L": [("X", -22), ("Y", -6)], "forearm.L": [("X", -70), ("Z", 12)],
              "upper_arm.R": [("X", -38), ("Y", 10)], "forearm.R": [("X", -55)], "head": [("X", -12)]},
    # codos en las rodillas, manos juntas (pensativo/serio)
    "pecho": {**SEATED, "spine": [("X", 20)], "upper_arm.L": [("X", -12), ("Y", -4)], "upper_arm.R": [("X", -12), ("Y", 4)],
              "forearm.L": [("X", -75), ("Z", 32)], "forearm.R": [("X", -75), ("Z", -32)], "head": [("X", -8)]},
    "brazos": {**SEATED, **CROSS, "spine": [("X", 2)], "head": [("X", -3)]},
    "abajo": {**SEATED, **ARMS_KNEES, "spine": [("X", 16)], "head": [("X", 14)]},
    "camara": {**SEATED, **ARMS_KNEES, "head": [("X", -12), ("Z", -20)]},
    "de_pie": {"upper_arm.L": [("Y", -6)], "upper_arm.R": [("Y", 6)],
               "forearm.L": [("X", -8)], "forearm.R": [("X", -8)]},
    "de_pie_brazos": {**CROSS},
}


def head_world(arm):
    bpy.context.view_layer.update()
    return arm.matrix_world @ arm.pose.bones["head"].head + Vector((0, 0, 0.1))


def set_cam(sc, name, loc, target, lens):
    cam = sc.camera.copy()
    cam.data = sc.camera.data.copy()
    cam.name = name
    sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cam.data.dof.aperture_fstop = 2.8
    return cam


def rel(arm, fwd, side, up, base=None):
    """Punto relativo al avatar: adelante (mirada), lado (derecha de la cámara), arriba."""
    a = arm.rotation_euler.z
    f = Vector((math.sin(a), -math.cos(a), 0))
    s = Vector((math.cos(a), math.sin(a), 0))
    b = base if base is not None else head_world(arm)
    return b + f * fwd + s * side + Vector((0, 0, up))


# (nombre, escena, pose, (adelante, lado, arriba) cámara, (ad, lado, arriba) objetivo, lente)
SHOTS = [
    ("p_cara", "Podcast", "habla", (0.75, 0.25, 0.0), (0, 0, -0.04), 55),
    ("p_cara2", "Podcast", "habla2", (0.7, -0.3, 0.05), (0, 0, -0.05), 55),
    ("p_ojos", "Podcast", "camara", (0.62, -0.25, 0.02), (0, -0.02, 0.0), 75),
    ("p_gesto", "Podcast", "gesto", (1.4, 0.35, -0.1), (0, 0.05, -0.3), 40),
    ("p_pecho", "Podcast", "pecho", (1.2, 0.2, -0.05), (0, 0, -0.25), 45),
    ("p_brazos", "Podcast", "brazos", (1.1, -0.25, -0.05), (0, 0, -0.25), 45),
    ("p_abajo", "Podcast", "abajo", (0.85, 0.3, -0.12), (0, 0, -0.1), 55),
    ("p_heroe", "Podcast", "brazos", (1.0, 0.15, -0.75), (0, 0, -0.15), 30),
    ("p_mic", "Podcast", "habla", (0.55, 0.45, -0.02), (0.22, 0.0, -0.1), 40),
    ("p_camara", "Podcast", "camara", (0.9, -0.55, 0.0), (0, 0, -0.06), 50),
    ("p_amplio", "Podcast", "habla", None, None, 24),
    ("p_lateral", "Podcast", "habla2", "abs", ((1.25, -0.35, 1.35), (-1.2, 0.17, 1.15)), 32),
    ("a_rampa", "Rampa", "de_pie", None, None, 22),
    ("a_rampa_cara", "Rampa", "de_pie", (1.3, 0.3, -0.1), (0, 0, -0.2), 40),
    ("a_gate", "Gate", "de_pie", (3.2, 0.6, -0.3), (0, 0, -0.5), 32),
    ("a_checkin", "CheckIn", "de_pie", (2.6, -0.5, -0.2), (0, 0, -0.35), 35),
    ("a_checkin_brazos", "CheckIn", "de_pie_brazos", (1.6, 0.4, -0.1), (0, 0, -0.2), 40),
]

for name, scn, pz, cpos, ctgt, lens in SHOTS:
    if ONLY and name not in ONLY:
        continue
    sc = D.scenes[scn]
    bpy.context.window_manager  # noqa
    arm = next(o for o in sc.collection.all_objects if o.type == "ARMATURE")
    pose(arm, POSES[pz])
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        sc.view_layers[0].update()
        if cpos == "abs":
            cam = set_cam(sc, name, ctgt[0], ctgt[1], lens)
        elif cpos is None:
            if scn == "Podcast":
                cam = set_cam(sc, name, (0.0, -3.4, 1.25), (0.0, 0.4, 1.05), lens)
            else:
                cam = set_cam(sc, name, (16.0, -12.0, 1.6), (9.0, -4.5, 2.6), lens)
        else:
            hw = arm.matrix_world @ arm.pose.bones["head"].head + Vector((0, 0, 0.1))
            cam = set_cam(sc, name, rel(arm, *cpos, base=hw), rel(arm, *ctgt, base=hw), lens)
            if scn != "Podcast":
                cam.data.dof.aperture_fstop = 4.0
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.cycles.samples = SAMPLES
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print("TOMA", name)
