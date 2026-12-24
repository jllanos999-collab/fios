"""Escenarios de «100 dias en Minecraft»: python escenarios.py SALIDA nombre [nombre...] [--res ALTO] [--vacio]
Nombres: bosque mina base fuerza infra fin cama. Necesita ../entrenamiento-100-dias/entrega/protagonista.blend"""
import sys, os, math, time
import numpy as np
import bpy
from PIL import Image, ImageDraw
from bloques import *
import importlib.util
_s = importlib.util.spec_from_file_location('esc_base', os.path.join(AQUI, '..', 'entrenamiento-100-dias', 'escenarios.py')); E = importlib.util.module_from_spec(_s); _s.loader.exec_module(E)
from decorado import ambiente, degradado, lona, halo
import hoja
D, BOXEO, HOMBRO = E.D, E.BOXEO, E.HOMBRO
EMPUJA = dict(dirs=D(brazo_L=(.25, -1, -.20), brazo_R=(-.25, -1, -.20), antebrazo_L=(.02, -1, .15), antebrazo_R=(-.02, -1, .15), mano_L=(0, -.5, 1), mano_R=(0, -.5, 1), muslo_L=(.12, -.85, -.8), pierna_L=(.02, .45, -1), muslo_R=(-.12, .45, -1), pierna_R=(-.02, .75, -.9)), rot={'torso': ((1, 0, 0), 18), 'pecho': ((1, 0, 0), 12), 'cabeza': ((1, 0, 0), -14)}, root=(0, 0, -.13), curl=(.05, .05))
SOPLA = dict(dirs=D(brazo_R=(-.35, -.75, -.60), antebrazo_R=(.45, -.75, .75), mano_R=(.2, -.3, 1), brazo_L=(.35, -.55, -.80), antebrazo_L=(-.55, -.75, .55), mano_L=(-.6, -.3, .6), muslo_L=(.22, -.2, -1), pierna_L=(.05, .25, -1), muslo_R=(-.2, -.1, -1), pierna_R=(-.05, .2, -1)), rot={'torso': ((1, 0, 0), 12), 'cabeza': ((1, 0, 0), 6)}, root=(0, 0, -.02), curl=(.9, .3))
MIEDO = dict(dirs=D(brazo_R=(-.65, -.3, .75), antebrazo_R=(.35, -.2, 1), mano_R=(.2, -.2, 1), brazo_L=(.65, -.3, .75), antebrazo_L=(-.35, -.2, 1), mano_L=(-.2, -.2, 1), muslo_L=(.30, -.35, -1), pierna_L=(-.12, .35, -1), muslo_R=(-.30, -.35, -1), pierna_R=(.12, .35, -1)), root=(0, 0, -.05), curl=(.1, .1))
MUESTRA = dict(dirs=D(brazo_R=(-1, -.25, -.15), antebrazo_R=(-.75, -.55, .45), mano_R=(-.7, -.4, .5), brazo_L=(.55, .15, -.9), antebrazo_L=(-.5, -.45, -.5), mano_L=(-.6, -.3, -.2), muslo_L=(.2, -.03, -1), pierna_L=(.06, .04, -1), muslo_R=(-.18, 0, -1), pierna_R=(-.06, .04, -1)), curl=(.6, .05))


def cielo(cols, nubes_=((.30, .50, .22), (.72, .44, .26), (.52, .60, .20), (.18, .66, .16), (.84, .62, .20)), c=((255, 255, 255), (212, 230, 244)), y=70):
    im = degradado(700, 900, cols); d = ImageDraw.Draw(im); g = np.random.default_rng(3); u = 14
    for x, h, w in nubes_:
        x, h, w = int(x * 700 / u), int(h * 900 / u), int(w * 700 / u)
        for a, b, q in ((-w // 2, w // 2, 0), (-w // 3, w // 4, -1), (-w // 2 + 2, w // 2 - 1, 1)): d.rectangle([(x + a) * u, (h + q) * u, (x + b) * u - 1, (h + q + 1) * u - 1], fill=c[1] if q == 1 else c[0])
    lona('cielo', im, (0, y, 22), 78, 100)


def colinas(C, seed=1, f0=9, f1=34, amp=5, tex=('pasto', 'tierra'), w=16):
    """Relieve en escalones al fondo."""
    g = np.random.default_rng(seed); a, b = g.uniform(0, 6, 2)
    for i in range(-w, w + 1):
        for j in range(f0, f1): h = int(max(0, (j - f0) / 4) ** .8 * (1 + .9 * math.sin(i * .33 + a) * math.cos(j * .21 + b)) * amp / 4); [C.__setitem__((i, j, k), tex[0] if k == h else tex[1]) for k in range(-1, h + 1)]


def suelto(A, n, p, g=25, e=.26): r = vacio('suelto', p); r.rotation_euler = (0, 0, rad(g)); cuelga(voxeles(A, 'suelto', {(0, 0, 0): n}, e, (-e / 2, -e / 2, 0), .006), r)
def antorcha(p, sx=0): m = M('palo', (124, 84, 50)); cil('ant', p, (p[0] + sx * .12, p[1], p[2] + .42), .05, m, n=4); caja('fuego', (p[0] + sx * .13, p[1], p[2] + .47), (.13, .13, .13), luz('fuego', (255, 206, 88)), 0, th=0); halo('fh', (p[0] + sx * .13, p[1] - .1, p[2] + .47), .9, (255, 190, 90), .45)


# ---------- semana 1: materiales ----------
def bosque(act):
    ambiente((190, 224, 236), 14, 75, (104, 108, 168), (196, 194, 214), 3.2, (255, 252, 244)); cielo([(0, (74, 148, 226)), (.55, (150, 208, 244)), (.75, (214, 238, 246)), (1, (214, 238, 246))]); A = Atlas(); C = bloque({}, (-9, -6, -1), (10, 9, 0), 'pasto'); colinas(C, 2)
    [arbol(C, *q) for q in ((-7, 9, 5), (5, 8, 6), (-4, 15, 6), (9, 13, 6), (3, 18, 7))]; voxeles(A, 'mundo', C)
    for s, qu in ((-1, (1, 2)), (1, ())): T = {}; arbol(T, 0, 0, 5, qu, 1); voxeles(A, f'arbol{s}', T, 1., (s * 2.1 - .5, -.1, 0))
    r, e = steve(A, (-.74, .15), -62, ((92, 4), (-18, 6)), (22, -22), (20, 0)); [suelto(A, 'tronco', p, g) for p, g in (((-1.55, -.75, .25), 20), ((-2.0, -.95, .06), 50), ((-1.25, -1.15, .10), 5))]
    p = act('p', (.78, .05), 40, SOPLA, 'dolor', cabeza=[((0, 0, 1), -16), ((1, 0, 0), 10)]); c, d = E.en_mano(p); torno('chichon', [(.01, -.085), (.06, -.06), (.085, 0), (.06, .06), (.01, .085)], M('chichon', (232, 92, 84), niebla=False), c - d * .01, tuple(d)); cuelga([], None)
    cerdo(A, (.1, 4.2, 0), 24); return (0, -11.6, 1.7), (0, 0, 2.55), 36


# ---------- semana 3: la mina ----------
def mina(act):
    ambiente((38, 34, 56), 9, 34, (72, 60, 118), (178, 160, 186), 2.2, (255, 236, 212)); A = Atlas(); g = np.random.default_rng(6); q = lambda i, j, k: 'carbon' if g.random() < .05 else 'hierro' if g.random() < .03 else 'piedra'
    C = bloque({}, (-5, -5, -1), (6, 12, 0), 'piedra'); bloque(C, (-5, 2, 0), (6, 4, 7), q); [C.pop((i, j, k), None) for i in (-1, 0, 1) for j in (2, 3) for k in (0, 1, 2, 3)]; bloque(C, (-1, 9, 0), (2, 10, 5), 'piedra'); L = bloque({}, (-5, -1, 0), (-2, 2, 7), q); bloque(C, (3, -1, 0), (6, 2, 7), q); bloque(C, (-5, 1, 5), (6, 3, 7), q); bloque(C, (-1, 4, 4), (2, 9, 5), 'piedra'); [bloque(C, (x, 4, 0), (x + 1, 9, 4), 'piedra') for x in (-2, 2)]
    V = {}
    for k in ((-3, -1, 1), (-3, -1, 2), (-3, 0, 1), (-3, 0, 2), (-3, 1, 2), (-3, -1, 0)): L.pop(k); V[k] = 'diamante'
    voxeles(A, 'pared', L, 1., (.38, 0, 0)); voxeles(A, 'veta', V, 1., (.38, 0, 0), 0, True); halo('dh', (-1.7, -1.2, 1.7), 1.1, (120, 240, 236), .35)
    for k in range(0, 6): C[2, 1, k] = 'lava'
    C[1, 0, -1] = 'piedra'; [C.__setitem__(p, 'lava') for p in ((2, 0, -1), (2, -1, -1), (2, 1, -1), (1, 1, -1))]; [C.pop((3, 0, k), None) for k in ()]
    voxeles(A, 'mundo', C); halo('lh', (2.5, .6, 1.6), 2.6, (255, 128, 40), .5); antorcha((-.95, 1.9, 1.7)); antorcha((-1.5, 1.95, 3.6))
    r, e = steve(A, (-.62, -.25), -52, ((104, 0), (-10, 8)), (14, -14), (26, 0), sonrie=True); en_puno(A, e, PICO, 'diamante', giro_=(-18, 0, 0)); [suelto(A, (96, 232, 226), p, a, .14) for p, a in (((-1.6, -1.1, .02), 10), ((-1.3, -1.35, .02), 40), ((-1.85, -1.4, .02), 70), ((-1.45, -1.2, .16), 30))]
    p = act('p', (.86, -.25), 20, HOMBRO, 'susto', cabeza=[((0, 0, 1), 10)]); c, d = E.en_mano(p); o = item(A, 'pico_h', PICO, 'madera', .075, None, tuple(c + [.02, .02, -.12]), roto=True); o.rotation_euler = (rad(-14), rad(-8), rad(150)); s = suelto(A, 'carbon', (.35, -1.15, 0), 20, .16)
    return (0, -9.0, 1.5), (0, 0, 1.95), 34


# ---------- semana 5: la base ----------
def base(act):
    ambiente((255, 218, 176), 14, 80, (112, 92, 162), (206, 178, 200), 10, (255, 246, 230)); cielo([(0, (62, 96, 176)), (.42, (150, 150, 206)), (.60, (250, 186, 150)), (.74, (255, 224, 164)), (1, (255, 224, 164))], c=((255, 236, 214), (244, 182, 168))); A = Atlas(); C = bloque({}, (-13, -6, -1), (13, 21, 0), 'pasto'); colinas(C, 7, 21, 40, 5)
    # la mansion
    hueca(C, (-6, 14, 0), (1, 21, 5), 'cuarzo'); hueca(C, (-5, 15, 5), (0, 20, 9), 'cuarzo'); bloque(C, (-7, 13, 4), (2, 14, 5), 'tablas_o'); bloque(C, (-6, 14, 4), (1, 21, 5), 'tablas_o'); bloque(C, (-6, 14, 9), (1, 21, 10), 'tablas_o'); [bloque(C, (i, 13, 0), (i + 1, 14, 4), 'tronco') for i in (-7, 1)]
    for a, b in (((-5, 14, 1), (-3, 15, 4)), ((-1, 14, 1), (0, 15, 4)), ((-4, 15, 6), (-1, 16, 8))): bloque(C, a, b, 'cristal')
    [C.pop((-2, 14, k), None) for k in (0, 1)]; bloque(C, (-2, 15, 0), (-1, 16, 2), 'luminosa'); [C.__setitem__((i, 13, 5), 'luminosa') for i in (-7, 1)]; bloque(C, (-3, 17, 10), (-2, 18, 13), 'tronco'); bloque(C, (-2, 17, 11), (1, 18, 13), 'diamante'); [C.__setitem__((-2, j, -1), 'arena') for j in range(-6, 14)]; [C.__setitem__((-4, j, -1), 'agua') for j in range(5, 11)]; [C.__setitem__((-5, j, -1), 'agua') for j in range(5, 11)]
    # la choza: tierra, chueca
    H = {}; bloque(H, (1, 1, 0), (4, 4, 2), 'tierra'); [H.pop((2, 1, k), None) for k in (0, 1)]; [H.pop((i, 2, k), None) for i in (2,) for k in (0, 1)]; bloque(H, (1, 1, 2), (4, 4, 3), 'tierra'); H.pop((3, 1, 2)); H.pop((1, 2, 2)); H[3, 2, 3] = 'tierra'; H[1, 1, 3] = 'tablas'; H[4, 1, 0] = 'horno'; [o.__setattr__('rotation_euler', (0, rad(2.5), 0)) for o in voxeles(A, 'choza', H, 1., (-.7, 3.2, 0))]
    arbol(C, 7, 14, 6); arbol(C, -10, 13, 5); voxeles(A, 'mundo', C); steve(A, (-.95, -.5), -14, ((8, 6), (172, 12)), (0, 0), (-8, 0), sonrie=True)
    act('p', (1.0, -.6), 14, MUESTRA, 'feliz'); halo('sol', (3.5, 40, 12), 9, (255, 240, 190), .6); return (.05, -10.4, 1.7), (.05, 0, 2.55), 33


# ---------- semana 7: el guino al audio, seis torres Eiffel ----------
def fuerza(act):
    ambiente((206, 226, 240), 14, 80, (104, 100, 166), (200, 190, 214), 10, (255, 252, 244)); cielo([(0, (56, 124, 214)), (.55, (138, 200, 244)), (.75, (230, 240, 236)), (1, (230, 240, 236))]); A = Atlas(); C = bloque({}, (-9, -6, -1), (10, 9, 0), 'pasto'); colinas(C, 4, 10, 36, 5); arbol(C, -7, 7, 5); arbol(C, 6, 9, 6); voxeles(A, 'mundo', C)
    r, e = steve(A, (-.78, 0), -10, ((-6, 8), (178, -3)), (0, 0), (-10, 0), sonrie=True); m = M('puddle', (150, 104, 82)); m2 = M('puddle2', (176, 126, 98)); x0, z0, h = -.42, 2.02, 1.42
    caja('charola', (x0, 0, z0 + .03), (2.9, .8, .06), M('charola', (248, 206, 70)), .01)
    for f, w in ((1, 1.95), (2, 1.05)): caja(f'charola{f}', (x0, 0, z0 + .03 + f * h), (w, .7, .05), M('charola', (248, 206, 70)), .01)
    for f, xs in enumerate(((-.9, 0, .9), (-.45, .45), (0,))):
        for i, x in enumerate(xs): torre_eiffel(f'eif{f}{i}', (x0 + x, 0, z0 + .06 + f * h), h - .05, m2 if (i + f) % 2 else m)
    voxeles(A, 'bloque_oro', {(0, 0, 0): 'oro'}, 1., (1.02, -.55, 0)); act('p', (.46, -.35), 82, EMPUJA, 'dolor', cabeza=[((0, 0, 1), -24), ((1, 0, 0), -10)]); return (.05, -12.4, 1.9), (.05, 0, 3.1), 34


# ---------- semana 9: el inframundo ----------
def infra(act):
    ambiente((120, 34, 32), 9, 44, (92, 44, 84), (190, 120, 130), 6, (255, 214, 190)); lona('fondo', degradado(200, 300, [(0, (58, 14, 22)), (.5, (150, 44, 34)), (.7, (236, 104, 48)), (1, (236, 104, 48))]), (0, 48, 12), 60, 70); A = Atlas(); C = bloque({}, (-5, -6, -1), (6, 4, 0), 'infra'); g = np.random.default_rng(9)
    bloque(C, (-18, 4, -3), (19, 40, -2), 'lava'); [bloque(C, (int(x), int(y), -2), (int(x + w), int(y + w), int(h)), 'infra') for x, y, w, h in ((-9, 8, 4, 5), (6, 7, 4, 7), (-5, 20, 5, 6), (9, 22, 6, 11), (-16, 18, 6, 12))]
    for i in range(-12, 13):
        for j in range(3, 26): h = 9 + int(1.5 * math.sin(i * .8) + 1.2 * math.cos(j * .7)); C[i, j, h] = C[i, j, h + 1] = 'luminosa' if g.random() < .02 else 'infra'
    for k in range(-2, 9): C[-5, 13, k] = 'lava'
    [C.__setitem__((i, 9, 6 + (i % 2)), 'luminosa') for i in (3, 4)]; portal(C, 0, 3); voxeles(A, 'mundo', C); voxeles(A, 'pilar', {(0, 0, 0): 'oro'}, 1., (-1.5, -.6, 0)); halo('ph', (2, 2.8, 2.5), 2.4, (170, 80, 255), .4)
    r, e = steve(A, (-1.0, -.1), -8, ((62, 10), (0, 4)), (0, 0), (-14, 0), z=1.0, sonrie=True); en_puno(A, e, ESPADA, 'diamante', giro_=(-10, 0, 0)); fantasma(A, (-1.35, 9, 5.0), 8, .15)
    p = act('p', (.86, -.4), -4, MIEDO, 'susto'); hu = [(.80, .1, 1.95, .30), (1.05, .2, 2.25, .38), (.72, .3, 2.55, .46)]; [halo(f'humo{i}', (x, y, z), q, (92, 70, 84), .75) for i, (x, y, z, q) in enumerate(hu)]; [caja(f'll{i}', c, (.10 * k, .05, .16 * k), luz('llama' + str(i % 2), ((255, 150, 40), (255, 220, 96))[i % 2]), 0, th=0) for i, (c, k) in enumerate([((.70, -.36, 1.84), 1), ((.80, -.38, 1.90), 1.3), ((.92, -.36, 1.86), 1), ((.79, -.42, 1.84), .7)])]
    return (0, -9.8, 1.7), (0, 0, 2.35), 33


def _fin():
    ambiente((52, 34, 74), 14, 80, (84, 66, 128), (180, 166, 196), 8, (238, 226, 255)); im = Image.new('RGBA', (700, 900), (16, 10, 26, 255)); d = ImageDraw.Draw(im); g = np.random.default_rng(8)
    for _ in range(900): x, y = g.integers(0, 100) * 7, g.integers(0, 129) * 7; q = g.random(); d.rectangle([x, y, x + 6, y + 6], fill=(int(24 + 30 * q), int(14 + 18 * q), int(38 + 44 * q), 255))
    for _ in range(60): x, y = g.integers(0, 700, 1)[0], g.integers(0, 620, 1)[0]; d.rectangle([x, y, x + 2, y + 2], fill=(214, 180, 255, 255))
    lona('cielo', im, (0, 70, 22), 78, 100); C = {(i, j, -1): 'fin' for i in range(-14, 15) for j in range(-6, 30) if math.hypot(i / 13, (j - 8) / 20) < 1 + .06 * math.sin(i * 2 + j)}
    for x, y, h in ((-6, 12, 10), (5, 11, 7), (-3, 21, 14), (8, 20, 13), (2, 26, 10)): bloque(C, (x, y, 0), (x + 2, y + 2, h), 'obsidiana'); C[x, y, h] = 'madre'; c = (x + .5, y, h + 1.6); halo(f'cr{x}{y}', c, 1.9, (255, 130, 255), .65); caja(f'cri{x}{y}', c, (.7, .7, .7), luz('cristal_fin', (255, 190, 255)), 0, giro_c(45), th=.03)
    return C


def giro_c(a): from decorado import giro; return giro((1, 0, 0), a) @ giro((0, 0, 1), a)


# ---------- dia 100: la dragona ----------
def fin(act):
    C = _fin(); A = Atlas(); voxeles(A, 'mundo', C); halo('aura', (.2, 24, 9), 13, (150, 84, 214), .55); dragona(A, (.1, 7.2, 5.5), -14, .17, 26, 24); alto(A, (-3.6, 7.5), 12); alto(A, (3.4, 6), -10, name='alto2')
    r, e = steve(A, (-.95, -.1), 160, ((158, 12), (10, 8)), (16, -16), (0, -14)); en_puno(A, e, ESPADA, 'diamante', giro_=(10, 0, 0))
    act('p', (.92, -.35), 6, MIEDO, 'susto'); return (0, -10.2, 1.25), (0, 0, 2.85), 32


def cama_(act):
    """El remate: se rinde y se acuesta. En el Fin las camas explotan."""
    C = _fin(); A = Atlas(); voxeles(A, 'mundo', C); dragona(A, (.1, 6.2, 3.0), 0, .15, 30, 14, -2); cama(A, (0, 0, 0)); voxeles(A, 'cobija', bloque({}, (0, 0, 0), (17, 17, 9), lambda i, j, k: None if k > (8 if j < 6 else 5) else (206, 46, 44) if (i + j) % 5 else (190, 38, 40)), 1 / 16, (-.53, -1.02, .53), .012)
    halo('aura', (0, 22, 5), 12, (150, 84, 214), .5); p = act('p', (0, -.94), 0, {**hoja.IDLE, 'dirs': {**hoja.IDLE['dirs'], **D(brazo_L=(.45, -.35, -1), antebrazo_L=(-.5, -.6, -.5), brazo_R=(-.45, -.35, -1), antebrazo_R=(.5, -.6, -.5))}, 'rot': {'torso': ((1, 0, 0), 24), 'pecho': ((1, 0, 0), 16), 'cabeza': ((1, 0, 0), 14)}}, 'cansado'); p.location = (0, -1.08, .66); p.rotation_euler = (rad(-83), 0, 0); r, e = steve(A, (-1.25, .9), 30, ((0, 6), (150, -18)), (0, 0), (0, 4)); return (.5, -6.6, 3.7), (.05, .6, 1.75), 32


SETS = dict(bosque=bosque, mina=mina, base=base, fuerza=fuerza, infra=infra, fin=fin, cama=cama_)

if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; H = 1920; va = '--vacio' in a; a = [x for x in a if x != '--vacio']
    if '--res' in a: i = a.index('--res'); H = int(a[i + 1]); del a[i:i + 2]
    os.makedirs(out, exist_ok=True)
    for n in a or SETS:
        t = time.time(); sc, cam = E.monta(SETS[n], out, va); sc.render.resolution_x, sc.render.resolution_y = H * 9 // 16, H; t1 = time.time(); sc.render.filepath = os.path.abspath(f'{out}/m_{n}.png'); bpy.ops.render.render(write_still=True); print(n, 'arma', round(t1 - t, 1), 's, render', round(time.time() - t1, 1), 's', flush=True)
