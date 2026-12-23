"""Pelo de Fia para tiempo real: un bob corto en capas hecho con mechones grandes que nacen del remolino.

Cada mechón es una hoja cerrada (abombada por fuera, plana por dentro) que sigue la cabeza desde la coronilla y
termina en punta. Se reparten en capas, como en la ilustración:
  - flequillo: dos mechones largos entre los ojos y un barrido grande hacia su derecha (deja ver la frente);
  - laterales: enmarcan la cara y se curvan hacia la mandíbula;
  - capa de fuera: más corta y con las puntas hacia fuera; capa media; y nuca, más larga y pegada al cuello;
  - puntas sueltas: mechones finos que se abren de los grandes (el corte se ve desfilado, no como una campana).
La textura se pinta aquí: degradado, hebras, bordes oscuros y el brillo roto en picos, no una franja de plástico.
Cada mechón se mueve entero con una o dos cadenas de física propias (hueso fijo a la cabeza + dos que se mueven).
"""
import math, random
import numpy as np
import bpy, bmesh
from mathutils import Vector
import fia_build as F
import fia4 as A

C = Vector((0.0, 0.012, 1.497))         # centro del volumen (a la altura de la frente)
TOP = 0.128                             # de ahí a la coronilla
WHORL = Vector((0.008, -0.03))          # remolino: algo hacia delante y hacia su izquierda
REQ = ((0, .100), (30, .104), (60, .112), (90, .119), (120, .134), (150, .146), (180, .150))     # radio del pelo según el ángulo (0 = delante, + = su izquierda)
S_HI = 0.112                            # distancia del remolino al brillo (m): forma un anillo roto alrededor de la cabeza
HI = (0.70, 0.56, 0.46, 0.38)           # dónde cae ese brillo en cada tipo de mechón (según su largo)
NV, NCOL = 3, 16                        # variantes por tipo y columnas de la textura (12 con brillo, 3 sin él, 1 interior)

_rq = np.interp(np.arange(0, 181), [a for a, _ in REQ], [r for _, r in REQ])
_rq = np.convolve(np.pad(_rq, 12, mode='reflect'), np.hanning(25) / np.hanning(25).sum(), mode='same')[12:-12]
def req(th): return float(np.interp(abs(math.degrees(A_wrap(th))), np.arange(0, 181), _rq))
def A_wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi
def sst(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def dirv(th): return Vector((math.sin(th), -math.cos(th), 0.0))

def bell(th, h):
    """Cuánto se abre el pelo por debajo de la frente (h = metros hacia abajo): los lados y la nuca toman volumen; delante, se pega a la cara."""
    a = abs(math.degrees(A_wrap(th))); side = sst(52, 88, a)
    # y al final vuelve hacia dentro: el bob se cierra sobre el cuello (más por los lados que por la nuca)
    return side * (0.024 * sst(0.0, 0.080, h) - (0.034 - 0.012 * sst(110, 165, a)) * sst(0.085, 0.180, h)) - (1 - side) * 0.012 * sst(0.01, 0.075, h)

def surf(th, k):
    """Punto y normal de la superficie del pelo. k <= 1: del remolino (0) a la altura de la frente (1); k > 1: k-1 = metros por debajo."""
    d = dirv(th); r = req(th)
    if k <= 1:
        f = k * math.pi / 2; s, c = math.sin(f), math.cos(f)
        p = C + d * (r * s ** 0.94) + Vector((0, 0, TOP * c)); w = (1 - s) ** 1.6; p.x += WHORL.x * w; p.y += WHORL.y * w
        n = (d * (s / r) + Vector((0, 0, c / TOP))).normalized()
    else:
        h = k - 1; p = C + d * (r + bell(th, h)) + Vector((0, 0, -h)); n = (d + Vector((0, 0, -0.12 * sst(0, .06, h)))).normalized()
    return p, n

def curve(keys, q):
    """Interpolación suave (Catmull-Rom) de [(q, valor)]."""
    if q <= keys[0][0]: return keys[0][1]
    if q >= keys[-1][0]: return keys[-1][1]
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= q); a, b = keys[i], keys[i + 1]; t = (q - a[0]) / (b[0] - a[0])
    m = lambda j: 0.0 if j <= 0 or j >= len(keys) - 1 else (keys[j + 1][1] - keys[j - 1][1]) / (keys[j + 1][0] - keys[j - 1][0])
    h = b[0] - a[0]; m0, m1 = m(i) * h, m(i + 1) * h
    if i == 0: m0 = (b[1] - a[1])
    if i == len(keys) - 2: m1 = (b[1] - a[1])
    return (2 * t ** 3 - 3 * t * t + 1) * a[1] + (t ** 3 - 2 * t * t + t) * m0 + (-2 * t ** 3 + 3 * t * t) * b[1] + (t ** 3 - t * t) * m1

LOCKS = []         # {'o': objeto, 'th': ángulo de la punta (grados), 'kind'}: para la física

def strand_mesh(name, pts, S, N, W, uvc, bulge, curv, uv_t, no=7, ni=3):
    """Mechón cerrado: no puntos por fuera y ni por dentro en cada corte; la punta es un solo vértice."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); n = len(pts); rings = []; c0, c1 = uvc
    uin = (NCOL - 0.5) / NCOL
    for i in range(n - 1):
        w = W[i]; row = []; f = min(1.0, 0.35 + 1.1 * i / (n * 0.4))
        for j in range(no):
            u = -1 + 2 * j / (no - 1); h = bulge * f * w * (1 - abs(u) ** 2.3) - curv[i] * w * w * u * u
            row.append((bm.verts.new(pts[i] + S[i] * (u * w / 2) + N[i] * h), (c0 + (c1 - c0) * (0.05 + 0.9 * (u + 1) / 2), 1 - uv_t[i])))
        for j in range(ni):
            u = 1 - 2 * (j + 1) / (ni + 1); h = -0.1 * f * w * (1 - u * u) - curv[i] * w * w * u * u
            row.append((bm.verts.new(pts[i] + S[i] * (u * w / 2) + N[i] * h), (uin, 1 - uv_t[i])))
        rings.append(row)
    tip = bm.verts.new(pts[-1]); m = no + ni
    def face(q):
        fc = bm.faces.new([v for v, _ in q])
        for lp, (_, uv) in zip(fc.loops, q): lp[uvl].uv = uv
    for i in range(n - 2):
        for j in range(m):
            k = (j + 1) % m; a, b, c, d = rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k]
            if j == no - 1 or j >= no:      # cara interior: toda del color oscuro
                fx = lambda v, r: (v[0], (uin, 1 - uv_t[r])); a, b, c, d = fx(a, i), fx(b, i + 1), fx(c, i + 1), fx(d, i)
            face((a, b, c, d))
    for j in range(m):
        k = (j + 1) % m; a, d = rings[-1][j], rings[-1][k]; mid = ((a[1][0] + d[1][0]) / 2 if j < no - 1 else uin, 0.004)
        if j >= no - 1: a, d = (a[0], (uin, a[1][1])), (d[0], (uin, d[1][1]))
        face((a, (tip, mid), d))
    # (la raíz queda abierta: siempre está escondida bajo otros mechones)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ctr = sum((v.co for v in bm.verts), Vector()) / len(bm.verts); out = sum((N[i] for i in range(n)), Vector())
    if sum((f.normal.dot(out) for f in bm.faces if (f.calc_center_median() - ctr).dot(out) > 0), 0.0) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def lock(th, z_tip, W, lift=0.0, flick=0.0, k0=0.1, k1=None, fall=0.5, pw=0.8, bulge=0.17, roll=0.0, root=0.2, var=0, kind='back', n=22, plain=False, wav=0.0, dz=0.0):
    """th: ángulo (grados) o [(q, ángulo)] a lo largo; z_tip: altura de la punta; W: ancho; lift: separación de la cabeza;
    flick: hacia fuera (+) o hacia dentro (-) al final; k0: dónde nace (0 = remolino, 1 = frente, >1 = más abajo); roll: giro (grados)."""
    keys = [(0, th), (1, th)] if isinstance(th, (int, float)) else th
    k_end = 1 + (C.z - z_tip); raw = []; M_ = 60
    # primero el camino a paso fijo; luego se reparte por longitud
    upper = max(0.0, 1 - k0) * 0.17; lower = max(0.0, k_end - max(1.0, k0)); tot = upper + lower
    for i in range(M_ + 1):
        q = i / M_; s = q * tot; k = k0 + s / 0.17 if s < upper else max(1.0, k0) + (s - upper)
        a = math.radians(curve(keys, q)); p, nn = surf(a, k)
        off = lift * sst(0.12, 0.62, q) + flick * max(0.0, (q - 0.66) / 0.34) ** 1.7 + wav * math.sin(q * 7.0) * q
        raw.append(p + nn * off + Vector((0, 0, dz * sst(0, .3, q))))
    pts = A.resample(raw, n); L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    def out(i, p):
        v = Vector((p.x - C.x, p.y - C.y, 0)); r = v.length or 1e-6; h = (p.z - C.z)
        return Vector((v.x / r, v.y / r, max(-0.15, h / TOP * 1.1)))
    S, N = A.frames(pts, lambda i, p: Vector((-(p.y - C.y), p.x - C.x, 0)), out)
    if roll:
        ang = math.radians(roll)
        for i in range(n):
            f = sst(0.05, 0.5, i / (n - 1)); c, s = math.cos(ang * f), math.sin(ang * f); S[i], N[i] = S[i] * c + N[i] * s, N[i] * c - S[i] * s
    ws = []
    for i in range(n):
        t = i / (n - 1); ar = t * L
        r = root + (1 - root) * math.sin(min(1.0, ar / 0.125) * math.pi / 2) if k0 < 0.6 else root + (1 - root) * math.sin(min(1.0, t / 0.35) * math.pi / 2)
        ws.append(W * r * (1.0 if t < fall else max(0.0, (1 - t) / (1 - fall)) ** pw))
    curv = [1 / (8 * max(0.09, math.hypot(p.x - C.x, p.y - C.y))) * 4 for p in pts]
    if plain or k0 > 0.6: col = len(HI) * NV + var % 3
    else:
        th_ = S_HI / L; col = min(range(len(HI)), key=lambda c_: abs(HI[c_] - th_)) * NV + var % NV
    # el brillo cae siempre a la misma distancia del remolino
    ts = [i / (n - 1) for i in range(n)]
    if col < len(HI) * NV:
        h0, h1 = S_HI / L, HI[col // NV]; ts = [t * h1 / h0 if t < h0 else h1 + (t - h0) * (1 - h1) / (1 - h0) for t in ts] if h0 < 0.95 else ts
    o = strand_mesh('lockh_' + kind, pts, S, N, ws, (col / NCOL, (col + 1) / NCOL), bulge, curv, ts)
    LOCKS.append({'o': o, 'th': curve(keys, 0.92), 'kind': kind}); return o

def shell(M_=48):
    """Relleno oscuro bajo los mechones (de sien a sien por detrás): no se ve la piel ni el aire entre ellos."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); rows = []; uin = (NCOL - 0.5) / NCOL
    KS = [0.02, 0.2, 0.4, 0.6, 0.8, 1.0, 1.03, 1.06, 1.09, 1.12]
    for k in KS:
        row = []
        for i in range(M_ + 1):
            a = math.radians(66 + (360 - 132) * i / M_); a = A_wrap(a); p, n = surf(a, k); row.append(bm.verts.new(p - n * (0.011 + 0.012 * sst(1.05, 1.12, k))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(M_):
            f = bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
            for lp in f.loops: lp[uvl].uv = (uin, 0.5)
    # por delante llega solo hasta el nacimiento del pelo (más bajo hacia las sienes) y se mete hacia la frente
    rows = []
    for f, o in ((.02, .008), (.25, .008), (.5, .008), (.72, .009), (.88, .010), (.95, .013), (.985, .019), (1, .030)):
        row = []
        for i in range(29):
            a = -68 + 136 * i / 28; p, n = surf(math.radians(a), f * (.75 + .20 * sst(4, 52, abs(a + 12)))); row.append(bm.verts.new(p - n * o))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(28):
            f = bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
            for lp in f.loops: lp[uvl].uv = (uin, 0.5)
    me = bpy.data.meshes.new('lockh_shell'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('lockh_shell', me); bpy.context.scene.collection.objects.link(o); LOCKS.append({'o': o, 'th': None, 'kind': 'shell'}); return o

def crown(M_=70, rep=14):
    """Coronilla: un casquete pequeño con hebras que salen del remolino; tapa el arranque de los mechones (desde arriba se veía un hueco)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); rows = []; tv = []
    for k, off, bk in ((.0, .0042, .0044), (.02, .0043, .0048), (.05, .0041, .0052), (.08, .0034, .0054), (.11, .0022, .0050), (.14, .0006, .0036), (.17, -.0014, .0006), (.20, -.0042, -.0045)):
        row = []            # bk: por detrás llega más lejos y va más alta (ahí se juntan más mechones)
        for i in range(M_):
            a = 2 * math.pi * i / M_; q = sst(70, 130, abs(math.degrees(A_wrap(a)))); p, n = surf(A_wrap(a), max(k * (1 + .5 * q), 1e-3))
            row.append(bm.verts.new(p + n * (off + (bk - off) * q + .0007 * min(1, k / .06) * math.cos(rep * a))))
        rows.append(row); tv.append(1 - .45 * k)
    for r, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(M_):
            j = (i + 1) % M_; f = bm.faces.new((a[i], b[i], b[j], a[j])); per = M_ // rep
            for lp, (ii, rr) in zip(f.loops, ((i, r), (i, r + 1), (i + 1, r + 1), (i + 1, r))):
                c = len(HI) * NV + (i // per) % 3; q = (ii - (i // per) * per) / per; lp[uvl].uv = ((c + .04 + .92 * q) / NCOL, tv[rr])
    c = bm.verts.new(sum((v.co for v in rows[0]), Vector()) / M_)
    for i in range(M_):
        f = bm.faces.new((c, rows[0][i], rows[0][(i + 1) % M_]))
        for lp in f.loops: lp[uvl].uv = ((len(HI) * NV + .5) / NCOL, .999)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new('lockh_crown'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('lockh_crown', me); bpy.context.scene.collection.objects.link(o); LOCKS.append({'o': o, 'th': None, 'kind': 'shell'}); return o

def build(M=None):
    """Todos los mechones. Ángulos en grados: negativo = su derecha (izquierda de la pantalla)."""
    LOCKS.clear(); rnd = random.Random(11); R = rnd.uniform
    shell(); crown()
    # ---- capa media y de fuera, por detrás de las almohadillas de los audífonos
    for i, a in enumerate([-109, -130, -152, -173, 166, 145, 124, 105]):
        lock([(0, a * 0.95 if abs(a) < 170 else a), (0.5, a), (1, a + R(-6, 6))], 1.346 + R(-.008, .010), 0.092, lift=0.002, flick=R(-.010, .002), k0=0.07, fall=0.70, pw=0.66, roll=R(3, 8), var=i, n=24)
    for i, a in enumerate([-118, -141, -163, 177, 155, 133, 113]):
        lock([(0, a), (0.55, a + R(-3, 3)), (1, a + R(-10, 10))], 1.378 + R(-.014, .014), 0.082, lift=0.010 + R(0, .003), flick=R(-.004, .008), k0=0.05, fall=0.68, pw=0.68, roll=R(4, 9), var=i + 1, n=24)
    # ---- nuca: más larga y pegada al cuello
    for i, a in enumerate([-98, -114, -130, -146, -162, -177, 168, 152, 136, 120, 104]):
        lock([(0, a), (1, a + R(-5, 5))], 1.330 + R(-.006, .012), 0.062, lift=-0.018, flick=R(-.006, .002), k0=0.9, fall=0.60, pw=0.7, roll=R(-6, 6), var=i, kind='back', n=14, plain=True)
    # ---- relleno por dentro: detrás del cuello se ve pelo, no aire
    for i, a in enumerate([-90, -106, -122, -138, -154, -170, 174, 158, 142, 126, 110, 94]):
        lock([(0, a), (1, a + R(-3, 3))], 1.340 + R(-.006, .008), 0.070, lift=-0.026, flick=0.0, k0=0.95, fall=0.74, pw=0.55, var=i, n=9, plain=True)
    # ---- puntas sueltas que se abren de los mechones grandes
    for i, a in enumerate([-106, -122, -140, -158, -176, 165, 146, 128, 108]):
        up = i % 3 == 0
        lock([(0, a), (0.45, a), (1, a + rnd.choice((-1, 1)) * R(5, 10))], (1.402 if up else 1.358) + R(-.012, .012), 0.034 + R(0, .012), lift=0.008 + (0.006 if up else 0), flick=R(.002, .010) if up else R(-.008, .002), k0=0.86, fall=0.5, pw=0.8, bulge=0.2, roll=R(-8, 10), var=i, n=14, plain=True)
    # ---- laterales: enmarcan la cara por delante de las orejas; encima de los audífonos, mechones cortos que se abren
    for sx, zt in ((-1, 1.350), (1, 1.346)):
        a = lambda *k: [(q, v * sx) for q, v in k]
        lock(a((0, 46), (0.35, 58), (0.7, 64), (1, 57)), zt, 0.064, lift=0.004, flick=-0.008, k0=0.07, fall=0.66, pw=0.70, roll=-8 * sx, var=1, kind='side', n=24)
        lock(a((0, 56), (0.4, 68), (0.75, 72), (1, 77)), zt + 0.014, 0.062, lift=0.007, flick=-0.004, k0=0.07, fall=0.66, pw=0.70, roll=-6 * sx, var=2, kind='side', n=24)
        lock(a((0, 70), (0.5, 80), (1, 84)), 1.424, 0.064, lift=0.026, flick=0.004, k0=0.07, fall=0.64, pw=0.68, roll=-5 * sx, var=0, kind='side', n=22)
        lock(a((0, 88), (0.5, 95), (1, 101)), 1.410, 0.070, lift=0.026, flick=0.006, k0=0.07, fall=0.64, pw=0.68, roll=5 * sx, var=2, kind='side', n=22)
        lock(a((0, 70), (1, 63)), zt + 0.03, 0.022, lift=0.008, flick=0.004, k0=0.95, fall=0.3, var=0, kind='side', n=14, plain=True)
        lock(a((0, 88), (0.4, 88), (1, 97)), 1.436, 0.026, lift=0.032, flick=0.012, k0=0.82, fall=0.3, var=1, kind='side', n=14, plain=True)
        lock(a((0, 78), (0.4, 78), (1, 73)), 1.430, 0.024, lift=0.030, flick=0.008, k0=0.82, fall=0.3, var=2, kind='side', n=14, plain=True)
    # su derecha: barrido grande desde el remolino hasta la mejilla
    lock([(0, -20), (0.3, -40), (0.55, -55), (0.8, -58), (1, -46)], 1.394, 0.050, lift=0.006, flick=-0.006, k0=0.05, fall=0.45, roll=12, var=0, kind='bangL', n=26)
    lock([(0, -8), (0.3, -27), (0.58, -45), (0.82, -55), (1, -57)], 1.442, 0.046, lift=0.010, flick=0.004, k0=0.05, fall=0.42, roll=14, var=2, kind='bangL', n=26)
    lock([(0, -30), (0.5, -52), (1, -50)], 1.418, 0.020, lift=0.012, flick=0.002, k0=0.7, fall=0.3, roll=8, var=1, kind='bangL', n=14, plain=True)
    # su izquierda: el mechón del pasador y el que baja por la mandíbula
    lock([(0, 34), (0.3, 46), (0.6, 57), (0.82, 58), (1, 44)], 1.396, 0.046, lift=0.004, flick=-0.006, k0=0.05, fall=0.45, roll=-8, var=2, kind='bangR', n=26)
    lock([(0, 22), (0.35, 34), (0.65, 47), (1, 63)], 1.446, 0.050, lift=0.011, flick=0.006, k0=0.05, fall=0.42, roll=-9, var=0, kind='bangR', n=26)
    lock([(0, 14), (0.35, 24), (0.65, 35), (1, 48)], 1.450, 0.046, lift=0.013, flick=0.0, k0=0.05, fall=0.42, roll=-7, var=1, kind='bangR', n=26)
    lock([(0, 40), (0.5, 50), (1, 60)], 1.462, 0.020, lift=0.014, flick=0.006, k0=0.7, fall=0.3, roll=-6, var=2, kind='bangR', n=14, plain=True)
    # flequillo entre los ojos
    lock([(0, -12), (0.35, -11), (0.65, -8), (1, 9)], 1.446, 0.038, lift=0.010, flick=-0.004, k0=0.05, fall=0.42, roll=6, var=1, kind='bangC', n=26)
    lock([(0, 6), (0.35, 9), (0.65, 14), (1, 29)], 1.454, 0.042, lift=0.007, flick=-0.004, k0=0.05, fall=0.42, roll=-5, var=0, kind='bangC', n=26)
    lock([(0, 4), (0.5, 6), (1, 19)], 1.462, 0.022, lift=0.011, flick=-0.002, k0=0.72, fall=0.3, var=0, kind='bangC', n=14, plain=True)
    lock([(0, 20), (0.5, 26), (1, 41)], 1.464, 0.022, lift=0.011, flick=0.0, k0=0.72, fall=0.3, var=2, kind='bangC', n=14, plain=True)
    # ---- hebras sueltas: arcos finos sobre la coronilla y puntas que se escapan a los lados
    for a0, a1, z, l in ((16, 60, 1.530, .017), (30, 88, 1.512, .020), (-20, -78, 1.520, .015)):
        lock([(0, a0), (0.4, a0 + (a1 - a0) * 0.55), (1, a1)], z, 0.0075, lift=l, flick=-l * 0.9, k0=0.04, fall=0.55, bulge=0.3, var=1, kind='back', n=20, plain=True)
    for a, z, f in ((-84, 1.372, .020), (-100, 1.392, .024), (86, 1.380, .020), (104, 1.396, .022)):
        lock([(0, a), (1, a * 0.93)], z, 0.012, lift=0.012, flick=f, k0=0.9, fall=0.35, bulge=0.25, var=2, kind='side', n=14, plain=True)
    # ---- hebras finas del remolino
    for a, z, w, l in ((-62, 1.505, 0.005, 0.0125), (58, 1.510, 0.005, 0.0125), (-104, 1.480, 0.005, 0.014)):
        lock([(0, a * 0.3), (0.5, a * 0.8), (1, a)], z, w, lift=l, flick=0.004, k0=0.02, fall=0.55, bulge=0.3, var=1, kind='bangL' if a < 0 else 'bangR', n=20, plain=True)
    return [e['o'] for e in LOCKS]

# ------------------------------------------------------------------ textura
def hexl(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)

def paint(w=2048, h=1024, seed=5):
    """Textura de los mechones (sRGB): cada columna es un mechón, de la raíz (arriba) a la punta (abajo)."""
    rng = np.random.default_rng(seed); cw = w // NCOL; img = np.zeros((h, w, 4), np.float32); img[..., 3] = 1
    t = (np.arange(h) + 0.5) / h; stops = ((0, '#0b5cc0'), (.1, '#0f72da'), (.32, '#158bf2'), (.68, '#209af9'), (.88, '#3caefd'), (1, '#68c8ff'))
    ramp = np.stack([np.interp(t, [p for p, _ in stops], [hexl(c)[k] for _, c in stops]) for k in range(3)], -1)[:, None, :]
    dark, light, edge = hexl('#0b52b4'), hexl('#9adbff'), hexl('#5ab8ff')
    u = ((np.arange(cw) + 0.5) / cw)[None, :]; T = t[:, None]
    def noise1(n, amp):          # ruido liso en u
        p = rng.uniform(-1, 1, n + 3); x = np.linspace(0, n, cw); i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f); return (p[i] * (1 - f) + p[i + 1] * f) * amp
    for c in range(NCOL):
        if c == NCOL - 1:        # cara interior y relleno
            col = np.broadcast_to(hexl('#0d4a9e') * 0.86, (h, cw, 3)).copy(); img[:, c * cw:(c + 1) * cw, :3] = col; continue
        col = np.broadcast_to(ramp, (h, cw, 3)).copy()
        # hebras: vetas largas y suaves, un poco más claras u oscuras
        st = sum(noise1(n, a) for n, a in ((7, .05), (18, .035), (40, .02))); sway = 0.02 * np.sin(T * 5 + rng.uniform(0, 6))
        st2 = np.interp((u + sway).ravel(), np.linspace(0, 1, cw), st).reshape(h, cw); col *= (1 + st2)[..., None]
        # cortes oscuros que suben desde la punta: el mechón se divide en varios
        for _ in range(rng.integers(3, 5)):
            cu = rng.uniform(.18, .82); top = rng.uniform(.35, .7); wd = rng.uniform(.012, .022); bend = rng.uniform(-.06, .06)
            x = cu + bend * (T - top) - (cu - .5) * 0.25 * np.clip((T - top) / (1 - top), 0, 1); k = np.exp(-((u - x) / (wd * (0.35 + 0.9 * np.clip((T - top) / .4, 0, 1)))) ** 2) * np.clip((T - top) / .16, 0, 1) * 0.5
            col = col * (1 - k[..., None]) + dark * k[..., None]
        # bordes: sombra entre mechones y un filo claro
        e = np.minimum(u, 1 - u); k = np.clip(1 - e / .13, 0, 1) ** 1.6 * .5; col = col * (1 - k[..., None]) + dark * k[..., None]
        k = np.exp(-((u - .1) / .018) ** 2) * np.clip((T - .3) / .2, 0, 1) * .3; col = col * (1 - k[..., None]) + edge * k[..., None]
        # brillo: mancha de picos (cada hebra ancha empieza y termina a distinta altura)
        if c < len(HI) * NV:
            th = HI[c // NV]; k = np.zeros((h, cw), np.float32); x0 = .12; sc = 1.0 if c // NV else 1.25
            arc = th - (.020 + .022 * (1 - (2 * u - 1) ** 2)) * sc
            while x0 < .86:
                wd = rng.uniform(.06, .16); cx = x0 + wd * rng.uniform(.35, .65); on = rng.uniform() > .2; b = rng.uniform(.018, .075) * sc; a = rng.uniform(.0, .012) * sc
                if on:
                    q = np.clip(np.where(u < cx, (cx - u) / (cx - x0), (u - cx) / (x0 + wd - cx)), 0, 1); inn = (u >= x0) & (u <= x0 + wd)
                    up, dn = arc - a * (1 - q), th - .012 * sc + b * (1 - q) ** 1.3
                    k = np.maximum(k, inn * np.clip((T - up) / .016, 0, 1) * np.clip((dn - T) / .010, 0, 1) * rng.uniform(.45, .8))
                x0 += wd * rng.uniform(1.0, 1.12)
            k *= np.clip((.5 - np.abs(u - .5)) / .16, 0, 1); col = col * (1 - k[..., None]) + light * k[..., None]
            g = np.exp(-((T - th) / .085) ** 2) * .16 * np.clip((.5 - np.abs(u - .5)) / .25, 0, 1); col = col * (1 - g[..., None]) + light * g[..., None]
        img[:, c * cw:(c + 1) * cw, :3] = np.clip(col, 0, 1)
    return img

# ------------------------------------------------------------------ física
CHAINS = [('back', a) for a in (-72, -98, -125, -152, 180, 152, 125, 98, 72)] + [('bang', -48), ('bang', 8), ('bang', 48)]

def rig(o, R):
    """o: malla del pelo ya junta (el grupo de vértices '_h<n>' dice de qué mechón es cada uno). Cada mechón pesa entero en sus 1-2 cadenas."""
    defs, chains = [], []
    for k, (kind, a) in enumerate(CHAINS):
        th = math.radians(a); zs = (1.505, 1.44, 1.372) if kind == 'back' else (1.532, 1.488, 1.446); J = []
        for z in zs:
            h = C.z - z; kk = 1 + h if h > 0 else math.acos(min(1, (z - C.z) / TOP)) / (math.pi / 2); p, n = surf(th, kk); J.append(p)
        d, names = R.chain(f'J_Sec_Fia_Hair{k:02d}', 'J_Bip_C_Head', J); defs += d; chains.append((kind, a, names, zs))
        s = dict(stiff=1.5, grav=0.05, drag=0.42, cone=17.0) if kind == 'back' else dict(stiff=1.9, grav=0.02, drag=0.45, cone=9.0)
        R.spring(f'HairFia{k:02d}', names, s['stiff'], s['grav'], s['drag'], 0.0, [], limit={'cone': s['cone']})
    R.add_bones(defs)
    gname = {g.index: g.name for g in o.vertex_groups}; info = {f'_h{i}': e for i, e in enumerate(LOCKS)}
    for v in o.data.vertices:
        e = next((info[gname[g.group]] for g in v.groups if gname[g.group] in info), None); z = v.co.z; ws = {}
        if e is None: R.set_weights(o, v, {'J_Bip_C_Head': 1}); continue
        bang = e['kind'].startswith('bang'); th = e['th'] if e['th'] is not None else math.degrees(math.atan2(v.co.x - C.x, -(v.co.y - C.y)))
        cand = [(abs((th - a + 180) % 360 - 180), a, nm, zs) for kd, a, nm, zs in chains if (kd == 'bang') == bang]
        cand.sort(key=lambda c: c[0]); (d0, _, n0, zs), (d1, _, n1, _) = cand[0], cand[1]; f1 = 0.0 if bang and d0 < 6 else max(0.0, 0.5 - (d1 - d0) / 54)
        g = sst(zs[0] + 0.006, zs[0] - 0.05, z) * (0.6 if e['kind'] == 'shell' else 1.0); b = sst(zs[1] + 0.024, zs[1] - 0.024, z)
        ws['J_Bip_C_Head'] = 1 - g
        for nm, w in ((n0, 1 - f1), (n1, f1)):
            ws[nm[0]] = ws.get(nm[0], 0) + g * w * (1 - b); ws[nm[1]] = ws.get(nm[1], 0) + g * w * b
        R.set_weights(o, v, ws)
