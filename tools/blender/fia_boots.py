"""Medias y botines del uniforme para tiempo real, como en la ilustración de cuerpo entero.

  - media negra con banda negra arriba, una franja azul y el logo Fi pegado a la pierna (con su punto celeste);
  - botín tecnológico: puntera redonda, empeine en U, cordones, laterales en relieve, correa, tobillera acolchada
    abierta por arriba con la placa Fi delante, y suela alta azul que sube en la punta.

Cada botín se construye sobre dos superficies lisas (el zapato S y la tobillera C); los paneles son trozos de esas
superficies con grosor y canto redondeado. La punta sigue al hueso de los dedos: al despegar el talón, la suela se dobla.
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import fia_build as F
import fia4 as A
import fia_look as L
import fia_beach as BE

Z_STOCK = 0.655                                  # borde de arriba de la media
Z_IN = 0.165                                     # por debajo, la pierna queda dentro del botín: no se dibuja
CX = 0.077                                       # centro del pie (el del hueso del tobillo)
GRAD = {'fia_bootgl': '#4a6f9c', 'fia_bootrim': '#6c97c6'}      # color del brillo pintado (el atlas lleva un degradado del color base a este)

# forma del zapato: anillos desde la suela hasta el tobillo
#       yF      zF     yB     zB     talón  arco   punta  n
RINGS = [(-.1500, .0310, .0990, .0310, .0430, .0455, .0560, 2.60),
         (-.1520, .0450, .1005, .0500, .0435, .0455, .0565, 2.60),
         (-.1475, .0610, .1000, .0710, .0420, .0445, .0555, 2.50),
         (-.1330, .0750, .0975, .0910, .0400, .0430, .0520, 2.35),
         (-.1070, .0860, .0945, .1080, .0385, .0420, .0460, 2.20),
         (-.0800, .0965, .0915, .1220, .0380, .0410, .0410, 2.10),
         (-.0560, .1110, .0895, .1360, .0380, .0400, .0380, 2.05),
         (-.0370, .1290, .0885, .1500, .0380, .0395, .0365, 2.00),
         (-.0230, .1490, .0885, .1620, .0385, .0395, .0360, 2.00),
         (-.0160, .1690, .0890, .1760, .0385, .0395, .0360, 2.00),
         (-.0140, .1860, .0895, .1880, .0385, .0395, .0360, 2.00)]
VS = (0.0, .08, .17, .27, .38, .49, .60, .71, .82, .92, 1.0)

def lut(x, tab):
    """Interpolación suave de una tabla (x, valor)."""
    if x <= tab[0][0]: return tab[0][1]
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if x <= b: t = (x - a) / (b - a); return p + (q - p) * t * t * (3 - 2 * t)
    return tab[-1][1]

def ring_at(v):
    v = min(1.0, max(0.0, v)); i = max(k for k in range(len(VS) - 1) if VS[k] <= v or k == 0); t = (v - VS[i]) / (VS[i + 1] - VS[i]); g = lambda k: RINGS[min(len(RINGS) - 1, max(0, k))]
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return [0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)]

def sup(x, n): return math.copysign(abs(x) ** (2.0 / n), x)

def shoe(th, v):
    """Superficie del zapato: th en grados (0 = punta, 90 = lado de fuera, 180 = talón), v de la suela (0) al tobillo (1)."""
    yF, zF, yB, zB, wh, wa, wb, n = ring_at(v); r = math.radians(th); a, b = sup(math.cos(r), n), sup(math.sin(r), n)
    w = lut(a, ((-1.0, wh), (-.55, wh), (-.12, wa), (.42, wb), (1.0, wb)))
    return Vector((w * b - 0.006 * max(0.0, a) ** 2 * (1 - v), (yF + yB) / 2 + (yF - yB) / 2 * a, (zF + zB) / 2 + (zF - zB) / 2 * a))

def cuff(th, z):
    """Superficie de la tobillera: th en grados, z en metros."""
    t = (z - 0.150) / 0.096; r = math.radians(th); n = 2.35; ax, yf, yb = 0.0405 + 0.0055 * t, -0.0170 - 0.0065 * t, 0.0910 + 0.0085 * t
    return Vector((ax * sup(math.sin(r), n), (yf + yb) / 2 + (yf - yb) / 2 * sup(math.cos(r), n), z))

def offset(S, th, v, h, dv):
    """Punto de la superficie S separado h hacia fuera."""
    p = S(th, v); q = p.copy()
    if h:
        a, b = S(th + 1.2, v) - S(th - 1.2, v), S(th, v + dv) - S(th, v - dv); n = a.cross(b)
        if n.length > 1e-12: q = p + n.normalized() * h
    return q

H = Vector((-0.28, -0.62, 0.74)).normalized()   # de dónde viene el brillo pintado (arriba, delante y a su derecha)

class Foot:
    """Reúne las piezas de un pie; todo se piensa para el izquierdo y el derecho sale en espejo (los logos, no)."""
    def __init__(s, sx, M): s.sx, s.M, s.parts = sx, M, []

    def w(s, p): return Vector(((CX + p.x) * s.sx, p.y, p.z))

    def add(s, name, bm, mat, edge=None, shine=1.0, hard=False):
        """Malla en coordenadas del pie -> pieza en el mundo. shine: cuánto brillo pintado lleva."""
        for v in bm.verts: v.co = s.w(v.co)
        if s.sx < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        o = F.mesh_obj(name, bm); F.setmat(o, s.M[mat])
        if edge: o.data.materials.append(s.M[edge])
        F.smooth(o, 0)
        if hard:
            for p in o.data.polygons: p.use_smooth = False
        if shine:
            at = o.data.attributes.new('GL', 'FLOAT', 'POINT'); me = o.data; me.update()
            for v in me.vertices: at.data[v.index].value = shine * max(0.0, v.normal.dot(H)) ** 5 * 0.85
        s.parts.append(o); return o

    def panel(s, name, S, fn, nu, nv, h, mat='bootgl', edge='bootrim', bev=(.07, .1), r=0.0, dv=0.004, base=0.0, shell=False, shine=1.0):
        """Trozo de la superficie S con grosor h. fn(s, t) -> (th, v) con s, t en 0..1; r: redondeo de las esquinas (parte del alto)."""
        span = lambda b, lo, hi, k: [0, b] + [lo + (hi - lo) * i / k for i in range(0 if lo > b else 1, k + (1 if hi < 1 - b else 0))] + [1 - b, 1]
        arc = lambda ps: sum((q - p).length for p, q in zip(ps, ps[1:])); asp = arc([S(*fn(.5, k / 8)) for k in range(9)]) / arc([S(*fn(k / 8, .5)) for k in range(9)]); r = min(r, 0.42 / asp)
        U, W = span(bev[0], bev[0], 1 - bev[0], nu), span(bev[1], max(r, bev[1]), 1 - max(r, bev[1]), nv); n, m = len(U), len(W)
        def at(i, j, d):
            a, b = U[i], W[j]; e = min(b, 1 - b)
            if e < r: a = 0.5 + (a - 0.5) * (1 - 2 * asp * r * (1 - math.sqrt(max(0.0, 1 - (1 - e / r) ** 2))))       # cerca de las puntas, el borde se encoge
            return bm.verts.new(offset(S, *fn(a, b), base + d, dv))
        bm = bmesh.new(); rim = lambda i, j: i in (0, n - 1) or j in (0, m - 1)
        top = [[at(i, j, h * (0.55 if rim(i, j) else 1.0)) for j in range(m)] for i in range(n)]
        loop = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
        low = {q: at(*q, 0.0 if shell else -0.0012) for q in loop}
        for i in range(n - 1):
            for j in range(m - 1):
                f = bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1])); f.material_index = 1 if edge and (i in (0, n - 2) or j in (0, m - 2)) else 0
        for (i, j), (k, l) in zip(loop, loop[1:] + loop[:1]): bm.faces.new((top[k][l], top[i][j], low[i, j], low[k, l]))
        if shell:                                            # cara de dentro (la tobillera se ve por los dos lados)
            for i in range(n):
                for j in range(m):
                    if not rim(i, j): low[i, j] = at(i, j, 0.0)
            for i in range(n - 1):
                for j in range(m - 1): bm.faces.new((low[i, j], low[i, j + 1], low[i + 1, j + 1], low[i + 1, j]))
        return s.add(name, bm, mat, edge, shine)

    def tube(s, name, pts, r, mat, seg=5, flat=0.6):
        """Cordón: tubo un poco plano a lo largo de puntos (posición, normal)."""
        bm = bmesh.new(); R = []; n = len(pts)
        for i, (p, nn) in enumerate(pts):
            t = (pts[min(n - 1, i + 1)][0] - pts[max(0, i - 1)][0]).normalized(); w = t.cross(nn).normalized()
            R.append([bm.verts.new(p + w * math.cos(2 * math.pi * k / seg) * r + nn * math.sin(2 * math.pi * k / seg) * r * flat) for k in range(seg)])
        for a, b in zip(R, R[1:]):
            for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        return s.add(name, bm, mat, None, 0.0)

def grid(rows, closed=True):
    """Malla de anillos (lista de listas de puntos)."""
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rows]; n = len(rows[0])
    for a, b in zip(V, V[1:]):
        for k in range(n if closed else n - 1): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    return bm, V

ANG = [0, 6, 12, 18, 24, 30, 37, 45, 54, 64, 75, 87, 100, 113, 126, 138, 149, 158, 165, 172, 180]
ANG = ANG + [360 - a for a in ANG[-2:0:-1]]                  # más puntos en la punta y el talón

def side(th): th = (th + 180) % 360 - 180; return abs(th)

def top_line(th):
    """Alto de la suela azul: sube en la punta y un poco en el talón."""
    a = side(th); return 0.0290 + 0.0130 * (1 - A._sstep(19, 30, a)) + 0.0070 * A._sstep(148, 158, a)

def sole(f):
    """Suela: banda azul con la punta subida y piso negro con dibujo."""
    def out(th, d):
        p = shoe(th, 0.0); a = shoe(th + 1, 0.0) - shoe(th - 1, 0.0); n = Vector((a.y, -a.x, 0)); n = n.normalized() if n.length > 1e-9 else Vector((0, -1, 0))
        return Vector((p.x, p.y, 0)) + n * d
    row = lambda d, z: [out(t, d) + Vector((0, 0, z(t) if callable(z) else z)) for t in ANG]
    bm, _ = grid([row(.0062, .0120), row(.0062, lambda t: top_line(t) - .0040), row(.0050, lambda t: top_line(t) - .0008), row(.0030, top_line), row(-.0010, top_line)]); f.add('fia_sole', bm, 'sole', shine=0)
    bm, V = grid([row(.0050, .0022), row(.0074, .0040), row(.0074, .0112), row(.0062, .0122)]); bm.faces.new(V[0][::-1]); f.add('fia_outsole', bm, 'dark', shine=0)
    for y in (-.128, -.104, -.080, -.056, .030, .053, .076):  # tacos del piso (se ven al levantar el pie)
        a = min(range(0, 180), key=lambda t: abs(shoe(t, 0.0).y - y)); hw = shoe(a, 0.0).x - 0.004; bw = shoe(360 - a, 0.0).x + 0.004
        bm = bmesh.new(); v = [bm.verts.new((x, y + e, z)) for z in (.0024, 0.0) for x, e in ((bw, -.0062), (hw, -.0062), (hw, .0062), (bw, .0062))]
        for q in ((4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([v[i] for i in q])
        f.add('fia_tread', bm, 'dark', shine=0, hard=True)

EDGE = ((.03, 75.), (.10, 66.), (.20, 53.), (.27, 47.), (.38, 30.), (.46, 17.5), (.50, 13.), (.66, 12.), (.84, 15.))     # borde de delante de los laterales
def cap_v(th): return .02 + .27 * (1 - min(1.0, abs(th) / 70.0) ** 2.2)                                                   # borde de arriba de la puntera

def upper(f):
    """Zapato: forro, puntera, empeine, cordones, laterales, correa y detalles azules."""
    bm, _ = grid([[shoe(t, v) for t in ANG] for v in (0, .08, .17, .27, .38, .49, .60, .71, .82, .92, 1.0)]); f.add('fia_boot', bm, 'boot', shine=0)
    lerp = lambda a, b, t: a + (b - a) * t
    f.panel('fia_toecap', shoe, lambda s, t: ((s - .5) * 132, lerp(.0, cap_v((s - .5) * 132), t)), 12, 5, .0036, bev=(.03, .12))
    def vamp(s, t): e = lerp(41, 11.5, t); th = (s - .5) * 2 * e; return th, lerp(cap_v(th) + .035, .455, t)
    f.panel('fia_vamp', shoe, vamp, 6, 4, .0026, bev=(.09, .12), r=.12)
    for sg in (1, -1):
        def quarter(s, t, sg=sg): v = lerp(.03, .84, t); return sg * lerp(lut(v, EDGE), 157, s), v
        f.panel('fia_quarter', shoe, quarter if sg > 0 else (lambda s, t: quarter(1 - s, t)), 9, 7, .0030, bev=(.035, .05))
        dash = lambda s, t, sg=sg: (sg * (52 - 13 * t + (s - .5) * 7), lerp(.075, .185, t))         # rayita de luz de la puntera
        f.panel('fia_capdash', shoe, dash if sg > 0 else (lambda s, t: dash(1 - s, t)), 1, 3, .0010, mat='trim', edge=None, base=.0036, bev=(.2, .1), shine=0)
    f.panel('fia_heel', shoe, lambda s, t: (180 + (s - .5) * lerp(62, 44, t), lerp(.03, .60, t)), 5, 5, .0044, bev=(.08, .08), r=.12)
    f.panel('fia_heelglow', shoe, lambda s, t: (180 + (s - .5) * 15, lerp(.12, .50, t)), 2, 4, .0010, mat='sole', edge=None, base=.0044, bev=(.15, .08), r=.15, shine=0)
    f.panel('fia_strap', shoe, lambda s, t: ((s - .5) * 212, lerp(.675, .80, t) + .03 * (abs(s - .5) * 2) ** 2), 16, 2, .0068, bev=(.015, .2))
    f.panel('fia_tongue', shoe, lambda s, t: ((s - .5) * lerp(40, 58, t), lerp(.78, .985, t)), 4, 3, .0050, bev=(.08, .08), r=.12)      # lengüeta: une la correa con la placa
    # cordones cruzados sobre la lengüeta
    pt = lambda th, v, h=.0030: (offset(shoe, th, v, h, .01), (offset(shoe, th, v, .001, .01) - shoe(th, v)).normalized())
    ks = (.475, .520, .565, .610, .655)
    for a, b in zip(ks, ks[1:]):
        for sg in (1, -1):
            f.tube('fia_lace', [pt(lerp(-sg * 15, sg * 15, t), lerp(a, b, t), .0036 + (.0012 if sg > 0 else 0) * math.sin(math.pi * t)) for t in (0, .2, .4, .6, .8, 1)], .0017, 'lace')

def ankle(f):
    """Tobillera acolchada, abierta por arriba: dos paneles a los lados, tira detrás y placa Fi delante."""
    M = f.M; lerp = lambda a, b, t: a + (b - a) * t; rng = [k * 12 for k in range(30)]
    bm, _ = grid([[cuff(t, z) for t in rng] for z in (.2330, .2100, .1840)]); f.add('fia_lining', bm, 'dark', shine=0)
    bm, _ = grid([[cuff(t, .1840) for t in rng], [Vector((cuff(t, .1780).x * .5, .039 + (cuff(t, .1780).y - .039) * .5, .1780)) for t in rng]]); f.add('fia_insole', bm, 'dark', shine=0)
    for sg in (1, -1):
        def pan(s, t, sg=sg): th = lerp(43, 169, s); return sg * th, lerp(.1500 + .004 * math.sin(math.radians(th)), .2410 + .0045 * A._sstep(50, 120, th), t)
        f.panel('fia_cuff', cuff, pan if sg > 0 else (lambda s, t: pan(1 - s, t)), 9, 4, .0072, bev=(.035, .075), r=.16, shell=True)
        if sg > 0:                                         # marca azul por fuera
            for th0, th1, z in ((78, 104, .2070), (78, 92, .1935)):
                f.panel('fia_cuffmark', cuff, lambda s, t: (lerp(th0, th1, s), z + (t - .5) * .0062), 3, 1, .0009, mat='trim', edge=None, base=.0072, bev=(.1, .25), r=.4, shine=0)
    f.panel('fia_pull', cuff, lambda s, t: (180 + (s - .5) * 17, lerp(.1560, .2520, t)), 2, 4, .0050, bev=(.12, .06), r=.2, shell=True)
    pl = f.panel('fia_bootplate', cuff, lambda s, t: ((s - .5) * 72, lerp(.1620, .2360, t)), 7, 4, .0098, bev=(.05, .06), r=.17, shell=True)
    # logo sobre la placa (sin espejo)
    bpy.context.view_layer.update(); tree = BVHTree.FromPolygons([v.co.copy() for v in pl.data.vertices], [tuple(p.vertices) for p in pl.data.polygons])
    c = f.w(Vector((0, -0.045, .1985))); n = Vector((0, -1, .06)).normalized(); m4 = Matrix.Translation(c) @ A.frame_m(n, Vector((0, 0, 1)))
    f.parts += BE.decal(L.fi_logo('fia_bootfi', m4, .0440, M), tree, n, .0011, .0060)

def weights(p):
    """Punta -> dedos; zapato -> pie; tobillera -> pierna."""
    S_ = 'L' if p.x > 0 else 'R'; g = A._sstep(.118, .158, p.z); t = A._sstep(-.060, -.096, p.y) * (1 - g)
    return {f'J_Bip_{S_}_LowerLeg': g, f'J_Bip_{S_}_ToeBase': t, f'J_Bip_{S_}_Foot': 1 - g - t}

def boots(body, M):
    M['bootgl'] = A.toon('fia_bootgl', None, col='#10141f', shade=(0.5, 0.55, 0.78), rim=(0.3, 0.6, 1.0), rim_s=0.5)
    M['bootrim'] = A.toon('fia_bootrim', None, col='#1d2538', shade=(0.5, 0.55, 0.78), rim=(0.3, 0.6, 1.0), rim_s=0.5)
    M['sole'] = F.glow('fia_bsole', '#0a7cf2', 1.5); P = []       # azul lleno, como en la ilustración (sin quemarse a celeste)
    for sx in (1, -1):
        f = Foot(sx, M); sole(f); upper(f); ankle(f)
        P += [BE.put_weights(o, (lambda p, S_='L' if sx > 0 else 'R': {f'J_Bip_{S_}_LowerLeg': 1.0}) if o.name.startswith(('fia_cuff', 'fia_bootplate', 'fia_bootfi', 'fia_pull', 'fia_lining', 'fia_insole')) else weights) for o in f.parts]
    return P

def stockings(body, M, ztop=Z_STOCK):
    """Medias: banda negra arriba, franja azul y, en su pierna derecha, el logo Fi pegado a la tela."""
    if 'hpdot' not in M: L.glows(M)
    P = []; st = A.region_copy(body, 'fia_stock', lambda p: Z_IN < p.z < ztop + 0.04, lambda co: 0.0022, M['stock'], grow=True, weld=True); A.cut_above(st, ztop)
    me = st.data; me.materials.append(M['trim']); bm = bmesh.new(); bm.from_mesh(me); zb = (ztop - 0.0175, ztop - 0.0340)
    for zc in (*zb, ztop - 0.0185, ztop - 0.0350):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, 1))
    for f in bm.faces:
        if zb[1] < f.calc_center_median().z < zb[0]: f.material_index = 1
    bm.normal_update()
    for v in bm.verts:                       # las dos bandas abultan un poco
        if v.co.z > zb[1] - 0.0004: v.co += v.normal * 0.0012
    bm.to_mesh(me); bm.free(); me.update(); F.smooth(st, 1); P.append(st)
    for v in body.data.vertices:             # la piel de debajo se mete un poco: nunca asoma por la tela
        if 0.04 < v.co.z < ztop - 0.004: v.co -= v.normal * 0.003
    body.data.update(); bpy.context.view_layer.update()
    tree = BE.surface([st]); z = ztop - 0.0660; cx, cy = A.leg_center(body, -1, z); a = math.radians(-24); n = Vector((math.sin(a), -math.cos(a), 0)); c = Vector((cx, cy, z)) + n * 0.10
    P += [A.bind(o, st, k=3) for o in BE.decal(L.fi_logo('fia_stockfi', Matrix.Translation(c) @ A.frame_m(n, Vector((0, 0, 1))), 0.0500, M), tree, n, 0.0012)]
    return P

def hide(body):
    """Quita la piel que tapan el botín y la media (menos triángulos, y nada puede asomar)."""
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < Z_STOCK - 0.05 for v in f.verts)], context='FACES')
    bm.to_mesh(body.data); bm.free(); body.data.update()
