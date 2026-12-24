"""Mundo de bloques de 1 m con texturas pixeladas propias, Steve, la dragona y utileria. Reusa el motor del primer video."""
import sys, os, math
import numpy as np
import bpy
from mathutils import Vector, Matrix
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..', 'entrenamiento-100-dias'))
import personaje as P
from decorado import M, luz, caja, cil, tubo, torno, objeto, AMB
from arte import lin

rad = math.radians
N = 512                                              # lado del atlas en pixeles


# ---------- texturas ----------
def _ruido(cols, seed, pesos=None):
    g = np.random.default_rng(seed); return np.array(cols, float)[g.choice(len(cols), (16, 16), p=pesos)]


def _mena(c, seed):
    t = _ruido([(128, 128, 134), (116, 116, 124), (140, 140, 146)], 3, (.6, .2, .2)); a, b = np.array(c, float), np.array(c, float) * .68
    for x, y in ((3, 3), (10, 2), (6, 8), (12, 10), (3, 12)):
        for dx, dy, q in ((0, 0, a), (1, 0, a), (0, 1, a), (1, 1, b), (2, 0, b), (-1, 1, b)): t[(y + dy) % 16, (x + dx) % 16] = q
    return t


def _tablas(c, junta, seed):
    t = _ruido([c, np.array(c) * .93, np.array(c) * 1.06], seed); t[3::4] = junta
    for i, x in enumerate((4, 12, 7, 14)): t[i * 4:i * 4 + 3, x] = junta
    return np.clip(t, 0, 255)


def _marco(t, c, k=1): t[:k] = t[-k:] = c; t[:, :k] = t[:, -k:] = c; return t


def texturas():
    T = {}; T['tierra'] = _ruido([(146, 102, 70), (130, 88, 60), (160, 116, 82), (112, 76, 54)], 1, (.5, .25, .15, .1)); T['pasto'] = _ruido([(112, 176, 74), (98, 160, 66), (128, 192, 84)], 2, (.55, .25, .2)); l = T['tierra'].copy(); g = np.random.default_rng(5)
    for x in range(16): l[:3 + g.integers(0, 3), x] = T['pasto'][3, x]
    T['pasto_l'] = l; T['piedra'] = _ruido([(128, 128, 134), (116, 116, 124), (140, 140, 146)], 3, (.6, .2, .2)); r = _ruido([(134, 134, 140), (120, 120, 128)], 8)
    for y, x0 in ((0, 0), (5, 5), (10, 2), (15, 0)): r[y] = (84, 84, 94)
    for y0, xs in ((0, (4, 11)), (5, (1, 8, 14)), (10, (5, 12))):
        for x in xs: r[y0:y0 + 5, x] = (84, 84, 94)
    T['roca'] = r
    for n, c, s in (('carbon', (44, 44, 52), 1), ('hierro', (226, 184, 152), 2), ('diamante', (96, 232, 226), 3), ('oro_m', (252, 214, 74), 4)): T[n] = _mena(c, s)
    t = _ruido([(112, 80, 48), (98, 68, 42)], 6); t[:, ::4] = (78, 54, 34); T['tronco'] = t; t = np.zeros((16, 16, 3)); yy, xx = np.mgrid[:16, :16]; q = np.maximum(abs(xx - 7.5), abs(yy - 7.5)).astype(int); t[:] = (186, 150, 94); t[q % 2 == 1] = (156, 120, 72); T['tronco_t'] = _marco(t, (98, 68, 42))
    T['hojas'] = _ruido([(70, 142, 58), (54, 118, 50), (90, 164, 68), (40, 94, 44)], 7, (.4, .3, .2, .1)); T['tablas'] = _tablas((186, 146, 90), (128, 96, 58), 9); T['tablas_o'] = _tablas((122, 82, 50), (82, 54, 34), 10)
    t = T['tablas'].copy(); t[5:11, 2:7] = (96, 92, 100); t[4:12, 10:12] = (92, 62, 38); t[4:7, 9:14] = (190, 190, 200); T['mesa_l'] = _marco(t, (92, 62, 38)); t = T['tablas'].copy(); t[4::5] = t[:, 4::5] = (92, 62, 38); T['mesa_t'] = _marco(t, (92, 62, 38))
    t = T['roca'].copy(); t[9:14, 4:12] = (34, 30, 38); t[11:14, 5:11] = (255, 158, 44); t[12:14, 6:10] = (255, 224, 96); t[3:6, 4:12] = (64, 62, 72); T['horno'] = t; t = _ruido([(172, 118, 52), (160, 108, 46)], 11); t = _marco(t, (72, 46, 26)); t[6] = (72, 46, 26); t[5:9, 7:9] = (214, 214, 220); T['cofre'] = t
    T['obsidiana'] = _ruido([(30, 22, 48), (20, 14, 34), (62, 44, 96), (42, 30, 68)], 12, (.45, .25, .1, .2)); T['infra'] = _ruido([(136, 48, 48), (112, 36, 40), (164, 66, 62), (90, 28, 34)], 13, (.45, .25, .15, .15)); T['fin'] = _ruido([(226, 226, 166), (212, 210, 150), (240, 240, 190), (194, 192, 134)], 14, (.5, .2, .2, .1)); T['madre'] = _ruido([(92, 92, 98), (52, 52, 58), (130, 130, 136), (32, 32, 38)], 15)
    t = _ruido([(252, 212, 70), (246, 200, 56)], 16); t[1, 1:15] = t[1:15, 1] = (255, 244, 168); T['oro'] = _marco(t, (206, 146, 34)); T['cuarzo'] = _marco(_ruido([(244, 240, 232), (238, 232, 224)], 17), (214, 206, 198)); T['cristal'] = _marco(np.full((16, 16, 3), (166, 216, 236.)), (232, 246, 250)); t = T['cristal']; [t.__setitem__((slice(y, y + 1), slice(x, x + 2)), (232, 246, 250)) for x, y in ((3, 5), (4, 4), (5, 3), (9, 11), (10, 10))]
    T['ladrillo_i'] = _ruido([(62, 28, 36), (74, 34, 42)], 18); T['ladrillo_i'][::5] = (38, 16, 24); T['lana_r'] = _ruido([(206, 46, 44), (190, 38, 40)], 19); T['lana_b'] = _ruido([(240, 240, 236), (226, 226, 226)], 20); T['arena'] = _ruido([(232, 218, 162), (222, 206, 148)], 21)
    T['piedra2'] = _ruido([(88, 86, 104), (78, 76, 94), (100, 98, 116)], 3, (.6, .2, .2)); T['ceniza'] = _ruido([(58, 54, 60), (44, 40, 48), (74, 68, 74)], 22); T['verde'] = _ruido([(92, 186, 84), (70, 158, 66), (126, 210, 112), (170, 226, 150)], 23, (.45, .3, .17, .08))
    # las que brillan
    T['lava'] = _ruido([(255, 128, 28), (255, 160, 44), (240, 92, 18), (255, 214, 96)], 30, (.45, .25, .2, .1)); T['portal'] = _ruido([(148, 60, 236), (118, 36, 206), (190, 112, 255), (92, 22, 170)], 31, (.4, .3, .15, .15)); T['luminosa'] = _ruido([(255, 226, 134), (255, 200, 88), (214, 146, 66), (255, 246, 196)], 32, (.4, .3, .15, .15)); T['agua'] = _ruido([(64, 132, 226), (78, 148, 236), (56, 118, 212)], 33); return T


CARAS = dict(pasto=('pasto', 'pasto_l', 'tierra'), tronco=('tronco_t', 'tronco', 'tronco_t'), mesa=('mesa_t', 'mesa_l', 'tablas'), horno=('piedra', 'horno', 'piedra')); BRILLA = {'lava', 'portal', 'luminosa', 'agua'}


class Atlas:
    """Todas las texturas de la escena en una imagen; los colores sueltos ocupan un cuadro de 2x2."""
    def __init__(s):
        s.a = np.zeros((N, N, 3)); s.pos = {}; s.k = s.c = 0; [s.pon(n, t) for n, t in texturas().items()]; s.im = bpy.data.images.new('atlas', N, N); s.sube(); s.m = M('bloques', s.color, edge=(.35, -.35)); s.mb = P.NT('bloques_luz').m; q = P.NT('bloques_luz'); c = s.color(q); e = q.n('ShaderNodeEmission'); o = q.n('ShaderNodeOutputMaterial'); q.l(c, e.inputs[0]); q.l(e.outputs[0], o.inputs[0])

    def color(s, q): t = q.n('ShaderNodeTexImage', interpolation='Closest', extension='EXTEND'); t.image = s.im; return t.outputs[0]

    def pon(s, n, t): x, y = s.k % 32 * 16, s.k // 32 * 16; s.a[y:y + 16, x:x + 16] = t; s.pos[n] = (x, y, 16); s.k += 1

    def __getitem__(s, n):
        if n not in s.pos: x, y = s.c % 256 * 2, 256 + s.c // 256 * 2; s.a[y:y + 2, x:x + 2] = n[:3]; s.pos[n] = (x, y, 2); s.c += 1
        return s.pos[n]

    def sube(s): q = np.ones((N, N, 4), np.float32); q[..., :3] = s.a[::-1] / 255; s.im.pixels.foreach_set(q.ravel()); s.im.update(); s.im.pack()


DIR = [((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), 0), ((0, 0, -1), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)), 2), ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), 1),
       ((0, 1, 0), ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)), 1), ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), 1), ((-1, 0, 0), ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)), 1)]


def voxeles(A, name, C, esc=1., c=(0, 0, 0), th=.012, brillo=False):
    """Malla con solo las caras visibles. C = {(i, j, k): textura o color}; la celda (i, j, k) ocupa de i a i+1 por esc, desplazada c."""
    obs = []
    for b in (False, True):
        V, F, U, ix = [], [], [], {}
        for (i, j, k), n in C.items():
            if (brillo or n in BRILLA) != b: continue
            for d, q, cara in DIR:
                if (i + d[0], j + d[1], k + d[2]) in C: continue
                x, y, l = A[CARAS[n][cara] if n in CARAS else n]; f = []
                for p in q:
                    p = (i + p[0], j + p[1], k + p[2])
                    if p not in ix: ix[p] = len(V); V.append(p)
                    f.append(ix[p])
                F.append(f); e = .02; U += [((x + a * l + e * (1 - 2 * a)) / N, 1 - (y + l - h * l + e * (2 * h - 1)) / N) for a, h in ((0, 0), (1, 0), (1, 1), (0, 1))]
        if F:
            o = objeto(name + '_b' * b, np.array(V, float) * esc + np.array(c), F, A.mb if b else A.m, th=0, fuera=False); u = o.data.uv_layers.new(); u.data.foreach_set('uv', np.array(U, np.float32).ravel())
            if th and not b: P.outline(o, th)
            obs.append(o)
    A.sube(); return obs


def bloque(C, a, b, n):
    """Llena de a hasta b (sin incluir b) con la textura n, o con n(i, j, k)."""
    for i in range(a[0], b[0]):
        for j in range(a[1], b[1]):
            for k in range(a[2], b[2]):
                q = n(i, j, k) if callable(n) else n
                if q: C[i, j, k] = q
    return C


def hueca(C, a, b, n): return bloque(C, a, b, lambda i, j, k: n if i in (a[0], b[0] - 1) or j in (a[1], b[1] - 1) or k in (a[2], b[2] - 1) else None)


def cuelga(obs, padre):
    for o in obs: o.parent = padre


def vacio(name, c=(0, 0, 0), padre=None):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); e.location = c; e.parent = padre; return e


# ---------- objetos de pixeles (parado sobre el eje z; la empunadura en el origen) ----------
PICO = ["..HHHHH...", ".HHhhhPHH.", "......PPH.", ".....PP.HH", "....PP...H", "...PP....H", "..PP......", ".PP.......", "PP........"]
ESPADA = [".......HHH", "......HHhH", ".....HHhH.", "....HHhH..", "G..HHhH...", "GGHHhH....", ".GGhH.....", "..GG......", ".PPGG.....", "PP..G....."]
HACHA = ["...HHH....", "..HHHPP...", "..HHPPH...", "...HPP....", "...PP.....", "..PP......", ".PP.......", "PP........"]
CUBO = ["HHHHHHHH", "HAAAAAAH", "HhAAAAhH", ".HhhhhH.", ".HhhhhH.", ".HhhhhH.", "..HHHH.."]
MATERIAL = dict(diamante=((92, 234, 226), (186, 252, 248)), madera=((176, 132, 78), (204, 160, 100)), hierro=((214, 214, 222), (246, 246, 250)))


def item(A, name, dib, mat='diamante', esc=.075, padre=None, c=(0, 0, 0), roto=False):
    h, l = MATERIAL[mat]; col = dict(H=h, h=l, P=(112, 76, 44), G={'madera': (112, 78, 46), 'hierro': (120, 120, 130)}.get(mat, (60, 118, 128)), A=(64, 132, 226)); H = len(dib)
    C = {(x, 0, H - 1 - y): col[q] for y, f in enumerate(dib) for x, q in enumerate(f) if q != '.'}
    if roto: C = {k: v for k, v in C.items() if not (k[2] > H - 4 and k[0] > 6)}
    o = vacio(name, c, padre); cuelga(voxeles(A, name, C, esc, (-esc, -esc / 2, -esc), .008), o); return o


# ---------- Steve: 32 pixeles de alto ----------
PX = .058
def _capa(w, d, h, f): return {(i, j, k): f(i, j, k) for i in range(w) for j in range(d) for k in range(h) if i in (0, w - 1) or j in (0, d - 1) or k in (0, h - 1)}


def steve(A, xy, giro_=0, brazos=((0, 0), (0, 0)), piernas=(0, 0), cabeza=(0, 0), z=0., sonrie=False, name='steve'):
    """brazos = ((sube, abre) derecho, izquierdo) en grados; piernas = adelante; cabeza = (gira, inclina)."""
    g = np.random.default_rng(2); v = lambda c, i, j, k, a=.05: tuple(int(x) for x in np.clip(np.array(c) * (1 + a * (((i * 7 + j * 13 + k * 5) % 3) - 1)), 0, 255)); piel, pelo, cian, azul, gris = (198, 140, 108), (70, 44, 26), (36, 172, 172), (66, 62, 156), (104, 104, 112)
    def cab(i, j, k):
        if k == 7 or (k == 6 and (j > 0 or i in (0, 7) or True) and not (j == 0 and False)) or (k == 5 and (j > 0 or i in (0, 7))) or (j > 4 and k > 1) or (j > 2 and k == 4): return v(pelo, i, j, k, .10)
        if j == 0:
            if k == 3: return {1: (246, 246, 246), 2: (74, 62, 168), 5: (74, 62, 168), 6: (246, 246, 246)}.get(i, v(piel, i, j, k))
            if k == 2 and i in (3, 4): return (164, 104, 78)
            if (k == 1 and (2 <= i <= 5)) or (k == 0 and 2 <= i <= 5): return ((250, 244, 238) if sonrie and k == 1 and i in (3, 4) else (96, 58, 38)) if not (k == 0 and sonrie and i in (2, 5)) else v(piel, i, j, k)
        return v(piel, i, j, k)
    def tor(i, j, k): return v(piel, i, j, k) if k == 11 and i in (3, 4) and j == 0 else v(azul, i, j, k) if k == 0 else v(cian, i, j, k)
    r = vacio(name, (*xy, z)); r.rotation_euler = (0, 0, rad(giro_)); E = {}
    def parte(n, w, d, h, f, piv, c, rot):
        e = vacio(f'{name}_{n}', tuple(np.array(piv) * PX), r); e.rotation_euler = rot; cuelga(voxeles(A, f'{name}_{n}m', _capa(w, d, h, f), PX, tuple(np.array(c) * PX), .010), e); E[n] = e
    parte('torso', 8, 4, 12, tor, (0, 0, 12), (-4, -2, 0), (0, 0, 0)); parte('cabeza', 8, 8, 8, cab, (0, 0, 24), (-4, -4, 0), (rad(cabeza[1]), 0, rad(cabeza[0])))
    bra = lambda i, j, k: v(cian, i, j, k) if k > 7 else v(piel, i, j, k); pie = lambda i, j, k: v(gris, i, j, k) if k < 3 else v(azul, i, j, k)
    for n, s, (sube, abre) in (('brazo_d', -1, brazos[0]), ('brazo_i', 1, brazos[1])): parte(n, 4, 4, 12, bra, (s * 6, 0, 22), (-2, -2, -10), (rad(-sube), rad(-s * abre), 0))
    for n, s, a in (('pierna_d', -1, piernas[0]), ('pierna_i', 1, piernas[1])): parte(n, 4, 4, 12, pie, (s * 2.02, 0, 12), (-2, -2, -12), (rad(-a), 0, 0))
    return r, E


def en_puno(A, E, dib, mat='diamante', q='d', giro_=(0, 0, 0), esc=.075, **k):
    """Objeto en la mano de Steve: la hoja sale hacia delante."""
    o = item(A, 'it_' + q + mat, dib, mat, esc, E['brazo_' + q], (0, -.05, -10 * PX), **k); o.rotation_euler = (Matrix.Rotation(rad(45 + giro_[0]), 3, 'X') @ Matrix.Rotation(rad(-90 + giro_[2]), 3, 'Z')).to_euler(); return o


# ---------- fauna ----------
def dragona(A, c, giro_=0, esc=.16, aleteo=22, boca=18, cuello=0):
    """Mira a -y. Cuerpo oscuro, ojos morados, alas de membrana."""
    n1, n2, n3 = (52, 46, 68), (68, 60, 90), (136, 128, 156); r = vacio('dragona', c); r.rotation_euler = (0, 0, rad(giro_)); f = lambda i, j, k: n2 if (i * 5 + j * 3 + k * 7) % 5 == 0 else n1
    def pieza(n, C, p, rot=(0, 0, 0), padre=r, luz_=None): e = vacio('dr_' + n, tuple(np.array(p) * esc), padre); e.rotation_euler = [rad(a) for a in rot]; cuelga(voxeles(A, 'dr_' + n, C, esc, (0, 0, 0), .02), e); luz_ and cuelga(voxeles(A, 'dr_l' + n, luz_, esc, (0, -.02, 0), 0, True), e); return e
    pieza('cuerpo', {**bloque({}, (-4, 0, -4), (4, 16, 4), f), **{(i, j, 4): n3 for i in (-1, 0) for j in (1, 2, 6, 7, 11, 12)}}, (0, 0, 0))
    for i in range(5): t = i / 4; pieza(f'cuello{i}', {**bloque({}, (-2, -3, -2), (2, 0, 2), f), (-1, -2, 2): n3, (0, -2, 2): n3}, (0, -3 * i, 1.2 * math.sin(t * 2.2) * 3 + cuello * t * t), (0, 0, 0))
    h = vacio('dr_cab', tuple(np.array((0, -14.5, 2.9 + cuello)) * esc), r); H = bloque({}, (-4, -5, -3), (4, 3, 4), f); bloque(H, (-3, -12, -2), (3, -5, 1), f); [H.update({(i, -1, k): n3, (i, 0, k): n3}) for i in (-3, 2) for k in (4, 5)]; H[-2, -11, 1] = H[1, -11, 1] = n3
    pieza('cab', H, (0, 0, 0), padre=h, luz_={(i, -6, k): (232, 120, 255) if i in (-3, 2) else (255, 214, 255) for i in (-3, -2, 1, 2) for k in (1, 2)}); [H.pop(q, None) for q in ()]
    pieza('mand', {**bloque({}, (-3, -7, -2), (3, 0, 0), f)}, (0, -5, -2), (boca, 0, 0), padre=h)
    for i in range(9): pieza(f'cola{i}', {**bloque({}, (-2, 0, -2), (2, 3, 2), f), (-1, 1, 2): n3, (0, 1, 2): n3}, (0, 16 + 3 * i, .5 - .12 * i * i * .5))
    for s in (-1, 1):
        ala = vacio(f'dr_ala{s}', tuple(np.array((s * 4, 2, 3)) * esc), r); ala.rotation_euler = (0, rad(-s * aleteo), 0); W = {}
        for u in range(26):
            i = u if s > 0 else -u - 1; W[i, 0, 0] = W[i, 1, 0] = n3 if u % 13 < 11 else n2; L = 15 - (u % 9) // 2 - u // 5
            for j in range(2, L): W[i, j, 0] = n3 if u % 9 == 0 else n2 if (u + j) % 7 else n1
        cuelga(voxeles(A, f'dr_a{s}', W, esc, (0, 0, 0), .02), ala)
        for j in (2, 12): pieza(f'pata{s}{j}', bloque({}, (-1, -1, -7), (2, 2, 0), f), (s * 4 - .5, j, -2), (28, 0, 0))
    return r


def cerdo(A, c, giro_=0, esc=.075):
    r = vacio('cerdo', c); r.rotation_euler = (0, 0, rad(giro_)); a, b = (240, 164, 160), (222, 136, 136); C = bloque({}, (-5, 0, 6), (5, 16, 14), a); bloque(C, (-4, -7, 8), (4, 0, 16), a); bloque(C, (-2, -8, 9), (2, -7, 12), b); C.update({(-4, -7, 12): (250, 250, 250), (-3, -7, 12): (40, 30, 40), (3, -7, 12): (250, 250, 250), (2, -7, 12): (40, 30, 40), (-2, -8, 10): (150, 70, 80), (1, -8, 10): (150, 70, 80)})
    for i in (-5, 1):
        for j in (1, 11): bloque(C, (i, j, 0), (i + 4, j + 4, 6), b)
    cuelga(voxeles(A, 'cerdo', C, esc, (0, 0, 0), .010), r); return r


def fantasma(A, c, giro_=0, esc=.16):
    """Flotante blanco del inframundo, llorando."""
    r = vacio('fantasma', c); r.rotation_euler = (0, 0, rad(giro_)); C = bloque({}, (-8, 0, 0), (8, 16, 16), lambda i, j, k: (246, 244, 244) if (i * 3 + k * 5 + j) % 7 else (226, 222, 226)); g = np.random.default_rng(4)
    for i in (-6, -5, -4, 3, 4, 5): C[i, 0, 9] = (70, 66, 74); C[i, 0, 8] = (180, 172, 182)
    for i in (-2, -1, 0, 1): C[i, 0, 5] = C[i, 0, 4] = (70, 66, 74)
    for i in range(-7, 7, 4):
        for j in range(1, 15, 5): bloque(C, (i, j, -int(g.integers(5, 11))), (i + 2, j + 2, 0), (232, 228, 232))
    cuelga(voxeles(A, 'fantasma', C, esc, (0, 0, 0), .02), r); return r


def alto(A, xy, giro_=0, h=2.9, name='alto'):
    """Criatura alta y negra de ojos morados."""
    e = h / 48; r = vacio(name, (*xy, 0)); r.rotation_euler = (0, 0, rad(giro_)); n = lambda i, j, k: (26, 22, 32) if (i + j + k) % 4 else (38, 34, 46); C = bloque({}, (-4, -2, 28), (4, 2, 40), n); bloque(C, (-4, -4, 40), (4, 4, 48), n); [bloque(C, (i, -1, k0), (i + 2, 1, k1), n) for i, k0, k1 in ((-3, 0, 28), (1, 0, 28), (-6, 12, 40), (4, 12, 40))]; O = {(i, -5, 43): (236, 120, 255) if i in (-3, 2) else (255, 214, 255) for i in (-4, -3, -2, 1, 2, 3)}
    cuelga(voxeles(A, name, C, e, (0, 0, 0), .012) + voxeles(A, name + 'o', O, e, (0, .04, 0), 0, True), r); return r


# ---------- piezas del mundo ----------
def arbol(C, x, y, h=5, quita=(), copa=2):
    for k in range(h - 1 - copa, h + 2):
        q = copa if k < h else 1
        for i in range(-q, q + 1):
            for j in range(-q, q + 1):
                if abs(i) + abs(j) == 2 * q and (k % 2 or q == 1): continue
                C[x + i, y + j, k] = 'hojas'
    for k in range(h): C[x, y, k] = 'tronco'
    for k in quita: C.pop((x, y, k), None)


def portal(C, x, y, w=4, h=5, prende=True):
    for i in range(w):
        for k in range(h):
            if i in (0, w - 1) or k in (0, h - 1): C[x + i, y, k] = 'obsidiana'
            elif prende: C[x + i, y, k] = 'portal'


def cama(A, c, giro_=0):
    """Cama de 1 x 2 bloques; cabecera hacia +y."""
    r = vacio('cama', c); r.rotation_euler = (0, 0, rad(giro_)); m, b = (172, 128, 76), (240, 240, 236); C = bloque({}, (0, 0, 3), (16, 32, 5), m); bloque(C, (0, 0, 5), (16, 22, 9), lambda i, j, k: (206, 46, 44) if (i + j) % 5 else (190, 38, 40)); bloque(C, (0, 22, 5), (16, 32, 9), b); [bloque(C, (i, j, 0), (i + 3, j + 3, 3), m) for i in (0, 13) for j in (0, 29)]
    cuelga(voxeles(A, 'cama', C, 1 / 16, (-.5, -1, 0), .012), r); return r


def torre_eiffel(name, c, h, m):
    """Seis de estas pesan lo que Steve lleva en la bolsa."""
    w = lambda t: .19 * h * (1 - t)**2.1 + .012 * h; O = []; T = np.linspace(0, .93, 9)
    for sx in (-1, 1):
        for sy in (-1, 1): O.append(tubo(f'{name}_p{sx}{sy}', [(c[0] + sx * w(t), c[1] + sy * w(t), c[2] + t * h) for t in T], .014 * h, m, 6, .006))
    for t, a in ((.20, .030), (.42, .024), (.90, .02)): q = w(t) * 2 + .05 * h; O.append(caja(f'{name}_n{t}', (c[0], c[1], c[2] + t * h), (q, q, a * h), m, .004, th=.006))
    O.append(cil(f'{name}_a', (c[0], c[1], c[2] + .88 * h), (c[0], c[1], c[2] + h), .010 * h, m, .003 * h, 8, .004))
    for i in range(6):
        a, b = T[0] + i * .145, T[0] + (i + 1) * .145
        for s in (-1, 1): O.append(tubo(f'{name}_x{i}{s}', [(c[0] - s * w(a), c[1] - w(a), c[2] + a * h), (c[0] + s * w(b), c[1] - w(b), c[2] + b * h)], .005 * h, m, 5, .003))
    return O
