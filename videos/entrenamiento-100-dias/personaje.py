"""Protagonista: humano promedio con mono de tiburon. Geometria por SDF, cel-shading y esqueleto.

Mira hacia -Y, mide ~1.75 m, unidades en metros. Uso: ver hoja.py
"""
import os, sys, math
import numpy as np
import bpy
from mathutils import Matrix, Vector, Quaternion
from skimage.measure import marching_cubes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cara

LIGHT = Vector((-.45, -.70, .75)).normalized()
C = dict(gris=(.205, .250, .315), panza=(.80, .81, .80), blanco=(.90, .90, .88), rojo=(.70, .075, .085), piel=(.42, .215, .130),
         pelo=(.030, .020, .022), media=(.88, .88, .86), chancla=(.050, .055, .070), negro=(.012, .012, .016))


# ---------- SDF ----------
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def ell(p, c, r):
    q = p - np.array(c); r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def cap(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    a, b = np.array(a, float), np.array(b, float); ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def box(p, c, h, r, R=None):
    q = p - np.array(c)
    if R is not None:
        q = q @ np.array(R)
    q = np.abs(q) - (np.array(h) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def fin(p, tri, th, r):
    """Aleta: triangulo redondeado en el plano YZ con grosor en X."""
    q = p[..., 1:]; d = np.full(q.shape[:-1], 1e9); s = np.ones(q.shape[:-1])
    t = np.array(tri, float)
    area = np.cross(np.r_[t[1] - t[0], 0], np.r_[t[2] - t[0], 0])[2]
    if area < 0:
        t = t[::-1]
    inside = np.ones(q.shape[:-1], bool)
    for i in range(3):
        a, b = t[i], t[(i + 1) % 3]; e = b - a; w = q - a
        k = np.clip((w @ e) / (e @ e), 0, 1)
        d = np.minimum(d, np.linalg.norm(w - k[..., None] * e, axis=-1))
        inside &= (e[0] * w[..., 1] - e[1] * w[..., 0]) > 0
    d2 = np.where(inside, -d, d)
    taper = th * np.clip(-d2 / .06, .25, 1)
    x = np.abs(p[..., 0]) - taper
    return np.maximum(d2, x) - r


def mesh_from(name, f, lo, hi, h):
    lo, hi = np.array(lo, float), np.array(hi, float)
    ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]
    vol = np.empty([len(a) for a in ax], np.float32)
    yz = np.stack(np.meshgrid(ax[1], ax[2], indexing='ij'), -1)
    for i, x in enumerate(ax[0]):                       # por rebanadas: poca memoria
        p = np.concatenate([np.full(yz.shape[:-1] + (1,), x), yz], -1)
        vol[i] = f(p)
    v, t, _, _ = marching_cubes(vol, 0, spacing=(h,) * 3)
    v += lo
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], t[:, ::-1].tolist())
    # orientar hacia fuera
    e = 1e-3; n = np.zeros(3 * len(me.polygons)); c = n.copy()
    me.polygons.foreach_get('normal', n); me.polygons.foreach_get('center', c)
    n, c = n.reshape(-1, 3)[::97], c.reshape(-1, 3)[::97]
    if np.mean(f(c + n * h) - f(c - n * h)) < 0:
        me.flip_normals()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob, v


def attr(ob, name, vals):
    a = ob.data.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(vals, np.float32))


# ---------- materiales ----------
class NT:
    def __init__(s, name):
        s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()

    def n(s, typ, **k):
        x = s.t.nodes.new(typ)
        for a, b in k.items():
            setattr(x, a, b)
        return x

    def l(s, a, b):
        s.t.links.new(a, b)

    def val(s, op, a, b=None, clamp=False):
        x = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, q in enumerate((a, b)):
            if q is None: continue
            if isinstance(q, (int, float)): x.inputs[i].default_value = q
            else: s.l(q, x.inputs[i])
        return x.outputs[0]

    def mix(s, f, a, b):
        x = s.n('ShaderNodeMix', data_type='RGBA')
        for i, q in ((0, f), (6, a), (7, b)):
            if isinstance(q, (int, float)): x.inputs[i].default_value = q
            elif isinstance(q, tuple): x.inputs[i].default_value = (*q, 1)
            else: s.l(q, x.inputs[i])
        return x.outputs[2]

    def step(s, v, edge, soft):
        return s.val('MULTIPLY', s.val('SUBTRACT', v, edge - soft), 1 / (2 * soft), True)


def shade(c, k=.52):
    """Sombra anime: mas oscura y un poco hacia violeta."""
    return tuple(min(1, x * k * t) for x, t in zip(c, (.92, .88, 1.10)))


def toon(name, base, layers=(), img=None, rim=True, hair=False, edge=.12, cast=True, gloss=(.115, .085, .095), brillo=.80, luz=None):
    """layers: (atributo, color) -> pinta el color donde atributo > 0. Bordes siempre nitidos."""
    s = NT(name); geo = s.n('ShaderNodeNewGeometry')
    col, sh = base, shade(base)
    for a, c in layers:
        at = s.n('ShaderNodeAttribute', attribute_name=a)
        m = s.step(at.outputs['Fac'], 0, .0006)
        col, sh = s.mix(m, col, c), s.mix(m, sh, shade(c, .66 if min(c) > .5 else .52))
    dot = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); s.l(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = LIGHT
    lit = s.step(dot.outputs['Value'], edge, .018)
    if cast and hasattr(bpy.types, 'ShaderNodeRaycast'):         # sombra proyectada dura
        rc = s.n('ShaderNodeRaycast')
        off = s.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); s.l(geo.outputs['Normal'], off.inputs[0])
        off.inputs[1].default_value = (.016,) * 3; s.l(geo.outputs['Position'], off.inputs[2])
        o2 = s.n('ShaderNodeVectorMath', operation='ADD'); s.l(off.outputs[0], o2.inputs[0]); o2.inputs[1].default_value = LIGHT * .035
        s.l(o2.outputs[0], rc.inputs['Position']); rc.inputs['Direction'].default_value = LIGHT; rc.inputs['Length'].default_value = 1.2
        lit = s.val('MULTIPLY', lit, s.val('SUBTRACT', 1, rc.outputs[0]))
    if luz:                                             # zona siempre iluminada (cara limpia, estilo anime)
        lz = s.n('ShaderNodeAttribute', attribute_name=luz); lit = s.val('MAXIMUM', lit, s.step(lz.outputs['Fac'], 0, .0010))
    out = s.mix(lit, sh, col)
    if hair:                                            # brillo en banda
        g = s.step(dot.outputs['Value'], brillo, .012)
        out = s.mix(s.val('MULTIPLY', g, lit), out, gloss)
    if img:
        uv = s.n('ShaderNodeAttribute', attribute_name='cara'); t = s.n('ShaderNodeTexImage', extension='CLIP'); t.name = 'CARA'
        t.image = img; s.l(uv.outputs['Vector'], t.inputs[0])
        fr = s.n('ShaderNodeAttribute', attribute_name='frente')
        a = s.val('MULTIPLY', t.outputs['Alpha'], s.step(fr.outputs['Fac'], .15, .05))
        dark = s.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); dark.inputs[0].default_value = 1
        s.l(t.outputs['Color'], dark.inputs[6]); s.l(s.mix(lit, (.66, .62, .74), (1., 1., 1.)), dark.inputs[7])
        out = s.mix(a, out, dark.outputs[2])
    em = s.n('ShaderNodeEmission'); o = s.n('ShaderNodeOutputMaterial')
    if isinstance(out, tuple): em.inputs[0].default_value = (*out, 1)
    else: s.l(out, em.inputs[0])
    s.l(em.outputs[0], o.inputs[0])
    return s.m


def ink_mat():
    """Casco invertido: solo se ve por dentro, asi queda el contorno."""
    s = NT('tinta'); g = s.n('ShaderNodeNewGeometry'); e = s.n('ShaderNodeEmission'); t = s.n('ShaderNodeBsdfTransparent')
    e.inputs[0].default_value = (.010, .007, .012, 1)
    m = s.n('ShaderNodeMixShader'); o = s.n('ShaderNodeOutputMaterial')
    s.l(g.outputs['Backfacing'], m.inputs[0]); s.l(e.outputs[0], m.inputs[1]); s.l(t.outputs[0], m.inputs[2]); s.l(m.outputs[0], o.inputs[0])
    return s.m


def solid(name, c):
    s = NT(name); e = s.n('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); o = s.n('ShaderNodeOutputMaterial'); s.l(e.outputs[0], o.inputs[0])
    return s.m


# ---------- medidas ----------
SH, EL, WR = np.array([.175, .015, 1.355]), np.array([.375, .025, 1.150]), np.array([.555, .005, .970])
HP, KN, AN = np.array([.098, .005, .880]), np.array([.124, -.010, .490]), np.array([.130, .015, .115])
ARM = (WR - EL) / np.linalg.norm(WR - EL)
F_ACROSS = np.array([0, -1, 0.])                        # hacia el pulgar
F_PALM = np.cross(ARM, F_ACROSS); F_PALM = F_PALM if F_PALM[0] < 0 else -F_PALM
FING = [(.0285, .066, .0100), (.0098, .073, .0104), (-.0095, .068, .0100), (-.0275, .053, .0090)]


def hpt(a, b, c=0):
    """Punto en la mano izquierda: a=hacia los dedos, b=hacia el pulgar, c=hacia la palma."""
    return WR + ARM * a + F_ACROSS * b + F_PALM * c


def folds(p, a, b, dens, amp, where):
    ab = b - a; L = np.linalg.norm(ab); u = ab / L
    w = p - a; t = (w @ u) / L; q = w - (t * L)[..., None] * u
    th = np.arctan2(q[..., 0], -q[..., 1])
    m = sum(np.exp(-((t - c) / s)**2) * k for c, s, k in where)
    return amp * m * np.sin(2 * np.pi * (t * dens + .22 * np.sin(th * 2 + 1.1) + .10 * np.sin(3 * th)))


def sdf_body(p0, buff=0.):
    p = p0.copy(); p[..., 0] = np.abs(p[..., 0])
    d = ell(p, (0, .010, 1.215), (.190 + .03 * buff, .128 + .02 * buff, .215))
    d = smin(d, ell(p, (0, -.004, 1.030), (.176 - .02 * buff, .146 - .03 * buff, .190)), .07)
    d = smin(d, ell(p, (0, .008, .890), (.180, .142, .140)), .06)
    d = smin(d, cap(p, (0, .02, 1.36), (.15, .015, 1.350), .070, .066 + .015 * buff), .05)
    d = smin(d, cap(p, (0, .02, 1.36), (0, .005, 1.43), .088, .080), .04)
    arm = np.minimum(cap(p, SH, EL, .076 + .02 * buff, .066 + .012 * buff), cap(p, EL, WR - ARM * .03, .066, .062))
    arm = smin(arm, cap(p, WR - ARM * .035, WR - ARM * .005, .046, .043), .022)
    arm = arm + folds(p, SH, EL, 3.6, .0032, [(.95, .16, 1)]) + folds(p, EL, WR, 4.5, .0048, [(.82, .13, 1)])
    d = smin(d, arm, .045)
    leg = smin(cap(p, HP, KN, .112, .098), cap(p, KN, AN + [0, 0, .07], .098, .098), .03)
    leg = smin(leg, cap(p, AN + [0, 0, .035], AN + [0, 0, .010], .060, .055), .025)
    leg = leg + folds(p, HP, KN, 3.5, .0030, [(.95, .14, 1)]) + folds(p, KN, AN, 5.0, .0062, [(.86, .15, 1)])
    d = smin(d, leg, .055)
    d = d + folds(p, np.array([0, 0, 1.30]), np.array([0, 0, .85]), 5, .0035, [(.72, .14, 1)])
    return d


def sdf_fins(p0):
    d = fin(p0, [(.06, 1.31), (.06, 1.05), (.335, 1.09)], .024, .009)
    tail = smin(cap(p0, (0, .07, .915), (0, .27, .76), .058, .040), cap(p0, (0, .27, .76), (0, .43, .712), .040, .022), .03)
    tail = smin(tail, fin(p0, [(.37, .73), (.55, .93), (.48, .715)], .017, .008), .025)
    tail = smin(tail, fin(p0, [(.37, .725), (.52, .57), (.48, .73)], .017, .008), .025)
    return np.minimum(d, tail)


def sdf_head(p0):
    p = p0.copy(); p[..., 0] = np.abs(p[..., 0])
    d = ell(p, (0, .018, 1.628), (.100, .118, .106))
    d = smin(d, ell(p, (0, -.022, 1.558), (.088, .087, .089)), .045)
    d = smin(d, ell(p, (.040, -.062, 1.562), (.036, .034, .036)), .030)
    d = smin(d, ell(p, (0, -.078, 1.492), (.034, .028, .024)), .035)
    d = smin(d, cap(p, (0, -.098, 1.605), (0, -.122, 1.560), .010, .0165), .020)
    d = smin(d, ell(p, (.0185, -.105, 1.556), (.0125, .014, .0108)), .010)
    d = smin(d, ell(p, (0, -.100, 1.519), (.030, .015, .013)), .018)
    d = smin(d, cap(p, (0, .02, 1.52), (0, .02, 1.36), .062, .066), .03)
    return d


def sdf_hair(p):
    rng = np.random.RandomState(7)
    d = np.maximum(ell(p, (0, .022, 1.640), (.108, .125, .106)), 1.668 - p[..., 2] - np.maximum(0, p[..., 1] + .03) * 3)
    for row, (n, z0, L, R0) in enumerate(((13, 1.678, .040, .0165), (12, 1.700, .044, .0190), (9, 1.722, .040, .0200))):
        for i in range(n):                              # mechon en S: grueso arriba, punta abajo
            a = math.radians(-88 + 176 * (i + .5 * (row % 2)) / (n - 1) + rng.uniform(-3, 3)); z = z0 + rng.uniform(-.004, .004) - .016 * math.sin(a)**2
            l = L * rng.uniform(.75, 1.2); bend = rng.uniform(.10, .26) * (1 if rng.rand() < .72 else -1); pts = []
            for t in np.linspace(0, 1, 6):
                h = z - l * t; k = math.sqrt(max(.05, 1 - ((h - 1.628) / .118)**2)); aa = a + bend * math.sin(t * 2.6)
                rad = .104 * k + .007 + .004 * row + .006 * math.sin(t * 3.1)
                pts.append((math.sin(aa) * rad, .010 - math.cos(aa) * rad * 1.12, h))
            rr = R0 * np.array([.85, 1, .92, .70, .42, .12]); tuft = np.full(p.shape[:-1], 1e9)
            for k in range(5): tuft = np.minimum(tuft, cap(p, pts[k], pts[k + 1], rr[k], rr[k + 1]))
            d = smin(d, tuft, .0022)
    return d


MZ, MW = 1.590, .101                                    # boca del tiburon (centro y ancho)


MT = .137                                               # alto de la boca sobre el centro


def hood_outer(p0):
    p = p0.copy(); p[..., 0] = np.abs(p[..., 0])
    d = ell(p, (0, .028, 1.625), (.148, .165, .172))
    q = p.copy(); q[..., 0] = q[..., 0] * .88
    d = smin(d, cap(q, (0, -.03, 1.742), (0, -.275, 1.768), .096, .034), .055)
    d = smin(d, ell(p, (0, .025, 1.440), (.126, .118, .062)), .05)
    return d


def mouth_cut(p):
    """Abertura en forma de gota: ancha abajo, en punta arriba."""
    z = p[..., 2] - MZ; w = MW * np.clip(1 - (np.clip(z, 0, None) / MT)**2.2, 0, 1)**.62
    k = np.where(z < 0, z / .124, 0)
    side = np.abs(p[..., 0]) - w * np.sqrt(np.clip(1 - k**2, 0, 1))
    side = np.where(z < -.124, .05, side)
    return np.maximum(side * .8, p[..., 1] - .015)


def sdf_hood(p):
    o = hood_outer(p); shell = np.maximum(o, -(o + .015))
    return -smin(-shell, mouth_cut(p), .006)


def sdf_hand(p):
    d = box(p, hpt(.040, .001), (.036, .036, .0135), .012, np.array([ARM, F_ACROSS, F_PALM]).T)
    d = smin(d, cap(p, hpt(-.05, 0), hpt(.015, 0), .026, .024), .02)
    for b, L, r in FING:
        a0, a1, a2 = hpt(.070, b * .95), hpt(.070 + L * .5, b * 1.10, .003), hpt(.070 + L, b * 1.15, .012)
        d = smin(d, np.minimum(cap(p, a0, a1, r, r * .97), cap(p, a1, a2, r * .97, r * .82)), .006)
    t0, t1, t2 = hpt(.018, .026, .004), hpt(.048, .054, .012), hpt(.077, .066, .016)
    return smin(d, np.minimum(cap(p, t0, t1, .0150, .0118), cap(p, t1, t2, .0118, .0095)), .010)


FT = np.array([.145, -.150, .046])


def sdf_sock(p):
    d = cap(p, AN + [0, 0, .06], AN + [0, .004, -.045], .043, .043)
    d = smin(d, cap(p, AN + [.002, -.03, -.060], FT, .040, .036), .04)
    return smin(d, ell(p, FT + [0, -.012, -.008], (.046, .040, .028)), .02)


def sdf_sole(p):
    yaw = math.radians(5); R = np.array([[math.cos(yaw), math.sin(yaw), 0], [-math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
    return box(p, (.139, -.068, .010), (.053, .150, .0135), .012, R)


def sdf_strap(p):
    s = sdf_sock(p); return np.maximum(np.maximum(s - .011, -(s + .004)), np.maximum(np.abs(p[..., 1] + .118) - .040, .014 - p[..., 2]))


# ---------- esqueleto ----------
def bones():
    B = [('cadera', None, (0, 0, .90), (0, 0, 1.03)), ('torso', 'cadera', (0, 0, 1.03), (0, .005, 1.20)), ('pecho', 'torso', (0, .005, 1.20), (0, .015, 1.40)),
         ('cuello', 'pecho', (0, .015, 1.40), (0, .012, 1.49)), ('cabeza', 'cuello', (0, .012, 1.49), (0, .012, 1.74)),
         ('cola1', 'cadera', (0, .10, .90), (0, .27, .76)), ('cola2', 'cola1', (0, .27, .76), (0, .50, .70))]
    for s, n in ((1, 'L'), (-1, 'R')):
        m = lambda v: (s * v[0], v[1], v[2])
        B += [(f'hombro.{n}', 'pecho', m((.03, .015, 1.36)), m(SH)), (f'brazo.{n}', f'hombro.{n}', m(SH), m(EL)), (f'antebrazo.{n}', f'brazo.{n}', m(EL), m(WR)),
              (f'mano.{n}', f'antebrazo.{n}', m(WR), m(hpt(.070, 0))),
              (f'muslo.{n}', 'cadera', m(HP), m(KN)), (f'pierna.{n}', f'muslo.{n}', m(KN), m(AN)), (f'pie.{n}', f'pierna.{n}', m(AN), m(FT))]
        for i, (b, L, r) in enumerate(FING):
            a = hpt(.070, b * .95), hpt(.070 + L * .5, b * 1.10, .003), hpt(.070 + L, b * 1.15, .012)
            B += [(f'd{i}a.{n}', f'mano.{n}', m(a[0]), m(a[1])), (f'd{i}b.{n}', f'd{i}a.{n}', m(a[1]), m(a[2]))]
        t = hpt(.018, .026, .004), hpt(.048, .054, .012), hpt(.077, .066, .016)
        B += [(f'pul_a.{n}', f'mano.{n}', m(t[0]), m(t[1])), (f'pul_b.{n}', f'pul_a.{n}', m(t[1]), m(t[2]))]
    return B


def set_weights(ob, v, names, sharp=7., esqueleto=None, esc=(1, 1, 1)):
    """Pesos por distancia a cada hueso; corte suave en las articulaciones."""
    B = {b[0]: b for b in (esqueleto or bones())}; D = []; u = v * np.array(esc)      # esc: lleva las medidas a las del protagonista
    for n in names:
        _, _, a, b = B[n]; d = np.maximum(cap(v, a, b, 0), .004)
        if n.endswith('.L'): d = d + np.clip(-v[:, 0], 0, None) * 4
        if n.endswith('.R'): d = d + np.clip(v[:, 0], 0, None) * 4
        ax = np.abs(u[:, 0])
        if n.startswith(('brazo', 'antebrazo')): d = d + np.clip(.150 - ax, 0, None) * 2.2 + np.clip(1.27 - u[:, 2] - np.clip(ax - .17, 0, None) * 1.6, 0, None) * .9 * (ax < .30)
        if n.startswith(('muslo', 'pierna')): d = d + np.clip(u[:, 2] - .90, 0, None) * 1.5
        if n in ('cadera', 'torso', 'pecho') and 'brazo.L' in names: d = d + np.clip(.80 - u[:, 2], 0, None) * 3 + np.clip(ax - .20, 0, None) * 3
        D.append(d)
    w = 1 / np.array(D)**sharp
    w /= w.sum(0); w = np.clip(w - .02, 0, None); w /= w.sum(0)
    for n, row in zip(names, w):
        g = ob.vertex_groups.new(name=n); 
        for i in np.nonzero(row)[0]: g.add([int(i)], float(row[i]), 'REPLACE')
    return w


def outline(ob, th):
    m = ob.modifiers.new('contorno', 'SOLIDIFY'); m.thickness = th; m.offset = 1; m.use_flip_normals = True; m.use_rim = False; m.material_offset = 10; m.use_quality_normals = False
    while len(ob.data.materials) < 1: ob.data.materials.append(None)
    ob.data.materials.append(ink_mat())


# trazos de tela: puntos (x, z) del lado izquierdo, vista ('f' frente, 'b' espalda), ancho
CREASES = [
    ('f', [(.020, .800), (.060, .826), (.112, .834)], .0042), ('f', [(.024, .772), (.070, .782), (.110, .776)], .0032), ('f', [(.150, .850), (.120, .880), (.105, .915)], .0030),
    ('f', [(.060, .520), (.095, .502), (.135, .512)], .0040), ('f', [(.170, .480), (.135, .466), (.105, .470)], .0034), ('f', [(.055, .455), (.080, .440), (.105, .442)], .0028),
    ('f', [(.050, .255), (.090, .232), (.140, .243)], .0042), ('f', [(.185, .215), (.150, .196), (.110, .200)], .0036), ('f', [(.065, .180), (.095, .168), (.125, .172)], .0030),
    ('f', [(.135, 1.030), (.160, 1.010), (.170, .980)], .0032), ('f', [(.340, 1.135), (.365, 1.150), (.400, 1.150)], .0036), ('f', [(.335, 1.175), (.365, 1.180), (.392, 1.196)], .0028),
    ('f', [(.500, .985), (.520, 1.000), (.545, 1.012)], .0032), ('f', [(.470, 1.020), (.492, 1.030), (.512, 1.048)], .0028),
    ('b', [(.140, 1.270), (.115, 1.240), (.105, 1.190)], .0038), ('b', [(.060, .500), (.110, .486), (.160, .500)], .0040),
    ('b', [(.055, .240), (.100, .222), (.150, .236)], .0040), ('b', [(.075, .185), (.110, .175), (.140, .182)], .0030), ('b', [(.345, 1.160), (.375, 1.165), (.400, 1.185)], .0034),
    ('b', [(.150, 1.020), (.115, 1.000), (.090, .995)], .0032)]


def creases(body, v, W, names, add, lista=None, mat=None):
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons(v.tolist(), [tuple(p.vertices) for p in body.data.polygons]); V, F = [], []
    for si in (1, -1):
        for vw, pts, w in lista or CREASES:
            s = -1 if vw == 'f' else 1; c = cara.curve(pts, 10); hit = []
            for x, z in c:
                h = bvh.ray_cast(Vector((x * si, s * .8, z)), Vector((0, -s, 0)))
                if h[0]: hit.append((h[0], h[1]))
            for i, (q, n) in enumerate(hit):
                t = (hit[min(i + 1, len(hit) - 1)][0] - hit[max(i - 1, 0)][0]).normalized(); b = n.cross(t).normalized()
                r = w * .5 * math.sin(math.pi * (.06 + .88 * i / max(1, len(hit) - 1)))**.8; k = len(V)
                V += [q + b * r + n * .0004, q + n * (.0004 + r * .5), q - b * r + n * .0004]
                if i: F += [(k - 3, k - 2, k + 1, k), (k - 2, k - 1, k + 2, k + 1)]
    me = bpy.data.meshes.new('trazos'); me.from_pydata([tuple(q) for q in V], [], F); ob = bpy.data.objects.new('trazos', me); bpy.context.collection.objects.link(ob)
    from scipy.spatial import cKDTree
    idx = cKDTree(v).query(np.array([tuple(q) for q in V]))[1]
    for n, row in zip(names, W[:, idx]):
        g = ob.vertex_groups.new(name=n)
        for i in np.nonzero(row)[0]: g.add([int(i)], float(row[i]), 'REPLACE')
    add(ob, mat or solid('m_trazo', (.055, .065, .095)), 0)


def build(expr='chill', buff=0., tex=None):
    tex = tex or os.path.join(HERE, 'out'); os.makedirs(tex, exist_ok=True)
    arm = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm); bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in bones():
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True

    def add(ob, mat, th=.0032):
        ob.data.materials.append(mat); ob.parent = rig
        ob.modifiers.new('rig', 'ARMATURE').object = rig
        if th: outline(ob, th)
        return ob

    def rigid(ob, bone):
        ob.vertex_groups.new(name=bone).add(range(len(ob.data.vertices)), 1, 'REPLACE')

    # mono
    ob, v = mesh_from('mono', lambda p: sdf_body(p, buff), (-.66, -.24, .06), (.66, .22, 1.54), .0080)
    zz = v[:, 2]; wz = np.interp(zz, [.835, .875, .97, 1.15, 1.32, 1.40, 1.50], [-.02, .062, .112, .122, .098, .070, .060])
    attr(ob, 'panza', np.minimum(wz - np.abs(v[:, 0]), -.015 - v[:, 1]))
    attr(ob, 'cierre', np.minimum(.0028 - np.abs(v[:, 0]), np.minimum(np.minimum(-.05 - v[:, 1], zz - .90), 1.45 - zz)))
    names = [b[0] for b in bones() if not b[0].startswith(('d', 'pul', 'cola', 'mano', 'pie.', 'cabeza', 'cuello'))]
    W = set_weights(ob, v, names)
    add(ob, toon('m_mono', C['gris'], [('panza', C['panza']), ('cierre', (.36, .38, .42))]))
    creases(ob, v, W, names, add)
    ob, v = mesh_from('aletas', sdf_fins, (-.11, .04, .53), (.11, .60, 1.34), .0045)
    attr(ob, 'panza', -np.ones(len(v))); attr(ob, 'cierre', -np.ones(len(v)))
    set_weights(ob, v, ['cola1', 'cola2', 'cadera', 'torso', 'pecho'])
    add(ob, bpy.data.materials['m_mono'])
    # cabeza
    ob, v = mesh_from('cabeza', sdf_head, (-.13, -.17, 1.34), (.13, .16, 1.76), .0038)
    uv = ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT')
    q = np.zeros_like(v); q[:, 0] = (v[:, 0] - cara.X0) / (cara.X1 - cara.X0); q[:, 1] = (v[:, 2] - cara.Z0) / (cara.Z1 - cara.Z0)
    uv.data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1])
    path = os.path.join(tex, f'cara_{expr}.png')
    if not os.path.exists(path): cara.face(expr, path)
    rigid(ob, 'cabeza'); add(ob, toon('m_piel_cara', C['piel'], img=bpy.data.images.load(path), edge=-.05, cast=False), .0022)
    # pelo
    ob, v = mesh_from('pelo', sdf_hair, (-.15, -.17, 1.60), (.15, .18, 1.78), .0032)
    rigid(ob, 'cabeza'); add(ob, toon('m_pelo', C['pelo'], hair=True), .0014)
    # capucha
    ob, v = mesh_from('capucha', sdf_hood, (-.19, -.35, 1.35), (.19, .24, 1.88), .0045)
    o = hood_outer(v); attr(ob, 'forro', -.0085 - o)
    line = 1.748 - (v[:, 1] + .27) * .95 + .02 * np.sin(v[:, 1] * 30)
    attr(ob, 'blanco', line - v[:, 2])
    gill = np.max([.0030 - np.abs(v[:, 1] - (.075 + .030 * k) - .25 * (v[:, 2] - 1.56)**1) for k in range(3)], 0)
    attr(ob, 'branquia', np.minimum(gill, .034 - np.abs(v[:, 2] - 1.565)) - 10 * (np.abs(v[:, 0]) < .06))
    rigid(ob, 'cabeza')
    add(ob, toon('m_capucha', C['gris'], [('blanco', C['blanco']), ('branquia', (.075, .085, .11)), ('forro', C['rojo'])]))
    # ojos y nariz del tiburon
    def on_hood(x, y):                                  # altura de la superficie superior
        z = np.linspace(1.95, 1.70, 500); d = hood_outer(np.stack([np.full(500, x), np.full(500, y), z], -1))
        return z[np.argmax(d < 0)]
    def side(y, z):
        x = np.linspace(.25, 0, 500); d = hood_outer(np.stack([x, np.full(500, y), np.full(500, z)], -1)); return x[np.argmax(d < 0)]
    ex, nx = side(-.125, 1.790), side(-.262, 1.777)
    f = lambda p: np.minimum(ell(np.abs(p) * [1, 0, 0] + p * [0, 1, 1], (ex, -.125, 1.790), (.012, .024, .026)), ell(np.abs(p) * [1, 0, 0] + p * [0, 1, 1], (nx, -.264, 1.777), (.005, .007, .0045)))
    ob, v = mesh_from('ojos_tib', f, (-.15, -.31, 1.74), (.15, -.08, 1.84), .0024); rigid(ob, 'cabeza'); add(ob, solid('m_negro', C['negro']), 0)
    f = lambda p: ell(np.abs(p) * [1, 0, 0] + p * [0, 1, 1], (ex + .0095, -.133, 1.8000), (.0045, .0065, .0072))
    ob, v = mesh_from('brillo_tib', f, (-.15, -.15, 1.78), (.15, -.11, 1.83), .0015); rigid(ob, 'cabeza'); add(ob, solid('m_brillo', (1, 1, 1)), 0)
    # dientes de fieltro en el borde de la boca
    V, F = [], []
    def rim(z):
        w = MW * np.clip(1 - (max(z, 0) / MT)**2.2, 0, 1)**.62 * math.sqrt(max(0, 1 - (z / .124 if z < 0 else 0)**2))
        y = np.linspace(-.36, .05, 900); d = hood_outer(np.stack([np.full(900, w), y, np.full(900, MZ + z)], -1))
        return np.array([w, y[np.argmax(d < 0)] + .006, MZ + z])
    zs = np.concatenate([np.linspace(-.1235, -.10, 60), np.linspace(-.10, MT - .0002, 900)])
    R = np.array([rim(z) for z in zs]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]
    at = lambda q: np.array([np.interp(q, s, R[:, k]) for k in range(3)])
    n = 9; step = s[-1] / n
    for side_ in (1, -1):
        for i in range(n):
            a, b, m = at(step * (i + .04)), at(step * (i + .96)), at(step * (i + .5))
            inw = np.array([-m[0], -.012, (MZ - .01 - m[2]) * (.55 if m[2] < MZ + .06 else 1.9)]); inw /= np.linalg.norm(inw)
            tip = m + inw * .034 + np.array([0, -.012, 0]); nrm = np.cross(b - a, tip - m); nrm /= np.linalg.norm(nrm)
            k = len(V)
            for q in (a, b, tip):
                for t in (-.0035, .0035): V.append((q + nrm * t) * [side_, 1, 1])
            F += [(k, k + 2, k + 4), (k + 1, k + 5, k + 3), (k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 1, k)]
    me = bpy.data.meshes.new('dientes'); me.from_pydata([tuple(q) for q in V], [], F); ob = bpy.data.objects.new('dientes', me); bpy.context.collection.objects.link(ob)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    rigid(ob, 'cabeza'); add(ob, toon('m_diente', (.93, .92, .88), edge=-.6), .0022)
    # manos, medias, chanclas
    def both(name, f, lo, hi, h, mat, bn, th=.0026):
        for s_, n_ in ((1, 'L'), (-1, 'R')):
            g = (lambda p: f(p * [s_, 1, 1])); l, u = (lo, hi) if s_ > 0 else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]))
            ob, v = mesh_from(f'{name}.{n_}', g, l, u, h); set_weights(ob, v, [f'{b}.{n_}' for b in bn], 6.); add(ob, mat, th)
    fb = ['antebrazo', 'mano', 'pul_a', 'pul_b'] + [f'd{i}{k}' for i in range(4) for k in 'ab']
    both('mano', sdf_hand, (.48, -.12, .79), (.73, .07, 1.05), .0026, toon('m_piel', C['piel']), fb, .0022)
    both('media', sdf_sock, (.05, -.23, .0), (.21, .08, .22), .0045, toon('m_media', C['media']), ['pierna', 'pie'])
    both('suela', sdf_sole, (.05, -.26, -.02), (.21, .11, .04), .0040, toon('m_chancla', C['chancla']), ['pie'])
    both('tira', sdf_strap, (.05, -.19, .0), (.21, -.05, .12), .0035, bpy.data.materials['m_chancla'], ['pie'])
    return rig


def set_face(expr, tex=None, mat='m_piel_cara', pre='cara', dibuja=None):
    path = os.path.join(tex or os.path.join(HERE, 'out'), f'{pre}_{expr}.png')
    if not os.path.exists(path): (dibuja or cara.face)(expr, path)
    bpy.data.materials[mat].node_tree.nodes['CARA'].image = bpy.data.images.load(path, check_existing=True)


# ---------- poses ----------
def pose(rig, dirs=None, rot=None, curl=(.25, .25), root=(0, 0, 0), root_rot=None):
    """dirs: hueso -> direccion (x,y,z) en el mundo. rot: hueso -> (eje, grados) en el mundo. curl: cierre de mano L, R (0-1)."""
    dirs, rot = dirs or {}, rot or {}; M = {}
    for b in rig.data.bones:                             # padres antes que hijos
        rest = b.matrix_local
        base = M[b.parent.name] @ b.parent.matrix_local.inverted() @ rest if b.parent else rest.copy()
        if not b.parent:
            Q = Matrix.Identity(4)
            if root_rot: Q = Matrix.Rotation(math.radians(root_rot[1]), 4, Vector(root_rot[0]))
            base = Matrix.Translation(Vector(root) + rest.translation) @ Q @ Matrix.Translation(-rest.translation) @ rest
        q = Quaternion()
        if b.name in dirs:
            q = base.to_3x3().col[1].normalized().rotation_difference(Vector(dirs[b.name]).normalized())
        if b.name in rot:
            for ax, dg in (rot[b.name] if isinstance(rot[b.name], list) else [rot[b.name]]): q = Quaternion(Vector(ax), math.radians(dg)) @ q
        if b.name[0] == 'd' and b.name[1].isdigit() or b.name.startswith('pul'):
            L = b.name.endswith('.L'); c = curl[0 if L else 1]; sg = 1 if L else -1
            H = M[f'mano.{"L" if L else "R"}'] @ rig.data.bones[f'mano.{"L" if L else "R"}'].matrix_local.inverted()
            sm = Vector((sg, 1, 1)); arm = Vector(ARM) * sm; palm = Vector(F_PALM) * sm; ac = Vector(F_ACROSS) * sm
            if b.name.startswith('pul'): 
                if 'a.' in b.name: ax, dg = H.to_3x3() @ arm.cross(palm), 38 * c
                else: ax, dg = H.to_3x3() @ (arm + ac * .6).cross(-ac + palm * .25), 88 * c
            else: ax = H.to_3x3() @ arm.cross(palm); dg = (84 if 'a.' in b.name else 128) * c
            q = Quaternion(ax.normalized(), math.radians(dg)) @ q
        m = Matrix.Translation(base.translation) @ q.to_matrix().to_4x4() @ Matrix.Translation(-base.translation) @ base
        M[b.name] = m; pb = rig.pose.bones[b.name]; pb.rotation_mode = 'QUATERNION'; pb.matrix_basis = base.inverted() @ m
        if not b.parent: pb.matrix_basis = rest.inverted() @ m
    bpy.context.view_layer.update()
