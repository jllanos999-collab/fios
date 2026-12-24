"""Herramientas para los escenarios: materiales anime con niebla, rocas, agua, cielos pintados y utileria."""
import math, os
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter
import personaje as P
from arte import lin

FUENTE = os.path.join(P.HERE, '..', '..', 'tools', 'blender', 'font-bold.otf')
AMB = {}


def ambiente(niebla=(200, 210, 220), cerca=8, lejos=60, sombra=(110, 100, 150), medio=(190, 180, 210), rayo=5., tinte=(255, 255, 255)):
    """Luz del escenario. sombra y medio multiplican el color; rayo = alcance de las sombras; tinte = color sobre los personajes."""
    AMB.update(niebla=lin(niebla), cerca=cerca, lejos=lejos, sombra=lin(sombra), medio=lin(medio), rayo=rayo, tinte=lin(tinte))


# ---------- materiales ----------
def por(s, a, b, f=1.):
    x = s.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = f
    for i, q in ((6, a), (7, b)):
        if isinstance(q, tuple): x.inputs[i].default_value = (*q, 1)
        else: s.l(q, x.inputs[i])
    return x.outputs[2]


def pos(s, ejes='xyz', esc=(1, 1, 1), mueve=(0, 0, 0)):
    """Posicion en el mundo con los ejes reordenados y escalados."""
    g = s.n('ShaderNodeNewGeometry'); a = s.n('ShaderNodeSeparateXYZ'); b = s.n('ShaderNodeCombineXYZ'); s.l(g.outputs['Position'], a.inputs[0])
    for i, e in enumerate(ejes): s.l(s.val('ADD', s.val('MULTIPLY', a.outputs['xyz'.index(e)], esc[i]), mueve[i]), b.inputs[i])
    return b.outputs[0]


def ruido(s, v, escala=1., detalle=2., rug=.5, dist=0.):
    n = s.n('ShaderNodeTexNoise'); s.l(v, n.inputs['Vector'])
    for k, q in (('Scale', escala), ('Detail', detalle), ('Roughness', rug), ('Distortion', dist)): n.inputs[k].default_value = q
    return n.outputs[0]


def grieta(s, v, escala, ancho):
    n = s.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); s.l(v, n.inputs['Vector']); n.inputs['Scale'].default_value = escala
    return s.val('SUBTRACT', 1, s.step(n.outputs['Distance'], ancho, ancho * .5))


def ladrillo(ejes, w, h, junta, c1, c2, cj, salto=.5):
    """Color de ladrillo, azulejo o tabla en metros."""
    def f(s):
        b = s.n('ShaderNodeTexBrick', offset=salto); s.l(pos(s, ejes + 'xyz'.replace(ejes[0], '').replace(ejes[1], ''), (1, 1, 0)), b.inputs['Vector'])
        for k, q in (('Scale', 1), ('Mortar Size', junta), ('Mortar Smooth', .1), ('Brick Width', w), ('Row Height', h), ('Bias', 0)): b.inputs[k].default_value = q
        for k, q in (('Color1', c1), ('Color2', c2), ('Mortar', cj)): b.inputs[k].default_value = (*lin(q), 1)
        return b.outputs[0]
    return f


def manchas(c1, c2, escala=1., corte=.5, esc=(1, 1, 1), grietas=None, c3=None):
    """Dos (o tres) colores planos con borde de pincel, y grietas de tinta opcionales."""
    def f(s):
        v = pos(s, 'xyz', esc); q = ruido(s, v, escala, 3, .55, .4); o = s.mix(s.step(q, corte, .012), lin(c1), lin(c2))
        if c3: o = s.mix(s.step(q, corte + .10, .012), o, lin(c3))
        if grietas: o = s.mix(s.val('MULTIPLY', grieta(s, v, *grietas), s.step(ruido(s, v, grietas[0] * .8), .52, .05)), o, lin((26, 18, 34)))
        return o
    return f


def M(name, base, edge=(.42, .02), sombra=True, niebla=True, tono=True):
    """Material plano de tres tonos con sombra arrojada y niebla. base: sRGB o funcion(s) -> color."""
    s = P.NT(name); c = base(s) if callable(base) else lin(base); g = s.n('ShaderNodeNewGeometry')
    if tono:
        d = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); s.l(g.outputs['Normal'], d.inputs[0]); d.inputs[1].default_value = P.LIGHT; d = d.outputs['Value']
        if sombra:
            r = s.n('ShaderNodeRaycast'); o = s.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); s.l(g.outputs['Normal'], o.inputs[0]); o.inputs[1].default_value = (.02,) * 3; s.l(g.outputs['Position'], o.inputs[2])
            s.l(o.outputs[0], r.inputs['Position']); r.inputs['Direction'].default_value = P.LIGHT; r.inputs['Length'].default_value = AMB['rayo']
            q = s.n('ShaderNodeRaycast'); o = s.n('ShaderNodeVectorMath', operation='ADD'); s.l(r.outputs['Hit Position'], o.inputs[0]); o.inputs[1].default_value = P.LIGHT * .002; s.l(o.outputs[0], q.inputs['Position']); q.inputs['Direction'].default_value = P.LIGHT; q.inputs['Length'].default_value = AMB['rayo']
            d = s.val('SUBTRACT', d, s.val('MULTIPLY', s.val('MULTIPLY', r.outputs[0], q.outputs[0]), 1.2))                 # dos impactos = solido; uno = halo, rayo de luz o contorno
        t = s.mix(s.step(d, edge[0], .012), s.mix(s.step(d, edge[1], .012), AMB['sombra'], AMB['medio']), (1., 1., 1.)); c = por(s, c, t)
    if niebla:
        z = s.n('ShaderNodeCameraData').outputs['View Distance']; k = s.val('MULTIPLY', s.val('SUBTRACT', z, AMB['cerca']), 1 / (AMB['lejos'] - AMB['cerca']), True); c = s.mix(k, c, AMB['niebla'])
    e = s.n('ShaderNodeEmission'); o = s.n('ShaderNodeOutputMaterial')
    if isinstance(c, tuple): e.inputs[0].default_value = (*c, 1)
    else: s.l(c, e.inputs[0])
    s.l(e.outputs[0], o.inputs[0]); return s.m


def luz(name, c, f=1.):
    m = P.solid(name, lin(c)); m.node_tree.nodes['Emission'].inputs[1].default_value = f; return m


def transparente(s, c, a):
    e, t, m, o = s.n('ShaderNodeEmission'), s.n('ShaderNodeBsdfTransparent'), s.n('ShaderNodeMixShader'), s.n('ShaderNodeOutputMaterial')
    if isinstance(c, tuple): e.inputs[0].default_value = (*c, 1)
    else: s.l(c, e.inputs[0])
    if isinstance(a, (int, float)): m.inputs[0].default_value = a
    else: s.l(a, m.inputs[0])
    s.l(t.outputs[0], m.inputs[1]); s.l(e.outputs[0], m.inputs[2]); s.l(m.outputs[0], o.inputs[0]); return s.m


def tinte_personajes(rigs):
    """Lleva el color de luz del escenario a los personajes (nodo TINTE en cada material)."""
    vistos = set()
    for r in rigs:
        for ob in r.children:
            for m in ob.data.materials:
                if not m or m.name in vistos: continue
                vistos.add(m.name); t = m.node_tree
                for e in [n for n in t.nodes if n.type == 'EMISSION']:
                    x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.name = 'TINTE'; x.inputs[7].default_value = (*AMB['tinte'], 1)
                    if e.inputs[0].links: t.links.new(e.inputs[0].links[0].from_socket, x.inputs[6])
                    else: x.inputs[6].default_value = e.inputs[0].default_value
                    t.links.new(x.outputs[2], e.inputs[0])


# ---------- formas ----------
def objeto(name, V, F, mat, suave=False, th=.008, fuera=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if fuera: bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if suave: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(mat)
    if th: P.outline(ob, th)
    return ob


def giro(eje, g): return np.array(Matrix.Rotation(math.radians(g), 3, Vector(eje)))


def caja(name, c, t, mat, bisel=.012, R=None, th=.008):
    """Caja de centro c y tamano t."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, 'co', Vector([v.co[i] * t[i] for i in range(3)])) for v in bm.verts]
    if bisel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bisel, min(t) * .45), segments=2, affect='EDGES')
    V = np.array([v.co for v in bm.verts]); bm.verts.index_update(); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    if R is not None: V = V @ np.array(R).T
    return objeto(name, V + np.array(c), F, mat, th=th)


def torno(name, perfil, mat, c=(0, 0, 0), eje=(0, 0, 1), n=36, suave=True, th=.006):
    """Solido de revolucion: perfil = [(radio, altura)]."""
    q = np.arange(n) * 2 * math.pi / n; V = np.array([(r * math.cos(a), r * math.sin(a), z) for r, z in perfil for a in q]); K = len(perfil)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(K - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((K - 1) * n, K * n))]
    R = np.array(Vector((0, 0, 1)).rotation_difference(Vector(eje)).to_matrix()); return objeto(name, V @ R.T + np.array(c), F, mat, suave, th)


def cil(name, a, b, r, mat, r2=None, n=24, th=.006, bisel=0.):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; e = bisel
    return torno(name, [(r - e, 0), (r, e), (r2, L - e), (r2 - e, L)] if e else [(r, 0), (r2, L)], mat, a, b - a, n, not e and n > 8, th)


def tubo(name, pts, r, mat, n=10, th=.004, cierra=False, recto=False):
    p = P.cara.curve(pts, 8) if len(pts) > 2 and not cierra and not recto else np.array(pts, float); K = len(p); V = []; up = np.array([.12, .33, .93])
    for i in range(K):
        t = p[(i + 1) % K if cierra else min(i + 1, K - 1)] - p[i - 1 if cierra else max(i - 1, 0)]; t = t / np.linalg.norm(t); a = np.cross(t, up); a /= np.linalg.norm(a); b = np.cross(t, a)
        V += [p[i] + r * (math.cos(q) * a + math.sin(q) * b) for q in np.arange(n) * 2 * math.pi / n]
    m = K if cierra else K - 1; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) % K * n + (j + 1) % n, (i + 1) % K * n + j) for i in range(m) for j in range(n)]
    if not cierra: F += [tuple(range(n)), tuple(range((K - 1) * n, K * n))]
    return objeto(name, V, F, mat, True, th)


def cadena(name, pts, mat, eslabon=.085, r=.011):
    p = P.cara.curve(pts, 40) if len(pts) > 2 else np.linspace(pts[0], pts[1], 200); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(s[-1] / (eslabon * .72)))
    for i in range(n):
        c = np.array([np.interp((i + .5) / n * s[-1], s, p[:, k]) for k in range(3)]); d = np.array([np.interp((i + .9) / n * s[-1], s, p[:, k]) for k in range(3)]) - c; d /= np.linalg.norm(d); a = np.cross(d, (.1, .9, .3)); a /= np.linalg.norm(a); b = np.cross(d, a)
        if i % 2: a = b
        tubo(f'{name}{i}', [c + d * eslabon * .5 * math.cos(q) + a * eslabon * .30 * math.sin(q) for q in np.arange(14) * 2 * math.pi / 14], r, mat, 7, .003, True)


def roca(name, c, r, mat, seed=0, n=26, th=.02, bisel=.02, base=True):
    """Roca facetada: envolvente de puntos sobre un elipsoide, con la base plana."""
    g = np.random.default_rng(seed); q = g.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; q *= g.uniform(.82, 1.08, (n, 1)); q = q * np.array(r)
    if base: q[:, 2] = np.maximum(q[:, 2], -r[2] * .55)
    bm = bmesh.new(); [bm.verts.new(v) for v in q]; h = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=list({v for v in h['geom_interior'] + h['geom_unused'] if isinstance(v, bmesh.types.BMVert)}), context='VERTS')
    bmesh.ops.dissolve_limit(bm, angle_limit=.16, verts=bm.verts[:], edges=bm.edges[:]); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel * max(r), segments=1, affect='EDGES'); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.verts.index_update(); V = np.array([v.co for v in bm.verts]) + np.array(c); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return objeto(name, V, F, mat, th=th)


def parte(ob, punto, normal, dentro, sep, giros):
    """Divide un objeto por un plano en dos mitades separadas; la cara del corte lleva otro material."""
    out = []
    for sg in (1, -1):
        o = ob.copy(); o.data = ob.data.copy(); bpy.context.collection.objects.link(o); o.name = f'{ob.name}_{"a" if sg > 0 else "b"}'; o.modifiers.clear(); o.data.materials.clear(); o.data.materials.append(ob.data.materials[0]); o.data.materials.append(dentro)
        bm = bmesh.new(); bm.from_mesh(o.data); no = Vector(normal) * -sg; r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=punto, plane_no=no, clear_outer=True)
        ed = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        for f in bmesh.ops.holes_fill(bm, edges=ed)['faces']: f.material_index = 1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); piv = Matrix.Translation(Vector(punto)); o.matrix_world = Matrix.Translation(Vector(normal) * sep * sg) @ piv @ Matrix.Rotation(math.radians(giros * sg), 4, Vector((0, 1, 0))) @ piv.inverted()
        P.outline(o, .02); o.modifiers['contorno'].material_offset = 5; out.append(o)
    bpy.data.objects.remove(ob); return out


def suelo(name, x, y, z, mat, n=1, alto=None):
    """Plano horizontal; alto(x, y) le da relieve."""
    X, Y = np.meshgrid(np.linspace(*x, n + 1), np.linspace(*y, n + 1)); Z = np.full(X.shape, float(z)) + (alto(X, Y) if alto else 0); k = n + 1
    F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n) for j in range(n)]; return objeto(name, np.stack([X, Y, Z], -1).reshape(-1, 3), F, mat, True, 0, False)


def pared(name, a, b, z0, z1, mat, huecos=()):
    """Pared de a a b (x, y). Huecos: (s0, s1, z0, z1) en metros a lo largo."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; S = sorted({0, L, *[q for h in huecos for q in h[:2]]}); Z = sorted({z0, z1, *[q for h in huecos for q in h[2:]]}); V, F = [], []
    for i in range(len(S) - 1):
        for j in range(len(Z) - 1):
            sm, zm = (S[i] + S[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if any(h[0] < sm < h[1] and h[2] < zm < h[3] for h in huecos): continue
            k = len(V); V += [(*(a + u * s), z) for s, z in ((S[i], Z[j]), (S[i + 1], Z[j]), (S[i + 1], Z[j + 1]), (S[i], Z[j + 1]))]; F.append((k, k + 1, k + 2, k + 3))
    return objeto(name, V, F, mat, th=0, fuera=False)


def hierba(name, zona, n, mats, alto=(.10, .30), seed=1, fuera=lambda x, y: False, z=lambda x, y: 0 * x, ancho=.10):
    """Matas de hojas planas y afiladas."""
    g = np.random.default_rng(seed); L = [([], []) for _ in mats]
    for _ in range(n):
        x, y = g.uniform(*zona[:2]), g.uniform(*zona[2:])
        if fuera(x, y): continue
        V, F = L[g.integers(len(mats))]; zz = float(z(x, y))
        for _ in range(g.integers(3, 7)):
            h = g.uniform(*alto); a = g.uniform(-1, 1); w = h * ancho; dx = a * h * .7; b = np.array([x + g.uniform(-.06, .06), y + g.uniform(-.05, .05), zz - .01]); k = len(V)
            V += [b + [-w, 0, 0], b + [w, 0, 0], b + [dx * .35 + w * .8, 0, h * .6], b + [dx * .35 - w * .8, 0, h * .6], b + [dx, 0, h]]; F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
    for i, ((V, F), m) in enumerate(zip(L, mats)):
        if V: objeto(f'{name}{i}', V, F, m, th=0, fuera=False)


def texto(t, c, alto, mat, R=((1, 0, 0), 90), fondo=.004):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = t; cu.size = alto; cu.align_x = cu.align_y = 'CENTER'; cu.extrude = fondo; cu.font = bpy.data.fonts.load(FUENTE, check_existing=True); ob = bpy.data.objects.new('txt_' + t[:8], cu); bpy.context.collection.objects.link(ob)
    M_ = Matrix.Identity(4)
    for e, g in (R if isinstance(R, list) else [R]): M_ = Matrix.Rotation(math.radians(g), 4, Vector(e)) @ M_
    ob.matrix_world = Matrix.Translation(Vector(c)) @ M_; cu.materials.append(mat); return ob


# ---------- pintura ----------
def lona(name, im, c, w, h, R=None, a=1.):
    """Imagen pintada sobre un plano vertical que mira a la camara, sin sombreado."""
    b = bpy.data.images.new(name, im.width, im.height, alpha=True); q = np.asarray(im.convert('RGBA'), np.float32)[::-1] / 255; b.pixels.foreach_set(q.ravel()); b.pack(); b.alpha_mode = 'STRAIGHT'
    V = np.array([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]); V = (V @ np.array(R).T if R is not None else V) + np.array(c)
    s = P.NT(name); ob = objeto(name, V, [(0, 1, 2, 3)], s.m, th=0, fuera=False); uv = ob.data.uv_layers.new(); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    t = s.n('ShaderNodeTexImage', extension='EXTEND'); t.image = b; transparente(s, t.outputs[0], s.val('MULTIPLY', t.outputs[1], a)); return ob


def degradado(w, h, cols):
    """cols: [(altura 0 arriba..1 abajo, color)]"""
    t = np.linspace(0, 1, h); a = np.stack([np.interp(t, [c[0] for c in cols], [c[1][k] for c in cols]) for k in range(3)], -1); return Image.fromarray(np.repeat(a[:, None], w, 1).astype(np.uint8), 'RGB').convert('RGBA')


def nubes(im, lista, c, seed=3, esc=1.):
    """Nubes de cumulos en tres tonos: lista de (x, y, ancho) en 0..1. c = (luz, medio, sombra)."""
    g = np.random.default_rng(seed); W, H = im.size
    for x, y, w in lista:
        B = [(x * W + g.normal() * w * W * .24, y * H - abs(g.normal()) * w * W * .13 * esc, w * W * g.uniform(.07, .17) * esc) for _ in range(30)]; base = y * H + w * W * .05
        for col, dx, dy, k in ((c[2], 0, 0, 1), (c[1], -.10, -.16, .92), (c[0], -.24, -.36, .72)):
            m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
            for a, b, r in B: d.ellipse([a + dx * r - r * k * 1.25, b + dy * r - r * k, a + dx * r + r * k * 1.25, b + dy * r + r * k], fill=255)
            d.rectangle([0, base, W, H], fill=0); im.paste(Image.new('RGBA', im.size, (*col, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(1.2)))
    return im


def sierra(w, h, picos, c, seed=0, nieve=None, rug=.05):
    """Cordillera recortada con caras de luz y sombra. picos: [(x, altura)] en 0..1. c = (luz, sombra)."""
    g = np.random.default_rng(seed); im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); xs = np.linspace(0, 1, 160); y = np.interp(xs, [p[0] for p in picos], [p[1] for p in picos]) + g.normal(size=160) * rug * .35 + np.sin(xs * 70 + seed) * rug * .3
    y = np.clip(y, .02, .98); pt = lambda a, b: (a * w, (1 - b) * h); d.polygon([pt(0, 0)] + [pt(a, b) for a, b in zip(xs, y)] + [pt(1, 0)], fill=(*c[0], 255))
    for i in range(1, 159):
        if y[i] > y[i - 1] and y[i] >= y[i + 1]:                  # cada cresta tira una cara en sombra
            q = y[i] * g.uniform(.35, .8); a = xs[i]; e = [pt(a, y[i])] + [pt(xs[j], y[j] - .001) for j in range(i + 1, min(i + 5, 160))]; d.polygon(e + [pt(a + q * .22, y[i] - q), pt(a + q * .06, y[i] - q * .75), pt(a + q * .07, y[i] - q * .4), pt(a - .004, y[i] - q * .22)], fill=(*c[1], 255))
    m = np.asarray(im).copy(); al = np.zeros((h, w)); yy = (1 - np.interp(np.linspace(0, 1, w), xs, y)) * h; al[np.arange(h)[:, None] >= yy[None]] = 255; m[..., 3] = al; return Image.fromarray(m)


def halo(name, c, r, col, a=.6, R=None):
    k = 128; g = np.hypot(*np.meshgrid(np.linspace(-1, 1, k), np.linspace(-1, 1, k))); im = np.zeros((k, k, 4), np.uint8); im[..., :3] = col; im[..., 3] = 255 * np.clip(1 - g, 0, 1)**1.6; return lona(name, Image.fromarray(im), c, 2 * r, 2 * r, R, a)


def haz(name, pts, col, a=.25):
    """Rayo de luz: cuadrilatero (dos puntos arriba, dos abajo) que se desvanece hacia abajo y a los lados."""
    n = 14; p = np.array(pts, float); V, U, F = [], [], []
    for i in range(n + 1):
        for j in range(n + 1): u, v = j / n, i / n; V.append((p[0] * (1 - u) + p[1] * u) * (1 - v) + (p[2] * (1 - u) + p[3] * u) * v); U.append(min(1, 4 * u, 4 * (1 - u)) * (1 - v)**1.2)
    F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(n) for j in range(n)]
    s = P.NT(name); ob = objeto(name, V, F, s.m, th=0, fuera=False); P.attr(ob, 'haz', U); t = s.n('ShaderNodeAttribute', attribute_name='haz'); transparente(s, lin(col), s.val('MULTIPLY', t.outputs['Fac'], a)); return ob


def agua(name, x, y, z, c, a=.62, fluye=(1, .28), escala=1.6, blanco=.655, niebla=True):
    """Superficie de agua: c = (hondo, medio, claro, espuma). fluye: estira las manchas en x e y."""
    s = P.NT(name); v = pos(s, 'xyz', (fluye[0], fluye[1], 1)); q = ruido(s, v, escala, 2.5, .5, 1.1); o = s.mix(s.step(q, .47, .012), lin(c[0]), lin(c[1])); o = s.mix(s.step(q, .56, .012), o, lin(c[2])); e = s.step(q, blanco, .010); o = s.mix(e, o, lin(c[3]))
    if niebla: k = s.val('MULTIPLY', s.val('SUBTRACT', s.n('ShaderNodeCameraData').outputs['View Distance'], AMB['cerca']), 1 / (AMB['lejos'] - AMB['cerca']), True); o = s.mix(k, o, AMB['niebla'])
    transparente(s, o, s.val('MAXIMUM', a, e)); return suelo(name, x, y, z, s.m)


def ondas(name, c, radios, mat, w=.03, achata=1.):
    """Anillos sobre el agua."""
    V, F, n = [], [], 72
    for i, r in enumerate(radios):
        k = len(V); ww = w * (1 - .6 * i / max(1, len(radios)))
        for q in np.arange(n) * 2 * math.pi / n: g = ww * (.55 + .45 * math.sin(3 * q + i)); V += [(c[0] + (r - g) * math.cos(q), c[1] + (r - g) * math.sin(q) * achata, c[2]), (c[0] + (r + g) * math.cos(q), c[1] + (r + g) * math.sin(q) * achata, c[2])]
        F += [(k + 2 * j, k + 2 * j + 1, k + (2 * j + 3) % (2 * n), k + (2 * j + 2) % (2 * n)) for j in range(n)]
    return objeto(name, V, F, mat, th=0, fuera=False)


def copa_arbol(name, c, r, mat, seed=0):
    """Follaje: racimo de esferas con borde de hojas."""
    from arte import malla
    g = np.random.default_rng(seed); B = [(np.array([g.normal() * .55, g.normal() * .28, g.uniform(-.45, .62)]) * r, r * g.uniform(.30, .52)) for _ in range(15)]
    def f(p):
        d = np.min([np.linalg.norm(p - a, axis=-1) - k for a, k in B], 0); q = p / r; return d - r * .045 * (np.sin(q[..., 0] * 17 + 2 * np.sin(q[..., 2] * 9)) * np.sin(q[..., 2] * 19 + q[..., 1] * 11))
    o, _ = malla(name, f, [-2.0 * r, -1.3 * r, -1.2 * r], [2.0 * r, 1.3 * r, 1.4 * r], r * .055, 1); o.location = c; o.data.materials.append(mat); P.outline(o, .02); return o


def ondas_hamon(name, focos, col=(226, 255, 250), a=.85, z=0., achata=1.):
    """Ondas de Hamon: aros translucidos que se cruzan, con el borde de fuera nitido. focos = [(x, y, [radios])]."""
    V, F, U, n, c = [], [], [], 96, 0
    for x, y, rs in focos:
        for R in rs:
            k = len(V); c += 1; ban = [(.70, 0), (.88, .16), (.955, .30), (.962, 1), (1., 1), (1.004, 0)]
            for r, u in ban:
                for q in np.arange(n) * 2 * math.pi / n: V.append((x + R * r * math.cos(q), y + R * r * math.sin(q) * achata, z + .0012 * c)); U.append(u * (.62 + .38 * math.sin(q * 2 + c * 1.7)))
            F += [(k + i * n + j, k + (i + 1) * n + j, k + (i + 1) * n + (j + 1) % n, k + i * n + (j + 1) % n) for i in range(len(ban) - 1) for j in range(n)]
    s = P.NT(name); ob = objeto(name, V, F, s.m, th=0, fuera=False); P.attr(ob, 'onda', U); t = s.n('ShaderNodeAttribute', attribute_name='onda'); transparente(s, lin(col), s.val('MULTIPLY', t.outputs['Fac'], a)); return ob


# ---------- utileria ----------
def pega(ob, rig, hueso, mundo=False):
    """Une un objeto modelado en pose de reposo a un hueso."""
    ob.vertex_groups.new(name=hueso).add(range(len(ob.data.vertices)), 1, 'REPLACE'); ob.parent = rig; m = ob.modifiers.new('rig', 'ARMATURE'); m.object = rig; ob.modifiers.move(len(ob.modifiers) - 1, 0); return ob


def mazo(name, a, d, mats, L=.95):
    """Mazo: a = extremo del mango, d = direccion hacia la cabeza."""
    a, d = np.array(a, float), np.array(d, float); d /= np.linalg.norm(d); e = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); e /= np.linalg.norm(e); h = a + d * L
    return [cil(name + '_mango', a, h + d * .05, .017, mats[0], .021, 12), cil(name + '_cabeza', h - e * .15, h + e * .15, .062, mats[1], n=8, bisel=.014, th=.007), cil(name + '_aro', a + d * .0, a + d * .22, .022, mats[2], n=12, th=.003)]


def espada(name, c, mats, L=.98, R=None):
    """Luck & Pluck: hoja recta clavada hacia abajo; c = punto de la guarda. mats: acero, oro, cuero, letras, sangre."""
    R = np.eye(3) if R is None else np.array(R); c = np.array(c, float); q = lambda v: np.array(v, float) @ R.T + c; w, g = .036, .008
    V = [q((sx * w * k, 0, z)) if e == 0 else q((0, e * g, z)) for z, k in ((0, 1), (-L * .88, .86)) for sx, e in ((-1, 0), (0, -1), (1, 0), (0, 1))] + [q((0, 0, -L))]
    F = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8) for i in range(4)]; objeto(name + '_hoja', V, F, mats[0], th=.004)
    tubo(name + '_guarda', [q((x, 0, .012 + .035 * abs(x / .13)**2)) for x in np.linspace(-.13, .13, 7)], .015, mats[1]); cil(name + '_puno', q((0, 0, .02)), q((0, 0, .20)), .016, mats[2], n=12); torno(name + '_pomo', [(.006, 0), (.026, .012), (.026, .034), (.008, .046)], mats[1], q((0, 0, .195)), R @ [0, 0, 1])
    e = Vector((0, 1, 0)); base = Matrix.Translation(Vector(c)) @ Matrix(R.tolist()).to_4x4()
    for i, t in enumerate('LUCK'): o = texto(t, (0, 0, 0), .058, mats[3], fondo=.001); o.matrix_world = base @ Matrix.Translation((0, -g - .003, -.12 - .062 * i)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    o = texto('P', (0, 0, 0), .070, mats[4], fondo=.001); o.matrix_world = base @ Matrix.Translation((0, -g - .003, -.055)) @ Matrix.Rotation(math.radians(90), 4, 'X')


def copa(name, c, vidrio, vino, h=.19, k=1.):
    c = np.array(c, float); torno(name + '_pie', [(.036 * k, 0), (.034 * k, .004), (.005 * k, .010), (.0045 * k, h * .48)], vidrio, c, th=.002)
    torno(name + '_vino', [(.004 * k, h * .50), (.026 * k, h * .57), (.036 * k, h * .70), (.0375 * k, h * .80)], vino, c, th=0); torno(name + '_caliz', [(.005 * k, h * .47), (.029 * k, h * .55), (.040 * k, h * .72), (.036 * k, h)], vidrio, c, th=.002)


def pesa(name, c, r, mats, kilos='50'):
    """Bola de hierro con argolla."""
    c = np.array(c, float); q = np.linspace(-math.pi / 2, math.pi / 2, 16); torno(name, [(max(r * math.cos(a), .004), r * math.sin(a)) for a in q], mats[0], c, th=.008); tubo(name + '_arg', [c + [r * .28 * math.cos(a), 0, r * 1.10 + r * .28 * math.sin(a)] for a in np.arange(12) * math.pi / 6], r * .07, mats[0], cierra=True); texto(kilos, c - [0, r * 1.01, 0], r * .62, mats[1], fondo=.004)


def barra(name, c, mats, discos=((.225, .045), (.20, .04)), L=2.1):
    """Barra olimpica a lo largo de x."""
    c = np.array(c, float); cil(name, c - [L / 2, 0, 0], c + [L / 2, 0, 0], .015, mats[0], n=14)
    for s in (1, -1):
        x = L * .31
        for i, (r, g) in enumerate(discos): cil(f'{name}_d{s}{i}', c + [s * x, 0, 0], c + [s * (x + g), 0, 0], r, mats[1 + i % (len(mats) - 1)], n=40, bisel=.010, th=.007); cil(f'{name}_n{s}{i}', c + [s * (x - .003), 0, 0], c + [s * (x + g + .004), 0, 0], r * .28, mats[0], n=24, th=.003); x += g + .006
        cil(f'{name}_t{s}', c + [s * x, 0, 0], c + [s * L / 2, 0, 0], .025, mats[0], n=14)
