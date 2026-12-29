"""El Muro de Invierno, la Garganta de Fuego, la armadura y el examen de Bruno: python cuerpo_2.py SALIDA plano..."""
from motor import *
import estilo as X_
PX = {n: con_({**X_.POSE[n], 'rot': {}}) for n in ('itzel', 'tadeo', 'nara', 'ciro', 'bruno')}; exp_ = lambda s, v=7: math.exp(-max(0, s) * v) * (s >= 0)


# ---------- el Muro de Invierno ----------
def n_muro(cam, d, q):
    ni = invierno(True); n = Fi('nara', (-.62, -.5), 170); h = Fi('chispa', (.55, -.6), 180); T1 = q('n1', 'un') 
    def f(t):
        ni(t, (0, 0, 0)); n.pone(PX['nara'], con_(PX['nara'], rot=ARRIBA), sua(t, T1 - .3, T1 + .4)); h.pone(PARADO, con_(PARADO, rot={'cabeza': ((1, 0, 0), 34), 'torso': ((1, 0, 0), 6)}), sua(t, T1 - .2, T1 + .5)); h.cola(t); z = sua(t, T1 - .5, d); con_cam(cam, (.15, -5.6, 1.5), (.2, -8.0, .55), z, (0, .6, 1.25), (0, 1.4, 3.9), 33)
    return f


def n_pega(cam, d, q):
    ni = invierno(); h = Fi('chispa', (-.42, -.10), 72); G_ = (R.gotas(8), sorted(obs('gota'), key=lambda o: o.name))[1]; L = bolas('hie', 14, (232, 250, 255), .03); T1 = q('n2', 'el') if 0 else q('n2', 'muro') - .15; fr = halo('fr', (0, 0, 0), .30, (240, 252, 255), .8); DU = con_(PARADO, D(brazo_R=(-.30, -.70, -.40), antebrazo_R=(.25, -.70, .60), mano_R=(.3, -.3, .9), brazo_L=(.30, -.65, -.45), antebrazo_L=(-.45, -.80, .25), mano_L=(-.5, -.5, .3)), rot={'torso': ((1, 0, 0), 14), 'cabeza': ((1, 0, 0), 14)}, curl=(.6, 1)); V = 4.6
    def f(t):
        ni(t)
        if t < T1: u = (t * V) % 1; k = abs(((t * V + .5) % 1) * 2 - 1); h.pone(PUNO, PUNO2, k, cara='decidido' if t < T1 * .6 else 'dolor'); s = u / V; gol = h.mano('L' if int(t * V + .5) % 2 == 0 else 'R', 1.3)
        else: s = 9; gol = Vector((0, 0, -9)); h.pone(PUNO, DU, rebote(t, T1, T1 + .22), cara='dolor'); h.r.location.x += .012 * sen(t * 60) * (t < T1 + .8); bpy.context.view_layer.update()
        h.cola(t); p = Vector((ni.p0[0] + .02, ni.p0[1], gol.z)) + Vector(ni.n) * .1; estalla(L, s if s < .2 else -1, p, 2.0, .2, 2., int(t * V)); fr.location = p; fr.scale = (max(.001, 1 - s * 7),) * 3; hd = h.en('cabeza', k=.7)
        for i, o in enumerate(G_): y = (t * 1.6 + i * .618) % 1; a = pi * ((i * .381) % 1); o.location = hd + Vector(((.12 + .4 * y) * cos(a), -.25, .1 + .45 * y - .9 * y * y)); ye(o, 0, t > T1)
        con_cam(cam, (-.35, -5.2, 1.35), (-.25, -4.4, 1.30), sua(t, 0, d), (-.05, .1, 1.08), (-.05, .1, 1.10), 33, t=t, r=.03 * exp_(s, 14))
    return f


TOCA = con_(PARADO, D(brazo_R=(-.25, -.95, .0), antebrazo_R=(.10, -1, .08), mano_R=(.05, -1, .05), brazo_L=(.40, .10, -1)), curl=(.5, 1), dedo='R')
def n_mira(cam, d, q):
    ni = invierno(); n = Fi('nara', (-.62, -.22), 72, arma=False); h = Fi('chispa', (-1.35, 1.2), 60); T1 = q('n3', 'luego') ; T2 = q('n3', 'tocó') + .10; CR = con_(PARADO, D(brazo_L=(.45, .25, -.95), antebrazo_L=(-.45, .55, -.5), brazo_R=(-.45, .25, -.95), antebrazo_R=(.45, .55, -.5)), curl=(.8, .8)); br = halo('brt', (0, 0, 0), .5, (190, 240, 255), .95); de = destello('brd', (0, 0, 0), .30, luz('brm', (255, 255, 255)), .08)
    def f(t):
        ni(t); n.pasos(t, [CR, (T1, con_(CR, rot={'cabeza': ((0, 1, 0), 6)}), .3), (T2 - .35, TOCA, .35)], x=-.62 + .06 * sua(t, T2 - .3, T2)); n.cara('serio' if t < T2 - .3 else 'calma'); n.r.rotation_euler.z += 0; h.pone(RODI, con_(RODI, rot={'cabeza': ((0, 1, 0), 16), 'torso': ((1, 0, 0), 8)}), sua(t, .4, 1.2), cara='cansado'); s = t - T2; c = n.mano('R', 2.9); k = (s > 0) * (.4 + .6 * exp_(s, 3)); br.location = c; de.location = c + Vector((0, -.1, 0))
        for o in (br, de): o.scale = (max(.001, k),) * 3; ye(o, 0, k > 0)
        z = sua(t, T1, T2 + .2); con_cam(cam, (-.45, -4.9, 1.55), (-.10, -3.7, 1.60), z, (-.45, 0, 1.15), (-.12, -.1, 1.30), 33)
    return f


def _rajas(ni, c, n=7, L_=7.4, sem=2):
    """Grietas que suben por el muro en tramos que se van encendiendo: [(objeto, orden)]."""
    g = np.random.default_rng(sem); m = luz('raja', (34, 70, 150)); O_ = []
    for i in range(n):
        a = pi / 2 + (i - (n - 1) / 2) * .34; p = np.zeros(2); k = 13; w = .055 if i == n // 2 else .034; largo = L_ * (1 if i == n // 2 else g.uniform(.35, .75))
        for j in range(k):
            b = a + g.uniform(-.6, .6); r = p + largo / k * np.array([cos(b), sen(b)]); u = np.array([-sen(b), cos(b)]) * w * (1 - .8 * j / k); u2 = u * .85; P_ = [p + u, p - u, r - u2, r + u2]; o = objeto(f'raja{i}_{j}', [(c[0] + e[0], c[1], c[2] + e[1]) for e in P_], [(0, 1, 2, 3)], m, th=0, fuera=False); O_.append((o, j + i * .3)); p = r
    return O_


def n_rompe(cam, d, q):
    """La grieta corre desde un punto y parte el muro entero."""
    ni = invierno(True); n = Fi('nara', (-.45, .02), 178, arma=False); h = Fi('chispa', (.85, -.9), 196); c = (-.42, .56, 1.42); RA = _rajas(ni, c); T1 = q('n4', 'punta') - .5; T2 = q('n4', 'saber') + .05; pun = halo('pun', (c[0], c[1] - .05, c[2]), .45, (190, 240, 255), .9); lu = halo('sol_', (0, 9, 4.5), 9, (255, 244, 200), .95); g = np.random.default_rng(7); PE = []
    for i in range(34): o = roca(f'pe{i}', (0, 0, 0), (g.uniform(.12, .5),) * 3, ni.h2, 200 + i, 14, .014, base=False); PE.append((o, g.uniform(-1.9, 1.9), g.uniform(1.2, 9), g.uniform(-1.3, 1.3), g.uniform(-1.6, -.2), g.uniform(-3, 3)))
    N = nube(14, (240, 250, 255), .55, 5, .85); mu = ni.mu; b0 = [o.location.copy() for o in mu]
    def f(t):
        ni(t); s = t - T2; n.pasos(t, [con_(TOCA, rot={'cabeza': ((0, 1, 0), 0)}), (T2 + .5, con_(FIRME_, rot=ARRIBA), .4)]); h.pasos(t, [con_(PARADO, rot=ARRIBA), (T1 + .3, con_(SALTO, D(muslo_L=(.24, -.2, -1), pierna_L=(.05, .1, -1), muslo_R=(-.24, .1, -1), pierna_R=(-.05, .1, -1))), .2), (T2 + 1.2, con_(PARADO, rot=ARRIBA), .5)]); h.cola(t)
        for o, k in RA: ye(o, 0, t > .25 + k * .085 * (1 if t < T1 else 1) and s < .12)
        pun.scale = (1 + .2 * sen(t * 12),) * 3; ye(pun, 0, s < .1)
        for i, (o, b) in enumerate(zip(mu, b0)):
            if i < 2: sg = -1 if i == 0 else 1; k = max(0, s); o.location = b + Vector((sg * 1.05 * k**1.7, .6 * k, -.5 * k * k)); o.rotation_euler = (rad(-3 * k), rad(sg * 13 * min(k, 3)**1.4), 0)
        for o, x, z, vx, vy, w in PE:
            y = s - .04 * (9 - z) * .4; r = max(0, y); zz = z + .6 * r - 4.9 * r * r; ye(o, 0, y > 0); o.location = (x + vx * r, .4 + vy * r, max(.12, zz)); o.rotation_euler = (w * min(r, 1.2), w * .7 * min(r, 1.2), 0)
        ye(lu, 0, s > 0); lu.scale = (max(.001, sua(s, 0, .9)),) * 3; sopla(N, s - .5, (0, .6, .1), 2.6, 1.3, 5); z = sua(t, .2, T1 + .3); con_cam(cam, (-.2, -3.4, 1.5), (.25, -7.6, 1.0), z, (-.4, .5, 1.45), (.05, 1.2, 3.1), 33, t=t, r=.10 * exp_(s, 3) + (.02 if .3 < t < T2 else 0))
    return f


# ---------- la Garganta de Fuego ----------
def salto_(t, t0, dur, a, b, alto=.9): u = c01((t - t0) / dur); return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, alto * 4 * u * (1 - u), u
def c_ciro(cam, d, q):
    ar = fuego(); c = Fi('ciro', PASOS[5], 0, z=.06); h = Fi('chispa', (-.0, -1.45), 180, z=.06); J = bolas('ch', 14, (255, 200, 90), .03); T0 = .35; H_ = .52; T1 = q('c1', 'escorpión') + .3; G_ = (R.gotas(8), sorted(obs('gota'), key=lambda o: o.name))[1]; S1 = con_(SALTO, {k: PX['ciro']['dirs'][k] for k in ('brazo.R', 'antebrazo.R', 'mano.R')}, curl=(.3, 1)); CA = con_(AGACHA, {k: PX['ciro']['dirs'][k] for k in ('brazo.R', 'antebrazo.R', 'mano.R')}, curl=(.6, 1)); Q_ = [PASOS[5], PASOS[4], PASOS[3], PASOS[2], PASOS[1]]
    def f(t):
        ar(t); i = min(3, max(0, int((t - T0) / H_))); u0 = T0 + i * H_; fin = t > T0 + 4 * H_
        if t < T0: c.pone(PX['ciro'], CA, sua(t, .05, T0)); c.va(*Q_[0], g=0)
        elif not fin: x, y, z, u = salto_(t, u0, H_ * .82, Q_[i], Q_[i + 1]); c.pone(CA, S1, sen(pi * u)**.6); c.va(x, y, 0, .06, sube=z)
        else: c.pasos(t, [CA, (T0 + 4 * H_, PX['ciro'], .35, rebote)], x=Q_[4][0], y=Q_[4][1], g=10)
        c.cara('decidido' if not fin else 'sonrisa'); s = t - u0; estalla(J, s if T0 < t and not fin and i > 0 else -1, (*Q_[i], .1), 1.4, .4, 3., i); w = t - q('c1', 'lava' ) if 0 else t; h.pasos(t, [con_(PARADO, rot=ABAJO), (.9, con_(PARADO, rot={'cabeza': ((1, 0, 0), -4)}), .4), (q('c1', 'piedra'), con_(PARADO, rot={'cabeza': ((1, 0, 0), 26), 'torso': ((1, 0, 0), 10)}), .4), (q('c2', 'lava'), con_(PARADO, D(brazo_L=(.55, -.30, -.55), antebrazo_L=(-.45, -.40, .80)), rot={'cabeza': ((0, 0, 1), 0)}, curl=(.5, .4)), .4)]); h.cola(t); hd = h.en('cabeza', k=.7)
        for i_, o in enumerate(G_): y = (t * 1.2 + i_ * .618) % 1; a = pi * ((i_ * .381) % 1); o.location = hd + Vector(((.14 + .3 * y) * cos(a), -.25, .1 + .35 * y - .9 * y * y)); ye(o, 0, t > q('c2'))
        z = sua(t, T1, d); con_cam(cam, (.75, -6.4, 2.3), (.55, -5.3, 1.75), sua(t, 0, d), (.15, 2.5, 1.25), (.12, .8, 1.10), 33)
    return f


def c_chancla(cam, d, q):
    """La chancla se ablanda: da un paso y se estira como queso."""
    ar = fuego(); h = Fi('chispa', PASOS[0], 90, z=.06); T1 = q('c2', 'ablanda') - .1; LEV = con_(PARADO, D(muslo_L=(.16, -.95, -.45), pierna_L=(.04, .10, -1), pie_L=(.05, -1, -.10), muslo_R=(-.14, .02, -1), pierna_R=(-.02, .05, -1))); ne = M('queso', (74, 70, 92), niebla=False, sombra=False); H_ = [cil(f'q{i}', (0, 0, 0), (0, 0, 1), .020 - .003 * (i % 3), ne, n=8, th=0) for i in range(6)]; ch = bola('charco', (0, 0, 0), .17, ne, .004, .10); hu = nube(8, (226, 200, 206), .10, 2, .55); g = np.random.default_rng(4); of = [(g.uniform(-.10, .10), g.uniform(-.04, .04)) for _ in H_]
    def f(t):
        ar(t, (0, -1)); k = .85 * sua(t, T1, T1 + .7) + .10 * sen(t * 5) * sua(t, T1 + .5, T1 + 1); h.pone(PARADO, LEV, max(0, k), cara='susto'); p = h.en('pie.L', k=.55); x0 = PASOS[0][0] + .10; pi0 = Vector((x0, p.y, .075)); ch.location = pi0; ch.scale = (.6 + .5 * sua(t, 0, T1),) * 2 + (1,); al = max(0, p.z - .13)
        for i, (o, (a, b)) in enumerate(zip(H_, of)): A_, B_ = pi0 + Vector((a, b, 0)), p + Vector((a * .75, b, -.035)); v = B_ - A_; o.matrix_world = Matrix.Translation(A_) @ Vector((0, 0, 1)).rotation_difference(v).to_matrix().to_4x4() @ Matrix.Diagonal((1.6 / (1 + 3 * al), 1.6 / (1 + 3 * al), max(.01, v.length), 1)); ye(o, 0, k > .02)
        for i, o in enumerate(hu): u = (t * .8 + i * .37) % 1; o.location = (x0 + .16 * sen(i * 2.1) + .05 * sen(t * 3 + i), -.70, .10 + .55 * u); o.scale = ((.5 + u) * (1 - u) * 1.8,) * 3
        con_cam(cam, (.05, -3.1, .55), (.12, -2.6, .48), sua(t, 0, d), (.08, -1.2, .30), (.12, -1.2, .32), 32, la=-4, lb=3)
    return f


def c_pega(cam, d, q):
    ar = fuego(); X1 = PASOS[2]; h = Fi('chispa', X1, 0, z=.06); c = Fi('ciro', PASOS[5], 0, z=.06); T1 = q('c3', 'no'); T2 = q('c3', 'pegó'); ne = M('queso', (74, 70, 92), niebla=False, sombra=False); ch = bola('charco', (X1[0] + .16, X1[1] - .06, .075), .22, ne, .004, .10); J = bolas('ch', 18, (255, 200, 90), .035)
    [setattr(bpy.data.objects[f'cal{i}'], 'hide_render', True) for i in (0, 1, 2)]; GR = con_(PX['ciro'], D(brazo_L=(.40, -.55, .35), antebrazo_L=(-.55, -.45, .55), mano_L=(-.6, -.3, .4)), curl=(.2, 1)); TIR = con_(PARADO, D(muslo_L=(.20, -.50, -.90), pierna_L=(.05, .30, -1), pie_L=(.05, -1, -.3), brazo_L=(.30, -.65, -.70), antebrazo_L=(-.10, -.45, -.90), brazo_R=(-.20, -.65, -.70), antebrazo_R=(.35, -.45, -.85), mano_L=(0, -.3, -1), mano_R=(.1, -.3, -1)), rot={'torso': ((1, 0, 0), 30), 'cabeza': ((1, 0, 0), -34)}, curl=(1, 1)); ENC = con_(PARADO, D(brazo_L=(.55, -.10, -.80), antebrazo_L=(.55, -.65, .40), mano_L=(.7, -.5, .1), brazo_R=(-.55, -.10, -.80), antebrazo_R=(-.55, -.65, .40), mano_R=(-.7, -.5, .1)), rot={'cabeza': ((0, 1, 0), 10)}, curl=(.05, .05))
    def f(t):
        ar(t, (X1[0], X1[1] - 2)); h.pasos(t, [con_(PARADO, rot={'cabeza': ((0, 0, 1), 34)}), (.45, TIR, .3), (T1, ENC, .3), (T2 + .4, TIR, .3)]); h.r.location.x += .010 * sen(t * 55) * (.7 < t < T1 or t > T2 + .6); bpy.context.view_layer.update(); h.cara('susto' if t < .5 else 'dolor' if t < T1 else 'cansado' if t < T2 + .4 else 'dolor'); h.cola(t); c.pone(GR, con_(GR, rot={'torso': ((1, 0, 0), 12)}), .5 + .5 * sen(t * 9) if t < T1 else 0, cara='susto')
        for i, k in ((1, .5), (0, .1)): o = ar.P[i]; s = t - k; o.location.z = -1.1 * c01(s / 1.6)**2; o.rotation_euler = (rad(10 * c01(s)), rad(8 * c01(s)), 0)
        ar.P[3].location.z = -1.0 * sua(t, T2, T2 + 1.2); ar.P[4].location.z = -1.0 * sua(t, T2 + .4, T2 + 1.6); estalla(J, t - .6, (*PASOS[1], .1), 2.2, .8, 4.); con_cam(cam, (.35, -2.6, 1.75), (.05, -1.6, 1.65), sua(t, 0, d), (0, 4, 1.05), (-.15, 4, 1.10), 33, la=3, lb=-2, t=t, r=.015)
    return f


def c_cruza(cam, d, q):
    """Se estira la chancla y lo dispara al otro lado."""
    ar = fuego(); A, B_ = PASOS[3], PASOS[0]; h = Fi('chispa', A, 0, z=.06); ne = M('queso', (74, 70, 92), niebla=False, sombra=False); lig = cil('liga', (0, 0, 0), (0, 0, 1), .05, ne, n=10, th=0); ch = bola('charco', (A[0], A[1], .075), .2, ne, .004, .10); T1 = q('c4', 'cruzó') - .05; N = nube(12, (255, 190, 110), .35, 3, .8); INC = con_(AGACHA, D(brazo_L=(.45, .75, -.5), brazo_R=(-.45, .75, -.5)), rot={'torso': ((1, 0, 0), 38), 'cabeza': ((1, 0, 0), -40)}); [setattr(ar.P[i].location, 'z', -1.2) for i in (1, 2, 4)]; [setattr(bpy.data.objects[f'cal{i}'], 'hide_render', True) for i in range(6)]; J = bolas('ch', 16, (255, 220, 120), .035)
    def f(t):
        ar(t, (0, 0)); s = t - T1; k = sua(t, .1, T1 - .1)
        if s < 0: h.pone(PARADO, INC, k); h.va(A[0], A[1] - 1.05 * k**1.5, 0, .06); h.r.location.x += .012 * sen(t * 60) * k; bpy.context.view_layer.update(); h.cara('decidido' if t < T1 * .5 else 'dolor')
        else:
            u = c01(s / .85); y0 = A[1] - 1.05; x, y = A[0] + (B_[0] - A[0]) * u, y0 + (B_[1] - y0) * u; land = s - .85; z = 1.7 * 4 * u * (1 - u)
            h.pasos(t, [INC, (T1, SALTO, .15), (T1 + .72, AGACHA, .14), (T1 + 1.25, con_(TRIUNFO), .35, rebote)], x=x, y=y, g=360 * sua(u, .15, .8), z=.06, sube=z); h.cara('susto' if land < .1 else 'feliz'); sopla(N, land, (*B_, .1), 1.3, .7, 3); estalla(J, land - .4, (B_[0], B_[1], 1.4), 2.4, .8, 3.)
        h.cola(t); p = h.en('pie.L', k=.3) if s < 0 else Vector((A[0], A[1], .2)); a = Vector((A[0], A[1], .08)); v = p - a; lig.matrix_world = Matrix.Translation(a) @ Vector((0, 0, 1)).rotation_difference(v if v.length > .01 else Vector((0, 0, 1))).to_matrix().to_4x4() @ Matrix.Diagonal((1.6 / (1 + 2 * v.length), 1.6 / (1 + 2 * v.length), max(.01, v.length), 1)); ye(lig, 0, s < .05); w = sua(t, T1, T1 + .8); con_cam(cam, (.75, .3, 1.0), (.35, -6.2, 1.25), w, (.45, 5.0, .92), (0, -1.0, 1.12), 33, la=-5, lb=0, t=t, r=.08 * exp_(s - .85))
        if 0 < s < 1.1: p = h.en('pecho'); q_ = Vector(mz((.35 - .1 * w, 1.0, 1.0), (.35, -6.2, 1.25), w)); camara(cam, tuple(q_), tuple(p.lerp(Vector((0, -1.0, 1.12)), sua(s, .75, 1.1))), 33 - 6 * sen(pi * c01(s / 1.1)), 0)
    return f


# ---------- la estrella le presta su forma ----------
def a_luces(cam, d, q):
    m = espejo_(); a, b = Fi('chispa', (0, 0), 0), Fi('caballero', (0, 0), 0); C_ = ((96, 236, 200), (150, 226, 140), (206, 184, 255), (255, 120, 80)); L = [(bola(f'lz{i}', (0, 0, 0), .085, luz(f'lzm{i}', c)), halo(f'lzh{i}', (0, 0, 0), .55, c, .9)) for i, c in enumerate(C_)]; T0, T1, T2 = q('a1', 'cuatro'), q('a1', 'por'), q('a1', 'forma') + .1; de = Destello((140, 220, 255), 3.6); J, K_ = bolas('ch', 40, (180, 232, 255), .045), bolas('cj', 30, (255, 255, 255), .035); fe = halo('fe', (0, 1.4, 1.2), 2.6, (110, 200, 255), .8); FL = con_(PARADO, D(brazo_L=(.75, -.05, -.60), antebrazo_L=(.65, -.25, -.55), brazo_R=(-.75, -.05, -.60), antebrazo_R=(-.65, -.25, -.55), muslo_L=(.14, -.12, -1), pierna_L=(.02, .20, -1), pie_L=(.1, -.6, -1), muslo_R=(-.14, .04, -1), pierna_R=(-.02, .30, -1), pie_R=(-.1, -.5, -1)), rot=ARRIBA, curl=(.2, .2)); EPI = con_({**O_HER, 'rot': {}}, CD)
    def f(t):
        m(t); s = t - T2; a.ve(s < 0); b.ve(s >= 0); al = .55 * sua(t, T1 - .5, T2 - .3); a.pone(PARADO, FL, sua(t, T1 - .6, T1 + .2), z=0, sube=al + .04 * sen(t * 2), cara='chill' if t < T0 else 'susto'); b.pone(FL, EPI, rebote(t, T2 + .15, T2 + .55, 1), sube=al * (1 - entra(t, T2 + .1, T2 + .45)), cara='decidido'); (a if s < 0 else b).cola(t); pe = (a if s < 0 else b).en('pecho', k=.45) + Vector((0, -.2, 0)); u = entra(t, T2 - .8, T2 - .05, 2)
        for i, (o, h_) in enumerate(L): k = sua(t, T0 + .16 * i, T0 + .16 * i + .3); w = t * (1.2 + 4 * entra(t, T1, T2)) + i * pi / 2; r = (1.0 + .1 * sen(t * 2 + i)) * (1 - u); c = pe + Vector((r * cos(w), .55 * r * sen(w), .35 * r * sen(w * .5 + i))); o.location = c; h_.location = c; o.scale = h_.scale = (max(.001, k),) * 3; ye(o, 0, k > .01 and s < 0); ye(h_, 0, k > .01 and s < 0)
        junta(K_, t - T2 + 1.1, pe, 2.0, 1.1); de.pon(pe, max(0, 1 - s / .5) if s >= 0 else .25 * u); estalla(J, s, pe, 3.6, 1.1, 1.5); fe.scale = (max(.001, .4 * sua(t, T1, T2) + .7 * sua(s, 0, .3) + .05 * sen(t * 6)),) * 3; con_cam(cam, (.3, -5.4, 1.2), (0, -4.9, 1.05), sua(t, 0, T2), (0, 0, 1.12), (0, 0, 1.25), 33, la=-3, lb=0, t=t, r=.08 * exp_(s, 5))
        if s > 0: con_cam(cam, (0, -4.9, 1.05), (0, -6.0, .85), sua(s, 0, .7), (0, 0, 1.25), (0, 0, 1.22), 33, t=t, r=.08 * exp_(s, 5))
    return f


import orden as OR_; O_HER = OR_.HEROE; espejo_ = __import__('lugares').espejo
def a_tib(cam, d, q):
    m = espejo_(); b = Fi('caballero', (0, 0), 0); EPI = con_({**O_HER, 'rot': {}}, CD); T1 = q('a2', 'obvio'); fe = halo('fe', (0, 1.4, 1.2), 2.6, (110, 200, 255), .8); EP2 = con_(EPI, rot={'cabeza': [((0, 0, 1), -22)]})
    def f(t):
        m(t + 7); b.pone(EPI, EP2, sua(t, .1, .5) * (1 - sua(t, T1 - .1, T1 + .15)), cara='decidido' if t < T1 - .05 else 'chill'); b.cola(t); con_cam(cam, (.7, -3.4, 1.55), (.15, -2.9, 1.52), sua(t, 0, T1), (0, 0, 1.36), (0, 0, 1.40), 33, la=5, lb=0)
    return f


# ---------- el examen de Bruno ----------
MAZO = con_(PX['bruno'], D(brazo_R=(-.55, .25, .80), antebrazo_R=(-.25, .35, .90), mano_R=(-.1, .3, 1), brazo_L=(.45, -.6, -.4), antebrazo_L=(-.2, -.8, .2)), rot={'torso': ((1, 0, 0), -10)}, curl=(1, 1)); GOLPE_ = con_(PX['bruno'], D(brazo_R=(-.20, -.90, -.30), antebrazo_R=(.10, -.85, -.50), mano_R=(.1, -.8, -.6), brazo_L=(.35, .3, -.8), muslo_L=(.25, -.55, -.85), muslo_R=(-.28, .35, -.9), pierna_R=(-.05, .45, -.9)), rot={'torso': ((1, 0, 0), 30), 'cabeza': ((1, 0, 0), -20)}, curl=(1, 1))
BP1 = con_(PUNO, D(muslo_L=(.30, -.45, -.95), muslo_R=(-.30, .30, -.95))); BP2 = espejo(BP1)
def b_bruno(cam, d, q):
    an = arena(); b = Fi('bruno', (.55, 1.1), 0, 1.12); h = Fi('caballero', (-.45, -1.5), 180, arma=False); T1 = q('b1', 'bruno') - .1; T2 = q('b1', 'hay', n=1) ; N = nube(12, (240, 214, 170), .35, 3, .85); T0 = T1 + .55; AL_ = con_(PX['bruno'], rot={'cabeza': ((0, 1, 0), -8)})
    def f(t):
        an(t, 1 if t < 2.6 else .5); s = t - T0; b.pasos(t, [con_(SALTO, curl=(.3, 1)), (T0 - .12, AGACHA, .12), (T0 + .35, PX['bruno'], .5)], sube=6.5 * (1 - c01((t - T0 + .45) / .45))**1.3); b.cara('decidido' if t < T2 + 1 else 'sonrisa'); b.ve(t > T0 - .5); h.pasos(t, [PARADO, (T0 + .02, CUBRE, .12), (T0 + .8, PELEA, .4)]); h.cola(t); sopla(N, s, (.55, 1.0, .05), 2.2, .9, 3); z = sua(t, T0 + .3, d); con_cam(cam, (-1.0, -5.9, 1.2), (.75, -5.6, 1.35), z, (.15, .6, 1.45), (.0, .3, 1.30), 33, t=t, r=.14 * exp_(s, 5))
    return f


def b_pega(cam, d, q):
    an = arena(); b = Fi('bruno', (.72, .28), -72, 1.12, arma=False); h = Fi('caballero', (-.42, 0), 90, arma=False); T1 = q('b2', 'energía') if 0 else q('b2', 'menos'); J = bolas('ch', 16, (255, 236, 160), .035); fl = destello('fl', (0, 0, 0), .65, luz('flm', (255, 255, 255)), .14); on = halo('flh', (0, 0, 0), .6, (255, 226, 150), .8); N = nube(8, (240, 214, 170), .16, 3, .8)
    CB = con_(CUBRE, D(muslo_L=(.24, -.40, -1), muslo_R=(-.26, .34, -1), pierna_L=(.06, .22, -1), pierna_R=(-.10, .46, -1)))
    def f(t):
        an(t); v = 3.4 - 1.6 * sua(t, T1, d); ph = 3.4 * t if t < T1 else 3.4 * T1 + 2.4 * (t - T1); i = int(ph + .5); k = abs(((ph + .5) % 1) * 2 - 1); u = (ph % 1) / 3.4; b.pone(BP1, BP2, k); b.cara('decidido' if t < T1 else 'dolor'); em = exp_(u, 12); h.pone(CB, x=-.42 - .06 * em - .10 * t / d * 0, cara='dolor' if u < .12 else 'decidido'); h.cola(t); c = Vector((.0, -.25, 1.28 + .12 * (i % 2))); estalla(J, u if u < .25 else -1, c, 2.4, .25, 3., i); fl.location = c; fl.rotation_euler = (0, i * .7, 0); fl.scale = (max(.001, 1.2 * (1 - u / .12)),) * 3; ye(fl, 0, u < .12); on.location = c + Vector((0, .1, 0)); on.scale = fl.scale; ye(on, 0, u < .12); sopla(N, (t * 1.2) % 1.0, (-.55, 0, .05), .6, .5, 3); con_cam(cam, (.15, -5.4, 1.35), (.10, -4.7, 1.30), sua(t, 0, d), (.12, 0, 1.12), (.10, 0, 1.15), 33, t=t, r=.045 * em)
    return f


def b_cuatro(cam, d, q):
    """Cuatro lecciones, cuatro momentos de la pelea."""
    an = arena(); b = Fi('bruno', (.72, .28), -72, 1.12, arma=False); h = Fi('caballero', (-.42, 0), 90, arma=False); A_, B_, C_, D_ = q('b3') - .06, q('b3', 'aguantó') - .06, q('b3', 'miró') - .06, q('b3', 'y') - .06; AI = [halo(f'ai{k}', (0, 0, 0), .12, (240, 252, 255), .9) for k in range(6)]; J = bolas('ch', 16, (255, 236, 160), .035); lin_ = halo('au', (0, 0, 0), 1.25, (120, 214, 255), .75); N = nube(10, (240, 214, 170), .22, 3, .85)
    RES = con_(FIRME_, D(brazo_L=(.55, -.25, -.85), antebrazo_L=(.15, -.75, -.50), brazo_R=(-.55, -.25, -.85), antebrazo_R=(-.15, -.75, -.50)), curl=(.1, .1)); ESQ = con_(PELEA, rot={'torso': [((1, 0, 0), -26), ((0, 1, 0), 10)], 'cabeza': ((1, 0, 0), 12)}); ANDAf = con_(PELEA, D(muslo_L=(.12, -.75, -.75), pierna_L=(.02, .05, -1)), rot={'torso': ((1, 0, 0), 12)})
    def f(t):
        an(t, .6); f_ = 0 if t < B_ else 1 if t < C_ else 2 if t < D_ else 3; s = t - (A_, B_, C_, D_)[f_]; ph = 3.0 * t; k = abs(((ph + .5) % 1) * 2 - 1); u = (ph % 1) / 3.0; b.pone(BP1, BP2, k, cara='dolor'); lin_.location = h.en('pecho') + Vector((0, .6, 0)); c = Vector((0, -.25, 1.3))
        if f_ == 0: h.pone(RES, con_(RES, rot={'torso': ((1, 0, 0), -7), 'cabeza': ((1, 0, 0), -6)}), .5 - .5 * cos(s * 5), g=70, cara='chill'); b.va(x=1.15); con_cam(cam, (.35, -3.5, 1.55), (.25, -3.1, 1.55), sua(s, 0, 1.6), (-.30, 0, 1.38), (-.30, 0, 1.40), 33)
        elif f_ == 1: h.pone(CUBRE, x=-.42 - .04 * exp_(u, 12), g=90, cara='dolor'); b.va(x=.72); con_cam(cam, (-.9, -4.2, .75), (-.7, -3.8, .75), sua(s, 0, 1.4), (.05, 0, 1.12), (.05, 0, 1.15), 33, la=-5, t=t, r=.05 * exp_(u, 12))
        elif f_ == 2: h.pone(PELEA, ESQ, abs(sen(ph * pi)), g=90, cara='decidido'); b.va(x=.62); con_cam(cam, (.2, -3.4, 1.7), (.1, -3.0, 1.7), sua(s, 0, 1.2), (.05, 0, 1.35), (.0, 0, 1.40), 33, la=4)
        else: w = sua(s, .1, 1.1); h.rueda(s * 1.4, [PELEA, ANDAf], x=-.42 + .62 * w, g=90); h.cara('decidido'); b.pone(BP1, CUBRE, sua(s, .1, .5), x=.72 + .75 * w, cara='susto'); con_cam(cam, (.2, -5.0, 1.2), (.65, -4.9, 1.2), sua(s, 0, 1.6), (.35, 0, 1.12), (.80, 0, 1.18), 33, la=-3); sopla(N, s, (-.3, 0, .05), 1.2, .8, 3)
        bo = h.en('cabeza', k=.25) + Vector((.22, -.06, 0)); y = (s * .9) % 1
        for i, o in enumerate(AI): v = c01(y * 1.6 - .09 * i); ye(o, 0, f_ == 0 and 0 < v < 1); o.location = bo + Vector((.5 * v, -.05, .05 * v)); o.scale = ((.4 + 1.2 * v) * (1 - v**3),) * 3
        estalla(J, u if f_ in (1, 3) and u < .25 else -1, c, 2.2, .25, 3., int(ph)); h.cola(t); lin_.scale = (max(.001, .75 + .08 * sen(t * 8)),) * 3; ye(lin_, 0, f_ != 3 or s < 1.4)
    return f


def b_sienta(cam, d, q):
    an = arena(); b = Fi('bruno', (.72, .35), -30, 1.12, arma=False); h = Fi('caballero', (-.42, 0), 20, arma=False); T1 = q('b4', 'se') + .05; T2 = T1 + 1.35; N = nube(12, (240, 214, 170), .30, 3, .85); N2 = nube(8, (240, 214, 170), .22, 6, .85); G_ = (R.gotas(10), sorted(obs('gota'), key=lambda o: o.name))[1]; SU = con_(SUELO, CD); BC = con_(RODI, rot={'torso': ((1, 0, 0), 24), 'cabeza': ((1, 0, 0), -10)})
    def f(t):
        an(t, .3 if t < T1 else 1.6); k = entra(t, T1, T1 + .28); b.pasos(t, [con_(PELEA), (.1, BC, .5) if 0 else (T1, SU, .28)], sube=-.08 * k, g=-30); b.cara('cansado' if 0 else 'dolor' if t < T1 + .6 else 'susto'); sopla(N, t - T1 - .26, (.75, .1, .05), 1.6, .8, 3); s = t - T2; h.pasos(t, [con_(PELEA), (T1 + .35, FIRME_, .4), (T2 - .0, con_(FIRME_, rot={'cabeza': ((1, 0, 0), 14)}), .2)], inclina=88 * entra(s, 0, .42, 2)); h.r.location.z += .13 * entra(s, 0, .42, 2); bpy.context.view_layer.update(); h.cara('decidido' if t < T1 + .4 else 'feliz' if s < -.1 else 'cansado'); h.cola(t); sopla(N2, s - .40, (-.6, -1.0, .05), 1.2, .7, 6); hd = b.en('cabeza', k=.7)
        for i, o in enumerate(G_): y = (t * 1.6 + i * .618) % 1; a = pi * ((i * .381) % 1); o.location = hd + Vector(((.14 + .4 * y) * cos(a), -.3, .12 + .45 * y - .9 * y * y)); ye(o, 0, t > T1)
        con_cam(cam, (.1, -6.0, 1.45), (.1, -5.6, 1.55), sua(t, 0, d), (.12, 0, 1.08), (.12, -.2, .92), 33, t=t, r=.07 * exp_(t - T1 - .28) + .06 * exp_(s - .42))
    return f


if __name__ == '__main__': corre(sys.modules[__name__])
