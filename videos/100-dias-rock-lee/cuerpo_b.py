"""Semanas 5 y 7: python cuerpo_b.py SALIDA plano... (opciones en base.corre)"""
from base import *
from cuerpo_a import campo_, VER, astillas, vuelan, tronco_mueve, PUL_


def chancla_suelta(): ch = M('chancla', (34, 34, 42)); return vacio('suelta', [caja('chan', (0, 0, 0), (.16, .40, .05), ch, .016), tubo('chan_t', [np.array(q) for q in ((-.08, -.07, .02), (-.045, -.07, .11), (.045, -.07, .11), (.08, -.07, .02))], .026, ch)])
def anillos(n, r, col, h=.10): m = M('band_' + n, col); return [vacio(n + s, [torno(n + '_o' + s, [(r, -h / 2), (r + .018, -h * .3), (r + .018, h * .3), (r, h / 2)], m, n=22)]) for s in 'LR']


# ---------- semana 5: las pesas ----------
def s_c_pesas(act): campo_(None, False); S.lee((0, .4), 0, L.CUELGA, 'firme'); [setattr(L.pesas(S.TEX, 'pesa' + s), 'scale', (1.7,) * 3) for s in 'LR']; return VER
def g_c_pesas(c):
    q = c.en('c2', 'quitó') + .30; W_ = [c.O['pesaL'], c.O['pesaR']]; B = c.en('c1', 'secreto') - .2; SUELTA = con(L.CUELGA, D(antebrazo_L=(.15, -.75, .60), antebrazo_R=(-.15, -.75, .60)), curl=(.02, .02)); K = [con(L.QUIETO, D(brazo_L=(.45, -.45, -.8), brazo_R=(-.45, -.45, -.8), antebrazo_L=(.1, -.6, -.6), antebrazo_R=(-.1, -.6, -.6)), curl=(.8, .8)), (B, L.CUELGA, .30, rebote), (q, SUELTA, .08, sua)]; p0 = []
    def f(t):
        c.l.cara('firme' if t < q else 'sonrisa' if t > q + .5 else 'firme', c.tex); c.l.llega(t, K); c.l.pon(0, .4, 0)
        for w, s in zip(W_, 'LR'):
            m = c.l.en('d1a.' + s)
            if t < q: w.location = m + Vector((0, -.03, -.01)); w.rotation_euler = (0, rad(4 * sen(t * 5 + (s == 'L'))), 0)
            else: len(p0) < 2 and p0.append(w.location.copy()); e = t - q; o = p0['LR'.index(s)]; w.location = o + Vector((0, 0, -4.6 * e * e)); w.rotation_euler = (rad(20 * e), 0, 0); [setattr(h, 'hide_render', w.location.z < -.4) for h in w.children]
        z = sua(t, 0, B + .3); y = sua(t, q, q + .5); c.mira(mz(mz((.25, -2.9, .55), (.12, -2.5, .85), z), (.0, -1.9, 1.25), y), mz(mz((0, .4, .85), (0, .4, 1.22), z), (0, .4, 1.42), y), 34, -5 * (1 - z) + 3 * y)
    return f


def s_c_boom(act):
    S._crater(); S.lee((-.18, 1.75), 4, L.QUIETO, 'firme'); S.humano(act, (.80, -.30), -10, S.VUELA, 'susto', z=.55, piso=False); chancla_suelta(); return VER
def g_c_boom(c):
    P_ = [(o, float(np.mean([v.co.z for v in o.data.vertices])) + o.location.z, o.location.copy()) for o in obs('te', 'co') if o.type == 'MESH' and not o.name.startswith('cornisa')]; A0 = .0; g = np.random.default_rng(4); w_ = [g.uniform(.7, 1.25) for _ in P_]; ch = c.O['suelta']; h = [o for o in c.p.r.children if o.name.startswith(('suela.L', 'tira.L'))]
    def f(t):
        for (o, z, l), w in zip(P_, w_):
            k = sale(t, A0, A0 + .45 * w, 2.2); co = o.name.startswith('co'); o.location = l + Vector((0, 0, -(z + .5) * (1 - k) + (.25 * t if co else (2.2 * w * t - 2.4 * t * t) * .7)))
        c.l.cara('firme', c.tex); c.l.llega(t, [L.QUIETO]); c.l.pon(-.18, 1.75, 4)
        x = c01(t / 1.5); al = 2.3 * sen(pi * min(1, .12 + .80 * x)) * (1 if x < 1 else 1); c.p.cara('susto', c.tex); c.p.ciclo(t * 1.6, [S.VUELA, con(S.VUELA, D(muslo_L=(.45, -.3, -.9), muslo_R=(-.55, -.8, -.45), brazo_L=(1, -.2, .25), brazo_R=(-1, -.1, .85)))]); c.p.r.rotation_euler = (rad(-10 * sen(t * 5)), rad(30 * t - 20), rad(-10)); c.p.r.location = (.60 - .12 * t, -.35, max(.0, al - .95)); c.p.cola(t); esconde(h)
        ch.location = (.35 - .75 * t, -.7, 1.0 + 3.0 * t - 1.6 * t * t); ch.rotation_euler = (t * 7, t * 9, 0); s = .10 * math.exp(-t * 2.2); z = sale(t, 0, c.d, 2); c.mira(mz((.0, -5.6, 1.8), (.0, -6.8, 2.4), z), (s * sen(t * 71), .6, 1.55 + s * cos(t * 83)), 32, 3 * sen(t * 50) * math.exp(-t * 3))
    return f


def s_c_incl(act): campo_(None, False); S.humano(act, (0, .5), 90, hoja.IDLE, 'decidido'); [setattr(L.pesas(S.TEX, 'pesa' + s), 'scale', (1.35,) * 3) for s in 'LR']; S.gotas(); nube(10, (232, 208, 166), .22, 1, .8); return VER
def g_c_incl(c):
    a = c.en('c3', 'ya') - .1; q = c.en('c3', 'tibia') + .10; W_ = [c.O['pesaL'], c.O['pesaR']]; N = sorted(obs('pol1_'), key=lambda o: o.name); G_ = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(5); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.2)) for _ in G_]
    AR = con(hoja.IDLE, D(brazo_L=(.35, .55, -.8), antebrazo_L=(.1, -.5, -.8), brazo_R=(-.35, -.65, -.7), antebrazo_R=(-.1, -1, -.1)), curl=(1, 1)); TIE = con(hoja.IDLE, D(brazo_L=(.3, .15, -1), antebrazo_L=(.05, .05, -1), brazo_R=(-.3, .15, -1), antebrazo_R=(-.05, .05, -1)), {'cabeza': ((1, 0, 0), -26)}, curl=(1, 1)); K = [hoja.IDLE, (.35, AR, .25, sua), (.85, _e(AR), .22, sua), (a, TIE, .3, sua)]
    def f(t):
        an = 2 + 6 * abs(sen(t * 5)) * (t < a) + 40 * sua(t, a, a + 1.3) + 2.0 * sen(t * 13) * (a + .8 < t < q - .3) + 0; an = an + (87 - an) * entra(t, q - .28, q, 2.2); c.p.cara('decidido' if t < .8 else 'dolor' if t < a + .5 else 'susto' if t < q + .2 else 'cansado', c.tex); c.p.llega(t, K); y = .5; h = .06 * max(0, sen(pi * c01((t - q) / .2)))
        c.p.pon(-.45, y, 90, z=.02 + h, inclina=an); c.p.cola(t); bpy.context.view_layer.update()
        for w, s in zip(W_, 'LR'): m = c.p.en('pierna.' + s, k=.42); w.location = m + Vector((0, -.15 if s == 'R' else -.13, 0)); w.rotation_euler = (0, rad(an), 0)
        hd = c.p.en('cabeza', k=.5); sopla(N, t - q, (.7, .3, .05), 1.3, .55, 4)
        for o, (f0, x, z) in zip(G_, I): u = (f0 + 1.9 * t) % 1; o.hide_render = t < .6 or t > q; o.scale = (.7,) * 3; o.location = hd + Vector((x * (.15 + .4 * u), -.25, .2 + z * u * .5 - 1.1 * u * u))
        z = sua(t, 0, .8); y = sua(t, a, a + 1.2); w = sale(t, q, q + .3); c.mira(mz(mz((-.35, -2.7, .55), (-.10, -4.6, 1.0), z), (.10, -4.5, .95), y), mz(mz(mz((-.42, .4, .45), (-.10, .4, 1.0), z), (.12, .4, .92), y), (.30, .4, .62), w), 34, 5 * (1 - z))
    return f


def s_c_anda(act): campo_(None, False); S.lee((-.5, 3), 0, L.QUIETO, 'sonrisa'); S.humano(act, (.4, 3), 0, hoja.IDLE, 'decidido'); anillos('tob', .120, (52, 122, 196)); return VER
def g_c_anda(c):
    AN = [c.O['tobL'], c.O['tobR']]; a = c.en('c4', 'medio')
    def f(t):
        u = t * 1.05; y = 3.3 - .66 * t; c.p.cara('decidido' if t < a else 'feliz', c.tex); c.l.cara('sonrisa', c.tex); c.p.ciclo(u, ANDA); c.p.pon(.42, y, 0, sube=.02 * abs(sen(u * 2 * pi))); c.p.cola(t); c.l.ciclo(u + .1, ANDA); c.l.pon(-.45, y + .15, 0, sube=.02 * abs(sen(u * 2 * pi))); bpy.context.view_layer.update()
        for o, s in zip(AN, 'LR'): b = c.p.r.pose.bones['pierna.' + s]; o.location = c.p.en('pierna.' + s, k=.80); o.rotation_euler = (c.p.r.matrix_world.to_3x3() @ (b.tail - b.head)).to_track_quat('Z', 'Y').to_euler()
        z = sua(t, a - .15, a + .25); w = sua(t, a + 1.3, a + 1.7); p = Vector((.42, y, 0)); c.mira(mz(mz((.0, y - 4.8, 1.2), p + Vector((-.15, -1.9, .42)), z), (-.05, y - 4.4, 1.0), w), mz(mz((0, y, 1.06), p + Vector((0, 0, .26)), z), (0, y, 1.04), w), 34, 4 * z * (1 - w))
    return f


ENCOGIDO = con(S.VUELA, D(brazo_L=(.75, -.15, .85), brazo_R=(-.75, -.15, .85), antebrazo_L=(.3, -.2, 1), antebrazo_R=(-.3, -.2, 1), muslo_L=(.45, -1, .05), pierna_L=(.20, .10, -1), muslo_R=(-.45, -1, .05), pierna_R=(-.20, .10, -1)), {'cabeza': ((1, 0, 0), 6)}); ENCOGIDO = {k: v for k, v in ENCOGIDO.items() if k != 'root_rot'}
AGACHA = con(RODILLAS, D(brazo_L=(.35, .75, -.6), brazo_R=(-.35, .75, -.6), antebrazo_L=(.1, .4, -1), antebrazo_R=(-.1, .4, -1)))
def s_c_salta(act):
    m = campo_(None, False, False, 6.6); q = nuevos(lambda: S.cerca(1.25, -5.25, 6.0, m)); S.humano(act, (0, 4), 0, hoja.IDLE, 'decidido'); S.lee((1.0, 2.2), -14, CRUZA, 'firme'); chancla_suelta(); anillos('tob', .120, (52, 122, 196)); nube(10, (232, 208, 166), .22, 1, .8); return VER
def g_c_salta(c):
    qu = c.en('c4', 'quita'); j = c.en('c4', 'salta') - .12; J = .70; r0 = c.en('c4', 'y', n=1) - .1; h_ = [o for o in c.p.r.children if o.name.startswith(('suela.L', 'tira.L'))]; ch = c.O['suelta']; N = sorted(obs('pol1_'), key=lambda o: o.name); AN = [c.O['tobL'], c.O['tobR']]; TIRA_ = con(hoja.IDLE, D(brazo_L=(.8, -.3, .6), antebrazo_L=(.6, -.2, 1), brazo_R=(-.8, -.3, .6), antebrazo_R=(-.6, -.2, 1)), curl=(.1, .1)); K = [con(hoja.IDLE, D(brazo_L=(.35, -.7, -.3), brazo_R=(-.35, -.7, -.3), antebrazo_L=(0, -.8, .3), antebrazo_R=(0, -.8, .3)), curl=(1, 1)), (qu, TIRA_, .16, rebote), (qu + .5, hoja.IDLE, .2, sua)]; KL = [CRUZA, (j + J, PUL_, .25, rebote)]; m0 = [Vector((.12, 2.9, 1.0)), Vector((-.12, 2.9, 1.0))]
    def f(t):
        x = -.02; s = t - j; c.l.cara('firme' if t < j + J else 'feliz', c.tex); c.l.llega(t, KL); c.l.pon(.92, 2.3, -14); up = 0
        if t < r0: c.p.llega(t, K); y = 3.7
        elif s < 0: u = (t - r0) * 2.2; c.p.ciclo(u, CORRE); y = 3.7 - 1.55 * c01((t - r0) / (j - r0)); up = .05 * abs(sen(u * 2 * pi)); s > -.14 and mezcla(c.p.r, guarda(c.p.r), c.p.cap(AGACHA), sua(s, -.14, -.02))
        else: c.p.llega(s, [AGACHA, (0, ENCOGIDO, .16, sale), (J - .16, AGACHA, .16, sua), (J + .22, ARRIBA, .22, rebote)]); y = 2.15 - 2.1 * c01(s / J); up = 1.02 * (1 - (2 * c01(s / J) - 1)**2) + (.16 * abs(sen((s - J - .4) * 7)) if s > J + .4 else 0)
        c.p.cara('decidido' if s < 0 else 'susto' if s < J else 'feliz', c.tex); c.p.pon(x, y, 0, sube=up); c.p.cola(t); esconde(h_, s > J * .40); e = s - J * .40; ch.location = (.10, 1.23, .95) if e > .55 else (.10, 1.2, 1.15 + 2.3 * max(0, e) - 4.6 * max(0, e)**2) ; ch.rotation_euler = (rad(60), 0, rad(12)) if e > .55 else (e * 14, e * 5, 0); esconde(list(ch.children), e < 0); sopla(N, s - J, (0, -.1, .04), 1.1, .5, 4)
        for i, o in enumerate(AN):
            z = t - qu; o.location = c.p.en('mano.' + 'LR'[i]) + Vector((0, -.05, 0)) if z < .06 else m0[i] + Vector(((-1)**i * 1.9 * z, -.4 * z, .8 + 2.0 * z - 4.6 * z * z)); o.rotation_euler = (rad(70), z * 8 * (z > 0), 0); esconde(list(o.children), o.location.z < 0)
        z = sua(t, r0, j); w = sale(t, j, j + J, 1.5); c.mira(mz(mz((-.1, -2.6, 1.35), (-.35, -3.8, .75), z), (-.10, -4.9, 1.0), w), mz(mz((.10, 2, 1.18), (.05, 1.2, 1.12), z), (.10, .5, 1.15), w), 34, -7 * z * (1 - w))
    return f


# ---------- semana 7: el tronco ----------
DUELE = con(hoja.IDLE, D(brazo_L=(.40, -.45, -.8), antebrazo_L=(-.55, -.75, .35), mano_L=(-.6, -.5, .5), brazo_R=(-.40, -.45, -.8), antebrazo_R=(.45, -.80, .30), mano_R=(.5, -.6, .5), muslo_L=(.12, -.30, -1), pierna_L=(-.05, .35, -1), muslo_R=(-.12, -.30, -1), pierna_R=(.05, .35, -1)), {'torso': ((1, 0, 0), 20), 'cabeza': ((1, 0, 0), -10)}, curl=(.7, .7))
CARGA_T = con(L.GUARDIA, D(brazo_L=(.55, -.9, -.2), antebrazo_L=(.1, -1, .2), brazo_R=(-.65, .85, -.1), antebrazo_R=(-.10, -.55, .75)), {'torso': ((0, 0, 1), -30), 'cabeza': ((0, 0, 1), 26)}, curl=(.9, 1))
def s_d_tac(act): S._bosque(); S.humano(act, (.9, .5), -90, L.GUARDIA, 'decidido'); astillas(6); S.gotas(); halo('dol1', (0, 0, 0), .30, (255, 40, 30), .9); return VER
def g_d_tac(c):
    q = c.en('d1', 'una') + .08; A = sorted(obs('ast'), key=lambda o: o.name); G_ = sorted(obs('gota'), key=lambda o: o.name); K = [L.GUARDIA, (c.en('d1', 'humano') - .1, CARGA_T, .45, sua), (q - .10, CRUZ, .10, entra), (q + .42, DUELE, .12, rebote)]; H_ = c.O['dol1']; g = np.random.default_rng(3); I = [(g.uniform(), (-1)**i, g.uniform(.5, 1.2)) for i in range(len(G_))]
    def f(t):
        s = t - q; c.p.cara('decidido' if s < 0 else 'susto' if s < .42 else 'dolor', c.tex); c.p.llega(t, K); vi = .012 * sen(t * 100) * (0 <= s < .42); h = .12 * abs(sen((s - .42) * 9)) * (s > .42); c.p.pon(.92 + vi + .10 * sua(s, .42, .7), .50, -90 + 30 * sua(s, .42, .6), sube=h); c.p.cola(t); bpy.context.view_layer.update(); vuelan(A, s, (.24, .4, 1.3), .8, 3, .5); tronco_mueve(c, 0); m = c.p.en('mano.R'); H_.location = m + Vector((0, -.16, 0)); H_.scale = (max(.001, (.55 + .35 * sen(t * 18)) * (s > .42)),) * 3; hd = c.p.en('cabeza', k=.45)
        for o, (f0, d, v) in zip(G_, I): u = (f0 + t * 1.8) % 1; o.hide_render = s < .5; o.scale = (.8,) * 3; o.location = hd + Vector((d * (.09 + .30 * u * v), -.24, .06 + .55 * u * v - 1.1 * u * u))
        z = sua(t, 0, q); y = rebote(s, 0, .16, 1); w = sua(s, .38, .6); c.mira(mz(mz(mz((.2, -5.0, 1.2), (.35, -3.9, 1.3), z), (.35, -2.6, 1.35), y), (.55, -3.6, 1.25), w), mz(mz(mz((.25, .4, 1.15), (.36, .4, 1.2), z), (.45, .4, 1.36), y), (.62, .4, 1.16), w), 34, -4 * y * (1 - w))
    return f


def s_d_lee(act): S._bosque(); esconde(obs('br1')); S.lee((-.8, .52), 90, L.GUARDIA, 'esfuerzo'); astillas(24); return VER
def g_d_lee(c):
    A = sorted(obs('ast'), key=lambda o: o.name); fin = c.en('d2', 'tanto'); H = [.10 + .18 * i for i in range(int(fin / .18))]; MIRA = con(L.QUIETO, D(brazo_L=(.40, -.50, -.75), antebrazo_L=(-.20, -.75, .65), mano_L=(-.1, -.5, 1), brazo_R=(-.40, -.50, -.75), antebrazo_R=(.20, -.75, .65), mano_R=(.1, -.5, 1)), {'cabeza': ((1, 0, 0), 14)}, curl=(1, 1)); K = [L.GUARDIA] + [(q - .07, (JAB, CRUZ)[i % 2], .07, entra) for i, q in enumerate(H)] + [(fin + .05, MIRA, .25, sua)]
    def f(t):
        c.l.cara('esfuerzo' if t < fin else 'firme', c.tex); c.l.llega(t, K); y = sua(t, fin, fin + .3); c.l.pon(-.80 + .03 * sen(t * 30) * (t < fin), .52, 90 - 62 * y); h = max([q for q in H if q <= t], default=-9); s = t - h; tronco_mueve(c, 3.6 * math.exp(-s * 9) * cos(s * 40)); vuelan(A, s, (-.24, .40, 1.32), -.8, max(0, int(h * 10)) + 9); z = t / c.d; c.mira(mz(mz((-1.0, -3.2, 1.25), (-.62, -2.1, 1.35), sua(t, 0, fin)), (-.70, -2.4, 1.35), y), mz(mz((-.42, .3, 1.24), (-.40, .3, 1.30), sua(t, 0, fin)), (-.72, .4, 1.34), y), 34, 6 - 10 * z)
    return f


def guantes(): m = M('guante', (206, 46, 44)); a = np.linspace(-90, 90, 11); return [vacio('gu' + s, [torno('gu_o' + s, [(max(.001, .098 * cos(rad(q))), .115 * sen(rad(q))) for q in a], m, n=20)]) for s in 'LR']
def s_d_guar(act):
    S._bosque(); esconde(obs('tronco_e', 'br', 'as')); m = [M('saco', (184, 62, 56)), M('saco_f', (246, 232, 206)), M('cadena', (92, 88, 100))]; vacio('saco_v', [cil('saco_o', (0, .55, .62), (0, .55, 1.72), .215, m[0], n=26, bisel=.05), cil('saco_b', (0, .55, 1.10), (0, .55, 1.24), .219, m[1], n=26), cil('saco_c', (0, .55, 1.70), (0, .55, 4.2), .016, m[2], n=8)], (0, .55, 4.2)); S.humano(act, (.95, .5), -90, L.GUARDIA, 'decidido'); S.lee((-.95, .9), 90, L.GUARDIA, 'firme'); guantes(); return VER
def g_d_guar(c):
    a = c.en('d4', 'treinta') - .1; b = c.en('d4', 'guardia') + .25; H = [.9, 1.5, 2.1] + list(np.arange(a, b, .1333)); H = [q for q in H if q < 2.2 or q >= a]; K = [L.GUARDIA]
    for i, q in enumerate(H): K.append((q - .06, (JAB, CRUZ)[i % 2], .06, entra)); (i < 3) and K.append((q + .10, L.GUARDIA, .15, sua))
    K.append((b + .02, L.GUARDIA, .16, rebote)); GU = [c.O['guL'], c.O['guR']]; V_ = c.O['saco_v']
    def f(t):
        c.p.cara('decidido' if t < b else 'feliz', c.tex); c.l.cara('firme' if t < b else 'sonrisa', c.tex); c.p.llega(t, K); c.p.pon(.93 + .02 * sen(t * 23) * (t > a), .5, -90 + 24 * sua(t, b, b + .3)); c.p.cola(t); c.l.llega(t, [L.GUARDIA]); c.l.pon(-1.0, .95, 90 - 24 * sua(t, b, b + .3)); bpy.context.view_layer.update(); V_.rotation_euler = (0, rad(sum(3.0 * math.exp(-(t - q) * 3.2) * sen((t - q) * 9) * (1 if q < 2.2 else .33) for q in H if q <= t)), 0)
        for o, s in zip(GU, 'LR'): e = c.p.r.pose.bones['mano.' + s]; o.location = c.p.en('mano.' + s, k=.75); o.rotation_euler = (c.p.r.matrix_world.to_3x3() @ (e.tail - e.head)).to_track_quat('Z', 'Y').to_euler()
        z = sua(t, a - .3, a + .2); y = sua(t, b - .1, b + .3); c.mira(mz(mz((.0, -6.3, 1.2), (.50, -4.0, 1.2), z), (-.02, -6.1, 1.15), y), mz(mz((-.02, .5, 1.12), (.42, .4, 1.25), z), (-.02, .5, 1.08), y), 34, -5 * z * (1 - y))
    return f


if __name__ == '__main__': corre(sys.modules[__name__])
