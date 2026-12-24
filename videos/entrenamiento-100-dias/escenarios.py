"""Escenarios del video: python escenarios.py SALIDA nombre [nombre...] [--res ALTO] [--blend] [--vacio]
Nombres: roca brazo partida cocina lago piscina gimnasio rio castillo clinica
Necesita entrega/protagonista.blend y entrega/jonathan.blend (los crean hoja.py y jonathan.py)."""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personaje as P, jonathan as J, hoja
from arte import lin
from decorado import *

rad = math.radians
MET = lambda: [M('hierro', (84, 86, 100)), M('blanco_u', (240, 236, 224)), M('rojo_u', (206, 58, 50)), M('azul_u', (52, 92, 170)), M('oro_u', (226, 178, 66)), M('cuero_u', (120, 66, 40)), M('madera_u', manchas((176, 112, 62), (162, 100, 54), 1.6, .5, (1, 7, 1)))]

# ---------- poses propias ----------
D = lambda **k: {a.replace('_', '.'): b for a, b in k.items()}
SENTADO = dict(dirs=D(muslo_L=(.16, -1, -.04), muslo_R=(-.16, -1, -.04), pierna_L=(.04, -.10, -1), pierna_R=(-.04, -.10, -1), brazo_L=(.40, -.30, -1), brazo_R=(-.40, -.30, -1), antebrazo_L=(-.15, -1, -.25), antebrazo_R=(.15, -1, -.25), mano_L=(-.1, -1, -.3), mano_R=(.1, -1, -.3)), curl=(.4, .4), root=(0, 0, -.38))
YESO = {**SENTADO, 'dirs': {**SENTADO['dirs'], **D(brazo_R=(-.55, -.75, -.05), antebrazo_R=(.10, -.30, 1), mano_R=(.05, -.25, 1))}, 'rot': {'cabeza': [((0, 0, 1), -16), ((1, 0, 0), 8)]}}
ROTO = dict(dirs=D(brazo_R=(-.10, -1, .12), antebrazo_R=(-.75, .25, .80), mano_R=(-.3, -.5, -1), brazo_L=(.8, .5, .5), antebrazo_L=(.3, -.2, 1), mano_L=(.2, -.2, 1), muslo_L=(.20, .50, -1), pierna_L=(.05, .6, -1), muslo_R=(-.2, -.75, -.8), pierna_R=(-.05, .20, -1)), rot={'pecho': ((0, 0, 1), 14), 'cabeza': [((0, 0, 1), -62), ((1, 0, 0), 4)]}, curl=(.05, 1), root=(0, 0, -.10))
FLOTA = dict(dirs=D(brazo_L=(.8, -.2, .75), antebrazo_L=(.35, -.5, 1), mano_L=(.1, -.6, .7), brazo_R=(-.8, -.1, .75), antebrazo_R=(-.2, -.4, 1), mano_R=(-.4, -.4, .7), muslo_L=(.3, -.35, -1), pierna_L=(.1, .6, -1), muslo_R=(-.25, .1, -1), pierna_R=(-.1, .7, -.9)), curl=(.2, .2), root_rot=((0, 1, 0), -16), rot={'cabeza': ((0, 1, 0), 14)})
CAMINA = dict(dirs=D(brazo_L=(.9, -.4, .10), antebrazo_L=(.5, -.8, .25), mano_L=(.5, -.8, 0), brazo_R=(-.9, .1, .05), antebrazo_R=(-.8, -.5, .2), mano_R=(-.8, -.5, 0), muslo_L=(.08, -.5, -1), pierna_L=(0, .1, -1), muslo_R=(-.08, .2, -1), pierna_R=(0, .5, -1)), curl=(.1, .1))
BOXEO = dict(dirs=D(brazo_R=(-.35, -.55, -.75), antebrazo_R=(.30, -.55, .90), mano_R=(.1, -.5, 1), brazo_L=(.15, -1, .10), antebrazo_L=(-.12, -1, .06), mano_L=(0, -1, 0), muslo_L=(.12, -.55, -1), pierna_L=(.03, .15, -1), muslo_R=(-.22, .35, -1), pierna_R=(-.05, .5, -1)), rot={'pecho': ((0, 0, 1), -20), 'cabeza': ((0, 0, 1), 12)}, curl=(1, 1), root=(0, 0, -.05))
GUARDIA = dict(dirs=D(brazo_L=(.35, -.45, -.80), antebrazo_L=(-.25, -.60, .90), mano_L=(-.1, -.5, 1), brazo_R=(-.35, -.35, -.80), antebrazo_R=(.25, -.60, .90), mano_R=(.1, -.5, 1), muslo_L=(.22, -.35, -1), pierna_L=(.08, .15, -1), muslo_R=(-.25, .2, -1), pierna_R=(-.08, .35, -1), pie_L=(.3, -1, -.3), pie_R=(-.5, -1, -.3)), curl=(1, 1))
FLUYE = dict(dirs=D(brazo_L=(1, -.45, .25), antebrazo_L=(.65, -.8, .35), mano_L=(.5, -.6, .9), brazo_R=(-.85, -.6, -.30), antebrazo_R=(-.1, -1, -.05), mano_R=(.3, -.9, -.2), muslo_L=(.55, -.25, -1), pierna_L=(.02, .08, -1), muslo_R=(-.62, -.10, -1), pierna_R=(-.10, .12, -1), pie_L=(.5, -1, -.3), pie_R=(-.6, -1, -.3)), curl=(.12, .12))
ANDA = dict(dirs=D(brazo_L=(.34, .18, -1), antebrazo_L=(.14, -.30, -1), mano_L=(.05, -.25, -1), brazo_R=(-.36, -.22, -1), antebrazo_R=(-.10, -.55, -1), mano_R=(-.05, -.4, -1), muslo_L=(.10, -.42, -1), pierna_L=(.05, .06, -1), muslo_R=(-.10, .16, -1), pierna_R=(-.05, .42, -1), pie_L=(.25, -1, -.30), pie_R=(-.35, -1, -.42)), curl=(.35, .35))
GRULLA = dict(dirs=D(brazo_L=(1, -.1, .55), antebrazo_L=(.8, -.2, .6), mano_L=(.9, -.2, -.3), brazo_R=(-1, -.1, .25), antebrazo_R=(-.8, -.2, .7), mano_R=(-.9, -.2, -.3), muslo_L=(.25, -1, -.15), pierna_L=(-.05, .25, -1)), rot={'pecho': ((0, 1, 0), 9), 'torso': ((0, 1, 0), 6)}, curl=(.05, .05))
HOMBRO = dict(dirs=D(brazo_R=(-.55, -.55, -.75), antebrazo_R=(.15, -.45, 1), mano_R=(.1, -.3, 1), brazo_L=(.55, .2, -1), antebrazo_L=(-.45, -.35, -.75), mano_L=(-.6, -.3, -.5), muslo_L=(.22, -.05, -1), pierna_L=(.08, .04, -1), muslo_R=(-.18, 0, -1), pierna_R=(-.06, .04, -1)), curl=(.6, 1))
BRINDA = dict(dirs=D(brazo_R=(-.45, -.45, -.85), antebrazo_R=(.10, -1, .45), mano_R=(.1, -1, .3), brazo_L=(.45, .05, -1), antebrazo_L=(.2, -.25, -1), mano_L=(.05, -.2, -1)), curl=(.3, .85))


# ---------- utileria que va pegada al protagonista ----------
def yeso(rig, q='R'):
    s = 1 if q == 'L' else -1; e = np.array([s, 1, 1]); a, b = P.EL * e, P.WR * e; d = (b - a) / np.linalg.norm(b - a); m = M('yeso', (246, 244, 236), niebla=False)
    o = cil('yeso', a - d * .02, b + d * .075, .086, m, .070, 24, .006, .014); pega(o, rig, f'antebrazo.{q}')


def guantes(rig, q_=('L', 'R')):
    m, n = M('guante_box', (214, 44, 44), niebla=False), M('guante_puno', (245, 240, 228), niebla=False)
    for q in q_:
        e = np.array([1 if q == 'L' else -1, 1, 1]); H = lambda a, b, c=0: P.hpt(a, b, c) * e; f = lambda p: P.smin(P.smin(P.ell(p, H(.075, 0, .012), (.082, .078, .086)), P.cap(p, H(-.02, 0), H(.05, 0), .052, .062), .04), P.cap(p, H(.02, .058, .02), H(.085, .066, .045), .030), .016)
        c = H(.05, 0); o, _ = P.mesh_from(f'guante.{q}', f, c - .19, c + .19, .008); o.data.materials.append(m); pega(o, rig, f'mano.{q}'); P.outline(o, .005); pega(cil(f'puno_box.{q}', H(-.075, 0), H(-.015, 0), .060, n, .056, 24, .004, .01), rig, f'mano.{q}')


def en_mano(rig, q='R'):
    """Posicion y ejes del puno en el mundo: centro, direccion de los dedos."""
    b = rig.pose.bones[f'mano.{q}']; w = rig.matrix_world; bpy.context.view_layer.update(); return np.array(w @ b.tail), np.array((w.to_3x3() @ (b.tail - b.head)).normalized())


# ---------- 1. la roca (gancho y final) ----------
PIEDRA = ((214, 178, 160), (184, 142, 138), (236, 208, 180))
def _campo(centro=(.15, 2.9), partida=False):
    ambiente((250, 206, 138), 9, 75, (112, 92, 158), (196, 172, 198), 9, (255, 250, 240))
    im = degradado(1400, 1800, [(0, (22, 84, 122)), (.32, (30, 112, 140)), (.52, (92, 182, 168)), (.63, (246, 208, 122)), (.74, (252, 230, 168)), (1, (252, 230, 168))]); d = ImageDraw.Draw(im)
    for k in range(26): a = rad(180 + 180 * k / 26); b = rad(180 + 180 * (k + .42) / 26); o = Image.new('RGBA', im.size); ImageDraw.Draw(o).polygon([(840, 1330), (840 + 2400 * math.cos(a), 1330 + 2400 * math.sin(a)), (840 + 2400 * math.cos(b), 1330 + 2400 * math.sin(b))], fill=(255, 244, 190, 40)); im.alpha_composite(o)
    nubes(im, [(.33, .47, .20), (.66, .42, .22), (.52, .585, .26), (.30, .63, .20), (.74, .60, .20), (.18, .5, .3), (.86, .5, .3)], ((255, 240, 206), (246, 184, 140), (178, 118, 146)), 4); lona('cielo', im, (0, 70, 22), 62, 80)
    lona('monte1', sierra(1400, 460, [(0, .55), (.2, .92), (.4, .45), (.62, .70), (.8, .98), (1, .5)], ((198, 144, 150), (138, 98, 146)), 2), (0, 60, 6.5), 60, 17); lona('monte2', sierra(1400, 360, [(0, .8), (.25, .45), (.5, .35), (.75, .5), (1, .9)], ((92, 138, 118), (56, 98, 106)), 5, rug=.03), (0, 45, 2.6), 48, 8)
    al = lambda x, y: .10 * np.sin(x * .7 + 1) * np.sin(y * .5) + .012 * np.clip(y - 5, 0, 40)**1.35; suelo('pasto', (-22, 22), (-9, 44), -.02, M('pasto', manchas((112, 158, 82), (84, 134, 76), .55, .5, (1, .45, 1), None, (146, 184, 92))), 60, lambda x, y: al(x, y) * np.clip((np.hypot(x, y) - 2) / 4, 0, 1)); r = M('roca_g', manchas(*PIEDRA[:2], .55, .52, (1, 1, 1.6), (.62, .017), PIEDRA[2])); hz = lambda x, y: al(x, y) * np.clip((np.hypot(x, y) - 2) / 4, 0, 1)
    o = roca('la_roca', (*centro, 1.15), (1.62, 1.25, 2.05), r, 11, 30, .022, .022)
    for i, (x, y, k) in enumerate([(-2.3, 3.4, .5), (2.5, 2.4, .42), (-1.7, 1.9, .20), (1.9, 1.2, .17), (-3.4, 7, 1.1), (4.2, 8, 1.3), (-1.35, -1.6, .12), (1.3, -1.9, .10)]): roca(f'piedra{i}', (x, y, k * .3), (k, k * .8, k * .75), r, 20 + i, 16, .012)
    libre = lambda x, y: math.hypot((x - centro[0]) / 1.7, (y - centro[1]) / 1.3) < 1 or (abs(x) < 1.5 and -1.6 < y < 1.4)
    hierba('mata', (-7, 7, -4.6, 16), 1500, [M('h1', (74, 128, 74), tono=False), M('h2', (150, 188, 92), tono=False), M('h3', (104, 156, 80), tono=False)], (.10, .30), 2, libre, hz); hierba('corta', (-1.7, 1.7, -2.4, 1.4), 170, [bpy.data.materials['h1'], bpy.data.materials['h2']], (.04, .09), 5, z=hz); return o


def roca_(act):
    _campo(); act('p', (-.72, -.1), 28, hoja.IDLE, 'susto', cabeza=[((0, 0, 1), -10), ((1, 0, 0), -14)]); act('j', (.62, .25), -8, 'LAMINA', 'serio'); return (0, -7.6, .75), (0, 0, 1.75), 34


def brazo(act):
    """El intento con el puno: gana la roca."""
    _campo((1.62, .75)); r = act('p', (-.86, -.05), 72, ROTO, 'dolor'); h = np.array([.02, -.36, 1.40]); W = r.matrix_world
    e = np.array(W @ r.pose.bones['brazo.R'].tail); b = r.pose.bones['antebrazo.R']; b.scale = (.06, .06, .06); bpy.context.view_layer.update()        # el antebrazo se esconde y lo sustituye un zigzag
    b = r.pose.bones['mano.R']; r.data.bones['mano.R'].inherit_scale = 'NONE'; bpy.context.view_layer.update(); rest = r.data.bones['mano.R'].matrix_local; q = (rest.to_3x3().col[1]).rotation_difference(Vector((0, -1, .05))).to_matrix().to_4x4(); m_ = q @ rest.to_3x3().to_4x4(); m_.translation = W.inverted() @ Vector(h - [.10, 0, 0]); b.matrix = m_; bpy.context.view_layer.update()
    z = P.toon('m_zigzag', P.C['gris']); d = h - [.10, 0, 0] - e; pt = [e - d * .10, e + d * .10] + [e + d * t + np.array([0, -.02, s_ * .17]) for t, s_ in ((.28, 1), (.46, -1), (.64, 1), (.82, -1))] + [e + d]
    from arte import malla
    f = lambda p: np.min([P.cap(p, pt[i], pt[i + 1], .060) for i in range(len(pt) - 1)], 0); lo, hi = np.min(pt, 0) - .09, np.max(pt, 0) + .09; o, _ = malla('zigzag', f, lo, hi, .009); o.data.materials.append(z); o.parent = r; o.matrix_parent_inverse = W.inverted(); P.outline(o, .004)
    s_, w, k = luz('chispa', (255, 236, 120)), luz('chispa2', (255, 255, 255)), 18
    q = lambda e_: [(h[0] + .06 + e_ * (.34 if j % 2 else .17) * math.cos(j * math.pi / k * 2), h[1] + .15, h[2] + e_ * (.34 if j % 2 else .17) * math.sin(j * math.pi / k * 2)) for j in range(k)]
    objeto('impacto', q(1.) + q(.6), [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)], s_, th=0); objeto('impacto_b', q(.6), [tuple(range(k))], w, th=0)
    return (-.24, -6.6, 1.15), (-.24, 0, 1.45), 38


def rotulo(im, t, xy, alto, g=9):
    """Onomatopeya en 2D sobre el fotograma: borde claro y letra roja."""
    H = im.height; ft = __import__('PIL.ImageFont', fromlist=['x']).truetype(FUENTE, int(alto * H)); o = Image.new('RGBA', im.size); ImageDraw.Draw(o).text((xy[0] * im.width, xy[1] * H), t, font=ft, anchor='mm', fill=(232, 48, 44, 255), stroke_width=int(alto * H * .13), stroke_fill=(255, 248, 226, 255)); o = o.rotate(g, Image.BICUBIC, center=(xy[0] * im.width, xy[1] * H)); im = im.convert('RGBA'); im.alpha_composite(o); return im.convert('RGB')


def partida(act):
    o = _campo((.1, 2.6)); d = M('roca_dentro', manchas((250, 222, 190), (232, 188, 160), 1.4, .5, (1, 1, 1), (1.3, .02)), edge=(.1, -.3)); parte(o, (.1, 2.6, .2), (1, .12, .10), d, .42, 9); g = np.random.default_rng(4); r = bpy.data.materials['roca_g']
    for i in range(26): x, y, k = g.normal(.1, .75), g.uniform(.9, 2.6), g.uniform(.04, .15); roca(f'cascote{i}', (x, y, k * .3), (k, k, k * .8), d if i % 3 == 0 else r, 60 + i, 12, .008)
    halo('polvo', (.1, 2.2, .8), 1.7, (255, 236, 200), .55); m = MET(); h = act('p', (-.42, 0), 10, HOMBRO, 'feliz'); c, _ = en_mano(h); mazo('mazo', c + [.05, -.16, -.30], (-.22, .42, 1), (m[6], m[0], m[5])); act('j', (.80, .75), -22, 'JARRAS', 'sonrie'); return (0, -7.4, .8), (.05, 0, 1.62), 35


# ---------- 2. cocina ----------
def cocina(act):
    ambiente((255, 236, 196), 9, 40, (128, 104, 150), (208, 184, 196), 1.6, (255, 246, 232)); m = MET()
    suelo('piso', (-2.1, 2.1), (-6, 2.2), 0, M('piso', ladrillo('xy', .45, .45, .010, (232, 196, 146), (214, 172, 124), (150, 104, 84), 0))); az = M('azulejo', ladrillo('xz', .22, .22, .010, (112, 186, 178), (94, 168, 166), (226, 236, 220), 0)); pa = M('pared_c', (250, 214, 142))
    pared('fondo', (-2.1, 2.2), (2.1, 2.2), 0, 4.8, pa, [(.75, 2.35, 1.42, 2.75)]); pared('zocalo', (-2.1, 2.19), (2.1, 2.19), .86, 1.40, az); pared('izq', (-2.1, -6), (-2.1, 2.2), 0, 4.8, M('pared_i', (232, 184, 112))); pared('der', (2.1, 2.2), (2.1, -6), 0, 4.8, M('pared_d', (240, 198, 124)))
    im = degradado(500, 420, [(0, (92, 178, 214)), (1, (214, 238, 226))]); nubes(im, [(.3, .5, .7), (.9, .7, .6)], ((255, 255, 250), (226, 238, 240), (170, 204, 222)), 8); d = ImageDraw.Draw(im); [d.ellipse([x - 60, 340 + (x % 37), x + 60, 520], fill=c) for x, c in ((20, (96, 156, 92)), (120, (72, 134, 88)), (230, (108, 168, 96)), (340, (78, 140, 90)), (460, (100, 160, 92)))]; lona('vista', im, (-.55, 2.7, 2.08), 2.4, 2.0)
    ma = M('marco', (252, 246, 230)); [caja(f'marco{i}', c, t, ma) for i, (c, t) in enumerate([((-.55, 2.17, 2.78), (1.76, .10, .09)), ((-.55, 2.12, 1.39), (1.84, .22, .06)), ((-1.38, 2.17, 2.08), (.08, .10, 1.4)), ((.28, 2.17, 2.08), (.08, .10, 1.4)), ((-.55, 2.18, 2.08), (.05, .06, 1.35)), ((-.55, 2.18, 2.2), (1.6, .06, .05))])]
    for s in (-1, 1): objeto(f'cortina{s}', [(-.55 + s * (.86 - .26 * j / 9 * (1 - .0 * i)), 2.10 + .035 * math.sin(j * 2.2), 2.86 - 1.05 * i / 6 - .05 * math.cos(j)) for i in range(7) for j in range(10)], [(i * 10 + j, i * 10 + j + 1, i * 10 + j + 11, i * 10 + j + 10) for i in range(6) for j in range(9)], M('cortina', (226, 92, 72)), True, .006)
    mu = M('mueble', (62, 128, 132)); tp = M('encimera', (244, 232, 208)); caja('bajo', (-.45, 1.88, .43), (3.2, .60, .86), mu); caja('tapa', (-.45, 1.86, .89), (3.24, .68, .05), tp)
    for i in range(5): x = -1.72 + .63 * i; caja(f'puerta{i}', (x, 1.565, .42), (.57, .03, .72), M('puerta', (82, 152, 152)), .02); caja(f'tir{i}', (x + .2, 1.54, .68), (.03, .03, .12), m[4])
    caja('refri', (1.62, 1.80, 1.02), (.80, .76, 2.04), M('refri', (240, 226, 200)), .06); caja('refri_l', (1.62, 1.41, 1.38), (.74, .02, .012), m[0], 0, th=0); [caja(f'refri_t{z}', (1.32, 1.39, z), (.035, .05, .36), m[0]) for z in (1.62, 1.06)]; [caja(f'iman{i}', (x, 1.41, z), (.07, .015, .07), q, .01, th=.003) for i, (x, z, q) in enumerate([(1.55, 1.75, m[2]), (1.78, 1.66, m[3]), (1.70, 1.86, m[4])])]; caja('nota', (1.72, 1.41, 1.72), (.20, .008, .25), m[1], 0, th=.003); texto('30/30', (1.72, 1.402, 1.72), .055, m[2])
    torno('tetera', [(.10, 0), (.125, .03), (.115, .11), (.06, .165), (.02, .18), (.018, .205), (.004, .21)], m[2], (.55, 1.82, .915)); tubo('pico', [(.64, 1.80, .97), (.72, 1.79, 1.02), (.75, 1.79, 1.07)], .016, m[2]); tubo('asa', [(.46, 1.82, 1.05), (.48, 1.82, 1.15), (.62, 1.82, 1.15), (.64, 1.82, 1.05)], .010, m[0])
    for i, x in enumerate((-1.75, -1.56)): torno(f'tarro{i}', [(.07, 0), (.075, .02), (.075, .15), (.05, .17), (.05, .20)], [m[4], m[1]][i], (x, 1.95, .915))
    caja('alacena', (1.10, 2.02, 2.52), (1.5, .34, .62), mu); [caja(f'al{i}', (.75 + .72 * i, 1.84, 2.52), (.66, .03, .54), M('puerta', (82, 152, 152)), .02) for i in range(2)]
    ta = m[6]; torno('mesa', [(.62, 0), (.64, .02), (.64, .045)], ta, (.62, -.05, .72), th=.007); cil('mesa_p', (.62, -.05, .03), (.62, -.05, .73), .05, ta); torno('mesa_b', [(.30, 0), (.26, .04), (.06, .08)], ta, (.62, -.05, 0))
    [cil(f'silla_p{i}', (-.55 + dx * 1.1, .22 + dy * 1.1, 0), (-.55 + dx, .22 + dy, .45), .018, ta) for i, (dx, dy) in enumerate([(-.19, -.19), (.19, -.19), (-.19, .19), (.19, .19)])]; caja('silla_a', (-.55, .22, .455), (.46, .46, .05), ta, .02); caja('silla_r', (-.55, .45, .88), (.44, .04, .26), ta, .02); [cil(f'silla_b{s}', (-.55 + s * .19, .44, .46), (-.55 + s * .19, .46, .98), .017, ta) for s in (-1, 1)]
    cil('vaso', (.40, -.25, .765), (.40, -.25, .90), .036, M('vaso', (178, 222, 232)), .042, th=.003); torno('aparato', [(.030, 0), (.036, .02), (.036, .09), (.028, .10), (.020, .115), (.020, .15)], m[3], (.62, -.30, .765), th=.004); cil('reloj', (-1.75, 2.18, 2.45), (-1.75, 2.12, 2.45), .19, m[1], n=36, bisel=.02); [caja(f'aguja{i}', (-1.75 + a, 2.11, 2.45 + b), t, m[0], 0, th=0) for i, (a, b, t) in enumerate([(0, .06, (.016, .01, .13)), (.05, 0, (.10, .01, .014))])]
    haz('sol', [(-1.3, 2.05, 2.7), (.2, 2.05, 2.7), (-.2, -.6, 0), (1.9, -.6, 0)], (255, 240, 180), .34); act('p', (-.55, .28), 14, SENTADO, 'chill', z=-.01); return (.1, -5.6, 1.45), (0, 0, 1.28), 36


# ---------- 3. fondo del lago ----------
def lago(act):
    ambiente((38, 128, 158), 4, 19, (48, 70, 140), (120, 168, 200), 4, (150, 214, 226)); m = MET(); im = degradado(1000, 1500, [(0, (176, 240, 226)), (.12, (92, 206, 208)), (.42, (44, 142, 170)), (.75, (30, 108, 146)), (1, (30, 108, 146))]); g = np.random.default_rng(3); d = ImageDraw.Draw(im)
    for _ in range(70): x, y = g.uniform(0, 1000), abs(g.normal(0, 55)); w = g.uniform(30, 130); d.ellipse([x - w, y - w * .10, x + w, y + w * .10], fill=(232, 255, 244, 255) if g.random() < .5 else (140, 226, 220, 255))
    lona('fondo_a', im, (0, 17, 7), 26, 26)
    def arena(s): v = pos(s); c = s.mix(s.step(ruido(s, v, .8, 3), .5, .015), lin((126, 172, 150)), lin((104, 150, 142))); w = s.n('ShaderNodeVectorMath', operation='ADD'); s.l(v, w.inputs[0]); q = s.n('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 1.1; s.l(v, q.inputs['Vector']); s.l(q.outputs[1], w.inputs[1]); return s.mix(grieta(s, w.outputs[0], 1.5, .035), c, lin((206, 240, 200)))
    suelo('arena', (-14, 14), (-8, 17), 0, M('arena', arena, edge=(.3, -.1)), 60, lambda x, y: .16 * np.sin(x * .9) * np.sin(y * .7) * np.clip((np.hypot(x, y) - 1.4) / 2, 0, 1) + .03 * np.clip(y - 6, 0, 20)**1.3); r = M('roca_a', manchas((92, 134, 140), (70, 108, 126), 1.2, .5, c3=(112, 160, 136)))
    for i, (x, y, k) in enumerate([(-2.1, 2.2, .95), (2.4, 3.2, 1.4), (-3.2, 6, 2.1), (1.55, 1.1, .32), (-1.45, .9, .22), (3.9, 8, 2.6), (-1.2, -1.7, .16), (1.35, -1.5, .2), (.4, 7, .9)]): roca(f'ra{i}', (x, y, k * .3), (k, k * .85, k * .95), r, 40 + i, 20, .012)
    al = [M('alga1', (44, 134, 104), tono=False), M('alga2', (86, 170, 110), tono=False), M('alga3', (30, 104, 110), tono=False)]
    for i in range(64):
        x, y = g.uniform(-3.6, 3.6), g.uniform(.8, 9)
        if abs(x) < 1.0 and y < 2.6: continue
        h = g.uniform(.6, 2.2); f = g.uniform(0, 6); V = []; [V.extend([(x + .13 * h * math.sin(f + t * 5) * t - w, y, h * t), (x + .13 * h * math.sin(f + t * 5) * t + w, y, h * t)]) for t in np.linspace(0, 1, 12) for w in [.045 * h * (1 - t)**.6 * (.7 + .3 * math.sin(t * 20))]]; objeto(f'alga{i}', V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(11)], al[i % 3], th=0, fuera=False)
    [haz(f'rayo{i}', [(x, y, 8), (x + w, y, 8), (x - 2.4, y, .1), (x - 2.4 + w * 2.2, y, .1)], (206, 255, 236), .30) for i, (x, y, w) in enumerate([(-.6, 3, .5), (1.2, 4.5, .9), (2.9, 2.2, .45), (-1.9, 5.5, .8), (.5, 1.2, .25)])]
    j = act('j', (.52, .25), -10, 'FIRME', 'calma'); act('p', (-.60, -.1), 20, FLOTA, 'susto', z=.62)
    ch = [M('hierro_a', (74, 84, 108)), M('hierro_n', (206, 232, 224))]; [pesa(f'pesa{i}', c, r_, ch, k) for i, (c, r_, k) in enumerate([((.08, -.42, .19), .19, '50'), ((1.12, -.10, .22), .22, '80'), ((-.95, -.45, .17), .17, '50')])]
    cadena('c1', [(.30, .10, .17), (.20, -.15, .07), (.10, -.36, .40)], ch[0]); cadena('c2', [(.80, .10, .17), (.98, .02, .10), (1.12, -.06, .47)], ch[0]); cadena('c3', [(-.62, -.1, .78), (-.74, -.25, .55), (-.93, -.42, .37)], ch[0]); [tubo(f'grillete{i}', [np.array(c) + [r_ * math.cos(a), r_ * math.sin(a), 0] for a in np.arange(16) * math.pi / 8], .017, ch[0], cierra=True) for i, (c, r_) in enumerate([((.31, .24, .19), .098), ((.77, .27, .19), .098)])]
    bl, bc = luz('burbuja', (214, 252, 246)), g; [(tubo(f'bur{i}', [(x + k * math.cos(a), y, z + k * math.sin(a)) for a in np.arange(16) * math.pi / 8], k * .10, bl, 6, 0, True), objeto(f'brl{i}', [(x - k * .45 + k * .2 * math.cos(a), y - .01, z + k * .4 + k * .2 * math.sin(a)) for a in np.arange(8) * math.pi / 4], [tuple(range(8))], bl, th=0)) for i, (x, y, z, k) in enumerate([(-.62 + bc.normal() * .16, -.42, 2.45 + .11 * i, bc.uniform(.018, .075)) for i in range(16)])]
    return (0, -6.6, 1.0), (0, 0, 1.68), 34


# ---------- 4. piscina ----------
def piscina(act):
    ambiente((206, 240, 240), 10, 45, (92, 120, 178), (176, 204, 222), 2.2, (250, 254, 255)); m = MET(); az = lambda n, e, k=.15: M(n, ladrillo(e, k, k, .008, (126, 208, 218), (104, 192, 210), (214, 244, 242), 0)); bl = M('loseta', ladrillo('xy', .4, .4, .010, (240, 234, 214), (228, 220, 198), (170, 176, 176), 0))
    suelo('fondo_p', (-2.6, 2.6), (-7, 5), 0, az('az1', 'xy')); pared('muro_f', (-2.6, 5), (2.6, 5), 0, 1.15, az('az2', 'xz')); pared('muro_i', (-2.6, -7), (-2.6, 5), 0, 1.15, az('az3', 'yz')); pared('muro_d', (2.6, 5), (2.6, -7), 0, 1.15, bpy.data.materials['az3'])
    caja('borde_f', (0, 5.9, 1.10), (9, 1.8, .12), bl); caja('borde_i', (-3.4, -1, 1.10), (1.6, 12, .12), bl); caja('borde_d', (3.4, -1, 1.10), (1.6, 12, .12), bl); pared('pared_p', (-4.2, 6.8), (4.2, 6.8), 1.15, 6.5, M('pared_p', (250, 240, 214)), [(.7, 3.0, 2.3, 5.2), (3.1, 5.3, 2.3, 5.2), (5.4, 7.7, 2.3, 5.2)]); pared('franja', (-4.2, 6.78), (4.2, 6.78), 1.15, 1.95, M('franja', (46, 138, 172))); pared('pp_i', (-4.2, -7), (-4.2, 6.8), 1.15, 6.5, M('pp', (232, 222, 196))); pared('pp_d', (4.2, 6.8), (4.2, -7), 1.15, 6.5, bpy.data.materials['pp'])
    im = degradado(900, 420, [(0, (84, 176, 220)), (1, (200, 236, 238))]); nubes(im, [(.2, .6, .5), (.7, .45, .5), (1, .8, .5)], ((255, 255, 252), (224, 240, 246), (168, 206, 228)), 6); lona('vista_p', im, (0, 8, 3.7), 10, 4.4)
    for x in (-3.5, -1.15, 1.15, 3.45): caja(f'col{x}', (x, 6.72, 3.7), (.12, .14, 3.1), m[1])
    caja('trv', (0, 6.72, 3.7), (7.2, .10, .07), m[1]); agua('agua_p', (-2.6, 2.6), (-7, 5), .98, ((62, 176, 206), (92, 200, 220), (148, 226, 232), (246, 255, 252)), .55, (1, 1.5), 1.5, .66, False)
    for x in (-1.55, 1.55): 
        for i in range(44): cil(f'boya{x}{i}', (x, -6 + i * .25, 1.0), (x, -6 + i * .25 + .17, 1.0), .055, m[2] if i // 3 % 2 else m[1], n=14, th=.004)
    es = luz('espuma', (244, 255, 252)); ondas('on1', (-.35, -.1, .99), (.42, .66, .95, 1.3), es, .022, .8)
    sx, sy = .95, 5.5; [cil(f'torre{i}', (sx + dx * 1.35, sy + dy * 1.2, 1.16), (sx + dx, sy + dy, 2.62), .032, m[1]) for i, (dx, dy) in enumerate([(-.30, -.26), (.30, -.26), (-.30, .26), (.30, .26)])]; caja('asiento', (sx, sy, 2.64), (.74, .62, .06), m[2]); caja('resp', (sx, sy + .30, 3.10), (.74, .06, .62), m[2]); [cil(f'esc{i}', (sx - .36 + .01 * i, sy - .29 - .0 * i, 1.45 + .32 * i), (sx + .36 - .01 * i, sy - .29, 1.45 + .32 * i), .020, m[1], n=10) for i in range(4)]
    t = np.arange(40) * math.pi / 20; o = tubo('salva', [(-1.75 + .30 * math.cos(a), 6.68, 2.95 + .30 * math.sin(a) + .1) for a in t], .075, m[2], 14, .008, True); texto('NO CORRER', (-1.05, 6.74, 1.62), .30, m[1]); act('p', (-.35, -.1), 18, CAMINA, 'decidido'); act('j', (sx, sy + .06), -8, {**SENTADO, 'root': (0, 0, -.44), 'curl': (.5, .5)}, 'serio', z=2.02)
    return (-.1, -6.4, 2.15), (.08, 0, 1.72), 34


# ---------- 5. gimnasio y ring ----------
def gimnasio(act):
    ambiente((120, 62, 66), 10, 40, (92, 66, 132), (188, 156, 180), 2.4, (255, 240, 222)); m = MET(); suelo('piso_g', (-3.4, 3.4), (-7, 6.4), 0, M('piso_g', ladrillo('yx', 1.9, .16, .006, (178, 112, 72), (158, 94, 62), (86, 48, 48))))
    la = M('ladrillo', ladrillo('xz', .30, .10, .010, (170, 66, 58), (146, 52, 54), (92, 40, 52))); pared('fg', (-3.4, 6.4), (3.4, 6.4), 0, 7.6, la, [(1.0, 2.7, 3.3, 5.0), (4.1, 5.8, 3.3, 5.0)]); l2 = M('ladrillo2', ladrillo('yz', .30, .10, .010, (140, 52, 54), (120, 42, 52), (78, 34, 50))); pared('ig', (-3.4, -7), (-3.4, 6.4), 0, 7.6, l2); pared('dg', (3.4, 6.4), (3.4, -7), 0, 7.6, l2)
    lona('vista_g', degradado(80, 80, [(0, (255, 214, 130)), (1, (255, 240, 194))]), (0, 6.9, 4.2), 7, 2.4); [caja(f'rj{i}{j}', (x + dx, 6.38, 4.15), (.05, .06, 1.75), m[0]) for i, x in enumerate((-1.55, 1.55)) for j, dx in enumerate((-.85, -.28, .28, .85))]; [caja(f'rh{i}{j}', (x, 6.38, z), (1.75, .06, .05), m[0]) for i, x in enumerate((-1.55, 1.55)) for j, z in enumerate((3.3, 4.15, 5.0))]
    cx, cy, R, h = .35, 3.9, 1.9, .55; caja('ring', (cx, cy, h / 2), (2 * R + .5, 2 * R + .3, h), M('faldon', (40, 62, 128))); caja('lonar', (cx, cy, h + .02), (2 * R + .5, 2 * R + .3, .05), M('lonar', (236, 226, 204))); texto('100 DÍAS', (1.02, cy - R - .165, .27), .24, m[1]); P4 = [(cx + a * R, cy + b * R) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i, (x, y) in enumerate(P4): cil(f'poste{i}', (x, y, h), (x, y, h + 1.35), .055, m[2] if i % 2 else m[3], n=16); caja(f'esq{i}', (x, y, h + .85), (.17, .17, .85), m[2] if i % 2 else m[3], .04)
    for k, z in enumerate((.45, .82, 1.18)):
        for i in range(4): a, b = P4[i], P4[(i + 1) % 4]; tubo(f'cuerda{k}{i}', [(*a, h + z), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, h + z - .03), (*b, h + z)], .020, [m[2], m[1], m[3]][k])
    bx, by = .56, -.55; torno('saco', [(.05, .62), (.185, .64), (.20, .72), (.20, 1.62), (.185, 1.70), (.05, 1.72)], M('saco', manchas((186, 52, 48), (164, 40, 46), 3, .5)), (bx, by, .12), th=.009); [torno(f'fsaco{i}', [(.203, 0), (.203, .07)], m[1], (bx, by, z), th=.004) for i, z in enumerate((.92, 1.62))]; [cadena(f'cs{i}', [(bx + .15 * math.cos(a), by + .15 * math.sin(a), 1.83), (bx, by, 2.35)], m[0], .06, .007) for i, a in enumerate((.6, 2.7, 4.8))]; cadena('csx', [(bx, by, 2.35), (bx, by, 4.6)], m[0], .08, .010)
    barra('barra', (-1.55, 1.2, .225), [m[0], m[3], m[2]], L=1.9); [cil(f'rack{i}', (-2.95, 1.2 + i * .45, .26), (-2.75, 1.2 + i * .45, .26), .25, [m[2], m[3], m[4]][i], n=36, bisel=.01) for i in range(3)]
    for i, (x, z, c, t) in enumerate([(-1.72, 2.35, (46, 116, 132), 'SEMANA\n4'), (2.15, 2.35, (232, 176, 72), 'SIN\nPRISA')]): caja(f'cartel{i}', (x, 6.36, z), (1.0, .03, 1.35), M(f'cart{i}', c), 0); texto(t, (x, 6.33, z), .22, m[1])
    halo('foco', (cx, 3.4, 5.6), 1.3, (255, 240, 190), .8); haz('foco_r', [(cx - .3, 3.4, 5.6), (cx + .3, 3.4, 5.6), (cx - 2.1, 3.4, h), (cx + 2.1, 3.4, h)], (255, 236, 180), .30); cil('lampara', (cx, 3.4, 5.55), (cx, 3.4, 5.85), .34, m[0], .08)
    r = act('p', (-.30, -.30), 72, BOXEO, 'decidido'); guantes(r); act('j', (.42, 3.3), 4, GUARDIA, 'serio', z=h + .045); return (-.1, -6.0, 1.25), (.08, 0, 1.62), 34


# ---------- 6. rio ----------
def rio(act):
    ambiente((176, 226, 214), 9, 60, (76, 96, 158), (166, 194, 208), 6, (246, 255, 250)); m = MET(); im = degradado(1200, 1600, [(0, (36, 122, 176)), (.34, (58, 152, 194)), (.58, (156, 220, 220)), (.72, (240, 248, 218)), (1, (240, 248, 218))]); nubes(im, [(.36, .46, .22), (.63, .41, .20), (.55, .57, .24), (.22, .55, .25), (.80, .55, .25)], ((255, 255, 246), (206, 234, 232), (138, 190, 208)), 9); lona('cielo_r', im, (0, 70, 20), 62, 82)
    lona('mr1', sierra(1400, 700, [(0, .7), (.18, .98), (.38, .42), (.5, .3), (.66, .5), (.84, .95), (1, .6)], ((142, 184, 196), (104, 144, 176)), 7), (0, 60, 9), 56, 25); lona('mr2', sierra(1400, 700, [(0, .95), (.22, .75), (.40, .30), (.52, .18), (.64, .34), (.8, .8), (1, .98)], ((88, 154, 136), (58, 114, 126)), 9, rug=.03), (0, 42, 6), 42, 18)
    c = lambda y: .9 * np.sin(y * .13) * np.clip(y / 12, 0, 1); an = lambda y: 2.7 + .02 * y; al = lambda x, y: np.where(np.abs(x - c(y)) < an(y), -.62, -.62 + np.clip(np.abs(x - c(y)) - an(y), 0, 1.1) * .9 + .12 * np.clip(np.abs(x - c(y)) - an(y) - 1.1, 0, 9)); suelo('lecho', (-16, 16), (-9, 42), 0, M('lecho', manchas((116, 170, 92), (88, 146, 86), .6, .5, (1, .5, 1), None, (158, 196, 102))), 130, al)
    agua('agua_r', (-7, 7), (-9, 42), -.18, ((70, 176, 196), (98, 200, 210), (142, 222, 222), (240, 255, 250)), .80, (.8, .5), 1.0, .70); r = M('roca_r', manchas((168, 174, 176), (138, 148, 160), 1.3, .5, c3=(128, 170, 104))); es = luz('esp_r', (246, 255, 250))
    for i, (x, y, k) in enumerate([(-2.5, .9, .62), (2.55, 1.9, .75), (-2.9, 3.4, .85), (2.3, -.9, .36), (-2.05, -1.6, .30), (3.1, 5.5, 1.1), (-1.4, 6.2, .5), (1.5, 8.6, .7), (-3.4, 8.5, 1.3), (-1.75, 1.9, .24)]): roca(f'rr{i}', (x, y, -.30 + k * .22), (k, k * .8, k * .75), r, 80 + i, 20, .012); ondas(f'or{i}', (x, y, -.172), (k * 1.08, k * 1.35), es, .03, .85)
    tr, h1 = M('tronco', (112, 78, 74)), [M('hoja1', manchas((74, 146, 92), (60, 128, 88), 1.4, .5), edge=(.50, .05)), M('hoja2', manchas((118, 176, 90), (98, 158, 86), 1.4, .5), edge=(.50, .05))]; mod = [copa_arbol(f'copa_t{i}', (0, 0, -50), 1.0, h1[i % 2], i) for i in range(4)]
    for i, (x, y, k) in enumerate([(-4.3, 5.5, 1.1), (4.5, 7.5, 1.25), (-5.4, 11, 1.4), (6.0, 13, 1.6), (-4.6, 18, 1.5), (4.4, 21, 1.6), (7.5, 9, 1.4), (-7.4, 7.5, 1.3)]):
        z = float(al(x, y)); cil(f'tr{i}', (x, y, z - .2), (x + .15 * k, y, z + 2.5 * k), .13 * k, tr, .07 * k, 10); o = mod[i % 4].copy(); bpy.context.collection.objects.link(o); o.location = (x + .1 * k, y, z + 2.9 * k); o.scale = (1.35 * k * (1 if i % 3 else -1), 1.1 * k, 1.15 * k)
    hierba('hr', (-9, 9, -4, 20), 1500, [M('hr1', (62, 126, 84), tono=False), M('hr2', (140, 186, 96), tono=False)], (.15, .42), 4, lambda x, y: abs(x - float(c(y))) < an(y) + .45, al)
    jx, jy, na = .42, .30, -.18                              # Jonathan camina sobre el agua, como Zeppeli; el protagonista se hunde
    ondas_hamon('hamon_o', [(jx, jy, (.42, .75, 1.15, 1.62, 2.2)), (jx - .95, jy + .75, (.55, .95, 1.4)), (jx + .85, jy + .95, (.5, .9, 1.35)), (jx - .55, jy - .85, (.6, 1.0, 1.45)), (jx + .75, jy - .70, (.55, .95, 1.4)), (jx + .1, jy + 1.9, (.7, 1.2, 1.7)), (jx - 1.7, jy + 2.2, (.6, 1.0))], z=na + .008)
    halo('au', (jx, jy + .5, .35), 1.25, (214, 255, 246), .42); ondas('op', (-.74, -.25, na + .05), (.40, .60), es, .020, .8)
    act('p', (-.74, -.25), 24, CAMINA, 'susto', z=-1.12); act('j', (jx, jy), -10, ANDA, 'calma', z=na + .012); return (-.10, -6.7, 1.95), (-.10, 0, .95), 34


# ---------- 7. salon del castillo ----------
def castillo(act):
    ambiente((58, 48, 110), 9, 34, (62, 52, 128), (150, 128, 184), 2.2, (232, 214, 236)); m = MET(); pi = ladrillo('xz', .62, .32, .014, (122, 104, 150), (104, 88, 138), (58, 46, 98)); suelo('piso_k', (-3.2, 3.2), (-7, 6), 0, M('piso_k', ladrillo('xy', .7, .7, .014, (134, 108, 146), (112, 90, 134), (62, 46, 96), 0)))
    pk = M('muro_k', pi); pared('fk', (-3.2, 6), (3.2, 6), 0, 7.5, pk, [(2.05, 4.35, 1.9, 5.4)]); p2 = M('muro_k2', ladrillo('yz', .62, .32, .014, (96, 80, 132), (82, 68, 122), (48, 38, 88))); pared('ik', (-3.2, -7), (-3.2, 6), 0, 7.5, p2); pared('dk', (3.2, 6), (3.2, -7), 0, 7.5, p2)
    im = degradado(700, 900, [(0, (24, 38, 104)), (1, (92, 118, 190))]); d = ImageDraw.Draw(im); g = np.random.default_rng(2); [d.ellipse([x, y, x + 4, y + 4], fill=(230, 238, 255)) for x, y in g.uniform(0, 700, (60, 2))]; d.ellipse([230, 190, 520, 480], fill=(250, 246, 210)); [d.ellipse(q, fill=(226, 218, 184)) for q in ([300, 260, 360, 320], [400, 330, 470, 400], [330, 390, 370, 430])]; nubes(im, [(.2, .72, .7), (.85, .62, .6)], ((150, 164, 214), (104, 122, 188), (66, 82, 156)), 5); lona('luna', im, (0, 7.2, 3.8), 3.6, 4.6)
    pd = M('piedra_k', (158, 138, 178)); ar = [(1.15 * math.cos(a) * (1 if a < math.pi / 2 else 1), 3.9 + 1.5 * math.sin(a)) for a in np.linspace(0, math.pi, 17)]
    for s in (1, -1): objeto(f'enjuta{s}', [(s * 1.17, 5.95, 5.42), (0, 5.95, 5.42)] + [(s * 1.15 * math.cos(a), 5.95, 3.9 + 1.5 * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 9)], [tuple(range(11))], pk, th=0, fuera=False)
    tubo('arco', [(1.15, 5.9, 1.9)] + [(x, 5.9, z) for x, z in ar] + [(-1.15, 5.9, 1.9)], .075, pd, 8, .01); caja('alfe', (0, 5.85, 1.86), (2.6, .32, .14), pd); [caja(f'mai{x}', (x, 5.98, 3.55), (.05, .05, 3.4), m[0]) for x in (-.4, .4)]; [caja(f'maz{z}', (0, 5.98, z), (2.3, .05, .04), m[0]) for z in (2.6, 3.4, 4.2)]
    for i, x in enumerate((-2.45, 2.45)):
        for y in (4.9, 1.6): torno(f'columna{x}{y}', [(.36, 0), (.36, .18), (.27, .26), (.22, .34), (.20, 3.6), (.30, 3.8), (.34, 4.0), (.34, 7.4)], pd, (x, y, 0), n=20, th=.010)
        b = M('estandarte', (156, 36, 62)); x2 = x * .70; objeto(f'bandera{i}', [(x2 - .36, 5.90, 5.2), (x2 + .36, 5.90, 5.2), (x2 + .36, 5.90, 2.5), (x2, 5.90, 2.1), (x2 - .36, 5.90, 2.5)], [(0, 1, 2, 3, 4)], b, th=0); s5 = [(x2 + (.23 if k % 2 == 0 else .10) * math.sin(k * math.pi / 5), 5.87, 4.0 + (.23 if k % 2 == 0 else .10) * math.cos(k * math.pi / 5)) for k in range(10)]; objeto(f'estrella{i}', s5, [tuple(range(10))], m[4], th=0)
    fu, ce = luz('llama', (255, 206, 92)), M('cera', (250, 236, 206))
    def vela(n, c, h): cil(n + '_c', c, np.array(c) + [0, 0, h], .024, ce, n=12, th=.003); torno(n + '_f', [(.003, 0), (.016, .018), (.012, .045), (.002, .080)], fu, np.array(c) + [0, 0, h], th=0); halo(n + '_h', np.array(c) + [0, -.05, h + .04], .42, (255, 184, 84), .50)
    for i, x in enumerate((-1.40, 1.44)): cil(f'cand{i}', (x, 3.3, 0), (x, 3.3, 1.45), .025, m[4]); torno(f'candb{i}', [(.20, 0), (.17, .04), (.03, .08)], m[4], (x, 3.3, 0)); tubo(f'candr{i}', [(x - .25, 3.3, 1.56), (x - .16, 3.3, 1.42), (x, 3.3, 1.40), (x + .16, 3.3, 1.42), (x + .25, 3.3, 1.56)], .016, m[4]); [vela(f'v{i}{k}', (x + k * .25, 3.3, 1.56 - (.0 if k else .10)), .16 + .05 * (k == 0)) for k in (-1, 0, 1)]
    al = M('alfombra', (150, 38, 60)); caja('alf', (0, 0, .008), (2.3, 11, .016), al, 0, th=0); [caja(f'alfb{s}', (s * 1.04, 0, .018), (.07, 11, .006), m[4], 0, th=0) for s in (-1, 1)]
    r = M('pedestal', manchas((168, 150, 182), (142, 122, 166), 1.6, .5)); roca('peana', (.02, 1.15, .16), (.52, .40, .42), r, 9, 24, .012); espada('luck', (.02, .92, 1.20), (M('acero', (206, 220, 238), edge=(.55, .1)), m[4], m[5], luz('letra', (62, 66, 104)), luz('sangre', (190, 22, 34)))); halo('hamon_k', (.02, 1.02, .95), .95, (255, 220, 96), .62)
    ry = luz('rayo_h', (255, 232, 120)); gg = np.random.default_rng(8)
    for i in range(5): y0 = 1.15 - .17 * i; q = [(.02 + (.05 + .05 * j) * (1 if i % 2 else -1) + (.03 if j % 2 else -.03), .84, y0 - .05 * j + (.055 if j % 2 else -.03)) for j in range(6)]; tubo(f'rh{i}', q, .008, ry, 5, 0, recto=True)
    caja('mesa_k', (-1.55, .95, .74), (.80, .62, .06), m[6]); [caja(f'mp{i}', (-1.55 + a, .95 + b, .36), (.06, .06, .72), m[6]) for i, (a, b) in enumerate([(-.34, -.25), (.34, -.25), (-.34, .25), (.34, .25)])]; torno('botella', [(.045, 0), (.047, .02), (.047, .20), (.018, .27), (.016, .34), (.019, .35)], M('vidrio_v', (44, 92, 72)), (-1.70, .9, .77), th=.004); vz, vn = M('cristal', (214, 230, 242)), M('vino', (150, 22, 52)); copa('copa0', (-1.42, .85, .77), vz, vn)
    p = act('p', (-.72, -.05), 16, BRINDA, 'dolor'); c, _ = en_mano(p); copa('copa1', c + [.01, -.05, -.09], vz, vn, .21, 1.15); act('j', (.82, .15), -14, 'LAMINA', 'serio'); return (0, -6.6, 1.35), (.02, 0, 1.68), 34


# ---------- 8. clinica: el chiste del brazo ----------
def clinica(act):
    ambiente((214, 240, 230), 10, 40, (104, 122, 168), (194, 208, 218), 1.6, (250, 255, 250)); m = MET(); suelo('piso_h', (-2.4, 2.4), (-6, 2.6), 0, M('piso_h', ladrillo('xy', .5, .5, .008, (214, 230, 216), (190, 214, 206), (150, 180, 180), 0))); w1 = M('ph', (232, 244, 228)); pared('fh', (-2.4, 2.6), (2.4, 2.6), 0, 5.6, w1); pared('fh2', (-2.4, 2.59), (2.4, 2.59), 0, 1.15, M('ph2', (112, 188, 172))); caja('fh3', (0, 2.58, 1.17), (4.8, .04, .06), m[1]); pared('ih', (-2.4, -6), (-2.4, 2.6), 0, 5.6, M('ph3', (206, 226, 212))); pared('dh', (2.4, 2.6), (2.4, -6), 0, 5.6, M('ph4', (218, 234, 218)))
    im = Image.new('RGBA', (600, 780), (18, 40, 66, 255)); d = ImageDraw.Draw(im); hu = (206, 238, 246, 255)
    def hueso(a, b, r): a, b = np.array(a, float), np.array(b, float); d.line([*a, *b], fill=hu, width=int(r * 1.5)); n = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a); [d.ellipse([*(q - r), *(q + r)], fill=hu) for e in (a, b) for q in (e + n * r * .7, e - n * r * .7)]
    d.line([(130, 720), (190, 520), (390, 430), (220, 300), (430, 200), (440, 110)], fill=(48, 92, 126, 255), width=150, joint='curve'); hueso((130, 720), (190, 540), 26); hueso((215, 505), (380, 440), 24); hueso((375, 400), (235, 318), 24); hueso((250, 285), (415, 210), 24); [hueso((425 + dx * .3, 175), (400 + dx, 70 + abs(dx - 20) * .6), 9) for dx in (-40, 0, 40, 80)]
    [d.line([(x - 55, y), (x - 34, y)], fill=(255, 90, 80, 255), width=9) for x, y in ((190, 520), (470, 425), (215, 300))]; caja('negatos', (.95, 2.52, 2.45), (1.18, .10, 1.48), m[0], .02); lona('radio', im, (.95, 2.45, 2.45), 1.04, 1.35); halo('neg_h', (.95, 2.42, 2.45), 1.3, (170, 226, 255), .28)
    bl, sa = m[1], M('sabana', (246, 248, 244)); caja('cama', (-.75, .75, .30), (1.15, 2.0, .10), m[0]); caja('colchon', (-.75, .75, .42), (1.12, 1.96, .16), sa, .05); caja('manta', (-.75, .30, .47), (1.17, .95, .09), M('manta', (92, 176, 190)), .04); caja('almohada', (-.75, 1.50, .58), (.70, .40, .15), bl, .06); [cil(f'pata{i}', (-.75 + a, .75 + b, 0), (-.75 + a, .75 + b, .28), .028, m[0]) for i, (a, b) in enumerate([(-.5, -.9), (.5, -.9), (-.5, .9), (.5, .9)])]
    tubo('cabecero', [(-1.28, 1.74, .3), (-1.28, 1.74, 1.05), (-1.22, 1.74, 1.14), (-.28, 1.74, 1.14), (-.22, 1.74, 1.05), (-.22, 1.74, .3)], .022, m[0]); [cil(f'barr{i}', (-1.05 + .2 * i, 1.74, .5), (-1.05 + .2 * i, 1.74, 1.13), .010, m[0], n=8, th=.003) for i in range(4)]
    cil('gotero', (-1.75, 1.2, 0), (-1.75, 1.2, 2.3), .016, m[0]); torno('gb', [(.24, 0), (.22, .03), (.02, .06)], m[0], (-1.75, 1.2, 0)); caja('bolsa', (-1.66, 1.17, 2.02), (.18, .06, .28), M('suero', (176, 226, 232)), .02); tubo('tubito', [(-1.66, 1.15, 1.88), (-1.6, 1.0, 1.3), (-1.4, .9, .95), (-1.2, .8, .6)], .006, bl, 6, .002)
    caja('cruz1', (-1.35, 2.55, 2.95), (.46, .04, .15), m[2]); caja('cruz2', (-1.35, 2.545, 2.95), (.15, .045, .46), m[2]); caja('calend', (-.35, 2.55, 2.15), (.56, .03, .68), bl); caja('calend2', (-.35, 2.545, 2.42), (.56, .035, .15), m[2], 0, th=0); texto('DÍA', (-.35, 2.52, 2.42), .10, bl); texto('100', (-.35, 2.53, 2.12), .25, m[0])
    r = act('p', (-.72, -.12), 12, YESO, 'dolor', z=-.0); yeso(r); act('j', (.85, .55), -16, 'JARRAS', 'sonrie'); mazo('mazo_r', (.26, .10, .94), (0, .06, -1), (m[6], m[0], m[5]), .86); mo = M('mono_regalo', (232, 62, 58)); [torno(f'lazo{s}', [(.004, 0), (.035, .03), (.045, .08), (.004, .11)], mo, (.26, .05, .62), (s, -.2, .45), th=.004) for s in (-1, 1)]; torno('nudo', [(.03, -.02), (.034, 0), (.03, .02)], mo, (.26, .10, .62), th=.004); [tubo(f'cola_l{s}', [(.26, .05, .62), (.26 + s * .05, .04, .52), (.26 + s * .04, .04, .42)], .012, mo) for s in (-1, 1)]
    return (-.02, -6.7, 1.35), (-.02, 0, 1.42), 35


SETS = dict(roca=roca_, brazo=brazo, partida=partida, cocina=cocina, lago=lago, piscina=piscina, gimnasio=gimnasio, rio=rio, castillo=castillo, clinica=clinica)


def monta(nombre, tex, vacio=False):
    """Escena nueva con el escenario y los personajes en su sitio. Devuelve escena y camara."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc, cam = hoja.setup((1080, 1920)); rigs = {}

    def act(q, xy, giro_, pose, cara_, z=0., cabeza=None):
        f, r = (('protagonista', 'rig'), ('jonathan', 'rig_j'))[q in 'jz']; ruta = os.path.join(P.HERE, 'entrega', f + '.blend')
        with bpy.data.libraries.load(ruta) as (a, b): b.objects = [n for n in a.objects if n != 'cam']
        [bpy.context.collection.objects.link(o) for o in b.objects]; rig = next(o for o in b.objects if o.type == 'ARMATURE'); rigs[q] = rig
        for o in b.objects: o.hide_render = vacio or o is rig
        if q == 'p':
            if cabeza: pose = {**pose, 'rot': {**pose.get('rot', {}), 'cabeza': cabeza}}
            P.pose(rig, **pose); P.set_face(cara_, tex)
        else:
            if isinstance(pose, str): J.coloca(rig, pose)
            else: pose = pose if pose.get('root') else J.apoya(rig, pose); P.pose(rig, **pose); P.pose(rig, **J.hombreras(rig, pose))
            if q == 'j': J.set_face(cara_, tex)
        rig.location = (*xy, z); rig.rotation_euler = (0, 0, rad(giro_)); bpy.context.view_layer.update(); return rig
    p, t, lente = (nombre if callable(nombre) else SETS[nombre])(act); cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lente; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_end = 300
    tinte_personajes(rigs.values()); sc['rigs'] = {q: r.name for q, r in rigs.items()}; sc.render.film_transparent = False; return sc, cam


if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; H = 1920; bl, va = '--blend' in a, '--vacio' in a; a = [x for x in a if x not in ('--blend', '--vacio')]
    if '--res' in a: i = a.index('--res'); H = int(a[i + 1]); del a[i:i + 2]
    os.makedirs(out, exist_ok=True)
    for n in a or SETS:
        t = time.time(); sc, cam = monta(n, out, va); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; t1 = time.time(); sc.render.filepath = os.path.abspath(f'{out}/e_{n}.png'); bpy.ops.render.render(write_still=True); n == 'brazo' and rotulo(Image.open(sc.render.filepath), '¡CRAC!', (.52, .22), .095).save(sc.render.filepath); print(n, 'arma', round(t1 - t, 1), 's, render', round(time.time() - t1, 1), 's', flush=True)
        if bl: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f'{out}/{n}.blend'), compress=True)
