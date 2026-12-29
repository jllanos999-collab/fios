"""Los personajes en movimiento: cara, poses y pies en el suelo. Fi(tipo) sirve para el protagonista en cualquier etapa, los cinco y Ocaso."""
import types
sys_ = __import__('sys'); sys_.modules.setdefault('linea', types.ModuleType('linea'))
from lugares import *
import base as BA
from base import Fig, espejo, CORRE, ANDA
from cara import face as _face
CARAS = f'{AQUI}/entrega/caras'; TEX_ = ['']; HER = ('civil', 'combate', 'aprendiz', 'chispa', 'caballero', 'supernova'); TODOS = []
ARMAS = dict(itzel=('it_daga', 'it_mango'), nara=('na_arco', 'na_cuerda'), ciro=('ci_lanza', 'ci_punta'), bruno=('br_mazo', 'br_mango'), tadeo=(), ocaso=()); ARMA_H = ('tb_ancla', 'tb_una', 'tb_gema')
con_ = lambda b, dirs=None, rot=None, **k: {**b, 'dirs': {**b['dirs'], **(dirs or {})}, 'rot': {**b.get('rot', {}), **(rot or {})}, **k}
CD = dict(cola1=(0, 1, -.25), cola2=(0, 1, .02))


class Fi(Fig):
    def __init__(s, tipo, xy=(0, 0), g=0, esc=1., arma=True, z=0.):
        s.t, s.her, s.lee, s.c = tipo, tipo in HER, False, {}; s.r = rig = trae(tipo); rig.scale = rig.scale * esc; s.esc = esc; s.quieto = PARADO; capta(rig, PARADO); rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
        s.rec = [(b, q, .045 * esc if q == 'tail' else .085 * esc) for b in ('pie.L', 'pie.R') for q in ('head', 'tail')]; s.partes = [o for o in rig.children]; s.base = {o.name: o.hide_render for o in s.partes}; s.xy, s.g, s.z = xy, g, z
        s.m = next(m for o in s.partes for m in o.data.materials if m and m.node_tree and 'CARA' in m.node_tree.nodes); s.ex = None
        if tipo in ('combate', 'aprendiz'): [setattr(o, 'hide_render', True) for o in s.partes if 'brazal' in o.name]
        if not arma: [setattr(o, 'hide_render', True) for o in s.partes if o.name.startswith(ARMA_H + ARMAS.get(tipo, ()))]
        s.base = {o.name: o.hide_render for o in s.partes}; TODOS.append(s); s.cara('decidido')
    def cap(s, p):
        if id(p) not in s.c:
            c = capta(s.r, {k: v for k, v in p.items() if k != 'dedo'})
            if p.get('dedo'): d = capta(s.r, {**{k: v for k, v in p.items() if k != 'dedo'}, 'curl': (0, 0)}); c = {n: d[n] if n in (f'd0a.{p["dedo"]}', f'd0b.{p["dedo"]}') else v for n, v in c.items()}
            s.c[id(p)] = (c, p)
        return s.c[id(p)][0]
    def cara(s, e):
        if e == s.ex: return
        s.ex = e
        if s.her:
            p = f'{TEX_[0]}/cara_{e}.png'
            if not os.path.exists(p): _face(e, p)
        else: p = f'{CARAS}/{s.t}_{e}.png'
        s.m.node_tree.nodes['CARA'].image = bpy.data.images.load(p, check_existing=True)
    def ve(s, si=True): [setattr(o, 'hide_render', not si or s.base[o.name]) for o in s.partes]
    def pone(s, a, b=None, k=0., x=None, y=None, g=None, z=None, sube=0., inclina=0., cara=None, pisa=True):
        mezcla(s.r, s.cap(a), s.cap(b if b is not None else a), k); s.va(x, y, g, z, sube, inclina, pisa); s.cara(cara) if cara else None
    def va(s, x=None, y=None, g=None, z=None, sube=0., inclina=0., pisa=True): s.pon(s.xy[0] if x is None else x, s.xy[1] if y is None else y, s.g if g is None else g, s.z if z is None else z, pisa, sube, inclina)
    def pasos(s, t, K, cara=None, **q): s.llega(t, K); s.va(**q); s.cara(cara) if cara else None
    def pon(s, x, y, g=0, z=0., pisa=True, sube=0., inclina=0.):
        r = s.r; r.rotation_euler = (Matrix.Rotation(rad(g), 3, 'Z') @ Matrix.Rotation(rad(inclina), 3, 'X')).to_euler(); r.location = (x, y, 0); bpy.context.view_layer.update(); r.location.z = z + sube + (max(q - (r.matrix_world @ getattr(r.pose.bones[b], e)).z for b, e, q in s.rec) if pisa else 0); bpy.context.view_layer.update()
    def rueda(s, u, poses, base=None, k=1., **q): s.ciclo(u, poses, base, k); s.va(**q)
    def punta(s, q='R'): return s.r.matrix_world @ s.r.pose.bones['d0b.' + q].tail
    def toca(s, p, q='R'): s.r.location += Vector(p) - s.punta(q); bpy.context.view_layer.update()
    def mano(s, q='R', k=1.6): b = s.r.pose.bones['mano.' + q]; return s.r.matrix_world @ (b.head.lerp(b.tail, k))


# ---------- poses ----------
PARADO = dict(dirs={**D(brazo_L=(.50, .06, -1), brazo_R=(-.50, .06, -1), antebrazo_L=(.22, -.22, -1), antebrazo_R=(-.22, -.22, -1), mano_L=(.05, -.2, -1), mano_R=(-.05, -.2, -1), muslo_L=(.18, -.02, -1), muslo_R=(-.18, -.02, -1), pierna_L=(.06, .04, -1), pierna_R=(-.06, .04, -1)), **CD}, rot={}, curl=(.5, .5))
ARRIBA = {'cabeza': ((1, 0, 0), -16)}; ABAJO = {'cabeza': ((1, 0, 0), 18)}
MIRA_AR = con_(PARADO, rot=ARRIBA)
PELEA = con_(PARADO, D(brazo_L=(.42, -.55, -.75), brazo_R=(-.60, .10, -.70), antebrazo_L=(-.10, -.75, .75), antebrazo_R=(.12, -.80, .62), mano_L=(-.1, -.6, .8), mano_R=(.1, -.6, .8), muslo_L=(.24, -.42, -1), muslo_R=(-.26, .26, -1), pierna_L=(.06, .22, -1), pierna_R=(-.10, .38, -1)), curl=(1, 1))
CUBRE = con_(PARADO, D(brazo_L=(.40, -.75, .05), brazo_R=(-.40, -.75, .05), antebrazo_L=(-.40, -.45, .85), antebrazo_R=(.40, -.50, .80), mano_L=(-.3, -.2, 1), mano_R=(.3, -.2, 1), muslo_L=(.30, -.50, -.90), muslo_R=(-.30, .20, -.95), pierna_L=(.02, .45, -.9), pierna_R=(-.06, .55, -.85)), rot={'cabeza': ((1, 0, 0), 10), 'torso': ((1, 0, 0), 10)}, curl=(1, 1))
FIRME_ = con_(PARADO, D(brazo_L=(.46, .12, -1), brazo_R=(-.46, .12, -1), antebrazo_L=(.30, -.20, -1), antebrazo_R=(-.30, -.20, -1), muslo_L=(.26, -.06, -1), muslo_R=(-.26, .02, -1)), curl=(1, 1))
CRUZA = con_(PARADO, D(brazo_L=(.50, -.30, -.85), antebrazo_L=(-.85, -.55, .10), mano_L=(-1, -.2, .1), brazo_R=(-.50, -.30, -.85), antebrazo_R=(.85, -.62, .02), mano_R=(1, -.2, .1), muslo_L=(.20, -.05, -1), muslo_R=(-.20, .02, -1)), curl=(.7, .7))
SENALA = con_(PARADO, D(brazo_R=(-.45, -.85, .05), antebrazo_R=(-.15, -1, .10), mano_R=(-.1, -1, .05)), curl=(.6, 1), dedo='R')
TAZA = con_(PARADO, D(brazo_L=(.30, -.45, -.85), antebrazo_L=(-.45, -.90, .10), mano_L=(-.7, -.6, .1), brazo_R=(-.45, -.20, -.90), antebrazo_R=(.40, -.85, .35), mano_R=(.4, -.7, .4)), curl=(.6, .5))
COME = con_(TAZA, D(brazo_R=(-.55, -.55, -.55), antebrazo_R=(.55, -.30, .85), mano_R=(.6, 0, .7)))
SUBE = con_(PARADO, D(muslo_L=(.08, -.95, -.40), pierna_L=(.02, .05, -1), pie_L=(0, -1, -.1), muslo_R=(-.08, .22, -1), pierna_R=(-.02, .30, -1), pie_R=(0, -.8, -.6), brazo_L=(.35, .45, -.85), antebrazo_L=(.10, -.55, -.75), brazo_R=(-.35, -.50, -.80), antebrazo_R=(.05, -.95, .15), mano_R=(0, -.9, .3)), rot={'torso': ((1, 0, 0), 9)}, curl=(.9, .9))
SUBE_M = con_(SUBE, D(muslo_L=(.08, -.40, -.95), pierna_L=(.02, .22, -1), pie_L=(0, -1, -.25), muslo_R=(-.08, -.45, -.90), pierna_R=(-.02, .75, -.75), pie_R=(0, -.6, -.8), brazo_L=(.38, .05, -.95), brazo_R=(-.38, -.05, -.95), antebrazo_L=(.10, -.70, -.45), antebrazo_R=(-.10, -.70, -.45)))
ESC = [SUBE, SUBE_M, espejo(SUBE), espejo(SUBE_M)]
_bz = {k: v for k, v in TAZA['dirs'].items() if k.startswith(('brazo.L', 'antebrazo.L', 'mano.L'))}; ESCB = [con_(p, _bz) for p in ESC]
GATEA = dict(dirs={**D(brazo_L=(.15, -.75, -.75), antebrazo_L=(.02, -.55, -.85), mano_L=(0, -1, -.1), brazo_R=(-.15, -.35, -.95), antebrazo_R=(-.02, -.35, -.95), mano_R=(0, -1, -.1), muslo_L=(.10, -.55, -.85), pierna_L=(.02, .95, -.35), pie_L=(0, .4, -1), muslo_R=(-.10, -.10, -1), pierna_R=(-.02, 1, -.15), pie_R=(0, .4, -1)), **CD}, rot={'torso': ((1, 0, 0), 50), 'pecho': ((1, 0, 0), 18), 'cabeza': ((1, 0, 0), -58)}, curl=(.1, .1))
GATEB = con_(espejo(GATEA), CD)
RODI = con_(PARADO, D(brazo_L=(.35, -.35, -.90), antebrazo_L=(.02, -.45, -.85), mano_L=(0, -.6, -.8), brazo_R=(-.35, -.35, -.90), antebrazo_R=(-.02, -.45, -.85), mano_R=(0, -.6, -.8), muslo_L=(.24, -.55, -.80), pierna_L=(.04, .95, -.30), pie_L=(0, .5, -.9), muslo_R=(-.24, -.45, -.88), pierna_R=(-.04, .95, -.30), pie_R=(0, .5, -.9)), rot={'torso': ((1, 0, 0), 20), 'cabeza': ((1, 0, 0), 4)}, curl=(.3, .3))
SALTO = con_(PARADO, D(brazo_L=(.95, -.15, .45), brazo_R=(-.95, -.15, .45), antebrazo_L=(.55, -.45, .80), antebrazo_R=(-.55, -.45, .80), mano_L=(.4, -.3, .9), mano_R=(-.4, -.3, .9), muslo_L=(.30, -.95, -.25), pierna_L=(.05, .20, -1), muslo_R=(-.25, .30, -.95), pierna_R=(-.05, .85, -.55)), rot=ARRIBA, curl=(.1, .1))
AGACHA = con_(PARADO, D(brazo_L=(.40, .45, -.85), brazo_R=(-.40, .45, -.85), antebrazo_L=(.15, -.10, -1), antebrazo_R=(-.15, -.10, -1), muslo_L=(.22, -.85, -.55), muslo_R=(-.22, -.85, -.55), pierna_L=(.02, .65, -.75), pierna_R=(-.02, .65, -.75)), rot={'torso': ((1, 0, 0), 26), 'cabeza': ((1, 0, 0), -22)}, curl=(.6, .6))
PUNO = con_(PELEA, D(brazo_L=(.12, -1, .06), antebrazo_L=(.02, -1, .04), mano_L=(0, -1, 0), brazo_R=(-.50, .45, -.70), antebrazo_R=(.25, -.70, .60), mano_R=(.2, -.6, .8)), {'torso': ((0, 0, 1), -22), 'cabeza': ((0, 0, 1), 16)}); PUNO2 = espejo(PUNO)
EMPUJA = con_(PARADO, D(brazo_L=(.72, -.12, .55), brazo_R=(-.72, -.12, .55), antebrazo_L=(.10, -.12, 1), antebrazo_R=(-.10, -.12, 1), mano_L=(.15, .2, 1), mano_R=(-.15, .2, 1), muslo_L=(.42, -.35, -.90), muslo_R=(-.42, -.35, -.90), pierna_L=(.05, .35, -1), pierna_R=(-.05, .35, -1)), rot={'cabeza': ((1, 0, 0), 6)}, curl=(.1, .1))
VUELA = con_(SALTO, D(brazo_L=(.90, -.55, .35), antebrazo_L=(.7, -.8, .3), brazo_R=(-.85, -.70, .20), antebrazo_R=(-.6, -.9, .3), muslo_L=(.45, -1, .05), pierna_L=(.2, -.8, -.4), muslo_R=(-.40, -.95, -.15), pierna_R=(-.2, -.75, -.55)), rot={'torso': ((1, 0, 0), 24), 'cabeza': ((1, 0, 0), 10)})
SENTADO_ = con_(PARADO, {k: v for k, v in E.SENTADO['dirs'].items()} | dict(cola1=(.9, .3, .15), cola2=(1, .1, .3)), curl=(.6, .6))
SUELO = con_(PARADO, D(muslo_L=(.40, -1, .10), pierna_L=(.02, -.75, -.60), pie_L=(.2, -1, .3), muslo_R=(-.36, -.80, .55), pierna_R=(-.05, -.55, -.85), pie_R=(-.1, -1, 0), brazo_L=(.45, .60, -.80), antebrazo_L=(.10, .15, -1), mano_L=(.2, .8, -.3), brazo_R=(-.45, -.35, -.80), antebrazo_R=(.15, -.80, .25), mano_R=(.1, -.8, .4)) | dict(cola1=(.8, .6, .05), cola2=(1, .4, .1)), rot={'cabeza': ((1, 0, 0), -10), 'torso': ((1, 0, 0), -8)}, curl=(.2, .9))
ALZA_C = con_(PARADO, D(brazo_R=(-.30, -.75, .55), antebrazo_R=(.05, -.70, .85), mano_R=(.1, -.5, 1), brazo_L=(.45, .05, -.95), antebrazo_L=(.10, -.20, -1), muslo_L=(.28, -.30, -1), muslo_R=(-.28, .25, -1), pierna_R=(-.08, .35, -1)), rot=ARRIBA, curl=(.4, 1))
TRIUNFO = con_(FIRME_, D(brazo_R=(-.25, -.10, 1), antebrazo_R=(.02, -.05, 1), mano_R=(0, 0, 1)), rot=ARRIBA, curl=(1, 1))
# Ocaso
ALTIVO = con_(PARADO, D(brazo_L=(.62, .04, -.95), antebrazo_L=(.42, -.45, -.80), mano_L=(.3, -.5, -.7), brazo_R=(-.62, .04, -.95), antebrazo_R=(-.42, -.45, -.80), mano_R=(-.3, -.5, -.7)), rot={'cabeza': ((1, 0, 0), 12)}, curl=(.35, .35))
PINZA = con_(ALTIVO, D(brazo_R=(-.65, -.45, .10), antebrazo_R=(-.35, -.35, .95), mano_R=(-.1, -.3, 1)), rot={'cabeza': [((0, 1, 0), -8), ((0, 0, 1), -18)]}, curl=(.35, .30)); PINZA2 = con_(PINZA, curl=(.35, .85))
DEDO = con_(ALTIVO, D(brazo_R=(-.35, -.90, -.10), antebrazo_R=(.10, -.92, -.42), mano_R=(.18, -.80, -.62)), rot={'cabeza': ((1, 0, 0), 22), 'torso': ((1, 0, 0), 14)}, curl=(.35, 1), dedo='R')
EMPUJE = con_(ALTIVO, D(brazo_R=(-.35, -.95, .05), antebrazo_R=(-.05, -1, -.10), mano_R=(0, -.75, .75), brazo_L=(.7, .2, -.7)), rot={'cabeza': ((1, 0, 0), 16)}, curl=(.4, .1))
LADEA = con_(ALTIVO, rot={'cabeza': [((0, 1, 0), 16), ((1, 0, 0), 14)]}); BAJO_ = {'cabeza': ((1, 0, 0), 26)}
DEJA = con_(ALTIVO, D(brazo_L=(.75, -.25, -.55), antebrazo_L=(.70, -.60, .15), mano_L=(.6, -.6, .4), brazo_R=(-.75, -.25, -.55), antebrazo_R=(-.70, -.60, .15), mano_R=(-.6, -.6, .4)), curl=(.1, .1))


# ---------- utileria ----------
class Estrellita:
    """La estrella que le toco cuidar: puntas gorditas, dos ojos y brillo."""
    def __init__(s, k=.15):
        V = [(0, -.42, 0), (0, .42, 0)] + [((1. if i % 2 == 0 else .56) * sen(i * pi / 5), 0, (1. if i % 2 == 0 else .56) * cos(i * pi / 5)) for i in range(10)]; F = [(e, 2 + i, 2 + (i + 1) % 10) for e in (0, 1) for i in range(10)]
        s.k = k; o = objeto('estr', V, F, luz('estr_m', (255, 236, 130)), th=.07); oj = luz('estr_o', (40, 26, 60)); bl = luz('estr_b', (255, 255, 255)); ch = luz('estr_c', (255, 170, 120)); P_ = [o]
        for q in (-1, 1): P_ += [bola(f'eo{q}', (q * .20, -.40, .06), .10, oj, 0, 1.45, 12), bola(f'eb{q}', (q * .20 + .03, -.49, .12), .035, bl, 0, 1, 8), bola(f'ec{q}', (q * .36, -.30, -.12), .07, ch, 0, .6, 8)]
        s.e = BA.vacio('estr_v', P_); s.h = halo('estr_h', (0, 0, 0), 3.4 * k, (255, 224, 120), .75); s.P = P_; s.oj = [p for p in P_ if p.name.startswith('eo')]
    def pon(s, c, t=0., k=1., g=0., gz=0., br=1.):
        q = s.k * max(.001, k); s.e.location = c; s.e.scale = (q * (1 + .05 * sen(t * 8)), q, q * (1 - .05 * sen(t * 8))); s.e.rotation_euler = (0, rad(g + 6 * sen(t * 3)), rad(gz)); s.h.location = Vector(c) + Vector((0, .12, 0)); s.h.scale = (max(.001, k * br * (1 + .08 * sen(t * 9))),) * 3
        for o in s.oj: o.scale.z = .12 if (t % 2.3) < .10 else 1
        for o in s.P + [s.h]: o.hide_render = k <= .01


class Control:
    def __init__(s, k=1.):
        m = M('ctl', (52, 54, 70)); mb = M('ctl_b', (236, 240, 250), tono=False); s.rojo = luz('ctl_r', (255, 74, 62)); L = [caja('control', (0, 0, 0), (.075, .042, .26), m, .014)] + [caja(f'ctb{i}{j}', (-.02 + .02 * j, -.024, .02 - .03 * i), (.012, .008, .016), mb, .003, th=0) for i in range(4) for j in range(3)]; s.b = cil('ctr', (0, -.018, .095), (0, -.032, .095), .016, s.rojo, th=.002); s.e = BA.vacio('ctl_v', L + [s.b]); s.h = halo('ctl_h', (0, 0, 0), .20, (255, 90, 70), .0 + .8); s.L = L + [s.b]; s.k = k
    def en_mano(s, f, q='R', arr=(0, 0, 1), k=1., brilla=0.):
        c = f.mano(q, 1.5); a = Vector(arr).normalized(); s.e.matrix_world = Matrix.Translation(c + a * .06 + Vector((0, -.03, 0))) @ Vector((0, 0, 1)).rotation_difference(a).to_matrix().to_4x4() @ Matrix.Scale(s.k * k, 4); s.h.location = c + a * .16 * s.k + Vector((0, -.05, 0)); s.h.scale = (max(.001, brilla),) * 3; s.ve(k > .01)
    def ve(s, si): [setattr(o, 'hide_render', not si) for o in s.L + [s.h]]


def bolas(pre, n, col, r=.03): m = luz(pre, col); return [bola(f'{pre}{i}', (0, 0, -9), r * (.5 + .5 * ((i * .618) % 1)), m, 0, 1, 8) for i in range(n)]
def estalla(B, s, c, v=2.4, d=.7, g=4., sem=3):
    """Chispas o pedazos que salen de c desde s = 0."""
    r = np.random.default_rng(sem)
    for o in B:
        a, e, w = r.uniform(0, 2 * pi), r.uniform(-.2, 1), r.uniform(.4, 1); y = max(0, s); o.hide_render = not 0 <= s < d; o.location = (c[0] + v * w * cos(a) * y, c[1] - .35 * v * w * abs(sen(a)) * y, c[2] + v * e * y - g * y * y); o.scale = ((1 - c01(y / d))**.5 + .01,) * 3
def junta(B, s, c, r0=1.6, d=.8, sem=5):
    """Chispas que entran hacia c; s va de 0 a d."""
    r = np.random.default_rng(sem)
    for o in B: a, w, f = r.uniform(0, 2 * pi), r.uniform(.5, 1), r.uniform(0, .5); u = c01((s / d - f) / .5); o.hide_render = not 0 < u < 1; q = r0 * w * (1 - u**2); a += 2 * u; o.location = (c[0] + q * cos(a), c[1] - .15, c[2] + q * sen(a))


class Destello:
    """Fogonazo con rayos para cambiar de armadura."""
    def __init__(s, col=(150, 226, 255), r=2.6): s.h, s.w = halo('fog', (0, 0, 0), r, col, .95), halo('fog2', (0, 0, 0), r * .55, (255, 255, 255), 1.); s.d = destello('fogd', (0, 0, 0), r * .9, luz('fogd_m', (255, 255, 255)), .05)
    def pon(s, c, k):
        for o, y in ((s.h, 0), (s.w, -.05), (s.d, -.1)): o.location = Vector(c) + Vector((0, y, 0)); o.scale = (max(.001, k),) * 3; o.hide_render = k <= .02


def onda(n='onda', col=(255, 170, 90), r=1.): return ondas(n, (0, 0, 0), (r,), luz(n + '_m', col), .05, 1.)
def ye(o, i, v): o.hide_render = not v
con_cam = lambda cam, a, b, k, c, d, l=34, l2=None, la=0, lb=None, t=0, r=0: camara(cam, tuple(Vector(mz(a, b, k)) + Vector((0, 0, r * cos(t * 90)))), mz(c, d, k), l + ((l2 or l) - l) * k, la + ((lb if lb is not None else la) - la) * k)
