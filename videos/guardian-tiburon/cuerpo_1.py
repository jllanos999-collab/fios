"""La estrella, la Orden, la Escalera de Itzel y la Cascada de Tadeo: python cuerpo_1.py SALIDA plano..."""
from motor import *
from apertura import SENT, CAIDO_
BOL = Vector((.50, -.95, .56)); SILLA = dict(x=-.42, y=.40, g=8, z=.06, pisa=False)
SENTC = {**SENT, 'dirs': {**SENT['dirs'], **D(brazo_R=(-.45, -.55, -.60), antebrazo_R=(.55, -.45, .80), mano_R=(.5, -.1, .8))}}
SENTS = {**SENT, 'dirs': {**SENT['dirs'], **D(brazo_R=(-.80, -.45, .15), antebrazo_R=(-.20, -.55, .85), mano_R=(-.2, -.3, 1), brazo_L=(.80, -.45, .15), antebrazo_L=(.20, -.55, .85), mano_L=(.2, -.3, 1), muslo_L=(.45, -1, .25), muslo_R=(-.45, -1, .25))}, 'rot': {'torso': ((1, 0, 0), -14)}, 'curl': (.05, .05)}
ASOMA = {**SENT, 'rot': {'torso': [((1, 0, 0), 26), ((0, 0, 1), 14)], 'cabeza': [((1, 0, 0), 4), ((0, 0, 1), 20)]}, 'curl': (.5, .5)}


def papas_(): L = sorted((o for o in obs('pa') if o.name[2:].isdigit()), key=lambda o: o.name); return L, [np.mean([v.co for v in o.data.vertices], 0) for o in L]
def vuelan(L, c0, s, sem=4):
    g = np.random.default_rng(sem)
    for o, c in zip(L, c0):
        a, b, w = g.uniform(-1, 1), g.uniform(-.9, .3), g.uniform(2.2, 4.2)
        if s <= 0: o.location = (0, 0, 0); continue
        z = c[2] + w * s - 4.9 * s * s; o.location = (a * 1.3 * s, b * 1.2 * s, max(.03, z) - c[2])
        if z < .03: u = (w + math.sqrt(w * w + 19.6 * c[2])) / 9.8; o.location.x, o.location.y = a * 1.3 * u, b * 1.2 * u


def s_cae(cam, d, q):
    sala(); h = Fi('civil'); L, c0 = papas_(); st = Estrellita(.13); T0 = q('s1', 'directo') + .15; A = Vector((-.9, 2.5, 4.6)); N = nube(9, (255, 240, 190), .16, 3, .8); co = [halo(f'co{i}', (0, 0, 0), .30 - .03 * i, (255, 230, 150), .7) for i in range(8)]; fl = halo('flash', BOL + Vector((0, -.2, .1)), 1.5, (255, 244, 200), .9)
    def f(t):
        k = entra(t, T0 - .55, T0, 1.4); P_ = lambda u: A.lerp(BOL, u) + Vector((0, 0, .5 * sen(pi * u))); s = t - T0
        h.pasos(t, [SENT, (.15, SENTC, .4), (T0 - 1.0, SENT, .4), (T0 - .45, ASOMA, .30), (T0, SENTS, .16, rebote), (T0 + 1.0, ASOMA, .5)], **SILLA); h.cara('feliz' if t < T0 - .5 else 'susto'); h.cola(t, 4, 3)
        v = 0 < k < 1; st.pon(P_(k) if s < 0 else BOL + Vector((0, 0, -.18 + .20 * rebote(s, .45, .85))), t, 1 if v or s > .45 else 0, 400 * k if s < 0 else 0)
        for i, o in enumerate(co): o.location = P_(max(0, k - .05 * (i + 1))); o.hide_render = not v
        vuelan(L, c0, s); sopla(N, s, tuple(BOL), 1.0, .6, 3); fl.scale = (max(.001, 1 - s / .3),) * 3; fl.hide_render = not 0 <= s < .3; z = sua(t, T0 - .1, T0 + .8); z0 = sua(t, 0, T0)
        con_cam(cam, mz((.05, -6.2, 1.7), (0, -5.6, 1.65), z0), (.12, -4.6, 1.35), z, mz((0, .3, 1.75), (0, .3, 1.60), z0), (.06, 0, .80), 33, t=t, r=.10 * exp_(s))
    return f


exp_ = lambda s, v=7: math.exp(-max(0, s) * v) * (s >= 0)


def s_ver(cam, d, q):
    sala(); [setattr(o, 'hide_render', True) for o in obs('pa') if o.name[2:].isdigit() and int(o.name[2:]) % 2]; h = Fi('civil'); st = Estrellita(.13); T1 = q('s2', 'era')
    def f(t):
        h.pasos(t, [ASOMA, (T1, SENT, .4)], **SILLA); h.cara('susto' if t < T1 else 'chill'); h.cola(t, 4, 3); st.pon((.36, -.95, .62 + .55 * sale(t, 0, .7) + .03 * sen(t * 4)), t, 1, 0, 30 * sen(t * 1.4) - 10); con_cam(cam, (.35, -3.6, 1.35), (.25, -3.1, 1.32), sua(t, 0, d), (.06, 0, .95), (.10, 0, .98), 34, la=-3, lb=2)
    return f


def s_cielo(cam, d, q):
    """Cada estrella con quien la cuida; al final una se apaga."""
    desierto(3); K = ('itzel', 'tadeo', 'ciro'); X = (-1.28, 0, 1.28); F_ = [Fi(n, (x, 5.6 + abs(x) * .3), 0, arma=False) for n, x in zip(K, X)]; V = vivas([((x * 1.02, 5.4 + abs(x) * .3, 2.95), .30) for x in X] + [((-3.2, 14, 8.6), .4), ((2.6, 15, 9.8), .5), ((-.6, 16, 11.4), .45), ((3.9, 16, 7.4), .35)]); TA = q('s2', 'apaga'); N = nube(8, (120, 112, 176), .3, 4, .8); p = con_(TRIUNFO, curl=(1, .1))
    c0 = [v[0].location.copy() for v in V]
    def f(t):
        for i, h in enumerate(F_): h.pasos(t, [p, (TA + .25, RODI, .7)] if i == 1 else [p], z=.0); h.cara('calma' if t < TA or i != 1 else 'susto')
        for i, v in enumerate(V): pon_viva(v, c0[i], (1 + .7 * exp_(t - TA + .12, 12) if t < TA else 0) if i == 1 else 1, t, i)
        sopla(N, t - TA, tuple(c0[1]), .8, .7, 4); z = sua(t, 0, d); con_cam(cam, (0, -5.2, 1.9), (0, -3.6, 2.0), z, (0, 5.5, 2.15), (0, 5.5, 1.85), 33)
    return f


def s_pecho(cam, d, q):
    sala(); h = Fi('civil', (-.05, -.35), 0); st = Estrellita(.13); T1 = q('s3', 'ella'); T2 = q('s3', 'pecho') - .10; J = bolas('ch', 26, (190, 236, 255), .035); de = Destello((255, 230, 140), 1.6); lu = halo('luzp', (0, 0, 0), .55, (255, 230, 130), .9); LL = con_(PARADO, D(brazo_L=(.30, -.75, -.10), antebrazo_L=(-.10, -.95, .25), mano_L=(-.1, -1, .2), brazo_R=(-.30, -.75, -.10), antebrazo_R=(.10, -.95, .25), mano_R=(.1, -1, .2)), curl=(.2, .2)); MI = con_(PARADO, D(brazo_L=(.55, -.35, -.55), antebrazo_L=(.40, -.70, .50), brazo_R=(-.55, -.35, -.55), antebrazo_R=(-.40, -.70, .50)), rot={'cabeza': ((1, 0, 0), 8)}, curl=(.1, .1))
    [setattr(o, 'hide_render', True) for n in ('mesa', 'mp', 'bol', 'lata', 'pa') for o in obs(n) if n != 'pa' or o.name[2:].isdigit()]
    def f(t):
        s = t - T2; h.pasos(t, [LL, (.35, con_(LL, rot={'torso': ((1, 0, 0), 8)}), .3), (T1, PARADO, .3), (T2, SALTO, .14), (T2 + .35, MI, .4)], sube=.30 * sen(pi * c01(s / .45))); h.cara('decidido' if t < T1 else 'susto'); h.cola(t); pe = h.en('pecho', k=.45) + Vector((0, -.20, 0)); a = Vector((0, -1.05, 1.22)); u = entra(t, T2 - .22, T2, 2); w = sua(t, T1 - .1, T1 + .6)
        c = a.lerp(a + Vector((.45 * sen(6 * w), -.1, .35 * w)), w).lerp(pe, u); st.pon(c, t, 1 - .5 * u if s < 0 else 0, 0, 20 * sen(t * 3)); de.pon(pe, max(0, 1 - s / .35) if s >= 0 else 0); estalla(J, s, pe, 2.2, .7); lu.location = pe + Vector((0, -.02, 0)); lu.scale = (max(.001, (s > 0) * (.8 + .25 * sen(t * 7))),) * 3; con_cam(cam, (.35, -4.6, 1.45), (.10, -3.7, 1.45), sua(t, 0, d), (0, 0, 1.02), (0, 0, 1.10), 35, la=3, lb=-2, t=t, r=.06 * exp_(s))
    return f


ORDEN = (('itzel', -2.35), ('tadeo', -1.18), ('nara', 0.), ('ciro', 1.18), ('bruno', 2.42))
def o_fila(cam, d, q):
    faro(); import estilo; F_ = [Fi(n, (x, .3), 0) for n, x in ORDEN]; P_ = {n: con_({**estilo.POSE[n], 'rot': {}}) for n, _ in ORDEN}; T1 = q('o1', 'cinco') - .1
    def f(t):
        for i, h in enumerate(F_): h.pone(P_[h.t], cara='serio' if h.t in ('nara', 'tadeo') else 'decidido')
        z = sua(t, 0, T1); w = sua(t, T1 + .1, d); con_cam(cam, (1.0, -9.5, 3.4), (-2.5, -3.6, 1.55), z, (1.0, 6, 4.6), (-2.35, .3, 1.22), 33)
        if w > 0: con_cam(cam, (-2.5, -3.6, 1.55), (2.5, -3.9, 1.55), w, (-2.35, .3, 1.22), (2.42, .3, 1.28), 33)
    return f


def o_el(cam, d, q):
    faro(); h = Fi('civil', (0, .3), 0); g = np.random.default_rng(3); pa = M('papa', (252, 208, 96)); B = BA.vacio('bv', [torno('bol', [(.06, 0), (.15, .09), (.16, .10)], M('bol', (92, 186, 206)))] + [bola(f'px{i}', (g.uniform(-.09, .09), g.uniform(-.09, .09), .10 + g.uniform(0, .04)), .045, pa, .003, .35, 8) for i in range(16)]); u = bola('pu', (0, 0, 0), .045, pa, .003, .35, 8); lu = halo('luzp', (0, 0, 0), .4, (255, 230, 130), .8)
    def f(t):
        h.pone(TAZA, COME, sua(t, .25, .6) - .0, cara='chill' if t < .55 else 'feliz'); h.cola(t); B.location = h.mano('L', 1.4) + Vector((-.10, -.04, .0)); u.location = h.mano('R', 1.7); lu.location = h.en('pecho', k=.45) + Vector((0, -.22, 0)); con_cam(cam, (.0, -3.9, 1.45), (0, -3.6, 1.45), sua(t, 0, d), (0, .3, 1.10), (0, .3, 1.12), 34)
    return f


def o_arm(cam, d, q):
    """La armadura crece de la estrella: tres siluetas de luz detras de el."""
    m = espejo_ = globals()['espejo_m'](); h = Fi('civil', (0, -.2), 0); az = P.NT('fantasma'); transparente(az, lin((120, 214, 255)), .42); T = [Fi(n, (0, 1.0), 0, 1.25 + .12 * i) for i, n in enumerate(('chispa', 'caballero', 'supernova'))]
    for f_ in T:
        for o in f_.partes:
            for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = az.m
            [setattr(x, 'show_render', False) for x in o.modifiers if x.type == 'SOLIDIFY']
    lu = halo('luzp', (0, 0, 0), .5, (255, 230, 130), .95); J = bolas('ch', 24, (190, 236, 255), .03); C_ = (q('o3', 'te'), q('o3', 'cada'), q('o3', 'no', n=1))
    def f(t):
        m(t); h.pone(PARADO, con_(TRIUNFO, rot=ARRIBA), 0, cara='susto' if t < C_[1] else 'decidido'); h.cola(t); n = sum(t >= c for c in C_) - 1
        for i, f_ in enumerate(T): f_.ve(i == n); f_.pone(FIRME_, z=.05 + .03 * sen(t * 2))
        pe = h.en('pecho', k=.45) + Vector((0, -.2, 0)); lu.location = pe; s = t - C_[max(0, n)]; lu.scale = (.7 + 1.2 * exp_(s if n >= 0 else -1, 4),) * 3; estalla(J, s if n >= 0 else -1, pe, 2.4, .7, 1.); con_cam(cam, (0, -5.4, 1.35), (0, -6.4, 1.35), sua(t, 0, d), (0, .3, 1.10), (0, .3, 1.30), 34)
    return f


espejo_m = globals()['espejo'] if False else __import__('lugares').espejo


# ---------- la Escalera de los Tres Mil ----------
pend = lambda x: AL * x / HU + .015
def i_sube(cam, d, q):
    escalera(); h = Fi('civil', (-.35, .1), 40); i = Fi('itzel', (.30, .75), 90, arma=False); T0 = q('i1', 'sube'); T1 = q('i1', 'antes'); R_ = [rayo2d(f'es{k}', .75 - .02 * k, [(0, -.02), (1.6, -.02 + 1.6 * AL / HU), (1.6, .05 + 1.6 * AL / HU), (0, .05)], c, .75) for k, c in enumerate(((120, 255, 220), (255, 255, 255), (90, 210, 255)))]; N = nube(9, (255, 255, 255), .2, 2, .8); AG = con_(SUBE_M, rot={'torso': ((1, 0, 0), 20)})
    def f(t):
        s = t - T1; u = entra(t, T1 - .1, T1 + .55, 2); x = .30 + 9 * u
        if t < T0: i.pone(FIRME_, PARADO, 0, x=.30, g=30, z=pend(.30) - .1, cara='sonrisa')
        elif t < T1: i.pone(FIRME_, AG, sua(t, T0, T0 + .3), x=.30, g=mz((30,), (90,), sua(t, T0, T0 + .3))[0], z=pend(.30) - .1, cara='decidido')
        else: i.rueda(t * 5, ESC, x=x, g=90, z=pend(x), cara=None) if 0 else (i.ciclo(t * 5, ESC), i.va(x=x, g=90, z=pend(x)))
        i.ve(s < .5)
        for k, o in enumerate(R_): y = s - .06 * k; o.hide_render = not 0 < y < .8; o.location = (.3 + min(6, 9 * max(0, y) * 1.6) * .8 - 1.2, 0, pend(.3 + min(6, 9 * max(0, y) * 1.6) * .8 - 1.2) + .5 + .45 * k); o.scale = (1 + 2 * c01(y * 3), 1, 1 - c01(y / .8))
        sopla(N, s, (.3, .6, pend(.3)), 1.3, .6, 3); h.pasos(t, [con_(PARADO, rot={'cabeza': ((0, 0, 1), 20)}), (T1 + .1, con_(MIRA_AR, rot={'cabeza': [((1, 0, 0), -20), ((0, 0, 1), 10)], 'torso': ((1, 0, 0), -6)}), .25), (T1 + 1.6, con_(MIRA_AR, D(brazo_R=(-.45, -.6, .3), antebrazo_R=(.6, -.2, .8), mano_R=(.7, 0, .4)), curl=(.3, .1)), .35)], z=pend(-.36)); h.cara('chill' if t < T1 else 'susto'); h.cola(t)
        z = sua(t, T1 - .1, T1 + 1.0); con_cam(cam, (.1, -5.2, 1.5), (.7, -7.4, 1.0), z, (.1, .4, 1.05), (.55, .4, 1.95), 34, t=t, r=.05 * exp_(s))
    return f


def i_colib(cam, d, q):
    """Un colibri de verdad, con el corazon a la vista."""
    escalera(); T0 = 0; v1, v2, v3 = M('cb1', (44, 176, 132)), M('cb2', (232, 244, 240)), M('cb3', (222, 60, 104)); al = P.NT('cb_a'); transparente(al, lin((190, 240, 255)), .55); C0 = Vector((.2, -.6, 1.75))
    cu_ = bola('cbo', (0, 0, 0), .30, v1, .010, .72); pa_ = bola('cbp', (-.20, -.03, -.03), .20, v2, .008, .8); ca = bola('cbc', (-.34, 0, .20), .155, v1, .010, .95); go = bola('cbg', (-.36, -.03, .07), .11, v3, .007, .7); pi_ = cil('cbi', (-.46, 0, .22), (-.92, 0, .25), .020, M('cbk', (40, 36, 52)), r2=.004, n=10, th=.004); oj = bola('cbj', (-.39, -.135, .24), .032, luz('cbn', (24, 18, 32)), 0, 1, 10); br = bola('cbr', (-.40, -.165, .252), .010, luz('cbw', (255, 255, 255)), 0, 1, 8); co = objeto('cbt', [(.22, -.02, .02), (.70, -.02, -.24), (.62, -.02, -.02), (.72, -.02, .10), (.24, -.02, .12)], [(0, 1, 2, 3, 4)], v1, th=.01, fuera=False)
    e = BA.vacio('cbv', [cu_, pa_, ca, go, pi_, oj, br, co]); A_ = [objeto(f'cba{s}', [(0, 0, 0), (.16, s * .02, .16), (.62, s * .06, .40), (.80, s * .06, .34), (.52, s * .03, .08), (.20, 0, -.05)], [(0, 1, 2, 3, 4, 5)], al.m, th=0, fuera=False) for s in (-1, 1)]; cz = P.NT('czz'); transparente(cz, lin((255, 74, 96)), .95); th = np.linspace(0, 2 * pi, 40, endpoint=False); cora = objeto('cora', [(.0085 * 16 * sen(a)**3, 0, .0085 * (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a))) for a in th], [tuple(range(40))], cz.m, th=0, fuera=False); hz = halo('coh', (0, 0, 0), .30, (255, 150, 160), .35)
    def f(t):
        c = C0 + Vector((.05 * sen(t * 2.1), 0, .05 * sen(t * 3.3))); e.location = c; e.rotation_euler = (0, rad(-14 + 3 * sen(t * 2)), 0)
        for s, o in zip((-1, 1), A_): o.location = c + Vector((.02, s * .16 - .10, .14)); o.rotation_euler = (0, rad(-62 + 58 * sen(t * 47 + s)), rad(s * 14)); 
        k = 1 + .22 * abs(sen(t * 40)); cora.location = c + Vector((-.06, -.36, -.03)); cora.scale = (k,) * 3; hz.location = c + Vector((-.06, -.34, -.03)); hz.scale = (k * 1.1,) * 3; con_cam(cam, (.05, -5.0, 1.9), (.0, -4.1, 1.85), sua(t, 0, d), (.12, 0, 1.40), (.12, 0, 1.45), 34, la=-2, lb=2)
    return f


def i_muere(cam, d, q):
    escalera(); h = Fi('civil', (0, .1), 78); G_ = (R.gotas(12), sorted(obs('gota'), key=lambda o: o.name))[1]; T1 = q('i2', 'estaba') if 0 else q('i2', 'escribiendo'); co = P.NT('czz'); transparente(co, lin((255, 74, 96)), .95); th = np.linspace(0, 2 * pi, 40, endpoint=False); cora = objeto('cora', [(.013 * 16 * sen(a)**3, 0, .013 * (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a))) for a in th], [tuple(range(40))], co.m, th=0, fuera=False)
    pap = caja('papel', (0, 0, 0), (.20, .010, .27), M('papel', (250, 244, 226)), 0, th=.004); lin_ = [caja(f'pl{i}', (0, 0, 0), (.14, .012, .012), M('papel_l', (70, 60, 90)), 0, th=0) for i in range(5)]; PE = BA.vacio('pv', [pap] + lin_); [setattr(o, 'location', (0, -.003, .09 - .04 * i)) for i, o in enumerate(lin_)]; HOJ = con_(RODI, D(brazo_L=(.10, -.80, -.45), antebrazo_L=(-.10, -.75, .55), mano_L=(0, -.3, 1), brazo_R=(-.25, -.65, -.55), antebrazo_R=(.40, -.85, .35), mano_R=(.4, -.7, .4)), curl=(.7, .8))
    def f(t):
        x = -.25 + .42 * min(t, T1 - .2) ; u = t * .9
        if t < T1 - .2: h.rueda(u, [GATEA, GATEB], x=x, z=pend(x) - .02, g=80)
        else: h.pone(GATEA, HOJ, sua(t, T1 - .2, T1 + .25), x=x, z=pend(x) - .02, g=40 + 40 * (1 - sua(t, T1 - .2, T1 + .25)))
        h.cara('cansado' if int(t * 2) % 3 else 'dolor'); w = t > T1; [ye(o, 0, w) for o in [pap] + lin_]; PE.location = h.mano('L', 1.4) + Vector((0, -.03, .08)); PE.rotation_euler = (0, rad(8 * sen(t * 9)), rad(20)); hd = h.en('cabeza', k=.7)
        for i, o in enumerate(G_): y = (t * 1.5 + i * .618) % 1; a = pi * ((i * .381) % 1); o.location = hd + Vector(((.12 + .40 * y) * cos(a), -.22, .10 + .45 * y - .9 * y * y)); o.scale = (.9,) * 3
        k = 1 + .25 * max(0, sen(t * 2 * pi * 3)); cora.location = h.en('pecho', k=.5) + Vector((.12, -.34, .02)); cora.scale = (.75 * k,) * 3; cora.hide_render = w; z = pend(x); con_cam(cam, (x + .3, -4.3, z + 1.15), (x + .25, -3.7, z + 1.0), sua(t, 0, d), (x + .15, .1, z + .42), (x + .12, .1, z + .40), 34, la=-4, lb=3)
    return f


def i_ritmo(cam, d, q):
    escalera(); h = Fi('civil', (0, -.05), 78); i = Fi('itzel', (0, .75), 78, arma=False); T1 = q('i3', 'un') if 0 else q('i3', 'paso') - .15; AI = P.NT('aire'); transparente(AI, lin((236, 250, 255)), .7); a_ = [halo(f'ai{k}', (0, 0, 0), .12, (240, 252, 255), .85) for k in range(5)]
    def f(t):
        u = .30 * t + .62 * max(0, t - T1) * .55; x = u * .72 * 1.0; h.rueda(u, ESC, x=x - .10, z=pend(x - .10)); h.cara('cansado' if t < T1 else 'decidido'); xi = x + .42; i.rueda(u + .25, ESC, x=xi, z=pend(xi)); i.cara('sonrisa' if t < T1 else 'calma'); bo = h.en('cabeza', k=.25) + Vector((.22, -.06, 0)); y = (t * 1.1) % 1
        for k, o in enumerate(a_): w = c01(y * 1.6 - .10 * k); o.hide_render = t < T1 or not 0 < w < 1; o.location = bo + Vector((.50 * w, -.05, .06 * w + .04 * sen(k * 2 + t))); o.scale = ((.4 + 1.2 * w) * (1 - w**3),) * 3
        z = pend(x); con_cam(cam, (x + .75, -4.4, z + 1.35), (x + .60, -4.0, z + 1.30), sua(t, 0, d), (x + .22, .3, z + .92), (x + .18, .3, z + .95), 34)
    return f


def _bolp(): g = np.random.default_rng(3); pa = M('papa', (252, 208, 96)); return BA.vacio('bv', [torno('bol', [(.06, 0), (.15, .09), (.16, .10)], M('bol', (92, 186, 206)))] + [bola(f'px{i}', (g.uniform(-.09, .09), g.uniform(-.09, .09), .10 + g.uniform(0, .04)), .045, pa, .003, .35, 8) for i in range(16)])
def i_mes(cam, d, q):
    escalera(); h = Fi('civil', (0, .1), 78); TI_ = con_(RODI, D(brazo_L=(.30, .55, -.85), brazo_R=(-.30, .55, -.85)), rot={'torso': ((1, 0, 0), -14), 'cabeza': ((1, 0, 0), -26)}); N = nube(7, (236, 226, 210), .12, 2, .8); T1 = q('i4', 'cien') + .1
    def f(t):
        x = .55 * min(t, T1)
        if t < T1: h.rueda(t * .9, ESC, x=x, z=pend(x))
        else: h.pone(SUBE_M, RODI, rebote(t, T1, T1 + .28, 1), x=x, z=pend(x) - .03)
        h.cara('cansado' if t < T1 else 'dolor'); sopla(N, t - T1 - .1, (x, -.1, pend(x) + .05), .7, .5, 2); z = pend(x); con_cam(cam, (x + .2, -4.4, z + 1.2), (x + .2, -4.0, z + 1.1), sua(t, 0, d), (x + .05, .1, z + .72), (x + .05, .1, z + .62), 34, la=-3)
    return f


def i_seis(cam, d, q):
    escalera(True); h = Fi('civil', (0, .1), 78); B = _bolp(); R_ = [rayo2d(f'es{k}', .5 + .05 * k, [(0, -.015), (.9, -.015), (.9, .015), (0, .015)], (220, 244, 255), .6) for k in range(10)]; g = np.random.default_rng(2); f0 = [g.uniform(size=2) for _ in R_]
    def f(t):
        x = 1.55 * t; h.rueda(t * 2.1, ESCB, x=x, z=pend(x)); h.cara('feliz' if t > d * .5 else 'decidido'); h.cola(t, 14, 9); B.location = h.mano('L', 1.4) + Vector((.02, -.10, .0)); B.rotation_euler = (0, 0, 0); z = pend(x)
        for o, w in zip(R_, f0): v = (w[0] - t * (1.6 + w[1])) % 1; o.location = (x - 2.2 + 4.4 * v, 0, z + 2.6 * w[1] + (v - .5) * 2.0); o.rotation_euler = (0, -math.atan2(AL, HU), 0)
        con_cam(cam, (x + .5, -4.9, z + 1.1), (x + .9, -4.4, z + 1.2), sua(t, 0, d), (x + .12, .1, z + .92), (x + .12, .1, z + .95), 34, la=2, lb=-3)
    return f


def i_luz(cam, d, q):
    """Arriba: primera pieza."""
    escalera(True); X0 = 30 * HU; Z0 = pend(X0) - .015; caja('rell', (X0 + 2.2, .35, Z0 - .5), (4.4, 2.8, 1.0), bpy.data.materials['escal'], .012, th=.012); [ye(bpy.data.objects[f'e{i}'], 0, False) for i in range(31, 60)]; h = Fi('civil', (X0 + .6, .1), 12, z=Z0); h2 = Fi('chispa', (X0 + .6, .1), 12, z=Z0); T1 = q('i5', 'encendió') + .15; J, K_ = bolas('ch', 30, (170, 232, 255), .035), bolas('cj', 24, (255, 240, 170), .03); de = Destello(); lu = halo('luzp', (0, 0, 0), .5, (255, 230, 130), .95); MIB = con_(PARADO, D(brazo_R=(-.55, -.70, -.15), antebrazo_R=(-.05, -.65, .85), mano_R=(0, -.3, 1), brazo_L=(.45, -.10, -.9), antebrazo_L=(.10, -.35, -.9)), rot={'cabeza': [((1, 0, 0), 4), ((0, 0, 1), -14)]}, curl=(.4, 1))
    MP = con_(PARADO, rot={'cabeza': ((1, 0, 0), 28)})
    def f(t):
        s = t - T1; h.ve(s < 0); h2.ve(s >= 0); h.pasos(t, [RODI, (.15, MP, .7)], cara='cansado' if t < .8 else 'susto'); h2.pone(MP, MIB, sua(t, T1 + .1, T1 + .5), cara='susto' if s < .55 else 'feliz'); H_ = h if s < 0 else h2; H_.cola(t); pe = H_.en('pecho', k=.45) + Vector((0, -.22, 0)); br = H_.en('antebrazo.R', k=.5) + Vector((0, -.15, 0)); lu.location = pe; lu.scale = ((.4 + .9 * sua(t, .3, T1)) * (1 - .55 * sua(t, T1 + .2, T1 + .7)) + .06 * sen(t * 8),) * 3; junta(K_, t - T1 + .9, pe, 1.5, .9); de.pon(br, .8 * max(0, 1 - s / .4) if s >= 0 else 0); estalla(J, s, br, 2.4, .8); con_cam(cam, (X0 + .9, -4.2, Z0 + 1.35), (X0 + .75, -3.3, Z0 + 1.42), sua(t, 0, T1 + .2), (X0 + .6, .1, Z0 + .98), (X0 + .62, .1, Z0 + 1.10), 34, t=t, r=.05 * exp_(s))
    return f


# ---------- la Cascada del Trueno ----------
import estilo as X_; TAD = con_({**X_.POSE['tadeo'], 'rot': {}}); TAD2 = con_(TAD, rot={'cabeza': ((1, 0, 0), 14)})
CHO = lambda w, si: [ye(o, 0, si) for o in w.K[2:]]
def t_tadeo(cam, d, q):
    w = cascada(); a = Fi('tadeo', (0, .45), 0, z=.36); h = Fi('chispa', (-.85, -1.5), 158, z=.20); T1 = q('t1', 'regla') if 0 else q('t1', 'quédate')
    def f(t):
        c = a.en('cabeza', k=.9); w(t, (c.x, c.y, c.z + .24)); a.pone(TAD, cara='calma' if t < T1 or t > T1 + 1.0 else 'sonrisa'); h.pasos(t, [con_(PARADO, rot={'cabeza': ((0, 0, 1), -14)}), (T1 - .4, con_(PARADO, D(brazo_R=(-.55, -.35, -.55), antebrazo_R=(.35, -.35, .95), mano_R=(.5, 0, .8)), rot={'cabeza': ((0, 0, 1), -14)}, curl=(.4, .3)), .4)], cara='chill'); h.cola(t); z = sua(t, 0, d); con_cam(cam, (.5, -8.2, 2.4), (.05, -6.9, 1.75), z, (-.1, .5, 2.6), (-.25, .3, 1.45), 33)
    return f


def t_champu(cam, d, q):
    w = cascada(); h = Fi('chispa', (0, -.4), 180, z=.36); T0 = q('t2', 'él') ; T1 = q('t2', 'champú') + .30; bo = BA.vacio('chv', [cil('chb', (0, 0, -.10), (0, 0, .08), .050, M('chm', (255, 122, 170)), n=18, th=.005), cil('cht', (0, 0, .08), (0, 0, .13), .022, M('chn', (255, 250, 240)), n=12, th=.004), caja('che', (0, -.047, -.01), (.06, .012, .09), M('chl', (255, 250, 240)), 0, th=.003)]); N = nube(12, (244, 254, 255), .3, 3, .9); PASA_ = con_(PARADO, D(brazo_R=(-.45, -.55, .30), antebrazo_R=(.05, -.30, 1), mano_R=(0, -.2, 1)), curl=(.4, .9)); pz = roca('ori', (0, -2.2, .0), (1.1, .9, .5), bpy.data.materials['roca_z'], 71, 34, .014)
    for v in pz.data.vertices: v.co.z = min(v.co.z, .25)
    def f(t):
        s = t - T1; w(t, (0, .4, 2.0) if t > T1 - .25 and s < .15 else (0, .5, .9)); x = 0
        if s < 0: k = sua(t, T0 + .1, T1 - .05); y = -2.2 + 2.6 * k; h.ciclo(k * 1.6, ANDA_) if 0 < k < 1 else h.pone(PASA_); h.va(x=0, y=y, g=180 - (150 * (1 - sua(t, .1, T0 + .2)) if t < T0 + .2 else 0), z=.25 + .11 * k); h.cara('feliz')
        else: u = c01(s / .62); h.pone(PASA_, VUELA, sua(s, 0, .12)); h.pon(-.0 + .15 * u, .4 - 5.6 * u, 30 + 0 * u, .45 + 1.5 * u - .9 * u * u, pisa=False, inclina=-30 * u); h.r.rotation_euler.rotate_axis('Y', rad(200 * u)); h.cara('susto'); h.ve(u < 1)
        bo.location = h.mano('R', 1.7) if s < .06 else Vector((.15 - 1.3 * s, -.2 - 2.6 * s, 2.2 + 1.2 * s - 4.5 * s * s)); bo.rotation_euler = (0, 9 * max(0, s), 0) if s > 0 else (0, 0, 0); sopla(N, s - .02, (0, .2, 1.0), 1.8, .7, 3); con_cam(cam, (.35, -6.4, 1.7), (.1, -5.7, 1.65), sua(t, 0, T1), (0, -.4, 1.10), (0, 0, 1.45), 33, t=t, r=.10 * exp_(s))
    return f


ANDA_ = [con_(p, {**CD}) for p in ANDA]
def t_cerebro(cam, d, q):
    """Lo intenta con cara de esfuerzo: se dobla y se vuelve a levantar."""
    w = cascada(); h = Fi('chispa', (0, .30), 0, z=.36); T1 = q('t3', 'es') if 0 else q('t3', 'cerebro'); EM2 = con_(EMPUJA, D(muslo_L=(.45, -.75, -.60), muslo_R=(-.45, -.75, -.60), pierna_L=(.02, .60, -.80), pierna_R=(-.02, .60, -.80), brazo_L=(.80, -.20, .25), brazo_R=(-.80, -.20, .25)), rot={'torso': ((1, 0, 0), 16), 'cabeza': ((1, 0, 0), 2)}); el = [rayo2d(f'el{i}', -.05, [(0, 0), (.10, .07), (.07, .10), (.20, .20), (.08, .13), (.11, .10)], (255, 236, 110), 1.) for i in range(6)]
    def f(t):
        k = .5 - .5 * cos(t * 2.4); k = k if t < T1 else k * .35 * (1 - sua(t, T1 + 1.0, d)); h.pone(EMPUJA, EM2, k); h.r.location.x += .010 * sen(t * 50); bpy.context.view_layer.update(); h.cara('dolor' if t < T1 + .3 else 'decidido'); c = h.en('cabeza', k=.8); ma = .5 * (h.mano('L') + h.mano('R')); w(t, (c.x, c.y - .02, ma.z + .05))
        for i, o in enumerate(el): a = i * pi / 3 + .3; v = t > T1 and int(t * 9 + i * 5) % 3 == 0; ye(o, 0, v); o.location = c + Vector((.20 * cos(a), -.35, .12 + .20 * sen(a))); o.rotation_euler = (0, -a + .7, 0); o.scale = (1.3,) * 3
        z = sua(t, T1 - .4, T1 + .4); con_cam(cam, (.4, -4.8, 1.5), (.15, -3.2, 1.75), z, (0, .3, 1.45), (0, .3, 1.60), 33, la=-4, lb=2)
    return f


def t_aguanta(cam, d, q):
    w = cascada(); h = Fi('chispa', (0, .30), 0, z=.36); a = Fi('tadeo', (1.55, -1.35), -25, z=.0); T1, T2, T3 = q('t4', 'veinte'), q('t4', 'un'), q('t4', 'hasta'); u_ = bola('pu', (0, 0, 0), .045, M('papa', (252, 208, 96)), .003, .35, 8); BO = con_(CRUZA); CO = con_(CRUZA, D(brazo_R=(-.55, -.55, -.55), antebrazo_R=(.55, -.30, .85), mano_R=(.6, 0, .7)))
    def f(t):
        e = 1 - sua(t, T2 - .2, T2 + .3); h.pasos(t, [EMPUJA, (T1 - .1, con_(FIRME_, rot=ABAJO), .35), (T2 - .1, BO, .4), (T3 + 1.0, CO, .45)]); h.r.location.x += .012 * sen(t * 52) * e; bpy.context.view_layer.update(); h.cara('dolor' if t < T1 else 'cansado' if t < T2 else 'chill' if t < T3 + 1.2 else 'feliz'); h.cola(t, 5, 4); c = h.en('cabeza', k=.9); w(t, (c.x, c.y, c.z + (.35 if t < T1 else .20))); u_.location = h.mano('R', 1.7); ye(u_, 0, t > T3 + 1.0); a.pone(TAD, TAD2, .5 + .5 * sen((t - T3) * 5) if t > T3 else 0, cara='serio' if t < T3 else 'sonrisa'); con_cam(cam, (.6, -5.6, 1.7), (.15, -5.0, 1.65), sua(t, 0, d), (.25, .2, 1.25), (.32, .2, 1.30), 33)
    return f


if __name__ == '__main__': corre(sys.modules[__name__])
