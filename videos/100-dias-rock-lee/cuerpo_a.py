"""La semana de Lee y las semanas 1 y 3: python cuerpo_a.py SALIDA plano... (opciones en base.corre)"""
from base import *
NADA = lambda *a: None


def campo_(piz=None, cal=True, pos=True, cer=6.6, **k):
    m = S._campo(); cer and S.cerca(cer, -6, 6.6, m); pos and [S.poste(f'po{i}', x, 5.2, 1.75, .19, m, (.55, 1.25)) for i, x in enumerate((-1.15, 0, 1.15))]; piz and S.pizarra(piz, m, 8, **k); cal and S.calendario((1.12, 3.2, 0), m, -8); return m


VER = (0, -5, 1), (0, 0, 1), 34


# ---------- la semana de Lee ----------
def s_s_lee(act): campo_(); S.lee((-.10, .8), 0, L.QUIETO, 'firme'); nube(9, (240, 240, 246), .20, 1, .85); return VER
def g_s_lee(c):
    l = c.l; N = sorted(obs('pol1_'), key=lambda o: o.name); a, b, d, e = c.en('s1', 'ninjutsu'), c.en('s1', 'genjutsu'), c.en('s1', 'taijutsu'), c.en('s1', 'así')
    K = [L.QUIETO, (a - .25, SELLO, .22, sua), (b, ENCOGE, .22, rebote), (d - .30, L.GUARDIA, .22, rebote), (d + .02, JAB, .10, entra), (d + .20, CRUZ, .10, entra), (d + .38, JAB, .10, entra), (d + .54, L.GUARDIA, .16, sua), (e - .10, SENALA, .26, rebote)]
    def f(t):
        l.cara('firme' if t < a + .35 else 'sorpresa' if t < b else 'firme' if t < e else 'sonrisa', c.tex); l.llega(t, K); l.pon(-.10, .8, 8); sopla(N, t - a - .22, (-.10, .35, 1.25), .5, .5, 4)
        z = sua(t, 0, 1.2); y = sua(t, d - .3, d); w = sua(t, e - .15, e + .45); c.mira(mz(mz(mz((-.3, -4.3, 1.2), (-.2, -3.7, 1.3), z), (-.75, -3.3, 1.05), y), (.25, -3.7, 1.45), w), mz(mz((-.1, 0, 1.12), (-.12, 0, 1.18), y), (.45, 1.5, 1.38), w), 34, -5 * y * (1 - w))
    return f


UNA_ = con(S.UNA, rot={'cabeza': ((1, 0, 0), -44)}); UNA_B = con(UNA_, D(brazo_R=(-.72, .28, -.62), antebrazo_R=(.22, -1, .30)))
def s_l_lun(act): campo_(None); S.lee((-.45, .1), 0, UNA_, 'sonrisa', piso=False); S.humano(act, (.75, .7), 0, ARR2, 'dolor', piso=False); nube(8, (232, 208, 166), .16, 1, .7); return VER
def g_l_lun(c):
    A = Planta(c.l.r, UNA_, UNA_B, (.42, .55), -38); B = Planta(c.p.r, ARR2, ABA2, (1.15, 1.75), -34, ('d1a.L', 'd1a.R'), 'pie.L'); N = sorted(obs('pol1_'), key=lambda o: o.name); A(0); m = c.l.en('d1a.R')
    def f(t):
        c.l.cara('sonrisa', c.tex); c.p.cara('dolor', c.tex); u = t * 2.9; A(.5 - .5 * cos(2 * pi * u)); B(.55 + .4 * sen(t * 2.2 - 1), .010 * sen(t * 80)); c.p.cola(t); sopla(N, (u % 1) * .34, (m.x, m.y, .02), .5, .34, 1 + int(u)); z = sale(t, 0, c.d, 2); c.mira(mz((-.35, -4.6, 1.15), (-.25, -4.1, 1.0), z), (.02, 0, .66), 34, 4 - 5 * z)
    return f


def s_l_mar(act): S._muralla(); S.lee((0, 0), 0, S.TROTE, 'sonrisa'); S.humano(act, (.9, 3), 0, S.TROTE, 'cansado'); nube(9, (240, 222, 186), .20, 1, .8); return VER
def g_l_mar(c):
    N = sorted(obs('pol1_'), key=lambda o: o.name)
    def f(t):
        c.l.cara('sonrisa', c.tex); c.p.cara('cansado', c.tex); x = -2.2 + 3.9 * t; y = 1.6 - 1.3 * t; c.l.ciclo(t * 2.6, CORRE); c.l.pon(x, y, 66, sube=.05 * abs(sen(t * 2.6 * 2 * pi))); c.p.ciclo(t * 1.3, CORRE); c.p.pon(.55 - .15 * t, 3.4 - .5 * t, -14); c.p.cola(t); sopla(N, (t * 3) % 1 * .33, (x - .35, y + .1, .04), .5, .33, 1 + int(t * 3)); z = t / c.d; c.mira(mz((-.2, -4.7, 1.0), (.15, -4.4, 1.0), z), mz((-.25, 0, 1.2), (.25, 0, 1.2), z), 34, -4)
    return f


def astillas(n=18): m = M('astilla_v', (246, 214, 160), sombra=False); return [caja(f'ast{i:02d}', (0, 0, 0), (.09, .022, .016), m, .003, None, .003) for i in range(n)]
def vuelan(A, t, c, dx=0., sem=1, v=1.):
    g = np.random.default_rng(sem)
    for o in A: a, b, d, w = g.uniform(-1.4, 1.4), g.uniform(-2, -.3), g.uniform(.4, 2.8), g.uniform(-9, 9); z = c[2] + v * d * t - 4.6 * t * t; o.hide_render = not (0 <= t < .7) or z < 0; o.location = (c[0] + v * (a + dx) * t, c[1] + v * b * t, max(z, .02)); o.rotation_euler = (w * t, w * t * .7, w * t)
def tronco_mueve(c, g):
    """Sacude el tronco: g grados."""
    if not hasattr(c, 'tr'): c.tr = vacio('tr_mueve', [o for o in obs('tronco_e', 'br') if o.parent is None and not o.name.startswith('brz')], (0, .55, 0))
    c.tr.rotation_euler = (0, rad(g), 0)


def s_l_mie(act): S._bosque(); esconde(obs('br1')); S.lee((-.70, .55), 90, L.GUARDIA, 'firme'); astillas(); return VER
def g_l_mie(c):
    A = sorted(obs('ast'), key=lambda o: o.name); H = [.12, .36, .60, .84]; K = [L.GUARDIA] + [(q - .08, (JAB, CRUZ)[i % 2], .08, entra) for i, q in enumerate(H)]
    def f(t):
        c.l.cara('esfuerzo', c.tex); c.l.llega(t, K); c.l.pon(-.80 + .03 * sen(t * 26), .52, 90); h = max([q for q in H if q <= t], default=-9); s = t - h; tronco_mueve(c, 3.2 * math.exp(-s * 9) * cos(s * 40)); vuelan(A, s, (-.24, .40, 1.30), -.8, max(0, int(h * 10)) + 9); z = t / c.d; c.mira(mz((-1.25, -3.4, 1.30), (-.95, -3.0, 1.30), z), (-.44, .3, 1.24), 34, 5 - 4 * z)
    return f


PATE = L.PATADA; CARGA_P = con(L.GUARDIA, D(muslo_L=(.55, -.75, -.25), pierna_L=(.1, .35, -1), pie_L=(.2, -.8, -.6)), {'torso': ((0, 0, 1), 20)}, curl=(1, 1))
def s_l_jue(act): campo_(None, False); S.lee((-.35, .9), 0, L.PATADA, 'esfuerzo'); hojas(30); return VER
def g_l_jue(c):
    H = sorted(obs('hr'), key=lambda o: o.name); K = [L.GUARDIA, (.10, CARGA_P, .16, sua), (.30, PATE, .12, rebote)]
    def f(t):
        c.l.cara('esfuerzo', c.tex); c.l.llega(t, K); g = -360 * (1 - sale(t, .05, .36, 2)); c.l.pon(-.35, .9, g); remolino(H, t + 2, (-.35, .9, .1), 1.0, 1.9, 2.); z = sale(t, .1, .6); c.mira(mz((-.3, -4.4, .8), (.05, -3.9, .75), z), (.05, .3, 1.15), 34, -8 + 5 * z)
    return f


CAE_M = con(S.MANOS, D(muslo_L=(.6, -.5, -1), muslo_R=(-.6, .5, -1), pierna_L=(.5, .3, -1), pierna_R=(-.4, .8, -1)), {'cabeza': ((1, 0, 0), 20)})
def s_l_vie(act): S._muralla(); S.lee((-.6, .6), 0, S.MANOS, 'feliz', piso=False); S.humano(act, (.75, 1.2), 0, S.MANOS, 'susto', piso=False); nube(9, (240, 222, 186), .20, 1, .8); return VER
def g_l_vie(c):
    N = sorted(obs('pol1_'), key=lambda o: o.name); CA = 1.05
    def f(t):
        c.l.cara('feliz', c.tex); c.p.cara('decidido' if t < .45 else 'susto' if t < CA + .1 else 'cansado', c.tex); c.l.ciclo(t * 1.5, [S.MANOS, MANOS2]); c.l.manos_piso(-1.02 + .40 * t, .9 - .3 * t, -30); k = entra(t, .45, CA, 2.4); c.p.ciclo(t * 2.6, [S.MANOS, CAE_M]); c.p.manos_piso(.48 + .55 * k, 1.3, -10, lado=5 * sen(t * 11) * (1 - k) + 84 * k)
        if k > .5: S_ = c.p.r; S_.location.z = max(S_.location.z, 0) * (1 - k) + .22 * k
        c.p.cola(t); sopla(N, t - CA, (1.0, .9, .05), 1., .5, 3); z = t / c.d; c.mira(mz((-.1, -5.0, .9), (.0, -4.6, .9), z), (.0, 0, 1.0), 34, 3 - 3 * z)
    return f


LLORA = con(L.QUIETO, D(brazo_L=(.45, -.62, -.62), antebrazo_L=(-.12, -.75, .75), mano_L=(-.1, -.4, 1), brazo_R=(-.30, .05, -1), antebrazo_R=(-.10, -.25, -1)), {'cabeza': ((1, 0, 0), -14)}, curl=(1, .9)); DOS = con(LLORA, D(brazo_L=(.40, -.65, .15), antebrazo_L=(-.05, -.45, 1), mano_L=(0, -.1, 1)), curl=(1, 1), pul='L')
GRITA = con(L.QUIETO, D(brazo_L=(.55, -.30, .55), antebrazo_L=(-.75, -.20, .75), mano_L=(-.7, -.1, .7), brazo_R=(-.55, -.30, .55), antebrazo_R=(.75, -.20, .75), mano_R=(.7, -.1, .7)), {'cabeza': ((1, 0, 0), -10)}, curl=(.2, .2))
def s_l_dom(act): campo_(); S.lee((-.40, .4), 8, L.QUIETO, 'firme'); S.humano(act, (.42, .45), -8, hoja.IDLE, 'chill'); S.gotas(14); return VER
def g_l_dom(c):
    G_ = sorted(obs('gota'), key=lambda o: o.name); a, b = c.en('s3', 'si'), c.en('s3', 'el', n=1); g = np.random.default_rng(3); I = [(g.uniform(), (-1)**i, g.uniform(.5, 1.2)) for i in range(len(G_))]; KL = [L.QUIETO, (a - .05, LLORA, .25, sua), (b - .05, DOS, .20, rebote)]; KP = [hoja.IDLE, (b + .05, GRITA, .20, rebote)]
    def f(t):
        c.l.cara('sonrisa' if t < a else 'llanto', c.tex); c.p.cara('chill' if t < a + .1 else 'susto' if t > b else 'decidido', c.tex); c.l.llega(t, KL); tr = .006 * sen(t * 70) * (t > a); c.l.pon(-.40 + tr, .4, 8); c.p.llega(t, KP); c.p.pon(.42 + .008 * sen(t * 85) * (t > b), .45, -8 + 16 * 0); c.p.cola(t)
        for i, (o, (f0, s, v)) in enumerate(zip(G_, I)): F_ = c.l if i < 8 else c.p; on = t > a + .1 if i < 8 else t > b + .1; h = F_.en('cabeza', k=.45); u = (f0 + t * 1.7) % 1; o.hide_render = not on; o.scale = (.8,) * 3; o.location = h + Vector((s * (.09 + .30 * u * v), -.20, .06 + .55 * u * v - 1.1 * u * u))
        z = sua(t, a - .1, a + .3); y = rebote(t, b - .05, b + .20, 1.); c.mira(mz(mz((0, -4.1, 1.3), (-.12, -2.7, 1.45), z), (.05, -3.2, 1.35), y), mz(mz((0, 0, 1.18), (-.10, 0, 1.42), z), (.02, 0, 1.40), y), 34, -4 * z + 6 * y)
    return f


# ---------- semana 1: lagartijas ----------
def s_a_seis(act): campo_((-.62, 2.4, 0), False, solo=True, pie='RÉCORD'); S.lee((-.55, 1.3), 10, CRUZA, 'firme'); S.humano(act, (.6, .5), 0, ARR2, 'dolor', piso=False); S.gotas(); nube(10, (232, 208, 166), .22, 1, .7); return VER
def g_a_seis(c):
    B = Planta(c.p.r, ARR2, ABA2, (.72, 1.0), -14, ('d1a.L', 'd1a.R'), 'pie.L'); h1, m1 = tirado(c.p.r, con(S.TIRADO, rot={'cabeza': ((1, 0, 0), -52)}), -14, (.72, 1.0)); q = c.en('a1', 'seis') + .10; N = sorted(obs('pol1_'), key=lambda o: o.name); G_ = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]
    def f(t):
        c.l.cara('firme' if t < q else 'sorpresa', c.tex); c.l.llega(t, [CRUZA]); c.l.pon(.86, 2.3, -14)
        if t < q: B(.5 - .5 * cos(2 * pi * (.62 * t + .05)) if t < q - .5 else .3 + .6 * entra(t, q - .5, q, 2), .012 * sen(t * 78)); c.p.cara('decidido' if t < 1.2 else 'dolor', c.tex); f.u = (guarda(c.p.r), c.p.r.matrix_world.copy()); s = -1
        else: s = t - q; k = entra(s, -.01, .14, 2); mezcla(c.p.r, f.u[0], h1, k); c.p.r.matrix_world = funde(f.u[1], m1, k); c.p.cara('cansado', c.tex)
        c.p.cola(t); bpy.context.view_layer.update(); sopla(N, s - .1, (.45, .1, .04), 1., .5, 4); h = c.p.en('cabeza', k=.5)
        for o, (f0, x, z) in zip(G_, I): u = (f0 + 1.9 * t) % 1; o.hide_render = t < 1.2 or s >= 0; o.scale = (.6,) * 3; o.location = h + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
        z = sua(t, 0, q); y = sale(t, q, q + .3); c.mira(mz(mz((.10, -5.2, 1.35), (.05, -4.3, 1.15), z), (.05, -4.0, .95), y), mz((-.02, 0, .98), (-.02, 0, .86), z), 34, 3 - 5 * z)
    return f


MIRON = con(hoja.IDLE, D(brazo_L=(.45, -.40, -.75), antebrazo_L=(-.35, -.55, .85), mano_L=(-.3, -.2, 1), brazo_R=(-.45, -.40, -.75), antebrazo_R=(.35, -.55, .85), mano_R=(.3, -.2, 1)), {'cabeza': ((1, 0, 0), 14)}, curl=(.3, .3))
def s_a_uno(act): campo_(None, False); S.lee((-.1, .4), 0, UNA_, 'esfuerzo', piso=False); S.humano(act, (.72, 2.1), -14, MIRON, 'susto'); nube(10, (232, 208, 166), .20, 1, .8); return VER
def g_a_uno(c):
    A = Planta(c.l.r, UNA_, UNA_B, (.62, 1.05), -32); A(0); m = c.l.en('d1a.R'); N = sorted(obs('pol1_'), key=lambda o: o.name)
    def f(t):
        u = 1.6 * t + .75 * t * t; c.l.cara('esfuerzo', c.tex); A(.5 - .5 * cos(2 * pi * u)); c.p.cara('susto', c.tex); c.p.llega(t, [MIRON]); c.p.pon(.62, 2.7, -8, sube=.03 * abs(sen(u * pi))); c.p.cola(t); sopla(N, (u % 1) * .30, (m.x, m.y, .03), .7, .30, 1 + int(u)); z = sale(t, 0, c.d, 1.5); c.mira(mz((-.35, -3.9, .70), (-.15, -3.2, .48), z), mz((.05, 0, .86), (.05, 0, .74), z), 34, -7 + 10 * z)
    return f


def s_a_tres(act): campo_((-1.02, 2.5, 0), False, solo=True, pie='DIARIAS', a='50'); S.humano(act, (.2, .5), 0, ARR2, 'decidido', piso=False); S.gotas(); nube(10, (232, 208, 166), .22, 1, .7); return VER
def g_a_tres(c):
    B = Planta(c.p.r, ARR2, ABA2, (.28, 1.0), -12, ('d1a.L', 'd1a.R'), 'pie.L'); h1, m1 = tirado(c.p.r, con(S.TIRADO, rot={'cabeza': ((1, 0, 0), -52)}), -12, (.28, 1.0)); D_ = [0, c.en('a3', 'cincuenta') - .05, c.en('a3', 'tres') - .05]; q = c.en('a3', 'para') + .05; N = sorted(obs('pol1_'), key=lambda o: o.name); G_ = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]
    V = [((-.55, -3.9, 1.0), (-.10, .1, .74)), ((1.1, -3.4, .9), (.1, .1, .66)), ((-.2, -3.2, .55), (.1, .1, .62))]
    def f(t):
        i = sum(t >= x for x in D_) - 1; w = (1.35, 1.0, .55)[i]; tr = (0, .006, .020)[i]; e = 1 + (0, .05, .11)[i]
        if t < q: B(.5 - .5 * cos(2 * pi * w * (t - D_[i])), tr * sen(t * 80)); c.p.cara(('decidido', 'dolor', 'dolor')[i], c.tex); f.u = (guarda(c.p.r), c.p.r.matrix_world.copy()); s = -1
        else: s = t - q; k = entra(s, -.01, .16, 2); mezcla(c.p.r, f.u[0], h1, k); c.p.r.matrix_world = funde(f.u[1], m1, k); c.p.cara('susto' if s < .2 else 'cansado', c.tex)
        c.p.cola(t); pec = c.p.r.pose.bones['pecho']; pec.scale = (e, e, e); bpy.context.view_layer.update(); sopla(N, s - .12, (.1, .1, .04), 1., .5, 4); h = c.p.en('cabeza', k=.5)
        for o, (f0, x, z) in zip(G_, I): u = (f0 + 1.9 * t) % 1; o.hide_render = i == 0 or s >= 0; o.scale = (.6,) * 3; o.location = h + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
        a, b = V[i]; z = (t - D_[i]) * .25; y = sua(t, q, q + .3); c.mira(mz(Vector(a) + Vector((0, z, 0)), (-.15, -3.6, 1.1), y), mz(b, (.1, 0, .5), y), 34, (3, -5, 5)[i] * (1 - y))
    return f


BUENA = con(ARR2, rot={'cabeza': ((1, 0, 0), -50)}); BUENA_B = con(BUENA, D(brazo_L=(.62, .25, -.60), brazo_R=(-.62, .25, -.60), antebrazo_L=(-.05, -1, .20), antebrazo_R=(.05, -1, .20)))
PUL_ = {**L.PULGAR}
def s_a_diez(act): campo_((-.62, 2.4, 0), False); S.lee((-.55, 1.2), 10, PUL_, 'sonrisa'); S.humano(act, (.6, .5), 0, BUENA, 'decidido', piso=False); nube(10, (255, 240, 200), .22, 1, .8); return VER
def g_a_diez(c):
    B = Planta(c.p.r, BUENA, BUENA_B, (.68, 1.0), -14, ('d1a.L', 'd1a.R'), 'pie.L'); q = c.en('a4', 'diez'); a = c.en('a4', 'cierre'); N = sorted(obs('pol1_'), key=lambda o: o.name); s_, t_ = c.O['piz_s'], c.O['piz_t']; m2 = None; KL = [CRUZA, (a - .1, PUL_, .25, rebote)]
    def f(t):
        c.l.cara('firme' if t < a else 'sonrisa' if t < q else 'feliz', c.tex); c.l.llega(t, KL); c.l.pon(.86, 2.3, -14); esconde([s_], t >= q); esconde([t_], t < q)
        if t < q - .05: B((.5 - .5 * cos(2 * pi * .72 * t)), 0); c.p.cara('decidido', c.tex); f.u = (guarda(c.p.r), c.p.r.matrix_world.copy())
        else: s = t - q + .05; k = sua(s, 0, .22); c.p.llega(s, [ARRIBA]); c.p.pon(.36, .5, -4, sube=.22 * abs(sen(s * 7)) * (s < 1.35)); v = guarda(c.p.r); w = c.p.r.matrix_world.copy(); mezcla(c.p.r, f.u[0], v, k); c.p.r.matrix_world = funde(f.u[1], w, k); c.p.cara('feliz', c.tex)
        c.p.cola(t); bpy.context.view_layer.update(); sopla(N, t - q, (-.6, 2.2, 1.45), 1., .5, 4); z = sua(t, 0, q); y = rebote(t, q - .05, q + .25, .8); c.mira(mz(mz((.10, -5.2, 1.35), (.02, -4.7, 1.25), z), (-.05, -5.2, 1.35), y), mz((-.02, 0, .98), (-.02, 0, 1.18), y), 34, 3 - 3 * z)
    return f


# ---------- semana 3: vueltas ----------
def s_b_dos(act): S._muralla(); S.humano(act, (0, 3), 0, S.TROTE, 'decidido'); S.gotas(); nube(9, (240, 222, 186), .20, 1, .8); return VER
def g_b_dos(c):
    q = c.en('b1', 'dos') - .10; N = sorted(obs('pol1_'), key=lambda o: o.name); G_ = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]
    def f(t):
        k = min(t, q); y0 = 5.6 - 5.0 * (k / q)**.9; x0 = -.7 + .75 * k / q; v = 1.75 - .7 * k / q; u = 1.75 * k - .35 * k * k / q
        c.p.cara('decidido' if t < 1.0 else 'dolor' if t < q else 'cansado', c.tex); c.p.ciclo(u, CORRE)
        if t >= q: h = guarda(c.p.r); mezcla(c.p.r, h, c.p.cap(RODILLAS), sua(t, q, q + .30)); gira(c.p.r, 'pecho', (1, 0, 0), 4 * sen(t * 13))
        c.p.pon(x0, y0, 6, sube=.05 * abs(sen(u * 2 * pi)) * (t < q)); c.p.cola(t); bpy.context.view_layer.update(); sopla(N, (u * 2 % 1) * .3 if t < q else t - q, (x0, y0 + .2, .04), .5, .4, 1 + int(u * 2)); h = c.p.en('cabeza', k=.5)
        for o, (f0, x, z) in zip(G_, I): w = (f0 + 1.9 * t) % 1; o.hide_render = t < 1.0; o.scale = (.6,) * 3; o.location = h + Vector((x * (.15 + .4 * w), -.25, .2 + z * w * .5 - 1.1 * w * w))
        z = sua(t, 0, q); c.mira(mz((.15, -3.8, 1.1), (.05, -3.6, .95), z), mz((.0, 2, 1.65), (.03, .6, 1.10), z), 34, -3 + 3 * z)
    return f


def s_b_manos(act): S._muralla(); S.lee((-1.5, .4), 0, S.MANOS, 'feliz', piso=False); S.humano(act, (.45, 1.7), -8, RODILLAS, 'cansado'); nube(9, (240, 222, 186), .16, 1, .8); return VER
def g_b_manos(c):
    a = c.en('b2', 'sonríe') - .15; N = sorted(obs('pol1_'), key=lambda o: o.name); GIRA = con(RODILLAS, rot={'torso': ((1, 0, 0), 34), 'pecho': ((1, 0, 0), 14), 'cabeza': [((0, 0, 1), -30), ((1, 0, 0), -34)]})
    def f(t):
        k = t if t < a else a + .25 * (t - a); x = -1.05 + .32 * k; u = k * 1.9; c.l.cara('sonrisa' if t < a else 'feliz', c.tex); c.l.ciclo(u, [S.MANOS, MANOS2]); c.l.manos_piso(x, .35, -18 - 0 * k); c.p.cara('cansado' if t < 1.2 else 'susto', c.tex); c.p.llega(t, [RODILLAS, (1.0, GIRA, .3, sua)]); gira(c.p.r, 'pecho', (1, 0, 0), 4 * sen(t * 12)); c.p.pon(.55, 1.7, -8); c.p.cola(t); sopla(N, (u * 2 % 1) * .3, (x, .3, .03), .4, .3, 1 + int(u * 2))
        z = sua(t, a - .1, a + .3); c.mira(mz((.0, -4.3, .95), (-.30, -2.7, .55), z), mz((.0, 0, 1.0), (-.12, 0, .78), z), 34, 6 * z)
    return f


SALTITO = COGE
def s_b_espi(act): S._muralla(); q = nuevos(lambda: S.tortuga((0, 0, 0), 0, .95)); vacio('tortu', q); S.humano(act, (0, 1), 0, S.TROTE, 'decidido'); halo('dol1', (0, 0, 0), .22, (255, 40, 30), .9); halo('dol2', (0, 0, 0), .22, (255, 40, 30), .9); nube(9, (240, 222, 186), .20, 1, .8); return VER
def g_b_espi(c):
    a = c.en('b3', 'te', n=1); q = c.en('b3', 'espinillas') - .15; TO = c.O['tortu']; N = sorted(obs('pol1_'), key=lambda o: o.name); H = [c.O['dol1'], c.O['dol2']]
    def f(t):
        k = min(t, q); u = 1.9 * k; x = -.55 + .22 * k; y = 1.7 - .55 * k; c.p.cara('decidido' if t < a else 'dolor' if t < q else 'dolor', c.tex); c.p.ciclo(u, CORRE); s = t - q; h_ = 0
        if s >= 0: v = guarda(c.p.r); mezcla(c.p.r, v, c.p.cap(SALTITO), sua(s, 0, .16)); h_ = .10 * abs(sen(s * 9.5))
        c.p.pon(x, y, 24 + 8 * sen(s * 5) * (s > 0), sube=.05 * abs(sen(u * 2 * pi)) * (s < 0) + h_); c.p.cola(t); bpy.context.view_layer.update()
        for o, l in zip(H, 'RL'): o.location = c.p.en('pierna.' + l, k=.45) + Vector((0, -.14, 0)); e = (.6 + .4 * sen(t * 16)) * sua(t, a, a + .3) * (1 if s < 0 or l == 'R' else 0); o.scale = (max(e, .001),) * 3
        TO.location = mz((-1.9, -.35, 0), (1.35, -1.0, 0), c01((t - q + .5) / (c.d - q + .5))); TO.rotation_euler = (rad(2.5 * sen(t * 17)), rad(3 * sen(t * 17 + 1)), rad(74)); TO.location.z = .02 * abs(sen(t * 17))
        sopla(N, (u * 2 % 1) * .3, (x, y + .2, .04), .5, .3, 1 + int(u * 2)) if s < 0 else sopla(N, 9, (0, 0, 0)); z = sua(t, a - .25, a + .15); w = sua(t, q, q + .3); p = Vector((x, y, 0)); c.mira(mz(mz(p + Vector((.4, -4.4, 1.0)), p + Vector((.25, -2.1, .50)), z), (.05, -4.4, 1.05), w), mz(mz(p + Vector((0, 0, 1.0)), p + Vector((0, 0, .42)), z), (.0, 0, .98), w), 34, 5 * z * (1 - w))
    return f


def s_b_corre(act): S._muralla(); q = nuevos(lambda: S.tortuga((0, 0, 0), 0, .95)); vacio('tortu', q); S.lee((-.6, 6), 0, S.MANOS, 'feliz', piso=False); S.humano(act, (.3, 6), 0, S.TROTE, 'feliz'); nube(9, (240, 222, 186), .20, 1, .8); return VER
def g_b_corre(c):
    TO = c.O['tortu']; N = sorted(obs('pol1_'), key=lambda o: o.name); a, b = c.en('b4', 'caminar'), c.en('b4', 'correr', n=1); q = c.en('b4', 'diez')
    v = lambda t: 1.35 - .75 * (sua(t, a - .1, a + .1) - sua(t, b - .1, b + .1)); di = np.concatenate([[0], np.cumsum([v(i / 60) / 60 for i in range(600)])])
    def f(t):
        s = di[int(t * 60)]; an = sua(t, a - .1, a + .1) - sua(t, b - .1, b + .1); y = 6.2 - s; c.p.cara('decidido' if t < q else 'feliz', c.tex); c.p.ciclo(s * 1.35, CORRE)
        if an > 0: h = guarda(c.p.r); c.p.ciclo(s * 1.35, ANDA); w = guarda(c.p.r); mezcla(c.p.r, h, w, an)
        c.p.pon(.42, y, 0, sube=.05 * abs(sen(s * 1.35 * 2 * pi)) * (1 - an)); c.p.cola(t); c.l.cara('feliz' if t > q else 'sonrisa', c.tex); c.l.ciclo(s * 1.35, [S.MANOS, MANOS2]); c.l.manos_piso(-.50, y + .1, -14)
        atras = .55 + 1.25 * sua(t, b, c.d); TO.location = (-.02, y + atras, .02 * abs(sen(t * 19))); TO.rotation_euler = (rad(2.5 * sen(t * 19)), rad(3 * sen(t * 19 + 1)), 0); sopla(N, (s * 2.7 % 1) * .3, (.42, y + .25, .04), .5, .3, 1 + int(s * 2.7)); z = sua(t, 0, c.d); c.mira((-.05 + .25 * z, y - 4.5 + .35 * z, 1.15), (-.03, y, 1.06), 34, 3 - 5 * z)
    return f


if __name__ == '__main__': corre(sys.modules[__name__])
