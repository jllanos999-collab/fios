"""Gancho animado: python gancho.py SALIDA plano [--res ALTO] [--de N] [--a N] [--paso N] [--muestras N] [--hilos N] [--sigue]
g1 vendado, g2 la ventana, g3 el conteo, g4 la 199, g5 la 6, g6 el pulgar. 15 dibujos por segundo; montaje.py lo une a 30 con voz, rotulos y sonido."""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
import escenarios as S
import lee as L
from decorado import *
sys.path.insert(0, os.path.join(S.AQUI, '..', 'entrenamiento-100-dias'))
sys.modules['escenarios'] = S.E          # animacion.py espera los escenarios del primer video
from animacion import guarda, mezcla, gira, camara, mz, sua, sale, entra, rebote, c01, obs, esconde
sys.modules['escenarios'] = S
P, D, E = L.P, L.D, S.E; sen, cos, pi, rad = math.sin, math.cos, math.pi, math.radians

FPS = 15
PLANOS = dict(g1=(0, 2.6), g2=(2.6, 4.2), g3=(4.2, 6.1333), g4=(6.1333, 8.6667), g5=(8.6667, 10.2), g6=(10.2, 11.9333))      # segundos en el video
CAE199, CAE6 = 1.80, .86                                                                                                        # caidas, en segundos de su plano
con = lambda b, dirs=None, rot=None, **k: {**b, 'dirs': {**b['dirs'], **(dirs or {})}, 'rot': {**b.get('rot', {}), **(rot or {})}, **k}
CAB = {'cabeza': ((1, 0, 0), -40)}
ARR = con(S.UNA, rot=CAB); ABA = con(ARR, D(brazo_R=(-.72, .28, -.62), antebrazo_R=(.22, -1, .30)))
ARR2 = con(S.LAGARTIJA, rot={'cabeza': ((1, 0, 0), -58)}); ABA2 = con(ARR2, D(brazo_L=(.80, .25, -.45), brazo_R=(-.80, .25, -.45), antebrazo_L=(-.05, -1, .20), antebrazo_R=(.05, -1, .20)))


def capta(rig, p): L.posa(rig, **p) if p.get('pul') else P.pose(rig, **p); return guarda(rig)


def pulgar(rig, p, q, arriba):
    """Gira la mano q para que el pulgar apunte hacia arriba (en ejes del personaje)."""
    P.pose(rig, **{k: v for k, v in p.items() if k != 'pul'}); n = 'mano.' + q; b = rig.pose.bones[n]; M_ = b.matrix.to_3x3() @ rig.data.bones[n].matrix_local.to_3x3().inverted(); e = b.matrix.to_3x3().col[1].normalized(); a = M_ @ Vector((0, -1, 0)); u = Vector(arriba)
    a, u = (a - e * a.dot(e)).normalized(), (u - e * u.dot(e)).normalized(); return con(p, rot={n: (tuple(e), math.degrees(math.atan2(e.dot(a.cross(u)), a.dot(u))))}, pul=q)


class Planta:
    """Lagartijas: la punta del pie y la mano se quedan clavadas al piso; el cuerpo sube y baja."""
    def __init__(s, rig, arr, aba, xy, giro_, manos=('d1a.R',), pie='pie.R'):
        s.r, s.g, s.manos, s.pie, s.xy = rig, giro_, manos, pie, Vector((*xy, 0)); s.a, s.b = capta(rig, arr), capta(rig, aba); mezcla(rig, s.a, s.b, 0); rig.location = (*xy, 0); S.acuesta(rig, None, giro_); bpy.context.view_layer.update(); s.zp = (rig.matrix_world @ rig.pose.bones[pie].tail).z; s.xy = rig.matrix_world @ rig.pose.bones[pie].tail; s.zm = (rig.matrix_world @ rig.pose.bones[manos[0]].tail).z
    def __call__(s, k, tiembla=0., sube=0.):
        r = s.r; mezcla(r, s.a, s.b, k); r.location = (0, 0, 0); bpy.context.view_layer.update(); B = r.pose.bones; h = min((B[m].tail for m in s.manos), key=lambda v: v.y); f = B[s.pie].tail; e = r.scale[0]; dy, dz = f.y - h.y, h.z - f.z; R = math.hypot(dy, dz); t = math.atan2(dz, dy) - math.asin((s.zm - s.zp) / e / R)
        s.tilt = t; r.rotation_euler = (Matrix.Rotation(rad(s.g), 3, 'Z') @ Matrix.Rotation(t, 3, 'X')).to_euler(); bpy.context.view_layer.update(); r.location = s.xy - (r.matrix_world @ f) + Vector((tiembla, 0, sube)); bpy.context.view_layer.update()
    def cabeza(s): return s.r.matrix_world @ s.r.pose.bones['cabeza'].tail.lerp(s.r.pose.bones['cabeza'].head, .5)


def tirado(rig, p, giro_, xy, tilt=90):
    """Deja al personaje boca abajo y devuelve huesos y matriz."""
    h = capta(rig, p); rig.location = (*xy, 0); S.acuesta(rig, tilt, giro_); return h, rig.matrix_world.copy()


def funde(m, n, k): a, b = m.decompose(), n.decompose(); return Matrix.LocRotScale(a[0].lerp(b[0], k), a[1].slerp(b[1], k), a[2])
def nube(n, col, r, sem=1, a=.8): return [halo(f'pol{sem}_{i}', (0, 0, 0), r * k, col, a) for i, k in enumerate(np.random.default_rng(sem).uniform(.6, 1.3, n))]


def sopla(N, t, c, v=1.2, d=.5, sem=1):
    g = np.random.default_rng(sem)
    for o in N: a, w, h = g.uniform(0, 2 * pi), g.uniform(.4, 1), g.uniform(.05, .45); u = t / d; o.hide_render = not 0 <= u < 1; k = 1 - (1 - c01(u))**2.5; o.location = (c[0] + v * w * k * cos(a), c[1] + .4 * v * w * k * sen(a), c[2] + h * k); o.scale = ((.35 + .9 * k) * (1 - c01(u)**3),) * 3


def briznas(n=26):
    """Pasto que salta en el golpe."""
    m = M('brizna', (134, 196, 122), tono=False); return [objeto(f'bz{i:02d}', [(-.010, 0, 0), (.010, 0, 0), (.004, 0, .10), (-.002, 0, .12)], [(0, 1, 2, 3)], m, th=0, fuera=False) for i in range(n)]


def salta(B, t, c, sem=2):
    g = np.random.default_rng(sem)
    for o in B: vx, vy, vz, w = g.uniform(-1.4, 1.4), g.uniform(-.9, .5), g.uniform(1.2, 3.2), g.uniform(-9, 9); z = .05 + vz * t - 4.6 * t * t; o.hide_render = t < 0 or z < 0; o.location = (c[0] + vx * t, c[1] + vy * t, max(0, z)); o.rotation_euler = (0, w * t, 0)


FL = (3.5, 4, .9)                                            # el narciso, fuera de cuadro cuando no toca


# ---------- g1: brazo y pierna vendados ----------
def s1(act): S._patio(FL); S.lee((.55, .30), 0, ARR, 'esfuerzo', tipo='lee_vendado', piso=False); nube(8, (190, 216, 214), .16, 1, .7); briznas(); return (0, -5, 1), (0, 0, 1), 34


def g1(sc, cam, r, d, tex):
    l = r['l']; A = Planta(l, ARR, ABA, (.55, .30), -56); N, B = sorted(obs('pol1_'), key=lambda o: o.name), sorted(obs('bz'), key=lambda o: o.name); w = .80
    A(0); mano = l.matrix_world @ l.pose.bones['d1a.R'].tail; mano = Vector(mano)
    def f(t):
        q = (t + .10) / w; k = .5 - .5 * cos(2 * pi * q); L.cara_l('esfuerzo', tex); A(k**1.2, .004 * sen(t * 70) * k); s = ((t + .10) % w) - w * .5; sopla(N, s, (mano.x, mano.y, .02), .45, .30, 3); salta(B, s if t > .2 else -1, (mano.x, mano.y))
        h = A.cabeza(); br = l.matrix_world @ l.pose.bones['antebrazo.L'].head; pi_ = l.matrix_world @ l.pose.bones['pierna.L'].head; a, b, c = rebote(t, .72, .98, 1.1), rebote(t, 1.28, 1.52, 1.1), sua(t, 1.85, 2.45)
        c1, t1 = h + Vector((-.62, -1.28, -.16)), h + Vector((.02, 0, -.01)); c2, t2 = br + Vector((-.10, -1.75, .30)), br + Vector((-.04, 0, .02)); c3, t3 = pi_ + Vector((.05, -1.85, .30)), pi_ + Vector((-.02, 0, .0)); c4, t4 = Vector((-.40, -4.5, .95)), Vector((-.02, .1, .62))
        p = mz(mz(mz(c1, c2, a), c3, b), c4, c); g = mz(mz(mz(t1, t2, a), t3, b), t4, c); camara(cam, p, g, 34, -7 * (1 - a) + 5 * a * (1 - b) - 4 * b * (1 - c))
    return f


# ---------- g2: por la ventana ----------
VENT = Vector((2.05, 12.7, 1.15)); META = (.62, .9)
SALTO = dict(dirs=D(brazo_R=(-.35, -.55, .9), antebrazo_R=(-.1, -.6, 1), mano_R=(0, -.7, .7), brazo_L=(.75, .3, -.5), antebrazo_L=(.6, .2, -.6), mano_L=(.5, 0, -.6), muslo_L=(.18, .55, -.9), pierna_L=(.08, .6, -.8), muslo_R=(-.25, -.7, -.35), pierna_R=(-.1, .75, -.7), pie_R=(0, -.4, -1)), rot={'cabeza': ((1, 0, 0), -30)}, curl=(.3, .1))
def s2(act):
    S._patio(FL); v = luz('vidrio_r', (214, 240, 255)); g = np.random.default_rng(6); [objeto(f'vd{i:02d}', [tuple(q) for q in np.c_[g.uniform(-.2, .2, 3), np.zeros(3), g.uniform(-.2, .2, 3)]], [(0, 1, 2)], v, th=0, fuera=False) for i in range(34)]; S.lee((0, 0), 0, ARR, 'sonrisa', tipo='lee_vendado', piso=False); nube(12, (196, 220, 220), .26, 1, .8); briznas(); return (0, -5, 1), (0, 0, 1), 34


def g2(sc, cam, r, d, tex):
    l = r['l']; A = Planta(l, ARR, ABA, META, -34); A(.85); fin = l.matrix_world.copy(); sa = capta(l, SALTO); mano = fin @ l.pose.bones['mano.R'].tail; V = sorted(obs('vd'), key=lambda o: o.name); g = np.random.default_rng(8); vel = [(g.uniform(-1.8, 1.8), g.uniform(-6, -1.5), g.uniform(.2, 3.4), g.uniform(-12, 12)) for _ in V]; N, B = sorted(obs('pol1_'), key=lambda o: o.name), sorted(obs('bz'), key=lambda o: o.name); A(.85); mano = l.matrix_world @ l.pose.bones['d1a.R'].tail; T0, T1 = .12, .92
    def f(t):
        k = c01((t - T0) / (T1 - T0)); L.cara_l('sonrisa' if t < T1 else 'esfuerzo', tex); esconde([o for o in l.children if o.type == 'MESH'], t < T0)
        if t < T1:
            u = sua(k, .62, 1); mezcla(l, sa, A.b, u); e = l.scale[0]; m = Matrix.LocRotScale(VENT.lerp(fin.translation, k**1.15) + Vector((0, 0, 3.0 * sen(pi * k)**.9 * (1 - .25 * k))), (Matrix.Rotation(rad(-10 - 24 * k), 3, 'Z') @ Matrix.Rotation(rad(30 + 330 * sua(k, .15, .85)), 3, 'X')).to_quaternion(), (e,) * 3); l.matrix_world = funde(m, fin, u)
        else: s = t - T1; A(.85 + .15 * sen(min(pi, s * 14)) - .85 * sua(s, .20, .46))
        for o, v in zip(V, vel): s = t - T0; z = 1.75 + v[2] * s - 4.9 * s * s; o.hide_render = s < 0 or z < 0; o.location = (VENT.x + v[0] * s * .6, VENT.y - .1 + v[1] * s, z); o.rotation_euler = (v[3] * s, v[3] * .7 * s, 0)
        sopla(N, t - T1, (mano.x, mano.y, .03), 1.1, .50, 5); salta(B, t - T1, (mano.x, mano.y)); bpy.context.view_layer.update(); c = l.matrix_world @ l.pose.bones['torso'].head; u = sua(t, .10, T1); z = sale(t, T1, d, 2); s = .06 * math.exp(-max(0, t - T1) * 8) * (t >= T1); camara(cam, mz(mz((-.35, -.2, 1.0), (-.55, -3.9, .55), u), (-.50, -3.5, .62), z), mz(mz(VENT + Vector((0, 0, .7)), c, .5 + .5 * u), (.10, .2, .55 + s * cos(t * 90)), sua(t, T1 - .2, T1 + .15)), 34, 9 * (1 - u) - 4 * u)
    return f


# ---------- g3: el conteo ----------
def s3(act): S._patio(FL); S.lee((.25, .85), 0, ARR, 'esfuerzo', tipo='lee_vendado', piso=False); nube(10, (190, 216, 214), .18, 1, .7); S.gotas(); return (0, -5, 1), (0, 0, 1), 34


def g3(sc, cam, r, d, tex):
    l = r['l']; A = Planta(l, ARR, ABA, (.25, .85), -14); N, G = sorted(obs('pol1_'), key=lambda o: o.name), sorted(obs('gota'), key=lambda o: o.name); A(0); mano = l.matrix_world @ l.pose.bones['d1a.R'].tail; g = np.random.default_rng(3); I = [(g.uniform(0, 1), g.uniform(-1, 1), g.uniform(.6, 1.6)) for _ in G]
    def f(t):
        fase = 1.7 * t + 1.55 * t * t; k = .5 - .5 * cos(2 * pi * fase); L.cara_l('esfuerzo', tex); A(k, .006 * sen(t * 83)); sopla(N, (t * 3.4) % 1 * .34, (mano.x, mano.y, .02), .6, .34, 1 + int(t * 3.4)); h = A.cabeza()
        for o, (f0, vx, vz) in zip(G, I): u = (f0 + t * 2.1) % 1; o.hide_render = t < .25; o.location = h + Vector((vx * (.12 + .45 * u), -.10 - .3 * u, .12 + vz * u * .5 - 1.1 * u * u)); o.scale = (.6,) * 3; o.rotation_euler = (0, u * 5, 0)
        z = sale(t, 0, d, 1.6); camara(cam, mz((-.75, -3.6, .42), (-.34, -2.05, .28), z), mz((-.05, 0, .62), (-.06, 0, .60), z) if 0 else tuple(Vector(mz((-.02, -.2, .55), h, .35 + .5 * z)) + Vector((0, 0, .06 * (1 - k)))), 34, -9 + 15 * z)
    return f


# ---------- g4: ciento noventa y nueve ----------
CAIDO = con(S.TIRADO, rot={'cabeza': ((0, 0, 1), 72)})
def s4(act): S._patio((.04, -1.45, .62)); S.lee((1.02, .30), 0, ARR, 'esfuerzo', tipo='lee_vendado', piso=False); nube(12, (190, 216, 214), .24, 1, .75); briznas(); return (0, -5, 1), (0, 0, 1), 34


def g4(sc, cam, r, d, tex):
    l = r['l']; A = Planta(l, ARR, ABA, (.98, .10), -58); A(1.); m0 = l.matrix_world.copy(); h1, m1 = tirado(l, con(S.TIRADO, D(brazo_L=(.45, .02, -.9), antebrazo_L=(.2, -.05, -1), mano_L=(.1, 0, -1), brazo_R=(-.8, -.05, .7), antebrazo_R=(-.1, -.05, 1)), {'cabeza': ((0, 0, 1), 76)}), -58, (.98, .10)); N, B = sorted(obs('pol1_'), key=lambda o: o.name), sorted(obs('bz'), key=lambda o: o.name); fl = [o for o in obs('petalos', 'tromp', 'tallo', 'hojan') if o.type == 'MESH']; m1 = Matrix.Translation(m0.translation.xy.to_3d() - m1.translation.xy.to_3d()) @ m1 if 0 else m1
    def f(t):
        if t < CAE199: k = 1 - .96 * sua(t, .10, 1.12) if t < 1.30 else .04 + .5 * entra(t, 1.30, CAE199, 2); v = .004 + .012 * sua(t, .5, 1.3); A(k, v * sen(t * 75), 0); L.cara_l('esfuerzo' if t < 1.45 else 'sorpresa', tex); s_ = -1; guarda_ = (guarda(l), l.matrix_world.copy()); f.ult = guarda_
        else: s_ = t - CAE199; k = entra(s_, -.01, .16, 2); mezcla(l, f.ult[0], h1, k); m = funde(f.ult[1], m1, k); m.translation.z += .035 * max(0, sen(pi * c01((s_ - .16) / .16))); l.matrix_world = m; L.cara_l('apagado', tex); s_ -= .13
        bpy.context.view_layer.update(); c = l.matrix_world @ l.pose.bones['cabeza'].head; sopla(N, s_, (c.x, c.y, .03), .95, .52, 5); salta(B, s_, (c.x, c.y)); a = 9 * math.exp(-max(0, s_) * 5) * sen(s_ * 26) * (s_ >= 0) + 1.2 * sen(t * 3)
        for o in fl: P_ = Vector((.04, -1.45, 0)); o.matrix_world = Matrix.Translation(P_) @ Matrix.Rotation(rad(a), 4, 'Y') @ Matrix.Translation(-P_)
        z = sua(t, 0, CAE199); y = sale(t, CAE199 + .05, d, 2); s = .05 * math.exp(-max(0, s_) * 8) * (s_ >= 0); camara(cam, mz(mz((-.30, -3.7, .56), (-.18, -3.15, .50), z), (-.22, -3.15, .42), y), mz(mz((.10, 0, .62), (.04, 0, .60), z), (.0, 0, .36 + s * cos(t * 80)), y), 34, 3 - 5 * z)
    return f


# ---------- g5: seis ----------
def s5(act): S._patio(FL); S.humano(act, (.80, .30), 0, ARR2, 'dolor', piso=False); nube(12, (190, 216, 214), .26, 1, .75); briznas(); S.gotas(); return (0, -5, 1), (0, 0, 1), 34


def g5(sc, cam, r, d, tex):
    p = r['p']; A = Planta(p, ARR2, ABA2, (.80, .30), -52, ('d1a.L', 'd1a.R'), 'pie.L'); h1, m1 = tirado(p, con(S.TIRADO, rot={'cabeza': ((0, 0, 1), 72)}), -52, (.80, .30)); N, B, G = (sorted(obs(q), key=lambda o: o.name) for q in ('pol1_', 'bz', 'gota')); g = np.random.default_rng(4); I = [(g.uniform(0, 1), g.uniform(-1, 1), g.uniform(.5, 1.3)) for _ in G]
    ch = [o for o in p.children if o.name.startswith(('suela.L', 'tira.L'))]; c0 = np.mean([v.co for v in ch[0].data.vertices], 0) if ch else None; suelta = []
    def f(t):
        if t < CAE6: k = .55 + .45 * sen(t * 9) * (1 - c01(t / CAE6)) if t < .2 else 1 - .80 * sua(t, .12, .66) + .2 * entra(t, .66, CAE6, 2); A(k, .014 * sen(t * 78) * sua(t, 0, .3)); P.set_face('dolor', tex); s = -1; f.ult = (guarda(p), p.matrix_world.copy())
        else: s = t - CAE6; k = entra(s, -.01, .15, 2); mezcla(p, f.ult[0], h1, k); m = funde(f.ult[1], m1, k); m.translation.z += .05 * max(0, sen(pi * c01((s - .15) / .17))); p.matrix_world = m; P.set_face('susto' if s < .12 else 'cansado', tex); s -= .12
        gira(p, 'cola1', (0, 0, 1), 9 * sen(t * 13)); bpy.context.view_layer.update(); c = p.matrix_world @ p.pose.bones['pecho'].head; sopla(N, s, (c.x, c.y, .03), 1.1, .5, 5); salta(B, s, (c.x, c.y)); h = A.cabeza()
        for o, (f0, vx, vz) in zip(G, I): u = (f0 + t * 2) % 1; o.hide_render = s >= 0; o.location = h + Vector((vx * (.15 + .5 * u), -.25 - .3 * u, .16 + vz * u * .5 - 1.1 * u * u)); o.scale = (.6,) * 3; o.rotation_euler = (0, u * 5, 0)
        if s >= 0 and ch:
            if not suelta:
                suelta.append(p.matrix_world @ p.pose.bones['pie.L'].tail)
                for o in ch: [o.modifiers.remove(m_) for m_ in list(o.modifiers) if m_.type == 'ARMATURE']; o.parent = None
            q0 = suelta[0]; q = Vector((q0.x - 2.5 * s, q0.y - 2.2 * s, max(.05, q0.z + 4.3 * s - 5.6 * s * s)))
            for o in ch: o.matrix_world = Matrix.Translation(q) @ Matrix.Rotation(rad(700 * s), 4, (.8, .3, .2)) @ Matrix.Translation(-Vector(c0))
        z = sua(t, 0, CAE6); y = rebote(t, CAE6 + .04, CAE6 + .32, 1); w = .05 * math.exp(-max(0, s) * 8) * (s >= 0); camara(cam, mz(mz((-.95, -2.9, .50), (-.85, -2.45, .46), z), (-.35, -4.6, 1.15), y), mz(h * .75 + Vector((.0, 0, .10)) if s < 0 else (-.02, 0, .42), (.0, 0, .55 + w * cos(t * 80)), y), 34, -6 * (1 - y) + 3 * y)
    return f


# ---------- g6: el pulgar ----------
OK_ = con(S.TIRADO, D(brazo_L=(.42, -.02, -.9), antebrazo_L=(.2, -.05, -1), mano_L=(.1, 0, -1), brazo_R=(-.42, .02, .85), antebrazo_R=(-.10, .97, .30), mano_R=(.55, .15, .75)), {'cabeza': [((0, 0, 1), -14), ((1, 0, 0), -62)], 'pecho': ((1, 0, 0), -5)}, curl=(.3, 1))
ANTES = con(S.TIRADO, D(brazo_L=(.42, -.02, -.9), antebrazo_L=(.2, -.05, -1), mano_L=(.1, 0, -1), brazo_R=(-.8, -.05, .6), antebrazo_R=(.1, -.05, 1)), {'cabeza': [((0, 0, 1), -40), ((1, 0, 0), -26)]})
def s6(act):
    S._patio(FL); S.lee((.25, 1.0), 0, ANTES, 'apagado', tipo='lee_vendado', piso=False); h = S.humano(act, (1.55, 3.0), 0, con(S.TIRADO, rot={'cabeza': ((0, 0, 1), -72)}), 'cansado', piso=False); S.acuesta(h, 90, -62); m = luz('brillo_d', (255, 255, 255)); V = [(.0, 0, 1), (.10, 0, .10), (1, 0, 0), (.10, 0, -.10), (0, 0, -1), (-.10, 0, -.10), (-1, 0, 0), (-.10, 0, .10)]; objeto('ting', V, [tuple(range(8))], m, th=0, fuera=False); halo('ting_h', (0, 0, 0), 1, (255, 250, 210), .9); return (0, -5, 1), (0, 0, 1), 34


def g6(sc, cam, r, d, tex):
    l = r['l']; p = r['p']; g_ = -8; a, m0 = tirado(l, ANTES, g_, (.25, 1.0)); b, m1 = tirado(l, pulgar(l, OK_, 'R', (0, 1, 0)), g_, (.25, 1.0)); K = bpy.data.objects; pec = p.pose.bones['pecho']
    def f(t):
        k = rebote(t, .22, .50, 1.6); mezcla(l, a, b, k); l.matrix_world = funde(m0, m1, c01(k)); L.cara_l('apagado' if t < .24 else 'guino', tex); e = 1 + .02 * sen(t * 7); pec.scale = (e, e, e); bpy.context.view_layer.update(); B = l.pose.bones['cabeza']; h = l.matrix_world @ B.head.lerp(B.tail, .45); boca = l.matrix_world @ (B.matrix @ B.bone.matrix_local.inverted() @ Vector((.030, -.150, 1.522))); s = t - .66; q = max(0, sen(pi * c01(s / .55)))
        z = sale(t, .1, 1.0, 2); c = Vector(mz((-.42, -2.7, .42), (-.36, -2.15, .36), z)); v = (c - boca).normalized(); o = K['ting']; o.hide_render = K['ting_h'].hide_render = not 0 < s < .55; o.location = boca + v * .10; o.scale = (.085 * q + .001,) * 3; o.rotation_euler = (0, rad(60 * s), 0); K['ting_h'].location = boca + v * .08; K['ting_h'].scale = (.055 * q + .001,) * 3
        camara(cam, tuple(c), tuple(mz(h + Vector((-.06, 0, .12)), h + Vector((-.13, 0, .10)), z)), 34, 5 - 7 * z)
    return f


ARMA = {f'g{i}': (globals()[f's{i}'], globals()[f'g{i}']) for i in range(1, 7)}

if __name__ == '__main__':
    out, n = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: int(a[a.index(k) + 1]) if k in a else d; H = op('--res', 1920); caras = os.path.join(out, 'caras_' + n); os.makedirs(caras, exist_ok=True)
    u0, u1 = PLANOS[n]; total = round((u1 - u0) * FPS); de, ha, paso = op('--de', 0), min(op('--a', total), total), op('--paso', 1); t = time.time()
    sc, cam = S.monta(ARMA[n][0], caras); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; sc.cycles.samples = op('--muestras', 8); sc.render.threads_mode = 'FIXED'; sc.render.threads = op('--hilos', 1)
    rigs = {q: bpy.data.objects[x] for q, x in sc['rigs'].items()}
    if S.EXTRA: rigs['l'] = S.EXTRA[0]
    f = ARMA[n][1](sc, cam, rigs, u1 - u0, S.TEX)
    for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers]
    sc.cycles.use_light_tree = False; [setattr(m.cycles, 'emission_sampling', 'NONE') for m in bpy.data.materials]          # todo es color plano
    t1 = time.time()
    for i in range(ha):                                     # se recorre todo: hay estados que dependen del dibujo anterior
        ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png'); f(i / FPS)
        if i < de or (i - de) % paso or (os.path.exists(ruta) and '--sigue' in a): continue
        sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta)
    print(n, ha - de, 'dibujos; arma', round(t1 - t, 1), 's; total', round(time.time() - t, 1), 's', flush=True)
