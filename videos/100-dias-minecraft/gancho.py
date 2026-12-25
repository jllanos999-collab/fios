"""Gancho animado: python gancho.py SALIDA plano [--res ALTO] [--de N] [--a N] [--paso N] [--muestras N] [--hilos N] [--sigue]
Planos: g1 las seis torres, g2 el bloque, g3 el valiente, g4 la dragona, g5 el arrepentido. 30 dibujos por segundo."""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
import importlib.util
from bloques import *
_s = importlib.util.spec_from_file_location('esc_mc', os.path.join(AQUI, 'escenarios.py')); X = importlib.util.module_from_spec(_s); _s.loader.exec_module(X)
import hoja
from decorado import halo, ambiente
from planos import con, capta, mezcla, camara, mz, sua, sale, entra, rebote, pone, obs, esconde, espejo
E = X.E; D = X.D; sen, cos, pi = math.sin, math.cos, math.pi

FPS = 30
PLANOS = dict(g1=(0, 3.0), g2=(3.0, 5.4), g3=(5.4, 6.8), g4=(6.8, 8.6), g5=(8.6, 10.1))          # segundos en el video
CAEN = (.62, .80, .98, 1.18, 1.36, 1.62); GUARDA_ = 1.98; RESBALA = 1.52; RUGE = .72; ROMPE = .42      # en segundos del plano
amort = lambda t, a, k=14, w=38: 0 if t < a else math.exp(-(t - a) * k) * cos((t - a) * w)


def prado(semilla=4):
    ambiente((206, 226, 240), 14, 80, (104, 100, 166), (200, 190, 214), 10, (255, 252, 244)); X.cielo([(0, (56, 124, 214)), (.55, (138, 200, 244)), (.75, (230, 240, 236)), (1, (230, 240, 236))]); A = Atlas(); C = bloque({}, (-9, -6, -1), (10, 9, 0), 'pasto'); X.colinas(C, semilla, 10, 36, 5); arbol(C, -7, 7, 5); arbol(C, 6, 9, 6); voxeles(A, 'mundo', C); return A


def polvo(n, col, r, sem=1, a=.8): return [halo(f'pol{sem}_{i}', (0, 0, 0), r * k, col, a) for i, k in enumerate(np.random.default_rng(sem).uniform(.6, 1.3, n))]


def sopla(L, t, c, v=1.2, d=.5, sem=1):
    """Nube que sale de c en el segundo 0 y se apaga en d."""
    g = np.random.default_rng(sem)
    for o in L: a, w, h = g.uniform(0, 2 * pi), g.uniform(.4, 1), g.uniform(.05, .5); u = t / d; o.hide_render = not 0 <= u < 1; k = 1 - (1 - min(1, max(0, u)))**2.5; o.location = (c[0] + v * w * k * cos(a), c[1] + .3 * v * w * k * sen(a), c[2] + h * k); o.scale = ((.35 + .9 * k) * (1 - min(1, max(0, u))**3),) * 3


def en_mano(o, rig, R, q='R', dz=0): c, d = E.en_mano(rig, q); o.location = tuple(c + [0, 0, dz]); o.rotation_euler = [rad(a) for a in R]


def aletea(r, t, w=7.5, a=26, b=30, boca=8, baja=0):
    """Mueve alas, mandibula, cabeza y cola; devuelve cuanto sube el cuerpo."""
    k = sen(t * w); q = bpy.data.objects
    for s in (-1, 1): q[f'dr_ala{s}'].rotation_euler = (rad(6 * cos(t * w)), rad(-s * (a * .55 + b * k)), 0)
    q['dr_mand'].rotation_euler = (rad(boca), 0, 0); q['dr_cab'].rotation_euler = (rad(4 * sen(t * w - 1) - boca * .18 + baja), 0, rad(3 * sen(t * 2.3)))
    for i in range(9): q[f'dr_cola{i}'].rotation_euler = (0, 0, rad(3 * i * sen(t * 3 - i * .5)))
    return -.28 * k


# ---------- g1: seis torres, a la bolsa ----------
def s1(act):
    A = prado(); r, _ = steve(A, (0, 0), -6, ((178, 0), (-6, 8)), (0, 0), (0, 0), sonrie=True); c = Vector((-.05, 0, 2.04)); G = vacio('pila', c); m, m2 = M('puddle', (150, 104, 82)), M('puddle2', (176, 126, 98)); oro = M('charola', (248, 206, 70)); h = 1.42; k = 0
    G2 = vacio('nivel', -c, G); cuelga([caja('charola0', (c.x, 0, c.z + .03), (2.9, .8, .06), oro, .01)], G2)
    for f, xs in enumerate(((-.9, 0, .9), (-.45, .45), (0,))):
        for x in xs: e = vacio(f'cae{k}', -c, G); O = torre_eiffel(f'eif{k}', (c.x + x, 0, c.z + .06 + f * h), h - .05, m2 if k % 2 else m); O += [caja(f'charola_{k}', (c.x + x, 0, c.z + .03 + f * h), (1.02, .7, .05), oro, .01)] if f else []; cuelga(O, e); k += 1
    polvo(10, (255, 246, 226), .30, 1); polvo(8, (255, 236, 150), .16, 2, .95); return (0, -5, 1.7), (0, 0, 1.7), 34


def g1(sc, cam, r, d, tex):
    O = bpy.data.objects; S = O['steve']; br, bi, cab, G = O['steve_brazo_d'], O['steve_brazo_i'], O['steve_cabeza'], O['pila']; c = G.location.copy(); P1, P2 = sorted(obs('pol1_'), key=lambda o: o.name), sorted(obs('pol2_'), key=lambda o: o.name); H = lambda a: Vector((-6 * PX, -10.5 * PX * sen(rad(a)), 22 * PX - 10.5 * PX * cos(rad(a))))
    def f(t):
        g = sum(amort(t, a) for a in CAEN); S.scale = (1 + .035 * g, 1 + .035 * g, 1 - .06 * g); k = sua(t, GUARDA_ + .06, GUARDA_ + .52); a = 178 + (32 - 178) * k - 10 * rebote(t, GUARDA_ + .54, GUARDA_ + .7) * (t > GUARDA_ + .54); br.rotation_euler = (rad(-a), 0, 0); bi.rotation_euler = (rad(6 - 4 * sen(t * 5)), rad(-8), 0)
        cab.rotation_euler = (rad(-20 * sua(t, .45, .75) + 20 * sua(t, 1.8, 2.0) + 14 * sua(t, 2.1, 2.4) - 12 * rebote(t, 2.62, 2.8) * (t > 2.62)), 0, rad(10 * sen(t * 2.2) * (1 - k) + 12 * sua(t, 2.6, 2.8)))
        for i, q in enumerate(CAEN): e = O[f'cae{i}']; e.location = Vector(-c) + Vector((0, 0, 7 * (1 - entra(t, q - .20, q, 2)))); esconde(list(e.children), t < q - .20 or t > GUARDA_ + .52)
        z = max(.02, 1 - .98 * sale(t, GUARDA_, GUARDA_ + .52, 1.5)); G.scale = (z,) * 3; G.location = mz(c + Vector((0, 0, -.05 * g)), S.matrix_basis @ H(a) + Vector((0, -.05, 0)), k); G.rotation_euler = (0, 0, rad(200 * k)); esconde(list(O['nivel'].children), t > GUARDA_ + .52)
        q = max([x for x in CAEN if x <= t], default=-9); i = CAEN.index(q) if q in CAEN else 0; sopla(P1, t - q, ((-.95, -.05, .85, -.5, .4, -.05)[i], -.4, 2.12 + (0, 0, 0, 1.42, 1.42, 2.84)[i]), .7, .32, i + 3); sopla(P2, t - GUARDA_ - .52, (-.35, -.35, .95), .5, .34, 9)
        w = sale(t, .10, 1.45, 2.4); v = sua(t, 2.06, 2.62); s = .05 * g; camara(cam, mz(mz((-.75, -3.0, 1.25), (.35, -12.2, 1.25), w), (-.45, -4.6, 1.45), v), mz(mz((0, 0, 1.72 + s), (-.03, 0, 3.05 + s), w), (-.05, 0, 1.32), v), 34, -7 * (1 - w) + 3 * v)
    return f


# ---------- g2: ni un bloque ----------
CAIDO = dict(dirs=D(brazo_L=(.55, -.5, 1), brazo_R=(-.55, -.5, 1), antebrazo_L=(.2, -.3, 1), antebrazo_R=(-.2, -.3, 1), mano_L=(.1, -.2, 1), mano_R=(-.1, -.2, 1), muslo_L=(.22, .02, -1), pierna_L=(.08, .25, -1), muslo_R=(-.22, .02, -1), pierna_R=(-.08, .9, -.7)), rot={'pecho': ((1, 0, 0), -14), 'cabeza': [((0, 0, 1), -52), ((1, 0, 0), -24)]}, curl=(.1, .1))


def s2(act):
    A = prado(); voxeles(A, 'bloque_oro', {(0, 0, 0): 'oro'}, 1., (.98, -.5, 0)); steve(A, (-1.42, 2.4), 20, ((92, 6), (-4, 8)), (0, 0), (0, 0)); m = M('puddle', (150, 104, 82)); G = vacio('llavero', (0, 0, 0)); cuelga(torre_eiffel('mini', (0, 0, 0), .85, m), G); act('p', (.4, 0), 82, X.EMPUJA, 'dolor'); polvo(12, (236, 226, 190), .24, 1); a = luz('sudor', (140, 214, 255)); [objeto(f'gota{i}', [(-.026, 0, -.026), (.026, 0, -.026), (.026, 0, .026), (-.026, 0, .026)], [(0, 1, 2, 3)], a, th=0) for i in range(8)]; return (0, -5, 1), (0, 0, 1), 34


def g2(sc, cam, r, d, tex):
    p = r['p']; O = bpy.data.objects; B0 = con(X.EMPUJA, D(brazo_L=(.22, -1, -.80), brazo_R=(-.22, -1, -.80), antebrazo_L=(.02, -1, -.36), antebrazo_R=(-.02, -1, -.36)), {'torso': ((1, 0, 0), 26), 'pecho': ((1, 0, 0), 16), 'cabeza': [((0, 0, 1), -24), ((1, 0, 0), -14)]}); a = capta(p, B0); m = espejo(X.EMPUJA)['dirs']; b = capta(p, con(B0, {k: v for k, v in m.items() if k[:3] in ('mus', 'pie')})); c = capta(p, CAIDO); L = sorted(obs('pol1_'), key=lambda o: o.name); gt = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(3); I = [(g.uniform(0, 1), g.uniform(-1.6, -.5), g.uniform(-.6, .2), g.uniform(1.1, 2.1)) for _ in gt]
    def f(t):
        RS = RESBALA; w = .5 - .5 * cos(2 * pi * (1.4 * t + 2.6 * t * t)); k = entra(t, RS, RS + .26, 1.8); P.set_face('dolor' if t < RS else 'susto' if t < RS + .5 else 'cansado', tex); mezcla(p, a, b, w * sua(t, .1, .5)) if t < RS else mezcla(p, a, c, min(1, k * 1.4)); tr = .012 * sen(t * 95) * (t < RS)
        hop = .10 * max(0, sen(pi * min(1, max(0, (t - RS - .26) / .16)))); p.matrix_world = Matrix.Translation((.19 + tr - .10 * sua(t, 0, RS) - .86 * k, -.02, .02 + .15 * k + hop)) @ Matrix.Rotation(rad(82), 4, 'Z') @ Matrix.Rotation(rad(84 * k), 4, 'X')
        O['steve_cabeza'].rotation_euler = (rad(4 + 10 * sua(t, RS + .3, RS + .5)), 0, rad(18 * sen((t - RS - .3) * 13) * sua(t, RS + .35, RS + .5) + 14 * (1 - sua(t, RS + .3, RS + .45)))); G = O['llavero']; q = O['steve_brazo_d'].matrix_world @ Vector((0, 0, -11.5 * PX)); G.location = q + Vector((0, 0, .10 + .30 * abs(sen(t * 5)))); G.rotation_euler = (0, 0, t * 5)
        for o, (f0, vx, vy, vz) in zip(gt, I): u = (f0 + t * 1.9) % 1; o.hide_render = t > RS or t < .15; o.location = (.52 + vx * u * .55, -.25 + vy * u, 1.62 + vz * u * .5 - 1.3 * u * u); o.rotation_euler = (0, u * 4, 0)
        sopla(L, t - RS - .24, (.45, -.3, .08), 1.3, .55, 5); z = sua(t, RS - .1, RS + .35); s = .05 * amort(t, RS + .26, 9, 45); camara(cam, mz(mz((2.35, -4.3, 1.45), (2.15, -3.7, 1.5), sua(t, 0, RS)), (1.75, -6.1, 1.6), z), mz(mz((.62, 0, 1.12), (.60, 0, 1.20), sua(t, 0, RS)), (.22, 0, .90 + s), z), 34, 4 - 7 * z)
    return f


# ---------- g3: el valiente ----------
VALIENTE = con(E.HOMBRO, D(brazo_R=(-.75, -.25, .65), antebrazo_R=(-.10, -.25, 1), mano_R=(-.05, -.3, 1)), {'cabeza': [((0, 0, 1), 6), ((1, 0, 0), 5)], 'pecho': ((1, 0, 0), -6)}, curl=(.6, 1))


def s3(act):
    C = X._fin(); A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 9), 13, (150, 84, 214), .55); dragona(A, (0, 0, 0), 0, .15); alto(A, (2.6, 6), -10); alto(A, (-3.0, 8), 12, name='alto2'); item(A, 'espada_m', ESPADA, 'madera', .066); act('p', (0, 0), 6, VALIENTE, 'feliz'); return (0, -5, 1), (0, 0, 1), 34


def g3(sc, cam, r, d, tex):
    p = r['p']; O = bpy.data.objects; a = capta(p, con(VALIENTE, D(brazo_R=(-.45, -.55, -.75), antebrazo_R=(.1, -.8, .6)))); b = capta(p, VALIENTE); e = O['espada_m']; R = O['dragona']
    def f(t):
        P.set_face('decidido' if t < .32 else 'feliz', tex); mezcla(p, a, b, rebote(t, .12, .36, 2)); pone(p, 0, 0, 0, 6 + 2 * sen(t * 6)); bpy.context.view_layer.update(); en_mano(e, p, (0, -45 + 10 * sen(t * 9), 0)); k = t / d; hz = aletea(R, t + .3, 7); R.location = (-7.5 + 14.5 * k, 16 - 2 * k, 7.6 - .9 * sen(pi * k) + hz); R.rotation_euler = (0, rad(10), rad(82)); z = sale(t, 0, d, 2); camara(cam, mz((.35, -5.0, .95), (.10, -3.7, 1.15), z), mz((-.05, 0, 1.78), (-.08, 0, 1.80), z), 34, -5 + 3 * k)
    return f


# ---------- g4: la dragona ----------
def s4(act):
    C = X._fin(); A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 9), 13, (150, 84, 214), .6); dragona(A, (0, 0, 0), 0, .19); r, e = steve(A, (-.95, 0), 172, ((60, 10), (4, 8)), (10, -10), (0, -10)); en_puno(A, e, ESPADA, 'diamante'); item(A, 'espada_m', ESPADA, 'madera', .066); act('p', (.85, 0), 176, VALIENTE, 'susto'); polvo(14, (196, 176, 226), .34, 1, .38); return (0, -8, 1), (0, 0, 2.6), 32


def g4(sc, cam, r, d, tex):
    p = r['p']; O = bpy.data.objects; a = capta(p, VALIENTE); b = capta(p, con(X.MIEDO, D(brazo_R=(-.55, -.45, .15), antebrazo_R=(.3, -.5, 1)), curl=(.1, 1))); R = O['dragona']; e = O['espada_m']; L = sorted(obs('pol1_'), key=lambda o: o.name)
    def f(t):
        k = sale(t, 0, RUGE, 2.2); u = sua(t, RUGE - .12, RUGE + .06); v = u * (1 - .25 * sua(t, d - .3, d)); hz = aletea(R, t, 9 - 3 * k, 30, 34 - 14 * u, 6 + 40 * v, 30); tr = .05 * u * sen(t * 80); R.location = (2.4 * (1 - k) + tr, 24 - 17.6 * k - 1.0 * sua(t, RUGE, d), 9.5 - 5.5 * k + hz * .6); R.rotation_euler = (rad(-16 * (1 - k) + 8 * u), rad(-16 * (1 - k)), rad(-10 * (1 - k)))
        P.set_face('susto', tex); mezcla(p, a, b, rebote(t, RUGE + .02, RUGE + .2)); q = u * .02 * sen(t * 70); pone(p, .85 + q, -.25 * sale(t, RUGE, RUGE + .5), 0, 176); bpy.context.view_layer.update(); en_mano(e, p, (0, -45 + 6 * sen(t * 60) * u, 0)); O['steve_brazo_d'].rotation_euler = (rad(-60 - 95 * rebote(t, RUGE + .3, RUGE + .5)), rad(10), 0)
        for i, o in enumerate(L): x = (i * .618) % 1; w = (t - RUGE) * (1.4 + x) - x * .3; o.hide_render = not 0 < w < 1; o.location = ((x * 2 - 1) * 2.4 * (.4 + w), 4 - 9 * w, .25 + .5 * ((i * .37) % 1)); o.scale = (.4 + max(0, w),) * 3
        z = sale(t, 0, d, 2); s = .07 * u * math.exp(-max(0, t - RUGE) * 2.2); camara(cam, mz((.9, -8.6, .55), (.1, -7.2, .7), z), (s * sen(t * 77), 0, 2.75 + s * sen(t * 91)), 30, 6 * (1 - z) + 25 * s * sen(t * 60))
    return f


# ---------- g5: el arrepentido ----------
def s5(act):
    C = X._fin(); A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 6), 13, (150, 84, 214), .6); dragona(A, (0, 0, 0), 0, .17); steve(A, (-.80, .7), 0, ((0, 6), (0, 6)), (0, 0), (0, 0)); nada = '.' * 10
    item(A, 'mango', [q if i > 4 else nada for i, q in enumerate(ESPADA)], 'madera', .066); item(A, 'hoja_e', [q if i <= 4 else nada for i, q in enumerate(ESPADA)], 'madera', .066); act('p', (.18, 0), 0, VALIENTE, 'feliz'); halo('vaho', (0, 0, 0), .8, (214, 196, 236), .42); return (0, -5, 1), (0, 0, 1), 34


def g5(sc, cam, r, d, tex):
    p = r['p']; O = bpy.data.objects; a = capta(p, con(VALIENTE, rot={'cabeza': ((0, 0, 1), 0)})); b = capta(p, con(X.MIEDO, rot={'cabeza': [((0, 0, 1), 0), ((1, 0, 0), 6)], 'pecho': ((1, 0, 0), 4)})); R = O['dragona']; m, h = O['mango'], O['hoja_e']; S = O['steve']; V = O['vaho']; q0 = []
    def f(t):
        hz = aletea(R, t, 3.2, 20, 12, 4 + 16 * sua(t, .75, 1.0), 20); R.location = (.05, 6.2 - 1.0 * sua(t, 0, d), 2.0 + .25 * hz); P.set_face('feliz' if t < ROMPE + .22 else 'susto', tex); mezcla(p, a, b, rebote(t, ROMPE + .42, ROMPE + .60)); tr = .010 * sen(t * 85) * (t > ROMPE + .4); pone(p, .26 + tr, 0, 0, 0); bpy.context.view_layer.update(); en_mano(m, p, (0, -45, 0)); esconde(list(m.children), t > ROMPE + .45)
        c, _ = E.en_mano(p); T = t - ROMPE
        if T < 0: h.location = tuple(c); h.rotation_euler = (0, rad(-45), 0)
        else: q0 or q0.append(c.copy()); h.location = tuple(q0[0] + [-.55 * T, -.25 * T, 1.0 * T - 5.2 * T * T]); h.rotation_euler = (rad(120 * T), rad(-45 - 420 * T), 0)
        w = sua(t, .55, 1.35); an = 0 < w < 1; S.location = (-.80 - 1.8 * w, .7, .04 * abs(sen(t * 14)) * an); S.rotation_euler = (0, 0, rad(-80 * sua(t, .45, .62)))
        for n, s in (('d', 1), ('i', -1)): O['steve_pierna_' + n].rotation_euler = (rad(s * 32 * sen(t * 14) * an), 0, 0)
        O['steve_cabeza'].rotation_euler = (0, 0, rad(60 * sua(t, .5, .7))); u = (t - .85) / .55; V.hide_render = not 0 < u < 1; V.location = (.1, 2.6 - 2 * max(0, u), 2.15 - .3 * max(0, u)); V.scale = (.5 + 1.2 * max(0, u),) * 3
        z = sua(t, 0, .4); y = rebote(t, ROMPE + .40, ROMPE + .62, 1); camara(cam, mz(mz((-.35, -4.5, 1.25), (-.2, -4.2, 1.3), z), (.18, -3.1, 1.45), y), mz((-.05, 0, 1.75), (.20, 0, 1.82), y), 34, 3 - 6 * y)
    return f


# De espaldas la cola se ve de canto y se lee mal: en estos planos va de lado y coleando (grados; + = a la derecha de la imagen).
COLA = {'g4': 58, 'd_64': 58, 'd_capa': -58, 'c_mansion': 80, 'f_fin': 58, 'g_choza': 58}
def colea(p, t, g):
    for b, sube, gira_ in (('cola1', 16, g + 9 * sen(t * 6)), ('cola2', 0, .45 * g + 12 * sen(t * 6 - .9))):
        R = p.data.bones[b].matrix_local.to_3x3(); q = Matrix.Rotation(rad(gira_), 3, 'Z') @ Matrix.Rotation(rad(sube), 3, 'X'); pb = p.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (R.inverted() @ q @ R).to_quaternion()


ARMA = dict(g1=(s1, g1), g2=(s2, g2), g3=(s3, g3), g4=(s4, g4), g5=(s5, g5))

if __name__ == '__main__':
    out, n = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: int(a[a.index(k) + 1]) if k in a else d; H = op('--res', 1920); caras = os.path.join(out, 'caras'); os.makedirs(caras, exist_ok=True)
    u0, u1 = PLANOS[n]; total = round((u1 - u0) * FPS); de, ha, paso_ = op('--de', 0), min(op('--a', total), total), op('--paso', 1); t = time.time()
    sc, cam = E.monta(ARMA[n][0], caras); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; sc.cycles.samples = op('--muestras', 8); sc.render.threads_mode = 'FIXED'; sc.render.threads = op('--hilos', 1)
    for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers]
    rigs = {q: bpy.data.objects[x] for q, x in sc['rigs'].items()}; f = ARMA[n][1](sc, cam, rigs, u1 - u0, caras); t1 = time.time()
    for i in range(ha):
        ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png'); f(i / FPS); n in COLA and colea(rigs['p'], i / FPS, COLA[n])          # se recorre todo: hay estados que dependen del dibujo anterior
        if i < de or (i - de) % paso_ or (os.path.exists(ruta) and '--sigue' in a): continue
        sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta)
    print(n, ha - de, 'dibujos; arma', round(t1 - t, 1), 's; total', round(time.time() - t, 1), 's', flush=True)
