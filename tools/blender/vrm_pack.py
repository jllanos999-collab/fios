"""Empaqueta a Fia como VRM 1.0 (el formato estándar de avatares anime para tiempo real).

Toma:
  - el VRM original de la base (esqueleto con huesos de giro y sus restricciones, expresiones, física del pelo)
  - el GLB que exporta fia_rt.py (mallas de Fia, texturas, atlas de la ropa)
  - fia_rt_springs.json (huesos nuevos de la falda, mangas y corbata, y sus colisionadores)
y escribe un .vrm que cualquier visor VRM (three-vrm, VSeeFace, etc.) entiende.

Las mallas se pegan al esqueleto ORIGINAL (no al que reexporta Blender), así las restricciones de
giro (VRMC_node_constraint) siguen funcionando con los ejes de cada hueso tal como vienen.

Uso:
  python3 vrm_pack.py --base sample.vrm --rt fia_rt.glb --out fia.vrm
"""
import argparse, copy, json, math, os, struct
import numpy as np

# ------------------------------------------------------------------ GLB
def glb_read(p):
    b = open(p, 'rb').read()
    assert b[:4] == b'glTF'
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    rest = b[20 + n:]; binb = b''
    if len(rest) >= 8:
        ln, typ = struct.unpack('<II', rest[:8])
        if typ == 0x004E4942: binb = rest[8:8 + ln]
    return j, bytearray(binb)

def glb_write(p, j, binb):
    js = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    binb = bytes(binb) + b'\0' * ((4 - len(binb) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(binb)
    with open(p, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)

# ------------------------------------------------------------------ matrices
def quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def local_mat(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    M = np.eye(4)
    R = quat_mat(n.get('rotation', [0, 0, 0, 1])); S = np.diag(n.get('scale', [1, 1, 1]))
    M[:3, :3] = R @ S; M[:3, 3] = n.get('translation', [0, 0, 0])
    return M

def world_mats(nodes, roots):
    W = {}
    def rec(i, P):
        W[i] = P @ local_mat(nodes[i])
        for c in nodes[i].get('children', []): rec(c, W[i])
    for r in roots: rec(r, np.eye(4))
    return W

def bl2gl(v):
    """Blender (z arriba) -> glTF (y arriba)."""
    return np.array([v[0], v[2], -v[1]], float)

# ------------------------------------------------------------------ ajustes de materiales (MToon)
RIM_BLUE = [0.16, 0.5, 1.0]
MTOON_OVERRIDES = {
    # piel: sombra cálida rosada y suave (dispersión bajo la piel simulada), borde azul tenue
    'Body_00_SKIN': dict(shadeColorFactor=[0.97, 0.7, 0.74], shadingToonyFactor=0.62, shadingShiftFactor=-0.12,
                         parametricRimColorFactor=[0.12, 0.32, 0.75], parametricRimFresnelPowerFactor=4.0, parametricRimLiftFactor=0.0,
                         rimLightingMixFactor=0.6, outlineWidthFactor=0.0006, outlineColorFactor=[0.32, 0.16, 0.2]),
    'Face_00_SKIN': dict(shadeColorFactor=[0.98, 0.76, 0.78], shadingToonyFactor=0.55, shadingShiftFactor=-0.25,
                         parametricRimColorFactor=[0.08, 0.2, 0.5], parametricRimFresnelPowerFactor=5.0,
                         outlineWidthMode='none', outlineWidthFactor=0.0),
    'Hair_00_HAIR': dict(shadeColorFactor=[0.46, 0.6, 0.86], shadingToonyFactor=0.8, shadingShiftFactor=-0.04,
                         parametricRimColorFactor=[0.12, 0.4, 0.75], parametricRimFresnelPowerFactor=4.0, parametricRimLiftFactor=0.0,
                         rimLightingMixFactor=0.4, outlineWidthFactor=0.0008, outlineColorFactor=[0.015, 0.08, 0.3]),
    'HairBack_00_HAIR': dict(shadeColorFactor=[0.5, 0.62, 0.9], parametricRimColorFactor=[0, 0, 0],
                             outlineWidthMode='none', outlineWidthFactor=0.0),
}
for n in ('EyeIris_00_EYE', 'EyeWhite_00_EYE', 'FaceEyeline_00_FACE', 'FaceBrow_00_FACE', 'EyeHighlight_00_EYE', 'FaceMouth_00_FACE'):
    MTOON_OVERRIDES[n] = dict(outlineWidthMode='none', outlineWidthFactor=0.0, parametricRimColorFactor=[0, 0, 0])

def outfit_mtoon(base_tex, shade_tex):
    return dict(specVersion='1.0', transparentWithZWrite=False, renderQueueOffsetNumber=0,
                shadeColorFactor=[1, 1, 1], shadeMultiplyTexture={'index': shade_tex},
                shadingShiftFactor=-0.08, shadingToonyFactor=0.82, giEqualizationFactor=0.9,
                parametricRimColorFactor=RIM_BLUE, parametricRimFresnelPowerFactor=3.2, parametricRimLiftFactor=0.04,
                rimLightingMixFactor=0.35, outlineWidthMode='worldCoordinates', outlineWidthFactor=0.0009,
                outlineColorFactor=[0.01, 0.02, 0.06], outlineLightingMixFactor=1,
                uvAnimationScrollXSpeedFactor=0, uvAnimationScrollYSpeedFactor=0, uvAnimationRotationSpeedFactor=0)

# expresiones propias de Fia (además de las estándar happy, surprised, aa, blink...)
CUSTOM_EXPR = {
    # guiño del arte: ojo derecho cerrado en arco, sonrisa abierta, cejas alegres
    'fiaWink': ([('EYE_Joy_R', 1.0), ('BRW_Fun', 0.6), ('MTH_Joy', 0.85)], 'block'),
    # feliz: los dos ojos cerrados del todo en arco y sonrisa grande
    'fiaHappy': ([('EYE_Joy', 1.0), ('BRW_Joy', 0.7), ('MTH_Joy', 0.8)], 'block'),
    'think': ([('BRW_Angry', 0.18), ('BRW_Sorrow', 0.32), ('MTH_Small', 0.55), ('EYE_Fun', 0.12)], 'none'),
    'concern': ([('BRW_Sorrow', 0.8), ('EYE_Sorrow', 0.35), ('MTH_Sorrow', 0.45)], 'none'),
    'smileSoft': ([('MTH_Fun', 0.45), ('EYE_Fun', 0.25), ('BRW_Fun', 0.3)], 'none'),
}

def _q_from_units(a, b):
    """Cuaternión [x, y, z, w] que gira el vector unitario a hasta b (igual que three.js setFromUnitVectors)."""
    r = float(np.dot(a, b)) + 1.0
    if r < 1e-6:
        q = np.array([-a[1], a[0], 0.0, 0.0]) if abs(a[0]) > abs(a[2]) else np.array([0.0, -a[2], a[1], 0.0])
    else:
        c = np.cross(a, b); q = np.array([c[0], c[1], c[2], r])
    return q / np.linalg.norm(q)

def _q_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def cone_limit(nodes, W, node, child, cone, up=0.0):
    """VRMC_springBone_limit de tipo cono: el hueso solo se aparta `cone` grados de su dirección de
    reposo. Con `up`, el eje del cono se inclina hacia arriba (mundo): hacia abajo solo baja cone-up
    grados. El marco del límite es el de three-vrm: rotación del hueso en reposo × (Y -> eje del hueso)."""
    Y = np.array([0.0, 1.0, 0.0])
    axis = np.array(nodes[child].get('translation', [0, 1, 0]), dtype=float); axis /= np.linalg.norm(axis)
    Rw = W[node][:3, :3] / np.linalg.norm(W[node][:3, :3], axis=0)
    Rt = Rw @ _q_mat(_q_from_units(Y, axis))
    rot = [0.0, 0.0, 0.0, 1.0]
    if up:
        u = Rt.T @ Y; perp = u - u[1] * Y; n = np.linalg.norm(perp)
        if n > 1e-6:
            k = np.cross(Y, perp / n); k /= np.linalg.norm(k); h = math.radians(up) / 2
            rot = [float(k[0] * math.sin(h)), float(k[1] * math.sin(h)), float(k[2] * math.sin(h)), math.cos(h)]
    return {'specVersion': '1.0', 'limit': {'cone': {'angle': round(math.radians(cone), 5),
                                                      'rotation': [round(x, 6) for x in rot]}}}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True); ap.add_argument('--rt', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--springs'); ap.add_argument('--shade')
    a = ap.parse_args()
    stem = os.path.splitext(a.rt)[0]
    springs = json.load(open(a.springs or stem + '_springs.json'))
    shade_png = open(a.shade or stem + '_Fia_Outfit_shade.png', 'rb').read()

    O, _ = glb_read(a.base)          # VRM original
    E, ebin = glb_read(a.rt)         # exportado de Blender

    out = {'asset': {'version': '2.0', 'generator': 'Fi.OS vrm_pack'}}
    nodes = copy.deepcopy(O['nodes']); name2node = {n['name']: i for i, n in enumerate(nodes)}
    roots = list(O['scenes'][0]['nodes'])
    W = world_mats(nodes, roots)

    # --- datos de las mallas: se reutiliza el binario exportado tal cual (índices intactos)
    out['buffers'] = [{'byteLength': 0}]
    out['bufferViews'] = copy.deepcopy(E['bufferViews'])
    out['accessors'] = copy.deepcopy(E['accessors'])
    out['images'] = copy.deepcopy(E.get('images', []))
    out['textures'] = copy.deepcopy(E.get('textures', []))
    out['samplers'] = copy.deepcopy(E.get('samplers', [])) or [{}]
    out['meshes'] = copy.deepcopy(E['meshes'])
    binb = bytearray(ebin)

    def add_view(data, target=None):
        while len(binb) % 4: binb.append(0)
        off = len(binb); binb.extend(data)
        bv = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: bv['target'] = target
        out['bufferViews'].append(bv); return len(out['bufferViews']) - 1

    def add_texture(png, name, sampler):
        bv = add_view(png)
        out['images'].append({'name': name, 'bufferView': bv, 'mimeType': 'image/png'})
        out['textures'].append({'source': len(out['images']) - 1, 'sampler': sampler})
        return len(out['textures']) - 1

    # --- huesos nuevos (física de falda, mangas y corbata)
    for b in springs['bones']:
        p = name2node[b['parent']]; Wp = W[p]
        loc = np.linalg.inv(Wp) @ np.append(bl2gl(b['head']), 1.0)
        nodes.append({'name': b['name'], 'translation': [round(float(x), 6) for x in loc[:3]]})
        i = len(nodes) - 1; nodes[p].setdefault('children', []).append(i); name2node[b['name']] = i
        M = np.eye(4); M[:3, 3] = loc[:3]; W[i] = Wp @ M

    # --- piel (skin): mismas articulaciones que el GLB, pero con los nodos del esqueleto original
    es = E['skins'][0]; joints = []
    for k in es['joints']:
        nm = E['nodes'][k]['name']
        if nm not in name2node: raise SystemExit('hueso sin nodo en el VRM: ' + nm)
        joints.append(name2node[nm])
    ibm = np.stack([np.linalg.inv(W[j]).T.reshape(-1) for j in joints]).astype('<f4')     # column-major
    bv = add_view(ibm.tobytes())
    out['accessors'].append({'bufferView': bv, 'componentType': 5126, 'count': len(joints), 'type': 'MAT4'})
    out['skins'] = [{'joints': joints, 'inverseBindMatrices': len(out['accessors']) - 1, 'skeleton': name2node['J_Bip_C_Hips']}]

    # --- nodos de malla
    mesh_idx = {m['name']: i for i, m in enumerate(out['meshes'])}
    for nm in ('Body', 'Face', 'Hair'):
        i = name2node[nm]; nodes[i]['mesh'] = mesh_idx[nm]; nodes[i]['skin'] = 0
    out_nodes = []
    for nm in ('Outfit', 'Sheer'):              # Sheer: tela transparente (solo el traje de playa)
        if nm in mesh_idx: nodes.append({'name': nm, 'mesh': mesh_idx[nm], 'skin': 0}); out_nodes.append(len(nodes) - 1)
    roots += out_nodes
    out['nodes'] = nodes
    out['scenes'] = [{'nodes': roots}]; out['scene'] = 0
    # rejillas de tela para el visor de Fi.OS (otros visores las ignoran), en coordenadas glTF de reposo
    cloth = [{**c, 'p': [round(float(x), 5) for q in c['p'] for x in bl2gl(q)]} for c in springs.get('cloth', [])]
    if cloth: out['scenes'][0]['extras'] = {'fiaCloth': cloth}

    # --- materiales (MToon)
    orig_mats = {m['name']: m for m in O['materials']}
    nearest = {'magFilter': 9729, 'minFilter': 9729, 'wrapS': 33071, 'wrapT': 33071}    # atlas: sin mipmaps (colores limpios)
    out['samplers'].append(nearest); s_atlas = len(out['samplers']) - 1
    mats = []
    for em in E['materials']:
        nm = em['name'].split('.')[0]
        btex = em.get('pbrMetallicRoughness', {}).get('baseColorTexture', {}).get('index')
        if nm in orig_mats:
            m = copy.deepcopy(orig_mats[nm]); m['name'] = nm
            for k in ('normalTexture', 'emissiveTexture', 'occlusionTexture'): m.pop(k, None)
            m['emissiveFactor'] = [0, 0, 0]
            m['pbrMetallicRoughness']['baseColorTexture'] = {'index': btex, 'texCoord': 0}
            mt = m['extensions']['VRMC_materials_mtoon']
            for k in ('outlineWidthMultiplyTexture', 'rimMultiplyTexture', 'matcapTexture', 'uvAnimationMaskTexture',
                      'shadingShiftTexture'): mt.pop(k, None)
            mt['shadeMultiplyTexture'] = {'index': btex}
            mt.update(MTOON_OVERRIDES.get(nm, {}))
        elif nm == 'Fia_Outfit':
            etex = em.get('emissiveTexture', {}).get('index')
            for t in (btex, etex):
                if t is not None: out['textures'][t]['sampler'] = s_atlas
            stex = add_texture(shade_png, 'Fia_Outfit_shade', s_atlas)
            m = {'name': nm, 'alphaMode': 'OPAQUE', 'doubleSided': True,
                 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'baseColorTexture': {'index': btex, 'texCoord': 0},
                                          'metallicFactor': 0, 'roughnessFactor': 1},
                 'emissiveFactor': [1, 1, 1], 'emissiveTexture': {'index': etex, 'texCoord': 0},
                 'extensions': {'KHR_materials_unlit': {}, 'KHR_materials_emissive_strength': {'emissiveStrength': 6.0},
                                'VRMC_materials_mtoon': outfit_mtoon(btex, stex)}}
        elif nm == 'Fia_Sheer':
            m = {'name': nm, 'alphaMode': 'BLEND', 'doubleSided': True,
                 'pbrMetallicRoughness': {'baseColorFactor': [0.72, 0.88, 1.0, 0.34], 'metallicFactor': 0, 'roughnessFactor': 1}, 'emissiveFactor': [0, 0, 0],
                 'extensions': {'KHR_materials_unlit': {}, 'VRMC_materials_mtoon': dict(
                     specVersion='1.0', transparentWithZWrite=False, renderQueueOffsetNumber=0, shadeColorFactor=[0.5, 0.72, 0.98], shadingShiftFactor=-0.05,
                     shadingToonyFactor=0.6, giEqualizationFactor=0.9, parametricRimColorFactor=[0.35, 0.5, 0.6], parametricRimFresnelPowerFactor=2.6,
                     parametricRimLiftFactor=0.0, rimLightingMixFactor=0.6, outlineWidthMode='none', outlineWidthFactor=0.0)}}
        else:
            m = em
        mats.append(m)
    out['materials'] = mats
    hair_m = next(m for m in mats if m['name'] == 'Hair_00_HAIR'); hair_m['doubleSided'] = True

    # --- VRMC_vrm: humanoid (mismos nodos), expresiones con los índices nuevos, meta de Fia
    vrm = copy.deepcopy(O['extensions']['VRMC_vrm'])
    o_names = O['meshes'][1]['extras']['targetNames']
    e_names = E['meshes'][mesh_idx['Face']]['extras']['targetNames']
    e_idx = {n: i for i, n in enumerate(e_names)}
    short = {n.split('Fcl_')[-1]: i for i, n in enumerate(e_names)}
    face_node = name2node['Face']
    for group in vrm['expressions'].values():
        for ex in group.values():
            for b in ex.get('morphTargetBinds', []):
                b['index'] = e_idx[o_names[b['index']]]; b['node'] = face_node
    custom = vrm['expressions'].setdefault('custom', {})
    for nm, (binds, ob) in CUSTOM_EXPR.items():
        custom[nm] = {'isBinary': False, 'overrideBlink': ob, 'overrideLookAt': 'none', 'overrideMouth': 'none',
                      'morphTargetBinds': [{'node': face_node, 'index': short[k], 'weight': w} for k, w in binds]}
    vrm['firstPerson']['meshAnnotations'] += [{'node': i, 'type': 'auto'} for i in out_nodes]
    meta = vrm['meta']
    meta.update({'name': 'Fia (Fi.OS)', 'version': 'rt1', 'authors': ['Fi.OS'],
                 'copyrightInformation': 'Fia (c) Fi.OS. Base: VRM1_Constraint_Twist_Sample (c) 2022 pixiv Inc.',
                 'avatarPermission': 'onlyAuthor', 'commercialUsage': 'corporation', 'creditNotation': 'required',
                 'allowRedistribution': False, 'modification': 'prohibited',
                 'allowExcessivelyViolentUsage': False, 'allowExcessivelySexualUsage': False,
                 'allowPoliticalOrReligiousUsage': False, 'allowAntisocialOrHateUsage': False})
    meta.pop('thumbnailImage', None)

    # --- física: pelo original + falda, mangas y corbata nuevas
    sb = copy.deepcopy(O['extensions']['VRMC_springBone'])
    # (el pelo y la ropa de la base ya no están: sus resortes tampoco)
    sb['springs'] = [s for s in sb['springs'] if not s['name'].startswith('Tops') and not any('_Hair' in nodes[j['node']]['name'] for j in s['joints'])]
    gidx = {g['name']: i for i, g in enumerate(sb['colliderGroups'])}
    arm_groups = {
        'LArm': [i for n, i in gidx.items() if n.lower() in ('leftlowerarm', 'lefthand', 'leftupperarm')],
        'RArm': [i for n, i in gidx.items() if n.lower() in ('rightlowerarm', 'righthand', 'rightupperarm')],
    }
    new_groups = {}
    for c in springs['colliders']:
        node = name2node[c['bone']]; R = np.linalg.inv(W[node][:3, :3])
        off = R @ bl2gl(c['offset'])
        shape = {'offset': [round(float(x), 5) for x in off], 'radius': c['radius']}
        if c['shape'] == 'capsule': shape['tail'] = [round(float(x), 5) for x in R @ bl2gl(c['tail'])]
        sb['colliders'].append({'node': node, 'shape': {c['shape']: shape}})
        new_groups.setdefault(c['group'], []).append(len(sb['colliders']) - 1)
    for g, cs in new_groups.items():
        sb['colliderGroups'].append({'name': g, 'colliders': cs}); gidx[g] = len(sb['colliderGroups']) - 1
    use_limit = False
    for s in springs['springs']:
        groups = []
        for g in s['colliderGroups']: groups += arm_groups.get(g) or [gidx[g]]
        joints = [{'node': name2node[n], 'hitRadius': s['hitRadius'], 'stiffness': s['stiffness'],
                   'gravityPower': s['gravityPower'], 'gravityDir': [0, -1, 0], 'dragForce': s['dragForce']} for n in s['joints']]
        if s.get('limit'):
            # cada hueso que se mueve (todos menos la punta) lleva su cono de límite
            for jt, nxt in zip(joints, joints[1:]):
                jt['extensions'] = {'VRMC_springBone_limit': cone_limit(nodes, W, jt['node'], nxt['node'], **s['limit'])}
            use_limit = True
        sb['springs'].append({'name': s['name'], 'colliderGroups': groups, 'joints': joints})

    out['extensions'] = {'VRMC_vrm': vrm, 'VRMC_springBone': sb}
    out['extensionsUsed'] = ['KHR_materials_unlit', 'KHR_materials_emissive_strength', 'VRMC_materials_mtoon',
                             'VRMC_node_constraint', 'VRMC_springBone', 'VRMC_vrm']
    if use_limit: out['extensionsUsed'].append('VRMC_springBone_limit')
    out['buffers'][0]['byteLength'] = len(binb)
    glb_write(a.out, out, binb)
    tri = 0
    for m in out['meshes']:
        for p in m['primitives']: tri += out['accessors'][p['indices']]['count'] // 3
    print('VRM', a.out, '%.1f MB' % (os.path.getsize(a.out) / 1e6), 'mallas', len(out['meshes']), 'materiales', len(mats),
          'triángulos', tri, 'huesos nuevos', len(springs['bones']), 'cadenas de física', len(sb['springs']),
          'colisionadores', len(sb['colliders']))

if __name__ == '__main__':
    main()
