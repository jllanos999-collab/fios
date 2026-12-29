"""Ocaso, el final y las tomas del gancho donde sale el: python cuerpo_3.py SALIDA plano..."""
from motor import *
import estilo as X_, apertura as AP
PX = {n: con_({**X_.POSE[n], 'rot': {}}) for n in ('itzel', 'tadeo', 'nara', 'ciro', 'bruno')}; exp_ = lambda s, v=7: math.exp(-max(0, s) * v) * (s >= 0); GIG = 4.7; ORO_L = (255, 176, 84)


def gigante(y=13.5, x=0, z=-.6, esc=GIG): o = Fi('ocaso', (x, y), 0, esc, z=z); o.h = halo('ocah', (x, y + 1.5, 9), 7.5, (255, 150, 80), .55); return o
def aureola(o, t, k=1.): c = o.en('cabeza', k=.6); o.h.location = c + Vector((0, 1.2, 0)); o.h.scale = (k * (1 + .04 * sen(t * 2.2)),) * 3
def negras(n, r=.5): m = luz('neg', (44, 18, 66)); return [(bola(f'neg{i}', (0, 0, 0), r * (.7 + .3 * (i % 3)), m, .02, 1., 18), halo(f'negh{i}', (0, 0, 0), r * 2.6, (255, 130, 70), .9)) for i in range(n)]
def pon_neg(par, c, k=1.):
    for o, dy in zip(par, (0, .25)): o.location = Vector(c) + Vector((0, dy, 0)); o.scale = (max(.001, k),) * 3; o.hide_render = k <= .02
CIELO = [((-3.4, 24, 13.4), .55), ((3.7, 25, 14.6), .62), ((-4.3, 26, 9.4), .45), ((4.6, 25, 9.0), .40), ((1.6, 26, 17.2), .50), ((-1.6, 27, 16.0), .4), ((.2, 26, 12.4), .45), ((-5.0, 27, 15.4), .42), ((5.6, 27, 12.2), .42), ((2.4, 28, 10.8), .36)]
Q_AB = con_(ALTIVO, D(brazo_L=(.80, -.35, -.35), antebrazo_L=(.45, -.80, .35), mano_L=(.3, -.7, .6)), curl=(.1, .4))


# ---------- el gancho, con el nuevo Ocaso ----------
def a1(cam, d, q):
    desierto(1, lambda x, y: abs(x) < .8 and y < 1.5); h = Fi('combate', (-.10, 0), 180); o = gigante(); V = vivas(CIELO[:5]); c0 = [v[0].location.copy() for v in V]; B = al_aire()
    def f(t):
        o.pone(Q_AB, con_(Q_AB, PINZA['dirs'], rot=ABAJO), sua(t, 0, d), cara='serio'); aureola(o, t); h.pone(PARADO, PELEA, sua(t, .5, 1.1), cara='decidido'); h.cola(t); vuela(B, t, (0, 1, 1.4)); [pon_viva(v, c, 1, t, i) for i, (v, c) in enumerate(zip(V, c0))]; z = sale(t, 0, d, 2); camara(cam, mz((.75, -3.3, .62), (.45, -4.7, .50), z), mz((.05, 5, 3.35), (.05, 6, 3.7), z), 25, -3 + 3 * z)
    return f
al_aire, vuela = AP.al_aire, AP.vuela


def a2(cam, d, q):
    desierto(2); o = gigante(); V = vivas([((-2.6, 26, 13.6), .50), ((1.9, 27, 14.6), .55), ((2.6, 26, 9.4), .40), ((-5.6, 27, 10.6), .45), ((.2, 28, 16.6), .42)] + [((0, 0, 0), .62)]); c0 = [v[0].location.copy() for v in V]; N = nube(9, (120, 112, 176), .5, 4, .8); C1 = 2.05 - 1.6
    def f(t):
        k = entra(t, C1 - .12, C1, 2); o.pone(PINZA, PINZA2, k, cara='serio' if t < C1 + .1 else 'calma'); aureola(o, t); w = .5 * (o.punta('R') + (o.r.matrix_world @ o.r.pose.bones['pul_b.R'].tail)); c = w + Vector((0, -.25, .15)); pon_viva(V[-1], tuple(c), 1.15 * (1 - .15 * abs(sen(t * 20))) if t < C1 else 0, t, 0)
        for i, v in enumerate(V[:-1]): a = C1 + .10 + .085 * i; pon_viva(v, c0[i], 1.6 if a - .06 < t < a else 0 if t >= a else 1, t, i)
        s = t - C1; sopla(N, s, tuple(c), 1.7, .55, 4); z = sua(t, 0, d); ca = o.en('cabeza', k=.5); m_ = c.lerp(ca, .55); camara(cam, tuple(m_ + Vector(mz((-1.6, -10.5, -1.4), (-1.3, -9.3, -1.2), z))), tuple(m_ + Vector((0, 0, .10 * exp_(s, 8) * cos(t * 90) - .5))), 30, 5 - 4 * z)
    return f


def a5(cam, d, q):
    desierto(5, lambda x, y: abs(x) < .8 and y < 1.5); h = Fi('combate', (.35, 0), 180); o = gigante(11.5); B = al_aire()
    def f(t):
        h.pone(PELEA, CUBRE, sua(t, .75, 1.2), cara='susto'); h.cola(t); k = sua(t, .05, 1.35)**.9; o.pone(PINZA2, DEDO, k, y=11.5 - 2.2 * k, cara='serio'); aureola(o, t); vuela(B, t, (0, 1, 1.4)); z = sua(t, 0, d); camara(cam, mz((1.5, -3.6, .60), (1.35, -3.0, .52), z), mz((-.2, 5, 4.3), (-.15, 5, 3.3), z), 26, 6 - 5 * z)
    return f


def _baja(o, p, y=9.): o.toca(p)
def a6(cam, d, q):
    desierto(6, lambda x, y: abs(x) < 1.2 and y < 1.5); h = Fi('combate', (.30, 0), -42); o = gigante(8); N = nube(12, (196, 194, 240), .22, 7, .8); B = al_aire(); PA = .62; pu = halo('punta', (0, 0, 0), .55, (255, 206, 110), .8); DG = con_(DEDO, D(brazo_R=(.35, -.80, -.25), antebrazo_R=(.55, -.40, -.75), mano_R=(.55, -.25, -.80)))
    def f(t):
        k = sale(t, 0, PA, 2.4); s = t - PA; h.pone(PELEA, CUBRE, sua(t, .18, .5), cara='susto'); h.r.location.x += .008 * sen(t * 66) * (t > .5); bpy.context.view_layer.update(); c = h.en('cabeza', k=.9); p = Vector(mz(c + Vector((-1.9, .1, 2.6)), c + Vector((-.34, .0, .16)), k)) + Vector((0, 0, .018 * sen(t * 3))); o.pone(DG, cara='serio'); o.toca(p); o.h.location = o.en('cabeza', k=.6) + Vector((0, 1.2, 0)); pu.location = p + Vector((-.02, .55, .05)); pu.scale = (.5 + .5 * k + .08 * sen(t * 11),) * 3; sopla(N, s, (.1, .1, .02), 1.7, .7, 7); vuela(B, t, (0, .4, 1.2), v=(1.2, 0, .3)); z = sua(t, 0, d); camara(cam, mz((-.10, -4.1, .75), (-.05, -3.1, .92), z), mz((-.10, 0, 1.55), (.02, 0, 1.38 + .05 * exp_(s) * cos(t * 90)), z), 34, -5 + 5 * z)
    return f


# ---------- se apaga el cielo ----------
def k_cielo(cam, d, q):
    desierto(3); g = np.random.default_rng(5); T1 = q('k1', 'por'); T2 = q('k1', 'ocaso') - .1; o = gigante(24, 0, -14.5); V = vivas([((g.uniform(-5.4, 5.4), 34 + (i % 3), 5.5 + 13 * ((i * .618) % 1)), g.uniform(.32, .62)) for i in range(18)] + [((-1.9, 18, 13.0), .8)]); c0 = [v[0].location.copy() for v in V]; ra = [halo(f'ra{i}', (0, 0, 0), .42 - .035 * i, (255, 240, 180), .9) for i in range(9)]; A_, B_ = Vector((-1.9, 17.8, 13.0)), Vector((1.2, 7, 1.4))
    def f(t):
        u = c01((t - .2) / (T1 - .1))
        for i, r in enumerate(ra): w = u - .035 * i; r.location = A_.lerp(B_, max(0, w)); ye(r, 0, 0 < w and t < T1 + .1)
        k = sua(t, T2 - .5, T2 + 1.1); o.pone(ALTIVO, PINZA, sua(t, T2 + .3, T2 + 1.4), z=-14.5 + 13.2 * k, cara='serio'); aureola(o, t, .2 + .9 * k); o.ve(k > .01); ye(o.h, 0, k > .01)
        for i, v in enumerate(V): a = T2 + .55 + .13 * ((i * 7) % 18) if i < 18 else T2 + 1.9; pon_viva(v, c0[i], 1.6 if a - .08 < t < a else 0 if t >= a else 1, t, i)
        z = sua(t, 0, T1); con_cam(cam, (-.6, -5, 3.0), (.3, -7, 1.6), sua(t, 0, d), mz((-.8, 14, 9.5), (0, 14, 7.6), z), (0, 14, 6.6), 32)
    return f


def k_cinco(cam, d, q):
    desierto(4, lambda x, y: abs(x) < 3 and y < 5); X = (-1.15, -.58, .0, .58, 1.18); F_ = [Fi(n, (x, 2.6 + .25 * abs(x)), 180, arma=False) for n, x in zip(('itzel', 'tadeo', 'nara', 'ciro', 'bruno'), X)]; h = Fi('caballero', (0.0, -.6), 180, arma=False); T1 = q('k2', 'defender') if 0 else .85; C_ = ((96, 236, 200), (150, 226, 140), (206, 184, 255), (255, 120, 80), (255, 220, 120)); ra = [halo(f'ra{i}{j}', (0, 0, 0), .5 - .05 * j, C_[i], .9) for i in range(5) for j in range(5)]; N = nube(12, (214, 214, 246), .3, 6, .8)
    def f(t):
        for i, a in enumerate(F_):
            s = t - T1 - .10 * i; u = max(0, s); a.pasos(t, [PARADO, (T1 + .1 * i - .25, AGACHA, .2), (T1 + .1 * i, TRIUNFO, .12)], sube=9 * u + 22 * u * u, y=a.xy[1] + 7 * u); a.ve(s < .75)
            for j in range(5): r = ra[i * 5 + j]; w = max(0, s - .035 * (j + 1)); r.location = (a.xy[0], a.xy[1] + 7 * w, .9 + 9 * w + 22 * w * w); ye(r, 0, s > .05)
        sopla(N, t - T1 - .1, (0, 2.6, .05), 2.2, .9, 6); h.pone(PARADO, MIRA_AR, sua(t, T1, T1 + .5)); h.cola(t); z = sua(t, T1 - .1, d); con_cam(cam, (.25, -5.6, 1.5), (.15, -5.9, 1.0), z, (0, 1, 1.15), (0, 2, 2.7), 33)
    return f


def k_sola(cam, d, q):
    desierto(5, lambda x, y: abs(x) < 1 and y < 1.5); h = Fi('caballero', (0, 0), 0, arma=False); st = Estrellita(.10); T1 = q('k2', 'chiquita'); T2 = q('k2', 'suya') ; J = bolas('ch', 16, (255, 240, 170), .03); V = vivas([(c, r * .7) for c, r in CIELO[:4]]); c0 = [v[0].location.copy() for v in V]; COP = con_(PARADO, D(brazo_L=(.35, -.60, -.70), antebrazo_L=(-.35, -.85, .30), mano_L=(-.4, -.9, .2), brazo_R=(-.35, -.60, -.70), antebrazo_R=(.35, -.85, .30), mano_R=(.4, -.9, .2)), rot={'cabeza': ((1, 0, 0), 16)}, curl=(.3, .3))
    def f(t):
        h.pasos(t, [PARADO, (.7, COP, .5), (d - .7, con_(COP, rot={'cabeza': ((1, 0, 0), -14)}), .3)], cara='chill' if t < T1 else 'feliz' if t < d - .65 else 'susto'); h.cola(t); pe = h.en('pecho', k=.4) + Vector((0, -.25, 0)); ma = .5 * (h.mano('L') + h.mano('R')) + Vector((0, -.05, .16)); k = sua(t, .9, 1.4); st.pon(pe.lerp(ma, k) + Vector((0, 0, .02 * sen(t * 5) + .1 * sen(pi * k))), t, max(.0, k), 0, 15 * sen(t * 2)); estalla(J, t - .95, pe, 1.2, .6, 1.); [pon_viva(v, c, 1 - sua(t, 1.0 + .7 * i, 1.2 + .7 * i), t, i) for i, (v, c) in enumerate(zip(V, c0))]; con_cam(cam, (.35, -4.8, 1.35), (.05, -3.1, 1.45), sua(t, 0, d - .4), (0, 0, 1.12), (0, 0, 1.28), 33, la=3, lb=0)
    return f


def k_llega(cam, d, q):
    desierto(1, lambda x, y: abs(x) < .8 and y < 1.5); h = Fi('caballero', (.15, 0), 180, arma=False); o = gigante(13.5); N = nube(14, (190, 180, 236), .9, 3, .85); T1 = q('k3', 'esa') - .3
    def f(t):
        k = entra(t, 0, T1, 1.6); s = t - T1; o.pone(Q_AB, con_(ALTIVO, rot=BAJO_), sua(s, 0, .6), sube=11 * (1 - k), cara='serio'); aureola(o, t); sopla(N, s, (0, 8, .1), 5, 1.2, 3); h.pone(PARADO, PELEA, sua(s, .05, .4), cara='susto'); h.r.location.y -= .25 * sale(s, 0, .5); bpy.context.view_layer.update(); h.cola(t); con_cam(cam, (.75, -4.2, .55), (.55, -4.8, .45), sua(t, 0, d), (.05, 5, 3.6), (.05, 6, 3.6), 25, t=t, r=.12 * exp_(s, 4))
    return f


def k_dedo(cam, d, q):
    """Un toque y la armadura se apaga en pedazos."""
    desierto(6, lambda x, y: abs(x) < 1.4 and y < 1.5); a, b = Fi('caballero', (.30, 0), -62, arma=False), Fi('combate', (.30, 0), -62); o = gigante(8); T1 = q('k4', 'dedo') + .25; pz = [roca(f'pz{i}', (0, 0, 0), (.07 + .05 * (i % 3),) * 3, M('pzm', (74, 118, 196)), 300 + i, 9, .012, base=False) for i in range(26)]; on = [onda(f'on{i}', ORO_L) for i in range(3)]; fl = halo('fl', (0, 0, 0), 1.7, (255, 214, 150), .95); DG = con_(DEDO, D(brazo_R=(.55, -.62, -.12), antebrazo_R=(.85, -.35, -.28), mano_R=(.95, -.20, -.12))); g = np.random.default_rng(4); W_ = [(g.uniform(-.4, 1), g.uniform(-1, .4), g.uniform(-.1, 1), g.uniform(-9, 9)) for _ in pz]
    def f(t):
        s = t - T1; H_ = a if s < 0 else b; a.ve(s < 0); b.ve(s >= 0); CA = con_(SALTO, D(brazo_L=(.6, -.8, .1), brazo_R=(-.6, -.8, .1)), rot={'torso': ((1, 0, 0), 18), 'cabeza': ((1, 0, 0), 14)}) if 0 else None; a.pone(CUBRE, cara='dolor'); u = c01(s / .5); b.pasos(t, [CUBRE, (T1, VUELA_, .12), (T1 + .5, RODI, .25)], x=.30 + .9 * sale(s, 0, .55, 2), sube=.5 * 4 * u * (1 - u), cara='dolor' if s < .8 else 'cansado'); p = Vector((-.10, -.12, 1.24)); k = entra(t, 0, T1, 2); o.pone(DG, cara='serio'); o.toca(Vector((-2.2, -.05, 1.75)).lerp(p, k) - Vector((2.6 * sua(s, .25, 1.0), 0, -.5 * sua(s, .25, 1.0)))); o.h.location = o.en('cabeza', k=.6) + Vector((0, 1.2, 0))
        for i, r in enumerate(on): y = s - .08 * i; r.location = p + Vector((0, -.1, 0)); r.rotation_euler = (rad(90), 0, rad(70)); r.scale = (max(.001, 3.2 * sale(y, 0, .7, 2)),) * 3; ye(r, 0, 0 < y < .55)
        fl.location = p + Vector((0, -.2, 0)); fl.scale = (max(.001, 1 - s / .3 if s >= 0 else .15 * k),) * 3; ye(fl, 0, s < .3)
        for r, (vx, vy, vz, w) in zip(pz, W_): y = max(0, s); r.location = (.2 + 2.6 * vx * y, 2.0 * vy * y - .1, max(.05, 1.1 + 2.6 * vz * y - 4.9 * y * y)); r.rotation_euler = (w * min(y, .8), w * min(y, .8), 0); ye(r, 0, s > 0)
        con_cam(cam, (.05, -4.6, 1.15), (.75, -4.9, 1.05), sua(s, -.1, .7), (-.05, 0, 1.18), (.95, 0, .95), 33, la=-4, lb=2, t=t, r=.10 * exp_(s, 5))
    return f
VUELA_ = con_(VUELA)


def k_chan(cam, d, q):
    desierto(4, lambda x, y: abs(x) < 1 and y < 1); h = Fi('combate', (0, 0), 0); B = al_aire(30); T1 = q('k5', 'y'); T2 = q('k5', 'te') - .2
    def f(t):
        h.pasos(t, [RODI, (.25, PARADO, .6), (T2, con_(PARADO, rot={'cabeza': ((0, 1, 0), 12)}), .25)], cara='cansado' if t < T1 else 'chill'); h.cola(t, 9); vuela(B, t, (0, .4, 1.2), (3, 2.4, 2.6), (1.2, 0, .3)); z = sua(t, T1 - .1, T1 + .3); w = sua(t, T2 - .15, T2 + .2); a = mz(mz((-.5, -5.0, 1.3), (-.22, -1.7, .30), z), (0, -2.5, 1.55), w); b = mz(mz((0, 0, 1.0), (.0, 0, .16), z), (0, 0, 1.45), w); camara(cam, a, b, 33, -3 + 3 * w)
    return f


# ---------- quedarse ----------
def f_queda(cam, d, q):
    desierto(1, lambda x, y: abs(x) < 1.2 and y < 1.5); h = Fi('combate', (.1, 0), 180); o = gigante(13); on = [onda(f'on{i}', ORO_L) for i in range(4)]; N = nube(16, (206, 196, 240), .8, 3, .85); T1 = q('f1', 'no') - .1; T2 = q('f1', 'quedarse')
    def f(t):
        s = t - T1; o.pasos(t, [con_(ALTIVO, rot=BAJO_), (T1 - .6, EMPUJE, .5), (T2, con_(ALTIVO, rot=BAJO_), .7)], cara='serio'); aureola(o, t); p = o.mano('R', 2.); h.pasos(t, [RODI, (.2, PELEA, .5), (T1 + .25, CUBRE, .15), (T2 - .05, PELEA, .35)], y=-.7 * sale(s, .3, 1.1, 2)); h.r.location.x += .014 * sen(t * 60) * (.25 < s < 1.2); bpy.context.view_layer.update(); h.cola(t, 14, 9)
        for i, r in enumerate(on): y = s - .16 * i; u = c01(y / .45); r.location = p.lerp(Vector((0, -2.5, 1.0)), u); r.rotation_euler = (rad(70), 0, 0); r.scale = (.6 + 3.4 * u,) * 3; ye(r, 0, 0 < y < .45)
        sopla(N, s - .3, (.1, .3, .1), 4.2, 1.2, 3); con_cam(cam, (.65, -4.9, .75), (.5, -4.4, .85), sua(t, 0, d), (.05, 4, 3.0), (.05, 3, 2.3), 28, t=t, r=.10 * exp_(s - .3, 3))
    return f


def f_cuatro(cam, d, q):
    desierto(3, lambda x, y: abs(x) < 1.4 and y < 1.2); h = Fi('combate', (0, 0), 0); A_ = [q('f2') - .06, q('f2', 'aguantó') - .06, q('f2', 'miró') - .06, q('f2', 'y') - .06]; AI = [halo(f'ai{k}', (0, 0, 0), .12, (240, 252, 255), .9) for k in range(6)]; NE = negras(5, .22); fo = halo('fo', (0, 9, 4), 7, (255, 140, 80), .6); N = nube(10, (206, 196, 240), .3, 3, .85); RES = con_(FIRME_, D(brazo_L=(.55, -.25, -.85), antebrazo_L=(.15, -.75, -.50), brazo_R=(-.55, -.25, -.85), antebrazo_R=(-.15, -.75, -.50)), curl=(.1, .1)); PASO = con_(PELEA, D(muslo_L=(.12, -.75, -.75), pierna_L=(.02, .05, -1)), rot={'torso': ((1, 0, 0), 14)})
    def f(t):
        i = max(0, sum(t >= a for a in A_) - 1); s = t - A_[i]
        if i == 0: h.pone(RES, con_(RES, rot={'torso': ((1, 0, 0), -7), 'cabeza': ((1, 0, 0), -6)}), .5 - .5 * cos(s * 5), g=-24, cara='chill'); con_cam(cam, (0, -3.0, 1.5), (0, -2.6, 1.5), sua(s, 0, 1.2), (0, 0, 1.42), (0, 0, 1.44), 33)
        elif i == 1: h.pone(CUBRE, g=90, cara='dolor'); h.r.location.x += .014 * sen(t * 60); con_cam(cam, (.3, -4.6, .8), (.2, -4.2, .8), sua(s, 0, 1.2), (.15, 0, 1.12), (.15, 0, 1.15), 33, la=-4, t=t, r=.03)
        elif i == 2: h.pone(PELEA, g=0, cara='decidido'); con_cam(cam, (0, -1.75, 1.58), (0, -1.35, 1.60), sua(s, 0, .9), (0, 0, 1.56), (0, 0, 1.58), 33)
        else: h.rueda(s * 1.3, [PELEA, PASO], g=90, x=-.5 + .75 * s); h.cara('decidido'); con_cam(cam, (-.1, -5.2, .9), (.5, -4.6, .9), sua(s, 0, 1.6), (.05, 0, 1.05), (.7, 0, 1.08), 33, la=-3)
        for j, par in enumerate(NE): v = (s * 2.2 + j * .37) % 1; x0 = 3.2; pon_neg(par, (h.r.location.x + .42 + (x0 - .4) * (1 - v), -.1 + .25 * (j % 3 - 1), .9 + .30 * (j % 4)), 1 if i in (1, 3) and v < .97 else 0)
        sopla(N, (s * 2.2) % .45 if i in (1, 3) else -1, (h.r.location.x + .4, -.1, 1.1), .9, .45, 3); bo = h.en('cabeza', k=.25) + Vector((0, -.25, 0)); y = (s * 1.0) % 1; h.cola(t)
        for k, o in enumerate(AI): v = c01(y * 1.6 - .09 * k); ye(o, 0, i == 0 and 0 < v < 1); o.location = bo + Vector((-.22 * v + .02 * k, -.35 * v, .08 * v)); o.scale = ((.5 + 1.3 * v) * (1 - v**3),) * 3
    return f


def f_siete(cam, d, q):
    """Minutos de esquivar dedazos, hasta que cae de rodillas."""
    desierto(2, lambda x, y: abs(x) < 1.8 and y < 1.5); h = Fi('combate', (0, 0), 0); o = gigante(8); T1 = q('f3', 'hasta') - .05; N = nube(14, (206, 196, 240), .36, 3, .85); G_ = (R.gotas(10), sorted(obs('gota'), key=lambda o: o.name))[1]; PER = .62; DG = con_(DEDO, D(brazo_R=(.10, -.85, -.35), antebrazo_R=(.15, -.45, -.95), mano_R=(.05, -.10, -1))); X = [-.55, .45, -.35, .55, -.5, .35, 0, 0, 0]; T_ = T1 + .75; EX = con_(AGACHA, D(brazo_L=(.8, -.2, .1), brazo_R=(-.8, -.2, .1)))
    def f(t):
        i = min(int(t / PER), int(T1 / PER) - 1); u = c01((t - i * PER) / PER); x0, x1 = X[i], X[i + 1]
        if t < T1: j = sua(u, .30, .75); x = x0 + (x1 - x0) * j; h.pone(PELEA, EX if i % 2 else SALTO, sen(pi * j), x=x, g=30 * (1 if x1 > x0 else -1) * sen(pi * j), sube=.45 * sen(pi * j) * (i % 2 == 0), cara='susto' if i % 2 else 'decidido'); xg = x0; k = entra(u, .15, .72, 2) * (1 - sua(u, .88, 1)); s = (u - .72) * PER
        else: xl = X[int(T1 / PER)]; h.pasos(t, [PELEA, (T1 + .1, con_(FIRME_, rot={'torso': ((1, 0, 0), 16), 'cabeza': ((1, 0, 0), 12)}), .4), (T_ + .3, con_(RODI, rot={'torso': ((1, 0, 0), 26), 'cabeza': ((1, 0, 0), 2)}), .3)], x=xl * (1 - sua(t, T1, T1 + .5)), g=0, cara='cansado'); xg, k, s = 0, 0, t - T_ - .55
        o.pone(DG, cara='serio'); o.toca((xg, -.05, .03 + 3.4 * (1 - k))); o.ve(k > .02 or t < T1); o.h.location = o.en('cabeza', k=.6) + Vector((0, 1.2, 0)); sopla(N, s, (xg, -.05, .05), 1.2, .5, 3); hd = h.en('cabeza', k=.7); h.cola(t)
        for n, g_ in enumerate(G_): y = (t * 1.6 + n * .618) % 1; a = pi * ((n * .381) % 1); g_.location = hd + Vector(((.14 + .4 * y) * cos(a), -.3, .1 + .45 * y - .9 * y * y)); ye(g_, 0, t > T1)
        z = sua(t, T1 - .1, T1 + .9); con_cam(cam, (.1, -6.0, 1.3), (0, -4.3, 1.15), z, (0, 0, 1.25), (0, 0, .85), 33, t=t, r=.07 * exp_(s if t < T1 else -1) + .05 * exp_(s if t > T1 else -1))
    return f


SACA = con_(RODI, D(brazo_R=(-.45, .45, -.75), antebrazo_R=(.25, .55, -.75), mano_R=(.4, .4, -.8)), rot={'torso': ((1, 0, 0), 6), 'cabeza': ((1, 0, 0), -4)}, curl=(.3, 1)); MUES = con_(RODI, D(brazo_R=(-.35, -.70, -.10), antebrazo_R=(.10, -.60, .85), mano_R=(.1, -.4, 1)), rot={'torso': ((1, 0, 0), 0), 'cabeza': ((1, 0, 0), -4)}, curl=(.3, 1)); ALZR = con_(RODI, D(brazo_R=(-.25, -.62, .75), antebrazo_R=(.06, -.45, 1), mano_R=(.05, -.4, 1)), rot={'torso': ((1, 0, 0), -6), 'cabeza': ((1, 0, 0), -20)}, curl=(.5, 1))
def f_control(cam, d, q):
    desierto(5, lambda x, y: abs(x) < 1 and y < 1); h = Fi('combate', (0, 0), 0); c = Control(1.25); T1 = q('f4', 'pesado') - .1; T2 = q('f4', 'levantado'); G_ = (R.gotas(10), sorted(obs('gota'), key=lambda o: o.name))[1]; T3 = acabaq = q('f4', 'vida', fin=True) + .1
    def f(t):
        k = .5 * sua(t, T1 + .1, T2) - .14 * sua(t, T2, T2 + .25) + .64 * sua(t, T2 + .3, T3 + .55) + .02 * sen(t * 55) * (T1 < t < T3 + .5)
        if t < T1: h.pasos(t, [con_(RODI, rot={'torso': ((1, 0, 0), 26), 'cabeza': ((1, 0, 0), 2)}), (.35, SACA, .4)])
        else: h.pone(SACA, MUES, c01(k * 2)) if k < .5 else h.pone(MUES, ALZR, c01(k * 2 - 1))
        h.cara('cansado' if t < T1 else 'dolor' if t < T3 + .5 else 'decidido'); h.cola(t, 5); c.en_mano(h, 'R', (.1, -.2, 1), 1 if t > T1 - .05 else 0, .35 + .25 * sen(t * 8) + .8 * sua(t, T3, T3 + .6)); hd = h.en('cabeza', k=.7)
        for n, g_ in enumerate(G_): y = (t * 1.6 + n * .618) % 1; a = pi * ((n * .381) % 1); g_.location = hd + Vector(((.14 + .4 * y) * cos(a), -.3, .1 + .45 * y - .9 * y * y)); ye(g_, 0, t > T1)
        con_cam(cam, (.2, -3.9, 1.0), (0, -3.3, .85), sua(t, 0, T3 + .4), (0, 0, .88), (-.02, 0, 1.12), 33, la=3, lb=0)
    return f


def f_ocaso(cam, d, q):
    desierto(1, lambda x, y: abs(x) < 1.2 and y < 1.5); o = gigante(13.5); h = Fi('combate', (.1, 0), 180); c = Control(1.25); T1 = q('f5', 'nunca') - .1; T2 = q('f5', 'botón') - .15; AL_ = espejo(con_(ALZR)); AL_ = con_(ALZR, D(brazo_R=(-.35, -.10, .95), antebrazo_R=(-.02, -.10, 1), mano_R=(0, -.1, 1)))
    def f(t):
        o.pasos(t, [con_(ALTIVO, rot=BAJO_), (T1 - .15, con_(ALTIVO, rot={'cabeza': [((0, 1, 0), 15), ((1, 0, 0), 26)]}), .45), (T2 + 1.2, con_(ALTIVO, rot={'cabeza': [((0, 1, 0), -12), ((1, 0, 0), 30)]}), .4)]); o.cara('serio' if t < T1 else 'susto'); aureola(o, t); h.pone(AL_, con_(AL_), 0, cara='decidido'); h.cola(t, 5); c.en_mano(h, 'R', (.05, .05, 1), 1, .5 + .3 * sen(t * 8)); ca = o.en('cabeza', k=.45)
        if t < T2: con_cam(cam, tuple(ca + Vector((-1.2, -6.6, -1.6))), tuple(ca + Vector((-.9, -5.6, -1.4))), sua(t, 0, T2), tuple(ca + Vector((0, 0, -.35))), tuple(ca + Vector((0, 0, -.30))), 30, la=3, lb=-3)
        else: con_cam(cam, (.55, -3.6, .7), (.45, -4.2, .55), sua(t, T2, d), (.05, 5, 3.5), (.05, 6, 3.9), 25)
    return f


def f_clic(cam, d, q):
    desierto(5); c = Control(6.); T1 = q('f6') + .12; C0 = Vector((0, 0, 1.4)); pi_m = M('dedo_m', (122, 80, 56)); un = M('una_m', (214, 170, 146)); de = Destello((255, 236, 170), 5.); P_ = BA.vacio('pulg', [cil('pg', (0, 0, 0), (.62, -.35, -.55), .115, pi_m, r2=.16, n=20, th=.01), bola('pgp', (0, 0, 0), .118, pi_m, .01, 1.), bola('pgu', (-.03, -.085, .045), .062, un, .006, .8, 14)]); an = [onda(f'on{i}', (255, 236, 160)) for i in range(3)]
    def f(t):
        s = t - T1; k = 1 - entra(t, 0, T1, 2) + .35 * sua(s, .15, .4); c.e.matrix_world = Matrix.Translation(C0 + Vector((0, .05, -.35))) @ Matrix.Rotation(rad(-9), 4, 'Y') @ Matrix.Scale(6., 4); bpy.context.view_layer.update(); b = c.e.matrix_world @ Vector((0, -.036, .095)); P_.location = b + Vector((.06, -.12, .02)) + Vector((.30, -.42, .10)) * k; c.h.location = b + Vector((0, -.02, 0)); c.h.scale = (3.4 + (1.2 * exp_(s, 3)),) * 3; de.pon(b + Vector((0, .5, 0)), .9 * sua(s, .10, .7) if s > 0 else 0)
        for i, r in enumerate(an): y = s - .1 * i; r.location = b + Vector((0, -.05, 0)); r.rotation_euler = (rad(90), 0, 0); r.scale = (max(.001, 2.2 * sale(y, 0, .6, 2)),) * 3; ye(r, 0, 0 < y < .55)
        con_cam(cam, (.12, -4.1, 1.5), (0, -3.6, 1.5), sua(t, 0, d), (0, 0, 1.46), (0, 0, 1.52), 33, la=4, lb=0, t=t, r=.05 * exp_(s))
    return f


# ---------- todos ----------
def e_llama(cam, d, q):
    desierto(5, lambda x, y: abs(x) < 1.4 and y < 1.5); a, b = Fi('combate', (0, 0), 0), Fi('supernova', (0, 0), 0, arma=False); T1 = .42; ct = Control(1.25); de = Destello((255, 226, 140), 4.4); J = bolas('ch', 40, (255, 240, 180), .05); hz = [rayo2d(f'rz{i}', .5 + .05 * i, [(-w, 0), (w, 0), (w * 1.5, 14), (-w * 1.5, 14)], c, al) for i, (w, c, al) in enumerate(((.75, (255, 214, 110), .35), (.42, (255, 238, 170), .55), (.16, (255, 255, 255), .95)))]; V = vivas(CIELO); c0 = [v[0].location.copy() for v in V]
    def f(t):
        s = t - T1; a.ve(s < 0); b.ve(s >= 0); a.pone(ALZR, cara='decidido'); ct.en_mano(a if s < 0 else b, 'R', (.05, -.2, 1), 1, .6 if s < 0 else 0); b.pone(ALZR, TRIUNFO, rebote(t, T1, T1 + .3), cara='decidido'); b.cola(t); pe = b.en('pecho', k=.45) if s >= 0 else a.en('pecho', k=.45); de.pon(pe + Vector((0, -.2, 0)), max(0, 1 - s / .4) if s >= 0 else .3 * t / T1); estalla(J, s, pe, 4., 1.1, 1.)
        for r in hz: r.scale = (max(.001, sale(s, 0, .25)), 1, 1); ye(r, 0, s > 0)
        [pon_viva(v, c, 1 + .6 * exp_(s - .25 - .05 * i, 5) if s > .25 + .05 * i else 0, t, i) for i, (v, c) in enumerate(zip(V, c0))]; con_cam(cam, (0, -3.6, 1.0), (0, -6.4, .7), sale(s, 0, .7, 2), (0, 0, 1.0), (0, 0, 1.9), 33, t=t, r=.10 * exp_(s, 4))
    return f


FILA = (('itzel', -1.02, .55, 14), ('nara', -.55, 1.25, 8), ('ciro', .60, 1.25, -8), ('tadeo', 1.10, .60, -14), ('bruno', .02, 1.95, 0))
def e_cinco(cam, d, q):
    desierto(5, lambda x, y: abs(x) < 3 and y < 3.5); F_ = [Fi(n, (x, y), g) for n, x, y, g in FILA]; h = Fi('supernova', (0, -.1), 0, arma=False); C_ = ((96, 236, 200), (206, 184, 255), (255, 120, 80), (150, 226, 140), (255, 220, 120)); ra = [halo(f'ra{i}{j}', (0, 0, 0), .55 - .06 * j, C_[i], .9) for i in range(5) for j in range(4)]; N = [nube(6, (214, 214, 246), .22, 10 + i, .8) for i in range(5)]; V = vivas(CIELO); c0 = [v[0].location.copy() for v in V]; fe = halo('fe', (0, 3.4, 1.4), 3.2, (255, 214, 120), .6)
    def f(t):
        h.pasos(t, [TRIUNFO, (.7, FIRME_, .4)], cara='decidido'); h.cola(t); [pon_viva(v, c, 1, t, i) for i, (v, c) in enumerate(zip(V, c0))]
        for i, a in enumerate(F_):
            T1 = .55 + .20 * i; u = c01((t - T1 + .35) / .35); a.pasos(t, [SALTO, (T1 - .08, AGACHA, .1), (T1 + .22, PX[a.t], .35, rebote)], sube=7 * (1 - u), cara='decidido'); a.ve(u > 0); sopla(N[i], t - T1, (a.xy[0], a.xy[1] - .1, .05), .8, .6, 10 + i)
            for j in range(4): r = ra[i * 4 + j]; r.location = (a.xy[0], a.xy[1] + .3, .9 + 7 * (1 - c01(u - .10 * j))); ye(r, 0, 0 < u and t < T1 + .15)
        con_cam(cam, (.2, -7.6, 1.0), (0, -6.6, .85), sua(t, 0, d), (0, .4, 1.35), (0, .4, 1.42), 32, t=t, r=.05 * max(exp_(t - .55 - .2 * i, 9) for i in range(5)))
    return f


def e_espera(cam, d, q):
    """Seis luces delante; Ocaso se cubre, lo piensa y se va."""
    desierto(1, lambda x, y: abs(x) < 3 and y < 3.5); X = (('itzel', -1.45), ('tadeo', -.90), ('nara', -.36), ('ciro', .80), ('bruno', 1.42)); F_ = [Fi(n, (x, .5 + .15 * abs(x)), 180, arma=False) for n, x in X]; h = Fi('supernova', (.22, -.35), 180, arma=False); o = gigante(14); T1 = q('e2', 'noche') if 0 else q('e2', 'a') ; T2 = q('e2', 'solo') - .1; V = vivas(CIELO); c0 = [v[0].location.copy() for v in V]; C_ = ((96, 236, 200), (150, 226, 140), (206, 184, 255), (255, 120, 80), (255, 220, 120), (150, 226, 255)); L = [halo(f'lu{i}', (0, 0, 0), .55, c, .95) for i, c in enumerate(C_)]; gr = halo('gr', (0, 4, 3.4), 4.6, (255, 240, 190), .8); TAPA = con_(ALTIVO, D(brazo_L=(.35, -.75, .45), antebrazo_L=(-.75, -.45, .55), mano_L=(-.8, -.2, .5)), rot={'cabeza': [((1, 0, 0), 14), ((0, 0, 1), 20)], 'torso': ((1, 0, 0), -8)}); AR_ = con_(TRIUNFO, D(brazo_R=(-.30, -.45, .85), antebrazo_R=(-.02, -.35, 1)))
    def f(t):
        for i, a in enumerate(F_ + [h]): a.pasos(t, [FIRME_, (.15 + .06 * i, AR_, .3), (T2 + .6, FIRME_, .5)]); L[i].location = a.mano('R', 1.8); L[i].scale = (max(.001, (.7 + .1 * sen(t * 9 + i)) * sua(t, .3, .6) * (1 - sua(t, T2 + .5, T2 + 1))),) * 3
        h.cola(t); gr.scale = (max(.001, sale(t, .5, 1.1) * (1 - sua(t, T1 + .6, T1 + 1.4))),) * 3; gr.location = (0, 6, 5.5); k = sua(t, T2, d - .3); o.pasos(t, [con_(ALTIVO, rot=BAJO_), (.7, TAPA, .35), (T1 + .7, con_(ALTIVO, rot={'cabeza': ((1, 0, 0), 22)}), .6)], y=14 + 1.2 * sale(t, .7, 1.4) + 10 * k, g=175 * sua(t, T2, T2 + 1.1), z=-.6 - 1.5 * k, cara='dolor' if t < T1 + .9 else 'calma'); aureola(o, t, 1 - .7 * k); [pon_viva(v, c, 1, t, i) for i, (v, c) in enumerate(zip(V, c0))]; con_cam(cam, (.3, -5.9, 1.0), (.1, -6.6, 1.2), sua(t, 0, d), (.05, 5, 3.4), (.05, 6, 3.7), 27)
    return f


def e_fin(cam, d, q):
    al = prado(); h = Fi('civil', (0, 0), 14); st = Estrellita(.11); c = Control(1.15); B = __import__('cuerpo_1')._bolp(); V = vivas([((.9, 30, 14.2), .95)] + [(p, r * .8) for p, r in CIELO]); c0 = [v[0].location.copy() for v in V]; m = [halo(f'lu{i}', (0, 0, 0), .10, (226, 255, 170), .9) for i in range(16)]; g = np.random.default_rng(3); W_ = [g.uniform(size=3) for _ in m]; T1 = q('e3', 'hay') - .2; T2 = q('e3', 'chanclas'); T3 = q('e3', 'cuidándola'); LAZ = con_(SUELO, D(brazo_R=(-.35, -.55, -.60), antebrazo_R=(.10, -.75, .55), mano_R=(.1, -.6, .8)), rot={'cabeza': ((1, 0, 0), -26), 'torso': ((1, 0, 0), -10)}); COM = con_(LAZ, rot={'cabeza': [((1, 0, 0), -4), ((0, 0, 1), 16)], 'torso': ((1, 0, 0), -10)})
    def f(t):
        h.pasos(t, [LAZ, (T3 - .1, COM, .4)], z=.0, sube=-.07, cara='chill' if t < T3 + .2 else 'feliz'); h.cola(t, 5, 3); c.en_mano(h, 'R', (.1, -.1, 1), 1, .4); B.location = (-.52, -.45, .03); st.pon((.52, -.25, .42 + .04 * sen(t * 3)), t, 1, 0, -20); [pon_viva(v, p, 1.0 + (.25 * sen(t * 3) if i == 0 else 0), t, i) for i, (v, p) in enumerate(zip(V, c0))]
        for o, w in zip(m, W_): o.location = (-2.4 + 4.8 * w[0] + .3 * sen(t + w[1] * 9), -1 + 5 * w[1], .3 + 1.8 * w[2] + .15 * sen(t * 1.3 + w[0] * 9)); o.scale = (.6 + .5 * sen(t * 3 + w[2] * 9),) * 3
        z = sua(t, T1 - 1.0, T1 + .9); w = sua(t, T2 + .2, d); con_cam(cam, (.1, -6.4, 1.2), (.1, -4.3, .95), z, (.25, 14, 9.6), (.08, 0, .82), 33)
        if w > 0: con_cam(cam, (.1, -4.3, .95), (.0, -6.2, 1.3), w, (.08, 0, .82), (.1, 0, 1.95), 33)
    return f


if __name__ == '__main__': corre(sys.modules[__name__], {**TI.PLANOS, **{k: AP.PLANOS[k] for k in ('a1', 'a2', 'a5', 'a6')}})
