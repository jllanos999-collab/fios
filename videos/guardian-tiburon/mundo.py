"""El mundo de los Guardianes: el Desierto de las Estrellas Caidas, la sala y Ocaso, el que apaga las estrellas. Todo original del canal."""
import sys, os, math
import numpy as np
import bpy
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(AQUI, '..', d)) for d in ('entrenamiento-100-dias', '100-dias-rock-lee')]
import gancho as G                                          # herramientas de animacion del video 3
from gancho import *
R = S; NOCHE = ((14, 16, 58), (34, 44, 118), (74, 92, 176), (150, 170, 226))


def trae(tipo):
    with bpy.data.libraries.load(f'{AQUI}/entrega/{tipo}.blend') as (a, b): b.objects = [n for n in a.objects if n != 'cam']
    for o in b.objects: bpy.context.collection.objects.link(o)
    rig = next(o for o in b.objects if o.type == 'ARMATURE'); rig.hide_render = True; tinte_personajes([rig]); return rig


def bola(name, c, r, m, th=0, k=.86, n=18): return torno(name, [(max(.001, r * cos(rad(t))), r * k * sen(rad(t))) for t in np.linspace(-90, 90, max(9, n // 2))], m, c, th=th, n=n)
def destello(name, c, r, m, punta=.13): V = [(r * (1 if i % 2 == 0 else punta) * (1 if i % 4 == 0 else .62 if i % 2 == 0 else 1) * sen(i * pi / 4), 0, r * (1 if i % 2 == 0 else punta) * (1 if i % 4 == 0 else .62 if i % 2 == 0 else 1) * cos(i * pi / 4)) for i in range(8)]; o = objeto(name, V, [tuple(range(8))], m, th=0, fuera=False); o.location = c; return o


def caida(name, c, r, m, sem=0):
    """Estrella apagada: cristal de cinco puntas medio enterrado."""
    g = np.random.default_rng(sem); V = [(0, -.32 * r, 0), (0, .32 * r, 0)] + [((r if i % 2 == 0 else .42 * r) * sen(i * pi / 5), 0, (r if i % 2 == 0 else .42 * r) * cos(i * pi / 5)) for i in range(10)]; F = [(e, 2 + i, 2 + (i + 1) % 10) for e in (0, 1) for i in range(10)]
    o = objeto(name, V, F, m, th=.008 + .012 * r); o.location = c; o.rotation_euler = (g.uniform(-.7, .3), g.uniform(-.6, .6), g.uniform(-.7, .7)); return o


def cielo_noche(y=70, z=26, w=92, h=118, brillo=True):
    im = degradado(1200, 1540, [(0, (10, 10, 44)), (.35, (26, 28, 92)), (.60, (62, 64, 150)), (.74, (132, 130, 204)), (.80, (206, 186, 226))]); g = np.random.default_rng(11); W, H = im.size; ne = Image.new('RGBA', im.size); d = ImageDraw.Draw(ne)
    for i in range(170): u = g.uniform(-.1, 1.1); x, yy = u * W, (.62 - .46 * u + g.normal() * .055) * H; r = g.uniform(18, 74); c = [(104, 70, 176), (66, 104, 196), (172, 92, 176), (74, 150, 200)][int(g.integers(4))]; d.ellipse([x - r * 1.4, yy - r, x + r * 1.4, yy + r], fill=(*c, 74))
    im.alpha_composite(ne.filter(ImageFilter.GaussianBlur(16))); d = ImageDraw.Draw(im)
    for _ in range(420): x, yy, r = g.uniform(0, W), g.uniform(0, .72) * H, abs(g.normal()) * 1.5 + .5; d.ellipse([x - r, yy - r, x + r, yy + r], fill=(236, 240, 255, 255))
    lona('cielo', im, (0, y, z), w, h)


def desierto(sem=1, libre=lambda x, y: False):
    """Arena azul, pasto plateado y estrellas muertas clavadas en el suelo."""
    ambiente((150, 146, 206), 14, 72, (96, 88, 176), (170, 168, 226), 9, (208, 212, 246)); cielo_noche(); g = np.random.default_rng(sem)
    al = lambda x, y: .10 * np.sin(x * .7 + y * .25) * np.clip((np.abs(y) - 1) / 5, 0, 1) + .55 * np.clip((y - 16) / 20, 0, 1) * np.sin(x * .21 + y * .1)
    suelo('arena', (-46, 46), (-8, 66), 0, M('arena', manchas((176, 184, 232), (156, 162, 220), .55, .52, (1, .42, 1), None, (204, 208, 244)), tono=False), 80, al)
    for i, (x, y, r, h) in enumerate(((-17, 44, 7, 9), (-25, 38, 6, 6), (19, 46, 8, 11), (27, 40, 6, 7), (-9, 56, 5, 5), (10, 58, 6, 6))): roca(f'mesa{i}', (x, y, h * .3), (r, 4, h), M('mesa', manchas((112, 104, 182), (92, 84, 164), .3, .5, (1, 1, 3))), 20 + i, 26, .06)
    m = M('muerta', manchas((150, 146, 184), (122, 116, 164), 2.4, .5)); hierba('pl', (-7, 7, -3.4, 13), 420, [M('pl1', (222, 226, 252), tono=False), M('pl2', (140, 142, 214), tono=False)], (.08, .24), 3, lambda x, y: libre(x, y))
    for i in range(16):
        x, y = g.uniform(-7, 7), g.uniform(1.5, 26)
        if not libre(x, y) and abs(x) > 1.3: caida(f'ca{i}', (x, y, g.uniform(.05, .20)), g.uniform(.18, .50) * (1 + y * .035), m, i)


def vivas(L, col=(255, 246, 206)):
    """Estrellas encendidas que se pueden apagar."""
    m = luz('viva', (255, 252, 232)); return [(destello(f'viv{i}', c, r, m), halo(f'vivh{i}', (0, 0, 0), r * .95, col, .55)) for i, (c, r) in enumerate(L)]


def pon_viva(par, c, k, t=0., i=0):
    for o, q in zip(par, (1, 1)): o.location = c if o is par[0] else Vector(c) + Vector((0, .05, 0)); o.scale = (max(.001, k * (1 + .10 * sen(t * 6 + i * 1.7))),) * 3; o.hide_render = k <= .01


# ---------- Ocaso ----------
def piedra(e=1., nom='oca_piedra'):
    def f(s):
        v = s.n('ShaderNodeTexCoord').outputs['Object']; q = ruido(s, v, 1.1, 3, .55, .5); o = s.mix(s.step(q, .50, .012), lin((78, 70, 128)), lin((58, 50, 104))); o = s.mix(s.step(q, .62, .012), o, lin((98, 90, 150)))
        k = s.val('MULTIPLY', grieta(s, v, .80 * e, .030), s.step(ruido(s, v, .55 * e), .50 if e == 1 else .40, .04)); return s.mix(k, o, lin((255, 206, 96)))
    return M(nom, f, niebla=False)


class Ocaso:
    """Coloso de piedra flotante. Su cabeza es un eclipse. Mide unos once metros y mira hacia -y."""
    def __init__(s, c=(0, 9, 0), k=1., colas=True):
        s.c, s.k = Vector(c), k; m = piedra(); m2 = piedra(1.9, 'oca_mano'); s.m = m; s.P = {}; g = np.random.default_rng(5); os_ = M('oca_fondo', (40, 32, 78), niebla=False)
        def p(n, r, L, sem, nn=24, cen=False, mt=m): s.P[n] = roca('oca_' + n, (0, 0, 0 if cen else L / 2), (*r, L / 2 * 1.06), mt, sem, nn, .045, .035, base=False)
        p('pecho', (2.15, 1.15), 2.5, 1, 34, True); p('vientre', (1.30, .85), 1.35, 2, 26, True); p('cadera', (1.0, .72), .95, 3, 22, True)
        for i in range(9): p(f'cola{i}', (.46 - .035 * i, .36 - .028 * i), 1.0 - .07 * i, 20 + i, 16, True)
        for q in 'LR':
            for n, r, L, e in (('hombro', (1.30, 1.0), 1.7, 5), ('brazo', (.62, .56), 1.85, 6), ('ante', (.80, .66), 2.25, 7), ('palma', (.62, .32), 1.05, 8)): p(n + q, r, L, e + (q == 'R') * 40, 24, n == 'hombro', m2 if n in ('ante', 'palma') else m)
            for d in range(4):
                for f in range(2): p(f'd{d}{f}{q}', (.185 - .03 * f, .165 - .03 * f), .62 - .08 * f - (.10 if d == 3 else 0), 60 + d * 2 + f, 14, False, m2)
        for i in range(9): p(f'aro{i}', (.34, .15), .80 + .25 * (i % 2), 90 + i, 14, True)
        n = 420; yy, xx = np.mgrid[:n, :n]; u, v = (xx - n / 2 + .5) / (n / 2), (yy - n / 2 + .5) / (n / 2); r = np.hypot(u, v); a = np.arctan2(v, u); ray = .5 + .5 * np.sin(a * 11 + 1.6 * np.sin(a * 5)); r0 = .40
        def pinta(al, col): im = np.zeros((n, n, 4), np.uint8); im[..., :3] = col; im[..., 3] = (255 * np.clip(al, 0, 1)).astype(np.uint8); return Image.fromarray(im)
        s.cor = [lona('oca_rayos', pinta(np.clip((r0 + .12 + .46 * ray**3 - r) / .06, 0, 1) * np.clip((1.02 - r) / .3, 0, 1) * .85, (255, 214, 120)), (0, 0, 0), 3.9, 3.9), lona('oca_anillo', pinta(np.clip((r0 + .085 + .03 * ray - r) / .02, 0, 1), (255, 250, 226)), (0, 0, 0), 3.9, 3.9), halo('oca_resp', (0, 0, 0), 4.6, (255, 190, 110), .50)]
        s.disco = bola('oca_disco', (0, 0, 0), .80, luz('oca_negro', (12, 8, 30)), 0, 1., 40); s.ojo = destello('oca_ojo', (0, 0, 0), .62, luz('oca_ojo', (255, 255, 246)), .10); s.g = g
    def _pone(s, n, p, d=None, cara=(0, -1, 0), giro_=0.):
        """d = hacia donde apunta la pieza; cara = hacia donde mira su lado plano."""
        if d is None: q = Matrix.Rotation(giro_, 3, 'Y')
        else: z = Vector(d).normalized(); y = -Vector(cara); y = (y - z * y.dot(z)); y = y.normalized() if y.length > .05 else z.orthogonal().normalized(); x = y.cross(z); q = Matrix((x, y, z)).transposed()
        s.P[n].matrix_world = Matrix.Translation(s.c + Vector(p) * s.k) @ (q * s.k).to_4x4()
    def pose(s, t, L, D_, cabeza=(0, 0, 0), mira=None, ojo=(0., 0.), respira=1.):
        """L y D_ = (brazo, ante, mano, cierre de dedos [4], cara de la palma) de cada lado, en direcciones del mundo."""
        b = .10 * sen(t * 1.5) * respira; s._pone('pecho', (0, 0, 7.0 + b)); s._pone('vientre', (0, .05, 5.35 + b * .7)); s._pone('cadera', (0, .05, 4.25 + b * .5)); s.pt = {}
        for i in range(9): a = t * .7 + i * .9; s._pone(f'cola{i}', (.34 * (1 - i / 11) * sen(a) + (.34 if i % 2 else -.34) * (1 - i / 9), .1, 3.55 - .36 * i + .05 * sen(t * 2 + i)), giro_=.25 * sen(a))
        for q, sg, (ab, aa, am, cu, ca) in (('L', 1, L), ('R', -1, D_)):
            h = Vector((sg * 2.55, 0, 7.85 + b + .05 * sen(t * 1.5 + 1))); s._pone('hombro' + q, h, giro_=sg * .35); e = h + Vector((sg * .25, 0, -.45)) + Vector(ab).normalized() * .35; s._pone('brazo' + q, e, ab); c = e + Vector(ab).normalized() * 2.0; s._pone('ante' + q, c, aa); w = c + Vector(aa).normalized() * 2.35; s._pone('palma' + q, w, am, ca); am_ = Vector(am).normalized(); ca_ = Vector(ca); ca_ = (ca_ - am_ * ca_.dot(am_)).normalized(); la = am_.cross(ca_) * sg
            for d in range(4):
                u = (d - 1.) * .38; p0 = w + am_ * (.98 if d < 3 else .30) + la * (u if d < 3 else .64); k = cu[d]
                if d == 3: d0 = (am_ * .55 + la * .75 + ca_ * (.35 + .9 * k)).normalized(); d1 = (am_ * .8 + la * (.35 - .8 * k) + ca_ * (.2 + .9 * k)).normalized()
                else: a0, a1 = rad(12 + 62 * k), rad(20 + 125 * k); d0 = am_ * cos(a0) + ca_ * sen(a0) + la * u * .25; d1 = am_ * cos(a1) + ca_ * sen(a1)
                s._pone(f'd{d}0{q}', p0, d0, ca_); p1 = p0 + d0.normalized() * .64; s._pone(f'd{d}1{q}', p1, d1, ca_); s.pt[q, d] = s.c + (p1 + d1.normalized() * .52) * s.k
        ce = Vector((0, -.15, 9.45 + b * 1.2)) + Vector(cabeza)
        for i in range(9): a = i * 2 * pi / 9 + t * .22; s._pone(f'aro{i}', (1.75 * cos(a), .95 * sen(a), 8.35 + b + .10 * sen(t * 1.7 + i)), giro_=-.55 * cos(a))
        C_ = s.c + ce * s.k; s.cab = C_; mi = (Vector(mira) - C_).normalized() if mira is not None else Vector((0, -1, 0)); q = (-mi).to_track_quat('Y', 'Z').to_matrix()
        for o, y, r, e in ((s.cor[0], .30, t * .10, 1 + .03 * sen(t * 5)), (s.cor[1], .24, -t * .16, 1 + .012 * sen(t * 9)), (s.cor[2], .5, 0, 1 + .04 * sen(t * 2.2)), (s.disco, 0, 0, 1), (s.ojo, -.95, t * .3, max(.001, ojo[0]))): o.matrix_world = Matrix.Translation(C_ - mi * y * s.k + (q @ Vector((.60 * (1 if o is s.ojo else 0), 0, .52 * (1 if o is s.ojo else 0)))) * s.k) @ (q @ Matrix.Rotation(r, 3, 'Y') * (e * s.k)).to_4x4()
        s.ojo.hide_render = ojo[0] <= 0


# ---------- la sala, tres anos antes ----------
def sala():
    ambiente((66, 60, 118), 12, 50, (112, 108, 176), (176, 174, 222), 2.2, (238, 240, 255)); suelo('piso', (-3, 3), (-7, 3), 0, M('piso', ladrillo('xy', 1.6, .19, .006, (150, 104, 92), (134, 92, 86), (84, 56, 66)))); pared('fondo', (-3, 2.2), (3, 2.2), 0, 5.4, M('fondo', (112, 116, 172)), [(1.75, 3.45, 2.35, 4.15)]); pared('zoc', (-3, 2.19), (3, 2.19), 0, .22, M('zoc', (206, 204, 226)))
    im = degradado(700, 800, [(0, (14, 20, 62)), (1, (52, 66, 138))]); d = ImageDraw.Draw(im); S = [(150, 420), (270, 330), (390, 350), (500, 300), (590, 350), (520, 420), (400, 440), (380, 240), (300, 500), (110, 330), (150, 420)]; T = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 1), (2, 7), (7, 3), (6, 8), (0, 9)]      # un tiburon hecho de estrellas
    [d.line([S[a], S[b]], fill=(150, 196, 255, 255), width=4) for a, b in T]; [d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 255, 255, 255)) for x, y in S]; lona('vent', im, (-.40, 2.6, 3.25), 2.2, 2.3)
    ma = M('marco', (214, 210, 234)); [caja(f'ma{i}', c, t, ma) for i, (c, t) in enumerate((((-.40, 2.17, 2.32), (1.86, .16, .09)), ((-.40, 2.17, 4.18), (1.86, .12, .09)), ((-1.28, 2.17, 3.25), (.09, .12, 1.9)), ((.48, 2.17, 3.25), (.09, .12, 1.9)), ((-.40, 2.17, 3.25), (.05, .08, 1.86))))]
    def f(d, w, h): d.rectangle([0, 0, w, h], fill=(250, 226, 150, 255), outline=(206, 92, 84, 255), width=26); d.text((w / 2, h * .16), 'EMPLEADO', font=R.F(w * .13), fill=(70, 40, 70, 255), anchor='mm'); d.text((w / 2, h * .29), 'DEL MES', font=R.F(w * .13), fill=(70, 40, 70, 255), anchor='mm'); d.rounded_rectangle([w * .2, h * .52, w * .8, h * .74], 40, fill=(206, 92, 84, 255)); d.rounded_rectangle([w * .13, h * .60, w * .87, h * .80], 40, fill=(226, 116, 98, 255)); d.text((w / 2, h * .90), '(EL SOFÁ)', font=R.F(w * .085), fill=(70, 40, 70, 255), anchor='mm')
    R.cartel('poster', (1.02, 2.15, 3.05), .82, 1.10, f)
    so, s2 = M('sofa', (206, 92, 84)), M('sofa2', (226, 116, 98)); caja('s_base', (0, .62, .24), (2.05, .95, .36), so, .06); caja('s_resp', (0, 1.06, .74), (2.05, .30, .86), so, .11); [caja(f's_br{s}', (s * 1.06, .58, .42), (.26, 1.0, .66), so, .10) for s in (-1, 1)]; [caja(f's_co{s}', (s * .46, .50, .46), (.90, .84, .16), s2, .06) for s in (-1, 1)];
    md = M('mesa', manchas((176, 118, 78), (158, 102, 70), 1.6, .5, (1, 7, 1))); caja('mesa', (.62, -.95, .36), (.82, .50, .05), md); [caja(f'mp{i}', (.62 + a * .36, -.95 + b * .2, .17), (.05, .05, .34), md) for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]; torno('bol', [(.06, 0), (.15, .09), (.16, .10)], M('bol', (92, 186, 206)), (.50, -.95, .385)); g = np.random.default_rng(3); pa = M('papa', (252, 208, 96)); [bola(f'pa{i}', (.50 + g.uniform(-.09, .09), -.95 + g.uniform(-.09, .09), .485 + g.uniform(0, .04)), .045, pa, .003, .35, 8) for i in range(16)]; cil('lata', (.83, -.98, .385), (.83, -.98, .53), .035, M('lata', (226, 62, 66)), n=16)
    caja('alfom', (0, -.55, .006), (2.7, 2.1, .012), M('alfom', (92, 112, 178)), 0, th=0); halo('tele', (-1.2, -1.4, 1.0), 2.4, (130, 190, 255), .14); haz('tele_h', [(-2.6, -2.2, 2.9), (-2.6, -2.2, 1.0), (.9, -.2, 2.6), (.9, -.2, .1)], (150, 206, 255), .13)
