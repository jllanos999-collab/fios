"""Los lugares de la Orden: la Escalera de los Tres Mil, la Cascada del Trueno, el Muro de Invierno, la Garganta de Fuego, el Faro, el Mar de Espejo, la Arena y el Prado.
Cada funcion arma el escenario sin personajes y devuelve lo que se mueve."""
from mundo import *
CI = R.cielo


def flujo(o, i=2):
    """Valor que se suma al eje i del dibujo del material: moverlo hace correr el agua o la lava."""
    t = o.data.materials[0].node_tree; c = next(n for n in t.nodes if n.type == 'COMBXYZ'); return c.inputs[i].links[0].from_node.inputs[1]


def cortina(name, x, y, z, c, a=1., v=(2.2, .16), escala=1.3, blanco=.62, curva=0.):
    s = P.NT(name); w = pos(s, 'xyz', (v[0], 1, v[1])); q = ruido(s, w, escala, 3, .55, .6); o = s.mix(s.step(q, .44, .012), lin(c[0]), lin(c[1])); o = s.mix(s.step(q, .54, .012), o, lin(c[2])); o = s.mix(s.step(q, blanco, .010), o, lin(c[3])); transparente(s, o, a)
    X = np.linspace(*x, 25); u = np.linspace(-1, 1, 25); return objeto(name, [(p, y + curva * t * t, h) for h in z for p, t in zip(X, u)], [(i, i + 1, i + 26, i + 25) for i in range(24)], s.m, th=0, fuera=False)


def bruma(pre, L, m): return [bola(f'{pre}{i}', q[:3], q[3], m[i % len(m)]) for i, q in enumerate(L)]


def columna(name, x, y, h, r, m, z=0., rota=False):
    n = 32; q = np.arange(n) * 2 * pi / n; al = r * (1 - .07 * (np.arange(n) % 2)); V = []
    for i, (e, k) in enumerate(((0, 1.), (.5, .95), (1, .84))): V += [(x + a * k * cos(t), y + a * k * sen(t), z + .16 * r / .2 + h * e * (1 + (.10 * cos(t) if rota and i == 2 else 0))) for a, t in zip(al, q)]
    objeto(name, V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)] + [tuple(range(2 * n, 3 * n))], m, th=.10 * r); caja(name + '_b', (x, y, z + .08 * r / .2), (r * 2.5, r * 2.5, .16 * r / .2), m, .01, th=.08 * r)
    if not rota: t = z + h + .16 * r / .2; torno(name + '_c', [(r * .86, 0), (r * 1.25, .20 * r / .2)], m, (x, y, t), n=20, th=.08 * r); caja(name + '_a', (x, y, t + .26 * r / .2), (r * 2.8, r * 2.8, .13 * r / .2), m, .01, th=.08 * r)


def flores(pre, zona, n, cols, r=(.035, .075), seed=1, libre=lambda x, y: False, z=lambda x, y: 0 * x):
    g = np.random.default_rng(seed); K = [([], []) for _ in cols]; ce = ([], [])
    for _ in range(n):
        x, y = g.uniform(*zona[:2]), zona[2] + (zona[3] - zona[2]) * g.uniform() ** 1.5
        if libre(x, y): continue
        k = g.uniform(*r) * (1 + max(0, y) * .05); h = float(z(x, y)) + g.uniform(.05, .20); i = g.integers(len(cols)); V, F = K[i]; n_ = np.array([g.uniform(-.4, .4), -1, g.uniform(.5, 1.3)]); n_ /= np.linalg.norm(n_); a = np.cross(n_, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(a, n_); c = np.array([x, y, h]); t0 = g.uniform(0, 1.2)
        for j in range(5): t = t0 + j * 2 * pi / 5; u = cos(t) * a + sen(t) * b; w = -sen(t) * a + cos(t) * b; s = len(V); V += [c, c + (u * .55 + w * .40) * k, c + (u * 1.0 + w * .22) * k, c + (u * 1.0 - w * .22) * k, c + (u * .55 - w * .40) * k]; F.append((s, s + 1, s + 2, s + 3, s + 4))
        V, F = ce; s = len(V); V += [c + n_ * .006 + (cos(t) * a + sen(t) * b) * k * .26 for t in np.arange(6) * pi / 3]; F.append(tuple(range(s, s + 6)))
    for i, ((V, F), c) in enumerate(zip(K, cols)):
        if V: objeto(f'{pre}{i}', V, F, M(f'{pre}{i}', c, tono=False), th=0, fuera=False)
    objeto(pre + 'c', *ce, M(pre + 'c', (250, 196, 70), tono=False), th=0, fuera=False)


def rayo2d(name, y, pts, col, a=1.): s = P.NT(name); transparente(s, lin(col), a); return objeto(name, [(u, y, v) for u, v in pts], [tuple(range(len(pts)))], s.m, th=0, fuera=False)


def faro_t(pre, x, y, z, k, m, tj, lz, os_):
    """Torre-observatorio: fuste, balcon, linterna de estrella y cupula."""
    torno(pre + 'f', [(.62 * k, 0), (.50 * k, 1.2 * k), (.44 * k, 2.6 * k)], m, (x, y, z), n=20, th=.02 * k); torno(pre + 'b', [(.44 * k, 0), (.66 * k, .10 * k), (.66 * k, .22 * k)], m, (x, y, z + 2.6 * k), n=20, th=.02 * k); torno(pre + 'l', [(.34 * k, 0), (.34 * k, .56 * k)], lz, (x, y, z + 2.82 * k), n=16, th=.01 * k); torno(pre + 'c', [(.56 * k, 0), (.46 * k, .26 * k), (.22 * k, .46 * k), (.001, .56 * k)], tj, (x, y, z + 3.36 * k), n=20, th=.02 * k)
    [caja(f'{pre}v{i}', (x, y - (.56 - .06 * i) * k, z + (.7 + .85 * i) * k), (.18 * k, .10 * k, .34 * k), os_, .01, th=.01 * k) for i in range(2)]


# ---------- la Escalera de los Tres Mil ----------
HU, AL = .36, .19                                               # huella y alto de cada escalon
esc_z = lambda x: AL * math.floor((x + HU / 2) / HU)
def escalera(noche=False):
    if noche: ambiente((92, 96, 176), 16, 90, (78, 72, 150), (150, 148, 214), 9, (206, 214, 250)); CI([(0, (12, 14, 54)), (.45, (36, 40, 112)), (.70, (112, 104, 176)), (1, (150, 136, 200))], extra=lambda im: puntos_(im, 260))
    else: ambiente((196, 224, 244), 16, 90, (112, 98, 168), (206, 194, 214), 9, (255, 250, 240)); CI([(0, (32, 104, 204)), (.45, (86, 170, 236)), (.68, (196, 232, 248)), (1, (214, 240, 248))], ((.30, .44, .22), (.72, .52, .24), (.44, .62, .18)))
    agua('mar', (-60, 60), (8, 66), -9, ((34, 104, 176), (54, 134, 196), (92, 176, 214), (240, 252, 255)) if not noche else ((20, 34, 96), (30, 50, 120), (60, 84, 160), (190, 200, 240)), 1., (.35, 1.2), .5, .68)
    ro = M('roca_s', manchas((224, 196, 164), (196, 160, 142), .5, .52, (1, 1, 1.8), (.55, .018), (240, 218, 184))); ma = M('marmol', (246, 240, 226)); os_ = M('hueco', (92, 82, 128)); tj = M('teja', (64, 96, 168)); lz = luz('linterna', (255, 236, 150))
    for i, (x, z, rr, h) in enumerate(((5.6, -8.5, 9, 6.2), (6.6, -3.6, 6.4, 5.0), (5.4, .2, 4.4, 3.8), (6.4, 3.0, 3., 3.2))): roca(f'col{i}', (x, 30 + i * .8, z + h * .3), (rr, 5, h), ro, 40 + i, 30, .05)
    [faro_t(f't{i}', x, y, z, k, ma, tj, lz, os_) for i, (x, y, z, k) in enumerate(((2.6, 24.4, -2.6, .72), (6.0, 25.0, -.3, .74), (3.8, 26.0, 2.1, .70), (5.9, 28.0, 6.2, 1.25)))]
    es = M('escal', manchas((236, 224, 206), (218, 202, 190), .9, .5)); [caja(f'e{i}', (i * HU, .35, i * AL - .45), (HU, 2.6, .9), es, .012, th=.012) for i in range(-16, 60)]


def puntos_(im, n, y1=.7, seed=4):
    d = ImageDraw.Draw(im); g = np.random.default_rng(seed); W, H = im.size
    for _ in range(n): x, y, r = g.uniform(0, W), g.uniform(0, H * y1), g.choice([1.2, 1.6, 2.2, 3.4], p=[.4, .3, .2, .1]); d.ellipse([x - r, y - r, x + r, y + r], fill=(236, 240, 255, 255))


# ---------- la Cascada del Trueno ----------
def cascada():
    ambiente((206, 236, 226), 12, 46, (76, 96, 150), (168, 196, 206), 7, (244, 255, 250)); CI([(0, (70, 150, 190)), (.45, (150, 206, 214)), (.7, (234, 246, 226)), (1, (234, 246, 226))], ((.30, .50, .24), (.72, .46, .22)), y=60)
    r = M('roca_z', manchas((150, 158, 164), (118, 126, 146), .8, .5, (1, 1, 1.5), (.8, .016), (122, 164, 108))); [roca(f'pz{i}', c, k, r, 60 + i, 34, .03) for i, (c, k) in enumerate((((-4.3, 6.4, 4.0), (2.7, 2.4, 8.5)), ((4.4, 6.6, 3.6), (2.8, 2.4, 7.6)), ((0, 8.8, 5.4), (4.5, 2, 5.6))))]
    c = ((70, 150, 200), (118, 192, 222), (176, 226, 240), (250, 255, 255)); K = [cortina('cas', (-1.9, 1.9), 4.6, (-.3, 10.6), c, 1., (2.4, .14), 1.2, .60, .5), cortina('cas2', (-1.45, 1.35), 4.2, (-.3, 10.4), c, .45, (3.4, .20), 1.4, .58, .5), cortina('cho', (-.62, .62), .95, (.3, 9.5), c, .95, (4.2, .22), 1.5, .56), cortina('cho2', (-.40, .40), .10, (1.86, 9.5), c, .80, (5., .22), 1.7, .55)]
    ag = agua('poza', (-8, 8), (-9, 8), -.10, ((58, 150, 176), (86, 184, 200), (140, 220, 222), (245, 255, 252)), .90, (.8, .6), 1.0, .66); suelo('lecho', (-8, 8), (-9, 9), -.8, M('lecho', (60, 120, 140)), 1); es = luz('esp', (248, 255, 254)); lz = luz('esp2', (206, 238, 244)); g = np.random.default_rng(6)
    B = bruma('br', [(g.uniform(-2.2, 2.2), 3.6 + g.uniform(-.3, .3), g.uniform(-.1, .75) * .9, g.uniform(.25, .55)) for _ in range(26)], [es, lz]) + bruma('bs', [(.85 * cos(t), .85 + .2 * sen(t), .15 + .1 * (i % 2), .16 + .06 * (i % 3)) for i, t in enumerate(np.linspace(-.6, pi + .6, 13))], [es, lz]); [roca(f'rz{i}', q[:3], (q[3], q[3] * .8, q[3] * .6), r, 83 + i, 30, .014) for i, q in enumerate(((0, .55, -.02, .85), (-1.9, 1.4, 0, .55), (2.1, .9, 0, .6), (-.85, -1.5, -.06, .5), (1.5, -1.3, -.08, .34)))]
    for q, h in (('rz0', .36), ('rz3', .20)):
        for v in bpy.data.objects[q].data.vertices: v.co.z = min(v.co.z, h)
    [ondas(f'oz{i}', (x, y, -.085), (k, k * 1.25), es, .03, .8) for i, (x, y, k) in enumerate(((0, .55, .98), (-1.9, 1.4, .64), (2.1, .9, .7), (-.85, -1.5, .56), (1.5, -1.3, .38)))]; pi_ = R.copas(((64, 128, 92), (46, 104, 84)), ((86, 148, 98), (62, 120, 88))); [R.arbol(i, x, y, k, pi_, R.tronco()[0], z) for i, (x, y, z, k) in enumerate(((-2.5, 5.2, 3.6, .5), (2.7, 5.0, 3.3, .55), (-3.0, 4.6, .3, .7), (3.1, 4.2, .2, .7)))]
    sal = [bola(f'sal{i}', (0, 0, 0), .05 + .04 * (i % 3), es if i % 2 else lz) for i in range(18)]; got = [bola(f'gz{i}', (0, 0, -9), .016 + .012 * (i % 3), es, .002, 1.3, 8) for i in range(34)]; F = [flujo(o) for o in K]; fa = flujo(ag, 1); b0 = [o.location.copy() for o in B]
    def mueve(t, cab=(0, .45, 2.2), k=1.):
        """Hace caer el agua; cab = donde pega; k = 0 la deja pasar de largo."""
        for i, f in enumerate(F): f.default_value = (1.5 + .25 * i) * t
        fa.default_value = -.35 * t
        K[3].location = (cab[0], 0, cab[2] - 1.86)
        for i, (o, c0) in enumerate(zip(B, b0)): o.scale = (1 + .16 * sen(t * 11 + i * 2.1),) * 3; o.location = c0 + Vector((0, 0, .05 * sen(t * 9 + i)))
        for i, o in enumerate(sal): u = (t * 2.6 + i * .618) % 1; a = pi * ((i * .381) % 1); o.location = (cab[0] + (.10 + .75 * u) * cos(a), cab[1] - .12, cab[2] + .05 + .30 * sen(a) * u - .75 * u * u); o.scale = ((1.3 - u) * k + 1e-3,) * 3
        for i, o in enumerate(got): u = (t * 1.5 + i * .618) % 1; a = 2 * pi * ((i * .381) % 1); o.location = (cab[0] + (.3 + 1.3 * u) * cos(a), cab[1] - .3 * abs(sen(a)), cab[2] - .1 + .9 * u - 2.6 * u * u)
    mueve.K = K; return mueve


# ---------- el Muro de Invierno ----------
def invierno(frente=False):
    ambiente((158, 200, 236), 10, 60, (92, 104, 182), (174, 190, 230), 7, (222, 236, 255))
    def aurora(im):
        puntos_(im, 200, .6)
        for k, (c, y0) in enumerate((((120, 255, 206), 620), ((150, 200, 255), 760), ((206, 160, 255), 540))):
            o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o)
            for x in range(0, im.width, 7): y = y0 + 90 * sen(x / 190 + k * 2) + 40 * sen(x / 71 + k); [d.rectangle([x, y - 36 * j, x + 7, y - 36 * (j - 1)], fill=(*c, max(0, 120 - 15 * j))) for j in range(1, 9)]
            im.alpha_composite(o)
    CI([(0, (14, 26, 78)), (.45, (34, 70, 140)), (.7, (120, 172, 220)), (1, (150, 196, 232))], extra=aurora); lona('msi', sierra(1400, 400, [(0, .5), (.2, .8), (.4, .4), (.6, .7), (.8, .9), (1, .5)], ((206, 226, 246), (136, 164, 212)), 3), (0, 50, 4), 52, 14)
    suelo('nieve', (-24, 24), (-9, 50), 0, M('nieve', manchas((240, 248, 255), (214, 230, 250), .5, .5, (1, .4, 1))), 90, lambda x, y: .10 * np.sin(x * .8 + 1) * np.sin(y * .6) * np.clip((np.hypot(x, y) - 1.4) / 3, 0, 1))
    s = P.NT('hielo'); v = pos(s, 'xyz', (1, 1, .35)); q = ruido(s, v, 1.1, 3, .5, .9); o = s.mix(s.step(q, .42, .012), lin((74, 142, 214)), lin((118, 188, 236))); o = s.mix(s.step(q, .55, .012), o, lin((170, 222, 248))); o = s.mix(s.step(q, .64, .010), o, lin((232, 250, 255))); e = s.n('ShaderNodeEmission'); u = s.n('ShaderNodeOutputMaterial'); s.l(o, e.inputs[0]); s.l(e.outputs[0], u.inputs[0]); hi = s.m; h2 = M('hielo_c', manchas((150, 208, 244), (108, 170, 228), 1.2, .5, (1, 1, .5), None, (222, 244, 255))); g = np.random.default_rng(5)
    if frente: Rm, p0, B = np.eye(3), np.array([0, 1.4, 0]), ((-1.02, 0, 2.0, 9.6), (1.02, .02, 2.0, 10.4), (-3.1, .15, 2.1, 7.4), (3.1, .12, 2.1, 8.2), (-5.2, .3, 2.1, 6.0), (5.2, .3, 2.1, 6.6))
    else: Rm, p0, B = giro((0, 0, 1), -56), np.array([.36, -.36, 0]), ((-.15, 0, 2.2, 7.4), (2.05, .10, 2.2, 8.4), (-2.3, .12, 2.1, 6.4), (-4.4, .02, 2.1, 5.2), (-6.5, .2, 2.1, 4.4))
    ax, n = Rm @ np.array([1., 0, 0]), Rm @ np.array([0, -1., 0]); mu = [caja(f'mu{i}', p0 + ax * a - n * (.8 + b) + [0, 0, h / 2 - .2], (w, 1.6, h), hi, .10, Rm, .02) for i, (a, b, w, h) in enumerate(B)]
    for i in range(15): a = (g.uniform(-6, -1.1) if i < 11 else g.uniform(.5, 1.4)) if not frente else g.uniform(1.3, 4) * (1 if i % 2 else -1); k = g.uniform(.14, .40) * (1 if i < 11 else .6); torno(f'ca{i}', [(k * .55, -.1), (k * .5, k * .9), (.01, k * 2.6)], h2, p0 + ax * a + n * .12, n * g.uniform(.1, .4) + ax * g.uniform(-.3, .3) + [0, 0, 1], 6, False, .012)
    co = M('copo', (255, 255, 255), tono=False, niebla=False); cp = [bola(f'cp{i}', (0, 0, 0), .010 + .004 * (i % 4), co, 0, 1, 7) for i in range(80)]; f0 = [g.uniform(size=3) for _ in cp]
    def nieva(t, c=(0, 0, 0)):
        for o, q in zip(cp, f0): o.location = (c[0] - 2.8 + 5.6 * ((q[0] + .05 * t + .02 * sen(t + q[1] * 9)) % 1), c[1] - 3 + 6 * q[1], 4.8 * ((q[2] - t * (.16 + .1 * q[0])) % 1))
    nieva.ax, nieva.n, nieva.p0, nieva.mu, nieva.h2 = ax, n, p0, mu, h2; return nieva


# ---------- la Garganta de Fuego ----------
PASOS = [(0, -1.2), (.55, 1.1), (-.35, 3.2), (.5, 5.4), (-.4, 7.6), (.3, 9.8)]
def fuego():
    ambiente((206, 84, 52), 10, 60, (104, 50, 96), (196, 120, 136), 7, (255, 226, 200))
    CI([(0, (54, 16, 40)), (.40, (138, 36, 42)), (.65, (238, 112, 52)), (1, (252, 170, 84))], ((.30, .36, .34), (.74, .40, .34), (.5, .30, .3)), ((170, 74, 66), (120, 44, 58), (76, 26, 50)), seed=7)
    s = P.NT('lava'); q = ruido(s, pos(s, 'xyz', (1, .5, .4)), 1.3, 2.5, .5, 1.2); transparente(s, s.mix(s.step(q, .60, .012), s.mix(s.step(q, .48, .012), lin((214, 48, 22)), lin((255, 126, 30))), lin((255, 226, 112))), 1.); lava = s.m; la = suelo('lava', (-40, 40), (-9, 60), -.16, lava, 1)
    ro = M('roca_v', manchas((104, 74, 88), (74, 50, 72), .8, .5, (1, 1, 1.4), (.8, .018), (138, 96, 98))); torno('volcan', [(17, -1), (11, 4), (6.4, 10), (3.0, 16), (2.3, 16.2)], ro, (-2.5, 46, 0), n=22, suave=False, th=.08); torno('crat', [(2.4, 0), (2.1, .5), (1.0, 1.6)], luz('crat', (255, 170, 60)), (-2.5, 45.6, 16), n=16, th=0); halo('crh', (-2.5, 40, 16.8), 7, (255, 150, 50), .75)
    g = np.random.default_rng(8); bruma('hu', [(-2.5 + g.normal() * (1 + .32 * i), 47 + .2 * i, 18 + i * .85, 1.7 + .22 * i) for i in range(16)], [M('humo1', (112, 48, 60), tono=False, niebla=False), M('humo2', (150, 66, 62), tono=False, niebla=False)])
    PI = []
    for i, (x, y) in enumerate(PASOS):
        o = roca(f'paso{i}', (0, 0, -.22), (.86, .72, .42), ro, 31 + i, 40, .02, .012); o.location = (x, y, 0); PI.append(o)
        for v in o.data.vertices: v.co.z = min(v.co.z, .06)
    [roca(f'rv{i}', q[:3], (q[3], q[3] * .8, q[3] * q[4]), ro, 90 + i, 24, .016) for i, q in enumerate(((-3.4, 4.2, .3, .9, 2.4), (3.6, 5.0, .3, 1.0, 3.0), (-2.6, -1.2, -.1, .4, .8), (2.6, -.9, -.1, .36, .9), (-4.6, 9, .5, 1.4, 3.2), (5.4, 11, .5, 1.6, 3.4)))]
    ch = luz('chispa', (255, 214, 110)); C = [bola(f'chi{i}', (0, 0, 0), .008 + .004 * (i % 4), ch, 0, 1.4, 7) for i in range(60)]; f0 = [g.uniform(size=3) for _ in C]; fl = flujo(la, 1); ca = [halo(f'cal{i}', (x, y + 1.0, .1), 1.7, (255, 170, 70), .45) for i, (x, y) in enumerate(PASOS)]
    def arde(t, c=(0, 0)):
        fl.default_value = -.22 * t
        for o, q in zip(C, f0): o.location = (c[0] - 2.6 + 5.2 * ((q[0] + .04 * sen(t * 2 + q[1] * 20)) % 1), c[1] - 2 + 6 * q[1], 4.8 * ((q[2] + t * (.22 + .2 * q[0])) % 1))
    arde.P = PI; return arde


# ---------- el Faro de la Ultima Luz ----------
def faro():
    ambiente((206, 214, 236), 12, 60, (104, 96, 168), (190, 184, 216), 8, (246, 244, 255)); CI([(0, (54, 96, 176)), (.42, (118, 162, 218)), (.66, (232, 220, 226)), (1, (246, 230, 222))], ((.28, .60, .26), (.74, .63, .28), (.5, .68, .26)))
    lona('hi1', sierra(1600, 900, [(0, .5), (.14, .82), (.30, .52), (.46, .62), (.62, .96), (.80, .60), (.92, .78), (1, .55)], ((244, 246, 255), (164, 172, 216)), 5, rug=.03), (0, 60, 10), 62, 30); lona('hi2', sierra(1600, 600, [(0, .8), (.2, .5), (.4, .28), (.6, .34), (.8, .6), (1, .9)], ((196, 194, 218), (132, 128, 180)), 8, rug=.03), (0, 44, 3.5), 46, 14)
    g = np.random.default_rng(3); bruma('nu', [(g.uniform(-9, 9), g.uniform(12, 24), g.uniform(-1.6, .1), g.uniform(.8, 1.8)) for _ in range(46)], [M('nu1', (250, 246, 252), tono=False), M('nu2', (222, 222, 242), tono=False)])
    ro = M('roca_j', manchas((188, 172, 178), (152, 136, 156), .7, .5, (1, 1, 1.5), (.7, .016), (212, 198, 194))); ri = roca('risco', (0, .6, -1.45), (5.4, 3.8, 2.9), ro, 12, 60, .02, .008)
    for v in ri.data.vertices: v.co.z = min(v.co.z, 0)
    roca('ptorre', (1.0, 11.2, -.6), (3.2, 2.2, 2.7), ro, 15, 40, .03); faro_t('fa', 1.0, 11.2, .6, 1.9, M('pared_j', manchas((244, 236, 222), (226, 212, 204), 1, .5)), M('teja_j', (64, 96, 168)), luz('linterna', (255, 236, 150)), M('hueco_j', (74, 58, 92))); halo('fah', (1.0, 10.0, 6.6), 3.2, (255, 232, 150), .75)


# ---------- el Mar de Espejo ----------
def espejo():
    ambiente((30, 24, 84), 8, 60, (96, 78, 160), (190, 168, 214), 5, (255, 246, 232))
    im = degradado(1400, 1800, [(0, (8, 8, 34)), (.45, (28, 22, 78)), (.72, (70, 44, 128)), (1, (30, 20, 76))]); g = np.random.default_rng(12); neb = np.asarray(im).astype(float)[..., :3]; Y, X = np.mgrid[0:1800, 0:1400]
    for _ in range(70): t = g.uniform(-1, 1); x, y = 700 + t * 760, 760 - t * 420 + g.normal() * 110; r = g.uniform(60, 190); c = np.array([(255, 150, 190), (120, 150, 255), (255, 206, 140), (180, 110, 230)][g.integers(4)]); k = np.exp(-((X - x)**2 + (Y - y)**2) / r**2) * .16; neb = neb * (1 - k[..., None]) + c * k[..., None]
    im = Image.fromarray(np.dstack([neb, np.full(X.shape, 255)]).astype(np.uint8)); puntos_(im, 420, 1.); lona('cielo', im, (0, 40, 9.2), 31, 40)
    a = agua('espejo', (-30, 30), (-9, 40), 0, ((22, 18, 72), (40, 30, 104), (96, 70, 160), (150, 226, 255)), 1., (.5, 1.6), .6, .70); an = [ondas(f'on{i}', (0, .2, .006), (.9,), luz('anillo', (150, 226, 255)), .025, 1.) for i in range(4)]; f = flujo(a, 1)
    def mueve(t):
        f.default_value = -.2 * t
        for i, o in enumerate(an): u = (t * .35 + i / 4) % 1; o.scale = (.4 + 2.6 * u, .4 + 2.6 * u, 1); o.hide_render = u > .95
    return mueve


# ---------- la Arena del Ultimo Pie ----------
def arena():
    ambiente((250, 226, 184), 14, 60, (118, 92, 158), (212, 184, 200), 9, (255, 248, 234)); CI([(0, (40, 118, 206)), (.45, (108, 184, 232)), (.72, (244, 238, 214)), (1, (244, 238, 214))], ((.30, .46, .22), (.70, .42, .24), (.5, .56, .2)))
    suelo('arena', (-16, 16), (-9, 16), 0, M('arena', manchas((240, 210, 158), (224, 188, 138), .7, .5, (1, .6, 1))), 1); pi_ = M('grada', manchas((234, 214, 180), (214, 188, 160), .5, .5)); cx, cy = 0, 4.
    for i in range(7): q = np.linspace(rad(-20), rad(200), 60); r0, h = 9 + i * 1.05, 1.5 + i * .62; objeto(f'gr{i}', [(cx + r * cos(t), cy + r * sen(t), z) for t in q for r, z in ((r0, h - (1.5 if i == 0 else .62)), (r0, h), (r0 + 1.05, h))], [(3 * j + k, 3 * j + k + 1, 3 * j + k + 4, 3 * j + k + 3) for j in range(59) for k in (0, 1)], pi_, th=0)
    ma = M('marmol', (248, 240, 222)); [columna(f'co{i}', cx + 16.8 * cos(t), cy + 16.8 * sen(t), 3.8, .42, ma, 5.2, rota=i in (3, 8)) for i, t in enumerate(np.linspace(rad(25), rad(155), 12))]; g = np.random.default_rng(4); pb = [M(f'pub{i}', c, tono=False) for i, c in enumerate(((150, 96, 118), (178, 124, 122), (120, 88, 134)))]; Pu = []
    for i in range(110):
        k = g.integers(1, 7); t = rad(g.uniform(25, 155)); r = 9 + k * 1.05 + .5; m = pb[i % 3]; a = torno(f'pu{i}', [(.24, 0), (.20, .5), (.10, .62)], m, (0, 0, 0), n=8, th=0); b = bola(f'pc{i}', (0, 0, .74), .15, m, 0, 1.1, 8)
        for o in (a, b): o.location = (cx + r * cos(t), cy + r * sen(t), 1.5 + k * .62); Pu.append((o, o.location.z, g.uniform(0, 6)))
    def animo(t, k=1.):
        for o, z, f in Pu: o.location.z = z + .16 * k * abs(sen(t * 6 + round(f)))
    return animo


# ---------- el Prado ----------
def prado():
    ambiente((96, 100, 190), 12, 70, (84, 78, 160), (160, 158, 222), 8, (222, 226, 255)); cielo_noche(); al = lambda x, y: (.16 * np.sin(x * .5 + 1) * np.sin(y * .35) + .010 * np.clip(y - 4, 0, 40)**1.4) * np.clip((np.hypot(x, y) - 1.8) / 4, 0, 1)
    suelo('pasto', (-26, 26), (-9, 50), -.012, M('pasto', manchas((74, 132, 146), (58, 108, 136), .55, .5, (1, .45, 1), None, (98, 160, 160))), 70, al); ms = [M(f'h{i}', c, tono=False) for i, c in enumerate(((56, 112, 130), (110, 176, 160), (78, 140, 146)))]; hierba('mata', (-7, 7, -4, 14), 1000, ms, (.08, .22), 2, lambda x, y: abs(x) < 1.4 and -2.2 < y < 1.4, al); hierba('corta', (-2, 2, -2.6, 1.8), 220, ms, (.03, .08), 5, z=al)
    flores('flor', (-8, 8, -4.2, 22), 2200, ((236, 240, 255), (226, 176, 226), (250, 232, 170), (170, 176, 246)), libre=lambda x, y: abs(x) < 1.2 and -2.0 < y < 1.0, z=al); return al
