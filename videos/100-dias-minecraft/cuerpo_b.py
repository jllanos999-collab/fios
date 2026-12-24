"""Semanas 7 y 9: python cuerpo_b.py SALIDA plano [opciones de base_mc.corre]"""
from base_mc import *

# ================= semana 7: la mochila =================
COFRE = con(X.HOMBRO, D(brazo_L=(.40, -.15, -1), brazo_R=(-.40, -.15, -1), antebrazo_L=(-.12, -1, -.12), antebrazo_R=(.12, -1, -.12), mano_L=(-.3, -1, .1), mano_R=(.3, -1, .1), muslo_L=(.24, -.30, -1), pierna_L=(.05, .30, -1), muslo_R=(-.24, -.30, -1), pierna_R=(-.05, .30, -1)), {'torso': ((1, 0, 0), -8), 'cabeza': ((1, 0, 0), 4)}, root=(0, 0, -.05), curl=(.3, .3))
def s_d_bolsa(act):
    A = prado(); voxeles(A, 'monton', {(i, j, k): 'oro' for i in range(3) for j in range(3) for k in range(5) if i + k < 6 and j + k < 6}, .62, (.62, 2.2, 0)); [cubo(A, f'or{i:02d}', 'oro', .55) for i in range(8)]; cubo(A, 'cofre', 'cofre', .50); steve(A, (0, 0), -4, sonrie=True); act('p', (-1.05, .5), 16, COFRE, 'dolor'); polvo(6, (255, 236, 150), .10, 2, .95); return (0, -7, 1), (0, 0, 1.5), 34


def d_bolsa(sc, cam, r, d, tex):
    p = r['p']; S = St(); L = lista('or'); a = capta(p, COFRE); b = capta(p, con(COFRE, rot={'torso': ((1, 0, 0), -8), 'cabeza': [((0, 0, 1), 26), ((1, 0, 0), -4)]})); ta = en('d1', 'steve', 'd_bolsa'); PER = .20; VUE = .52; pl = sorted(obs('pol2_'), key=lambda o: o.name)
    def f(t):
        P.set_face('dolor' if t < ta + .5 else 'susto', tex); mezcla(p, a, b, sua(t, ta + .2, ta + .5)); pone(p, -1.05 + .012 * sen(t * 70), .5, 0, 16 + 3 * sen(t * 4)); bpy.context.view_layer.update(); c1, _ = E.en_mano(p, 'L'); c2, _ = E.en_mano(p, 'R'); q = (c1 + c2) / 2; o = ob('cofre'); o.location = (q[0], q[1] - .06, q[2] + .20); o.rotation_euler = (0, rad(3 * sen(t * 8)), rad(16))
        S.en(0, 0, 0, -4); S.bra('d', 26 + 4 * sen(t * 10), 16); S.bra('i', 4, 4); S.cab(8 * sen(t * 4.2), 6 * sen(t * 8.4)); u = t - .75; n = int(u / PER)
        for i, o in enumerate(L):
            m = n - (n - i) % len(L); w = (u - m * PER) / VUE
            if u < 0 or m < 0 or not 0 <= w < 1 or m * PER > d - 1.0: ver(o, False)
            else: guarda_en(o, w, 0, 1, (1.2, 1.9, 2.9 if m % 2 else 2.2), S.bolsa(), 1., .9, .8)
        w = (u - VUE) % PER if VUE < u < d - .75 else -1; sopla(pl, w, tuple(S.bolsa()), .5, .2, max(0, n)); k = sua(t, 0, d); camara(cam, mz((.5, -7.6, .85), (-.1, -6.9, 1.15), k), mz((-.12, 0, 1.75), (-.12, 0, 1.65), k), 34, 3 - 4 * k)
    return f


CAPAS = (.35, .62, .89, 1.16); CHUPA = 2.62
def s_d_64(act):
    A = prado(); m = vacio('monte'); [cuelga(voxeles(A, f'piso{k}_m', {(i, j, 0): 'oro' for i in range(4) for j in range(4)}, 1., (-2, -2, k)), vacio(f'piso{k}', (0, 0, 0), m)) for k in range(4)]; polvo(14, (250, 240, 200), .5, 1, .75); polvo(8, (255, 236, 150), .22, 2, .95); steve(A, (-.75, -1.2), 14, sonrie=True); act('p', (.9, -1.1), 176, X.MIEDO, 'susto'); return (0, -9, 1), (0, 0, 2), 34


def d_64(sc, cam, r, d, tex):
    p = r['p']; S = St(); m = ob('monte'); a = capta(p, con(X.HOMBRO, rot={'cabeza': ((1, 0, 0), -16)})); b = capta(p, con(X.MIEDO, rot={'cabeza': ((1, 0, 0), -22)})); L = sorted(obs('pol1_'), key=lambda o: o.name); L2 = sorted(obs('pol2_'), key=lambda o: o.name); e = capta(p, con(X.HOMBRO, rot={'cabeza': ((0, 0, 1), -10)}))
    def f(t):
        P.set_face('susto', tex); g = 0; y = sua(t, CHUPA + .45, CHUPA + .7); mezcla(p, a, b, rebote(t, .4, .6) if t > .4 else 0) if y == 0 else mezcla(p, b, e, y); pone(p, .9, -1.1 - .1 * sua(t, .4, .6), .10 * sum(max(0, sen(pi * min(1, max(0, (t - q) / .2)))) for q in CAPAS), 176 - 150 * y)
        for k, q in enumerate(CAPAS): o = ob(f'piso{k}'); v = entra(t, q - .24, q, 2); w = amort(t, q, 12, 34); g += w; ver(o, v > 0 and t < CHUPA + .45); o.location = (0, 0, 9 * (1 - v)); o.scale = (1 + .02 * w, 1 + .02 * w, 1 - .05 * w)
        k = entra(t, CHUPA, CHUPA + .45, 1.7); S.en(-.75, -1.2, 0, 14); S.bra('d', 34 * sua(t, CHUPA - .3, CHUPA) * (1 - sua(t, CHUPA + .6, CHUPA + .75)), 14); S.bra('i', 4 * sen(t * 4), 5); S.cab(16 * sua(t, CHUPA + .5, CHUPA + .7), -4); q = S.bolsa(); m.location = mz((.1, 1.6, 0), q, k); m.scale = (max(.012, 1 - k),) * 3; m.rotation_euler = (0, 0, rad(12 + 220 * k * k)); u = max([x for x in CAPAS if x <= t], default=-9); sopla(L, t - u, (0, -.6, .2), 2.6, .5, int(u * 9) % 50); sopla(L2, t - CHUPA - .45, tuple(q), .8, .35, 5)
        s = .06 * g + .05 * amort(t, CHUPA + .45, 12, 40); z = sua(t, 0, 1.4); y = sua(t, CHUPA - .05, CHUPA + .5); camara(cam, mz(mz((.9, -8.6, .5), (.2, -10.0, .75), z), (.05, -8.4, 1.1), y), mz(mz((0, 0, 1.9), (0, 0, 2.55 + s), z), (.08, 0, 1.6 + s), y), 34, 4 - 5 * z)
    return f


SALTA = 4.42; TIERRA = 4.88
def s_d_torres(act): r = s1(act); act('p', (1.45, -.25), -12, X.HOMBRO, 'chill'); polvo(12, (236, 232, 200), .34, 3, .8); return r


def d_torres(sc, cam, r, d, tex):
    p = r['p']; S = St(); G = ob('pila'); c = Vector((-.05, 0, 2.04)); U = en('d2', 'seis', 'd_torres'); a = capta(p, X.HOMBRO); b = capta(p, con(X.MIEDO, rot={'cabeza': [((0, 0, 1), -20), ((1, 0, 0), -18)]})); L, L2 = sorted(obs('pol3_'), key=lambda o: o.name), sorted(obs('pol2_'), key=lambda o: o.name); [setattr(ob(f'cae{i}'), 'location', -c) for i in range(6)]; esconde(obs('pol1_'))
    def f(t):
        g = amort(t, TIERRA, 9, 30); h = .62 * sen(pi * min(1, max(0, (t - SALTA) / (TIERRA - SALTA)))); ag = sua(t, SALTA - .25, SALTA) * (t < SALTA); S.en(0, 0, h, -6); S.r.scale = (1 + .05 * g + .05 * ag, 1 + .05 * g, 1 - .09 * g - .09 * ag); k = sua(t, U - .25, U); S.bra('d', 26 + 152 * k + (10 * sen(t * 12) if t < U - .3 else 0), 0); S.bra('i', 6 + 40 * h, 8 + 30 * h); S.cab(10 * sen(t * 2.4) * (t < U), -18 * sua(t, U, U + .3) + 18 * sua(t, 3.6, 3.9))
        z = rebote(t, U - .02, U + .32, 1.3) if t > U - .02 else 0; G.scale = (max(.012, z),) * 3; G.location = mz(S.bolsa(), c + Vector((0, 0, h * 1.12 - .09 * g - .12 * ag)), sua(t, U - .10, U + .14)); G.rotation_euler = (rad(2.0 * g), rad(2.4 * g + 1.2 * sen(t * 3) * z), rad(140 * (1 - sua(t, U - .05, U + .32)))); [ver(o, t > U - .02) for o in G.children]; sopla(L2, t - U, tuple(c), .9, .4, 4)
        u = t - TIERRA; hp = .75 * max(0, sen(pi * min(1, max(0, u / .42)))); P.set_face('chill' if t < U + .1 else 'susto', tex); mezcla(p, a, b, rebote(t, U + .1, U + .35) if t > U + .1 else 0); pone(p, 1.45, -.25, hp, -12 + 14 * hp); sopla(L, u, (0, -.4, .06), 2.6, .6, 7); s = .10 * g; w = sua(t, U - .25, U + .5); y = sua(t, 3.9, d); camara(cam, mz(mz((-.5, -4.4, 1.35), (.55, -12.6, 1.2), w), (.45, -11.2, 1.0), y), mz(mz((0, 0, 1.55), (.35, 0, 3.15), w), (.42, 0, 2.95 + s), y), 34, -4 + 5 * w)
    return f


def s_d_capa(act):
    A = prado(); steve(A, (-.75, 0), 176, sonrie=True); act('p', (.72, 0), 184, X.HOMBRO, 'chill'); nx, ny = 9, 13; V = [(0, 0, 0)] * (nx * ny); F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]; g = np.array([(i / (nx - 1) - .5, 0, -j / (ny - 1)) for j in range(ny) for i in range(nx)]); objeto('capa', g, F, M('capa', (212, 40, 44), niebla=False), suave=True, th=.05, fuera=False); halo('destello', (0, 0, 0), 1.6, (255, 250, 220), .95); return (0, -7, 1), (0, 0, 2), 34


def d_capa(sc, cam, r, d, tex):
    p = r['p']; S = St(); o = ob('capa'); V = np.zeros((len(o.data.vertices), 3), np.float32); o.data.vertices.foreach_get('co', V.ravel()); X0 = V.copy(); a = capta(p, con(X.HOMBRO, rot={'cabeza': ((1, 0, 0), -14)})); b = capta(p, con(VALIENTE, D(brazo_R=(.0, 0, 1)), {'cabeza': ((1, 0, 0), -14)}) if False else con(X.HOMBRO, D(brazo_L=(.75, -.1, .75), antebrazo_L=(.1, -.15, 1), mano_L=(.05, -.2, 1)), {'cabeza': ((1, 0, 0), -16)}, curl=(.05, .6))); de = ob('destello'); Z = 2.35
    def f(t):
        P.set_face('chill', tex); mezcla(p, a, b, rebote(t, 1.0, 1.25) if t > 1 else 0); pone(p, .72, 0, 0, 184 + 5 * sen(t * 11) * (t > 1.2)); S.en(-.75, 0, 0, 176); S.bra('d', 4, 4); S.bra('i', 0, 5 + (150 + 12 * sen(t * 11)) * sua(t, 1.3, 1.55)); S.cab(0, -14); k = sua(t, 0, Z)**1.2
        x = X0.copy(); q = -x[:, 2]; an = 1.0 + .8 * q; x[:, 0] = X0[:, 0] * an * 1.5 + .22 * q * np.sin(q * 5 - t * 11); x[:, 1] = .55 * q * np.sin(X0[:, 0] * 4 + t * 9 - q * 5) - .45 * q; x[:, 2] = -q * 1.9 + .22 * q * np.sin(t * 13 - q * 6 + X0[:, 0] * 3); o.data.vertices.foreach_set('co', x.ravel()); o.data.update()
        o.location = (.7 * cos(t * 2.0) * (1 - k) - 2.2 * k, 4.0 + 34 * k, 3.9 + 12.6 * k + .4 * sen(t * 4) * (1 - k)); o.rotation_euler = (rad(-20), rad(18 * sen(t * 2.6)), 0); esconde([o], t > Z); u = (t - Z) / .4; de.hide_render = not 0 <= u < 1; de.location = (-2.2, 37.5, 16.4); de.scale = (.3 + 2.4 * sen(pi * c01(u)),) * 3; z = sua(t, 0, d); camara(cam, mz((.3, -6.2, .95), (0, -5.4, 1.0), z), mz((0, 0, 2.35), (0, 0, 2.45), z), 34, -3 + 4 * z)
    return f


TOCA = 2.44
ESPALDA = dict(dirs=D(brazo_L=(.55, .55, -.75), brazo_R=(-.55, .55, -.75), antebrazo_L=(.15, .6, -.7), antebrazo_R=(-.15, .6, -.7), mano_L=(.1, .8, .3), mano_R=(-.1, .8, .3), muslo_L=(.14, -.75, -.85), pierna_L=(.03, -.25, -1), muslo_R=(-.14, -.25, -1), pierna_R=(-.03, -.10, -1)), rot={'torso': ((1, 0, 0), -16), 'pecho': ((1, 0, 0), -8), 'cabeza': [((0, 0, 1), -46), ((1, 0, 0), 14)]}, root=(0, .30, -.20), curl=(.1, .1))
TIRADO = dict(dirs=D(brazo_L=(1, .1, .35), brazo_R=(-1, .1, .35), antebrazo_L=(.8, -.2, .6), antebrazo_R=(-.8, -.2, .6), mano_L=(.7, -.2, .6), mano_R=(-.7, -.2, .6), muslo_L=(.30, -.75, -.7), pierna_L=(.05, .25, -1), muslo_R=(-.30, -.35, -1), pierna_R=(-.05, .1, -1)), rot={'cabeza': [((0, 0, 1), -30), ((1, 0, 0), 10)]}, curl=(.1, .1))
def s_d_bloque(act): A = prado(); cubo(A, 'mole', 'oro'); polvo(12, (236, 226, 190), .26, 1); polvo(8, (255, 236, 150), .16, 2, .95); a = luz('sudor', (140, 214, 255)); [objeto(f'gota{i}', [(-.026, 0, -.026), (.026, 0, -.026), (.026, 0, .026), (-.026, 0, .026)], [(0, 1, 2, 3)], a, th=0) for i in range(8)]; steve(A, (-1.6, .1), 58, sonrie=True); act('p', (.8, 0), 90, ESPALDA, 'dolor'); return (0, -7, 1), (0, 0, 1), 34


def d_bloque(sc, cam, r, d, tex):
    p = r['p']; S = St(); m = ob('mole'); a = capta(p, ESPALDA); e = espejo(ESPALDA)['dirs']; b = capta(p, con(ESPALDA, {k: v for k, v in e.items() if k[:3] in ('mus', 'pie')})); c = capta(p, TIRADO); L, L2 = sorted(obs('pol1_'), key=lambda o: o.name), sorted(obs('pol2_'), key=lambda o: o.name); gt = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(3); I = [(g.uniform(0, 1), g.uniform(-.6, .9), g.uniform(-.6, .1), g.uniform(1.1, 2.1)) for _ in gt]; CA = TOCA + .12
    def f(t):
        T = t - CA; k = entra(t, CA, CA + .26, 1.7); P.set_face('dolor' if T < 0 else 'susto' if T < .5 else 'cansado', tex); w = .5 - .5 * cos(2 * pi * 2.6 * t); mezcla(p, a, b, w) if T < 0 else mezcla(p, a, c, min(1, k * 1.5)); re = .08 * max(0, sen(pi * c01((T - .26) / .16))); p.matrix_world = Matrix.Translation((.80 + .012 * sen(t * 90) * (T < 0) - .12 * k, -.02, .17 * k + re)) @ Matrix.Rotation(rad(90), 4, 'Z') @ Matrix.Rotation(rad(-84 * k), 4, 'X')
        S.en(-1.62, .1, 0, 58 - 34 * sua(t, 2.9, 3.1)); v = sua(t, TOCA - .5, TOCA - .12) * (1 - sua(t, TOCA + .35, TOCA + .55)); S.bra('d', 84 * v, -8 * v); S.bra('i', 0, 4); S.cab(6 - 14 * sua(t, 2.9, 3.1), 14 * v + 8 * sua(t, 2.9, 3.1))
        if t < TOCA: ver(m); m.location = (-.37, 0, .5); m.scale = (1, 1, 1)
        else: guarda_en(m, t, TOCA, .30, (-.37, -.2, .5), S.bolsa(), 1., .3, .6)
        for o, (f0, vx, vy, vz) in zip(gt, I): u = (f0 + t * 1.9) % 1; o.hide_render = T > 0 or t < .15; o.location = (.42 + vx * u * .55, -.25 + vy * u, 1.62 + vz * u * .5 - 1.3 * u * u); o.rotation_euler = (0, u * 4, 0)
        sopla(L, T - .26, (-.3, -.3, .08), 1.5, .6, 5); sopla(L2, t - TOCA - .30, tuple(S.bolsa()), .5, .3, 6); s = .06 * amort(t, CA + .26, 9, 45); z = sua(t, 0, 1.9); y = sua(t, TOCA - .1, TOCA + .5); camara(cam, mz(mz((1.0, -5.6, .9), (.5, -6.4, 1.0), z), (-.1, -7.4, 1.2), y), mz(mz((.25, 0, 1.2), (-.15, 0, 1.3), z), (-.35, 0, 1.25 + s), y), 34, 3 - 4 * z)
    return f


# ================= semana 9: otra dimension =================
def noche(marco=True):
    ambiente((58, 68, 118), 12, 70, (62, 60, 122), (146, 150, 196), 6, (222, 228, 255)); X.cielo([(0, (16, 20, 54)), (.5, (44, 56, 118)), (.75, (104, 112, 172)), (1, (104, 112, 172))], c=((96, 106, 164), (74, 84, 142))); A = Atlas(); C = bloque({}, (-9, -8, -1), (10, 9, 0), 'pasto'); X.colinas(C, 6, 10, 36, 5); arbol(C, -6, 8, 5); arbol(C, 7, 9, 6); bloque(C, (-3, 2, -1), (4, 6, 0), 'roca')
    if marco: portal(C, -2, 4, 4, 5, False)
    voxeles(A, 'mundo', C); caja('luna', (6, 60, 34), (5, 1, 5), luz('luna', (244, 244, 226)), 0, th=0); halo('lunah', (6, 58, 34), 7, (220, 226, 255), .5); X.antorcha((-2.9, 3.6, 0)); X.antorcha((2.9, 3.6, 0)); return A


MAZO = ['HHHHHHH', 'HhhhhhH', 'HhhhhhH', 'HHHHHHH'] + ['...P...'] * 9
def mazo_(A, e=.062): col = dict(H=(128, 130, 146), h=(170, 174, 190), P=(120, 82, 50)); r = vacio('mazo'); cuelga(voxeles(A, 'mazo_m', {(x, y, 12 - z): col[q] for z, f in enumerate(MAZO) for x, q in enumerate(f) if q != '.' for y in ((1,) if q == 'P' else (0, 1, 2))}, e, (-3.5 * e, -1.5 * e, -2 * e), .008), r); return r


PICAN = [.55 + .5 * i for i in range(11)]; SALE = PICAN[-1]
def s_e_obsi(act):
    A = noche(); cubo(A, 'mole', 'obsidiana'); trozos(A, 'as', 10, 'obsidiana', .13); trozos(A, 'zc', 7, 'luminosa', .05); steve(A, (-1, 0), 62, sonrie=False); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), PICO, 'diamante', giro_=(55, 0, 0)); act('p', (1.15, 1.1), -18, X.HOMBRO, 'chill'); return (0, -7, 1), (0, 0, 1.5), 34


BOSTEZA = con(X.HOMBRO, D(brazo_L=(.6, -.35, .35), antebrazo_L=(-.55, -.5, .45), mano_L=(-.6, -.3, .3)), {'cabeza': [((0, 0, 1), 10), ((1, 0, 0), -20)], 'pecho': ((1, 0, 0), -8)}, curl=(.2, .6))
def e_obsi(sc, cam, r, d, tex):
    p = r['p']; S = St(); m = ob('mole'); a = capta(p, con(E.GUARDIA, D(brazo_L=(.25, -.35, -.9), brazo_R=(-.25, -.35, -.9), antebrazo_L=(-1, -.35, .15), antebrazo_R=(1, -.45, .05), mano_L=(-1, 0, 0), mano_R=(1, 0, .1), muslo_L=(.18, -.03, -1), pierna_L=(.05, .04, -1), muslo_R=(-.18, 0, -1), pierna_R=(-.05, .04, -1)), {'cabeza': ((0, 0, 1), -20)})); b = capta(p, BOSTEZA); A, C = lista('as'), lista('zc')
    def f(t):
        u = max([q for q in PICAN if q <= t], default=-9); w = t - u; pr = next((q for q in PICAN if q > t), 99); g = entra(t, pr - .16, pr, 2) if pr - t < .16 else 1 - sua(w, .05, .30) if w < .30 else 0; fin = sua(t, SALE + .15, SALE + .4)
        S.en(-.98, 0, 0, 62 - 34 * fin); S.bra('d', 145 - 80 * g - 30 * fin); S.bra('i', 14 * g, 4); S.cab(-6 * fin, 10 * (1 - fin)); q = .02 * amort(t, u, 16, 60)
        if t < SALE: ver(m); m.location = (.22 + q, 0, .5); m.rotation_euler = (0, 0, 0); m.scale = (1, 1, 1)
        else: guarda_en(m, t, SALE, .34, (.22, -.2, .5), S.bolsa(), .45, .5)
        vuela(C, w, (-.32, -.4, 1.0), 2.4, .22, int(u * 10)); vuela(A, t - SALE, (.1, -.4, .5), 2.4, .5, 5); bo = sua(t, 3.0, 3.35) * (1 - sua(t, 4.5, 4.8)); P.set_face('cansado' if t > 2.2 else 'chill', tex); mezcla(p, a, b, bo); pone(p, 1.05, 1.1, 0, -18); k = sua(t, 0, d); camara(cam, mz((1.0, -7.4, .8), (-.2, -6.9, 1.25), k), mz((-.02, 0, 1.75), (-.05, 0, 1.6), k), 34, -4 + 5 * k)
    return f


TRUENA = 2.06
ALZA_M = dict(dirs=D(brazo_R=(-.30, .15, 1), antebrazo_R=(.25, .70, .60), mano_R=(.1, .5, .8), brazo_L=(.30, .05, 1), antebrazo_L=(-.35, .70, .60), mano_L=(-.1, .5, .8), muslo_L=(.20, -.45, -1), pierna_L=(.03, .15, -1), muslo_R=(-.24, .35, -1), pierna_R=(-.05, .5, -1)), rot={'pecho': ((1, 0, 0), -14), 'cabeza': [((0, 0, 1), -18), ((1, 0, 0), 4)]}, root=(0, 0, -.05), curl=(1, 1))
BAJA_M = con(ALZA_M, D(brazo_R=(-.10, -.85, -.55), antebrazo_R=(.12, -.85, -.50), mano_R=(0, -1, -.4), brazo_L=(.10, -.85, -.55), antebrazo_L=(-.12, -.85, -.50), mano_L=(0, -1, -.4)), {'torso': ((1, 0, 0), 16), 'pecho': ((1, 0, 0), 14), 'cabeza': [((0, 0, 1), -20), ((1, 0, 0), -12)]}, root=(0, 0, -.12))
def s_e_martillo(act): A = noche(); cubo(A, 'mole', 'obsidiana'); mazo_(A); trozos(A, 'as', 26, 'obsidiana', .20); polvo(10, (170, 140, 220), .34, 1, .7); halo('brillo', (0, 0, 0), 1.7, (255, 226, 120), .7); steve(A, (1.0, 1.3), -16, sonrie=False); act('p', (-.75, 0), 58, ALZA_M, 'decidido'); return (0, -7, 1), (0, 0, 1.5), 34


def e_martillo(sc, cam, r, d, tex):
    p = r['p']; S = St(); m, z_ = ob('mole'), ob('mazo'); a = capta(p, X.HOMBRO); b = capta(p, ALZA_M); c = capta(p, BAJA_M); v = capta(p, VALIENTE); A = lista('as'); L = sorted(obs('pol1_'), key=lambda o: o.name); br = ob('brillo'); G = 2.62
    def f(t):
        T = t - TRUENA; P.set_face('decidido' if T < .12 else 'susto' if t < G else 'feliz', tex); k = entra(t, TRUENA - .13, TRUENA, 2); al = rebote(t, .55, .95, 1) if t > .55 else 0; h = rebote(t, G, G + .24) if t > G else 0
        if t < .95: mezcla(p, a, b, al)
        elif t < G: mezcla(p, b, c, k)
        else: mezcla(p, c, v, h)
        sal = .22 * abs(sen((t - G) * 9)) * (t > G + .1) * (t < G + .8); tb = .010 * sen(t * 60) * (.95 < t < TRUENA - .13); pone(p, -.78 + tb, 0, sal, 58 - 50 * sua(t, G, G + .25)); bpy.context.view_layer.update(); ang = (10 * (1 - al) - 46 * al) if t < .95 else -46 + 152 * k if t < G else 106 * (1 - h) - 14 * h; en_mano(z_, p, (0, ang, 0)); q = amort(t, TRUENA, 12, 40)
        ver(m, T < 0); m.location = (.36, 0, .5); vuela(A, T, (.36, -.1, .5), 3.4, 1.1, 3, 8); sopla(L, T, (.36, -.3, .2), 1.9, .6, 5); br.hide_render = t < G; br.location = (-.75, .9, 1.7); br.scale = (max(.01, h * (1 + .06 * sen(t * 13))),) * 3
        S.en(1.0, 1.3, 0, -16); S.bra('d', 0, 4 + 30 * sua(t, TRUENA + .1, TRUENA + .25)); S.bra('i', 0, 4 + 30 * sua(t, TRUENA + .1, TRUENA + .25)); S.cab(-22 + 8 * sen(t * 26) * (TRUENA + .2 < t < TRUENA + .6), -6 * sua(T, 0, .2)); s = .07 * q; z = sua(t, .3, TRUENA); y = sua(t, G - .1, G + .35); camara(cam, mz(mz((1.1, -5.9, 1.0), (.6, -5.4, .8), z), (-.1, -6.6, .95), y), mz((-.12, 0, 1.45 + s), (-.05, 0, 1.75 + s), y), 34, 4 - 7 * z + 4 * y)
    return f


PALMA = con(X.HOMBRO, D(brazo_R=(-.40, -.65, -.65), antebrazo_R=(.20, -.90, .42), mano_R=(.1, -1, .15)), {'cabeza': [((0, 0, 1), -8), ((1, 0, 0), 14)]}, curl=(.6, .1))
def s_e_vidrio(act):
    A = noche(); [cubo(A, f'cr{i}', 'obsidiana', .085 - .012 * i, .005) for i in range(4)]; voxeles(A, 'membrana', bloque({}, (-1, 4, 1), (1, 5, 4), 'portal')); halo('ph', (0, 3.6, 2.5), 3.4, (170, 80, 255), .6); halo('brillito', (0, 0, 0), .06, (220, 200, 255), .9); steve(A, (.95, 1.0), -22, sonrie=False); act('p', (-.25, 0), 4, PALMA, 'feliz'); return (0, -7, 1), (0, 0, 1.5), 34


def e_vidrio(sc, cam, r, d, tex):
    p = r['p']; S = St(); PE = en('e3', 'pedacitos', 'e_vidrio'); a = capta(p, PALMA); b = capta(p, con(PALMA, rot={'cabeza': [((0, 0, 1), 0), ((1, 0, 0), 0)]})); K = [ob(f'cr{i}') for i in range(4)]; me, ph, br = obs('membrana'), ob('ph'), ob('brillito'); PR = 3.1; c0 = []
    def f(t):
        T = t - PE; P.set_face('feliz' if T < .25 else 'susto' if T < .7 else 'cansado', tex); mezcla(p, a, b, .5 - .5 * cos(t * 3) if t < 1.8 else 1 - sua(t, 1.8, 2.1)); pone(p, -.25, 0, 0, 4); bpy.context.view_layer.update(); c, _ = E.en_mano(p)
        for i, o in enumerate(K):
            q = np.array([(-.08, 0, .09), (.08, .02, .08), (.01, -.05, .15), (-.01, -.10, .06)][i]) + c; u = T - .06 * i
            if u > 0: q = q + [(-.35 + .25 * i) * u, -.3 * u, -4.9 * u * u]; q[2] = max(.05, q[2])
            o.location = tuple(q); o.rotation_euler = (i + 3 * max(0, u), .5 * i, i * 2)
        br.location = (c[0], c[1] - .12, c[2] + .14); br.scale = (.3 + abs(sen(t * 5)),) * 3; br.hide_render = T > 0; fp = sua(t, PE + .15, PE + .4) * (1 - sua(t, PR - .15, PR + .05)); S.en(.95, 1.0, 0, -22 + 6 * fp); S.bra('d', 142 * fp + 78 * sua(t, PR - .1, PR + .08), -20 * fp); S.bra('i', 0, 4); S.cab(-10 + 12 * sen(t * 11) * fp, 20 * fp)
        k = sua(t, PR, PR + .2); esconde(me, t < PR); ph.hide_render = t < PR; ph.scale = (max(.01, rebote(t, PR, PR + .3, 3) * (1 + .05 * sen(t * 15))),) * 3; z = sua(t, 0, 2.2); y = sua(t, PE + .1, PR); camara(cam, mz(mz((-.5, -2.9, 1.35), (-.35, -3.2, 1.35), z), (.1, -6.4, 1.15), y), mz(mz((-.27, 0, 1.42), (-.25, 0, 1.45), z), (.10, 0, 1.85), y), 34, -3 + 4 * z)
    return f


def s_e_lava(act):
    A = nether(False); voxeles(A, 'puente', {(0, j, -1): 'oro' for j in range(-9, 12)}, 1., (-.5, 0, 0)); voxeles(A, 'borde', {**{(-1, j, -1): 'infra' for j in range(-9, 12) if j % 3}, **{(1, j, -1): 'infra' for j in range(-9, 12) if j % 4}}, 1., (-.5, 0, -.35)); fantasma(A, (1.6, 11, 4.6), -8, .15); trozos(A, 'zl', 16, ('lava', 'luminosa'), .09); steve(A, (0, 5), 0, sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), ESPADA, 'diamante', giro_=(10, 0, -80)); return (0, -7, 1), (0, 0, 1.5), 34


def e_lava(sc, cam, r, d, tex):
    S = St(); L = lista('zl'); g = np.random.default_rng(5); I = [(g.uniform(-2.6, 2.6), g.uniform(-3, 5), g.uniform(0, 1), g.uniform(.5, 1.1)) for _ in L]; fa = ob('fantasma')
    def f(t):
        y = 3.6 - 1.45 * t; S.en(0, y, .03 * abs(sen(y * 5)), 5 * sen(y * 5)); S.anda(y * 5, 30, 'i'); S.bra('d', 72 + 4 * sen(y * 10)); S.cab(12 * sen(t * 2.6), 4 * sen(t * 7)); fa.location = (1.7 - .5 * t, 11, 4.8 + .35 * sen(t * 2.4))
        for o, (x, yy, f0, v) in zip(L, I): u = (f0 + t * .55 * v) % 1; ver(o, abs(x) > .7); o.location = (x + .2 * sen(t * 3 + f0 * 9), yy, -1.6 + 5.5 * u); o.rotation_euler = (t * 3, t * 2, 0); o.scale = (1 - u * .8,) * 3
        k = sua(t, 0, d); camara(cam, mz((.9, -4.2, .8), (-.35, -4.9, 1.05), k), mz((0, 2, 1.7), (0, 0, 1.6), k), 34, 5 - 6 * k)
    return f


def s_e_fuego(act):
    A = nether(); cubo(A, 'pilar', 'oro'); steve(A, (0, 2.2), 0, z=1., sonrie=True); [caja(f'll{i:02d}', (0, 0, 0), (.13, .09, .20), luz('llama' + str(i % 3), ((255, 150, 40), (255, 220, 96), (255, 96, 30))[i % 3]), 0, th=0) for i in range(12)]; [halo(f'hu{i}', (0, 0, 0), .32, (92, 70, 84), .6) for i in range(8)]; act('p', (0, 0), 0, X.MIEDO, 'susto'); return (0, -7, 1), (0, 0, 1.5), 34


def e_fuego(sc, cam, r, d, tex):
    p = r['p']; S = St(); ob('pilar').location = (0, 2.2, .5); L, H = obs('ll'), obs('hu'); br = {k: v for k, v in X.MIEDO['dirs'].items() if k.split('.')[0] in ('brazo', 'antebrazo', 'mano')}; W = 2 * pi / 1.15; R = .92; g = np.random.default_rng(2); I = [(g.uniform(0, 2 * pi), g.uniform(0, 1), g.uniform(.05, .17)) for _ in L]
    pos = lambda t: (R * cos(W * t + 2.2), R * .75 * sen(W * t + 2.2) - .1)
    def f(t):
        P.set_face('susto' if (t * 3) % 1 < .6 else 'dolor', tex); x, y = pos(t); x2, y2 = pos(t + .02); gi = math.degrees(math.atan2(x2 - x, -(y2 - y))); q = con(paso(t * 21, .62), br); q['rot'] = {'cabeza': ((1, 0, 0), -10), 'torso': ((1, 0, 0), 10)}; P.pose(p, **q); pone(p, x, y, .06 * abs(cos(t * 21)), gi); bpy.context.view_layer.update(); h = np.array(p.matrix_world @ p.pose.bones['cabeza'].tail) + [0, 0, .02]; v = np.array([x2 - x, y2 - y, 0]) / .02
        for o, (a, f0, rr) in zip(L, I): u = (f0 + t * 3.2) % 1; o.location = tuple(h + [rr * cos(a), rr * sen(a), -.06 + .42 * u] - v * .05 * u); o.scale = (1.15 - u, 1, 1.3 - u); o.rotation_euler = (0, rad(20 * sen(a * 3 + t * 20)), a)
        for i, o in enumerate(H): u = (t * 1.3 + i / 8) % 1; T = t - u / 1.3; xx, yy = pos(T); o.location = (xx, yy + .1, 2.1 + 1.1 * u); o.scale = (.4 + 1.2 * u,) * 3; o.hide_render = T < 0 or u > .85
        S.en(0, 2.2, 1., 0); S.bra('d', 0, 4); S.bra('i', 110 + 24 * abs(sen(t * 9)), 0); S.cab(max(-50, min(50, 40 * x)), 24); k = sua(t, 0, d); camara(cam, mz((.6, -6.9, 1.0), (-.3, -6.5, 1.2), k), (0, 0, 1.7), 34, -4 + 7 * k)
    return f


ARMA = {n: (globals()['s_' + n], globals()[n]) for n in PL if n[0] in 'de' and 's_' + n in globals()}
if __name__ == '__main__': corre(ARMA, PL, sys.argv)
