"""Piezas comunes de los planos del cuerpo: fondos sin personajes, Steve articulado, cubos que vuelan y caminatas."""
from gancho import *
from animacion import c01
from decorado import lona, degradado
from planos import paso, eje, manos
from linea import en, cu, PLANOS as PL
_mundo = lambda A, C: voxeles(A, 'mundo', C)
ob = lambda n: bpy.data.objects[n]
def ver(o, si=True): [setattr(h, 'hide_render', not si) for h in o.children_recursive]
def lista(pre): return sorted((o for o in bpy.data.objects if o.name.startswith(pre) and o.parent is None), key=lambda o: o.name)


class St:
    """Steve por partes, en grados."""
    def __init__(s, n='steve'): s.r, s.c = ob(n), ob(n + '_cabeza'); s.b = {k: ob(f'{n}_brazo_{k}') for k in 'di'}; s.p = {k: ob(f'{n}_pierna_{k}') for k in 'di'}
    def en(s, x, y, z=0, g=0, inc=0): s.r.location = (x, y, z); s.r.rotation_euler = (rad(inc), 0, rad(g))
    def bra(s, q, sube, abre=0): s.b[q].rotation_euler = (rad(-sube), rad(abre if q == 'd' else -abre), 0)
    def cab(s, g=0, i=0): s.c.rotation_euler = (rad(i), 0, rad(g))
    def anda(s, ph, a=30, bra='di'):
        k = sen(ph); s.p['d'].rotation_euler = (rad(-a * k), 0, 0); s.p['i'].rotation_euler = (rad(a * k), 0, 0)
        for q in bra: s.bra(q, (-1 if q == 'd' else 1) * a * k, 3)
    def punto(s, p): bpy.context.view_layer.update(); return s.r.matrix_world @ Vector(p)
    def bolsa(s): return s.punto((-.36, -.14, .92))
    def mano(s, q='d'): bpy.context.view_layer.update(); return s.b[q].matrix_world @ Vector((0, 0, -10 * PX))


def cubo(A, n, tex, e=1., th=.012): r = vacio(n); cuelga(voxeles(A, n + '_m', {(0, 0, 0): tex}, e, (-e / 2,) * 3, th), r); return r
def trozos(A, pre, n, tex, e=.12): return [cubo(A, f'{pre}{i:02d}', tex if isinstance(tex, str) else tex[i % len(tex)], e * (.6 + .8 * ((i * .618) % 1)), .006) for i in range(n)]


def vuela(L, t, c, v=2.4, d=.7, sem=1, g=9., piso=0., lado=(0, 0, 0)):
    """Pedazos que saltan de c en el segundo 0 y desaparecen en d."""
    r = np.random.default_rng(abs(int(sem)))
    for o in L:
        a, w, h, s = r.uniform(0, 2 * pi), r.uniform(.3, 1), r.uniform(.3, 1.2), r.uniform(-9, 9); on = 0 <= t < d; ver(o, on)
        if on: o.location = (c[0] + (v * w * cos(a) + lado[0]) * t, c[1] + (v * w * sen(a) * .6 + lado[1]) * t, max(piso + .04, c[2] + (v * h + lado[2]) * t - g / 2 * t * t)); o.rotation_euler = (s * t, s * .7 * t, a); o.scale = (max(.01, 1 - (t / d)**4),) * 3


def guarda_en(o, t, t0, d, p0, p1, e0=1., alto_=.6, vueltas=1.):
    """Cubo que se encoge y entra a la bolsa."""
    k = sua(t, t0, t0 + d); ver(o, t < t0 + d); q = mz(p0, p1, k); o.location = (q[0], q[1], q[2] + alto_ * sen(pi * k)); o.scale = (max(.02, e0 * (1 - .93 * k**1.3)),) * 3; o.rotation_euler = (0, 0, 2 * pi * vueltas * k)


def camina(p, x, y, g, ph, a=.36, **k): q = con(paso(ph, a), **k); P.pose(p, **q); pone(p, x, y, .035 * abs(cos(ph)), g); bpy.context.view_layer.update()
def bulto(tam=.085): return torno('chichon', [(.01, -tam), (tam * .7, -tam * .7), (tam, 0), (tam * .7, tam * .7), (.01, tam)], M('chichon', (232, 92, 84), niebla=False))
def pega_mano(o, p, q, k=1., atras=.02): c, d = E.en_mano(p, q); o.matrix_world = eje(c - d * atras, d) @ Matrix.Scale(max(.001, k), 4)


# ---------- fondos ----------
def bosque_(quita=()):
    ambiente((190, 224, 236), 14, 75, (104, 108, 168), (196, 194, 214), 3.2, (255, 252, 244)); X.cielo([(0, (74, 148, 226)), (.55, (150, 208, 244)), (.75, (214, 238, 246)), (1, (214, 238, 246))]); A = Atlas(); C = bloque({}, (-9, -8, -1), (10, 9, 0), 'pasto'); X.colinas(C, 2)
    [arbol(C, *q) for i, q in enumerate(((-7, 9, 5), (5, 8, 6), (-4, 15, 6), (9, 13, 6), (3, 18, 7))) if i not in quita]; voxeles(A, 'mundo', C); return A


def cueva(abre=lambda i, j, k: False, luz_=((-1.6, 1.9, 2.2), (1.9, 1.95, 3.0))):
    """Galeria: piso, fondo en y = 2 y techo en z = 4; abre quita celdas."""
    ambiente((38, 34, 56), 9, 34, (72, 60, 118), (178, 160, 186), 2.2, (255, 236, 212)); A = Atlas(); g = np.random.default_rng(6); q = lambda i, j, k: str(g.choice(['piedra2', 'carbon', 'hierro', 'oro_m', 'tierra', 'piedra'], p=[.70, .07, .05, .02, .08, .08])); C = bloque({}, (-9, -8, -1), (10, 3, 0), lambda i, j, k: 'tierra' if (i * 5 + j * 3) % 11 == 0 else 'piedra2'); bloque(C, (-9, 2, 0), (10, 4, 6), q); bloque(C, (-9, 0, 4), (10, 2, 6), q)
    for i, j, k in list(C):
        if abre(i, j, k): C.pop((i, j, k))
    voxeles(A, 'mundo', C); [X.antorcha(p) for p in luz_]; return A


CHOZA = {**bloque({}, (1, 1, 0), (4, 4, 3), 'tierra')}
for _q in ((2, 1, 0), (2, 1, 1), (2, 2, 0), (2, 2, 1), (3, 1, 2), (1, 2, 2)): CHOZA.pop(_q)
CHOZA.update({(3, 2, 3): 'tierra', (1, 1, 3): 'tablas'})


def aldea(tarde=True, mansion=True):
    """Prado del atardecer; con mansion devuelve tambien las piezas de la casa por capas."""
    ambiente((255, 218, 176), 14, 80, (112, 92, 162), (206, 178, 200), 10, (255, 246, 230)); X.cielo([(0, (62, 96, 176)), (.42, (150, 150, 206)), (.60, (250, 186, 150)), (.74, (255, 224, 164)), (1, (255, 224, 164))], c=((255, 236, 214), (244, 182, 168))); A = Atlas(); C = bloque({}, (-13, -9, -1), (13, 21, 0), 'pasto'); X.colinas(C, 7, 21, 40, 5); arbol(C, 7, 14, 6); arbol(C, -10, 13, 5); [C.__setitem__((-2, j, -1), 'arena') for j in range(-6, 14)]; [C.__setitem__((i, j, -1), 'agua') for i in (-5, -4) for j in range(5, 11)]; halo('sol', (3.5, 40, 12), 9, (255, 240, 190), .6)
    Q = {}; hueca(Q, (-6, 14, 0), (1, 21, 5), 'cuarzo'); hueca(Q, (-5, 15, 5), (0, 20, 9), 'cuarzo'); bloque(Q, (-7, 13, 4), (2, 14, 5), 'tablas_o'); bloque(Q, (-6, 14, 4), (1, 21, 5), 'tablas_o'); bloque(Q, (-6, 14, 9), (1, 21, 10), 'tablas_o'); [bloque(Q, (i, 13, 0), (i + 1, 14, 4), 'tronco') for i in (-7, 1)]
    for a, b in (((-5, 14, 1), (-3, 15, 4)), ((-1, 14, 1), (0, 15, 4)), ((-4, 15, 6), (-1, 16, 8))): bloque(Q, a, b, 'cristal')
    [Q.pop((-2, 14, k), None) for k in (0, 1)]; bloque(Q, (-2, 15, 0), (-1, 16, 2), 'luminosa'); [Q.__setitem__((i, 13, 5), 'luminosa') for i in (-7, 1)]; bloque(Q, (-3, 17, 10), (-2, 18, 13), 'tronco'); bloque(Q, (-2, 17, 11), (1, 18, 13), 'diamante')
    if mansion: C.update(Q)
    voxeles(A, 'mundo', C); return A, Q


def choza(A, c=(-.7, 3.2, 0), horno=True): r = vacio('casucha', c); r.rotation_euler = (0, rad(2.5), 0); cuelga(voxeles(A, 'choza', CHOZA), r); h = vacio('horno', (c[0] + 4, c[1] + 1, 0)); horno and cuelga(voxeles(A, 'horno_m', {(0, 0, 0): 'horno'}), h); return r


def nether(suelo_=True):
    ambiente((120, 34, 32), 9, 44, (92, 44, 84), (190, 120, 130), 6, (255, 214, 190)); lona('fondo', degradado(200, 300, [(0, (58, 14, 22)), (.5, (150, 44, 34)), (.7, (236, 104, 48)), (1, (236, 104, 48))]), (0, 48, 12), 60, 70); A = Atlas(); g = np.random.default_rng(9); C = bloque({}, (-5, -6, -1), (6, 4, 0), 'infra') if suelo_ else {}
    bloque(C, (-18, 4 if suelo_ else -8, -3), (19, 40, -2), 'lava'); [bloque(C, (int(x), int(y), -2), (int(x + w), int(y + w), int(h)), 'infra') for x, y, w, h in ((-9, 8, 4, 5), (6, 7, 4, 7), (-5, 20, 5, 6), (9, 22, 6, 11), (-16, 18, 6, 12))]
    for i in range(-12, 13):
        for j in range(3, 26): h = 9 + int(1.5 * sen(i * .8) + 1.2 * cos(j * .7)); C[i, j, h] = C[i, j, h + 1] = 'luminosa' if g.random() < .02 else 'infra'
    for k in range(-2, 9): C[-5, 13, k] = 'lava'
    voxeles(A, 'mundo', C); return A


def el_fin(): C = X._fin(); A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 9), 13, (150, 84, 214), .55); return A


# De espaldas la cola se ve de canto y se lee mal: en estos planos va de lado y coleando (grados; + = a la derecha de la imagen).
COLA = {'d_64': 58, 'd_capa': -58, 'c_mansion': 80, 'f_fin': 58, 'g_choza': 58}
def colea(p, t, g):
    for b, sube, gira_ in (('cola1', 16, g + 9 * sen(t * 6)), ('cola2', 0, .45 * g + 12 * sen(t * 6 - .9))):
        R = p.data.bones[b].matrix_local.to_3x3(); q = Matrix.Rotation(rad(gira_), 3, 'Z') @ Matrix.Rotation(rad(sube), 3, 'X'); pb = p.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (R.inverted() @ q @ R).to_quaternion()


def corre(ARMA, PLANOS, argv):
    """python archivo.py SALIDA plano [--res --de --a --paso --muestras --sigue]"""
    out, n = argv[1:3]; a = argv[3:]; op = lambda k, d: int(a[a.index(k) + 1]) if k in a else d; H = op('--res', 1920); caras = os.path.join(out, 'caras'); os.makedirs(caras, exist_ok=True)
    u0, u1 = PLANOS[n]; total = round(u1 * FPS) - round(u0 * FPS); de, ha, pa = op('--de', 0), min(op('--a', total), total), op('--paso', 1); t = time.time()
    sc, cam = E.monta(ARMA[n][0], caras); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; sc.cycles.samples = op('--muestras', 4); sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
    for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers]
    rigs = {q: bpy.data.objects[x] for q, x in sc['rigs'].items()}; f = ARMA[n][1](sc, cam, rigs, u1 - u0, caras); hechos = 0
    for i in range(ha):
        ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png'); f(i / FPS); n in COLA and colea(rigs['p'], i / FPS, COLA[n])
        if i < de or (i - de) % pa or (os.path.exists(ruta) and '--sigue' in a): continue
        sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta); hechos += 1
    print(n, hechos, 'dibujos en', round(time.time() - t, 1), 's', flush=True)
