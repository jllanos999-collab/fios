"""Planos del cuerpo del video: python planos.py SALIDA plano [--res ALTO] [--de N] [--a N] [--paso N] [--muestras N] [--hilos N]"""
import sys, os, math, time, json
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personaje as P, jonathan as J, hoja, escenarios as E, tiempo as TT
from escenarios import D, SENTADO, YESO, ROTO, FLOTA, CAMINA, BOXEO, GUARDIA, FLUYE, GRULLA, HOMBRO, BRINDA
from decorado import *
from animacion import c01, sua, sale, entra, rebote, mz, guarda, capta, mezcla, gira, camara, obs, esconde

sen, cos, pi = math.sin, math.cos, math.pi
def con(b, dirs=None, rot=None, **k): return {**b, 'dirs': {**b.get('dirs', {}), **(dirs or {})}, 'rot': {**b.get('rot', {}), **(rot or {})}, **k}
def espejo(p):
    """La misma pose del otro lado."""
    q = lambda n: n[:-1] + {'L': 'R', 'R': 'L'}[n[-1]] if n[-2:] in ('.L', '.R') else n; r = {}
    for n, v in p.get('rot', {}).items(): r[q(n)] = [((e[0], -e[1], -e[2]), g) for e, g in (v if isinstance(v, list) else [v])]
    return {**p, 'dirs': {q(n): (-v[0], v[1], v[2]) for n, v in p['dirs'].items()}, 'rot': r, 'curl': tuple(p.get('curl', (.25, .25)))[::-1]}


def pj(r, p):
    p = J.apoya(r, p) if not p.get('root') else p; P.pose(r, **p); P.pose(r, **J.hombreras(r, p))


def manos(rig, pose, dest, mod=P):
    """Cinematica inversa de brazos en ejes del personaje: dest = {'L': (punto, codo)}."""
    P.pose(rig, **pose); p = con(pose); A, B = np.linalg.norm(mod.EL - mod.SH), np.linalg.norm(mod.WR - mod.EL)
    for q, (m, polo) in dest.items(): dos(rig, p, f'brazo.{q}', f'antebrazo.{q}', A, B, m, polo)
    P.pose(rig, **p); return p


def dos(rig, p, h1, h2, A, B, m, polo):
    o = np.array(rig.pose.bones[h1].head); w = np.array(m, float) - o; d = min(np.linalg.norm(w), (A + B) * .999); w /= np.linalg.norm(w); k = (A * A - B * B + d * d) / (2 * d); n = np.array(polo, float); n -= (n @ w) * w; n /= np.linalg.norm(n); c = o + w * k + n * math.sqrt(max(A * A - k * k, 0)); p['dirs'][h1] = tuple(c - o); p['dirs'][h2] = tuple(o + w * d - c)


def paso(ph, a=.42):
    """Ciclo de caminar."""
    d = {}
    for q, f, s in (('L', ph, 1), ('R', ph + pi, -1)): u = sen(f); d.update({f'muslo.{q}': (.07 * s, -a * u - .05, -1), f'pierna.{q}': (.03 * s, -a * u + .85 * a * 2 * max(0, cos(f)) + .05, -1), f'brazo.{q}': (.30 * s, .85 * a * u, -1), f'antebrazo.{q}': (.08 * s, .75 * a * u - .35, -1), f'mano.{q}': (.02 * s, .6 * a * u - .4, -1)})
    return dict(dirs=d, curl=(.4, .4))


def grupo(objs):
    e = bpy.data.objects.new('grupo', None); bpy.context.collection.objects.link(e)
    for o in objs: o.parent = e
    return e


def eje(p, z, giro=0): q = Vector((0, 0, 1)).rotation_difference(Vector(z)); return Matrix.Translation(Vector(p)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(giro), 4, 'Z')
def nada(*rigs): [esconde([o for o in r.children]) for r in rigs]
def tras(cam, t, d, a, b, qa, qb, lente=34, ladeo=(0, 0), suave=True): k = sua(t, 0, d) if suave else sale(t, 0, d); camara(cam, mz(a, b, k), mz(qa, qb, k), lente, ladeo[0] + (ladeo[1] - ladeo[0]) * k)
def pone(rig, x, y, z=0, g=0): rig.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(g), 4, 'Z')
def mirar(g, a=0): return {'cabeza': [((0, 0, 1), g), ((1, 0, 0), a)]}


def particulas(n, col, r, a=.95, seed=1): return [halo(f'part{seed}_{i}', (0, 0, 0), r * k, col, a) for i, k in enumerate(np.random.default_rng(seed).uniform(.5, 1.2, n))]


# ================= semana 1 =================
def s_inhala(act):
    E._campo((1.3, 4.6)); act('j', (0, 0), 0, 'FIRME', 'calma'); particulas(34, (255, 226, 110), .055); halo('aura', (0, .5, 1.25), 1.6, (255, 230, 130), .75); return (0, -5, 1), (0, 0, 1.6), 34


def inhala(sc, cam, r, d, tex):
    j = r['j']; a = capta(j, 'FIRME', True); b = capta(j, dict(dirs=D(brazo_L=(.85, .10, -.75), brazo_R=(-.85, .10, -.75), antebrazo_L=(.75, -.55, -.10), antebrazo_R=(-.75, -.55, -.10), mano_L=(.7, -.7, .3), mano_R=(-.7, -.7, .3)), rot={'pecho': ((1, 0, 0), -7), 'cabeza': ((1, 0, 0), -9)}, curl=(.12, .12)), True); pa = sorted(obs('part1_'), key=lambda o: o.name); g = np.random.default_rng(3); I = [(g.uniform(0, 2 * pi), g.uniform(1.0, 2.0), g.uniform(-.9, .9), g.uniform(0, 1)) for _ in pa]; t1 = TT.cu('a1', 'Jonathan') - TT.PLANOS['inhala'][0]; au = bpy.data.objects['aura']
    for n in ('cuello', 'hombro.L', 'hombro.R'): j.data.bones[n].inherit_scale = 'NONE'
    def f(t):
        k = sua(t, .5, t1 + .9); mezcla(j, a, b, k); e = 1 + .07 * k + .012 * sen(t * 3); j.pose.bones['pecho'].scale = (e, e, e); J.set_face('calma' if t < t1 + 1.1 else 'serio', tex)
        for o, (q, R, z, f0) in zip(pa, I): u = (f0 + t * .62) % 1; v = (1 - u)**1.3; o.location = (R * v * cos(q + 3 * u), -.30 - .9 * v * abs(sen(q)), 1.86 + z * v); o.scale = (.4 + 1.1 * (1 - u) * min(1, 6 * u),) * 3; o.hide_render = t < .35
        au.scale = (max(.01, sua(t, t1, d - .4)) * (1 + .03 * sen(t * 20)),) * 3; au.location = Vector((0, .5, 1.25)) * (1 - au.scale[0]) if False else (0, 0, 0)
        tras(cam, t, d, (.5, -4.3, .95), (-.35, -2.75, 1.45), (0, 0, 1.42), (0, 0, 1.74), 34, (-3, 2))
    return f


def desmayo(sc, cam, r, d, tex):
    p = r['p']; a = capta(p, SENTADO); i = capta(p, con(SENTADO, D(brazo_L=(.8, -.2, -1), brazo_R=(-.8, -.2, -1)), {'cabeza': ((1, 0, 0), -14), 'pecho': ((1, 0, 0), -8)}, curl=(1, 1))); q = capta(p, con(SENTADO, D(brazo_L=(1, .1, .1), brazo_R=(-1, .1, .1), antebrazo_L=(1, -.2, .5), antebrazo_R=(-1, -.2, .5), pierna_L=(.1, -1, -.25), pierna_R=(-.1, -1, -.25)), {'cabeza': ((1, 0, 0), 12)}, curl=(.05, .05))); si = [(o, o.matrix_world.copy()) for o in obs('silla')]; base = p.matrix_world.copy(); AP = TT.cu('a2', 'apaga') - TT.PLANOS['desmayo'][0]; Y = TT.cu('a2', 'y', True) - TT.PLANOS['desmayo'][0]
    for n in ('cuello', 'hombro.L', 'hombro.R'): p.data.bones[n].inherit_scale = 'NONE'
    def f(t):
        v = 2 * pi * (1.6 * t + .62 * t * t); re = (.5 - .5 * cos(v)) if t < AP - .30 else 0; P.set_face('dolor' if t < AP - .30 else 'susto' if t < AP + .32 else 'cansado', tex); mezcla(p, a, i, re) if t < AP - .3 else mezcla(p, i, q, rebote(t, AP - .3, AP - .1))
        e = 1 + .20 * re; p.pose.bones['pecho'].scale = (e, e, e); an = -78 * entra(t, AP, AP + .34, 2.2) + 5 * math.exp(-(t - AP - .34) * 6) * sen((t - AP - .34) * 26) * (t > AP + .34); m = Matrix.Translation((0, .43 - .95 * sua(t, AP, AP + .40), 0)) @ Matrix.Rotation(math.radians(an), 4, 'X') @ Matrix.Translation((0, -.43, 0)); p.matrix_world = m @ base
        for o, w in si: o.matrix_world = m @ w
        k = sua(t, AP - .1, AP + .4); z = sua(t, 0, AP); camara(cam, mz(mz((-.15, -3.4, 1.35), (-.42, -2.5, 1.32), z), (-.15, -3.6, 2.75), k), mz(mz((-.52, 0, 1.18), (-.54, 0, 1.16), z), (-.45, .10, .42), k), 34, 3 * z * (1 - k))
    return f


def aparato(sc, cam, r, d, tex):
    p = r['p']; g = grupo(obs('aparato')); c = Vector((.62, -.30, .765)); base = con(SENTADO, {'mano.R': (.25, -.4, 1)}, {'cabeza': ((1, 0, 0), 3)}, curl=(.35, .8))
    for n in ('cuello', 'hombro.L', 'hombro.R'): p.data.bones[n].inherit_scale = 'NONE'
    def f(t):
        P.set_face('chill' if t % 1.9 > .15 else 'feliz', tex); re = .5 - .5 * cos(2 * pi * t / 1.25); manos(p, base, {'R': ((-.05, -.29, 1.10), (-1, .1, -.6))}); e = 1 + .10 * re; p.pose.bones['pecho'].scale = (e, e, e); bpy.context.view_layer.update(); b = p.pose.bones['cabeza']; M_ = p.matrix_world @ b.matrix @ p.data.bones['cabeza'].matrix_local.inverted(); boca = M_ @ Vector((0, -.150, 1.553)); eje_ = (M_.to_3x3() @ Vector((0, -1, -.15))).normalized()
        g.matrix_world = eje(boca, eje_) @ Matrix.Translation(-c); tras(cam, t, d, (.55, -3.1, 1.35), (.15, -2.25, 1.22), (-.45, 0, 1.12), (-.50, 0, 1.13), 34, (3, 0))
    return f


# ================= semanas 2 y 3 =================
def burbujas(x0, y0, z0, sem=5, H=3.6):
    bur = sorted(obs('bur'), key=lambda o: int(o.name[3:])); cen = [np.mean([v.co for v in o.data.vertices], 0) for o in bur]; g = np.random.default_rng(sem); I = [(g.normal() * .16, g.uniform(0, H), g.uniform(.5, 1.1), g.uniform(0, 6)) for _ in bur]
    def f(t, x=None, z=None, vivo=99):
        for i, o in enumerate(bur):
            a, h, v, q = I[i]; s = (h + v * t) % H; nace = t - s / v; p = np.array([(x0 if x is None else x) + a * (1 + s) + .05 * sen(q + t * 4), y0 - .1 * (i % 3), (z0 if z is None else z) + s]) - cen[i]; o.location = p; b = bpy.data.objects['brl' + o.name[3:]]; b.location = p; o.hide_render = b.hide_render = nace > vivo
    return f


def rayos(t): [setattr(o.location, 'x', .35 * sen(t * .9 + i * 1.7)) for i, o in enumerate(obs('rayo'))]


def fondo(sc, cam, r, d, tex):
    j = r['j']; nada(r['p']); esconde(obs('c3', 'pesa2') + [o for o in obs('txt_50') if o.matrix_world.translation.x < -.5]); a = guarda(j); bu = burbujas(.52, -.35, 1.85)
    def f(t): mezcla(j, a, a, 0); gira(j, 'pecho', (1, 0, 0), 1.6 * sen(t * 2.2)); J.set_face('calma' if t < d - 1.0 else 'serio', tex); bu(t); rayos(t); tras(cam, t, d * .92, (1.95, -1.75, .35), (-.55, -3.1, .75), (1.0, 0, .32), (.50, .2, 1.45), 34, (6, -2))
    return f


def hundido(sc, cam, r, d, tex):
    p = r['p']; nada(r['j']); esconde(obs('c1', 'c2', 'pesa0', 'pesa1', 'grillete', 'txt_80') + [o for o in obs('txt_50') if o.matrix_world.translation.x > -.5]); g = [(o, o.matrix_world.copy()) for o in obs('c3', 'pesa2', 'txt_50')]; bu = burbujas(-.60, -.45, 1.9); DE = TT.cu('b2', 'desmayas') - TT.PLANOS['hundido'][0]; PE = TT.cu('b2', 'pesas') - TT.PLANOS['hundido'][0]
    lac = dict(FLOTA, dirs={**FLOTA['dirs'], **D(brazo_L=(.7, -.25, .85), brazo_R=(-.7, -.25, .85), antebrazo_L=(.5, -.4, .9), antebrazo_R=(-.5, -.4, .9), mano_L=(.5, -.6, -.2), mano_R=(-.5, -.6, -.2), muslo_L=(.12, -.1, -1), pierna_L=(.05, .2, -1), muslo_R=(-.12, -.05, -1), pierna_R=(-.05, .25, -1))}, rot={'cabeza': [((1, 0, 0), 24), ((0, 1, 0), 14)]})
    B = capta(p, lac)
    def f(t):
        q = t * 13; K = con(FLOTA, D(muslo_L=(.2, -.35 + .5 * sen(q), -1), pierna_L=(.1, .5 + .4 * sen(q - 1), -1), muslo_R=(-.2, -.1 - .5 * sen(q), -1), pierna_R=(-.1, .5 - .4 * sen(q - 1), -1), brazo_L=(.9, -.3, .5 + .6 * sen(q * .8)), brazo_R=(-.9, -.3, .5 - .6 * sen(q * .8)))); A = capta(p, K); mezcla(p, A, B, sua(t, DE, DE + .45)); P.set_face('susto' if t < DE + .15 else 'cansado', tex)
        z = 1.75 * (1 - entra(t, .0, PE + .25, 1.5)) + .05 * math.exp(-max(0, t - PE - .25) * 5) * (t > PE + .25); p.matrix_world = Matrix.Translation((-.60 + .05 * sen(t * 1.7), -.1, .62 + z)) @ Matrix.Rotation(math.radians(20), 4, 'Z')
        for o, m in g: o.matrix_world = Matrix.Translation((0, 0, z)) @ m
        bu(t, -.60, 1.95 + z, DE + .5); rayos(t); k = sua(t, .3, PE + .4); camara(cam, mz((-.35, -4.6, 2.6), (-.35, -5.2, .75), k), mz((-.62, 0, 3.50), (-.62, 0, 1.80), k), 34, 5 * sen(t * 1.1))
    return f


def socorrista(sc, cam, r, d, tex):
    p, j = r['p'], r['j']; sx = capta(j, dict(SENTADO, root=(0, 0, -.44), curl=(.5, .5)), True); on = bpy.data.objects['on1']; PI = TT.cu('b3', 'piscina') - TT.PLANOS['socorrista'][0]
    def f(t):
        x = -.95 + .24 * t; mezcla(j, sx, sx, 0); gira(j, 'cabeza', (0, 0, 1), -16 + 9 * t / d); gira(j, 'cabeza', (1, 0, 0), 14); c = paso(t * 4.2, .30); P.pose(p, **con(CAMINA, {k: v for k, v in c['dirs'].items() if k[0] in 'mp' and not k.startswith('mano')}, {'cabeza': ((0, 0, 1), -12)})); P.set_face('decidido' if t < d - 1.1 else 'chill', tex); pone(p, x, -.1, 0, 30); s = 1 + .05 * sen(t * 5); on.location = (x + .35 * s, 0, 0); on.scale = (1, 1, 1)
        k = sua(t, .75, PI + .35); camara(cam, mz((.35, .9, 3.0), (-.15, -4.9, 2.0), k), mz((.95, 5.4, 3.12), (-.18, 0, 1.75), k), 34, -3 * (1 - k))
    return f


# ================= semanas 4 y 5 =================
def zeppeli(act, xy, g, z):
    """El maestro, en silueta: sombrero de copa a cuadros, abrigo y chaleco rojo."""
    r = act('z', xy, g, GUARDIA, None, z=z); n = P.solid('z_sombra', lin((34, 30, 58))); ro, bl = P.solid('z_rojo', lin((190, 40, 56))), P.solid('z_blanco', lin((240, 238, 230)))
    for o in r.children:
        if any(k in o.name for k in ('hombrera', 'reborde', 'manga', 'vuelta.', 'tachas', 'hebilla', 'pasador', 'trazos', 'pelo')): o.hide_render = True; o['fuera'] = 1
        for i in range(len(o.data.materials)):
            if o.data.materials[i] and o.data.materials[i].name != 'tinta': o.data.materials[i] = n
    pega(torno('z_ala', [(.02, 0), (.185, .004), (.19, .014), (.02, .018)], n, (0, 0, 1.885)), r, 'cabeza'); pega(torno('z_copa', [(.108, 0), (.102, .10), (.118, .20), (.02, .205)], n, (0, 0, 1.895)), r, 'cabeza')
    for i in range(16): a = i * pi / 8; pega(caja(f'z_c{i}', (.109 * cos(a), .109 * sen(a), 1.925 + .028 * (i % 2)), (.026, .026, .026), bl, 0, giro((0, 0, 1), math.degrees(a)), 0), r, 'cabeza')
    V = [(R * (1 + .06 * sen(6 * q)) * sen(q), .02 - R * .75 * cos(q), h) for h, R in ((1.34, .18), (1.20, .19), (.95, .27), (.62, .37)) for q in np.linspace(.35, 2 * pi - .35, 28)]; pega(objeto('z_abrigo', V, [(i * 28 + k, i * 28 + k + 1, (i + 1) * 28 + k + 1, (i + 1) * 28 + k) for i in range(3) for k in range(27)], n, True, .006), r, 'cadera')
    pega(objeto('z_chaleco', [(-.07, -.150, 1.60), (.07, -.150, 1.60), (.085, -.165, 1.42), (.05, -.150, 1.26), (0, -.150, 1.21), (-.05, -.150, 1.26), (-.085, -.165, 1.42)], [tuple(range(7))], ro, th=0), r, 'pecho'); [pega(objeto(f'z_ojo{s}', [(s * .024, -.135, 1.822), (s * .062, -.128, 1.832), (s * .060, -.128, 1.840), (s * .026, -.135, 1.834)], [(0, 1, 2, 3)], bl, th=0), r, 'cabeza') for s in (-1, 1)]; return r


def s_ring(act): c = E.gimnasio(act); zeppeli(act, (1.0, 3.7), -90, .595); return c


def ring(sc, cam, r, d, tex):
    j, z = r['j'], r['z']; nada(r['p']); esconde(obs('saco', 'fsaco', 'cs', 'barra', 'foco')); G = capta(j, GUARDIA, True); JA = capta(j, BOXEO, True); CR = capta(j, espejo(BOXEO), True); zg = capta(z, con(GUARDIA, D(brazo_L=(.35, -.3, -1), antebrazo_L=(-.2, -.5, .5), brazo_R=(-.3, .3, -1), antebrazo_R=(.1, .2, -1))), True); ze = capta(z, con(GUARDIA, rot={'torso': ((1, 0, 0), -20), 'pecho': ((1, 0, 0), -16), 'cabeza': ((1, 0, 0), 18)}), True); zp = capta(z, BOXEO, True); GO = [(.55, 0), (1.05, 1), (1.75, 0), (2.10, 1), (3.55, 0), (3.95, 1)]
    def f(t):
        k, w = max(((math.exp(-((t - a) / .10)**2), b) for a, b in GO)); mezcla(j, G, CR if w else JA, k); con_ = math.exp(-((t - 2.85) / .13)**2) + math.exp(-((t - 4.75) / .13)**2); mezcla(z, zg, zp, min(1, con_)) if con_ > .02 else mezcla(z, zg, ze, min(1, k * 1.1)); gira(j, 'pecho', (1, 0, 0), -22 * min(1, con_)); J.set_face('dolor' if False else ('grito' if k > .4 else 'serio'), tex)
        b = .03 * abs(sen(t * 7)); j.matrix_world = Matrix.Translation((-.10 + .10 * k - .16 * con_, 3.7, .595 + b)) @ Matrix.Rotation(math.radians(82), 4, 'Z'); z.matrix_world = Matrix.Translation((1.05 + .05 * k - .12 * con_, 3.7, .595 + .03 * abs(sen(t * 7 + 1)))) @ Matrix.Rotation(math.radians(-78), 4, 'Z')
        tras(cam, t, d, (-.5, -1.3, 1.45), (1.0, -.7, 1.75), (.47, 3.7, 1.66), (.49, 3.7, 1.72), 32, (-3, 3))
    return f


def _saco(p, golpes, d, tex, cam, cara_, rapido):
    ob = [(o, o.matrix_world.copy()) for o in obs('saco', 'fsaco', 'cs')]; G = capta(p, GUARDIA); JA = capta(p, BOXEO); CR = capta(p, espejo(BOXEO)); piv = Matrix.Translation((.56, -.55, 4.6)); anc = .085 if rapido else .12
    def f(t):
        k, w = max(((math.exp(-((t - a) / anc)**2), b) for a, b in golpes)); mezcla(p, G, CR if w else JA, k); P.set_face(cara_(t), tex); p.matrix_world = Matrix.Translation((-.26 + .03 * k, -.30, .02 * abs(sen(t * 8)))) @ Matrix.Rotation(math.radians(72), 4, 'Z'); an = sum(4.2 * math.exp(-(t - a) * 2.4) * sen((t - a) * 5.2) for a, _ in golpes if t > a); m = piv @ Matrix.Rotation(math.radians(-min(an, 3.6)), 4, 'Y') @ piv.inverted()
        for o, q in ob: o.matrix_world = m @ q
    return f


def frenesi(sc, cam, r, d, tex):
    nada(r['j']); b = _saco(r['p'], [(.12 + .17 * i, i % 2) for i in range(int(d / .17))], d, tex, cam, lambda t: 'dolor', True)
    def f(t): b(t); tras(cam, t, d, (-1.3, -4.2, 1.2), (-.3, -3.3, 1.4), (.08, 0, 1.35), (.10, 0, 1.42), 34, (-6, 5))
    return f


def saco(sc, cam, r, d, tex):
    v = [TT.cu('c3', w) - TT.PLANOS['saco'][0] for w in ('vendas', 'guantes', 'saco')]; b = _saco(r['p'], [(v[0], 0), (v[1], 0), (v[1] + .32, 1), (v[2], 0), (v[2] + .28, 1)], d, tex, cam, lambda t: 'decidido', False); j = r['j']; g = guarda(j)
    def f(t): b(t); mezcla(j, g, g, 0); j.location.z = .595 + .02 * abs(sen(t * 6)); tras(cam, t, d, (.9, -4.9, 1.0), (.2, -4.3, 1.3), (.12, 0, 1.40), (.12, 0, 1.38), 34, (2, -1))
    return f


def siesta(sc, cam, r, d, tex):
    p = r['p']; nada(r['j']); esconde(obs('saco', 'fsaco', 'cs', 'barra')); P.set_face('cansado', tex); b = dict(dirs=D(brazo_L=(1, .05, .25), brazo_R=(-.7, .05, -.8), antebrazo_L=(.9, .0, .6), antebrazo_R=(-.5, -.1, -1), muslo_L=(.45, -.1, -1), muslo_R=(-.25, -.45, -1), pierna_L=(.3, 0, -1), pierna_R=(-.2, .55, -1)), rot={'cabeza': [((0, 1, 0), 12), ((0, 0, 1), 30)]}, curl=(.8, .8)); P.pose(p, **b); p.matrix_world = Matrix.Translation((1.15, 2.75, .80)) @ Matrix.Rotation(math.radians(97), 4, 'Z') @ Matrix.Rotation(math.radians(-88), 4, 'X')
    for n in ('cuello', 'hombro.L', 'hombro.R'): p.data.bones[n].inherit_scale = 'NONE'
    def f(t): e = 1 + .13 * (.5 - .5 * cos(2 * pi * t / 1.35)); p.pose.bones['pecho'].scale = (e, e, e); tras(cam, t, d, (-.1, -2.0, 3.3), (-.1, -2.5, 3.5), (.20, 2.7, 1.02), (.20, 2.7, 1.06), 34, (0, 2))
    return f


# ================= semanas 6 y 7 =================
def _rio(r): j = r['j']; h = bpy.data.objects['hamon_o']; au = bpy.data.objects['au']; return j, h, au
def onda(h, x, y, s): h.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Diagonal((s, s, 1, 1)) @ Matrix.Translation((-.42, -.30, 0))


def fluye(sc, cam, r, d, tex):
    j, h, au = _rio(r); nada(r['p']); esconde(obs('op')); T0 = TT.PLANOS['fluye'][0]; e = lambda w: TT.cu('d1', w) - T0; F1 = capta(j, FLUYE, True); F2 = capta(j, espejo(FLUYE), True); q = J.apoya(j, con(FLUYE, {k: v for k, v in J.FIRME['dirs'].items() if 'muslo' in k}, curl=(.05, .05))); q = J.ik(j, q, {'L': ((.045, -.40, 1.50 + q['root'][2]), (1, .1, -.5)), 'R': ((-.045, -.40, 1.50 + q['root'][2]), (-1, .1, -.5))}); q = con(q, D(mano_L=(-.05, -.25, 1), mano_R=(.05, -.25, 1))); M_ = capta(j, q); P.pose(j, **J.hombreras(j, q)); M_ = guarda(j)
    def f(t):
        t1, t2 = e('meditación'), e('movimientos')
        if t < t1 - .35: mezcla(j, F2, F1, sua(t, 0, e('postura') + .7))
        elif t < t2 - .1: mezcla(j, F1, M_, sua(t, t1 - .35, t1 + .35))
        else: mezcla(j, M_, F1, sua(t, t2 - .1, t2 + .8)) if t < t2 + .8 else mezcla(j, F1, F2, sua(t, t2 + .8, d))
        J.set_face('calma', tex); pone(j, .1, .30, -.168, -8); onda(h, .1, .30, .72 + .10 * t); au.location = (-.32, 0, .1); tras(cam, t, d, (-1.2, -5.0, 1.2), (.9, -4.3, 1.5), (.05, 0, 1.02), (.10, 0, 1.12), 34, (2, -2))
    return f


def camina(sc, cam, r, d, tex):
    j, h, au = _rio(r); nada(r['p']); esconde(obs('op')); an = [ondas_hamon(f'pisa{i}', [(0, 0, (.22, .42, .66, .95))], z=-.165 + .012 * i) for i in range(6)]
    def f(t):
        ph = t * 5.0; pj(j, paso(ph, .36)); y = 3.1 - 1.05 * t; pone(j, .05, y, -.168, 0); J.set_face('serio' if t > .8 else 'calma', tex); onda(h, .05, y, .8 + .1 * t); au.location = (-.37, y - .3, 0)
        for i, o in enumerate(an): t0 = .15 + i * pi / 5.0; s = t - t0; o.hide_render = s < 0; o.location = (.05 + (.11 if i % 2 else -.11), 3.1 - 1.05 * t0 - .22, 0); s = .25 + 1.3 * max(s, 0)**.7; o.scale = (s, s, 1)
        tras(cam, t, d, (-.5, -4.4, .35), (-.2, -3.9, .85), (.05, 1, 1.02), (.05, 0, 1.15), 34, (-3, 0))
    return f


def s_chapuzon(act):
    c = E.rio(act); es = luz('gota', (240, 255, 252)); [torno(f'gota{i}', [(.002, -.05), (.022, -.01), (.020, .012), (.002, .03)], es, (0, 0, 0), n=8, th=.004) for i in range(34)]; return c


def chapuzon(sc, cam, r, d, tex):
    p = r['p']; j, h, au = _rio(r); JR = capta(j, 'JARRAS', True); T0 = TT.PLANOS['chapuzon'][0]; PA = TT.cu('d3', 'paso') - T0; HU = TT.cu('d3', 'hundes') - T0; CO = TT.cu('d3', 'corriente') - T0; a = capta(p, hoja.IDLE); b = capta(p, con(GRULLA, D(muslo_L=(.12, -.8, -.6), pierna_L=(0, .1, -1)), {'pecho': ((0, 0, 1), 0), 'torso': ((0, 0, 1), 0)})); q = capta(p, con(hoja.IDLE, D(brazo_L=(1, -.1, .15), brazo_R=(-1, -.1, .15), antebrazo_L=(1, -.2, .3), antebrazo_R=(-1, -.2, .3)), curl=(.05, .05))); go = obs('gota'); g = np.random.default_rng(6); V = [(g.normal() * 1.3, g.normal() * .8, g.uniform(1.6, 4.4)) for _ in go]; ch = [o for o in p.children if o.name.startswith(('suela.R', 'tira.R'))]; cc = Vector(np.mean([v.co for v in ch[0].data.vertices], 0)); cop = []
    for o in ch: c = o.copy(); bpy.context.collection.objects.link(c); c.parent = None; [c.modifiers.remove(m) for m in list(c.modifiers) if m.type == 'ARMATURE']; cop.append(c)
    def f(t):
        mezcla(j, JR, JR, 0); pone(j, .72, 1.2, -.168, -14); J.set_face('serio' if t < HU + .8 else 'calma', tex); onda(h, .72, 1.2, .75 + .06 * t); au.location = (.3, .9, 0); cae = entra(t, HU, HU + .22, 2); x = -.35 - 1.9 * entra(t, CO - .1, CO + 1.5, 1.7); z = .05 * (1 - sua(t, PA, PA + .3)) - .155 - 1.0 * cae + .05 * sen(t * 6) * cae
        if t < HU: mezcla(p, a, b, sua(t, .05, PA)) if t < PA else mezcla(p, b, q, rebote(t, PA, PA + .28))
        else: u = t * 15; P.pose(p, **con(hoja.IDLE, D(brazo_L=(1, -.3, .5 + .7 * sen(u)), brazo_R=(-1, -.3, .5 - .7 * sen(u)), antebrazo_L=(.7, -.3, .7 + .5 * sen(u)), antebrazo_R=(-.7, -.3, .7 - .5 * sen(u)), mano_L=(.6, -.3, .8), mano_R=(-.6, -.3, .8)), curl=(0, 0)))
        P.set_face('decidido' if t < PA else 'feliz' if t < HU - .12 else 'susto', tex); p.matrix_world = Matrix.Translation((x, -.35, z)) @ Matrix.Rotation(math.radians(10), 4, 'Z') @ Matrix.Rotation(math.radians(-22 * sua(t, CO, CO + .8)), 4, 'Y'); s = t - HU - .06
        for o, v in zip(go, V): zz = -.18 + v[2] * s - 5.2 * s * s; o.hide_render = s < 0 or zz < -.2; o.location = (-.35 + v[0] * s, -.45 + v[1] * s, zz)
        for o in obs('op'): o.location = (x + .74, -.10, 0); o.scale = (1, 1, 1); o.hide_render = t < HU
        for o in cop: o.hide_render = t < CO + .5; o.matrix_world = Matrix.Translation((-.25 + .05 * sen(t * 2), -.75, -.165 + .015 * sen(t * 5))) @ Matrix.Rotation(math.radians(35 + 10 * sen(t * 1.5)), 4, 'Z') @ Matrix.Rotation(math.radians(5 * sen(t * 4)), 4, 'X') @ Matrix.Translation(-cc)
        k = sua(t, PA, HU + .3); m = sua(t, CO + .5, d); camara(cam, mz(mz((-.2, -4.9, 1.15), (-.1, -4.1, 1.25), k), (-.10, -3.8, 1.15), m), mz(mz((.02, 0, 1.0), (.02, 0, .72), k), (.05, -.1, .66), m), 34, 2 * sen(t))
    return f


def grulla(sc, cam, r, d, tex):
    p = r['p']; j, h, au = _rio(r); nada(j); esconde([h, au]); RE = TT.cu('d4', 'respirando') - TT.PLANOS['grulla'][0]
    def f(t):
        w = (1 - sua(t, .8, RE)) * (.35 + .65 * sua(t, 0, .4)); a, b = sen(t * 9), sen(t * 7.1 + 1); P.pose(p, **con(GRULLA, D(brazo_L=(1, -.1, .35 + .6 * w * a), brazo_R=(-1, -.1, .35 - .6 * w * a), antebrazo_L=(.8, -.2, .5 + .5 * w * a), antebrazo_R=(-.8, -.2, .5 - .5 * w * a)), {'pecho': ((0, 1, 0), 15 * w * a), 'torso': ((0, 1, 0), 12 * w * b), 'cabeza': ((0, 1, 0), -14 * w * a)})); P.set_face('susto' if t < 1.5 else 'decidido' if t < RE else 'feliz', tex); p.matrix_world = Matrix.Translation((-.1, .2, -.36)) @ Matrix.Rotation(math.radians(-14), 4, 'Z') @ Matrix.Rotation(math.radians(6 * w * a), 4, 'Y')
        for o in obs('op'): o.location = (.55, .45, 0)
        tras(cam, t, d, (1.5, -4.8, .75), (.35, -3.5, 1.1), (-.05, 0, .72), (-.08, 0, .90), 34, (-3, 0))
    return f


# ================= semanas 8 y 9 =================
def _sin_piedra(): esconde(obs('peana', 'rh', 'hamon_k'))
def _luck(): return grupo(obs('luck', 'txt_L', 'txt_U', 'txt_C', 'txt_K', 'txt_P'))
def _hoja(g, p, dir_, giro_=0): g.matrix_world = eje(p, -Vector(dir_).normalized(), giro_) @ Matrix.Translation((-.02, -.92, -1.31))
def mano(r, q='R'): bpy.context.view_layer.update(); return r.matrix_world @ r.pose.bones[f'mano.{q}'].tail


def s_vino(act): c = E.castillo(act); particulas(14, (255, 226, 110), .05, seed=2); halo('aura2', (0, 0, 0), .40, (255, 226, 110), .8); return c


def vino(sc, cam, r, d, tex):
    j = r['j']; nada(r['p']); esconde(obs('luck', 'txt_')); _sin_piedra(); co = obs('copa1'); c0 = Vector(np.mean([o.matrix_world @ v.co for o in co if 'vino' in o.name for v in o.data.vertices], 0)); g = grupo(co); A_ = capta(j, con(J.FIRME, D(brazo_R=(-.45, -.55, -.9), antebrazo_R=(.25, -1, .55), mano_R=(.2, -.8, .5)), curl=(.4, .75)), True); B_ = capta(j, con(J.FIRME, D(brazo_R=(-.5, -.8, -.45), antebrazo_R=(.35, -.75, .9), mano_R=(.2, -.6, .8)), curl=(.4, .75)), True); V_ = TT.cu('e1', 'vino') - TT.PLANOS['vino'][0]; pa = obs('part2_'); au = bpy.data.objects['aura2']
    def f(t):
        mezcla(j, A_, B_, sua(t, .3, V_)); pone(j, 0, 0, 0, 12); J.set_face('serio' if t < V_ + .5 else 'sonrie', tex); m = mano(j) + Vector((.02, -.06, .05)); g.matrix_world = Matrix.Translation(m) @ Matrix.Rotation(math.radians(3 * sen(t * 9) * (1 - sua(t, V_ - .6, V_))), 4, 'Y') @ Matrix.Translation(-c0); k = sua(t, V_ - .9, V_); au.location = m + Vector((-.04, .75, 0)); au.scale = (max(.01, k) * (1 + .1 * sen(t * 25)),) * 3
        for i, o in enumerate(pa): a = i * .9 + t * 5; R = .13 + .05 * sen(i); o.location = m + Vector((R * cos(a), R * sen(a) * .5 - .03, .10 * sen(i * 2.1 + t * 3))); o.hide_render = t < V_ - .7
        tras(cam, t, d, (.45, -3.6, 1.35), (-.15, -2.05, 1.55), (0, 0, 1.50), (-.13, 0, 1.63), 34, (3, -2))
    return f


def espada_(sc, cam, r, d, tex):
    j = r['j']; nada(r['p']); esconde(obs('copa1', 'peana')); g = _luck(); T0 = TT.PLANOS['espada'][0]; DE = TT.cu('e1', 'defiende') - T0; al = capta(j, con(J.FIRME, D(brazo_R=(-.45, -.35, .9), antebrazo_R=(.05, -.25, 1), mano_R=(.05, -.3, 1), muslo_L=(.3, -.2, -1), muslo_R=(-.3, .1, -1)), {'cabeza': ((1, 0, 0), -12)}, curl=(.6, 1)), True); ba = capta(j, con(J.FIRME, D(brazo_R=(-.35, -.75, -.7), antebrazo_R=(.1, -.9, -.1), mano_R=(.1, -1, -.05)), curl=(.6, 1)), True); ta = capta(j, con(J.FIRME, D(brazo_R=(.55, -.95, -.35), antebrazo_R=(.95, -.6, -.35), mano_R=(1, -.5, -.3), muslo_L=(.45, -.5, -1), pierna_L=(.1, .1, -1), muslo_R=(-.45, .45, -1), pierna_R=(-.1, .3, -1), brazo_L=(.7, .5, -.6)), {'pecho': ((0, 0, 1), 34), 'cabeza': ((0, 0, 1), -20)}, curl=(.6, 1)), True); ra = [(o, o.matrix_world.copy()) for o in obs('rh')]; ha = bpy.data.objects['hamon_k']
    def f(t):
        k = sale(t, 0, .45); s = entra(t, DE - .02, DE + .17, 1.6); mezcla(j, ba, al, k) if t < DE - .02 else mezcla(j, al, ta, s); pone(j, -.05, 0, 0, 8); J.set_face('serio' if t < DE else 'grito' if t < DE + .55 else 'serio', tex); m = mano(j); v = Vector(mz((-.15, -.55, .8), (.10, -.10, 1), k)); v = v if t < DE - .02 else Vector(mz((.10, -.10, 1), (1.0, -.65, -.05), s)); v = v.normalized(); _hoja(g, m, v, 90 * (1 - s)); c = m + v * .55; ha.matrix_world = Matrix.Translation(c + Vector((0, .15, 0))) @ Matrix.Scale(.8 + .1 * sen(t * 30), 4) @ Matrix.Translation((-.02, -1.02, -.95)); q = Matrix.Translation(m + v * .5) @ Vector((0, 0, -1)).rotation_difference(v).to_matrix().to_4x4() @ Matrix.Translation((-.02, -.84, -.72))
        for i, (o, w) in enumerate(ra): o.matrix_world = q @ w; o.hide_render = int(t * 15 + i * 2) % 3 == 0 or t < .35
        z = sua(t, DE - .1, DE + .3); camara(cam, mz(mz((-.5, -5.6, .75), (.1, -4.6, .85), sua(t, 0, DE)), (.45, -5.3, 1.15), z), mz((-.10, 0, 1.80), (.42, 0, 1.42), z), 34, -4 * (1 - z) + 5 * z)
    return f


def s_toxina(act): c = E.castillo(act); m = M('toxina', (122, 48, 146), niebla=False); [torno(f'tox{i}', [(.002, .055), (.020, .010), (.022, -.008), (.012, -.026), (.002, -.030)], m, (0, 0, 0), n=14, th=.005) for i in range(7)]; objeto('charco', [(.24 * (1 + .18 * sen(5 * a)) * cos(a), .16 * (1 + .18 * sen(5 * a)) * sen(a), .024) for a in np.arange(40) * pi / 20], [tuple(range(40))], m, th=0); return c


def toxina(sc, cam, r, d, tex):
    j = r['j']; nada(r['p']); esconde(obs('luck', 'txt_', 'copa1')); _sin_piedra(); b = dict(con(J.FIRME, D(brazo_R=(-.55, -.65, -.65), antebrazo_R=(.05, -1, -.10), mano_R=(.05, -1, -.25)), {'cabeza': [((0, 0, 1), -10), ((1, 0, 0), 10)]}, curl=(.4, .5))); A_ = capta(j, b, True); to = obs('tox'); ch = bpy.data.objects['charco']
    def f(t):
        mezcla(j, A_, A_, 0); pone(j, .15, 0, 0, -4); J.set_face('calma' if t < d - .55 else 'sonrie', tex); bpy.context.view_layer.update(); m = j.matrix_world @ j.pose.bones['d0b.R'].tail; ch.location = (m.x, m.y, 0); s = max(.01, sua(t, .6, d)); ch.scale = (s, s, 1)
        for i, o in enumerate(to): u = (t * 1.5 - i * .30) % 2.1; o.hide_render = t * 1.5 < i * .30 or u > 1.2; g = sua(u, 0, .45); o.scale = (.4 + .9 * g,) * 3; o.location = m + Vector((0, -.01, -.03 - 2.4 * max(0, u - .45)**2)); o.hide_render |= o.location.z < .03
        tras(cam, t, d, (-.75, -2.6, 1.55), (-.35, -2.9, 1.35), (-.08, -.2, 1.48), (-.02, -.2, 1.42), 34, (-3, 2))
    return f


def s_puja(act):
    c = E.castillo(act); m = luz('gota_v', (168, 22, 56)); [torno(f'gv{i}', [(.002, -.05), (.026, -.01), (.024, .012), (.002, .03)], m, (0, 0, 0), n=8, th=.004) for i in range(40)]; return c


def puja(sc, cam, r, d, tex):
    p, j = r['p'], r['j']; esconde(obs('rh')); co = obs('copa1'); c0 = Vector(np.mean([o.matrix_world @ v.co for o in co if 'vino' in o.name for v in o.data.vertices], 0)); g = grupo(co); SU = TT.cu('e2', 'suda') - TT.PLANOS['puja'][0]; go = obs('gv'); rn = np.random.default_rng(7); V = [(rn.normal() * 1.1, rn.uniform(-1.6, .2), rn.uniform(.6, 3.2)) for _ in go]; mo = bpy.data.materials['m_mono'].node_tree; pan = [i for n in mo.nodes for i in n.inputs if i.type == 'RGBA' and np.allclose(tuple(i.default_value)[:3], P.C['panza'], atol=.004)]; an = [tuple(i.default_value) for i in pan]; JR = capta(j, 'JARRAS', True)
    def f(t):
        tr = sua(t, .2, SU) * (t < SU); s = t - SU; b = con(BRINDA, D(brazo_R=(-.25, -.65, -.75), antebrazo_R=(.25, -.7, .75), brazo_L=(.25, -.65, -.75), antebrazo_L=(-.35, -.75, .65), mano_L=(-.4, -.6, .6), mano_R=(.3, -.6, .7)), {'cabeza': ((1, 0, 0), 10 * (t < SU) + 4), 'pecho': ((1, 0, 0), 8 * (t < SU))}, curl=(.7, .85)); P.pose(p, **b); q = .010 * tr * sen(t * 95); p.matrix_world = Matrix.Translation((-.42 + q, -.05, -.03 * tr)) @ Matrix.Rotation(math.radians(12), 4, 'Z'); P.set_face('dolor' if t < SU else 'susto' if s < .55 else 'cansado', tex); mezcla(j, JR, JR, 0); pone(j, .72, .75, 0, -18); J.set_face('serio', tex)
        m = mano(p) + Vector((.05, -.05, .05)); g.matrix_world = Matrix.Translation(m) @ Matrix.Translation(-c0); esconde(co, s >= 0)
        for i, a in zip(pan, an): i.default_value = (.36, .02, .05, 1) if s >= .05 else a
        for o, v in zip(go, V): o.hide_render = s < 0; o.location = m + Vector((v[0] * s, v[1] * s, v[2] * s - 5 * s * s)); o.hide_render |= o.location.z < 0
        k = sua(t, 0, SU); z = sale(t, SU, SU + .5); camara(cam, mz(mz((-.2, -4.3, 1.3), (-.35, -2.9, 1.35), k), (-.10, -4.2, 1.25), z), mz((-.36, 0, 1.36), (-.10, 0, 1.30), z), 34, 4 * k * (1 - z))
    return f


def s_escoba(act):
    c = E.cocina(act); m = E.MET(); b = M('paja', (232, 190, 96)); cil('esc_palo', (0, 0, -.35), (0, 0, .80), .014, m[6], n=12); cil('esc_cinta', (0, 0, .78), (0, 0, .85), .034, m[2], .05, n=14); torno('esc_paja', [(.045, .84), (.075, .92), (.10, 1.08), (.09, 1.09)], b, n=14); return c


def escoba(sc, cam, r, d, tex):
    p = r['p']; esconde(obs('mesa', 'vaso', 'aparato', 'silla', 'sol')); g = grupo(obs('esc_')); T0 = TT.PLANOS['escoba'][0]; PI, CA, MA = [TT.cu('e4', w) - T0 for w in ('pie', 'cadera', 'mano')]; L0 = np.array([.13, -.32, .115]); R0 = np.array([-.13, .42, .115]); pts = {}
    A_ = con(GUARDIA, D(brazo_L=(.3, .1, -1), antebrazo_L=(-.1, -.9, -.2), mano_L=(0, -1, 0), brazo_R=(-.45, .75, -.8), antebrazo_R=(-.05, -1, -.25), mano_R=(0, -1, -.1)), {'pecho': ((0, 0, 1), 26), 'cabeza': ((0, 0, 1), -12)}, curl=(1, .8), root=(0, .06, -.06)); B_ = con(BOXEO, D(brazo_L=(.10, -1, .02), antebrazo_L=(-.05, -1, .02), brazo_R=(-.6, .8, -.3), antebrazo_R=(-.3, .8, .2), muslo_L=(.12, -.95, -.75), pierna_L=(.03, .10, -1), muslo_R=(-.22, .75, -1), pierna_R=(-.05, .75, -1)), {'pecho': ((0, 0, 1), -26), 'cabeza': ((0, 0, 1), 16)}, root=(0, -.16, -.13)); a, b = capta(p, A_), capta(p, B_)
    def f(t):
        k = rebote(t, MA - .12, MA + .16, 1.2); u = .16 * sua(t, CA, CA + .3); mezcla(p, a, b, k if t > MA - .12 else u * .6); P.set_face('decidido', tex); pone(p, -.35, -.55, 0, 66); bpy.context.view_layer.update(); m = mano(p, 'L'); f0 = (p.matrix_world.to_3x3() @ Vector(mz((.02, -1, .32), (0, -1, .03), min(1, max(0, k))))).normalized(); g.matrix_world = eje(m, f0); o = sua(t, MA - .22, MA + .16); tras(cam, t, d, (-.25 + .27 * o, -6.3 - 1.1 * o, 1.15), (.27 * o, -5.9 - 1.1 * o, 1.2), (.05 + .27 * o, 0, 1.18), (.14 + .27 * o, 0, 1.20), 34, (2, -1))
        bpy.context.view_layer.update(); h = lambda n, c=False: p.matrix_world @ (p.pose.bones[n].tail if c else p.pose.bones[n].head); W3 = [h('pie.R'), h('pierna.R'), h('muslo.R'), h('pecho'), h('brazo.L'), h('antebrazo.L'), m, m + f0 * 1.05]; from bpy_extras.object_utils import world_to_camera_view as w2; pts[round(t * TT.FPS)] = [tuple(w2(sc, cam, Vector(q)))[:2] for q in W3]; json.dump(pts, open(f'{tex}/escoba_{round(t * TT.FPS):03d}.json', 'w'))
    return f


# ================= semanas 10 a 13 =================
def s_alza(act): E._campo((.1, 2.9)); act('j', (.1, .4), 0, 'FIRME', 'grito'); g = np.random.default_rng(2); [roca(f'grava{i}', (0, 0, 0), (k, k, k), bpy.data.materials['roca_g'], 90 + i, 12, .006, .03, False) for i, k in enumerate(g.uniform(.02, .07, 18))]; return (0, -9, .4), (0, 0, 2.6), 34


def alza(sc, cam, r, d, tex):
    j = r['j']; o = bpy.data.objects['la_roca']; h = min((o.matrix_world @ v.co).z for v in o.data.vertices); pi_ = dict(muslo_L=(.45, -.55, -1), pierna_L=(.02, .45, -1), muslo_R=(-.45, -.55, -1), pierna_R=(-.02, .45, -1)); a = capta(j, con(J.FIRME, D(brazo_L=(1, -.2, .10), antebrazo_L=(.15, -.1, 1), mano_L=(.4, .3, .5), brazo_R=(-1, -.2, .10), antebrazo_R=(-.15, -.1, 1), mano_R=(-.4, .3, .5), **pi_), curl=(.05, .05)), True); b = capta(j, con(J.FIRME, D(brazo_L=(.45, 0, 1), antebrazo_L=(.10, 0, 1), mano_L=(.4, .3, .6), brazo_R=(-.45, 0, 1), antebrazo_R=(-.10, 0, 1), mano_R=(-.4, .3, .6), muslo_L=(.3, -.05, -1), muslo_R=(-.3, -.05, -1)), {'cabeza': ((1, 0, 0), -10)}, curl=(.05, .05)), True); gr = obs('grava'); rn = np.random.default_rng(8); I = [(rn.uniform(-1.5, 1.7), rn.uniform(-.6, 1.2), rn.uniform(0, 1.2)) for _ in gr]; U = TT.cu('f1', 'roca') - TT.PLANOS['alza'][0]
    def f(t):
        k = sua(t, U - .75, U + .1); q = 1 - k; tem = .008 * sen(t * 80) * (.4 + q); mezcla(j, a, b, k); pone(j, .1 + tem, .4, 0, 0); J.set_face('grito' if t < U + .55 else 'serio', tex); bpy.context.view_layer.update(); z = max((j.matrix_world @ j.pose.bones[f'mano.{s}'].tail).z for s in 'LR'); o.location = (tem, -2.45, z - h + .02)
        for w, (x, y, t0) in zip(gr, I): s = (t + t0) % 1.2; w.location = (x, y, max(.03, z - 4.9 * s * s))
        tras(cam, t, d, (-1.6, -8.4, .55), (-.6, -10.2, .45), (.1, 0, 2.15), (.1, 0, 2.55), 34, (-3, 1))
    return f


def s_espalda(act): E._campo((1.62, .75)); act('p', (-.55, -.1), 74, hoja.IDLE, 'dolor'); return (-.24, -6, 1.1), (-.24, 0, 1.2), 38


def espalda(sc, cam, r, d, tex):
    p = r['p']; CR = TT.cu('f2', 'no') - TT.PLANOS['espalda'][0]; b = con(hoja.IDLE, D(brazo_L=(.25, -1, -.55), brazo_R=(-.25, -1, -.55), antebrazo_L=(.05, -1, -.15), antebrazo_R=(-.05, -1, -.15), mano_L=(0, -1, .3), mano_R=(0, -1, .3), muslo_L=(.12, -.75, -.8), pierna_L=(.02, .55, -1), muslo_R=(-.12, -.75, -.8), pierna_R=(-.02, .55, -1)), {'torso': ((1, 0, 0), 26), 'pecho': ((1, 0, 0), 20), 'cabeza': ((1, 0, 0), -30)}, root=(0, .16, -.17), curl=(.1, .1)); A_ = capta(p, b); B_ = capta(p, con(b, D(brazo_R=(-.8, .5, .3), antebrazo_R=(-.1, .8, -.7), mano_R=(.3, .6, -.7), brazo_L=(.6, -.7, -.2), antebrazo_L=(.4, -.8, .4)), {'torso': ((1, 0, 0), 40), 'pecho': [((1, 0, 0), 34), ((0, 0, 1), -10)], 'cabeza': [((1, 0, 0), -44), ((0, 0, 1), -50)]}))
    def f(t):
        tr = (t < CR) * sen(t * 90) * .010; k = rebote(t, CR, CR + .12, 2.5); mezcla(p, A_, B_, k); P.set_face('dolor' if t < CR else 'susto', tex); pone(p, -.62 + tr, -.1, 0, 74); z = sale(t, CR, CR + .35); camara(cam, mz((-.1, -5.2, 1.0), (-.45, -3.5, 1.15), z), mz((-.15, 0, 1.12), (-.52, 0, 1.12), z), 36, 5 * z)
    return f


def s_muerto(act):
    c = E.gimnasio(act); m = bpy.data.materials
    for s in (1, -1): x = 1.9 * .31 + .110; [cil(f'extra{i}{s}', np.array([-1.55, 1.2, .225]) + [s * (x + .055 * i), 0, 0], np.array([-1.55, 1.2, .225]) + [s * (x + .055 * i + .05), 0, 0], .225, m[['oro_u', 'rojo_u'][i]], n=40, bisel=.01, th=.007) for i in (0, 1)]
    return c


def muerto(sc, cam, r, d, tex):
    p, j = r['p'], r['j']; esconde(obs('saco', 'fsaco', 'cs', 'foco', 'guante', 'puno_box')); g = grupo(obs('barra', 'extra')); JR = capta(j, 'JARRAS', True); G1, G2, G3 = [o for o in obs('barra') if '_d11' in o.name or '_d-11' in o.name or '_n11' in o.name or '_n-11' in o.name], obs('extra0'), obs('extra1'); w = d / 3; A, B = np.linalg.norm(P.KN - P.HP), np.linalg.norm(P.AN - P.KN)
    for o in list(p.children):
        if o.name.startswith(('guante', 'puno_box')): o.hide_render = True
    def f(t):
        n = min(2, int(t / w)); u = t / w - n; q = 1 - sua(u, .12, .42) + sua(u, .72, .98); b = con(hoja.IDLE, {'mano.L': (0, -.1, -1), 'mano.R': (0, -.1, -1)}, {'torso': ((1, 0, 0), 24 * q), 'pecho': ((1, 0, 0), 20 * q), 'cabeza': ((1, 0, 0), -34 * q)}, root=(0, .20 * q, -.30 * q), curl=(1, 1)); P.pose(p, **b); b = con(b)
        for s, e in (('L', 1), ('R', -1)): dos(p, b, f'muslo.{s}', f'pierna.{s}', A, B, P.AN * [e * 1.25, 1, 1], (.35 * e, -1, 0)); b['dirs'][f'pie.{s}'] = (.25 * e, -1, -.45)
        zb = .225 + .50 * (1 - q); yb = -.27; b = manos(p, b, {'L': ((.27, yb, zb + .075), (1, .3, 0)), 'R': ((-.27, yb, zb + .075), (-1, .3, 0))}); pone(p, 0, -.3, 0, 0); g.matrix_world = Matrix.Translation((0, -.3 + yb, zb)) @ Matrix.Translation((1.55, -1.2, -.225)); esconde(G1, n < 1); esconde(G2, n < 1); esconde(G3, n < 2); P.set_face('decidido' if q > .5 else ('decidido' if n < 2 else 'feliz'), tex); mezcla(j, JR, JR, 0); pone(j, .75, 3.1, .595, -8); J.set_face('serio' if n < 2 else 'sonrie', tex)
        tras(cam, t, d, (.9, -5.6, 1.0), (-.5, -5.0, 1.15), (.02, 0, 1.05), (.0, 0, 1.12), 34, (2, -2))
    return f


# ================= dia 100 =================
def s_cien(act): E._campo(); act('p', (-.35, -.3), 10, hoja.IDLE, 'decidido'); act('j', (.95, 1.1), -18, 'JARRAS', 'serio'); return (0, -5, .6), (0, 0, 1.5), 34


def cien(sc, cam, r, d, tex):
    p = r['p']; b = con(hoja.IDLE, D(mano_L=(-1, -.2, .2), mano_R=(1, -.2, .2)), curl=(.7, 1))
    def f(t): c = .03 * sen(t * 22) * (.5 < t % 1.0); manos(p, b, {'L': ((.095 + c, -.30, 1.20), (1, .1, -.4)), 'R': ((-.095 + c, -.30, 1.20), (-1, .1, -.4))}); P.set_face('decidido', tex); tras(cam, t, d, (-1.0, -4.0, .45), (-.45, -2.6, .95), (-.12, 0, 1.55), (-.32, 0, 1.48), 34, (-5, -2))
    return f


def puno(sc, cam, r, d, tex):
    p = r['p']; T0 = TT.PLANOS['puno'][0]; HIT = TT.acaba('g2') + .22 - T0; fin = {b.name: b.matrix_basis.copy() for b in p.pose.bones}; ca = con(ROTO, D(brazo_R=(-.65, .60, -.25), antebrazo_R=(.15, -.75, .55), mano_R=(.1, -.9, .3), brazo_L=(.45, -.6, -.2), antebrazo_L=(-.1, -.8, .5)), {'pecho': ((0, 0, 1), -24), 'cabeza': ((0, 0, 1), 8)}, curl=(.9, 1)); go = con(ROTO, D(antebrazo_R=(-.10, -1, .10), mano_R=(-.08, -1, .05)), {'cabeza': ((0, 0, 1), -10)}, curl=(.3, 1)); a, b = capta(p, ca), capta(p, go); base = p.matrix_world.copy(); im = obs('impacto')
    def f(t):
        s = t - HIT; zi = bpy.data.objects['zigzag']; esconde([zi] + [o for o in obs('contorno_z')], s < 0); esconde(im, not 0 <= s < .30)
        if s < 0:
            for w in ('antebrazo.R', 'mano.R'): p.pose.bones[w].scale = (1, 1, 1)
            k = entra(t, HIT - .75, HIT, 2.4); mezcla(p, a, b, k); p.matrix_world = Matrix.Translation((-.22 + .30 * k, 0, 0)) @ base; P.set_face('decidido', tex)
        else:
            for w, m in fin.items(): p.pose.bones[w].matrix_basis = m
            p.matrix_world = base; bpy.context.view_layer.update(); gira(p, 'cabeza', (0, 0, 1), 46 * (1 - sua(s, .55, .72)) if s < .72 else 0); P.set_face('susto' if s < .95 else 'dolor', tex)
        k = sua(t, 0, HIT); z = sale(s, .5, .9) if s > .5 else 0; camara(cam, mz(mz((-.35, -6.6, 1.1), (-.05, -5.4, 1.2), k), (-.36, -4.6, 1.25), z), mz(mz((-.35, 0, 1.4), (-.15, 0, 1.42), k), (-.42, 0, 1.45), z), 38, -4 * k * (1 - z) + 3 * z)
    return f


def yeso_(sc, cam, r, d, tex):
    p, j = r['p'], r['j']; a = guarda(p); b = guarda(j)
    def f(t): mezcla(p, a, a, 0); gira(p, 'cabeza', (0, 0, 1), -24 * sua(t, 1.25, 1.5)); mezcla(j, b, b, 0); P.set_face('dolor' if t < 1.3 else 'cansado', tex); J.set_face('sonrie', tex); k = sua(t, .55, 1.15); camara(cam, mz((.75, -1.2, 2.3), (-.02, -5.9, 1.3), k), mz((.95, 2.5, 2.45), (-.02, 0, 1.36), k), 35, 3 * (1 - k))
    return f


def s_martillo(act):
    E._campo((1.62, .75)); act('p', (-.75, -.1), 74, hoja.IDLE, 'decidido'); m = E.MET(); mazo('maz', (0, 0, -.12), (0, 0, 1), (m[6], m[0], m[5]), .95); return (-.24, -6.6, 1.15), (-.24, 0, 1.5), 38


def martillo(sc, cam, r, d, tex):
    p = r['p']; g = grupo(obs('maz')); HIT = d - .07; b = con(hoja.IDLE, D(muslo_L=(.14, -.45, -1), pierna_L=(.02, .12, -1), muslo_R=(-.16, .40, -1), pierna_R=(-.04, .35, -1)), root=(0, 0, -.05), curl=(1, 1))
    def f(t):
        s = sale(t, .05, .55); k = entra(t, HIT - .28, HIT, 2); an = 25 + 50 * s - 155 * k; q = math.radians(an); u = np.array([0, sen(q) * 1.0, cos(q)]); u = u if an > -80 else np.array([0, -1, .1]); m = mz(mz((-.02, -.36, 1.10), (0, -.10, 1.72), s), (0, -.50, 1.22), k); bb = con(b, {'mano.L': tuple(u + [-.0, -.25, .1]), 'mano.R': tuple(u + [0, -.25, .1])}, {'torso': ((1, 0, 0), -8 * s + 30 * k), 'pecho': ((1, 0, 0), -10 * s + 26 * k), 'cabeza': ((1, 0, 0), 6 * s - 30 * k)}); manos(p, bb, {'R': (m, (-1, -.2, .2)), 'L': ((m[0] + .03, m[1], m[2] - .07), (1, -.2, .2))}); P.set_face('decidido' if t < HIT - .3 else 'dolor', tex); pone(p, -.78 + .12 * k, -.1, 0, 74); c = mano(p); w = p.matrix_world.to_3x3() @ Vector(u); g.matrix_world = eje(c, w, 74); tras(cam, t, d, (-.4, -6.6, .85), (-.15, -5.8, .9), (-.25, 0, 1.62), (-.12, 0, 1.58), 38, (3, -3))
    return f


def partida(sc, cam, r, d, tex):
    p, j = r['p'], r['j']; T0 = TT.PLANOS['partida'][0]; g6 = TT.cu('g6') - T0; h = [bpy.data.objects['la_roca_a'], bpy.data.objects['la_roca_b']]; piv = Vector((.1, 2.6, -.1)); cas = obs('cascote'); fi = [o.location.copy() for o in cas]; ce = [Vector(np.mean([v.co for v in o.data.vertices], 0)) for o in cas]; rn = np.random.default_rng(9); V = [(rn.uniform(.35, .95), rn.uniform(.6, 2.4)) for _ in cas]; po = bpy.data.objects['polvo']; pb = guarda(p); pf = capta(p, con(HOMBRO, D(brazo_L=(1, -.10, .15), antebrazo_L=(-.1, -.1, 1), mano_L=(-.3, -.1, .8)), curl=(1, 1))); q0 = J.apoya(j, con(J.FIRME, {k: v for k, v in J.PIERNAS.items()}, curl=(.05, .05)))
    def f(t):
        x = sale(t, 0, .9)
        for o, s in zip(h, (1, -1)): o.matrix_world = Matrix.Translation((s * (.05 + .52 * x), 0, 0)) @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(s * 12 * x), 4, 'Y') @ Matrix.Translation(-piv)
        for o, c, (du, al) in zip(cas, ce, V): u = c01(t / du); o.location = Vector((.1 - c.x, 2.0 - c.y, 1.2 - c.z)) * (1 - u) + Vector((0, 0, al * 4 * u * (1 - u))); 
        po.scale = (1, 1, 1); e = .5 + .7 * sale(t, 0, 1); po.matrix_world = Matrix.Translation((.1, 2.2, .8)) @ Matrix.Scale(e, 4) @ Matrix.Translation((-.1, -2.2, -.8)); mezcla(p, pb, pf, rebote(t, g6 + .1, g6 + .4, 1.4)); P.set_face('susto' if t < .45 else 'feliz', tex); pl = abs(sen((t - g6) * 7.5)) if t > g6 else 1; w = .035 + .17 * pl; z = q0['root'][2]; q = J.ik(j, q0, {'L': ((w, -.42, 1.42 + z), (1, .2, -.6)), 'R': ((-w, -.42, 1.42 + z), (-1, .2, -.6))}); q = con(q, D(mano_L=(-.1, -.7, .7), mano_R=(.1, -.7, .7))); P.pose(j, **q); P.pose(j, **J.hombreras(j, q)); J.set_face('sonrie', tex); k = sale(t, 0, 1.0); z = sua(t, g6, d); camara(cam, mz(mz((0, -5.4, .8), (0, -6.6, .8), k), (.05, -5.4, 1.1), z), mz((.05, 0, 1.55), (.10, 0, 1.52), z), 35, -2 + 3 * z)
    return f


def s_manana(act):
    E._campo((.35, 3.0)); bpy.data.objects.remove(bpy.data.objects['la_roca']); roca('casa', (1.6, 19, 4.6), (7.4, 5.5, 8.6), M('roca_h', manchas(*E.PIEDRA[:2], .16, .52, (1, 1, 1.6), (.17, .010), E.PIEDRA[2])), 11, 30, .05, .02); act('p', (-.55, -.1), 16, hoja.IDLE, 'feliz'); act('j', (.50, .15), -10, 'FIRME', 'sonrie'); return (0, -5, 1), (0, 0, 1.5), 34


def manana(sc, cam, r, d, tex):
    p, j = r['p'], r['j']; T0 = TT.PLANOS['manana'][0]; DI = TT.cu('g7', 'día') - T0; a = capta(j, 'FIRME', True); b = capta(j, con(J.FIRME, D(brazo_L=(.75, .55, .30), antebrazo_L=(.70, .65, .50), mano_L=(.65, .7, .5)), {'cabeza': ((0, 0, 1), 0)}, curl=(.9, .4)), True); A_ = capta(p, hoja.IDLE); B_ = capta(p, con(hoja.IDLE, rot={'torso': ((0, 0, 1), 20), 'pecho': ((0, 0, 1), 26), 'cuello': ((0, 0, 1), 20), 'cabeza': [((0, 0, 1), 42), ((1, 0, 0), -16)]})); C_ = capta(p, con(hoja.IDLE, rot={'cabeza': ((1, 0, 0), 5)}, curl=(1, 1)))
    def f(t):
        mezcla(j, a, b, rebote(t, .45, .75, 1.2)); J.set_face('sonrie', tex); V = d - 1.15; mezcla(p, A_, B_, rebote(t, .85, 1.15, 1.1)) if t < V else mezcla(p, B_, C_, rebote(t, V, V + .22, 1.4)); P.set_face('feliz' if t < 1.0 else 'susto', tex); k = sua(t, .55, DI + .5); z = rebote(t, V + .05, V + .30, .8); camara(cam, mz(mz((-.1, -4.7, 1.25), (-.35, -8.2, .55), k), (-.55, -2.35, 1.5), z), mz(mz((-.02, 0, 1.55), (.15, 0, 2.75), k), (-.55, 0, 1.58), z), 34, 3 * (1 - k) - 4 * z)
    return f


def s_frente(act): ambiente((24, 30, 58), 20, 60, (110, 100, 150), (190, 180, 210), 1.5, (255, 255, 255)); act('p', (0, 0), 0, hoja.IDLE, 'chill'); return (0, -4.4, 1.25), (0, 0, 1.12), 38


def frente(sc, cam, r, d, tex): return lambda t: None


ARMA = dict(frente=(s_frente, frente), inhala=(s_inhala, inhala), desmayo=('cocina', desmayo), aparato=('cocina', aparato), fondo=('lago', fondo), hundido=('lago', hundido), socorrista=('piscina', socorrista), ring=(s_ring, ring), frenesi=('gimnasio', frenesi), saco=('gimnasio', saco), siesta=('gimnasio', siesta), fluye=('rio', fluye), camina=('rio', camina), chapuzon=(s_chapuzon, chapuzon), grulla=('rio', grulla),
            vino=(s_vino, vino), espada=('castillo', espada_), toxina=(s_toxina, toxina), puja=(s_puja, puja), escoba=(s_escoba, escoba), alza=(s_alza, alza), espalda=(s_espalda, espalda), muerto=(s_muerto, muerto), cien=(s_cien, cien), puno=('brazo', puno), yeso=('clinica', yeso_), martillo=(s_martillo, martillo), partida=('partida', partida), manana=(s_manana, manana))

if __name__ == '__main__':
    out, n = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: int(a[a.index(k) + 1]) if k in a else d; H = op('--res', 1920); os.makedirs(out, exist_ok=True)
    s0, s1 = TT.PLANOS.get(n, (0, 1 / 15)); N = round((s1 - s0) * TT.FPS); de, ha, paso_ = op('--de', 0), min(op('--a', N), N), op('--paso', 1); t = time.time()
    sc, cam = E.monta(ARMA[n][0], out); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; sc.cycles.samples = op('--muestras', 8); sc.render.threads_mode = 'FIXED'; sc.render.threads = op('--hilos', 1)
    for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers]        # las mallas solo se calculan al renderizar
    for o in obs('cielo', 'monte', 'mr'): o.matrix_world = Matrix.Diagonal((1.3, 1, 1, 1)) @ o.matrix_world
    f = ARMA[n][1](sc, cam, {q: bpy.data.objects[x] for q, x in sc['rigs'].items()}, s1 - s0, out)
    for i in range(de, ha, paso_):
        ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png')
        if os.path.exists(ruta) and '--sigue' in a: continue
        f(i / TT.FPS); sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta)
    print(n, ha - de, 'dibujos', round(time.time() - t, 1), 's', flush=True)
