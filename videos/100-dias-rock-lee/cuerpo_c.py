"""Semanas 9 y 12 y el dia 100: python cuerpo_c.py SALIDA plano... (opciones en base.corre)"""
from base import *
from cuerpo_a import campo_, VER, BUENA, BUENA_B, PUL_, LLORA
ord_ = lambda *p: sorted(obs(*p), key=lambda o: o.name)


def marca(n, z, r=.238, c=(222, 48, 44)): m = M('m_' + n, c, sombra=False); return cil(n, (.70, 1.0, z - .045), (.70, 1.0, z + .045), r, m, n=26)
def patea(muslo, pierna, tor, pie=(.6, -.4, .8)): return con(L.PATADA, D(muslo_L=muslo, pierna_L=pierna, pie_L=pie, brazo_L=(.70, .30, -.35), brazo_R=(-.80, .10, -.35), antebrazo_R=(-.45, -.70, .30)), {'torso': ((0, 1, 0), tor), 'pecho': ((0, 1, 0), tor * .5), 'cabeza': ((0, 1, 0), -tor)}, root_rot=((0, 1, 0), 0), root=(0, 0, 0))
RODILLA = patea((.72, -.25, -.70), (1, -.15, -.42), -5); CINTURA = patea((1, -.25, -.02), (1, -.15, .10), -13); CARGA_H = con(L.GUARDIA, D(muslo_L=(.45, -.70, -.45), pierna_L=(.05, .45, -1), pie_L=(.2, -.8, -.5)), {'torso': ((0, 0, 1), 16)}, curl=(1, 1))


# ---------- semana 9: Remolino de la Hoja ----------
def s_e_rod(act): m = campo_(None, False, False); S.poste('mio', .70, 1.0, 1.75, .19, m, (.35, 1.40)); marca('ma_a', .50); S.lee((-.55, 2.6), 0, L.PATADA, 'esfuerzo'); S.humano(act, (-.42, .9), 0, L.GUARDIA, 'decidido'); hojas(30); S.gotas(); return VER
def g_e_rod(c):
    H = ord_('hr'); a = c.en('e1', 'el'); q = c.en('e1', 'rodilla') + .06; G_ = ord_('gota'); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]; K = [L.GUARDIA, (a + .25, CARGA_H, .35, sua), (q - .10, RODILLA, .10, entra)]; m = obs('ma_a')
    def f(t):
        c.l.cara('esfuerzo' if t < a else 'firme', c.tex); c.l.llega(t, [L.PATADA, (a - .45, CRUZA, .35, sua)]); c.l.pon(-.62, 2.3, -900 * t * (t < a - .45) + 8); remolino(H, t + 2, (-.62, 2.3, .1), 1.0, 2.0, 2.); esconde(H, t > a - .2)
        w = .014 * sen(t * 60) * (a + .5 < t < q - .1); c.p.cara('decidido' if t < a + .7 else 'dolor' if t < q + .5 else 'susto', c.tex); c.p.llega(t, K); c.p.pon(-.40 + w, .95, 0); c.p.cola(t); esconde(m, t < q); esconde([o for o in c.p.r.children if o.type == 'MESH'], t < a - .10); hd = c.p.en('cabeza', k=.5)
        for o, (f0, x, z) in zip(G_, I): u = (f0 + 1.9 * t) % 1; o.hide_render = not a + .7 < t < q; o.scale = (.7,) * 3; o.location = hd + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
        z = float(t >= a - .10); y = sale(t, q - .02, q + .22); c.mira(mz(mz((-.55, -2.6 + .3 * t, 1.0), (.10, -4.4, 1.05), z), (.10, -3.7, .85), y), mz(mz((-.58, 2, 1.05), (.10, .5, 1.05), z), (.10, .8, .96), y), 34, -6 * (1 - z) + 4 * y)
    return f


CUBRE = con(L.GUARDIA, D(brazo_L=(.45, -.75, .35), antebrazo_L=(-.35, -.35, 1), mano_L=(-.3, 0, 1), brazo_R=(-.45, -.75, .35), antebrazo_R=(.35, -.35, 1), mano_R=(.3, 0, 1)), {'cabeza': ((1, 0, 0), 14)}, curl=(1, 1))
BARRE = con(L.PATADA, D(muslo_L=(1, -.20, -.42), pierna_L=(1, -.12, -.30), pie_L=(.7, -.6, .4), muslo_R=(-.35, -1, .02), pierna_R=(.12, .75, -.75), brazo_L=(.30, .55, -.6), antebrazo_L=(.1, .1, -1), brazo_R=(-.70, -.35, -.55), antebrazo_R=(-.20, -.30, -1)), {'torso': ((1, 0, 0), 26), 'pecho': ((0, 1, 0), -8), 'cabeza': ((1, 0, 0), -20)}, root_rot=((0, 1, 0), 0), root=(0, 0, 0))
def s_e_remo(act): campo_(None, False); S.lee((-.55, .7), 0, L.PATADA, 'esfuerzo'); S.humano(act, (.62, .7), -90, L.GUARDIA, 'decidido'); hojas(34); nube(12, (232, 208, 166), .22, 1, .85); return VER
def g_e_remo(c):
    H = ord_('hr'); N = ord_('pol1_'); A = c.en('e2', 'patada') + .30; B = c.en('e2', 'ves') + .10; CO = B + .16; FI = c.en('e2', 'pudo') + .10; KL = [L.GUARDIA, (A - .42, L.PATADA, .16, sua), (A + .55, L.GUARDIA, .25, sua), (B - .34, BARRE, .18, sua)]; KP = [L.GUARDIA, (A - .30, CUBRE, .20, rebote), (B + .02, S.VUELA, .16, sua)]
    def f(t):
        r = t if t < CO else CO + .06 * (t - CO) if t < FI else t - (FI - CO) * .94; F_ = FI - (FI - CO) * .94                   # se congela en el aire mientras habla de Sasuke
        c.l.cara('esfuerzo' if t < A + .6 or t > B - .3 else 'firme', c.tex); c.l.llega(r, KL); g = -540 * (1 - sale(r, A - .42, A, 2)) * (r > A - .42) if r < A + .5 else -540 * (1 - sale(r, B - .34, B, 2)) * (r > B - .34) - 70 * sale(r, B, B + .5, 2); c.l.pon(-.46, .70, g + 10 * (r < A - .42)); remolino(H, r + 2, (-.46, .7, .1), 1.0, 1.9, 2.2); esconde(H, r < A - .4 or A + .75 < r < B - .3)
        c.p.cara('decidido' if t < A - .3 else 'dolor' if t < A + .3 else 'chill' if t < B else 'susto', c.tex); c.p.llega(r, KP); s = r - B
        if s < 0: c.p.pon(.62 + .05 * math.exp(-max(0, r - A) * 6) * (r > A), .70, -90)
        else: al = 88 * c01(s / .42)**.8; x = c01(s / .42); c.p.r.rotation_euler = (Matrix.Rotation(rad(al), 3, 'Y') @ Matrix.Rotation(rad(-90 + 26 * x), 3, 'Z')).to_euler(); c.p.r.location = (.62 - .50 * x, .70, .62 * sen(pi * min(1, x * .94 + .06)) + .16 * x)
        c.p.cola(r); bpy.context.view_layer.update(); sopla(N, s, (.45, .5, .04), 1.2, .45, 2) if s < .43 else sopla(N, s - .42, (.9, .6, .05), 1.4, .55, 4)
        z = sua(t, 0, A); y = sale(t, A - .03, A + .2); w = sua(t, B - .4, B); v = c01((t - CO) / (FI - CO)); u = sua(t, FI, FI + .4); c.mira(mz(mz(mz(mz((-.1, -5.4, 1.1), (-.05, -4.9, 1.1), z), (-.15, -4.0, 1.30), y), (.45, -5.4, .70), w), (.45, -5.4, .95), u) if t < CO or u else (.45 - .8 * v, -5.4 + .35 * v, .70 + .15 * v), mz(mz(mz((.05, .5, 1.05), (.12, .5, 1.25), y), (.45, .5, .98), w), (.45, .5, .72), u), 34, (5 * y - 5 * w) * (1 - u) - 6 * v * (1 - u))
    return f


ALTA = patea((1, -.45, .62), (1, -.35, .72), -22); COJO_A = con(DUELE_ := con(hoja.IDLE, D(brazo_L=(.30, .55, -.75), antebrazo_L=(.02, .10, -1), mano_L=(-.1, .1, -1), brazo_R=(-.65, -.35, -.65), antebrazo_R=(-.35, -.75, .35), muslo_L=(.50, -.35, -1), pierna_L=(.30, .05, -1), pie_L=(.5, -1, -.1), muslo_R=(-.35, -.45, -.85), pierna_R=(-.10, .45, -1)), {'torso': ((1, 0, 0), 22), 'cabeza': ((1, 0, 0), -18)}, curl=(.4, .4))); COJO_B = con(COJO_A, D(muslo_L=(.18, -.30, -1), pierna_L=(.10, .10, -1), muslo_R=(-.62, -.40, -.80), pierna_R=(-.25, .40, -1)))
def s_e_tric(act): campo_(None, False); S.humano(act, (-.1, .6), 0, L.GUARDIA, 'decidido'); S.gotas(); halo('dol1', (0, 0, 0), .26, (255, 40, 30), .9); nube(9, (232, 208, 166), .20, 1, .8); return VER
def g_e_tric(c):
    q = c.en('e3', 'rasgar') + .05; b = c.en('e3', 'hay') - .1; H_ = c.O['dol1']; G_ = ord_('gota'); N = ord_('pol1_'); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]; K = [L.GUARDIA, (.35, CARGA_H, .25, sua), (q - .16, ALTA, .14, rebote), (b, COJO_A, .3, sua)]
    def f(t):
        c.p.cara('decidido' if t < q else 'susto' if t < q + .75 else 'dolor', c.tex); s = t - q; e = t - b - .3
        if e < 0: c.p.llega(t, K); c.p.pon(-.25 + .010 * sen(t * 90) * (s > .1), .6, 0)
        else: u = e * .9; c.p.ciclo(u, [COJO_A, COJO_B]); c.p.pon(-.25 + .22 * e, .6, 12, sube=.02 * abs(sen(u * 2 * pi)))
        c.p.cola(t); m = c.p.en('muslo.L', k=.86); v = Vector((0, -.22, -.03)); H_.location = m + v; H_.scale = (max(.001, (.60 + .45 * sen(t * 16)) * (s > 0) * (1 if s < .2 or 1 else 0)),) * 3; hd = c.p.en('cabeza', k=.5); sopla(N, s, (-.2, .4, .04), .9, .5, 4)
        for o, (f0, x, z) in zip(G_, I): u = (f0 + 1.9 * t) % 1; o.hide_render = s < 0; o.scale = (.7,) * 3; o.location = hd + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
        z = sua(t, 0, q); y = sale(t, q, q + .18); w = sua(t, b - .1, b + .4); p = .22 * max(0, e); c.mira(mz(mz(mz((-.4, -4.7, 1.0), (-.1, -4.3, 1.05), z), (.15, -2.7, 1.15), y), (.25 + p * .6, -4.4, 1.05), w), mz(mz(mz((-.1, .5, 1.05), (.05, .5, 1.12), z), (.12, .5, 1.20), y), (-.05 + p * .8, .5, 1.02), w), 34, (4 * z - 11 * y) * (1 - w))
    return f


def s_e_cint(act): m = campo_(None, False, False); S.poste('mio', .70, 1.0, 1.75, .19, m, (.35, 1.40)); marca('ma_a', .50); marca('ma_b', 1.02, c=(66, 178, 92)); S.lee((.14, 2.9), 0, CRUZA, 'firme'); S.humano(act, (-.42, .9), 0, L.GUARDIA, 'decidido'); nube(9, (255, 240, 200), .20, 1, .8); return VER
def g_e_cint(c):
    N = ord_('pol1_'); a = c.en('e4', 'patear') + .1; d = c.en('e4', 'controlas') + .05; q = c.en('e4', 'cintura') + .10; fe = c.en('e4', 'caerse') + .15; MED = patea((.92, -.25, -.30), (1, -.15, -.12), -8); K = [L.GUARDIA, (a, CARGA_H, .3, sua), (d - .3, MED, .25, sua), (d + .30, L.GUARDIA, .3, sua), (q - .55, CARGA_H, .3, sua), (q - .12, CINTURA, .12, entra), (fe + .10, ARRIBA, .28, rebote)]; m2 = obs('ma_b')
    def f(t):
        s = t - q; c.p.cara('decidido' if t < q else 'susto' if t < fe else 'feliz', c.tex); c.p.llega(t, K); eq = 3.5 * sen(s * 12) * (0 < s) * (t < fe); c.p.pon(-.50, .95, 0, sube=.10 * abs(sen((t - fe) * 8)) * (t > fe + .3)); R = c.p.r.rotation_euler.to_matrix(); c.p.r.rotation_euler = (Matrix.Rotation(rad(eq), 3, 'Y') @ R).to_euler(); c.p.cola(t); c.l.cara('firme' if t < fe else 'feliz', c.tex); c.l.llega(t, [CRUZA, (fe - .05, PUL_, .25, rebote)]); c.l.pon(.14, 3.0, -2); esconde(m2, s < 0); sopla(N, s, (.45, .7, 1.02), .8, .45, 4)
        z = sua(t, 0, d); y = sale(t, q - .03, q + .2); w = sua(t, fe - .1, fe + .3); c.mira(mz(mz(mz((.10, -4.4, 1.0), (.12, -4.1, 1.05), z), (.10, -3.2, 1.05), y), (-.05, -4.5, 1.15), w), mz(mz((.08, .5, 1.0), (.06, .6, 1.08), y), (-.02, .5, 1.12), w), 34, -4 * y * (1 - w))
    return f


# ---------- semana 12: las Ocho Puertas ----------
def s_f_cinco(act): S._arena(); S.lee((-.62, .5), 0, S.OCHO, 'furia', tipo='lee_puertas'); return VER
def g_f_cinco(c):
    q = c.en('f2', 'cinco'); F_ = [(o, o.location.copy()) for o in ord_('fl') if o.type == 'MESH' and not o.name.startswith('flor')]; ch = c.O['chakra']; A = [c.O['au1'], c.O['au2']]; g = np.random.default_rng(3); I = g.uniform(.6, 1.4, len(F_)); G2 = con(S.OCHO, D(brazo_L=(.55, -.35, -.75), antebrazo_L=(-.45, -.75, .25), brazo_R=(-.55, -.35, -.75), antebrazo_R=(.45, -.75, .25)), curl=(1, 1)); K = [G2, (q - .05, S.OCHO, .12, rebote)]; V0 = np.array([v.co for v in ch.data.vertices])
    def f(t):
        c.l.cara('furia', c.tex); c.l.llega(t, K); k = .35 + .65 * rebote(t, q - .05, q + .15, 1.4); c.l.pon(-.62 + .008 * sen(t * 95), .5, 0); r = np.random.default_rng(int(t * 15)).uniform(.75, 1.2, len(V0) // 5)
        W_ = V0.copy(); W_[:, 2] = .05 + (V0[:, 2] - .05) * np.repeat(r, 5) * k; W_[:, 0] = -.62 + (V0[:, 0] + .62) * (.6 + .4 * k); ch.data.vertices.foreach_set('co', W_.astype(np.float32).ravel()); ch.data.update(); [setattr(a, 'scale', (k * (1 + .06 * sen(t * 40 + i)),) * 3) for i, a in enumerate(A)]
        for (o, l), v in zip(F_, I): u = c01((t - q + .05) * 1.5) if v > .8 else 1; o.location = (l.x + .03 * sen(t * 30 * v), l.y, .08 + (l.z + .35 * v * t) * (.12 + .88 * u)); o.rotation_euler = (t * v, t * 2 * v, 0); o.hide_render = abs((o.matrix_world @ Vector(o.bound_box[0])).x + .62) < .42 and l.y < 1.2
        z = sale(t, 0, q); y = sale(t, q - .03, q + .22); s = .035 * math.exp(-max(0, t - q) * 5) * (t > q); c.mira(mz(mz((-.55, -2.3, 1.05), (-.58, -2.0, 1.15), z), (-.62, -4.3 + .25 * t, .55), y), mz((-.62, .4, 1.36), (-.62 + s * sen(t * 80), .5, 1.25 + s * cos(t * 90)), y), 34, 6 * (1 - y) - 3 * y)
    return f


def s_f_una(act): S._arena(); esconde(obs('hoyo', 'lo', 'fl', 'chakra', 'au')); S.humano(act, (.0, .3), 0, S.PUJA, 'dolor'); [halo(f'pf{i}', (0, 0, 0), .34, (214, 232, 150), .85) for i in range(8)]; S.gotas(); return VER
def g_f_una(c):
    q = c.en('f4', 'una') + .22; N = ord_('pf'); G_ = ord_('gota'); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]; BR = con(S.PUJA, D(brazo_L=(.35, -.10, -1), antebrazo_L=(.10, -.35, -1), mano_L=(.1, -.3, -1), brazo_R=(-.35, -.10, -1), antebrazo_R=(-.10, -.35, -1), mano_R=(-.1, -.3, -1), muslo_L=(.12, -.15, -1), pierna_L=(-.10, .15, -1), muslo_R=(-.12, -.15, -1), pierna_R=(.10, .15, -1)), curl=(.5, .5)); K = [S.PUJA, (q, BR, .14, rebote)]
    def f(t):
        s = t - q; c.p.cara('dolor' if s < 0 else 'susto', c.tex); c.p.llega(t, K); w = .018 * sen(t * 95) * (s < 0) * (.4 + t); h = .30 * max(0, sen(pi * c01(s / .28))); c.p.pon(w, .3, -34 * sua(s, 0, .2), sube=h); c.p.cola(t); hd = c.p.en('cabeza', k=.5); sopla(N, s, (.40, .85, .85), 1.0, 1.1, 3)
        for o, (f0, x, z) in zip(G_, I): u = (f0 + 2.2 * t) % 1; o.hide_render = s > .1; o.scale = (.8,) * 3; o.location = hd + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
        z = c01(t / q)**1.5; y = sale(s, 0, .2); c.mira(mz(mz((.1, -3.8, .85), (.05, -2.7, 1.05), z), (.15, -4.4, 1.05), y), mz(mz((0, .2, 1.10), (0, .2, 1.28), z), (.06, .3, 1.08), y), 34, -6 * z * (1 - y) + 3 * y)
    return f


CARGA_A = con(hoja.IDLE, D(brazo_L=(.50, .35, -.85), antebrazo_L=(.15, .25, -.70), mano_L=(-.3, .8, -.2), brazo_R=(-.50, .35, -.85), antebrazo_R=(-.15, .25, -.70), mano_R=(.3, .8, -.2), muslo_L=(.26, -.10, -1), pierna_L=(.06, .10, -1), muslo_R=(-.26, -.10, -1), pierna_R=(-.06, .10, -1)), {'torso': ((1, 0, 0), 12), 'cabeza': ((1, 0, 0), -8)}, curl=(.8, .8)); CARGA_B = con(CARGA_A, D(muslo_L=(.70, -1, -.28), pierna_L=(-.04, .42, -1), muslo_R=(-.70, -1, -.28), pierna_R=(.04, .42, -1)), {'torso': ((1, 0, 0), 24), 'cabeza': ((1, 0, 0), -20)})
MONTA = con(L.QUIETO, D(brazo_L=(.30, -1, -.05), antebrazo_L=(-.30, -.90, -.45), mano_L=(-.7, -.5, -.3), brazo_R=(-.62, -.35, .75), antebrazo_R=(.05, -.30, 1), mano_R=(0, -.1, 1), muslo_L=(.80, -1, -.15), pierna_L=(.10, -.35, -1), muslo_R=(-.80, -1, -.15), pierna_R=(-.10, -.35, -1)), {'cabeza': ((0, 1, 0), 8)}, curl=(.6, 1))
def s_f_carga(act): campo_(None, False); S.lee((0, 1), 0, MONTA, 'llanto', piso=False); S.humano(act, (0, .6), 0, CARGA_A, 'decidido'); [setattr(L.pesas(S.TEX, 'pesa' + s), 'scale', (1.0,) * 3) for s in 'LR']; S.gotas(12); return VER
def g_f_carga(c):
    W_ = [c.O['pesaL'], c.O['pesaR']]; G_ = ord_('gota'); g = np.random.default_rng(5); I = [(g.uniform(), (-1)**i, g.uniform(.5, 1.2)) for i in range(len(G_))]; q = c.en('f6', 'con') - .05
    def f(t):
        k = .5 - .5 * cos(2 * pi * .72 * t + .5); c.p.cara('decidido' if t < q else 'feliz', c.tex); c.l.cara('llanto', c.tex); c.p.mix(c.p.cap(CARGA_A), c.p.cap(CARGA_B), k); c.p.pon(.008 * sen(t * 70) * k, .6, 0); c.p.cola(t); p = c.p.en('pecho', k=.6); c.l.llega(t, [MONTA]); r = c.l.r; r.rotation_euler = (rad(6 + 8 * k), 0, 0); r.location = (0, 0, 0); bpy.context.view_layer.update(); h = c.l.en('torso', 'head'); r.location = p + Vector((-.03, .30, .20)) - h; bpy.context.view_layer.update()
        for w, s in zip(W_, 'LR'): w.location = c.p.en('pierna.' + s, k=.50) + Vector((0, -.135, .06)); w.rotation_euler = (rad(-4), 0, 0)
        hd = c.l.en('cabeza', k=.45)
        for o, (f0, s, v) in zip(G_, I): u = (f0 + t * 1.7) % 1; o.scale = (.85,) * 3; o.location = hd + Vector((s * (.09 + .30 * u * v), -.24, .06 + .55 * u * v - 1.1 * u * u))
        z = sua(t, q - .1, q + .25); c.mira(mz((.2, -5.0 + .15 * t, 1.25), (.35, -4.9, .80), z), mz((0, .4, 1.28), (.0, .4, 1.36), z), 34, -5 * z)
    return f


# ---------- dia 100 ----------
def pasto_(act, cara='decidido'): S._patio(FL); S.lee((-.50, .9), 0, BUENA, 'firme', piso=False); S.humano(act, (.55, .9), 0, BUENA, cara, piso=False); S.gotas(12); return VER
def dos(c): return Planta(c.l.r, BUENA, BUENA_B, (-.40, 1.15), 10, ('d1a.L', 'd1a.R'), 'pie.L'), Planta(c.p.r, BUENA, BUENA_B, (.52, 1.15), -10, ('d1a.L', 'd1a.R'), 'pie.L')
def suda(c, t, F_, on, I, G_):
    h = F_.en('cabeza', k=.5)
    for o, (f0, x, z) in zip(G_, I): u = (f0 + 1.9 * t) % 1; o.hide_render = not on; o.scale = (.6,) * 3; o.location = h + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
def azar(n): g = np.random.default_rng(5); return [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in range(n)]


def s_g_pasto(act): return pasto_(act)
def g_g_pasto(c):
    A, B = dos(c); G_ = ord_('gota'); esconde(G_)
    def f(t): c.l.cara('firme' if t < 1.2 else 'sonrisa', c.tex); c.p.cara('decidido', c.tex); k = .9 * sua(t, 1.45, 2.1); A(k); B(k); c.p.cola(t); z = sua(t, 0, c.d); c.mira(mz((-.3, -5.2, 1.15), (.0, -4.1, .75), z), mz((0, 0, 1.0), (.04, .2, .66), z), 34, 4 * (1 - z))
    return f


def s_g_cuar(act): return pasto_(act)
def g_g_cuar(c):
    A, B = dos(c); G_ = ord_('gota'); I = azar(len(G_)); q = c.en('g2', 'cuarenta')
    def f(t): u = 1.7 * t + (.25 * t * t); k = .5 - .5 * cos(2 * pi * u); c.l.cara('sonrisa', c.tex); c.p.cara('decidido' if t < q + .5 else 'dolor', c.tex); A(k); B(k, .006 * sen(t * 80) * (t > q)); c.p.cola(t); suda(c, t, c.p, t > q, I, G_); z = t / c.d; y = sua(t, q - .2, q + .2); c.mira(mz(mz((.1, -4.2, .8), (.0, -3.9, .8), z), (.25, -3.1, .55), y), mz((.04, .2, .66), (.30, .2, .60), y), 34, -5 * y)
    return f


def s_g_sigue(act): return pasto_(act)
def g_g_sigue(c):
    A, B = dos(c); G_ = ord_('gota'); I = azar(len(G_)); W = [c.en('g3', 'descansa'), c.en('g3', 'sigue'), c.en('g3', 'descansa', n=1), c.en('g3', 'sigue', n=1)]; h1, m1 = tirado(c.p.r, con(S.TIRADO, rot={'cabeza': ((1, 0, 0), -50)}), -10, (.52, 1.15)); B(1); g1, w1 = guarda(c.p.r), c.p.r.matrix_world.copy(); C_ = [((.0, -4.3, .85), (.04, .2, .62), 3), ((.9, -3.6, .7), (.15, .3, .60), -5)]
    def f(t):
        des = W[0] - .08 <= t < W[1] - .05 or W[2] - .08 <= t < W[3] - .05; b = max([x for x in W if x <= t + .08], default=0); s = t - b + .08; c.l.cara('firme', c.tex); A(.5 - .5 * cos(2 * pi * 1.5 * t))
        if des: k = sale(s, 0, .18); mezcla(c.p.r, g1, h1, k); c.p.r.matrix_world = funde(w1, m1, k); c.p.cara('cansado', c.tex)
        else: B(.5 + .5 * cos(2 * pi * 1.7 * s), .008 * sen(t * 80)); c.p.cara('dolor', c.tex)
        c.p.cola(t); bpy.context.view_layer.update(); suda(c, t, c.p, not des, I, G_); i = int(t >= W[2] - .08); a, d, l = C_[i]; z = (t - (W[2] if i else 0)); c.mira(Vector(a) + Vector((0, .14 * z, 0)), d, 34, l)
    return f


def s_g_199(act): return pasto_(act, 'dolor')
def g_g_199(c):
    A, B = dos(c); G_ = ord_('gota'); I = azar(len(G_)); a = c.en('g4', 'ocho'); b = c.en('g4', 'nueve'); Q = b + .30; MIRA_ = con(BUENA_B, rot={'cabeza': [((0, 0, 1), 40), ((1, 0, 0), -34)]}); h1, m1 = tirado(c.p.r, con(S.TIRADO, rot={'cabeza': ((1, 0, 0), -24)}), -10, (.52, 1.15))
    def f(t):
        c.l.cara('esfuerzo' if t < Q else 'sorpresa' if t < Q + .7 else 'firme', c.tex); k = .95 * (sua(t, .05, .75) - sua(t, .9, a + .55) + sua(t, a + .75, b - .55) - .82 * sua(t, b - .45, b + .15) + .85 * entra(t, b + .15, Q, 2)); kl = min(.95, max(0, .95 * (sua(t, .05, .6) - sua(t, .7, a + .2) + sua(t, a + .4, b - .8) - sua(t, b - .7, b) + sua(t, b + .1, Q + .1)))); A(kl)
        if t > Q + .30: v = sua(t, Q + .30, Q + .60); H0 = guarda(c.l.r); mezcla(c.l.r, H0, c.l.cap(MIRA_), v * 1.); bpy.context.view_layer.update()
        if t < Q: B(k, .020 * sen(t * 78)); c.p.cara('dolor', c.tex); f.u = (guarda(c.p.r), c.p.r.matrix_world.copy())
        else: v = entra(t, Q, Q + .12, 2); mezcla(c.p.r, f.u[0], h1, v); c.p.r.matrix_world = funde(f.u[1], m1, v); c.p.cara('cansado', c.tex)
        c.p.cola(t * (t < Q)); bpy.context.view_layer.update(); suda(c, t, c.p, t < Q, I, G_); z = sua(t, 0, b); y = sua(t, Q + .1, Q + .9); c.mira(mz(mz((.45, -3.3, .60), (.45, -2.6, .48), z), (.0, -3.9, .62), y), mz(mz((.36, .2, .60), (.40, .2, .52), z), (.02, .3, .46), y), 34, -5 * z * (1 - y))
    return f


def s_g_200(act): return pasto_(act, 'dolor')
def g_g_200(c):
    A, B = dos(c); G_ = ord_('gota'); I = azar(len(G_)); h1, m1 = tirado(c.p.r, con(S.TIRADO, rot={'cabeza': ((1, 0, 0), -44)}), -10, (.52, 1.15)); B(1); g1, w1 = guarda(c.p.r), c.p.r.matrix_world.copy()
    def f(t):
        c.l.cara('esfuerzo', c.tex); c.p.cara('decidido' if t < .3 else 'dolor', c.tex); k = 1 - sua(t, .22, 1.35); A(.95 * k)
        if t < .2: v = sua(t, 0, .2); mezcla(c.p.r, h1, g1, v); c.p.r.matrix_world = funde(m1, w1, v)
        else: B(k, .016 * sen(t * 85) * (t < 1.3))
        c.p.cola(t); bpy.context.view_layer.update(); suda(c, t, c.p, True, I, G_); z = sua(t, .1, 1.4); c.mira(mz((.0, -3.6, .42), (.0, -4.2, .50), z), mz((.04, .3, .48), (.04, .3, .84), z), 34, 3 - 3 * z)
    return f


def estrella(): m = luz('brillo_d', (255, 255, 255)); V = [(.0, 0, 1), (.10, 0, .10), (1, 0, 0), (.10, 0, -.10), (0, 0, -1), (-.10, 0, -.10), (-1, 0, 0), (-.10, 0, .10)]; objeto('ting', V, [tuple(range(8))], m, th=0, fuera=False); objeto('ting2', V, [tuple(range(8))], m, th=0, fuera=False)
PULI = con(PUL_, D(brazo_L=(.72, -.62, .10), antebrazo_L=(.25, -.85, .55), mano_L=(.0, -1, .10)), {'mano.L': ((0, 1, 0), 30)}); PULD = {**PULI, 'dirs': {k[:-1] + {'L': 'R', 'R': 'L'}[k[-1]]: (-v[0], *v[1:]) for k, v in PULI['dirs'].items()}, 'rot': {'mano.R': ((0, 1, 0), -30)}, 'pul': 'R'}
PECHO = con(L.QUIETO, D(brazo_L=(.45, -.55, -.70), antebrazo_L=(-.30, -.80, .60), mano_L=(-.3, -.5, .8)), curl=(1, .9))
def s_g_amanece(act): S._dia100(); S.lee((-.56, .15), 12, L.QUIETO, 'sonrisa'); S.humano(act, (.60, .10), -10, hoja.IDLE, 'cansado'); estrella(); return VER
def g_g_amanece(c):
    a = c.en('g6', 'es', n=1) - .05; q = c.en('g6', 'y') + .10; ti = c.en('g6', 'copiar') + .05; r = [(o, o.location.copy()) for o in obs('ola1', 'ola2', 'ola3')]; KL = [L.QUIETO, (a, PECHO, .25, rebote), (q, PULD, .25, rebote)]; KP = [RODILLAS, (a - .5, hoja.IDLE, .45, sua), (q + .10, PULI, .25, rebote)]; E_ = [c.O['ting'], c.O['ting2']]
    def f(t):
        c.l.cara('sonrisa' if t < a else 'firme' if t < q else 'feliz', c.tex); c.p.cara('cansado' if t < a - .3 else 'chill' if t < q else 'feliz', c.tex); c.l.llega(t, KL); c.l.pon(-.52, .15, 14 - 8 * sua(t, q, q + .3)); c.p.llega(t, KP); c.p.pon(.54, .10, -14 + 6 * sua(t, q, q + .3)); c.p.cola(t); [setattr(o, 'location', l + Vector((.10 * sen(t * 1.6 + i), 0, .10 * sen(t * 2.2 + i * 2) - .9 * (1 - sale(t, 0, .6))))) for i, (o, l) in enumerate(r)]
        for i, (o, F_) in enumerate(zip(E_, (c.l, c.p))): s = t - ti - .10 * i; k = max(0, sen(pi * c01(s / .55))); o.hide_render = k <= 0; h = F_.en('cabeza', k=.25); o.location = h + Vector((.03, -.42, -.0)); o.scale = (.16 * k + .001,) * 3; o.rotation_euler = (0, rad(60 * s), 0)
        z = sua(t, 0, 1.4); y = sua(t, q - .05, q + .3); w = sale(t, ti - .5, c.d, 1.5); c.mira(mz(mz((.0, -4.0, 1.0), (.0, -5.6, 1.2), z), (.0, -5.5 + .25 * w, 1.25), y), mz(mz((0, .3, 1.20), (0, .5, 1.42), z), (.0, .4, 1.36), y), 34, 0)
    return f


def s_g_duerme(act): S._dia100((-.95, .9, .8)); S.lee((-1, 1.4), 0, S.MANOS, 'feliz', piso=False); S.humano(act, (.2, 1), 0, S.TIRADO, 'dormido' if 'dormido' in P.cara.EXPR else 'cansado', piso=False); nube(9, (255, 236, 196), .18, 1, .8); return VER
def g_g_duerme(c):
    N = ord_('pol1_'); cd = 'dormido' if 'dormido' in P.cara.EXPR else 'cansado'; h1, m1 = tirado(c.p.r, con(S.TIRADO, D(brazo_R=(-1, -.10, .45), antebrazo_R=(.55, -.05, 1)), rot={'cabeza': ((0, 0, 1), 72)}), -52, (1.15, .35)); q = c.en('g7', 'un', n=1) - .1; pec = c.p.r.pose.bones['pecho']
    def f(t):
        c.p.cara(cd, c.tex); mezcla(c.p.r, h1, h1, 0); c.p.r.matrix_world = m1; e = 1 + .035 * sen(t * 3.2); pec.scale = (e, e, e); c.p.cola(t * .3); c.l.cara('feliz', c.tex); c.l.ciclo(t * 1.9, [S.MANOS, MANOS2]); x = -1.7 + 1.0 * t; c.l.manos_piso(x, 1.15, 25, z=.03 * abs(sen(t * 12))); sopla(N, (t * 3) % 1 * .33, (x - .1, 1.1, .05), .5, .33, 1 + int(t * 3)); z = sua(t, 0, c.d); c.mira(mz((-.2, -3.9, .75), (-.05, -4.5, 1.0), z), mz((-.02, .3, .62), (.0, .4, .88), z), 34, 3 - 3 * z)
    return f


if __name__ == '__main__': corre(sys.modules[__name__])
