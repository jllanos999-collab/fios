"""Animacion por planos: python animacion.py SALIDA plano [--res ALTO] [--de N] [--a N] [--paso N]
Planos del gancho: g1 lago, g2 punetazo, g3 el protagonista, g4 cocina. 15 dibujos por segundo; montaje.py lo une a 30 con voz y subtitulos."""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personaje as P, jonathan as J, hoja, escenarios as E
from escenarios import D, SENTADO
from decorado import *

FPS = 15
PLANOS = dict(g1=(0, 3.13), g2=(3.13, 4.87), g3=(4.87, 7.27), g4=(7.27, 10.34))      # segundos en el audio
GOLPE = 4.0

# ---------- tiempo ----------
c01 = lambda x: min(1., max(0., x))
def sua(t, a, b): x = c01((t - a) / (b - a)); return x * x * (3 - 2 * x)
def sale(t, a, b, p=3): return 1 - (1 - c01((t - a) / (b - a)))**p
def entra(t, a, b, p=3): return c01((t - a) / (b - a))**p
def rebote(t, a, b, k=1.9): x = c01((t - a) / (b - a)) - 1; return 1 + (k + 1) * x**3 + k * x**2
def mz(a, b, k): return tuple(np.array(a, float) + (np.array(b, float) - np.array(a, float)) * k)


# ---------- poses ----------
def guarda(rig): return {b.name: (b.location.copy(), b.rotation_quaternion.copy()) for b in rig.pose.bones}


def capta(rig, pose, jon=False):
    """Pone una pose y devuelve sus huesos para poder mezclarla."""
    if jon:
        if isinstance(pose, str): J.coloca(rig, pose)
        else: p = J.apoya(rig, pose); P.pose(rig, **p); P.pose(rig, **J.hombreras(rig, p))
    else: P.pose(rig, **pose)
    return guarda(rig)


def mezcla(rig, a, b, k):
    for n, (l, q) in a.items():
        l2, q2 = b[n]; q2 = q2.copy(); q2 = -q2 if q.dot(q2) < 0 else q2; pb = rig.pose.bones[n]; pb.location = l.lerp(l2, k); r = Quaternion([x + (y - x) * k for x, y in zip(q, q2)]); r.normalize(); pb.rotation_quaternion = r


def gira(rig, hueso, eje, g):
    """Giro extra sobre lo que ya tenga el hueso, en ejes del personaje."""
    pb = rig.pose.bones[hueso]; bpy.context.view_layer.update(); h = pb.head.copy(); pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(g), 4, Vector(eje)) @ Matrix.Translation(-h) @ pb.matrix; bpy.context.view_layer.update()


def camara(cam, p, t, lente=None, ladeo=0):
    q = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(ladeo)); cam.location = p; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    if lente: cam.data.lens = lente


obs = lambda *pre: [o for o in bpy.data.objects if o.name.startswith(pre)]
def esconde(l, v=True):
    for o in l: o.hide_render = v


# ---------- plano 1: Jonathan en el fondo del lago ----------
def g1(sc, cam, r, tex):
    j = r['j']; esconde([o for o in r['p'].children] + obs('c3', 'pesa2', 'txt_50.001') + [o for o in obs('txt_50') if o.location.x < -.5]); base = guarda(j); bur = sorted(obs('bur'), key=lambda o: int(o.name[3:])); g = np.random.default_rng(5); ini = [(g.uniform(-.75, .75) if i > 5 else g.normal() * .05, g.uniform(2.2, 4.6) if i > 5 else 2.05 + .16 * i, g.uniform(.5, 1.0), g.uniform(0, 6)) for i in range(16)]; ray = obs('rayo'); cen = [np.mean([v.co for v in o.data.vertices], 0) for o in bur]
    def f(t):
        J.set_face('calma' if t < .42 else 'serio', tex); mezcla(j, base, base, 0); gira(j, 'pecho', (1, 0, 0), 1.6 * math.sin(t * 2.2)); gira(j, 'cabeza', (1, 0, 0), 5 * (1 - sua(t, .30, .55)) - 2)
        for i, o in enumerate(bur):
            x, z, v, fa = ini[i]; zz = (z + v * t) % 3.8; q = np.array([.52 + x + .05 * math.sin(fa + t * 4), -.30 - .3 * (i % 3), zz]) - cen[i]; o.location = q; b = bpy.data.objects.get('brl' + o.name[3:]); b.location = q
        for i, o in enumerate(ray): o.location.x = .35 * math.sin(t * .9 + i * 1.7)
        k = sale(t, .45, 2.5, 3); camara(cam, mz((.47, -.62, 1.80), (.52, -5.3, .95), k), mz((.53, .2, 1.845), (.54, .2, 1.42), k), 34, 3 * (1 - k))
    return f


# ---------- plano 2: el punetazo ----------
def set_punetazo(act):
    o = E._campo((.12, 2.15)); d = M('roca_dentro', manchas((250, 222, 190), (232, 188, 160), 1.4, .5, (1, 1, 1), (1.3, .02)), edge=(.1, -.3)); c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); c.name = 'entera'; parte(o, (.12, 2.15, .2), (1, .10, .08), d, 0, 0)
    g = np.random.default_rng(4); r = bpy.data.materials['roca_g']
    for i in range(38): k = g.uniform(.035, .17); roca(f'cascote{i:02d}', (0, 0, 0), (k, k, k * .8), d if i % 3 == 0 else r, 60 + i, 12, .007, .03, False)
    halo('polvo', (.12, 1.2, 1.0), 1.5, (255, 236, 200), .7); halo('destello', (0, 0, 0), .75, (255, 236, 130), .95); act('j', (-.62, -1.2), 163, 'PUNO', 'grito'); return (-.5, -6.6, .9), (0, 0, 1.6), 34


CARGA = dict(dirs=D(brazo_L=(.85, .75, -.25), antebrazo_L=(.10, -.85, .45), mano_L=(0, -1, .3), brazo_R=(-.35, -.95, -.15), antebrazo_R=(.35, -.75, .55), mano_R=(.2, -.8, .5), muslo_L=(.30, -.30, -1), pierna_L=(.05, .55, -1), muslo_R=(-.35, .45, -1), pierna_R=(-.10, .65, -1), pie_L=(.3, -1, -.34), pie_R=(-.6, -.7, -.5)), rot={'torso': ((0, 0, 1), 14), 'pecho': [((0, 0, 1), 24), ((1, 0, 0), 10)], 'cabeza': ((0, 0, 1), -30)}, curl=(1, 1))


def g2(sc, cam, r, tex):
    j = r['j']; b = capta(j, 'PUNO', True); a = capta(j, CARGA, True); T0 = PLANOS['g2'][0]; h = [bpy.data.objects['la_roca_a'], bpy.data.objects['la_roca_b']]; ent = bpy.data.objects['entera']; cas = obs('cascote'); g = np.random.default_rng(9); vel = [(g.normal() * 2.3, g.uniform(-4.2, .6), g.uniform(1.2, 6.0), g.uniform(-600, 600)) for _ in cas]; org = [(.12 + g.normal() * .35, 1.05, 1.25 + g.normal() * .4) for _ in cas]; pol, de = bpy.data.objects['polvo'], bpy.data.objects['destello']; piv = Vector((.12, 2.15, -.1)); fon = [(o, o.matrix_world.copy()) for o in obs('cielo', 'monte')]
    bpy.data.objects['pasto'].scale.x = 2.2
    def f(t):
        s = t + T0 - GOLPE; k = entra(s, -.24, 0, 2); mezcla(j, a, b, k); dy = .16 * sua(s, -.86, -.24) * (1 - k); j.location = (-.62 + .10 * k, -1.25 - dy + 1.95 * k, 0); bpy.context.view_layer.update()
        roto = s >= 0; ent.hide_render = roto; esconde(h, not roto); esconde(cas, not roto); pol.hide_render = not roto
        if roto:
            for i, (o, sg) in enumerate(zip(h, (1, -1))): x = sale(s, 0, .8, 3); o.matrix_world = Matrix.Translation(Vector((sg * (.10 + .60 * x), 0, 0))) @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(sg * (2 + 17 * x)), 4, 'Y') @ Matrix.Translation(-piv)
            for o, v, q in zip(cas, vel, org): z = q[2] + v[2] * s - 5.5 * s * s; o.location = (q[0] + v[0] * s, q[1] + v[1] * s, max(z, .04)); o.rotation_euler = (math.radians(v[3] * s), math.radians(v[3] * .7 * s), 0)
            e = .6 + 1.3 * sale(s, 0, .7); pol.matrix_world = Matrix.Translation((.12, 1.0, 1.1)) @ Matrix.Scale(e, 4) @ Matrix.Translation((-.12, -1.2, -1.0))
        p = j.matrix_world @ j.pose.bones['mano.L'].tail; de.location = p + Vector((.22, 0, 0) if s < .10 else (0, -.12, 0)); de.rotation_euler = (0, 0, math.radians(-90 if s < .10 else 0)); e = (.16 + .34 * sua(s, -.8, -.1)) * (1 + .12 * math.sin(s * 60)) if s < 0 else 1.5 * (1 - sua(s, .1, .6)); de.scale = (max(e, .001),) * 3; de.hide_render = s < -.05
        if s < .10:                                          # de lado: se lee el golpe
            q = sua(s, -.87, 0); yaw = -90; cy = -.95 + .15 * q + 1.55 * k; camara(cam, (-6.3 + .7 * q, cy - .05, .78), (0, cy, 1.36 + .06 * q), 32, -4 * q)
        else:                                                # corte por detras: la roca se abre en dos
            z = sale(s, .10, .9); yaw = 7; camara(cam, mz((.95, -6.6, .55), (1.05, -8.4, .80), z), mz((.02, .8, 1.80), (.02, .8, 1.85), z), 32)
        for o, m in fon: o.matrix_world = Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Diagonal((1.12, 1, 1, 1)) @ m
    return f


# ---------- plano 3: el protagonista ----------
def set_prota(act):
    E._campo((.35, 3.0)); act('p', (-.12, -.2), 6, hoja.IDLE, 'chill'); return (0, -6.6, .8), (0, 0, 1.5), 34


def g3(sc, cam, r, tex):
    p = r['p']; a = capta(p, hoja.IDLE); m = capta(p, {**hoja.IDLE, 'rot': {'torso': ((0, 0, 1), 16), 'pecho': ((0, 0, 1), 20), 'cuello': ((0, 0, 1), 14), 'cabeza': [((0, 0, 1), 34), ((1, 0, 0), -16)]}}); q = capta(p, {**hoja.IDLE, 'dirs': {**hoja.IDLE['dirs'], 'brazo.L': (.30, .02, -1), 'brazo.R': (-.30, .02, -1)}, 'rot': {'cabeza': ((1, 0, 0), 5)}, 'curl': (.9, .9)})
    def f(t):
        P.set_face('chill' if t < .95 else 'susto', tex); k, k2 = rebote(t, .42, .72, 1.2), rebote(t, 1.22, 1.45, 1.6)
        mezcla(p, a, m, k) if t < 1.22 else mezcla(p, m, q, k2)
        tr = sua(t, 1.45, 1.6); p.location.x = -.12 + .006 * tr * math.sin(t * 95); pb = p.pose.bones['cola1']; gira(p, 'cola1', (0, 0, 1), 16 * math.sin(t * 5))
        z = rebote(t, 1.27, 1.52, 1.1); s = t * .10; camara(cam, mz((.02, -6.9 + s, .75), (-.12, -2.25 + s, 1.50), z), mz((.03, 0, 1.62), (-.12, 0, 1.60), z), 34, 5 * z)
    return f


# ---------- plano 4: se desmaya en la cocina ----------
def g4(sc, cam, r, tex):
    p = r['p']; T0 = PLANOS['g4'][0]; a = capta(p, SENTADO); d = {**SENTADO['dirs'], **D(brazo_L=(.75, -.25, -1), brazo_R=(-.75, -.25, -1), antebrazo_L=(-.55, -.7, -.35), antebrazo_R=(.55, -.7, -.35))}; ins = capta(p, {**SENTADO, 'dirs': d, 'rot': {'cabeza': ((1, 0, 0), -13), 'pecho': ((1, 0, 0), -7)}, 'curl': (1, 1)})
    tie = capta(p, {**SENTADO, 'dirs': {**SENTADO['dirs'], **D(brazo_L=(.35, -.9, -.25), brazo_R=(-.35, -.9, -.25), antebrazo_L=(.05, -1, .25), antebrazo_R=(-.05, -1, .25), mano_L=(0, -1, .3), mano_R=(0, -1, .3), pierna_L=(.04, -.75, -.7), pierna_R=(-.04, -.75, -.7))}, 'curl': (.02, .02)}); base = p.matrix_world.copy(); pec = p.pose.bones['pecho']
    for n in ('cuello', 'hombro.L', 'hombro.R'): p.data.bones[n].inherit_scale = 'NONE'
    chan = [bpy.data.objects[n] for n in p.children_names if False] if hasattr(p, 'children_names') else [o for o in p.children if o.name.startswith(('suela.L', 'tira.L'))]; c0 = np.mean([v.co for v in chan[0].data.vertices], 0); CAE, PUM = 8.86 - T0, 9.36 - T0; suelta = []
    def f(t):
        P.set_face('decidido' if t < .18 else 'dolor' if t < 1.02 else 'susto', tex); w = 2 * math.pi * (1.9 + 1.6 * t); re = (.5 - .5 * math.cos(w * t * .9)) if t < 1.02 else 0; tz = rebote(t, 1.02, 1.16, 2.2)
        if t < 1.02: mezcla(p, a, ins, re * (.55 + .45 * c01(t)))
        else: mezcla(p, ins, tie, tz)
        e = 1 + .16 * re * (.5 + .5 * c01(t)) + (.10 * (1 - sua(t, CAE, PUM)) if t >= 1.02 else 0); pec.scale = (e, e, e)
        an = -84 * entra(t, CAE, PUM, 2.2) - 6 * sale(t, PUM, PUM + .15) + (3 * math.sin((t - 1.02) * 34) * (1 - sua(t, 1.02, 1.5)) if t > 1.02 else 0); kk = entra(t, CAE, PUM, 2.2); hop = .10 * max(0, math.sin(math.pi * c01((t - PUM) / .20))); piv = Vector((-.78, .28, .45)); mov = Vector((-.04 * kk, -.55 * kk, -.55 * kk + hop))
        p.matrix_world = Matrix.Translation(piv + mov) @ Matrix.Rotation(math.radians(an), 4, 'Y') @ Matrix.Translation(-piv) @ base
        if t >= PUM and chan:                              # la chancla sale volando
            if not suelta:
                bpy.context.view_layer.update(); suelta.append(p.matrix_world @ p.pose.bones['pie.L'].tail)
                for o in chan:
                    for mo in [m_ for m_ in o.modifiers if m_.type == 'ARMATURE']: o.modifiers.remove(mo)
                    o.parent = None
            s = t - PUM; o0 = suelta[0]; q = Vector((o0.x + .75 * s, o0.y - 1.3 * s, max(o0.z + 3.6 * s - 5.2 * s * s, .05)))
            for o in chan: o.matrix_world = Matrix.Translation(q) @ Matrix.Rotation(math.radians(620 * s), 4, (.8, .3, .2)) @ Matrix.Translation(-Vector(c0))
        z = sua(t, 0, 1.0); k = sua(t, CAE - .02, PUM + .05); camara(cam, mz(mz((-.40, -4.4, 1.25), (-.52, -3.0, 1.22), z), (-.92, -5.4, 1.0), k), mz(mz((-.45, 0, 1.25), (-.55, 0, 1.18), z), (-.98, 0, .92), k), 36, -4 * z * (1 - k))
    return f


ARMA = dict(g1=('lago', g1), g2=(set_punetazo, g2), g3=(set_prota, g3), g4=('cocina', g4))

if __name__ == '__main__':
    out, n = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: int(a[a.index(k) + 1]) if k in a else d; H = op('--res', 1920); os.makedirs(out, exist_ok=True)
    s0, s1 = PLANOS[n]; f0, f1 = round(s0 * FPS), round(s1 * FPS); de, ha, paso = op('--de', 0), op('--a', f1 - f0), op('--paso', 1); t = time.time()
    sc, cam = E.monta(ARMA[n][0], out); f = ARMA[n][1](sc, cam, {q: bpy.data.objects[x] for q, x in sc['rigs'].items()}, out); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; sc.cycles.samples = op('--muestras', 10); sc.render.threads_mode = 'FIXED'; sc.render.threads = op('--hilos', 1)
    for i in range(f1 - f0):                                # se recorre todo: hay estados que dependen del dibujo anterior
        ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png'); f(i / FPS)
        if i < de or i >= ha or (i - de) % paso: continue
        sc.render.filepath = ruta; bpy.ops.render.render(write_still=True)
    print(n, f1 - f0, 'dibujos', round(time.time() - t, 1), 's', flush=True)
