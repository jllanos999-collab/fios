"""Semana 12 y dia 100: python cuerpo_c.py SALIDA plano [opciones de base_mc.corre]"""
from base_mc import *
LEJOS = lambda A, L: [alto(A, (x, y), g, name=f'alt{i}') for i, (x, y, g) in enumerate(L)]
sin_mundo = lambda n: sorted(obs(n), key=lambda o: o.name)


# ================= semana 12: el Fin =================
def s_f_fin(act): A = el_fin(); LEJOS(A, ((-2.6, 7, 14), (3.0, 9, -12), (-4.6, 14, 20), (1.2, 16, 0), (5.5, 15, -10))); dragona(A, (0, 0, 0), 0, .12); steve(A, (-.6, -1), 180); act('p', (.6, -1), 180, X.HOMBRO, 'chill'); return (0, -7, 1), (0, 0, 2), 32


def f_fin(sc, cam, r, d, tex):
    p = r['p']; S = St(); R = ob('dragona'); a = capta(p, con(X.HOMBRO, rot={'cabeza': ((1, 0, 0), -14)}))
    def f(t):
        P.set_face('chill', tex); y = -3.4 + 1.7 * min(t, 1.35); an = t < 1.35; S.en(-.62, y, .03 * abs(sen(y * 5)), 180); S.anda(y * 5 * an, 30 * an); S.cab(0, -12 * sua(t, 1.2, 1.5)); camina(p, .62, y - .25, 180, y * 5.4 + 1, .40) if an else (mezcla(p, a, a, 0), pone(p, .62, y - .25, 0, 180)); hz = aletea(R, t, 6, 26, 30); q = 1.2 * t - .4; R.location = (9 * sen(q), 20 + 3 * cos(q), 9.5 + hz); R.rotation_euler = (0, rad(-14), rad(90 - math.degrees(q) * .6)); k = sale(t, 0, d, 2); camara(cam, mz((.3, -8.2, .7), (0, -9.6, 1.5), k), mz((0, 0, 1.8), (0, 0, 3.4), k), 32, 4 - 5 * k)
    return f


TAPA = con(X.HOMBRO, D(brazo_L=(.30, -.80, -.30), brazo_R=(-.30, -.80, -.30), antebrazo_L=(-.42, -.15, 1), antebrazo_R=(.42, -.15, 1), mano_L=(-.35, .05, 1), mano_R=(.35, .05, 1)), {'cabeza': ((1, 0, 0), 14), 'torso': ((1, 0, 0), 6)}, curl=(.05, .05))
def s_f_regla(act): A = el_fin(); LEJOS(A, ((-1.75, 1.6, 34), (1.95, .6, -40), (-2.4, 5.5, 20), (2.6, 5, -18), (.2, 9, 0))); steve(A, (-.45, 3), 0, sonrie=False); act('p', (.55, 4), 0, TAPA, 'susto'); return (0, -6, 1), (0, 0, 1.6), 34


def f_regla(sc, cam, r, d, tex):
    p = r['p']; S = St(); O_ = en('f1', 'ojos', 'f_regla'); br = {k: v for k, v in TAPA['dirs'].items() if k.split('.')[0] in ('brazo', 'antebrazo', 'mano')}; a = capta(p, TAPA); b = capta(p, con(TAPA, D(brazo_L=(.40, -.55, -.80), brazo_R=(-.40, -.55, -.80), antebrazo_L=(-.1, -.8, .45), antebrazo_R=(.1, -.8, .45)), {'cabeza': [((0, 0, 1), 26), ((1, 0, 0), -20)], 'torso': ((1, 0, 0), 0)}))
    def f(t):
        an = t < O_; y = 3.2 - 1.25 * t; S.en(-.48, y - .6, .03 * abs(sen(y * 5)), 0); S.anda(y * 5, 26); S.cab(0, 38); yp = 3.7 - 1.25 * min(t, O_); P.set_face('chill', tex)
        if an: camina(p, .55, yp, 0, yp * 5.4 + 1, .26, dirs={**paso(yp * 5.4 + 1, .26)['dirs'], **br}, rot=TAPA['rot'], curl=(.05, .05))
        else: mezcla(p, a, b, sua(t, O_, O_ + .35)); pone(p, .55, yp, 0, 0)
        for i in range(5): ob(f'alt{i}').rotation_euler.z = rad((34, -40, 20, -18, 0)[i] + 3 * sen(t * 2 + i))
        k = sua(t, 0, d); y = sua(t, O_ - .1, d); camara(cam, mz(mz((.7, -4.4, .9), (.1, -4.2, 1.25), k), (.5, -2.2, 1.45), y), mz(mz((.05, 0, 1.75), (0, 0, 1.6), k), (.42, 0, 1.6), y), 34, -4 + 5 * k)
    return f


def s_f_miro(act): A = el_fin(); LEJOS(A, ((-1.5, 4.5, 14), (1.9, 5, -14))); halo('morado', (0, .9, 1.7), 1.7, (190, 90, 255), .8); act('p', (0, 0), 0, X.HOMBRO, 'chill'); return (0, -3, 1.6), (0, 0, 1.6), 34


def f_miro(sc, cam, r, d, tex):
    p = r['p']; a = capta(p, con(X.HOMBRO, rot={'cabeza': [((0, 0, 1), 10), ((1, 0, 0), -4)]})); b = capta(p, con(X.HOMBRO, rot={'cabeza': [((0, 0, 1), 0), ((1, 0, 0), -14)]})); m = ob('morado')
    def f(t): P.set_face('chill' if t < .30 else 'susto', tex); mezcla(p, a, b, sua(t, .05, .30)); pone(p, .008 * sen(t * 90) * (t > .3), 0, 0, 0); m.scale = (max(.01, sua(t, .25, .55)),) * 3; k = sale(t, .1, d, 2); camara(cam, mz((.25, -2.9, 1.45), (0, -1.75, 1.58), k), mz((0, 0, 1.60), (0, 0, 1.66), k), 34, 6 * k)
    return f


def s_f_ojos(act):
    A = el_fin(); r = vacio('cara'); n = lambda i, j, k: (26, 22, 32) if (i + j + k) % 4 else (40, 34, 50); e = .085; cuelga(voxeles(A, 'caraa', bloque({}, (-4, 0, 0), (4, 8, 5), n), e, (0, 0, 0), .01) + voxeles(A, 'ojosb', {(i, -1, k): (236, 120, 255) if i in (-4, 3) else (255, 220, 255) for i in (-4, -3, -2, 1, 2, 3) for k in (1,)}, e, (0, .06, 0), 0, True), r); m = vacio('quijada', (0, 0, 0), r); cuelga(voxeles(A, 'quij', bloque({}, (-4, 0, -3), (4, 8, 0), n), e, (0, 0, 0), .01), m); cuelga(voxeles(A, 'boca', bloque({}, (-3, 1, -4), (3, 7, 0), (120, 30, 170)), e, (0, 0, 0), 0, True), r); halo('aur', (0, 1.5, 0), 2.4, (170, 70, 255), .8); return (0, -3, 0), (0, 0, 0), 34


def f_ojos(sc, cam, r, d, tex):
    o, m = ob('cara'), ob('quijada'); ob('aur').location = (0, 3, 1.9)
    def f(t): k = entra(t, .22, .78, 1.7); b = sua(t, .18, .34); o.location = (.03 * b * sen(t * 95), 1.4 - 2.7 * k, 1.75 + .03 * b * sen(t * 83)); o.rotation_euler = (rad(4 * b), rad(8 * (1 - b)), 0); m.location = (0, 0, -.26 * b); camara(cam, (0, -2.5, 1.62), (0, 0, 1.80), 30, 5 * sen(t * 40) * k)
    return f


# ================= dia 100: la dragona =================
def s_g_llega(act): A = el_fin(); dragona(A, (0, 0, 0), 0, .19); steve(A, (-.7, 0), 0, ((4, 6), (4, 6)), sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), ESPADA, 'diamante', giro_=(0, 0, -80)); act('p', (.72, 0), 0, X.HOMBRO, 'chill'); polvo(14, (196, 176, 226), .40, 1, .4); return (0, -7, 1), (0, 0, 2), 32


def g_llega(sc, cam, r, d, tex):
    p = r['p']; S = St(); R = ob('dragona'); a = capta(p, X.HOMBRO); b = capta(p, con(X.MIEDO, D(muslo_L=(.35, -.75, -.8), muslo_R=(-.35, -.75, -.8), pierna_L=(-.1, .65, -.9), pierna_R=(.1, .65, -.9)), {'cabeza': ((1, 0, 0), 12), 'torso': ((1, 0, 0), 16)}, root=(0, 0, -.20))); L = sin_mundo('pol1_'); PA = 1.25
    def f(t):
        P.set_face('chill' if t < .75 else 'susto', tex); mezcla(p, a, b, rebote(t, .85, 1.1) if t > .85 else 0); pone(p, .72 + .01 * sen(t * 80) * (t > .9), 0, 0, 0); S.en(-.7, 0, 0, 0); S.bra('d', 72 + 60 * sua(t, 1.2, 1.5)); S.bra('i', 0, 4); S.cab(12 * sen(t * 2), -26 * sua(t, .8, 1.1)); hz = aletea(R, t, 7, 26, 30, 10 + 26 * sua(t, .7, 1.0), 14); R.location = (.6 * (1 - t), 30 - 27.5 * t, 5.2 + .5 * hz - .8 * sen(pi * c01(t / 1.7))); R.rotation_euler = (rad(-4), rad(6 * sen(t * 3)), 0); sopla(L, t - PA + .15, (0, 1.0, .1), 3.0, .8, 4); s = .05 * sua(t, .9, PA) * (1 - sua(t, 1.6, d)); k = sua(t, 0, d); camara(cam, mz((.3, -7.6, .55), (-.1, -7.2, .75), k), (s * sen(t * 77), 0, 2.45 + s * sen(t * 91)), 32, -4 + 6 * k)
    return f


def s_g_brinca(act): A = el_fin(); steve(A, (0, 0), 0, sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), ESPADA, 'diamante', giro_=(35, 0, 0)); polvo(12, (226, 220, 180), .36, 1, .8); act('p', (1.1, 1.6), -20, X.HOMBRO, 'susto'); return (0, -6, .6), (0, 0, 1.6), 32


def g_brinca(sc, cam, r, d, tex):
    S = St(); p = r['p']; L = sin_mundo('pol1_'); V = .36
    def f(t):
        P.set_face('susto', tex); pone(p, 1.05, 1.6, 0, -20); ag = sua(t, .05, .28) * (1 - sua(t, V, V + .06)); u = max(0, t - V); z = 7.6 * u - 2.6 * u * u; S.en(0, -2.2 * u, z - .10 * ag, 0, 12 * ag - 16 * sua(t, V, V + .3)); S.r.scale = (1 + .08 * ag, 1 + .08 * ag, 1 - .16 * ag + .06 * sua(t, V, V + .08)); S.bra('d', 40 * ag + 172 * sua(t, V - .02, V + .14)); S.bra('i', -50 * ag + 20, 20 * sua(t, V, V + .1)); S.p['d'].rotation_euler = (rad(-50 * sua(t, V, V + .2)), 0, 0); S.p['i'].rotation_euler = (rad(24 * sua(t, V, V + .2)), 0, 0); S.cab(0, -20 * sua(t, .1, .3)); sopla(L, t - V, (0, -.1, .1), 2.2, .5, 3); k = sale(t, V + .02, d, 1.6); camara(cam, (.25, -6.2 - 2.2 * k, .45 + 2.6 * k), (0, 0, 1.45 + z * .93), 32, 5 - 10 * sua(t, 0, d))
    return f


CORTA = .50
def s_g_cristal(act):
    C = X._fin(); bloque(C, (0, 3, 0), (2, 5, 7), 'obsidiana'); C[0, 3, 7] = C[1, 3, 7] = C[0, 4, 7] = C[1, 4, 7] = 'madre'; A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 9), 13, (150, 84, 214), .55); v = vacio('joya', (1, 3.7, 9.0)); q = luz('cristal_fin', (255, 190, 255)); cuelga([caja('joya_m', (0, 0, 0), (.95, .95, .95), q, 0, X.giro_c(45), th=.04)], v); halo('joyah', (1, 3.9, 9.0), 2.0, (255, 130, 255), .7); [cubo(A, f'as{i:02d}', (255, 200, 255) if i % 2 else (206, 96, 255), .22) for i in range(22)]; halo('flash', (1, 3.2, 9.0), 2.8, (255, 246, 255), 1.); halo('flash2', (5.5, 10.2, 8.6), 3.4, (255, 220, 255), 1.); steve(A, (0, 0), 90, sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), ESPADA, 'diamante', giro_=(60, 0, 0)); return (0, -4, 8.6), (.6, 3, 8.9), 32


def g_cristal(sc, cam, r, d, tex):
    S = St(); v, h, fl, f2 = ob('joya'), ob('joyah'), ob('flash'), ob('flash2'); A = lista('as'); otros = obs('cri511', 'cr511')
    def f(t):
        T = t - CORTA; k = sua(t, .22, .74); g = entra(t, CORTA - .12, CORTA + .02, 2); S.en(-3.4 + 8.0 * k, 2.6, 7.6 + 1.9 * sen(pi * k) - .4 * k, 72, 20); S.bra('d', 178 - 130 * g); S.bra('i', 60, 20); S.p['d'].rotation_euler = (rad(-46), 0, 0); S.p['i'].rotation_euler = (rad(40), 0, 0); S.cab(-10, 0); v.rotation_euler = (0, 0, t * 3); v.location.z = 9.0 + .1 * sen(t * 5); ver(v, T < 0); h.hide_render = T > .05
        fl.hide_render = not 0 <= T < .30; fl.scale = (.35 + 3.2 * max(0, T),) * 3; vuela(A, T, (1, 3.4, 9.0), 6.5, .75, 5, 7, -9); T2 = t - .84; f2.hide_render = not 0 <= T2 < .3; f2.scale = (.4 + 2.6 * max(0, T2),) * 3; esconde(otros, T2 > .04); s = .10 * amort(t, CORTA, 9, 50) + .07 * amort(t, .84, 9, 50); q = sua(t, 0, d); camara(cam, mz((-.6, -5.4, 8.3), (1.2, -5.0, 8.7), q), (mz((.6, 0, 9.1), (1.3, 0, 9.0), q)[0] + s, 0, 9.05 + s), 32, -6 + 12 * q)
    return f


TAJOS = (.40, .88, 1.42)
def s_g_pega(act): A = el_fin(); dragona(A, (0, 0, 0), 0, .20); [cubo(A, f'as{i:02d}', ((255, 220, 255), (206, 96, 255), (92, 234, 226))[i % 3], .16) for i in range(20)]; halo('chispa', (0, 0, 0), 1.5, (255, 246, 255), 1.); steve(A, (0, 0), 90, sonrie=True); en_puno(A, dict(brazo_d=ob('steve_brazo_d')), ESPADA, 'diamante', giro_=(60, 0, 0)); return (0, -8, 2), (0, 0, 3), 32


def g_pega(sc, cam, r, d, tex):
    S = St(); R = ob('dragona'); A = lista('as'); ch = ob('chispa')
    def f(t):
        n = sum(q <= t + .16 for q in TAJOS); i = max(0, n - 1); q = TAJOS[i]; s_ = 1 if i % 2 == 0 else -1; k = sua(t, q - .16, q + .12); fl = c01((t - q - .12) / .4); x = s_ * (-1.75 + 2.7 * k); z = 3.7 - 1.2 * k + .5 * fl - .9 * fl * fl; g = entra(t, q - .12, q + .04, 2); S.en(x, -.75, z, s_ * 52, 24 - 40 * k); S.bra('d', 176 - 140 * g, 0); S.bra('i', 40, 24); S.p['d'].rotation_euler = (rad(-50 + 30 * k), 0, 0); S.p['i'].rotation_euler = (rad(38), 0, 0); S.cab(-s_ * 20, 0)
        am = sum(amort(t, y, 7, 26) for y in TAJOS); u = max([y for y in TAJOS if y <= t], default=-9); hz = aletea(R, t, 5, 26, 26, 16 + 22 * max(0, math.exp(-(t - u) * 4) if t > u else 0), 12); R.location = (.35 * am * s_, 4.6 + .7 * sua(t, 1.42, 1.9), 3.0 + .5 * hz - .5 * sua(t, 1.45, d)); R.rotation_euler = (rad(-6 * am), rad(10 * am * s_), rad(9 * am * s_)); w = t - u; ch.hide_render = not 0 <= w < .16; ch.location = (.2 * s_, .55, 3.35); ch.scale = (.35 + 5 * max(0, min(w, .3)),) * 3; vuela(A, w, (.1 * s_, .6, 3.3), 5, .5, int(u * 10) if u > 0 else 0, 8); s = .09 * am; k = sua(t, 0, d); camara(cam, mz((-.8, -8.8, 2.0), (.7, -8.1, 2.4), k), (s, 0, 3.0 + s), 32, 7 * sen(t * 2.2 - 1))
    return f


PON = 1.98
def s_g_saca(act): A = el_fin(); dragona(A, (0, 0, 0), 0, .13); cama(A, (.62, .5, 0)); polvo(12, (226, 220, 180), .26, 1, .8); steve(A, (-3, 9), 180); act('p', (-.55, 0), 0, X.HOMBRO, 'chill'); return (0, -6, 1), (0, 0, 1.6), 34


def g_saca(sc, cam, r, d, tex):
    p = r['p']; S = St(); R = ob('dragona'); c = ob('cama'); L = sin_mundo('pol1_'); H = lambda g, i=0: con(X.HOMBRO, D(brazo_R=(-.30, .10, -1), antebrazo_R=(-.05, -.35, -1), mano_R=(0, -.2, -1)), {'cabeza': [((0, 0, 1), g), ((1, 0, 0), i)]}, curl=(.6, .3)); a, b, c0 = capta(p, H(34)), capta(p, H(-34)), capta(p, H(0, 4)); al = capta(p, con(X.HOMBRO, D(brazo_L=(.45, .15, 1), antebrazo_L=(-.05, .1, 1), mano_L=(0, 0, 1), brazo_R=(-.45, .15, 1), antebrazo_R=(.05, .1, 1), mano_R=(0, 0, 1)), curl=(.5, .5))); m = capta(p, con(espejo(X.MUESTRA), rot={'cabeza': ((0, 0, 1), 6)}))
    def f(t):
        P.set_face('chill' if t < 1.25 else 'decidido' if t < PON else 'feliz', tex)
        if t < 1.0: mezcla(p, a, b, sua(t, .35, .65))
        elif t < 1.35: mezcla(p, b, c0, sua(t, 1.0, 1.2))
        elif t < PON - .08: mezcla(p, c0, al, sua(t, 1.35, 1.65))
        else: mezcla(p, al, m, rebote(t, PON - .08, PON + .18))
        pone(p, -.55, 0, 0, 0); g = amort(t, PON, 12, 34); k = entra(t, PON - .30, PON, 2); ver(c, t > PON - .30); c.location = (.62, .5, 4.0 * (1 - k)); c.scale = (1 + .06 * g, 1 + .06 * g, 1 - .16 * g); c.rotation_euler = (rad(20 * (1 - k)), 0, 0); sopla(L, t - PON, (.62, -.6, .08), 1.4, .55, 4); hz = aletea(R, t, 7); q = t * 1.5; R.location = (4 * sen(q), 15 + 2 * cos(q), 6.2 + hz); R.rotation_euler = (0, rad(-12 * cos(q)), rad(80 * cos(q))); S.en(-1.8 + .6 * sen(t * 5), 11, 1.6 * abs(sen(t * 4.2)), 180); S.bra('d', 90 + 80 * sen(t * 16)); s = .04 * g; z = sua(t, 0, PON); y = sua(t, PON - .2, PON + .3); camara(cam, mz(mz((-.3, -3.9, 1.35), (-.45, -3.4, 1.4), z), (.15, -6.9, 1.35), y), mz((-.50, 0, 1.55), (.22, 0, 1.75 + s), y), 34, 3 - 4 * y)
    return f


DUERME = {**hoja.IDLE, 'dirs': {**hoja.IDLE['dirs'], **D(brazo_L=(.45, -.35, -1), antebrazo_L=(-.5, -.6, -.5), brazo_R=(-.45, -.35, -1), antebrazo_R=(.5, -.6, -.5))}, 'rot': {'torso': ((1, 0, 0), 24), 'pecho': ((1, 0, 0), 16), 'cabeza': ((1, 0, 0), 14)}}
def acostado(act, A, dr=.15):
    dragona(A, (.1, 6.2, 3.0), 0, dr, 30, 14, -2); cama(A, (0, 0, 0)); v = vacio('manta'); cuelga(voxeles(A, 'cobija', bloque({}, (0, 0, 0), (17, 17, 9), lambda i, j, k: None if k > (8 if j < 6 else 5) else (206, 46, 44) if (i + j) % 5 else (190, 38, 40)), 1 / 16, (-.53, -1.02, .53), .012), v); act('p', (0, -.94), 0, DUERME, 'cansado')


def tumba(p, z=0., g=0.): p.matrix_world = Matrix.Translation((0, -1.08, .66 + z)) @ Matrix.Rotation(rad(-83 + g), 4, 'X')
def s_g_rinde(act): A = el_fin(); acostado(act, A); polvo(10, (244, 240, 236), .24, 1, .8); steve(A, (-1.55, 4), 30); return (.5, -6.6, 3.7), (.05, .6, 1.75), 32


def g_rinde(sc, cam, r, d, tex):
    p = r['p']; S = St(); R = ob('dragona'); v = ob('manta'); L = sin_mundo('pol1_'); a = capta(p, con(DUERME, D(brazo_L=(1, -.2, .5), brazo_R=(-1, -.2, .5), antebrazo_L=(.8, -.2, .7), antebrazo_R=(-.8, -.2, .7)))); b = capta(p, DUERME); C_ = .30; M_ = .78
    def f(t):
        P.set_face('feliz' if t < 1.1 else 'cansado', tex); k = entra(t, 0, C_, 2); g = amort(t, C_, 10, 30); mezcla(p, a, b, sua(t, C_ + .1, C_ + .35)); tumba(p, 1.7 * (1 - k) + .10 * abs(g), 14 * (1 - k)); q = entra(t, M_ - .28, M_, 2); ver(v, t > M_ - .28); w = amort(t, M_, 12, 34); v.location = (0, 0, 2.4 * (1 - q)); v.scale = (1 + .05 * w, 1, 1 - .10 * w); sopla(L, t - C_, (0, -.8, .6), 1.1, .5, 3); hz = aletea(R, t, 6, 30, 22, 8, 16); R.location = (.1, 9 - 1.9 * sua(t, .5, d), 4.4 - .8 * sua(t, .5, d) + .5 * hz); R.rotation_euler = (0, 0, 0); S.en(-1.5, 3.6, 0, 20); S.bra('d', 160 * sua(t, 1.1, 1.3), -8); S.bra('i', 160 * sua(t, 1.1, 1.3), -8); S.cab(0, 8); k = sua(t, 0, d); camara(cam, mz((.9, -7.2, 3.3), (.25, -6.5, 2.9), k), mz((-.05, .4, 1.55), (-.05, .5, 1.75), k), 32, 4 - 5 * k)
    return f


def s_g_dato(act): A = el_fin(); acostado(act, A, .165); steve(A, (-1.5, 3), 0); halo('brasa', (0, -.2, .35), 1.3, (255, 246, 214), 1.); return (.5, -5, 3), (0, .6, 1.4), 32


def g_dato(sc, cam, r, d, tex):
    p = r['p']; S = St(); R = ob('dragona'); a = capta(p, DUERME); b = capta(p, con(DUERME, rot={'torso': ((1, 0, 0), 28), 'pecho': ((1, 0, 0), 20), 'cabeza': ((1, 0, 0), 12)})); v = ob('manta'); br = ob('brasa'); EX = en('g5', 'explotan', 'g_dato'); ob('brasa').location = (0, 0, 0)
    def f(t):
        P.set_face('cansado', tex); re = .5 + .5 * sen(t * 3.2); mezcla(p, a, b, re); tumba(p); v.scale = (1, 1, 1 + .05 * re); hu = sen(t * 7) * (t < 3.2); hz = aletea(R, t, 5, 30, 14, 6 + 5 * max(0, hu), 30); R.location = (.05 + .06 * sen(t * 2), 5.6 - .9 * sua(t, .2, 1.8), 3.25 - .36 * sua(t, .2, 1.8) + .10 * hz + .03 * hu); R.rotation_euler = (rad(2), 0, 0); c = sua(t, 1.3, 2.2); par = t > 3.35; q = 0 if par else t; S.en(-1.62 + .12 * sen(q * 17), 5.6 - 3.2 * c, .22 * abs(sen(q * 9)), 14 * sen(q * 6)); S.anda(q * 15, 34 if t < 2.2 else 8, ''); [S.bra(k, 165 + 22 * sen(q * 21 + s), -10) for k, s in (('d', 0), ('i', 2))]; S.cab(18 * sen(q * 13), 6)
        w = entra(t, d - .28, d, 2); br.hide_render = w <= 0; br.location = (0, -.4 * w, .3 * w); br.scale = (max(.01, 1.6 * w),) * 3; k = sua(t, 0, 3.3); camara(cam, mz((.75, -5.8, 2.7), (.12, -4.1, 2.2), k), mz((-.05, .5, 1.65), (0, .5, 1.50), k), 32, 3 - 3 * k)
    return f


def s_g_bum(act):
    A = el_fin(); dragona(A, (0, 0, 0), 0, .17); [cubo(A, f'as{i:02d}', ('lana_r', 'lana_b', 'tablas', 'fin')[i % 4], .34) for i in range(34)]; steve(A, (-1.5, 1), 0); g = np.random.default_rng(4)
    for i in range(16): halo(f'fu{i:02d}', (0, 0, 0), g.uniform(1.0, 2.2), ((255, 250, 226), (255, 206, 92), (255, 136, 44), (112, 84, 110))[i // 4], .95)
    halo('onda', (0, 0, 0), 3.0, (255, 255, 246), 1.); [halo(f'rayo{i}', (0, 0, 0), 1.2, (226, 140, 255), .9) for i in range(6)]; return (0, -14, 2), (0, 0, 4), 32


def g_bum(sc, cam, r, d, tex):
    S = St(); R = ob('dragona'); A = lista('as'); F = sin_mundo('fu'); on = ob('onda'); Y = obs('rayo'); g = np.random.default_rng(7); I = [(g.uniform(0, 2 * pi), g.uniform(.2, 1), g.uniform(.2, 1.3)) for _ in F]
    def f(t):
        vuela(A, t, (0, 0, .6), 9.5, 1.38, 6, 9); hz = aletea(R, t, 16, 30, 40, 40); k = sale(t, 0, d, 1.6); R.location = (.4 + 1.4 * k, 3.2 + 3 * k, 2.6 + 6.4 * k); R.rotation_euler = (rad(150 * k), rad(70 * k), rad(120 * k)); R.scale = (max(.02, 1 - sua(t, .95, 1.3)),) * 3
        for i, o in enumerate(F): a, w, h = I[i]; c = i // 4; k = sale(t, .02 * c, .5 + .2 * c, 2.5); o.location = (3.0 * w * k * cos(a), -.5 - .1 * c, .8 + (1.4 + .7 * c) * h * k * 1.7 + (1.0 * t if c == 3 else 0)); fin = (.34, .56, .95, 2.3)[c]; o.scale = (max(.01, (.25 + 1.0 * k) * (1 - c01((t - fin * .55) / (fin * .45)))),) * 3; o.hide_render = t > fin
        on.hide_render = t > .26; on.location = (0, -1.2, 1.4); on.scale = (.5 + 6 * t,) * 3
        for i, o in enumerate(Y): u = c01((t - .85 - .04 * i) / .4); o.hide_render = not 0 < u < 1; a = i * pi / 3 + 1; o.location = tuple(np.array(R.location) + [2.2 * u * cos(a), -1.5, 2.2 * u * sen(a)]); o.scale = (.8 * (1 - u) + .1,) * 3
        S.en(-1.6 - 4.2 * t, 1 - 1.5 * t, .4 + 6.4 * t - 4.0 * t * t, 0); S.r.rotation_euler = (rad(200 * t), rad(-420 * t), 0); S.bra('d', 170); S.bra('i', 170); s = .35 * math.exp(-t * 3.4); q = sale(t, 0, d, 2); camara(cam, mz((.6, -9.5, 1.4), (0, -14.5, 1.8), q), (s * sen(t * 71), 0, 3.4 + s * sen(t * 87)), 32, 14 * s * sen(t * 60))
    return f


def s_g_dormido(act):
    C = X._fin(); [C.__setitem__((i, j, -1), 'ceniza') for i in range(-4, 5) for j in range(-4, 6) if math.hypot(i, j - .5) < 3.6 + .6 * sen(i * 3 + j) and (i, j, -1) in C]; A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 9), 13, (150, 84, 214), .55); v = vacio('manta'); cuelga(voxeles(A, 'cobija', bloque({}, (0, 0, 0), (17, 17, 9), lambda i, j, k: None if k > (8 if j < 6 else 5) or (i * 7 + j * 3) % 19 == 0 or (j < 3 and i > 11) else (64, 40, 44) if (i * 5 + j * 11) % 7 < 2 else (176, 40, 40)), 1 / 16, (-.53, -1.02, .02), .012), v); act('p', (0, -.94), 0, DUERME, 'cansado'); [halo(f'tizne{i}', (0, 0, 0), q, (34, 28, 36), .62) for i, q in enumerate((.055, .045, .05))]; [halo(f'hu{i}', (0, 0, 0), .5, (120, 108, 128), .5) for i in range(9)]; e = luz('orbe', (190, 255, 110)); [cubo(A, f'xp{i:02d}', (186, 255, 96) if i % 2 else (236, 255, 130), .12) for i in range(26)]; steve(A, (-1.35, 1.0), -24); [cubo(A, f'pt{i}', ('tablas', 'lana_r', 'ceniza')[i % 3], .26) for i in range(7)]; return (.5, -5, 2.6), (0, .4, 1.2), 32


def g_dormido(sc, cam, r, d, tex):
    p = r['p']; S = St(); a = capta(p, DUERME); b = capta(p, con(DUERME, rot={'torso': ((1, 0, 0), 28), 'pecho': ((1, 0, 0), 20), 'cabeza': ((1, 0, 0), 12)})); v = ob('manta'); Xp = lista('xp'); H = obs('hu'); g = np.random.default_rng(3); I = [(g.uniform(-2.4, 2.4), g.uniform(-.8, 3), g.uniform(.0, 1.6), g.uniform(3, 6.5)) for _ in Xp]; DO = en('g6', 'dormido', 'g_dormido'); Z = obs('tizne')
    for i in range(7): o = ob(f'pt{i}'); q = i * 2.4; o.location = (1.9 * cos(q) + .2, .9 + 1.7 * sen(q), .12); o.rotation_euler = (q, q * 2, q)
    def f(t):
        P.set_face('cansado', tex); re = .5 + .5 * sen(t * 3.2); mezcla(p, a, b, re); p.matrix_world = Matrix.Translation((0, -1.08, .16)) @ Matrix.Rotation(rad(-83), 4, 'X'); bpy.context.view_layer.update(); v.scale = (1, 1, 1 + .06 * re); cb = p.matrix_world @ p.pose.bones['cabeza'].head
        for o, q in zip(Z, ((.085, -.20, .14), (-.09, -.20, .06), (.02, -.16, .24))): o.location = tuple(cb + Vector(q))
        for o, (x, y, t0, z0) in zip(Xp, I): z = max(.08, z0 + 1.5 - 3.1 * max(0, t - t0 * .5)); o.location = (x, y, z + .05 * sen(t * 6 + x * 5)); o.rotation_euler = (t * 2, t * 3, x)
        for i, o in enumerate(H): u = (t * .35 + i / 9) % 1; q = i * 2.1; o.location = (1.5 * cos(q), 1.4 + 1.2 * sen(q), .2 + 2.6 * u); o.scale = (.4 + 1.6 * u * (1.2 - u),) * 3
        S.en(-1.02, 1.25, 0, -26 - 10 * sua(t, DO + .3, DO + .6)); S.bra('d', 0, 4); S.bra('i', 0, 4); k = sua(t, .4, .7); S.cab(24 * k - 34 * sua(t, DO + .35, DO + .6), 22 * k - 20 * sua(t, DO + .35, DO + .6)); z = sua(t, 0, d); camara(cam, mz((.9, -5.6, 3.2), (.25, -4.3, 2.5), z), mz((-.1, .4, 1.15), (-.22, .5, 1.05), z), 32, 4 - 5 * z)
    return f


# ================= cierre =================
def verde(A, c, g=0, e=.066):
    """Monstruo verde que silba; 'blanco' es su version a punto de tronar."""
    r = vacio('verdoso', c); r.rotation_euler = (0, 0, rad(g)); C = bloque({}, (-4, -2, 6), (4, 2, 18), 'verde'); bloque(C, (-4, -4, 18), (4, 4, 26), 'verde'); [bloque(C, (x, y, 0), (x + 4, y + 4, 6), 'verde') for x in (-4, 0) for y in (-6, 2)]; n = (24, 34, 26); [C.__setitem__((i, -4, k), n) for i, k in [(-3, 23), (-2, 23), (1, 23), (2, 23), (-3, 22), (-2, 22), (1, 22), (2, 22), (-1, 21), (0, 21), (-2, 20), (-1, 20), (0, 20), (1, 20), (-2, 19), (1, 19)]]; cuelga(voxeles(A, 'vd', C, e, (0, 0, 0), .01), r); b = vacio('blanco', (0, 0, 0), r); cuelga(voxeles(A, 'vb', {k: (250, 255, 250) for k in C}, e * 1.03, (0, 0, -.02), 0, True), b); return r


def huevo(A):
    r = vacio('huevo'); C = {(i, j, k): (150, 70, 220) if (i * 5 + j * 3 + k * 7) % 13 == 0 else (30, 22, 42) for i in range(-5, 5) for j in range(-5, 5) for k in range(12) if ((i + .5) / 4.6)**2 + ((j + .5) / 4.6)**2 + ((k - 4.6) / (7.2 if k > 4 else 5.2))**2 < 1}; cuelga(voxeles(A, 'huevo_m', C, .042, (0, 0, 0), .008), r); return r


ABRAZA = con(X.HOMBRO, D(brazo_L=(.40, -.15, -1), brazo_R=(-.40, -.15, -1), antebrazo_L=(-.25, -1, -.35), antebrazo_R=(.25, -1, -.35), mano_L=(-.5, -1, -.2), mano_R=(.5, -1, -.2)), {'cabeza': ((0, 0, 1), -10)}, curl=(.3, .3))
def s_g_casa(act): A, _ = aldea(mansion=False); choza(A, (-1.8, 3.2, 0)); huevo(A); verde(A, (-3, 6, 0), 0); steve(A, (-.75, 0), 14, sonrie=True); act('p', (.70, 0), -10, ABRAZA, 'feliz'); return (0, -7, 1.3), (0, 0, 1.7), 34


def g_casa(sc, cam, r, d, tex):
    p = r['p']; S = St(); h = ob('huevo'); a = capta(p, ABRAZA); b = capta(p, con(ABRAZA, rot={'cabeza': [((0, 0, 1), 0), ((1, 0, 0), 14)], 'torso': ((1, 0, 0), 8)})); vd = ob('verdoso'); EL = en('g7', 'él', 'g_casa'); CI = en('g7', 'cien', 'g_casa', 1); ver(ob('blanco'), False)
    def f(t):
        P.set_face('feliz' if t < CI else 'cansado', tex); mezcla(p, a, b, sua(t, CI, CI + .3)); pal = max(0, sen((t - EL) * 10)) * (EL < t < CI); pone(p, .70 + .03 * pal, 0, .02 * abs(sen(t * 5)) * (t < CI), -10); bpy.context.view_layer.update(); c1, _ = E.en_mano(p, 'L'); c2, _ = E.en_mano(p, 'R'); q = (c1 + c2) / 2; h.scale = (.78,) * 3; h.location = (q[0], q[1] - .02, q[2] - .06); h.rotation_euler = (0, rad(4 * sen(t * 5)), 0)
        S.en(-.62, 0, .03 * abs(sen(t * 5)) * (t < EL), 14 + 30 * sua(t, EL - .2, EL)); S.bra('d', 4, 4); S.bra('i', (60 + 26 * pal) * sua(t, EL - .2, EL) * (1 - sua(t, CI + .1, CI + .3)), 4); S.cab(8 * sen(t * 2.4), 0); k = sua(t, 3.5, 4.8); vd.location = (-2.7 + 1.25 * k, 3.0, .05 * abs(sen(t * 12)) * (0 < k < 1)); vd.rotation_euler = (0, 0, rad(30)); z = sua(t, 0, d); camara(cam, mz((.6, -5.6, 1.05), (-.15, -7.2, 1.35), z), mz((.05, 0, 1.55), (-.12, 0, 1.75), z), 34, 3 - 4 * z)
    return f


TRUENO = 1.16
def s_g_choza(act):
    A, _ = aldea(mansion=False); choza(A, (-2.5, 3.2, 0)); verde(A, (-1.2, 2.2, 0), -10); [cubo(A, f'as{i:02d}', 'tierra' if i % 5 else 'tablas', .42) for i in range(30)]; [cubo(A, f'cr{i}', 'ceniza', 1.) for i in range(9)]; g = np.random.default_rng(4)
    for i in range(16): halo(f'fu{i:02d}', (0, 0, 0), g.uniform(.9, 1.7), ((255, 250, 226), (255, 206, 92), (255, 136, 44), (132, 112, 122))[i // 4], .95)
    steve(A, (-1.3, -1.2), 168); act('p', (.95, -1.1), 190, X.HOMBRO, 'feliz'); return (0, -8, 1.5), (0, 0, 2), 34


def g_choza(sc, cam, r, d, tex):
    p = r['p']; S = St(); vd, bl, cs, ho = ob('verdoso'), ob('blanco'), ob('casucha'), ob('horno'); A = lista('as'); F = sin_mundo('fu'); a = capta(p, X.HOMBRO); b = capta(p, X.MIEDO); c = capta(p, con(X.HOMBRO, D(brazo_R=(-.30, .05, -1), antebrazo_R=(-.05, -.2, -1), mano_R=(0, -.1, -1), brazo_L=(.30, .05, -1), antebrazo_L=(.05, -.2, -1), mano_L=(0, -.1, -1)), {'cabeza': ((1, 0, 0), 8), 'torso': ((1, 0, 0), 6)}, curl=(.3, .3))); g = np.random.default_rng(7); I = [(g.uniform(0, 2 * pi), g.uniform(.2, 1), g.uniform(.2, 1.3)) for _ in F]; ce = np.array([.1, 4.4, 0])
    for i in range(9): ob(f'cr{i}').location = (-1.4 + (i % 3) * 1.0, 4.2 + (i // 3) * 1.0, -.47 + .02 * (i % 2))
    def f(t):
        T = t - TRUENO; P.set_face('feliz' if T < 0 else 'susto' if t < 2.35 else 'cansado', tex); vu = sua(t, 2.25, 2.60); mezcla(p, a, b, rebote(t, TRUENO, TRUENO + .15) if T > 0 else 0) if t < 2.2 else mezcla(p, b, c, sua(t, 2.2, 2.5)); pone(p, .95, -1.1, .12 * max(0, sen(pi * c01(T / .25))) * (T > 0), 190 - 178 * vu)
        k = sua(t, 0, .55); vd.location = (-2.6 + 2.0 * k, 3.4, .05 * abs(sen(t * 13)) * (k < 1)); vd.rotation_euler = (0, 0, rad(70 * (1 - k) - 6)); hi = sua(t, .60, TRUENO); vd.scale = (1 + .28 * hi, 1 + .28 * hi, 1 + .10 * hi); ver(vd, T < 0); ver(bl, T < 0 and t > .6 and int((t - .6) * 13) % 2 == 0); ver(cs, T < 0); [ver(ob(f'cr{i}'), T >= 0) for i in range(9)]; q = amort(t, TRUENO, 7, 30); ho.location = (-.35, 3.4, .25 * max(0, sen(pi * c01(T / .35))) * (T > 0)); ho.rotation_euler = (0, rad(6 * q), 0)
        vuela(A, T, tuple(ce + [0, -.6, 1.0]), 6.5, 1.1, 6, 10)
        for i, o in enumerate(F): w_, w, h = I[i]; cc = i // 4; k = sale(T, .02 * cc, .45 + .2 * cc, 2.5); o.location = (ce[0] + 2.1 * w * k * cos(w_), 2.6 - .1 * cc, .8 + (1.0 + .5 * cc) * h * k * 1.5 + (.8 * T if cc == 3 else 0)); fin = (.30, .50, .72, 1.25)[cc]; o.scale = (max(.01, (.25 + k) * (1 - c01((T - fin * .5) / (fin * .5)))),) * 3; o.hide_render = not 0 <= T < fin
        S.en(-1.15, -1.2, 0, 168 - 8 * sua(t, 2.4, 2.6)); S.bra('d', 0, 4 + 40 * sua(T, 0, .15) * (T > 0) * (1 - sua(t, 2.2, 2.4))); S.bra('i', 0, 4 + 40 * sua(T, 0, .15) * (T > 0) * (1 - sua(t, 2.2, 2.4))); S.cab(-54 * sua(t, 2.45, 2.7), 0); s = .13 * q; z = sua(t, 0, 1.0); y = sua(t, 2.2, 2.75); camara(cam, mz(mz((.2, -8.6, 1.5), (-.05, -8.9, 1.6), z), (.55, -5.9, 1.45), y), mz(mz((-.1, 0, 1.85), (-.05, 0, 1.95 + s), z), (.45, 0, 1.55), y), 34, 3 - 4 * z + 25 * s)
    return f


ARMA = {n: (globals()['s_' + n], globals()[n]) for n in PL if n[0] in 'fg' and 's_' + n in globals()}
if __name__ == '__main__': corre(ARMA, PL, sys.argv)
