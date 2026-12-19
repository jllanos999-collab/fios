"""Exporta las poses de fia_anim.py (saludo, explicar, señalar, pensar...) para el visor web.

Cada pose se guarda como rotaciones "normalizadas" de los huesos humanoides del VRM (lo que usa
three-vrm: en reposo todos los huesos valen identidad y los ejes son los del mundo, Y arriba).

Uso:
  FIA_BASE=base.glb python3 fia_poses.py --vrm fia.vrm --out ../../fia3d/poses.json
"""
import os, sys, json, argparse
import bpy
from mathutils import Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fia_build as F
import fia4 as A
import fia_anim as FA
import vrm_pack as VP

# padre humanoide de cada hueso (el más cercano en la jerarquía que también es humanoide)
PARENT = {
    'spine': 'hips', 'chest': 'spine', 'upperChest': 'chest', 'neck': 'upperChest', 'head': 'neck',
    'leftEye': 'head', 'rightEye': 'head', 'jaw': 'head',
    'leftUpperLeg': 'hips', 'leftLowerLeg': 'leftUpperLeg', 'leftFoot': 'leftLowerLeg', 'leftToes': 'leftFoot',
    'rightUpperLeg': 'hips', 'rightLowerLeg': 'rightUpperLeg', 'rightFoot': 'rightLowerLeg', 'rightToes': 'rightFoot',
    'leftShoulder': 'upperChest', 'leftUpperArm': 'leftShoulder', 'leftLowerArm': 'leftUpperArm', 'leftHand': 'leftLowerArm',
    'rightShoulder': 'upperChest', 'rightUpperArm': 'rightShoulder', 'rightLowerArm': 'rightUpperArm', 'rightHand': 'rightLowerArm',
}
for s in ('left', 'right'):
    for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Little'):
        a, b, c = (('Metacarpal', 'Proximal', 'Distal') if f == 'Thumb' else ('Proximal', 'Intermediate', 'Distal'))
        PARENT[f'{s}{f}{a}'] = f'{s}Hand'; PARENT[f'{s}{f}{b}'] = f'{s}{f}{a}'; PARENT[f'{s}{f}{c}'] = f'{s}{f}{b}'

def bl2gl_q(q):
    """Cuaternión de Blender (z arriba) a glTF (y arriba), en el orden [x, y, z, w] de three.js."""
    return [q.x, q.z, -q.y, q.w]

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--vrm', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    j, _ = VP.glb_read(a.vrm)
    human = {k: j['nodes'][v['node']]['name'] for k, v in j['extensions']['VRMC_vrm']['humanoid']['humanBones'].items()}
    F.reset(); F.MATS.clear()
    A.import_base()
    arm = A.ARM; bones = arm.data.bones
    rest = {h: bones[n].matrix_local.to_quaternion() for h, n in human.items() if n in bones}
    out = {}
    for name, fn in FA.POSES.items():
        FA.reset_pose(); fn(); A.upd()
        D = {h: arm.pose.bones[n].matrix.to_quaternion() @ rest[h].inverted() for h, n in human.items() if h in rest}
        pose = {}
        for h, d in D.items():
            p = PARENT.get(h)
            while p and p not in D: p = PARENT.get(p)
            q = (D[p].inverted() @ d) if p else d
            q.normalize()
            if abs(q.w) < 0.99999: pose[h] = [round(x, 5) for x in bl2gl_q(q)]
        out[name] = pose
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, 'w'), separators=(',', ':'))
    print('POSES', a.out, {k: len(v) for k, v in out.items()})

if __name__ == '__main__':
    main()
