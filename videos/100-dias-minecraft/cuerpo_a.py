"""Semanas 1, 3 y 5: python cuerpo_a.py SALIDA plano [opciones de base_mc.corre]"""
from base_mc import *

# ================= semana 1: madera =================
def s_a_llegan(act): A = bosque_(); steve(A, (-.7, 3), 0, sonrie=True); act('p', (.7, 4), 0, X.HOMBRO, 'feliz'); return (0, -5, 1), (0, 0, 1), 34


def a_llegan(sc, cam, r, d, tex):
    p = r['p']; S = St()
    def f(t):
        P.set_face('feliz', tex); y = 4.6 - 1.75 * t; S.en(-.66, y, .03 * abs(sen(y * 5)), 0); S.anda(y * 5, 34); S.cab(-14 * sua(t, 1.2, 1.5), 4 * sen(y * 5)); camina(p, .66 + .05 * sen(t * 4), y + .9, 4 * sen(t * 8), y * 5.4 + 1, .44, rot={'cabeza': [((0, 0, 1), 16 * sen(t * 5)), ((0, 1, 0), 8 * sen(t * 8))]})
        camara(cam, mz((1.2, y0 - 9.4, .55), (-.35, -5.2, 1.05), sua(t, 0, d)), mz((0, 2, 1.75), (0, 0, 1.5), sua(t, 0, d * .8)), 34, 5 - 6 * t / d)
    y0 = 4.6; return f


GOLPES = [.25 + .30 * i for i in range(10)]; ROMPEN = {1: GOLPES[3], 2: GOLPES[6], 0: GOLPES[9]}
def s_a_tala(act):
    A = bosque_((1,)); T = {}; arbol(T, 0, 0, 6, (0, 1, 2), 2); voxeles(A, 'copa', T, 1., (.55, -.5, 0)); [cubo(A, f'tr{k}', 'tronco') for k in range(3)]; trozos(A, 'as', 12, ('tronco', 'tablas', 'tierra'), .13); trozos(A, 'ho', 6, 'hojas', .10); steve(A, (-.42, 0), 66, sonrie=True); return (0, -7, 1), (0, 0, 1.5), 34


def a_tala(sc, cam, r, d, tex):
    S = St(); a, h = lista('as'), lista('ho')
    def f(t):
        u = max([q for q in GOLPES if q <= t], default=-9); w = t - u; z = {1: 1.5, 2: 2.5, 0: .5}; ob_ = 1 if t < ROMPEN[1] + .05 else 2 if t < ROMPEN[2] + .05 else 0; alt = {1: 88, 2: 128, 0: 48}[ob_]
        prox = next((q for q in GOLPES if q > t), 9); g = entra(t, prox - .12, prox, 2) if prox - t < .12 else 1 - sua(w, .03, .17) if w < .17 else 0; fin = sua(t, 3.15, 3.45)
        S.bra('d', (alt - 62 + 70 * g) * (1 - fin) + 118 * fin, 0); S.bra('i', 16 * (1 - g), 4); S.en(-.42 + .06 * g, 0, 0, 66 - 12 * g - 44 * fin); S.cab(-8 - 14 * fin, (4 if ob_ == 1 else -20 if ob_ == 2 else 22) * (1 - fin) + 8 * fin)
        for k in range(3):
            o = ob(f'tr{k}'); q = .035 * amort(t, u, 16, 60) * (k == ob_); b = ROMPEN[k]
            if t < b: ver(o); o.location = (1.05 + q, 0, k + .5); o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
            else: guarda_en(o, t, b, .34, (1.05, -.25, k + .5), S.bolsa(), .42, .5)
        b = max([q for q in ROMPEN.values() if q <= t], default=None)
        if b is not None: k = next(i for i, q in ROMPEN.items() if q == b); vuela(a, t - b, (.95, -.3, k + .5), 2.4, .6, k + 3)
        else: vuela(a, w if w < .22 else -1, (.58, -.3, 1.5), 1.3, .22, int(t * 9))
        vuela(h, t - .9, (1.0, -1.0, 3.4), .7, 2.4, 6, 1.6); s = .03 * amort(t, u, 14, 50); k = sua(t, 0, 2.8); z = sua(t, 2.75, 3.5); camara(cam, mz(mz((.2, -5.6, .75), (1.3, -6.4, 1.0), k), (.9, -12.6, 1.2), z), mz((.32 + s, 0, 1.55), (.55, 0, 3.5), z), 34, 4 - 5 * k)
    return f


PEGA = 1.86                                          # el golpe del humano, en segundos de su plano
CARGA_H = con(E.GUARDIA, D(brazo_L=(.35, .85, -.15), antebrazo_L=(-.1, -.9, .35), mano_L=(0, -1, .1)), {'pecho': ((0, 0, 1), 26), 'cabeza': ((0, 0, 1), -20)}, curl=(1, 1))
def s_a_pega(act):
    A = bosque_((0,)); T = {}; arbol(T, 0, 0, 6, (), 2); voxeles(A, 'arbolote', T, 1., (-1.75, -.35, 0)); trozos(A, 'ho', 5, 'hojas', .12); bulto(.10); cerdo(A, (2.0, 3.6, 0), 24); act('p', (.2, 0), -62, E.BOXEO, 'decidido'); return (0, -5, 1), (0, 0, 1), 34


def a_pega(sc, cam, r, d, tex):
    p = r['p']; G0 = capta(p, E.GUARDIA); G1 = capta(p, CARGA_H); B = capta(p, con(E.BOXEO, rot={'cabeza': ((0, 0, 1), 24)})); C = capta(p, con(espejo(X.SOPLA), rot={'cabeza': [((0, 0, 1), 34), ((1, 0, 0), 10)], 'torso': ((1, 0, 0), 8)})); mezcla(p, B, B, 0); pone(p, 0, 0, 0, -68); c, _ = E.en_mano(p, 'L'); X0, Y0 = -.70 - c[0], .10 - c[1]; h = lista('ho'); ch = ob('chichon')
    def f(t):
        T = t - PEGA; P.set_face('decidido' if T < .62 else 'susto' if T < .92 else 'dolor', tex); k = entra(t, PEGA - .10, PEGA, 2)
        if T < 0: mezcla(p, G0, G1, rebote(t, .75, 1.15)) if k == 0 else mezcla(p, G1, B, k)
        elif T < .85: mezcla(p, B, B, 0)
        else: mezcla(p, B, C, rebote(t, PEGA + .85, PEGA + 1.15, 1.2))
        tr = .010 * sen(t * 90) * (T > .5); z = .02 * abs(sen(t * 9)) * (t < .75); pone(p, X0 + .16 * (1 - k) + tr, Y0, z, -68 + 28 * sua(t, PEGA + .85, PEGA + 1.15)); bpy.context.view_layer.update(); pega_mano(ch, p, 'L', rebote(t, PEGA + .55, PEGA + .80, 3) * (1 + .10 * sen(t * 22)) if T > .55 else 0); vuela(h, T - .1, (-.9, -.8, 3.2), .5, 1.5, 5, 2.2)
        z = sua(t, .1, PEGA); y = sale(t, PEGA + .45, d, 2); camara(cam, mz(mz((.9, -6.4, .9), (.35, -4.7, 1.05), z), (.12, -3.1, 1.35), y), mz(mz((-.2, 0, 1.5), (-.28, 0, 1.42), z), (-.12, 0, 1.52), y), 34, 3 - 6 * z + 2 * y)
    return f


def s_a_duele(act):
    A = bosque_((1,)); T = {}; arbol(T, 0, 0, 6, (), 2); voxeles(A, 'arbolote', T, 1., (-2.7, -.2, 0)); bulto(.10); cubo(A, 'yeso', 'lana_b', .21, .008); cerdo(A, (1.7, 5, 0), 8); act('p', (.55, 0), -14, espejo(X.SOPLA), 'dolor'); halo('soplo', (0, 0, 0), .16, (255, 255, 255), .7); return (0, -5, 1), (0, 0, 1), 34


def a_duele(sc, cam, r, d, tex):
    p = r['p']; a = capta(p, con(espejo(X.SOPLA), rot={'cabeza': [((0, 0, 1), 14), ((1, 0, 0), 12)], 'torso': ((1, 0, 0), 12)})); b = capta(p, con(espejo(X.SOPLA), D(brazo_L=(.75, -.55, -.45), antebrazo_L=(.45, -.6, .75)), {'cabeza': [((0, 0, 1), 16), ((1, 0, 0), 2)], 'torso': ((1, 0, 0), 2)})); ch, ye = ob('chichon'), ob('yeso'); Y = en('a3', 'inmovilizada', 'a_duele'); ce = ob('cerdo'); so = ob('soplo')
    def f(t):
        P.set_face('dolor' if t < Y else 'susto' if t < Y + .5 else 'cansado', tex); mezcla(p, a, b, rebote(t, Y - .1, Y + .12)); q = .008 * sen(t * 70) * (t < Y); pone(p, .55 + q, 0, 0, -14); bpy.context.view_layer.update(); y = rebote(t, Y, Y + .16, 3) if t > Y else 0; pega_mano(ch, p, 'L', (1 + .12 * sen(t * 18)) * (y < .5)); c, _ = E.en_mano(p, 'L'); ye.location = tuple(c); ye.scale = (max(.001, y),) * 3; ye.rotation_euler = (rad(8), rad(-14), rad(20))
        u = (t * 1.5) % 1; m = p.matrix_world @ p.pose.bones['cabeza'].head; so.hide_render = t > Y or u > .5; so.location = mz(tuple(m + Vector((0, -.30, .10))), tuple(c), u * 2); so.scale = (.4 + u,) * 3
        k = sua(t, 1.8, 3.4); ce.location = (1.45, 3.4 - 1.5 * k, .04 * abs(sen(t * 12)) * (0 < k < 1)); ce.rotation_euler = (0, 0, rad(-14 * k)); w = sua(t, 1.35, 1.75); z = sale(t, 1.75, d, 2); camara(cam, mz(mz((-2.6, -8.2, 1.1), (-2.4, -7.2, 1.2), sua(t, 0, 1.35)), mz((.40, -4.6, 1.25), (.55, -3.5, 1.4), z), w), mz((-2.2, 0, 2.2), (.52, 0, 1.42), w), 34, 3 * sen(pi * w) - 2 * z)
    return f


AGACHA = dict(dirs=D(brazo_R=(-.20, -.85, -.80), antebrazo_R=(.05, -.45, -1), mano_R=(0, -.3, -1), brazo_L=(.45, -.45, -.8), antebrazo_L=(-.35, -.75, .1), mano_L=(-.3, -.6, .1), muslo_L=(.35, -.95, -.45), pierna_L=(-.03, .35, -1), muslo_R=(-.30, -.55, -.85), pierna_R=(-.02, .75, -.75)), rot={'torso': ((1, 0, 0), 34), 'pecho': ((1, 0, 0), 20), 'cabeza': ((1, 0, 0), -24)}, root=(0, .10, -.34), curl=(.3, .7))
def s_a_ramas(act):
    A = bosque_(); m = M('rama', (134, 92, 56)); v = vacio('rama'); cuelga([tubo('ram0', [(0, 0, -.12), (.01, 0, .12), (-.02, 0, .34), (.03, 0, .52)], .016, m, 6, .005), tubo('ram1', [(-.01, 0, .24), (.10, 0, .36), (.12, 0, .44)], .011, m, 6, .004), tubo('ram2', [(-.01, 0, .34), (-.09, 0, .44)], .009, m, 6, .004)], v); r, e = steve(A, (-1.05, 1.5), 14, ((178, 0), (0, 6)), sonrie=True); [cubo(A, f'pi{k}', 'tronco', .8) for k in range(4)]; cubo(A, 'yeso', 'lana_b', .21, .008); halo('brillo', (0, 0, 0), .62, (255, 236, 130), .85); act('p', (.25, 0), 0, AGACHA, 'chill'); return (0, -5, 1), (0, 0, 1), 34


def a_ramas(sc, cam, r, d, tex):
    p = r['p']; S = St(); U = en('a4', 'del', 'a_ramas'); a = capta(p, AGACHA); a2 = capta(p, con(AGACHA, D(brazo_R=(-.45, -.75, -.85)), {'cabeza': [((0, 0, 1), -16), ((1, 0, 0), -14)]})); b = capta(p, con(VALIENTE, D(brazo_L=(.75, -.4, -.55), antebrazo_L=(.35, -.7, .55), mano_L=(.2, -.5, .8)))); ra, ye, br = ob('rama'), ob('yeso'), ob('brillo')
    def f(t):
        P.set_face('chill' if t < U else 'feliz', tex); k = rebote(t, U, U + .30, 1.6) if t > U else 0; mezcla(p, a, a2, .5 + .5 * sen(t * 7)) if t < U else mezcla(p, a, b, k); pone(p, .25, 0, .05 * sen(pi * sua(t, U, U + .3)), -6 + 4 * sen(t * 5) * (t > U)); bpy.context.view_layer.update(); c, _ = E.en_mano(p); ra.location = tuple(c); ra.rotation_euler = (rad(-60 * (1 - k)), rad(-8 + 6 * sen(t * 7)), 0); c2, _ = E.en_mano(p, 'L'); ye.location = tuple(c2); ye.rotation_euler = (rad(8), rad(-14), rad(20)); br.location = (c[0], c[1] + .1, c[2] + .25); br.scale = (max(.01, k * (1 + .08 * sen(t * 14))),) * 3; br.hide_render = t < U
        S.en(-1.05, 1.5, 0, 14); S.bra('d', 178); S.bra('i', 6 * sen(t * 3), 6); S.cab(24 * sua(t, U + .3, U + .5), 10 * sua(t, U + .3, U + .5))
        for i in range(4): o = ob(f'pi{i}'); o.location = (-1.05 + .03 * i * sen(t * 3), 1.4, 2.32 + .8 * i); o.rotation_euler = (0, 0, rad(14 + 7 * i))
        z = sua(t, U - .1, U + .4); camara(cam, mz(mz((1.2, -4.6, .75), (.8, -4.3, .8), sua(t, 0, U)), (.05, -5.3, .75), z), mz((.15, 0, .85), (.02, 0, 1.62), z), 34, 4 - 6 * z)
    return f


# ================= semana 3: la mina =================
def s_b_entran(act):
    A = cueva(lambda i, j, k: -2 <= i <= 1 and 0 <= k <= 3 and j > 0, ()); C = {}
    for j in range(2, 22): [C.__setitem__((i, j, k), 'carbon' if (i * 7 + j * 5 + k * 3) % 17 == 0 else 'hierro' if (i * 3 + j * 11 + k) % 23 == 0 else 'tierra' if (i + j * 7 + k * 5) % 13 == 0 else 'piedra2') for i, k in [(-3, k) for k in range(5)] + [(2, k) for k in range(5)] + [(i, 4) for i in range(-3, 3)] + [(i, -1) for i in range(-3, 3)]]
    voxeles(A, 'tunel', C); [X.antorcha((-1.88 if j % 2 else 1.80, 2.5 + 3 * j, 2.2)) for j in range(5)]; steve(A, (-.6, 5), 0, sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), PICO, 'diamante', giro_=(10, 0, -80)); item(A, 'pico_h', PICO, 'madera', .062); act('p', (.6, 6), 0, X.HOMBRO, 'susto'); return (0, -5, 1), (0, 0, 1), 34


def b_entran(sc, cam, r, d, tex):
    p = r['p']; S = St(); o = ob('pico_h')
    def f(t):
        P.set_face('chill' if t < 1.1 else 'susto', tex); y = 7.2 - 2.0 * t; S.en(-.58, y, .03 * abs(sen(y * 5)), 0); S.anda(y * 5, 32, 'i'); S.bra('d', 72); S.cab(6 * sen(t * 3), 0); q = sen(t * 5.5); camina(p, .62, y + .7, 0, y * 5.4 + 1, .34, dirs=D(brazo_R=(-.45, -.35, -.8), antebrazo_R=(.05, -.5, 1), mano_R=(.05, -.3, 1)), rot={'cabeza': [((0, 0, 1), 34 * q), ((1, 0, 0), -8)]}, curl=(.4, 1)); en_mano(o, p, (-20, -40, 20))
        k = sua(t, 0, d); camara(cam, mz((.7, -1.2, .8), (-.2, -2.6, 1.15), k), mz((0, 6, 1.9), (0, 3, 1.35), k), 30, -5 + 7 * k)
    return f


COL = 4; TB = [.42 + .33 * i for i in range(COL * 2)]
def s_b_pica(act):
    V = lambda i, j, k: 0 <= i < COL + 1 and j < 2 and 0 <= k < 2; A = cueva(lambda i, j, k: False, ((-2.4, 1.95, 2.3),)); R = {(i, j, k): 'piedra' if (i * 5 + k * 3 + j) % 7 else 'carbon' for i in range(0, 8) for j in (0, 1) for k in range(4) if not (V(i, j, k) and j == 0)}; [R.__setitem__((COL + 1, 0, k), 'diamante') for k in (0, 1)]; R[COL + 1, 0, 2] = 'diamante'; voxeles(A, 'macizo', R, 1., (0, -.2, 0)); [cubo(A, f'pd{i}', 'piedra' if i not in (3,) else 'hierro') for i in range(COL * 2)]; cubo(A, 'pdz0', 'piedra'); trozos(A, 'as', 14, ('piedra', 'roca'), .15); steve(A, (-1, .3), 90, sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), PICO, 'diamante', giro_=(55, 0, 0)); halo('dh', (COL + 1.2, -.5, 1.2), 1.4, (120, 240, 236), .5); return (0, -7, 1), (0, 0, 1.5), 34


def b_pica(sc, cam, r, d, tex):
    S = St(); a = lista('as'); ob('pdz0').location = (0, 40, -5)
    def f(t):
        n = sum(q <= t for q in TB); u = TB[n - 1] if n else -9; w = t - u; prox = TB[n] if n < len(TB) else 9; g = entra(t, prox - .13, prox, 2) if prox - t < .13 else 1 - sua(w, .02, .15) if w < .15 else 0; x = -.95 + sum(sua(t, TB[2 * c + 1] + .02, TB[2 * c + 1] + .26) for c in range(COL)); fin = sua(t, TB[-1] + .3, TB[-1] + .5)
        S.en(x, .30, .04 * abs(sen(t * 14)) * (t < TB[-1] + .3), 72 - 44 * fin); S.anda(x * 5, 26, ''); S.bra('d', 150 - 88 * g - 20 * fin); S.bra('i', 20 * g, 4); S.cab(-10 * fin, 6)
        for i, b in enumerate(TB):
            o = ob(f'pd{i}'); c, k = i // 2, 1 - i % 2
            if t < b: ver(o); o.location = (c + .5, .3, k + .5)
            else: guarda_en(o, t, b, .26, (c + .5, -.2, k + .5), S.bolsa(), .40, .4)
        n and vuela(a, w, (n // 2 - .1 + .4, -.3, 1.5 - (n - 1) % 2), 2.6, .5, n); s = .03 * amort(t, u, 15, 55); k = sua(t, .2, TB[-1] + .2); xs = -.95 + 4 * c01((t - TB[0]) / (TB[-1] + .2 - TB[0])); camara(cam, (xs + .9 + .3 * k, -5.9 + .3 * k, 1.0 + .3 * k), (xs + .62 + s, 0, 1.45 + s), 34, 4 - 5 * k)
    return f


CAE = .34; ENTRA = 2.36
def s_b_cubo(act):
    A = cueva(); cubo(A, 'mole', 'roca', 1.); trozos(A, 'as', 10, 'piedra', .10); polvo(12, (200, 190, 204), .30, 1, .7); steve(A, (-1.05, .3), 26, sonrie=True); act('p', (1.02, .15), -14, X.HOMBRO, 'chill'); return (0, -7, 1), (0, 0, 1.5), 34


def b_cubo(sc, cam, r, d, tex):
    p = r['p']; S = St(); m = ob('mole'); a = capta(p, X.HOMBRO); b = capta(p, X.MIEDO); L = sorted(obs('pol1_'), key=lambda o: o.name); T = lista('as')
    def f(t):
        P.set_face('chill' if t < CAE else 'susto', tex); q = t - CAE; mezcla(p, a, b, rebote(t, CAE + .02, CAE + .22)); pone(p, .95, .15, .34 * max(0, sen(pi * min(1, max(0, q / .34)))) + .008 * sen(t * 60) * (q > .4), -14); v = sua(t, ENTRA - .25, ENTRA); S.en(-.98, .3, 0, 26); S.bra('d', 62 * v * (1 - sua(t, ENTRA + .3, ENTRA + .5)), 6); S.bra('i', 4 * sen(t * 3), 5); S.cab(8, 10 - 8 * v)
        g = amort(t, CAE, 13, 34); z = 6 * (1 - entra(t, 0, CAE, 2))
        if t < ENTRA: ver(m); m.location = (0, -.15, .5 + z - .06 * g); m.scale = (1 + .10 * g, 1 + .10 * g, 1 - .14 * g); m.rotation_euler = (0, 0, rad(24))
        else: guarda_en(m, t, ENTRA, .36, (0, -.15, .5), S.bolsa(), 1., .7)
        sopla(L, q, (0, -.6, .08), 1.7, .6, 4); vuela(T, q, (0, -.7, .2), 2.2, .5, 8); s = .05 * g; k = sale(t, CAE, d, 2); camara(cam, mz((.25, -7.6, .8), (-.10, -7.2, 1.1), k), (0, 0, 1.45 + s), 34, 3 - 4 * k)
    return f


QUIEBRA = 1.36
ALZA_P = dict(dirs=D(brazo_R=(-.45, .25, 1), antebrazo_R=(.15, .55, .75), mano_R=(.1, .4, 1), brazo_L=(.35, -.6, -.7), antebrazo_L=(-.2, -.8, .4), muslo_L=(.18, -.55, -1), pierna_L=(.03, .15, -1), muslo_R=(-.22, .35, -1), pierna_R=(-.05, .5, -1)), rot={'pecho': [((0, 0, 1), -16), ((1, 0, 0), -10)], 'cabeza': ((1, 0, 0), 2)}, root=(0, 0, -.05), curl=(.6, 1))
BAJA_P = con(ALZA_P, D(brazo_R=(-.12, -1, .05), antebrazo_R=(.05, -1, -.10), mano_R=(0, -1, .1)), {'pecho': [((0, 0, 1), 20), ((1, 0, 0), 18)], 'cabeza': [((0, 0, 1), -20), ((1, 0, 0), -12)]})
def s_b_rompe(act):
    A = cueva(); R = bloque({}, (1, -1, 0), (4, 2, 4), lambda i, j, k: 'hierro' if (i, j, k) == (1, -1, 1) else 'piedra'); voxeles(A, 'macizo', R, 1., (.05, .2, 0)); nada = '.' * 9; item(A, 'mango', [q if i > 3 else nada for i, q in enumerate(PICO)], 'madera', .07); item(A, 'punta', [q if i <= 3 else nada for i, q in enumerate(PICO)], 'madera', .07); trozos(A, 'as', 9, 'tablas', .07); trozos(A, 'ch', 8, 'luminosa', .05); act('p', (0, 0), 58, ALZA_P, 'decidido'); return (0, -5, 1), (0, 0, 1), 34


def b_rompe(sc, cam, r, d, tex):
    p = r['p']; a = capta(p, X.HOMBRO); b = capta(p, ALZA_P); c = capta(p, BAJA_P); e = capta(p, con(X.HOMBRO, D(brazo_R=(-.70, -.65, -.50), antebrazo_R=(-.45, -.75, .45)), {'cabeza': [((0, 0, 1), -10), ((1, 0, 0), 14)]})); m, h = ob('mango'), ob('punta'); q0 = []; A, C = lista('as'), lista('ch'); G = (.62, QUIEBRA)
    def f(t):
        T = t - QUIEBRA; P.set_face('decidido' if T < .22 else 'susto' if T < .55 else 'cansado', tex)
        if T < 0:
            k = 0
            for g in G: k = max(k, entra(t, g - .12, g, 2) if t < g else 1 - sua(t, g + .05, g + .35) if g < QUIEBRA else 1)
            mezcla(p, a, b, sua(t, 0, .35)) if t < .4 else mezcla(p, b, c, k); R = (6, 0, 100 - 100 * (1 - k) * 0); ang = 30 - 100 * k * 0
        else: mezcla(p, c, c, 0) if T < .3 else mezcla(p, c, e, rebote(t, QUIEBRA + .3, QUIEBRA + .55)); k = 1 if T < .3 else 1 - sua(t, QUIEBRA + .3, QUIEBRA + .55)
        pone(p, -.12, 0, 0, 58 - 30 * sua(t, QUIEBRA + .3, QUIEBRA + .6)); bpy.context.view_layer.update(); w = -52 + 100 * (k if t >= .4 else 0); en_mano(m, p, (0, w, -20)); s = .04 * sum(amort(t, g, 14, 60) for g in G)
        if T < 0: h.location = m.location; h.rotation_euler = m.rotation_euler
        else: q0 or q0.append(np.array(m.location)); h.location = tuple(q0[0] + [-.9 * T, -1.5 * T, 2.6 * T - 4.9 * T * T]); h.rotation_euler = (rad(300 * T), rad(48 - 560 * T), 0)
        vuela(A, T, (.85, -.3, 1.5), 2.2, .6, 3); u = t - G[0] if T < 0 else T; vuela(C, u, (.95, -.35, 1.5), 2.6, .25, 5); z = sua(t, QUIEBRA + .1, QUIEBRA + .5); camara(cam, mz(mz((-.9, -5.3, .9), (-.5, -4.8, 1.0), sua(t, 0, 1.3)), (-.15, -3.6, 1.35), z), mz((.20 + s, 0, 1.42 + s), (.0, 0, 1.52), z), 34, -4 + 5 * z)
    return f


def s_b_lava(act):
    A = cueva(lambda i, j, k: i in (-1, 0, 1) and j == 2 and 0 <= k < 4, ((-2.4, 1.9, 2.4), (2.6, 1.9, 2.4))); cubo(A, 'carbon', 'carbon', .24, .008); voxeles(A, 'cascada', bloque({}, (-1, 0, 0), (2, 1, 5), 'lava'), 1., (0, 0, 0)); [voxeles(A, f'charco{i}', bloque({}, (-w, 0, 0), (w + 1, 1, 1), 'lava'), 1., (0, 0, 0), 0) for i, w in enumerate((1, 2, 3))]; halo('calor', (.5, 1.2, 1.6), 3.2, (255, 120, 40), .8); halo('brillo', (0, 0, 0), .45, (255, 236, 150), .7); trozos(A, 'zl', 10, 'lava', .10); act('p', (0, 0), 0, X.HOMBRO, 'chill'); return (0, -5, 1), (0, 0, 1), 34


def b_lava(sc, cam, r, d, tex):
    p = r['p']; K = en('b4', 'carbón', 'b_lava'); V = en('b4', 'lava', 'b_lava'); a = capta(p, X.HOMBRO); b = capta(p, con(VALIENTE, rot={'cabeza': [((0, 0, 1), -10), ((1, 0, 0), -4)]})); g1 = capta(p, con(VALIENTE, D(brazo_R=(-.75, -.35, .1), antebrazo_R=(.10, -.35, 1)), {'cabeza': ((0, 0, 1), -86), 'pecho': ((0, 0, 1), -30)})); m = capta(p, con(X.MIEDO, rot={'cabeza': [((0, 0, 1), 0), ((1, 0, 0), 4)]})); ca, br, cas, cal = ob('carbon'), ob('brillo'), obs('cascada'), ob('calor'); ch = lista('zl'); VO = V + .85; GR = V + 1.35
    def f(t):
        P.set_face('chill' if t < K else 'feliz' if t < VO + .3 else 'susto', tex)
        if t < VO: mezcla(p, a, b, rebote(t, K, K + .22) if t > K else 0)
        elif t < GR: mezcla(p, b, g1, sua(t, VO, VO + .35))
        else: mezcla(p, g1, m, rebote(t, GR, GR + .16))
        pone(p, .008 * sen(t * 80) * (t > GR), 0, .10 * max(0, sen((t - K) * 11)) * (K < t < V), 0); bpy.context.view_layer.update(); c, _ = E.en_mano(p); T = t - GR; ca.location = (c[0], c[1] - .04, c[2] + .10) if T < 0 else (c0[0] - .5 * T, c0[1] - .3 * T, max(.12, c0[2] + 1.0 * T - 4.9 * T * T)); c0[:] = (c[0], c[1] - .04, c[2] + .10) if T < 0 else c0; ca.rotation_euler = (rad(12), rad(10), t * 2); br.location = (c[0], c[1] + .1, c[2] + .1); br.hide_render = not K < t < V + .2
        k = entra(t, V - .10, V + .28, 1.6); [setattr(o, 'location', (-.0, 1.05, 4.6 * (1 - k))) for o in cas]; esconde(cas, t < V - .1); cal.scale = (max(.01, sua(t, V, V + .5) * (1 + .05 * sen(t * 17))),) * 3
        for i in range(3): q = sale(t, V + .3 + .28 * i, V + .8 + .28 * i, 2); L = obs(f'charco{i}'); esconde(L, q <= 0); [setattr(o, 'location', (0, 1.1 - .42 * (i + 1) * q, -.80 - .02 * i)) for o in L]
        u = (t - V - .25) % .5; vuela(ch, u if t > V + .25 else -1, (.5, .4, .3), 2.0, .5, int((t - V) * 2) + 2); z = sua(t, 0, V); y = sua(t, GR - .05, GR + .35); camara(cam, mz(mz((.5, -4.4, 1.1), (.1, -3.7, 1.25), z), (0, -4.9, 1.05), y), mz((-.05, 0, 1.62), (0, 0, 1.55), y), 34, 3 - 3 * z)
    c0 = [0, 0, 0]; return f


# ================= semana 5: la base =================
def s_c_mansion(act):
    A, Q = aldea(mansion=False); G = {}
    for (i, j, k), n in Q.items(): fr = j <= 15; G.setdefault((k // 2 if k < 10 else 5 + (k > 10 or i > -3), (i + 7) // 5 if k < 10 else 0, fr if k < 10 else 0), {})[i, j, k] = n
    for u, q in enumerate(sorted(G)): e = vacio(f'cz{u:02d}'); cuelga(voxeles(A, f'casa{u:02d}', G[q]), e)
    polvo(14, (255, 240, 214), .8, 1, .6); steve(A, (-1.0, -.5), 158, sonrie=True); act('p', (.7, .2), 150, X.HOMBRO, 'susto'); halo('brillo', (-.5, 17.5, 12), 3.4, (150, 250, 246), .7); return (0, -10, 1.7), (0, 0, 2.5), 33


def c_mansion(sc, cam, r, d, tex):
    p = r['p']; S = St(); Z = lista('cz'); n = len(Z); T = [1.0 + 3.35 * (i / (n - 1))**.92 for i in range(n)]; T[-1] = en('c1', 'anochezca', 'c_mansion'); L = sorted(obs('pol1_'), key=lambda o: o.name); a = capta(p, con(X.HOMBRO, rot={'cabeza': ((1, 0, 0), -14)})); b = capta(p, con(X.MIEDO, rot={'cabeza': ((1, 0, 0), -20)})); br = ob('brillo'); s0 = ob('sol')
    def f(t):
        for o, q in zip(Z, T): k = entra(t, q - .22, q, 2); ver(o, t > q - .22); g = amort(t, q, 14, 36); o.location = (0, 0, 11 * (1 - k) + .12 * g); o.scale = (1, 1, 1 - .03 * g)
        u = max([q for q in T if q <= t], default=-9); w = t - u; S.en(-1.0, -.5, 0, 158); S.bra('d', 150 - 80 * (1 - sua(w, 0, .16)) if t > .8 else 20 * sua(t, .5, .8), 4); S.bra('i', 60 + 60 * sen(t * 13) if .8 < t < T[-1] else 4, 6); S.cab(-10, -14); mezcla(p, a, b, rebote(t, 2.6, 2.85)); P.set_face('susto', tex); pone(p, .7, .2, 0, 150); sopla(L, w, (-2.5, 12.6, .3), 5, .4, int(u * 10) % 97); br.hide_render = t < T[-1]; br.scale = (1 + .12 * sen(t * 16),) * 3; s0.location.z = -7 * sua(t, 0, d)
        s = .05 * amort(t, u, 14, 46); k = sua(t, 0, d); camara(cam, mz((.9, -7.2, 1.0), (-.3, -11.6, 2.4), k), mz((-1.2, 10, 3.2), (-1.6, 10, 4.9 + s), k), 34, -3 + 4 * k)
    return f


def s_c_choza(act): A, _ = aldea(mansion=False); choza(A, (-2.45, 3.2, 0)); steve(A, (-1.75, 2.6), -30, sonrie=False); act('p', (.75, -.2), 8, X.MUESTRA, 'feliz'); return (0, -5, 1), (0, 0, 1), 34


def c_choza(sc, cam, r, d, tex):
    p = r['p']; S = St(); U = en('c2', 'esto', 'c_choza'); a = capta(p, X.HOMBRO); b = capta(p, X.MUESTRA)
    def f(t):
        P.set_face('decidido' if t < .75 else 'feliz', tex); mezcla(p, a, b, rebote(t, U - .12, U + .14) if t > U - .12 else 0); pone(p, .75, -.2, .04 * abs(sen(t * 9)) * (t > U), 8); S.en(-1.45, .9, 0, 30); S.bra('d', 0, 4); S.bra('i', 0, 4); S.cab(66 * sua(t, U + .25, U + .5) - 20, -6); z = sua(t, U - .30, U + .22); camara(cam, mz(mz((.95, -3.4, 1.35), (.9, -3.0, 1.4), sua(t, 0, U)), (.1, -9.0, 1.45), z), mz((.72, 0, 1.55), (.12, 0, 2.0), z), 34, 2 - 4 * z)
    return f


def s_c_horno(act): A, _ = aldea(mansion=False); choza(A, (-2.6, 1.0, 0)); halo('fuegoh', (1.9, 1.7, .45), .75, (255, 170, 60), .6); polvo(9, (150, 140, 152), .34, 1, .6); act('p', (.45, .9), 20, X.HOMBRO, 'feliz'); return (0, -5, 1), (0, 0, 1), 34


SENALA = con(X.HOMBRO, D(brazo_L=(.75, -.45, -.45), antebrazo_L=(.8, -.35, -.15), mano_L=(.9, -.3, -.1), brazo_R=(-.55, .2, -1), antebrazo_R=(.45, -.35, -.75), mano_R=(.6, -.3, -.5)), curl=(.05, .6))
def c_horno(sc, cam, r, d, tex):
    p = r['p']; a = capta(p, X.HOMBRO); b = capta(p, con(SENALA, rot={'cabeza': [((0, 0, 1), 4), ((1, 0, 0), 4)]})); L = sorted(obs('pol1_'), key=lambda o: o.name); h = ob('horno'); fh = ob('fuegoh')
    def f(t):
        P.set_face('feliz', tex); mezcla(p, a, b, rebote(t, .25, .45) if t > .25 else 0); pone(p, .45, .9, .03 * abs(sen(t * 9)), 20); h.scale = (1 + .02 * sen(t * 20), 1, 1 - .02 * sen(t * 20)); fh.scale = (1 + .14 * sen(t * 23),) * 3
        for i, o in enumerate(L): u = (t * .8 + i / 9) % 1; o.location = (1.9 + .16 * sen(i * 2 + t * 3) + .3 * u, 2.4, 1.1 + 1.5 * u); o.scale = (.4 + 1.3 * u * (1.15 - u),) * 3
        k = sua(t, 0, d); camara(cam, mz((1.5, -4.2, .8), (1.0, -4.0, 1.1), k), mz((1.15, 1.5, 1.0), (1.05, 1.5, 1.25), k), 34, -4 + 3 * k)
    return f


CAEB = .95; CAEB2 = 1.50
def s_c_techo(act): A, _ = aldea(mansion=False); choza(A, (-2.6, .5, 0), False); [cubo(A, f'tt{i}', 'tierra') for i in range(3)]; trozos(A, 'as', 12, 'tierra', .13); polvo(12, (206, 178, 150), .30, 1, .7); act('p', (0, -.3), 0, X.HOMBRO, 'feliz'); return (0, -5, 1), (0, 0, 1), 34


def c_techo(sc, cam, r, d, tex):
    p = r['p']; a = capta(p, con(X.MUESTRA, rot={'cabeza': ((0, 0, 1), -8)})); b = capta(p, con(X.HOMBRO, D(brazo_R=(-.30, .05, -1), antebrazo_R=(-.05, -.2, -1), mano_R=(0, -.1, -1), brazo_L=(.30, .05, -1), antebrazo_L=(.05, -.2, -1), mano_L=(0, -.1, -1)), {'cabeza': ((1, 0, 0), 16), 'torso': ((1, 0, 0), 8)}, curl=(.3, .3))); A = lista('as'); L = sorted(obs('pol1_'), key=lambda o: o.name); T = [ob(f'tt{i}') for i in range(3)]
    def f(t):
        q = t - CAEB; g = amort(t, CAEB, 11, 30); P.set_face('feliz' if q < 0 else 'susto' if q < .22 else 'cansado', tex); mezcla(p, a, b, rebote(t, CAEB, CAEB + .14) if q > 0 else 0); pone(p, 0, -.3, 0, 0); p.scale = (1 + .10 * g, 1 + .10 * g, 1 - .16 * max(g, 0)); k = entra(t, CAEB - .24, CAEB, 2); bpy.context.view_layer.update(); top = (p.matrix_world @ p.pose.bones['cabeza'].tail).z + .10
        T[0].location = (0, -.34, top + .20 + 3 * (1 - k)); T[0].scale = (.72 * (1 + .1 * g), .72 * (1 + .1 * g), .72 * (1 - .14 * g)); T[0].rotation_euler = (0, rad(7), rad(16)); ver(T[0], k > 0)
        for i, (x, y, ta) in enumerate(((-1.15, .1, CAEB2), (1.05, .2, CAEB2 + .16)), 1): k = entra(t, ta - .25, ta, 2); ver(T[i], k > 0); T[i].location = (x, y, .5 + 5 * (1 - k)); T[i].rotation_euler = (0, 0, rad(22 * (3 - 2 * i)))
        vuela(A, q, (0, -.6, 2.1), 2.0, .6, 4) if t < CAEB2 else vuela(A, t - CAEB2, (0, -.4, .5), 2.8, .6, 6); sopla(L, t - CAEB2, (0, -.4, .1), 1.9, .7, 4); s = .05 * g + .05 * amort(t, CAEB2, 11, 40); z = sale(t, 0, CAEB, 2); y = sua(t, CAEB + .1, d); camara(cam, mz(mz((.5, -4.6, 1.0), (.2, -4.9, .95), z), (0, -5.4, 1.1), y), (0, 0, 1.55 + s), 34, 3 - 3 * z)
    return f


ARMA = {n: (globals()['s_' + n], globals()[n]) for n in PL if n[0] in 'abc' and 's_' + n in globals()}
if __name__ == '__main__': corre(ARMA, PL, sys.argv)
