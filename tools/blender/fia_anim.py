"""Fia animada (prueba, sin audio): 30 s con expresiones y gestos, en vertical (9:16).

Usa el mismo modelo de fia4.py. Cada pose clave (saludo, explicar, señalar, pensar, sorpresa,
alegría, mano al pecho, selfie con guiño) se arma una vez con los huesos y luego se mezcla
suavemente entre una y otra. Encima van capas vivas: respiración, balanceo, parpadeo, mirada,
boca que "habla" (vocales A-I-U-E-O) y una cámara que se acerca despacio.

  python3 fia_anim.py --out frames/ [--res 720x1280] [--samples 8] [--start 1 --end 720]
  ffmpeg -framerate 24 -i frames/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 fia_anim.mp4

Se puede repartir en varios procesos con --start/--end (todo es determinista).
"""
import bpy, math, os, sys, argparse, random
from mathutils import Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fia4 as A
import fia_build as F
import fia2 as F2
import fia3 as F3

FPS = 24
DUR = 30.0

# ------------------------------------------------------------------ poses clave
def reset_pose():
    for pb in A.ARM.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
    A.upd()

def legs():
    """Piernas como en la imagen de cuerpo entero (rodilla derecha hacia dentro, de puntillas)."""
    A.local_rot('J_Bip_R_UpperLeg', (1, 0, 0), -16); A.local_rot('J_Bip_R_UpperLeg', (0, 1, 0), -8)
    A.local_rot('J_Bip_R_LowerLeg', (1, 0, 0), 34); A.local_rot('J_Bip_R_LowerLeg', (0, 1, 0), 30)
    A.local_rot('J_Bip_R_Foot', (1, 0, 0), 14); A.local_rot('J_Bip_L_UpperLeg', (0, 1, 0), 3)

def head(yaw=0.0, pitch=0.0, roll=0.0):
    """yaw > 0 mira hacia la derecha de la pantalla; pitch > 0 baja la cabeza; roll la ladea."""
    A.local_rot('J_Bip_C_Neck', (0, 0, 1), yaw * 0.35); A.local_rot('J_Bip_C_Head', (0, 0, 1), yaw * 0.65)
    A.local_rot('J_Bip_C_Head', (1, 0, 0), pitch); A.local_rot('J_Bip_C_Head', (0, 1, 0), roll)

def torso(yaw=0.0, lean=0.0, side=0.0):
    A.local_rot('J_Bip_C_Spine', (0, 0, 1), yaw * 0.5); A.local_rot('J_Bip_C_UpperChest', (0, 0, 1), yaw * 0.5)
    A.local_rot('J_Bip_C_Spine', (1, 0, 0), lean); A.local_rot('J_Bip_C_Spine', (0, 1, 0), side)

def arm(side, up, lo, hand=None, palm=None):
    s = 'L' if side > 0 else 'R'
    A.aim(f'J_Bip_{s}_UpperArm', f'J_Bip_{s}_LowerArm', up)
    A.aim(f'J_Bip_{s}_LowerArm', f'J_Bip_{s}_Hand', lo)
    if hand is not None:
        A.aim(f'J_Bip_{s}_Hand', f'J_Bip_{s}_Middle1', hand, A.hand_palm_local(side) if palm else None, palm)

def thumb_fold(side):
    """Pulgar doblado sobre los dedos encogidos."""
    s = 'L' if side > 0 else 'R'; pb = A.ARM.pose.bones; A.upd()
    hnd = pb[f'J_Bip_{s}_Hand'].head; i1 = pb[f'J_Bip_{s}_Index1'].head; l1 = pb[f'J_Bip_{s}_Little1'].head
    m1 = pb[f'J_Bip_{s}_Middle1'].head; m2 = pb[f'J_Bip_{s}_Middle2'].head; r2 = pb[f'J_Bip_{s}_Ring2'].head
    pn = (m1 - hnd).cross(l1 - i1).normalized()
    if pn.dot(pb[f'J_Bip_{s}_Middle3'].tail - m1) < 0: pn = -pn
    target = (m2 + r2) / 2 + pn * 0.012
    t1 = pb[f'J_Bip_{s}_Thumb1'].head
    A.aim(f'J_Bip_{s}_Thumb1', f'J_Bip_{s}_Thumb2', (t1.lerp(target, 0.5) + pn * 0.01) - t1)
    A.upd(); t2 = pb[f'J_Bip_{s}_Thumb2'].head
    A.aim(f'J_Bip_{s}_Thumb2', f'J_Bip_{s}_Thumb3', target - t2)

def fingers(side, kind):
    four = ('Index', 'Middle', 'Ring', 'Little')
    if kind == 'relax': A.curl(side, four, (12, 18, 10))
    elif kind == 'open': A.curl(side, four, (-3, -5, -3))
    elif kind == 'soft': A.curl(side, four, (22, 30, 18))
    elif kind == 'point':
        A.curl(side, ('Middle', 'Ring', 'Little'), (75, 85, 55)); thumb_fold(side)
    elif kind == 'fist':
        A.curl(side, four, (80, 90, 60)); thumb_fold(side)
    elif kind == 'peace':
        A.curl(side, ('Ring', 'Little'), (75, 85, 55)); thumb_fold(side)
        s = 'L' if side > 0 else 'R'
        # separar índice y medio (la V)
        A.local_rot(f'J_Bip_{s}_Index1', (0, 0, 1), -11 * side); A.local_rot(f'J_Bip_{s}_Middle1', (0, 0, 1), 9 * side)

def idle_arms(side, fwd=0.0):
    arm(side, (0.2 * side, 0.02 - fwd, -0.98), (0.12 * side, -0.28 - fwd, -0.95), (0.06 * side, -0.25, -0.96))
    fingers(side, 'relax')

POSES = {}
def P(name):
    def deco(fn):
        POSES[name] = fn; return fn
    return deco

@P('idle')
def _():
    legs(); head(0, 0, 4); idle_arms(-1); idle_arms(1)

@P('idle2')
def _():
    legs(); torso(side=-1.5); head(-4, -2, -5); idle_arms(-1, 0.06); idle_arms(1, 0.03)

def wave(k):
    legs(); torso(side=1.5); head(-4, -2, -7)
    sw = (-0.32, 0.16)[k]
    arm(-1, (-0.86, -0.28, -0.2), (sw, -0.22, 0.95), (sw * 0.6, -0.2, 0.98), (0, -1, 0))
    fingers(-1, 'open'); idle_arms(1)
POSES['wave_a'] = lambda: wave(0)
POSES['wave_b'] = lambda: wave(1)

@P('explain_a')
def _():
    legs(); torso(lean=1.5); head(0, 3, 3)
    for sd in (-1, 1):
        arm(sd, (0.3 * sd, -0.32, -0.9), (0.3 * sd, -0.93, 0.18), (0.35 * sd, -0.92, 0.12), (0, 0, 1))
        fingers(sd, 'open')

@P('explain_b')
def _():
    legs(); torso(yaw=-5, lean=1.0); head(-5, 1, -4)
    arm(-1, (-0.42, -0.35, -0.84), (-0.42, -0.72, 0.55), (-0.5, -0.6, 0.62), (0.3, 0.2, 0.93))
    fingers(-1, 'open')
    arm(1, (0.28, -0.2, -0.94), (0.25, -0.9, 0.0), (0.3, -0.9, -0.05), (0, 0, 1)); fingers(1, 'soft')

@P('heart')
def _():
    legs(); torso(lean=-1.0); head(0, -1, 6)
    arm(-1, (-0.2, -0.3, -0.93), (0.62, -0.62, 0.48), (0.75, -0.3, 0.55), (0, 1, 0)); fingers(-1, 'soft')
    idle_arms(1)

@P('point')
def _():
    legs(); torso(yaw=8, side=-2); head(16, -3, 4)
    # codo abierto y antebrazo hacia arriba: el índice señala arriba a la derecha sin salirse del cuadro
    arm(1, (0.58, -0.45, -0.1), (0.42, -0.5, 0.75), (0.45, -0.45, 0.77), (0, -1, 0)); fingers(1, 'point')
    idle_arms(-1)

@P('present')
def _():
    # mano izquierda abierta, palma arriba, presentando lo que está a la derecha de la pantalla (el teléfono)
    legs(); torso(yaw=7, side=-1.5); head(10, 1, 3)
    arm(1, (0.7, -0.32, -0.64), (0.74, -0.62, 0.22), (0.78, -0.55, 0.28), (0, 0.15, 1)); fingers(1, 'open')
    idle_arms(-1)

@P('point_side')
def _():
    # índice izquierdo señalando a media altura hacia la derecha de la pantalla
    legs(); torso(yaw=9, side=-2); head(14, -1, 2)
    arm(1, (0.78, -0.36, -0.5), (0.84, -0.46, 0.28), (0.86, -0.42, 0.29), (0, -0.45, -0.89)); fingers(1, 'point')
    idle_arms(-1)

@P('think')
def _():
    legs(); torso(yaw=-4, side=1.5); head(-8, -6, -9)
    # la derecha cruzada bajo el pecho sujeta el codo; el índice izquierdo en la barbilla
    arm(-1, (-0.16, -0.32, -0.93), (0.9, -0.42, 0.12), (0.95, -0.2, 0.2), (0, 0, 1)); fingers(-1, 'soft')
    arm(1, (0.22, -0.42, -0.88), (-0.3, -0.4, 0.86), (-0.4, -0.35, 0.85), (-0.4, -0.9, 0)); fingers(1, 'point')

@P('surprise')
def _():
    legs(); torso(lean=-3); head(0, -5, 0)
    for sd in (-1, 1):
        arm(sd, (0.32 * sd, -0.2, -0.92), (0.12 * sd, -0.45, 0.88), (0.1 * sd, -0.4, 0.9), (0, -1, 0)); fingers(sd, 'open')

@P('cheer')
def _():
    legs(); torso(lean=2); head(0, 2, 5)
    for sd in (-1, 1):
        arm(sd, (0.42 * sd, -0.3, -0.86), (0.08 * sd, -0.5, 0.86), (0.05 * sd, -0.35, 0.93)); fingers(sd, 'fist')

@P('selfie')
def _():
    A.pose_selfie()

@P('peace')
def _():
    legs(); head(6, 2, 10); torso(side=-2)
    arm(1, (0.42, -0.3, -0.86), (-0.25, -0.36, 0.9), (-0.12, -0.12, 0.98), (-0.3, -0.95, 0.0)); fingers(1, 'peace')
    arm(-1, (-0.36, -0.72, -0.48), (0.16, -0.97, 0.14), (-0.1, -0.96, 0.25), (0.35, -0.3, -0.88))
    fingers(-1, 'open')

@P('summer')
def _():
    # la V junto a la cara y la otra mano abierta y suelta hacia fuera (imagen de la playa)
    legs(); head(5, 1, 9); torso(side=-2.5)
    arm(1, (0.5, -0.3, -0.81), (-0.13, -0.42, 0.9), (-0.26, -0.14, 0.95), (-0.2, -0.98, 0.0)); fingers(1, 'peace')
    arm(-1, (-0.36, 0.02, -0.93), (-0.46, -0.34, -0.82), (-0.72, -0.42, -0.55), (0.1, -0.5, -0.86)); fingers(-1, 'open')

def capture_all():
    lib = {}
    for name, fn in POSES.items():
        reset_pose(); fn(); A.upd()
        lib[name] = {pb.name: pb.rotation_quaternion.copy() for pb in A.ARM.pose.bones}
    reset_pose(); return lib

# ------------------------------------------------------------------ guion (segundos)
TIMELINE = [  # (t, pose)
    (0.0, 'idle'), (1.0, 'idle'),
    (1.5, 'wave_a'), (1.85, 'wave_b'), (2.2, 'wave_a'), (2.55, 'wave_b'), (2.9, 'wave_a'), (3.25, 'wave_b'), (3.6, 'wave_a'),
    (4.3, 'explain_a'), (5.7, 'explain_b'), (7.1, 'explain_a'), (8.3, 'heart'), (9.2, 'heart'),
    (10.0, 'point'), (12.6, 'point'),
    (13.5, 'think'), (16.4, 'think'),
    (16.8, 'surprise'), (17.8, 'surprise'),
    (18.3, 'cheer'), (19.0, 'cheer'), (20.2, 'cheer'),
    (21.0, 'explain_b'), (22.4, 'explain_a'), (23.8, 'heart'), (25.0, 'idle2'),
    (25.8, 'wave_a'), (26.15, 'wave_b'), (26.5, 'wave_a'), (26.85, 'wave_b'), (27.2, 'wave_a'),
    (28.0, 'peace'), (30.0, 'peace'),
]

EXPR = {
    'smile': {'MTH_Fun': 0.45, 'BRW_Fun': 0.35},
    'hello': {'EYE_Joy': 1.0, 'MTH_Joy': 0.55, 'BRW_Fun': 0.6},
    'talk': {'BRW_Fun': 0.35, 'MTH_Fun': 0.2, 'EYE_Fun': 0.15},
    'curious': {'BRW_Surprised': 0.4, 'MTH_Fun': 0.3},
    'think': {'BRW_Sorrow': 0.45, 'MTH_Small': 0.55, 'EYE_Fun': 0.1},
    'surprise': {'EYE_Surprised': 0.75, 'BRW_Surprised': 1.0, 'MTH_O': 0.75},
    'joy': {'EYE_Joy': 1.0, 'MTH_Joy': 0.85, 'BRW_Fun': 0.7, 'MTH_A': 0.25},
    'wink': {'EYE_Joy_R': 1.0, 'BRW_Fun': 0.6, 'MTH_Joy': 0.7, 'MTH_A': 0.22},
}
FACE_TL = [
    (0.0, 'smile'), (1.2, 'smile'), (1.5, 'hello'), (3.8, 'hello'), (4.2, 'talk'), (9.4, 'talk'),
    (9.9, 'curious'), (12.8, 'talk'), (13.5, 'think'), (16.55, 'think'), (16.75, 'surprise'), (17.9, 'surprise'),
    (18.3, 'joy'), (20.3, 'joy'), (20.8, 'talk'), (25.3, 'smile'), (25.7, 'hello'), (27.5, 'hello'),
    (28.0, 'wink'), (30.0, 'wink'),
]
TALK = [(1.55, 2.3), (4.5, 9.2), (10.4, 12.5), (14.0, 14.7), (21.0, 25.0), (26.0, 27.0)]       # boca hablando
GAZE = [  # (t, yaw, pitch) de los ojos en grados
    (0.0, 0, 0), (9.6, 0, 0), (10.0, 9, -2), (12.6, 9, -2), (13.2, -7, -6), (16.4, -7, -6), (16.8, 0, 0), (30.0, 0, 0),
]

def ease(u): return u * u * (3 - 2 * u)

def seg(tl, t):
    for (t0, a), (t1, b) in zip(tl, tl[1:]):
        if t <= t1:
            return a, b, ease(min(1.0, max(0.0, (t - t0) / max(1e-6, t1 - t0))))
    return tl[-1][1], tl[-1][1], 1.0

def make_mouth(seed=7):
    rnd = random.Random(seed); syl = []
    for t0, t1 in TALK:
        t = t0
        while t < t1:
            d = rnd.uniform(0.11, 0.19); v = rnd.choice(('A', 'I', 'U', 'E', 'O', 'A', 'O'))
            syl.append((t, t + d, v, rnd.uniform(0.45, 0.9))); t += d + (rnd.uniform(0.05, 0.16) if rnd.random() < 0.22 else 0.0)
    return syl

def make_blinks(seed=3):
    rnd = random.Random(seed); out = []; t = 0.8
    while t < DUR:
        out.append(t); t += rnd.uniform(2.0, 3.8)
        if rnd.random() < 0.15: out.append(t - 0.0); t += 0.3          # a veces doble
    return out

MOUTH = make_mouth(); BLINKS = make_blinks()

def face_at(t):
    a, b, u = seg(FACE_TL, t)
    v = {}
    for k in set(EXPR[a]) | set(EXPR[b]):
        v[k] = EXPR[a].get(k, 0.0) * (1 - u) + EXPR[b].get(k, 0.0) * u
    talking = any(t0 <= t <= t1 for t0, t1 in TALK)
    for t0, t1, vow, amp in MOUTH:
        if t0 <= t <= t1:
            x = (t - t0) / (t1 - t0); v['MTH_' + vow] = v.get('MTH_' + vow, 0.0) + amp * math.sin(math.pi * x) ** 0.8
    if talking:
        for k in ('MTH_Joy', 'MTH_Fun', 'MTH_Small', 'MTH_O'):
            if k in v: v[k] *= 0.55
    eyes_busy = v.get('EYE_Joy', 0) > 0.4 or v.get('EYE_Joy_R', 0) > 0.4 or v.get('EYE_Surprised', 0) > 0.4
    if not eyes_busy:
        for tb in BLINKS:
            x = (t - tb) * FPS
            if 0 <= x < 6: v['EYE_Close'] = max(v.get('EYE_Close', 0.0), (1.0, 1.0, 1.0, 0.7, 0.35, 0.1)[int(x)] if x >= 1 else x)
    return v

def gaze_at(t):
    for (t0, y0, p0), (t1, y1, p1) in zip(GAZE, GAZE[1:]):
        if t <= t1:
            u = ease(min(1.0, max(0.0, (t - t0) / max(1e-6, t1 - t0))))
            sacc = math.sin(t * 2.1) * 1.2 + math.sin(t * 5.3 + 1) * 0.6
            return y0 + (y1 - y0) * u + sacc, p0 + (p1 - p0) * u
    return 0.0, 0.0

def apply(t, lib, face):
    a, b, u = seg(TIMELINE, t)
    for pb in A.ARM.pose.bones:
        pb.rotation_quaternion = lib[a][pb.name].slerp(lib[b][pb.name], u)
    # capas vivas: respiración, balanceo de cadera y cabeza, rebote al celebrar
    br = math.sin(2 * math.pi * t / 3.6)
    A.local_rot('J_Bip_C_Chest', (1, 0, 0), -0.9 * br)
    A.local_rot('J_Bip_C_Spine', (0, 1, 0), 1.2 * math.sin(2 * math.pi * t / 5.2))
    A.local_rot('J_Bip_C_Head', (0, 1, 0), 1.6 * math.sin(2 * math.pi * t / 4.3 + 0.7))
    A.local_rot('J_Bip_C_Head', (1, 0, 0), 1.0 * math.sin(2 * math.pi * t / 3.1 + 1.9))
    if any(t0 <= t <= t1 for t0, t1 in TALK):           # asiente un poco al hablar
        A.local_rot('J_Bip_C_Head', (1, 0, 0), 2.2 * math.sin(2 * math.pi * t * 1.3))
    if 18.3 <= t <= 20.3:
        bounce = abs(math.sin(2 * math.pi * (t - 18.3) * 1.6)) * min(1.0, (20.3 - t) / 0.4)
        A.local_rot('J_Bip_C_Spine', (1, 0, 0), 4 * bounce); A.local_rot('J_Bip_C_Head', (0, 1, 0), 5 * math.sin(2 * math.pi * (t - 18.3) * 0.8))
    gy, gp = gaze_at(t)
    for e in ('J_Adj_L_FaceEye', 'J_Adj_R_FaceEye'):
        A.local_rot(e, (0, 0, 1), gy * 0.6); A.local_rot(e, (1, 0, 0), gp * 0.5)
    kb = face.data.shape_keys.key_blocks; v = face_at(t)
    for k in kb:
        if k.name == 'Basis': continue
        k.value = min(1.0, v.get(k.name.replace('Face_Blendshape.Fcl_', ''), 0.0))
    A.upd()

def camera_at(cam, t):
    u = ease(min(1.0, t / DUR))
    dx = 0.02 * math.sin(2 * math.pi * t / 14.0) + (0.09 * ease(min(1.0, max(0.0, (t - 9.6) / 0.8))) * (1 - ease(min(1.0, max(0.0, (t - 12.8) / 0.8)))))
    # en la despedida la cámara se corre a la izquierda para que la mano que saluda no se corte
    dx -= 0.07 * ease(min(1.0, max(0.0, (t - 25.2) / 0.8))) * (1 - ease(min(1.0, max(0.0, (t - 27.4) / 0.8))))
    loc = A.W((0.05 + dx * 0.6, -1.95 + 0.3 * u, 1.2 - 0.03 * u)); tgt = A.W((dx, 0, 1.13 + 0.03 * u))
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.focus_distance = (A.W((0, -0.05, 1.35)) - loc).length

def rss_mb():
    try:
        for ln in open('/proc/self/status'):
            if ln.startswith('VmRSS'): return int(ln.split()[1]) // 1024
    except OSError: return -1

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/fia_anim'); ap.add_argument('--res', default='720x1280')
    ap.add_argument('--samples', type=int, default=8); ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=int(DUR * FPS)); ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--anim', action='store_true'); ap.add_argument('--fast', action='store_true')
    ap.add_argument('--blend'); ap.add_argument('--frames', help='lista de cuadros sueltos, p. ej. 13,49,121')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    F.reset(); F.MATS.clear()
    objs, M = A.build4('wink', pose=False)
    A.bg4(); A.lights4()
    cam = F2.camera(tuple(A.W((0, -1.9, 1.2))), tuple(A.W((0, 0, 1.13))), lens=50, focus=tuple(A.W((0, -0.05, 1.35))), fstop=4.0)
    res = tuple(int(x) for x in a.res.split('x'))
    F3.render3(res, os.path.join(a.out, 'f0001.png'), a.samples); A.bloom()
    if a.fast:      # sin trazado de rayos ni GI (mucho más rápido; el estilo toon casi no cambia)
        ee = bpy.context.scene.eevee
        for k, v in (('use_raytracing', False), ('use_shadows', True)):
            try: setattr(ee, k, v)
            except Exception: pass
    lib = capture_all(); face = objs['Face']
    if a.blend:
        apply(0.0, lib, face); camera_at(cam, 0.0); bpy.ops.wm.save_as_mainfile(filepath=a.blend)
    sc = bpy.context.scene
    if a.anim:      # todo en una sola pasada de render (Blender no rehace la preparación en cada cuadro)
        def on_frame(scene, *args):
            t = (scene.frame_current - 1) / FPS; apply(t, lib, face); camera_at(cam, t)
        bpy.app.handlers.frame_change_pre.append(on_frame)
        sc.frame_start = a.start; sc.frame_end = a.end; sc.frame_step = a.step; sc.render.fps = FPS
        sc.render.filepath = os.path.join(a.out, 'f####'); sc.render.use_overwrite = False; sc.render.use_placeholder = True
        sc.render.image_settings.file_format = 'PNG'
        bpy.ops.render.render(animation=True); return
    frames = [int(x) for x in a.frames.split(',')] if a.frames else range(a.start, a.end + 1, a.step)
    for f in frames:
        path = os.path.join(a.out, 'f%04d.png' % f)
        if os.path.exists(path): continue
        t = (f - 1) / FPS
        apply(t, lib, face); camera_at(cam, t)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True); print('FRAME', f, 'RSS_MB', rss_mb(), flush=True)

if __name__ == '__main__':
    main()
