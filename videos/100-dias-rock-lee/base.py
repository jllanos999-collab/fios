"""Motor comun de los planos del cuerpo. Cada cuerpo_X.py define s_plano(act) (escenario y actores) y g_plano(c) que devuelve f(t)."""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
import gancho as G
from gancho import *
import linea as T_
import hoja


def espejo(p):
    """La misma pose del otro lado."""
    q = lambda n: n[:-1] + {'L': 'R', 'R': 'L'}[n[-1]] if n[-2:] in ('.L', '.R') else n; r = {}
    for n, v in p.get('rot', {}).items(): r[q(n)] = [((e[0], -e[1], -e[2]), g) for e, g in (v if isinstance(v, list) else [v])]
    return {**p, 'dirs': {q(n): (-v[0], v[1], v[2]) for n, v in p['dirs'].items()}, 'rot': r, 'curl': tuple(p.get('curl', (.25, .25)))[::-1]}


class Fig:
    """Un personaje: cambia de pose con curvas, pisa el suelo y se deja mover."""
    def __init__(s, rig, lee):
        s.r, s.lee, s.c = rig, lee, {}; s.quieto = L.QUIETO if lee else hoja.IDLE; capta(rig, s.quieto); rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, 0); S.apoya(rig, 0); bpy.context.view_layer.update(); s.rec = [(b, q, (rig.matrix_world @ getattr(rig.pose.bones[b], q)).z) for b in ('pie.L', 'pie.R') for q in ('head', 'tail')]; s.hue = guarda(rig)
    def cap(s, p):
        if id(p) not in s.c: s.c[id(p)] = (capta(s.r, p), p)
        return s.c[id(p)][0]
    def cara(s, e, tex): L.cara_l(e, tex) if s.lee else P.set_face(e, tex)
    def mix(s, a, b, k): mezcla(s.r, a, b, k)
    def llega(s, t, K):
        """K = [pose, (segundo, pose, duracion, curva)...]: va pasando de una a otra."""
        a = s.cap(K[0]); H = [s.cap(q[1]) for q in K[1:]]
        for q, h in zip(K[1:], H):
            if t < q[0]: break
            k = (q[3] if len(q) > 3 else sua)(t, q[0], q[0] + q[2])
            if t < q[0] + q[2]: mezcla(s.r, a, h, k); return
            a = h
        mezcla(s.r, a, a, 0)
    def ciclo(s, u, poses, base=None, k=1.):
        """Bucle suave entre poses; u en vueltas. Con base mezcla hacia ella (k = cuanto bucle)."""
        n = len(poses); x = (u % 1) * n; i = int(x); f = x - i; H = [s.cap(p) for p in poses]; mezcla(s.r, H[i], H[(i + 1) % n], f)
        if base is not None and k < 1: h = guarda(s.r); b = s.cap(base); mezcla(s.r, b, h, k)
    def pon(s, x, y, g=0, z=0., pisa=True, sube=0., inclina=0., hueso=None):
        r = s.r; r.rotation_euler = (Matrix.Rotation(rad(g), 3, 'Z') @ Matrix.Rotation(rad(inclina), 3, 'X')).to_euler(); r.location = (x, y, z)
        if pisa: bpy.context.view_layer.update(); r.location.z = z + max(q - (r.matrix_world @ getattr(r.pose.bones[b], e)).z + z * 0 for b, e, q in s.rec) + sube if not inclina else z + sube
        else: r.location.z += sube
        bpy.context.view_layer.update()
    def manos_piso(s, x, y, g, z=0., lado=0.):
        """De cabeza, parado de manos."""
        r = s.r; r.rotation_euler = (Matrix.Rotation(rad(g), 3, 'Z') @ Matrix.Rotation(rad(180 + lado), 3, 'Y')).to_euler(); r.location = (x, y, 0); bpy.context.view_layer.update(); h = min((r.matrix_world @ r.pose.bones[b].tail).z for b in ('d1a.L', 'd1a.R', 'mano.L', 'mano.R')); r.location.z = z - h + .012; bpy.context.view_layer.update()
    def en(s, b, q='tail', k=None): b = s.r.pose.bones[b]; return s.r.matrix_world @ (getattr(b, q) if k is None else b.head.lerp(b.tail, k))
    def cola(s, t, a=12, w=7, lado=0):
        """La cola siempre de lado: de canto se lee mal."""
        for b, sube, g in (('cola1', 10, lado + a * sen(t * w)), ('cola2', 0, .45 * lado + 1.3 * a * sen(t * w - .9))):
            R = s.r.data.bones[b].matrix_local.to_3x3(); q = Matrix.Rotation(rad(g), 3, 'Z') @ Matrix.Rotation(rad(sube), 3, 'X'); pb = s.r.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (R.inverted() @ q @ R).to_quaternion()


class C:
    """Lo que recibe cada plano: figuras, camara, segundos de sus palabras."""
    def __init__(c, n, sc, cam, rigs, tex):
        c.n, c.sc, c.cam, c.tex = n, sc, cam, tex; c.t0, c.t1 = T_.PLANOS[n]; c.d = c.t1 - c.t0; c.p = Fig(rigs['p'], False) if 'p' in rigs else None; c.l = Fig(S.EXTRA[0], True) if S.EXTRA else None; c.O = bpy.data.objects
    def en(c, k, p=None, **q): return T_.cu(k, p, **q) - c.t0
    def mira(c, a, b, lente=34, ladeo=0): camara(c.cam, tuple(a), tuple(b), lente, ladeo)


def vacio(name, hijos, c=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); e.location = c
    for o in hijos: o.parent = e; o.matrix_parent_inverse = Matrix.Translation(-Vector(c))
    return e


def nuevos(f):
    """Corre f y devuelve los objetos que agrego."""
    a = set(bpy.data.objects); f(); return [o for o in bpy.data.objects if o not in a and o.parent is None]


def hojas(n=26, col=((104, 168, 78), (150, 196, 86))):
    m = [M(f'hoja_r{i}', c, sombra=False) for i, c in enumerate(col)]; return [objeto(f'hr{i:02d}', [(-.045, 0, 0), (0, 0, .020), (.055, 0, 0), (0, 0, -.020)], [(0, 1, 2, 3)], m[i % 2], th=.004, fuera=False) for i in range(n)]


def remolino(H, t, c, r=.9, alto=1.9, v=1.5):
    g = np.random.default_rng(3)
    for i, o in enumerate(H): u = (g.uniform() + t * .55) % 1; a = 2 * pi * (v * t + g.uniform()); q = r * (.45 + .75 * u) * g.uniform(.8, 1.2); o.location = (c[0] + q * cos(a), c[1] + .7 * q * sen(a), c[2] + alto * u); o.rotation_euler = (a * 2, a, a * 3)


def lentas(F, t, a, b): return a + (b - a) * F(t)
jad = lambda t, w=9., a=.02: 1 + a * sen(t * w)                                                                    # respiracion


# ---------- poses ----------
_e = espejo
JAB = con(L.GUARDIA, D(brazo_L=(.10, -1, .02), antebrazo_L=(-.05, -1, .04), mano_L=(-.02, -1, .02), brazo_R=(-.50, .45, -.70), antebrazo_R=(.25, -.70, .60)), curl=(1, 1)); CRUZ = con(L.GUARDIA, D(brazo_L=(.50, -.35, -.80), antebrazo_L=(-.10, -.75, .70), mano_L=(-.1, -.5, .9), brazo_R=(.10, -1, .04), antebrazo_R=(.10, -1, .04), mano_R=(.05, -1, .02)), {'torso': ((0, 0, 1), 26), 'cabeza': ((0, 0, 1), -20)}, curl=(1, 1))
SELLO = con(L.QUIETO, D(brazo_L=(.60, -.55, -.55), antebrazo_L=(-.62, -.55, .55), mano_L=(-.12, -.25, 1), brazo_R=(-.60, -.55, -.55), antebrazo_R=(.62, -.55, .55), mano_R=(.12, -.25, 1)), curl=(.1, .1)); ENCOGE = con(L.QUIETO, D(brazo_L=(.60, -.10, -.80), antebrazo_L=(.75, -.50, .30), mano_L=(.8, -.4, .15), brazo_R=(-.60, -.10, -.80), antebrazo_R=(-.75, -.50, .30), mano_R=(-.8, -.4, .15)), {'cabeza': ((0, 1, 0), 10)}, curl=(.1, .1))
SENALA = con(L.QUIETO, D(brazo_L=(1, -.25, .12), antebrazo_L=(1, -.20, .25), mano_L=(1, -.2, .2), brazo_R=(-.70, .20, -.75), antebrazo_R=(.75, -.36, -.30), mano_R=(.5, -.8, -.2)), {'cabeza': ((0, 0, 1), 22)}, curl=(.1, 1))
ARRIBA = con(L.QUIETO, D(brazo_L=(.55, -.10, .85), antebrazo_L=(.12, -.15, 1), mano_L=(.1, -.1, 1), brazo_R=(-.55, -.10, .85), antebrazo_R=(-.12, -.15, 1), mano_R=(-.1, -.1, 1), muslo_L=(.24, -.05, -1), muslo_R=(-.24, -.05, -1)), {'cabeza': ((1, 0, 0), -10)}, curl=(1, 1))
PASA = con(S.TROTE, D(brazo_L=(.42, .10, -.95), brazo_R=(-.42, .10, -.95), antebrazo_L=(.02, -.85, -.25), antebrazo_R=(-.02, -.85, -.25), muslo_L=(.04, -.05, -1), pierna_L=(0, .20, -1), pie_L=(.1, -1, -.33), muslo_R=(-.04, -.45, -.95), pierna_R=(0, .95, -.35), pie_R=(0, -.2, -1)))
CORRE = [S.TROTE, PASA, _e(S.TROTE), _e(PASA)]
ANDA_A = con(L.QUIETO, D(muslo_L=(.06, -.42, -1), pierna_L=(.02, -.10, -1), pie_L=(.1, -1, -.10), muslo_R=(-.06, .26, -1), pierna_R=(-.02, .42, -1), pie_R=(0, -.75, -.7), brazo_L=(.30, .35, -1), antebrazo_L=(.12, -.15, -1), brazo_R=(-.30, -.32, -1), antebrazo_R=(-.10, -.55, -1))); ANDA_B = con(L.QUIETO, D(muslo_L=(.05, -.02, -1), pierna_L=(.02, .06, -1), muslo_R=(-.05, -.22, -1), pierna_R=(-.02, .55, -.85), pie_R=(0, -.7, -.7)))
ANDA = [ANDA_A, ANDA_B, _e(ANDA_A), _e(ANDA_B)]
RODILLAS = con(L.QUIETO, D(brazo_L=(.18, -.30, -1), antebrazo_L=(.02, -.10, -1), mano_L=(0, -.4, -1), brazo_R=(-.18, -.30, -1), antebrazo_R=(-.02, -.10, -1), mano_R=(0, -.4, -1), muslo_L=(.28, -.50, -1), pierna_L=(.02, .42, -1), muslo_R=(-.28, -.50, -1), pierna_R=(-.02, .42, -1)), {'torso': ((1, 0, 0), 34), 'pecho': ((1, 0, 0), 14), 'cabeza': ((1, 0, 0), -34)}, curl=(.2, .2))
MANOS2 = _e(S.MANOS); COGE = con(L.QUIETO, D(brazo_L=(.30, -.55, -.80), antebrazo_L=(-.25, -.80, -.30), mano_L=(-.3, -.7, -.5), brazo_R=(-.30, -.55, -.80), antebrazo_R=(.10, -.85, -.35), mano_R=(.2, -.7, -.6), muslo_R=(-.10, -.95, -.40), pierna_R=(.05, -.05, -1), muslo_L=(.06, .05, -1), pierna_L=(.02, .16, -1)), {'torso': ((1, 0, 0), 22), 'cabeza': ((1, 0, 0), -14)}, curl=(.8, .8))
CRUZA = con(L.QUIETO, D(brazo_L=(.50, -.30, -.85), antebrazo_L=(-.85, -.55, .10), mano_L=(-1, -.2, .1), brazo_R=(-.50, -.30, -.85), antebrazo_R=(.85, -.62, .02), mano_R=(1, -.2, .1), muslo_L=(.20, -.05, -1), muslo_R=(-.20, .02, -1)), curl=(.7, .7))


def sin_luces(sc):
    """Todo es color plano: si no se apaga, Cycles arma en cada cuadro un arbol con un millon de triangulos como si fueran lamparas (8 s de mas)."""
    sc.cycles.use_light_tree = False
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'


def solo_solidos():
    """El brillo de dolor es una lona transparente: sin esto le pinta un cuadro de sombra al mono. Dos impactos = cuerpo solido; uno = lona."""
    for m in bpy.data.materials:
        t = m.node_tree; R = [n for n in t.nodes if n.bl_idname == 'ShaderNodeRaycast'] if t else []
        if len(R) != 1 or not R[0].outputs[0].is_linked: continue
        r = R[0]; D_ = [k.to_socket for k in r.outputs[0].links]; di = Vector(r.inputs['Direction'].default_value); o = t.nodes.new('ShaderNodeVectorMath'); o.operation = 'ADD'; o.inputs[1].default_value = di * .002; q = t.nodes.new('ShaderNodeRaycast'); y = t.nodes.new('ShaderNodeMath'); y.operation = 'MULTIPLY'
        t.links.new(r.outputs['Hit Position'], o.inputs[0]); t.links.new(o.outputs[0], q.inputs['Position']); q.inputs['Direction'].default_value = di; q.inputs['Length'].default_value = r.inputs['Length'].default_value; t.links.new(r.outputs[0], y.inputs[0]); t.links.new(q.outputs[0], y.inputs[1])
        for d in D_: t.links.new(y.outputs[0], d)


def anima(n, mod, out, H, de, ha, paso, muestras, hilos, sigue):
    t = time.time(); caras = os.path.join(out, 'caras_' + n); os.makedirs(caras, exist_ok=True); sc, cam = S.monta(getattr(mod, 's_' + n), caras); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; sc.cycles.samples = muestras; sc.render.threads_mode = 'FIXED'; sc.render.threads = hilos; sc.render.use_persistent_data = True
    c = C(n, sc, cam, {q: bpy.data.objects[x] for q, x in sc['rigs'].items()}, S.TEX); f = getattr(mod, 'g_' + n)(c); total = round(c.d * FPS); sin_luces(sc)
    if 'dol1' in bpy.data.objects: solo_solidos()
    for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers]
    t1 = time.time(); k = 0
    for i in range(min(ha, total)):
        ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png'); f(i / FPS)
        if i < de or (i - de) % paso or (os.path.exists(ruta) and sigue): continue
        sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta); k += 1
    print(n, k, 'de', total, 'dibujos; arma', round(t1 - t, 1), 's; total', round(time.time() - t, 1), 's', flush=True)


def corre(mod):
    """python cuerpo_X.py SALIDA plano... [--res --de --a --paso --muestras --hilos --sigue]"""
    out = sys.argv[1]; a = sys.argv[2:]; v = {}
    for k, d in dict(res=1600, de=0, a=9999, paso=1, muestras=6, hilos=1).items():
        if '--' + k in a: i = a.index('--' + k); d = int(a[i + 1]); del a[i:i + 2]
        v[k] = d
    sg = '--sigue' in a; os.makedirs(out, exist_ok=True)
    for n in [x for x in a if x != '--sigue']: anima(n, mod, out, v['res'], v['de'], v['a'], v['paso'], v['muestras'], v['hilos'], sg)

__all__ = [n for n in dir() if not n.startswith('__')]
