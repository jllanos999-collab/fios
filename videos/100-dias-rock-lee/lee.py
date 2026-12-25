"""Rock Lee (genin, primera parte): traje verde, vendas, calentadores y pesas ocultas. Mismos huesos que el protagonista.
Uso: python lee.py SALIDA toma... [--res N] [--blend ARCHIVO] [--tipo normal|puertas|vendado]"""
import os, sys, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..', 'entrenamiento-100-dias'))
import personaje as P, cara, hoja as H
from arte import malla                                   # triangulos parejos: sin puntos negros al doblar
from personaje import smin, ell, cap, box, SH, EL, WR, HP, KN, AN, FT, ARM

ESC = .92                                               # a escala del protagonista: 1.61 m
lin = lambda *c: tuple((x / 255 / 12.92 if x < 11 else ((x / 255 + .055) / 1.055)**2.4) for x in c)
PIEL = lin(248, 206, 176); VERDE = lin(44, 102, 78); VENDA = lin(226, 226, 230); NARANJA = lin(212, 136, 76); ROJO = lin(142, 40, 58)
METAL = lin(176, 184, 196); NEGRO = lin(24, 23, 28); SUELA = lin(32, 62, 112); BOLSA = lin(186, 175, 172); FUNDA = lin(38, 44, 70); HUESO = lin(214, 211, 190); TINTA = (22, 18, 22, 255)
mir = lambda p: np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)
U = EL - SH; V = WR - EL


# ---------- cuerpo ----------
def sdf_tronco(p):
    d = ell(p, (0, .008, 1.255), (.138, .088, .165))
    d = smin(d, ell(p, (0, .008, 1.065), (.099, .077, .160)), .07)
    d = smin(d, ell(p, (0, .008, .940), (.115, .088, .100)), .05)
    d = smin(d, ell(p, (.058, -.050, 1.285), (.066, .034, .048)), .04); d = smin(d, ell(p, (.052, .052, .915), (.060, .050, .066)), .04)
    return smin(d, cap(p, (0, .020, 1.365), (.145, .015, 1.345), .042, .042), .05)


def sdf_traje(p0):
    p = mir(p0); d = sdf_tronco(p)
    a = smin(cap(p, SH, EL, .048, .038), cap(p, EL, EL + V * .34, .038, .038), .015)
    a = smin(a, ell(p, SH + [-.002, 0, -.014], (.050, .050, .054)), .03); a = smin(a, cap(p, SH + U * .36 + [0, -.008, .002], SH + U * .66 + [0, -.006, .001], .037, .031), .02)
    a = a + P.folds(p, SH, EL, 3.4, .0014, [(.92, .12, 1)])
    l = smin(cap(p, HP - [.014, 0, 0], KN, .071, .050), cap(p, KN, AN + [0, 0, .24], .048, .034), .02)
    l = smin(l, cap(p, HP + [.000, -.016, -.06], KN + [-.002, -.008, .14], .058, .042), .03) + P.folds(p, HP, KN, 3.4, .0014, [(.96, .10, 1)])
    d = smin(smin(d, a, .040), l, .035)
    d = smin(d, cap(p, (.026, .022, 1.418), (.145, .017, 1.360), .030, .036), .050)                    # trapecio
    return smin(d, cap(p, (0, .018, 1.375), (0, .012, 1.400), .062, .054), .03)


def sdf_cuello(p):
    """Cuello alto, pegado."""
    z = p[..., 2]; c = .016 - .10 * (z - 1.38); r = np.hypot(p[..., 0], (p[..., 1] - c) * .96)
    R = np.interp(z, [1.35, 1.385, 1.41, 1.44, 1.47], [.068, .064, .0590, .0580, .0600])
    top = 1.470 - .12 * np.clip(-p[..., 1], 0, .1) + .12 * np.clip(p[..., 1], 0, .1)
    return np.maximum(np.maximum(r - R, R - .007 - r), np.maximum(z - top, 1.355 - z)) * .85


def sdf_cuello_piel(p): return cap(p, (0, .018, 1.36), (0, .008, 1.52), .046, .043)


def _venda_brazo(p):
    q = p - EL; t = np.clip(q @ V / (V @ V), 0, 1); r = np.linalg.norm(q - t[..., None] * V, axis=-1)
    h = t * np.linalg.norm(V); a = np.arctan2(q @ np.array([0, -1., 0]), q @ np.cross(ARM, [0, -1., 0]))
    paso = (h + .0040 * np.sin(a + .6)) / .0235; return r, t, h, paso


def sdf_venda(p):
    """Del codo a la mitad de los dedos, en vueltas que se encajan."""
    r, t, h, paso = _venda_brazo(p); d = r - np.interp(t, [0, .22, .45, 1], [.044, .0485, .047, .034]) - .0022 * (paso % 1)
    d = np.maximum(d, (.20 - t) * .28); m = P.sdf_hand(p) - .0042; k = (p - WR) @ ARM
    m = np.maximum(m, k - .098 + .010 * np.sin((p - WR) @ P.F_ACROSS * 60))
    a, b = P.hpt(.048, .054, .012), P.hpt(.077, .066, .016); u = (b - a) / np.linalg.norm(b - a); m = np.maximum(m, np.minimum((p - a) @ u + .004, (p - WR) @ P.F_ACROSS - .040)); return smin(d, m, .012)


def linea_venda(v):
    _, t, h, paso = _venda_brazo(v); k = (v - WR) @ ARM; b = (v - WR) @ P.F_ACROSS; brazo = .045 - np.minimum(paso % 1, 1 - paso % 1)
    m = (k + .30 * b) / .021; mano = .055 - np.minimum(m % 1, 1 - m % 1); return np.where(k > .004, mano, brazo) * .02


def sdf_calenton(p0):
    """Calentador naranja acanalado, de la rodilla al empeine; debajo caben las pesas."""
    p = mir(p0); z = p[..., 2]; c = np.interp(z, [AN[2], KN[2]], [AN[0], KN[0]]); y = np.interp(z, [AN[2], KN[2]], [AN[1] - .006, KN[1]])
    x = p[..., 0] - c; w = p[..., 1] - y; a = np.arctan2(x, -w); r = np.hypot(x, w)
    R = np.interp(z, [.055, .075, .100, .150, .28, .41, .445, .460], [.060, .072, .070, .058, .064, .062, .066, .061]) + .0024 * np.cos(a * 12) + .0034 * np.sin(z * 95 + a * 1.0) * np.clip((.19 - z) / .06, 0, 1)
    return np.maximum(np.maximum(r - R, .040 - r), np.maximum(z - .456 - .005 * np.sin(a * 2), .058 + .16 * np.clip(-w, 0, .1) - z)) * .8


def linea_calenton(v):
    z = v[:, 2]; c = np.interp(z, [AN[2], KN[2]], [AN[0], KN[0]]); y = np.interp(z, [AN[2], KN[2]], [AN[1] - .006, KN[1]]); a = np.arctan2(np.abs(v[:, 0]) - c, -(v[:, 1] - y))
    k = a * 12 / (2 * math.pi) + .5 + .05 * np.sin(z * 40 + a * 3); return (.075 - np.abs(k % 2 - 1)) * .04


def sdf_pie(p):
    d = smin(cap(p, AN + [0, 0, .06], AN + [0, .006, -.040], .036, .038), cap(p, AN + [.002, -.02, -.055], FT + [0, .02, -.006], .034, .030), .03)
    for x, y, r in ((-.030, -.066, .0150), (-.008, -.068, .0115), (.011, -.060, .0108), (.027, -.050, .0100), (.041, -.038, .0092)): d = smin(d, cap(p, FT + [x * .8, .010, -.012], FT + [x, y, -.016], r * 1.1, r), .006)
    return d


def sdf_sandalia(p):
    """Sandalia ninja: talon cerrado, empeine cubierto, dedos al aire."""
    f = sdf_pie(p); y = p[..., 1]; upper = np.maximum(np.maximum(f - .0085, -(f + .003)), np.maximum(-.150 - y + .10 * (p[..., 0] - .13), .012 - p[..., 2]))
    return np.minimum(P.sdf_sole(p), np.maximum(upper, p[..., 2] - .125))


CIN = (.124, .096, .986)                                # cinta: semiejes y altura
def _r(p): return np.hypot(p[..., 0] / CIN[0], (p[..., 1] - .008) / CIN[1])


def lazo(p, a, b, w0, w1, g=.0036):
    """Punta de tela: angosta en el nudo, ancha y en pico al final."""
    a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); u = (b - a) / L; n = np.cross(u, [0, 0, 1.]); n /= np.linalg.norm(n); w = np.cross(n, u); q = p - a; t = q @ u / L; e = q @ w; f = q @ n - .012 * np.sin(np.clip(t, 0, 1) * 3.0)
    ancho = np.interp(t, [0, .35, .72, 1], [w0, w1 * .85, w1, .002]); return np.maximum(np.maximum(np.abs(e) - ancho, np.abs(f) - g), np.maximum(-t, t - 1) * L) * .7


def sdf_cinta(p):
    """Banda ancha con nudo atras y dos puntas hacia su derecha."""
    d = np.maximum(np.abs((_r(p) - 1) * CIN[1]) - .0065, np.abs(p[..., 2] - CIN[2] - .008 * np.cos(np.arctan2(p[..., 0], -p[..., 1]))) - .0300)
    n = smin(ell(p, (-.030, .112, .980), (.021, .017, .024)), np.minimum(lazo(p, (-.036, .112, .986), (-.190, .118, 1.030), .010, .030), lazo(p, (-.036, .114, .974), (-.182, .128, .915), .010, .028)), .006); return np.minimum(d, n) * .9


def sdf_placa(p):
    d = np.abs((_r(p) - 1) * CIN[1] - .0090) - .0030
    q = np.maximum(np.abs(p[..., 0]) - .054, np.abs(p[..., 2] - .995) - .0225); return np.maximum(np.maximum(d, q), p[..., 1])


def sdf_bolsa(p):
    """Bolsita redonda, atras y abajo de la cinta."""
    q = (p - [.040, .116, .912]) @ np.array(Matrix.Rotation(math.radians(-14), 3, 'X')); r = np.hypot(q[..., 0] / .054, q[..., 2] / .043); a = np.array([(r - 1) * .043 + .012, np.abs(q[..., 1]) - .012]); d = np.minimum(np.maximum(*a), 0) + np.hypot(*np.maximum(a, 0)) - .012
    return np.minimum(d, box(p, (.040, .112, .957), (.014, .006, .014), .003)) * .9


def linea_bolsa(v): r = np.hypot((v[:, 0] - .040) / .066, (v[:, 2] - .952) / .050); return np.where(v[:, 1] > .10, .0016 - np.abs(r - 1) * .05, -1)


MU = (KN - HP) * [-1, 1, 1]; MO = HP * [-1, 1, 1]
def _muslo(p): return (p - MO) @ MU / (MU @ MU)
def sdf_muslera(p):
    """Venda del muslo derecho, bajo el portakunais."""
    t = _muslo(p); f = sdf_traje(p); g = .0045 + .0016 * ((t * 11) % 1); return np.maximum(np.maximum(np.maximum(f - g, -f - .004), np.abs(t - .47) * np.linalg.norm(MU) - .052), p[..., 0] + .01) * .8


def linea_muslera(v): t = _muslo(v) + .010 * np.sin(np.arctan2(v[:, 1], v[:, 0] + .11)); k = t * 11; return .0010 - np.abs(k - np.round(k)) * .02
def tira_muslera(v): return .0095 - np.abs(_muslo(v) - .47) * np.linalg.norm(MU)


def sdf_funda(p):
    c = MO + MU * .47 + [-.080, .010, 0]; R = np.array(Matrix.Rotation(math.radians(4), 3, 'Y')); return np.minimum(box(p, c, (.012, .034, .062), .005, R), box(p, c + [-.004, 0, .040], (.013, .037, .026), .005, R))


def hoja_konoha(v):
    """Distancia con signo al simbolo de la Hoja, grabado en la placa."""
    a = np.linspace(0, 2 * math.pi * 1.75, 200); r = .0012 + .0078 * a / a[-1]; f = a[-1] - math.radians(150); pts = [np.c_[r * np.cos(f - a), r * np.sin(f - a)]]      # espiral que cierra abajo a la izquierda
    L = lambda *q: np.vstack([np.linspace(q[i], q[i + 1], 40) for i in range(len(q) - 1)]); e = pts[0][-1]; b = np.linspace(math.radians(118), math.radians(-128), 90); R = .0108
    arco = np.c_[R * np.cos(b), R * np.sin(b)]; sube = np.radians(np.linspace(118, 75, 20)); punta = (.0200, .0118); m = (b > math.radians(-128)) & (b < math.radians(8))
    pts += [arco[m], L((R * math.cos(math.radians(8)), R * math.sin(math.radians(8))), punta, (R * math.cos(math.radians(75)), R * math.sin(math.radians(75)))), np.c_[R * np.cos(sube), R * np.sin(sube)], L(e, (-.0170, -.0112), arco[-1])]
    from scipy.spatial import cKDTree
    d = cKDTree(np.vstack(pts)).query(np.c_[v[:, 0], v[:, 2] - .995])[0]; rem = np.min([np.hypot(np.abs(v[:, 0]) - .047, v[:, 2] - .995 - s * .0135) for s in (-1, 1)], 0)
    return np.maximum(.00085 - d, .0022 - rem)


# ---------- cabeza ----------
def sdf_cabeza(p0):
    p = mir(p0); d = ell(p, (0, .020, 1.640), (.092, .108, .098))
    d = smin(d, ell(p, (0, -.016, 1.572), (.076, .084, .086)), .040)
    d = smin(d, ell(p, (.022, -.040, 1.522), (.040, .046, .036)), .035)
    d = smin(d, ell(p, (0, -.058, 1.489), (.021, .030, .022)), .045)
    d = smin(d, cap(p, (0, -.098, 1.556), (0, -.1035, 1.545), .004, .0062), .014)
    return smin(d, cap(p, (0, .018, 1.53), (0, .016, 1.49), .043, .040), .03)


def diente(a, n, k=.62): t = (a * n / (2 * math.pi)) % 1; return np.where(t < k, t / k, (1 - t) / (1 - k))      # sierra dispareja, 0..1


def _tazon(p):
    x, y, z = p[..., 0], p[..., 1] - .016, p[..., 2]; a = np.arctan2(x, -y); atras = np.clip((np.abs(a) - 1.1) / .5, 0, 1)
    d1 = ell(p, (0, .016, 1.612), (.118, .132, .134)); R = np.interp(z, [1.49, 1.51, 1.53, 1.55, 1.58, 1.612], [.66, .77, .86, .93, .985, 1.0])
    R = R + atras * np.clip((1.575 - z) / .06, 0, 1) * (.13 * diente(np.abs(a) + .12 * np.sin(z * 30), 13) + .01)
    d2 = (np.hypot(x / .118, y / .132) - R) * .118; return np.where(z > 1.612, d1, d2) * .85


def mechon(x):
    """Borde del flequillo: recto, con cortes finos."""
    m = sum(np.clip(1 - np.abs(x - c) / w, 0, 1)**1.3 * h for c, w, h in ((-.056, .0055, .014), (-.030, .0055, .017), (-.004, .0065, .026), (.021, .0050, .015), (.043, .0055, .018), (.062, .0050, .012)))
    return 1.6165 + m - 1.2 * x**2 + .0018 * np.sin(x * 210)


PUERTAS = False
def _puas(p):
    """Pelo de punta de las Ocho Puertas."""
    g = np.random.default_rng(5); d = np.full(p.shape[:-1], 9.)
    for i in range(34):
        a = i * 2.39996; h = .12 + .88 * ((i + .5) / 34)**.8; q = np.array([math.sin(a) * math.sqrt(1 - h * h * .96) * .098, .016 - math.cos(a) * math.sqrt(1 - h * h * .96) * .112, 1.625 + h * .100]); u = (q - [0, .016, 1.55]) * [1.25, 1.1, 1.35]; u /= np.linalg.norm(u); L = g.uniform(.085, .135) * (.75 + .4 * h)
        d = smin(d, cap(p, q - u * .02, q + u * L, .027, .0015), .006)
    return d


def sdf_pelo(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; d = _tazon(p) + .0009 * np.sin(np.arctan2(x, -(y - .016)) * 40)
    w = np.interp(z, [1.46, 1.49, 1.53, 1.57, 1.61], [.046, .058, .0735, .0800, .0805]); cara_ = np.maximum(np.maximum(np.abs(x) - w, z - (mechon(x) + .055 if PUERTAS else mechon(x))), y + .012)
    d = np.maximum(d, -cara_ * .8); a = np.abs(np.arctan2(x, -(y - .016))); base = np.interp(y, [-.11, -.05, 0, .06, .15], [1.503, 1.505, 1.508, 1.506, 1.500]) + .034 * (1 - diente(a, 13)) * np.clip((a - .5) / .5, .75, 1)
    d = np.maximum(d, (base + .045 * PUERTAS - z) * .9); return smin(d + .004, _puas(p), .006) if PUERTAS else d


def brillo(v):
    """Franja blanca partida, como en el anime."""
    x, y, z = v[:, 0], v[:, 1] - .016, v[:, 2]; a = np.arctan2(x, -y); c = 1.6880 - .010 * np.cos(a * 1.0) + .004; k = a * 9.5
    alto = .0125 + .0045 * np.sin(k * 1.7 + .8); cortes = np.min([np.abs(a - q) - w for q, w in ((-.92, .030), (-.70, .012), (-.42, .045), (-.27, .012), (-.02, .050), (.16, .014), (.34, .035), (.62, .012), (.80, .040))], 0)
    b = np.abs(a); atras = np.minimum(np.minimum(.0075 + .004 * np.sin(b * 23) - np.abs(z - 1.690), (.5 - np.abs((b * 5.2) % 1 - .5) - .16) * .03), np.minimum(b - 1.45, 2.75 - b) * .1)
    return np.maximum(np.minimum(np.minimum(alto - np.abs(z - c), cortes * .10), (1.13 - b) * .1), atras)


def hebras(v):
    """Mechones de la nuca: trazos que bajan de la coronilla."""
    b = np.abs(np.arctan2(v[:, 0], -(v[:, 1] - .016))) + .10 * np.sin((v[:, 2] - 1.5) * 14); k = b * 15 / (2 * math.pi); i = np.round(k); fin = 1.600 + .022 * np.sin(i * 2.4); w = np.clip(np.minimum((fin - v[:, 2]) / .05, 1), -1, 1) * .0011
    return np.where((b > 1.25) & (v[:, 2] > 1.535), w - np.abs(k - i) * .04, -1)


# ---------- rostro ----------
# ab: apertura del ojo, pu: pupila, ce/gi: alto y giro de la ceja, bo: boca
EXPR = dict(firme=dict(gi=.0068, bo='linea'), sonrisa=dict(gi=.0064, ce=.001, bo='dientes'), esfuerzo=dict(gi=.0095, ce=-.004, ab=.80, bo='aprieta', sudor=1), llanto=dict(gi=-.0070, ce=.004, bo='tiembla', cerrado=1, lagrimas=1), sorpresa=dict(gi=-.0030, ce=.007, pu=.55, bo='o'), feliz=dict(gi=-.002, ce=.005, cerrado=2, bo='risa'), furia=dict(gi=.0100, ce=-.003, ab=.90, pu=0, bo='aprieta', venas=1), guino=dict(gi=.0040, ce=.002, bo='dientes', guino=1), apagado=dict(gi=-.0030, bo='linea', cerrado=1))
EX, EZ, RO = .0380, 1.5790, .0186


def rostro(expr='firme', out=None):
    e = dict(ab=1, pu=1, ce=0, gi=0, cerrado=0); e.update(EXPR[expr]); W, HH = cara.W, cara.H; im = Image.new('RGBA', (W, HH), (190, 120, 96, 0)); dr = ImageDraw.Draw(im); T = lambda p, w, c=TINTA, t=(.15, .15): cara.stroke(dr, p, w, c, t); SO = (190, 118, 96, 255)
    disco = lambda d, x, z, r, c, k=1: d.ellipse([*cara.P(x - r, z + r * k), *cara.P(x + r, z - r * k)], fill=c)
    xs = np.linspace(-.115, .115, 400); cara.poly(dr, [(-.115, 1.725)] + [(x, z) for x, z in zip(xs, mechon(xs) - .0060 + .055 * PUERTAS)] + [(.115, 1.725)], SO)            # sombra del flequillo
    for s in (-1, 1):
        x0 = s * EX; f = lambda x, z: (x0 + s * x, EZ + z)
        if e['cerrado'] or (e.get('guino') and s > 0):
            k = .008 if e['cerrado'] == 2 or e.get('guino') else -.008
            T([f(-.019, -k * .6), f(-.009, k * .7), f(.006, k * .8), f(.020, -k * .6)], .0046)
        else:
            a = e['ab']; r = RO
            disco(dr, x0, EZ, r + .0019, TINTA, a); disco(dr, x0, EZ, r - .0005, (252, 252, 252, 255), a); q = .0098 * e['pu']; px = x0 - s * .0012
            if q: disco(dr, px, EZ, q, (14, 12, 16, 255)); disco(dr, px - .0033 * e['pu'], EZ + .0036 * e['pu'], .0030 * e['pu'], (150, 150, 158, 255))
            for g in (-128, -108, -88): c, n = math.cos(math.radians(g + 38)), math.sin(math.radians(g + 38)) * a; T([f(c * r, n * r), f(c * (r + .0072), n * (r + .0072))], .0020, t=(.9, .5))       # pestanas de abajo
        z = .0215 + e['ce']; g = e['gi']; c = np.array([f(-.0215, z - g), f(-.006, z + .001 - g * .3), f(.010, z + .001 + g * .5), f(.0255, z - .003 + g * .8)]); c = cara.curve(c); n = np.linspace(0, 1, len(c)); th = .0088 * (1 - .28 * n**2)    # cejas de azotador
        sup, inf = c + np.c_[0 * th, th], c - np.c_[0 * th, th]; cara.poly(dr, np.vstack([sup, [f(.0290, z - .004 + g)], inf[::-1], [f(-.0245, z - g - .003), f(-.0205, z - g + .001), f(-.0250, z - g + .004)]]), TINTA)
    T([(.0010, 1.5570), (.0060, 1.5425), (-.0030, 1.5395)], .0026, (150, 84, 70, 255))
    z = 1.5075; b = e['bo']; blanco = (250, 248, 242, 255)
    if b == 'linea': T([(-.0215, z), (-.008, z + .0010), (.009, z + .0006), (.0230, z + .0034)], .0024)
    elif b == 'tiembla': T([(x, z - .003 + .0024 * math.sin(i * math.pi) + .0022 * (-1)**i) for i, x in enumerate(np.linspace(-.022, .022, 8))], .0026)
    else:
        sh = dict(dientes=[(-.0270, z + .0020), (-.008, z + .0012), (.012, z + .0040), (.0320, z + .0110), (.0265, z - .0040), (.008, z - .0105), (-.014, z - .0080)], aprieta=[(-.0240, z + .004), (0, z + .007), (.0240, z + .004), (.0230, z - .008), (0, z - .0095), (-.0230, z - .008)], o=[(-.0095, z), (0, z + .0085), (.0095, z), (.0085, z - .010), (0, z - .015), (-.0085, z - .010)], risa=[(-.0290, z + .0090), (0, z + .0045), (.0290, z + .0090), (.020, z - .0110), (0, z - .0180), (-.020, z - .0110)])[b]; sh = sh + sh[:1]
        mk = Image.new('L', (W, HH), 0); ImageDraw.Draw(mk).polygon([cara.P(*q) for q in cara.curve(sh)], fill=255); l = Image.new('RGBA', (W, HH), blanco if b in ('dientes', 'aprieta') else (120, 34, 40, 255)); d = ImageDraw.Draw(l)
        if b == 'risa': cara.poly(d, [(-.035, z + .02), (.035, z + .02), (.030, z + .002), (0, z - .001), (-.030, z + .002)], blanco); disco(d, 0, z - .020, .011, (222, 110, 104, 255))
        if b == 'aprieta': cara.stroke(d, [(-.03, z - .001), (.03, z - .001)], .0015, TINTA, (1, 1)); [cara.stroke(d, [(k, z + .01), (k, z - .012)], .0010, (120, 110, 116, 255), (1, 1)) for k in np.arange(-.018, .019, .009)]
        im.paste(l, (0, 0), mk); dr = ImageDraw.Draw(im); T(sh, .0024, t=(1, 1))
    if e.get('lagrimas'):
        for s in (-1, 1):
            for x, w in ((.034, .0052), (.047, .0040)): T([(s * x, EZ - .004), (s * (x + .003), 1.548), (s * (x - .001), 1.515), (s * (x - .010), 1.485)], w * 2, (176, 216, 244, 255), (.5, .9)); T([(s * (x + .001), EZ - .010), (s * (x + .004), 1.548), (s * x, 1.520)], w * .5, (244, 250, 255, 255))
    if e.get('venas'):
        for s in (-1, 1): T([(s * .060, 1.640), (s * .054, 1.628), (s * .060, 1.619), (s * .053, 1.610)], .0030, (120, 34, 32, 255)); T([(s * .054, 1.628), (s * .046, 1.624)], .0024, (120, 34, 32, 255)); T([(s * .060, 1.560), (s * .053, 1.550), (s * .057, 1.541)], .0024, (120, 34, 32, 255))
    if e.get('sudor'):
        for x, zz, k in ((.064, 1.548, .9), (-.066, 1.560, .75)): c = cara.curve([(x, zz + .012 * k), (x + .0045 * k, zz), (x, zz - .0055 * k), (x - .0045 * k, zz), (x, zz + .012 * k)]); cara.poly(dr, c, (190, 228, 248, 255)); T(c[::20], .0014, t=(1, 1))
    im = im.resize((W // 2, HH // 2), Image.LANCZOS)
    if out: im.save(out)
    return im


def cara_l(expr, tex): P.set_face(expr, tex, 'l_cara', 'lee', rostro)


ARRUGAS = [('f', [(.018, .850), (.050, .868), (.088, .872)], .0032), ('f', [(.075, .540), (.100, .526), (.135, .533)], .0032), ('f', [(.160, .508), (.135, .497), (.110, .500)], .0026),
           ('f', [(.098, 1.065), (.080, 1.045), (.055, 1.038)], .0028), ('f', [(.340, 1.160), (.360, 1.172), (.388, 1.168)], .0030), ('f', [(.022, 1.258), (.055, 1.244), (.092, 1.258)], .0026),
           ('b', [(.112, 1.310), (.092, 1.262), (.050, 1.236)], .0034), ('b', [(.138, 1.300), (.128, 1.262), (.120, 1.215)], .0032), ('b', [(.004, 1.330), (.003, 1.200), (.004, 1.070)], .0030), ('b', [(.030, .846), (.065, .834), (.105, .846)], .0036), ('b', [(.080, .518), (.110, .506), (.145, .516)], .0030), ('b', [(.088, 1.060), (.070, 1.046), (.045, 1.044)], .0028)]


# ---------- montaje ----------
def textura(ob, v, x0, x1, z0, z1, eje=0):
    q = np.zeros_like(v); q[:, 0] = (v[:, eje] - x0) / (x1 - x0); q[:, 1] = (v[:, 2] - z0) / (z1 - z0); ob.data.attributes.new('cara', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q.astype(np.float32).ravel())
    nn = np.zeros(3 * len(v)); ob.data.vertices.foreach_get('normal', nn); P.attr(ob, 'frente', -nn.reshape(-1, 3)[:, 1])


CAB = 1.13; BC = np.array([0, .010, 1.440])
def cabezon(ob, v): ob.data.vertices.foreach_set('co', ((v - BC) * CAB + BC).astype(np.float32).ravel()); ob.data.update()


def build(tex, expr='firme'):
    os.makedirs(tex, exist_ok=True); arm = bpy.data.armatures.new('lee'); rig = bpy.data.objects.new('lee', arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in P.bones():
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True

    def add(ob, mat, th=.0030):
        ob.data.materials.append(mat); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; th and P.outline(ob, th)
    def fijo(ob, b): ob.vertex_groups.new(name=b).add(range(len(ob.data.vertices)), 1, 'REPLACE')
    tr = ['cadera', 'torso', 'pecho']; todo = tr + [f'{b}.{s}' for b in ('hombro', 'brazo', 'antebrazo', 'muslo', 'pierna') for s in 'LR']; piel = P.toon('l_piel', PIEL)
    ob, v = malla('l_traje', sdf_traje, (-.50, -.20, .24), (.50, .20, 1.49), .0060, 3); W = P.set_weights(ob, v, todo); add(ob, P.toon('l_verde', VERDE)); P.creases(ob, v, W, todo, add, ARRUGAS, P.solid('l_trazo', lin(16, 42, 36)))
    ob, v = P.mesh_from('l_cuello', sdf_cuello, (-.10, -.10, 1.34), (.10, .12, 1.49), .0034); fijo(ob, 'cuello'); add(ob, bpy.data.materials['l_verde'], .0026)
    ob, v = P.mesh_from('l_nuca', sdf_cuello_piel, (-.07, -.06, 1.35), (.07, .09, 1.53), .0050); P.set_weights(ob, v, ['cuello', 'cabeza']); add(ob, piel, 0)
    ob, v = P.mesh_from('l_cinta', sdf_cinta, (-.20, -.13, .90), (.15, .17, 1.05), .0030); fijo(ob, 'cadera'); add(ob, P.toon('l_rojo', ROJO), .0024)
    ob, v = P.mesh_from('l_bolsa', sdf_bolsa, (-.03, .06, .85), (.11, .16, .98), .0026); P.attr(ob, 'linea', linea_bolsa(v)); fijo(ob, 'cadera'); add(ob, P.toon('l_bolsa', BOLSA, [('linea', lin(92, 84, 88))]), .0024)
    ob, v = P.mesh_from('l_muslera', sdf_muslera, (-.21, -.11, .60), (-.005, .11, .79), .0030); P.attr(ob, 'linea', linea_muslera(v)); P.attr(ob, 'tira', tira_muslera(v)); P.set_weights(ob, v, todo); add(ob, P.toon('l_muslera', VENDA, [('linea', lin(96, 94, 108)), ('tira', FUNDA)]), .0024)
    ob, v = P.mesh_from('l_funda', sdf_funda, (-.23, -.06, .60), (-.15, .08, .79), .0030); fijo(ob, 'muslo.R'); add(ob, P.toon('l_funda', FUNDA), .0024)
    ob, v = P.mesh_from('l_placa', sdf_placa, (-.060, -.13, .968), (.060, -.07, 1.022), .0009); P.attr(ob, 'grabado', hoja_konoha(v)); fijo(ob, 'cadera'); add(ob, P.toon('l_metal', METAL, [('grabado', NEGRO)], cast=False, edge=-.05), .0022)
    ob, v = P.mesh_from('l_cabeza', sdf_cabeza, (-.13, -.15, 1.40), (.13, .16, 1.76), .0034); textura(ob, v, cara.X0, cara.X1, cara.Z0, cara.Z1); f = f'{tex}/lee_{expr}.png'; rostro(expr, f); cabezon(ob, v); fijo(ob, 'cabeza'); add(ob, P.toon('l_cara', PIEL, img=bpy.data.images.load(f), edge=-.34, cast=False), .0022)
    ob, v = P.mesh_from('l_pelo', sdf_pelo, (-.17, -.17, 1.47) if PUERTAS else (-.14, -.14, 1.47), (.17, .20, 1.93) if PUERTAS else (.14, .17, 1.78), .0024); P.attr(ob, 'brillo', brillo(v)); P.attr(ob, 'hebra', hebras(v)); cabezon(ob, v); fijo(ob, 'cabeza'); add(ob, P.toon('l_pelo', NEGRO, [('hebra', lin(74, 72, 88)), ('brillo', (.95, .95, .97))], cast=False, edge=-2), .0020)

    def par(n, f, lo, hi, h, mat, bn, th=.0024, extra=None):
        for s, k in ((1, 'L'), (-1, 'R')):
            l, u = (lo, hi) if s > 0 else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])); ob, v = P.mesh_from(f'l_{n}.{k}', lambda p: f(p * [s, 1, 1]), l, u, h)
            if extra: P.attr(ob, 'linea', extra(v * [s, 1, 1]))
            P.set_weights(ob, v, [f'{b}.{k}' for b in bn], 6.) if len(bn) > 1 else fijo(ob, f'{bn[0]}.{k}'); add(ob, mat, th)
    dedos = ['antebrazo', 'mano', 'pul_a', 'pul_b'] + [f'd{i}{k}' for i in range(4) for k in 'ab']
    par('mano', P.sdf_hand, (.52, -.12, .79), (.73, .07, 1.02), .0026, piel, dedos, .0020)
    par('venda', sdf_venda, (.36, -.12, .81), (.70, .08, 1.18), .0026, P.toon('l_venda', VENDA, [('linea', lin(96, 94, 108))]), dedos, .0024, linea_venda)
    par('calenton', sdf_calenton, (.02, -.12, .04), (.23, .11, .47), .0034, P.toon('l_naranja', NARANJA, [('linea', lin(112, 62, 38))]), ['pierna'], .0028, linea_calenton)
    par('pie', sdf_pie, (.05, -.26, .0), (.22, .08, .19), .0034, piel, ['pie'], .0020); par('sandalia', sdf_sandalia, (.05, -.26, -.02), (.22, .11, .14), .0034, P.toon('l_sandalia', SUELA), ['pie'])
    rig.scale = (ESC,) * 3; return rig


def _tramo(p, a, b): u = b - a; return np.clip((p - a) @ u / (u @ u), 0, 1) * np.linalg.norm(u)
def sdf_yeso_brazo(p): h = _tramo(p, SH, EL) + _tramo(p, EL, WR); return smin(cap(p, SH + U * .30, EL, .055, .049), cap(p, EL, WR - V * .02, .053, .043), .02) - .0024 * ((h / .034) % 1)
def sdf_yeso_pierna(p): h = _tramo(p, HP, KN) + _tramo(p, KN, AN); d = smin(cap(p, HP + (KN - HP) * .34, KN, .076, .064), cap(p, KN, AN - [0, 0, .02], .064, .052), .02); return smin(d, np.maximum(sdf_pie(p) - .009, -.215 - p[..., 1]), .02) - .0028 * ((h / .040) % 1)


def vendado(rig):
    """Lee en el hospital: brazo y pierna izquierdos vendados (se los rompio Gaara)."""
    m = P.toon('l_yeso', VENDA, [('linea', lin(112, 110, 124))])
    for n, f, lo, hi, L, bn in (('brazo', sdf_yeso_brazo, (.16, -.10, .92), (.63, .12, 1.45), ((SH, EL), (EL, WR), .034), ['hombro.L', 'brazo.L', 'antebrazo.L', 'mano.L']), ('pierna', sdf_yeso_pierna, (.0, -.26, -.02), (.24, .12, .86), ((HP, KN), (KN, AN), .040), ['cadera', 'muslo.L', 'pierna.L', 'pie.L'])):
        ob, v = P.mesh_from('l_yeso_' + n, f, lo, hi, .0040); h = (_tramo(v, *L[0]) + _tramo(v, *L[1])) / L[2]; P.attr(ob, 'linea', (.045 - np.abs(h - np.round(h))) * .02); P.set_weights(ob, v, bn); ob.data.materials.append(m); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; P.outline(ob, .0030)
    for n in ('l_calenton.L', 'l_sandalia.L', 'l_pie.L'): bpy.data.objects.remove(bpy.data.objects[n])


def pesas(tex, n='pesa'):
    """Las del capitulo 82: tres placas por lado con «根性» (agallas)."""
    f = f'{tex}/pesa.png'; W, HH = 520, 860; im = Image.new('RGBA', (W, HH), (222, 218, 196, 255)); d = ImageDraw.Draw(im); F = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 150)
    for i in range(3):
        y = 100 + i * 250; d.rounded_rectangle([42, y, W - 42, y + 205], 10, fill=(206, 201, 176, 255), outline=(60, 56, 56, 255), width=7); d.line([112, y, 112, y + 205], fill=(60, 56, 56, 255), width=5)
        for k, c in enumerate('根性'): d.text((205 + 165 * k, y + 102), c, font=F, fill=(24, 20, 24, 255), anchor='mm', stroke_width=7, stroke_fill=(24, 20, 24, 255))
    for x in (45, W - 45): d.ellipse([x - 20, 28, x + 20, 68], fill=(120, 116, 128, 255), outline=(50, 46, 52, 255), width=6)
    im.save(f); r = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(r); m = P.toon('l_pesa', HUESO, img=bpy.data.images.load(f), cast=False, edge=-.3)
    s = lambda p: np.minimum(box(p, (0, 0, -.115), (.0700, .0085, .1150), .003), np.minimum.reduce([box(p, (0, 0, -.0285 - .067 * i - .0265), (.0585, .0155, .0265), .003) for i in range(3)]))
    ob, v = P.mesh_from(n + '_m', s, (-.08, -.025, -.24), (.08, .025, .01), .0024); textura(ob, v, -.070, .070, -.230, 0); ob.data.materials.append(m); P.outline(ob, .0026); ob.parent = r; return r


# ---------- poses ----------
D = lambda **k: {a.replace('_', '.', 1) if a[:3] != 'pul' else a: b for a, b in k.items()}
PIES = D(muslo_L=(.10, -.02, -1), muslo_R=(-.10, -.02, -1), pierna_L=(.06, .04, -1), pierna_R=(-.06, .04, -1))
QUIETO = dict(dirs=D(brazo_L=(.24, .03, -1), brazo_R=(-.24, .03, -1), antebrazo_L=(.13, -.20, -1), antebrazo_R=(-.13, -.20, -1), mano_L=(.03, -.14, -1), mano_R=(-.03, -.14, -1), **PIES), curl=(.45, .45))
# guardia de Lee: una mano extendida con la palma arriba, la otra a la espalda
GUARDIA = dict(dirs=D(brazo_L=(.55, -1, -.28), antebrazo_L=(.12, -1, .22), mano_L=(.05, -.75, .70), brazo_R=(-.45, .62, -.75), antebrazo_R=(.85, .42, -.12), mano_R=(.9, .2, .1), muslo_L=(.34, -.36, -1), pierna_L=(.12, .16, -1), muslo_R=(-.42, .16, -1), pierna_R=(-.18, .20, -1), pie_L=(.25, -1, -.33), pie_R=(-.75, -.75, -.33)), rot={'torso': ((0, 0, 1), -16), 'cabeza': ((0, 0, 1), 10)}, curl=(.04, .8), root=(0, .0, -.045))
PULGAR = dict(dirs=D(brazo_L=(.55, -.85, -.35), antebrazo_L=(.02, -1, .34), mano_L=(.0, -1, .10), brazo_R=(-.90, .20, -.75), antebrazo_R=(.82, -.36, -.40), mano_R=(.5, -.8, -.2), muslo_L=(.20, -.05, -1), muslo_R=(-.20, .02, -1), pierna_L=(.10, .05, -1), pierna_R=(-.10, .05, -1)), rot={'cabeza': ((0, 1, 0), 7), 'mano.L': ((0, 1, 0), 48)}, curl=(1, 1), pul='L')
PATADA = dict(dirs=D(brazo_L=(.75, .35, -.10), antebrazo_L=(.45, -.75, .35), mano_L=(.2, -.8, .5), brazo_R=(-.80, .30, -.55), antebrazo_R=(-.55, -.60, .10), mano_R=(-.3, -.8, .3), muslo_L=(1, -.35, .42), pierna_L=(1, -.25, .50), pie_L=(.55, -.35, 1), muslo_R=(-.06, -.05, -1), pierna_R=(.03, .12, -1), pie_R=(-.7, -.8, -.33)), rot={'torso': ((0, 1, 0), -20), 'pecho': ((0, 1, 0), -12), 'cabeza': ((0, 1, 0), 26)}, curl=(1, 1), root=(-.02, 0, -.005), root_rot=((0, 1, 0), -12))
CUELGA = dict(dirs=D(brazo_L=(.62, -.62, -.42), antebrazo_L=(.02, -.72, .75), mano_L=(.05, -1, -.10), brazo_R=(-.62, -.62, -.42), antebrazo_R=(-.02, -.72, .75), mano_R=(-.05, -1, -.10), **PIES), curl=(.75, .75))


def posa(rig, pul=None, **p):
    P.pose(rig, **p)
    for s in pul or '':                                  # pulgar arriba con el puno cerrado
        for b in ('pul_a.', 'pul_b.'): rig.pose.bones[b + s].matrix_basis = Matrix.Identity(4)
        M = rig.pose.bones['mano.' + s].matrix.to_3x3() @ rig.data.bones['mano.' + s].matrix_local.to_3x3().inverted(); ac = M @ Vector((0, -1, 0)); pb = rig.pose.bones['pul_a.' + s]; bpy.context.view_layer.update(); m = pb.matrix.copy(); y = m.to_3x3().col[1].normalized()
        q = Quaternion().slerp(y.rotation_difference(ac), .85); pb.matrix = Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ Matrix.Translation(-m.translation) @ m
    bpy.context.view_layer.update()


C = (0, 0, .84, 1.82); K = 1.480
TOMAS = {'frente': (C, QUIETO, 'firme'), 'tres': ((36, 3, *C[2:]), QUIETO, 'firme'), 'lado': ((90, 0, *C[2:]), QUIETO, 'firme'), 'atras': ((180, 0, *C[2:]), QUIETO, 'firme'), 'atras3': ((214, 4, *C[2:]), QUIETO, 'firme'), 'guardia': ((18, -3, .80, 1.90), GUARDIA, 'firme'), 'pulgar': ((6, -5, 1.24, 1.08), PULGAR, 'sonrisa'), 'patada': ((-8, -8, .88, 2.10), PATADA, 'esfuerzo'), 'pesas': ((0, 0, 1.24, 1.02), CUELGA, 'firme'), 'dupla': ((-4, 0, .88, 2.05), QUIETO, 'firme'),
         'c_nuca': ((205, 4, K, .52), QUIETO, 'firme'), 'c_lado': ((80, 0, K, .52), QUIETO, 'firme'), 'puertas': ((-10, -4, .95, 2.0), GUARDIA, 'furia'), 'c_furia': ((-10, -2, 1.54, .66), QUIETO, 'furia'), 'yeso': ((24, 3, *C[2:]), QUIETO, 'firme'), **{f'c_{e}': ((a, -2, K, .52), QUIETO, e) for e, a in dict(firme=-14, sonrisa=16, esfuerzo=-12, llanto=8, sorpresa=-6, feliz=12).items()}}

if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; os.makedirs(out, exist_ok=True); op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None); tipo = op('--tipo', 'normal'); tex = f'{out}/tex_{tipo}_{a[0] if a else "x"}'; __import__('shutil').rmtree(tex, ignore_errors=True)      # cada proceso, sus texturas
    if tipo == 'puertas': PUERTAS, PIEL = True, lin(214, 104, 82)
    bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); rig = build(tex, 'furia' if tipo == 'puertas' else 'firme'); tipo == 'vendado' and vendado(rig); print('modelo', round(time.time() - t, 1), 's', flush=True); sc, cam = H.setup((R, R)); extra = []
    for n in a:
        c, p, e = TOMAS[n]; posa(rig, **p); cara_l(e, tex); rig.location = (0, 0, 0)
        for o in extra: o.hide_render = True
        if n == 'dupla': otro = P.build(tex=tex); P.pose(otro, **H.IDLE); P.set_face('decidido', tex); otro.location = (.40, 0, 0); rig.location = (-.40, 0, 0); extra += list(otro.children)
        if n == 'pesas':
            for s in 'LR': w = pesas(tex, 'pesa' + s); b = rig.matrix_world @ rig.pose.bones[f'd1a.{s}'].tail; w.location = b + Vector((0, -.012, -.012)); w.scale = (1.25,) * 3; extra += list(w.children)
        gira = Matrix.Rotation(math.radians(c[0] if 120 < c[0] < 240 else 0), 3, 'Z') @ P.LIGHT                 # la luz sigue a la camara en las vistas de espalda
        for m in bpy.data.materials:
            for q in m.node_tree.nodes if m.node_tree else ():
                for i in q.inputs:
                    if i.type == 'VECTOR' and not i.is_linked and (i.name == 'Direction' or (q.type == 'VECT_MATH' and q.operation == 'DOT_PRODUCT')): i.default_value = gira
                if q.type == 'VECT_MATH' and q.operation == 'ADD' and not q.inputs[1].is_linked: q.inputs[1].default_value = gira * .035
        H.shoot(sc, cam, *c); sc.render.resolution_x = int(R * .62) if n in ('frente', 'tres', 'lado', 'atras', 'atras3') else R; sc.render.filepath = f'{os.path.abspath(out)}/{n}.png'; bpy.ops.render.render(write_still=True); print(n, flush=True)
    if blend: posa(rig, **QUIETO); cara_l('furia' if tipo == 'puertas' else 'firme', tex); rig.location = (0, 0, 0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
