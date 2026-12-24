"""Cabeza de Jonathan: craneo por secciones, rostro pintado y pelo por mechones.

Medidas tomadas de la lamina de referencia. Marco propio: menton en z=1.466, coronilla en 1.740, mira a -Y."""
import math, os
import numpy as np
import bpy
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
import cara, personaje as P, arte as A
from personaje import smin, ell, cap, box
from arte import smax, lin


def _t(*pares):
    z, v = np.array(pares, float).T; f = PchipInterpolator(z, v); return lambda q: f(np.clip(q, z[0], z[-1]))


# medio ancho, perfil frontal (sin nariz), nuca y cuadratura de cada seccion horizontal
ANCHO = _t((1.460, .0390), (1.479, .0480), (1.495, .0560), (1.516, .0628), (1.535, .0668), (1.565, .0710), (1.592, .0728), (1.620, .0735), (1.660, .0745), (1.690, .0700), (1.715, .0560), (1.735, .0300), (1.745, .0080))
FRENTE = _t((1.460, -.0700), (1.466, -.0860), (1.471, -.0955), (1.476, -.0985), (1.482, -.0965), (1.488, -.0935), (1.497, -.0950), (1.512, -.0965), (1.530, -.0950), (1.560, -.0915), (1.592, -.0885),
            (1.609, -.0955), (1.635, -.0935), (1.660, -.0850), (1.690, -.0640), (1.715, -.0380), (1.735, -.0050), (1.745, .0100))
CUADRA = _t((1.460, 1.70), (1.480, 1.72), (1.505, 1.88), (1.530, 2.10), (1.560, 2.32), (1.592, 2.60), (1.620, 2.50), (1.660, 2.20), (1.740, 2.0))
CRESTA = _t((1.528, -.1130), (1.5355, -.1175), (1.5420, -.1190), (1.550, -.1150), (1.565, -.1070), (1.580, -.0995), (1.594, -.0930), (1.606, -.0930))       # lomo de la nariz
FALDA = _t((1.530, 1.75), (1.545, 1.85), (1.560, 1.45), (1.580, 1.10), (1.606, .80))                                                     # pendiente de sus lados


def sdf_craneo(p0):
    x, y, z = np.abs(p0[..., 0]), p0[..., 1], p0[..., 2]; p = p0.copy(); p[..., 0] = x
    w, f, n, yc = ANCHO(z), FRENTE(z), CUADRA(z), .020
    ry = np.where(y < yc, yc - f, .092); r = ((x / w)**n + (np.abs(y - yc) / ry)**n)**(1 / n); d = np.maximum((r - 1) * np.minimum(w, ry), z - 1.730)
    d = smin(d, ell(p, (0, .026, 1.640), (.0765, .106, .1000)), .012)
    d = smin(d, ell(p, (.0470, -.0490, 1.5690), (.0165, .0235, .0110)), .022)                       # pomulo
    d = smax(d, -ell(p, (.0345, -.1015, 1.5905), (.0225, .0145, .0110)), .010)                      # cuenca
    d = smax(d, (1.4655 + .600 * np.clip(y + .082, -.02, .105) - z) * .86, .008)                    # borde de la mandibula
    d = smin(d, ell(p, (0, -.0870, 1.4765), (.0190, .0130, .0095)), .010)                           # menton
    d = smin(d, ell(p, (0, -.0955, 1.5115), (.0190, .0058, .0046)), .008); d = smin(d, ell(p, (0, -.0940, 1.4975), (.0150, .0062, .0052)), .008)     # labios
    s = FALDA(z); nariz = (CRESTA(z) + s * np.maximum(x - .0022, 0) - y) / np.sqrt(1 + s * s)
    nariz = smax(nariz, (1.5315 + .42 * np.clip(-.098 - y, 0, .03) + .10 * x - z) * .9, .004); nariz = np.maximum(np.maximum(nariz, z - 1.608), np.maximum(y + .060, x - .030))
    d = smin(d, nariz, .0045); d = smin(d, ell(p, (.0092, -.1000, 1.5395), (.0058, .0085, .0062)), .0045)
    return d


def sdf_oreja(p0):
    """Oreja izquierda: placa inclinada con reborde y hueco."""
    a = math.radians(24); q = p0 - np.array([.0800, .0200, 1.5760]); u = q[..., 0] * math.cos(a) - q[..., 1] * math.sin(a); v = q[..., 0] * math.sin(a) + q[..., 1] * math.cos(a); w = q[..., 2]
    v2 = v - .16 * w; q2 = np.stack([u, v2, w], -1); o = ell(q2, (0, 0, .002), (.0075, .0185, .0310)); o = smin(o, ell(q2, (0, -.004, -.0230), (.0060, .0085, .0090)), .006)
    return smax(o, -ell(q2, (.0085, .0010, .0040), (.0070, .0125, .0215)), .0022)


def cuello(p, abajo=1.38):
    return cap(p, (0, .024, 1.560), (0, .022, abajo), .0560, .0590)


def sdf_cabeza(p):
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]); return np.minimum(smin(sdf_craneo(p), cuello(q), .006), sdf_oreja(q))


# ---------- colores (sRGB): luz, medio, sombra ----------
PIEL = ((251, 238, 214), (240, 203, 158), (186, 134, 96)); TINTA = (22, 14, 20); CEJA = (20, 17, 38)


def _borde(y, z):
    """x de la superficie de la cara a la profundidad y y altura z."""
    x = np.linspace(.09, .0, 400); d = sdf_craneo(np.stack([x, np.full(400, y), np.full(400, z)], -1)); return float(x[np.argmax(d < 0)])


def tono_rostro():
    """Planos de luz de la cara y del cuello, como los pinta el anime."""
    L = A.Lienzo(-.10, .10, 1.36, 1.74, 4000)
    L.tono([(-.10, 1.74), (.10, 1.74), (.10, 1.36), (-.10, 1.36)], 'luz', False)
    L.tono([(-.040, 1.690), (.040, 1.690), (.036, 1.640), (.018, 1.622), (.0065, 1.606), (.0050, 1.580), (-.0010, 1.580), (-.0045, 1.606), (-.018, 1.622), (-.036, 1.640)], 'medio')                    # frente y puente
    L.tono([(.030, 1.577), (.046, 1.5775), (.060, 1.572), (.0650, 1.564), (.0610, 1.541), (.0480, 1.508), (.034, 1.488), (.012, 1.477), (.016, 1.488), (.0270, 1.500), (.0265, 1.520), (.0225, 1.545), (.0235, 1.565)], 'medio')      # mejilla izq.
    L.tono([(-.034, 1.5765), (-.048, 1.5765), (-.061, 1.570), (-.0650, 1.550), (-.0600, 1.528), (-.049, 1.506), (-.034, 1.488), (-.014, 1.478), (-.017, 1.488), (-.0275, 1.502), (-.0290, 1.520), (-.0265, 1.542), (-.0290, 1.562)], 'medio')
    L.tono([(_borde(y, z), z) for y, z in ((-.030, 1.700), (-.038, 1.640), (-.041, 1.605), (-.038, 1.580), (-.031, 1.555), (-.028, 1.530), (-.030, 1.510), (-.040, 1.492), (-.052, 1.480))] + [(.050, 1.46), (.10, 1.46), (.10, 1.70)], 'sombra', False)             # lado en sombra
    for s in (-1, 1):
        g = lambda *q: [(s * a, b) for a, b in q]
        L.tono(g((.0070, 1.600), (.018, 1.604), (.034, 1.612), (.050, 1.614), (.0620, 1.602), (.056, 1.5945), (.044, 1.5965), (.032, 1.5945), (.0200, 1.5850), (.0125, 1.5750), (.0080, 1.584)), 'medio'); L.tono(g((.0070, 1.598), (.0180, 1.600), (.0300, 1.6060), (.0400, 1.6060), (.0330, 1.5970), (.0200, 1.5860), (.0120, 1.5740), (.0080, 1.5840)), 'sombra')              # cuenca bajo la ceja
    L.tono([(.0050, 1.592), (.0085, 1.575), (.0120, 1.556), (.0165, 1.5410), (.0105, 1.5350), (.0060, 1.5450), (.0048, 1.565)], 'sombra')                                                   # lado en sombra de la nariz
    L.tono([(-.0110, 1.5370), (-.0050, 1.5405), (0, 1.5385), (.0060, 1.5405), (.0120, 1.5370), (.0070, 1.5310), (0, 1.5280), (-.0070, 1.5310)], 'sombra')                                    # base
    L.tono([(-.0040, 1.5275), (.0045, 1.5275), (.0038, 1.5170), (-.0030, 1.5170)], 'medio')
    L.tono([(-.0110, 1.4900), (0, 1.4885), (.0120, 1.4900), (.0070, 1.4835), (0, 1.4820), (-.0070, 1.4835)], 'sombra')                                                                       # bajo el labio
    return L


EXPR = dict(serio=dict(ab=1., ceja=0, giro=0, boca='firme'), sonrie=dict(ab=.88, ceja=.0050, giro=-.0085, boca='sonrisa'), grito=dict(ab=1.12, ceja=-.0008, giro=.0026, boca='grito'), calma=dict(ab=0, ceja=.0030, giro=-.0050, boca='firme'))


def rostro(expr='serio', out=None):
    """Tinta y color de ojos, cejas, nariz y boca. Lienzo de cara.py."""
    e = EXPR[expr]; W, H, Q = cara.W, cara.H, cara.P; im = Image.new('RGBA', (W, H), (150, 100, 74, 0)); K = TINTA + (255,); LIN = (128, 78, 58, 255)
    dr = ImageDraw.Draw(im)
    pol = lambda pts, c, d=None: (d or dr).polygon([Q(*q) for q in pts], fill=c)
    man = lambda pts, c, d=None: pol(cara.curve(list(pts) + [pts[0]], 16), c, d)
    tra = lambda pts, w, c=K, t=(.10, .10): pol(A.trazo_poli(pts, w, t, 30), c)
    for s in (-1, 1):
        f = lambda *q: [(s * a, b) for a, b in q]; ab = e['ab']
        if ab == 0:
            tra(f((.0215, 1.5885), (.030, 1.5845), (.041, 1.5835), (.050, 1.5860), (.0575, 1.5915)), .0050, t=(.25, .10)); tra(f((.026, 1.5920), (.038, 1.5905), (.050, 1.5930)), .0014, LIN)
            for x, z, dx, dz in ((.0400, 1.5832, .0010, -.0040), (.0465, 1.5845, .0028, -.0040), (.0525, 1.5875, .0045, -.0028)): tra(f((x, z), (x + dx, z + dz)), .0022, t=(1, .05))
        else:
            z0 = 1.5868; up = lambda z: z0 + (z - z0) * ab
            sup = f((.0205, 1.5846), (.0260, up(1.5890)), (.0335, up(1.5919)), (.0425, up(1.5925)), (.0510, up(1.5907)), (.0575, 1.5876))
            inf = f((.0575, 1.5876), (.0500, 1.5836), (.0410, 1.5820), (.0315, 1.5821), (.0205, 1.5846))
            bl = np.vstack([cara.curve(sup), cara.curve(inf)]); mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([Q(*q) for q in bl], fill=255)
            ojo = Image.new('RGBA', (W, H), (244, 241, 238, 255)); d = ImageDraw.Draw(ojo); cx, cz, r = s * .0386 + .0003, up(1.5880), .0073
            circ = lambda a, b, r1, r2, c: d.ellipse([Q(a - r1, b + r2), Q(a + r1, b - r2)], fill=c)
            circ(cx, cz, r, r * 1.04, (18, 26, 48, 255)); circ(cx, cz, r * .82, r * .86, (52, 96, 122, 255)); circ(cx, cz - r * .34, r * .62, r * .46, (136, 184, 192, 255)); circ(cx, cz + .0002, r * .38, r * .42, (10, 12, 26, 255))
            pol(np.vstack([cara.curve(sup) + [0, .004], (cara.curve(sup) - [0, .0022])[::-1]]), (112, 104, 128, 255), d)                          # sombra del parpado sobre el ojo
            circ(cx - r * .40, cz + r * .16, r * .22, r * .24, (255, 255, 255, 255)); im.paste(ojo, (0, 0), mk); dr = ImageDraw.Draw(im)
            top = cara.curve(f((.0168, 1.5808), (.0222, 1.5868), (.0275, up(1.5916)), (.0340, up(1.5948)), (.0430, up(1.5960)), (.0515, up(1.5941)), (.0580, 1.5898), (.0625, 1.5868)))       # pestana superior: masa de tinta
            bot = cara.curve(f((.0625, 1.5868), (.0572, 1.5866), (.0505, up(1.5898)), (.0425, up(1.5913)), (.0340, up(1.5906)), (.0268, up(1.5877)), (.0215, 1.5840), (.0168, 1.5808))); pol(np.vstack([top, bot]), K)
            tra(f((.0600, 1.5870), (.0525, 1.5838), (.0430, 1.5813), (.0330, 1.5811)), .0023, t=(.7, .05)); tra(f((.0250, 1.5819), (.0205, 1.5838)), .0014, t=(.2, .6))
            tra(f((.0500, 1.5778), (.0410, 1.5750), (.0320, 1.5757)), .0012, LIN); tra(f((.0250, 1.5945), (.0350, 1.5990), (.0450, 1.5995)), .0012, LIN)
        # ceja: ancha, en diagonal hacia la nariz, pico alto y cola corta
        g, h = e['giro'], e['ceja']; b = lambda *q: [(s * a, z + h - g * (1 - (a - .010) / .045)) for a, z in q]
        hi = cara.curve(b((.0078, 1.5950), (.0112, 1.6012), (.0200, 1.6066), (.0325, 1.6152), (.0450, 1.6230), (.0565, 1.6200), (.0692, 1.5988))); lo = cara.curve(b((.0692, 1.5988), (.0585, 1.6055), (.0475, 1.6065), (.0345, 1.5988), (.0230, 1.5903), (.0125, 1.5856), (.0078, 1.5950)))
        pol(np.vstack([hi, lo]), CEJA + (255,))
        tra(b((.0390, 1.6175), (.0420, 1.6198), (.0445, 1.6217)), .0040, CEJA + (255,), (1, .05))
        man(f((.0060, 1.5345), (.0095, 1.5362), (.0118, 1.5340), (.0085, 1.5322)), K)                                                                             # orificio
    tra([(-.0055, 1.5335), (0, 1.5305), (.0055, 1.5335)], .0014, LIN); tra([(.0052, 1.6005), (.0068, 1.5870), (.0062, 1.5740)], .0018, LIN)
    boca = e['boca']; z = 1.5045; SUP, INF, BR = (190, 128, 96, 255), (218, 162, 126, 255), (251, 230, 204, 255)
    if boca == 'grito':
        ext = [(-.0232, z + .0074), (-.0092, z + .0122), (0, z + .0104), (.0092, z + .0122), (.0232, z + .0074), (.0212, z - .0060), (.0126, z - .0176), (0, z - .0202), (-.0126, z - .0176), (-.0212, z - .0060)]
        man([(a * 1.13, z - .003 + (b - z + .003) * 1.15) for a, b in ext], SUP); mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([Q(*q) for q in cara.curve(ext + [ext[0]], 16)], fill=255); lay = Image.new('RGBA', (W, H), (74, 18, 28, 255)); d = ImageDraw.Draw(lay)
        man([(-.0130, z - .0110), (0, z - .0085), (.0130, z - .0110), (.0110, z - .0230), (-.0110, z - .0230)], (190, 84, 84, 255), d); pol(cara.curve([(-.024, z + .014), (.024, z + .014), (.0190, z + .0020), (0, z + .0035), (-.0190, z + .0020), (-.024, z + .014)]), (250, 248, 242, 255), d)
        im.paste(lay, (0, 0), mk); dr = ImageDraw.Draw(im); tra(ext[:5], .0030, t=(.5, .5)); tra(ext[4:] + ext[:1], .0022, t=(.5, .5))
        for s in (-1, 1): tra([(s * .0150, 1.5385), (s * .0245, 1.5270), (s * .0300, 1.5120)], .0020); tra([(s * .0030, 1.6060), (s * .0022, 1.5985)], .0018)
    else:
        k = .0058 if boca == 'sonrisa' else -.0012
        man([(-.0205, z + k * .8), (-.0110, z + .0052), (-.0040, z + .0082), (0, z + .0064), (.0040, z + .0082), (.0110, z + .0052), (.0205, z + k * .8), (.0100, z + .0008), (0, z - .0004), (-.0100, z + .0008)], SUP)
        man([(-.0165, z - .0004), (-.0080, z - .0008), (0, z - .0016), (.0080, z - .0008), (.0165, z - .0004), (.0095, z - .0072), (0, z - .0088), (-.0095, z - .0072)], INF)
        man([(-.0085, z - .0036), (-.0010, z - .0042), (.0045, z - .0038), (.0015, z - .0062), (-.0055, z - .0060)], BR)
        tra([(-.0218, z + k), (-.0125, z + .0012), (-.0045, z + .0018), (0, z - .0002), (.0045, z + .0018), (.0125, z + .0012), (.0218, z + k)], .0033, t=(.45, .45)); tra([(-.0088, z - .0112), (0, z - .0128), (.0088, z - .0112)], .0014, LIN)
        if boca == 'sonrisa': [tra([(s * .0244, z + k + .0046), (s * .0262, z + k + .0010), (s * .0250, z + k - .0025)], .0018) for s in (-1, 1)]
    im = im.resize((W // 2, H // 2), Image.LANCZOS)
    if out: im.save(out)
    return im


_L = []


def LIENZO():
    if not _L: _L.append(tono_rostro())
    return _L[0]


def mat_rostro(img):
    """Tres tonos pintados mas la capa de rasgos (nodo CARA, cambia con la expresion)."""
    def rasgos(s, out, v, d):
        uv = s.n('ShaderNodeAttribute', attribute_name='cara'); t = s.n('ShaderNodeTexImage', extension='CLIP', interpolation='Cubic'); t.name = 'CARA'; t.image = img; s.l(uv.outputs['Vector'], t.inputs[0])
        ny = s.n('ShaderNodeAttribute', attribute_name='rny'); return s.mix(s.val('MULTIPLY', t.outputs['Alpha'], s.step(s.val('MULTIPLY', ny.outputs['Fac'], -1), .10, .05)), out, t.outputs['Color'])
    return A.toon3('j_cara', PIEL, (LIENZO().imagen('j_tono_cara'), None), extra=rasgos, cast=False, edge=(.30, -.02), fijo='luz')


def malla_cabeza(h=.0020):
    ob, v = A.malla('j_cabeza', sdf_craneo, (-.095, -.135, 1.445), (.095, .135, 1.760), h)
    A.attr3(ob, 'cara', np.c_[(v[:, 0] - cara.X0) / (cara.X1 - cara.X0), (v[:, 2] - cara.Z0) / (cara.Z1 - cara.Z0), 0 * v[:, 0]]); P.attr(ob, 'luz', np.minimum(np.minimum(-v[:, 0] - .030, .035 - v[:, 1]), v[:, 2] - (1.4735 + .600 * np.clip(v[:, 1] + .082, -.02, .105)))); return ob, v


def malla_oreja(s, h=.0010):
    """Devuelve la oreja con dos mascaras: hueco (sombra) y surco (tinta)."""
    lo, hi = np.array([.058, -.008, 1.538]), np.array([.102, .052, 1.616])
    ob, v = A.malla('j_oreja', lambda p: sdf_oreja(p * [s, 1, 1]), lo if s > 0 else [-hi[0], lo[1], lo[2]], hi if s > 0 else [-lo[0], hi[1], hi[2]], h)
    q = v * [s, 1, 1]; a = math.radians(24); u = (q[:, 0] - .080) * math.cos(a) - (q[:, 1] - .020) * math.sin(a); w = q[:, 2] - 1.576; t = (q[:, 0] - .080) * math.sin(a) + (q[:, 1] - .020) * math.cos(a) - .16 * w
    fuera = u > 0; r = np.hypot((t - .0005) / .0128, (w - .0045) / .0225); ang = np.arctan2(w - .0045, t)
    P.attr(ob, 'hueco', np.where(fuera, 1 - np.hypot((t + .0005) / .0088, (w + .0015) / .0150), -1)); P.attr(ob, 'surco', np.where(fuera, np.where(np.abs(ang + 1.9) < .75, -1, .055 - np.abs(r - 1)), -1)); return ob, v


def mat_oreja():
    return A.toon3('j_oreja', PIEL, capas=[('hueco', (PIEL[1], PIEL[2], PIEL[2])), ('surco', (TINTA,) * 3)], cast=False, edge=(.30, -.02))


# trazos de tinta en 3D (puntos desde donde se lanza, direccion, ancho): aletas de la nariz
def trazos_cabeza():
    L = []
    for s in (-1, 1): L.append(([(s * a, y, z) for a, y, z in ((.0375, -.135, 1.5455), (.0412, -.130, 1.5418), (.0408, -.130, 1.5368), (.0385, -.133, 1.5340))], (-s * .75, 1, 0), .0016))
    return L


# ---------- pelo ----------
CR0, RR0 = np.array([0, .026, 1.640]), np.array([.0765, .106, .1000])          # craneo
CR1, RR1 = np.array([.010, .026, 1.650]), np.array([.1080, .118, .1150])       # volumen del peinado
PELO = ((108, 104, 202), (60, 58, 152), (13, 17, 80)); TPELO = (6, 7, 30)


def frente_y(x, z, h=0.):
    """y de la piel en (x, z) menos h: para apoyar mechones sobre la frente."""
    n = CUADRA(z); return float(.020 - (.020 - FRENTE(z)) * np.maximum(1 - (np.abs(x) / ANCHO(z))**n, 0)**(1 / n) - h)


def vol(x, z, k=1., atras=False):
    """Punto del volumen del peinado visto de frente en (x, z)."""
    c, r = CR0 + (CR1 - CR0) * k, RR0 + (RR1 - RR0) * k; q = 1 - ((x - c[0]) / r[0])**2 - ((z - c[2]) / r[2])**2
    return (x, c[1] + (1 if atras else -1) * r[1] * math.sqrt(max(q, 0)), z)


def _giro(n, eje, a):
    e = np.array(eje, float); e /= np.linalg.norm(e); return n * math.cos(a) + np.cross(e, n) * math.sin(a) + e * (n @ e) * (1 - math.cos(a))


def arco(a, e, eje, ang, h0=.0, h1=1., punta=.10, m=7, sube=.30, onda=0.):
    """Mechon pegado al volumen: nace en (azimut a, elevacion e), gira ang grados sobre eje y despega la punta."""
    a, e = math.radians(a), math.radians(e); n0 = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); out = []
    for t in np.linspace(0, 1, m):
        n = _giro(_giro(n0, eje, math.radians(ang) * t), n0, onda * t * t); k = h0 + (h1 - h0) * min(1, t / sube)**.6; c, r = CR0 + (CR1 - CR0) * k, RR0 + (RR1 - RR0) * k; out.append(c + n * r * (1 + punta * max(0, (t - .62) / .38)**2))
    return out


def px(x, y):
    """Pixel de la lamina de referencia -> (x, z) del marco de la cabeza."""
    return (x - 142.3) * .003887, 1.466 + (84.5 - y) * .003887


# mechones calcados de la referencia (pixeles): raiz ... punta
COPETE = [[(127, 34), (120.5, 31), (116.5, 26), (117, 20), (119.5, 14.5)], [(130, 33.5), (123, 28), (121, 20), (124, 13), (127.7, 7)], [(133, 33.5), (127.5, 26), (128, 17), (134, 10), (142, 2)],
          [(136.5, 33), (134, 24), (136, 15), (144, 8.5), (150, 6), (154.8, .3)], [(139.5, 32.5), (138, 22), (142, 14), (150, 9.5), (158, 9), (164.5, 5)], [(142, 32.5), (143, 22), (149, 14.5), (158, 12), (166, 13), (172.3, 10.5)],
          [(144, 32.5), (147.5, 23), (154.5, 17.5), (163, 17), (170.5, 20.5), (177, 17.5)], [(146, 32.5), (151, 25), (158.5, 21.5), (167, 24), (174, 29.5), (182, 26)], [(148, 33), (154, 28), (161.5, 28), (169, 31.5), (174.5, 36), (181.5, 32)],
          [(150, 34.5), (156.5, 33.5), (163.5, 36), (169.5, 41), (174, 46.5), (179.5, 44)], [(151, 36), (157.5, 37.5), (164.5, 43), (170, 50), (174.5, 56)]]
SIEN_D = [[(128, 34.5), (122, 34), (117, 35.5), (110.5, 40.5)], [(129, 36.5), (123, 38), (118, 41), (113.5, 48)], [(130, 38), (125.5, 40), (121, 44.5), (116, 52)], [(128.5, 39), (124.5, 43), (122, 48), (120, 55)]]
FLECO = [[(140.5, 32.5), (136.5, 34.5), (132, 38), (125.5, 47)], [(141, 33), (138, 35.5), (136, 38.5), (133.8, 43.5)], [(139, 32), (133.5, 35), (128.5, 39), (123.5, 45)], [(145.5, 32.5), (148.5, 35.5), (150, 40), (151.8, 47)],
         [(146.5, 32.5), (151, 35.5), (154.5, 39.5), (157.5, 45.5)], [(147.5, 32.5), (153, 35.5), (158.5, 39.5), (162.5, 45), (164, 53)], [(142.3, 32), (141.5, 35), (140.4, 39)], [(143.8, 32), (145.4, 35), (146.6, 39.6)]]
NUCA = [[(162, 52), (168, 56), (170.5, 60.5), (174, 60)], [(162, 56), (167, 62), (169, 67.5), (172, 69.5)], [(161, 60), (165.5, 67), (167, 74), (169, 79)], [(160, 62), (163.5, 70), (164.5, 77), (166, 83)],
        [(125, 56), (122.5, 60), (121.5, 65), (118.5, 69.5)], [(126, 60), (123.5, 66), (122.5, 72), (121.5, 78.5)], [(127, 62), (125, 68), (124.5, 74), (124.8, 80)]]


def peinado():
    L = []; rng = np.random.RandomState(4); J = lambda k: rng.uniform(-k, k)
    add = lambda p, w, g, **k: L.append(dict(p=p, w=w, g=g, **k))

    def calco(pts, k1=1., punta=.050, raiz=.004):
        q = [px(*a) for a in pts]; n = len(q); out = [(q[0][0], frente_y(*q[0]) + raiz, q[0][1])]
        for i, (x, z) in enumerate(q[1:-1]): out.append(vol(x, z, k1 * (.72 + .28 * min(1, (i + 1) / 2))))
        return out + [(q[-1][0], punta, q[-1][1])]
    for i, m in enumerate(COPETE): add(calco(m, punta=(.020, .034, .050, .066, .084, .070, .092, .058, .088, .052, .078)[i]), .0165 if 1 < i < 9 else .0150, .0120 if i > 2 else .0085, r=.42, pk=.42, ex=1.2)
    for a, b in zip(COPETE[1:-1], COPETE[2:]):                                        # relleno: mechones intermedios, mas hundidos y cortos
        n = 7; f = lambda m: np.stack([np.interp(np.linspace(0, len(m) - 1, n), range(len(m)), np.array(m, float)[:, j]) for j in (0, 1)], -1); m = (f(a) + f(b)) / 2; m = m[:6]; add(calco(m, .86, punta=.055 + J(.03)), .0140, .0100, r=.45, pk=.40, ex=1.1)
    for m in SIEN_D: add(calco(m, .80, punta=.004), .0110, .0085, r=.50, pk=.35, ex=1.1)
    for m in FLECO:
        q = [px(*a) for a in m]; h = (.002, .013, .016, .012, .008); n = len(q); add([(x, frente_y(np.clip(x, -.071, .071), z, h[i] if n > 3 else h[i] * .6), z) for i, (x, z) in enumerate(q)], .0088 if n > 3 else .0045, .0065 if n > 3 else .004, r=.55, pk=.30, ex=1.0)
    for m in NUCA:
        q = [px(*a) for a in m]; add([(x, .050 - .004 * i, z) for i, (x, z) in enumerate(q)], .0112, .0075, r=.8, pk=.3, ex=1.1)
        add([(x * .90, .066 - .003 * i, z + .006 - .004 * i) for i, (x, z) in enumerate(q)], .0120, .0080, r=.8, pk=.3, ex=1.1)
    # lados: sobre las orejas y hacia atras
    for s in (-1, 1):
        for a, e, ang, l in ((64, 2, 50, .20), (74, -8, 40, .22), (80, 14, 52, .22), (98, 2, 46, .22), (102, 26, 50, .22), (118, -12, 40, .24), (122, 12, 44, .24)):
            add(arco(s * a + J(3), e, (-.30, 0, s * 1.0), ang + J(5), .1, .92, l + J(.05)), .0150, .0100, r=.55, pk=.4, ex=1.1)
        [add([(s * .0735, y, 1.640), (s * .0790, y + .002, 1.618), (s * .0785, y + .004, z + .014), (s * .0745, y + .001, z)], .0105, .0055, r=.9, pk=.25, ex=1.0) for y, z in ((-.034, 1.588), (-.022, 1.574), (-.010, 1.590))]                 # patilla
    for s in (-1, 1): [add(arco(s * a, -17, (-.12, 0, s * 1.0), 46 + J(6), .1, .74, .24 + J(.05)), .0120, .0080, r=.6, pk=.4, ex=1.1) for a in (68, 84)]
    # coronilla y espalda: hacia abajo, en llamas anchas que alternan de lado
    for i, a in enumerate(np.arange(-160, 181, 40)): add(arco(a, 72, (-1, .10, .10), 62 + J(8), .7, 1.04, .22 + J(.05), onda=.35 * (-1)**i), .0215, .0115, r=.6, ex=1.25)
    for i, a in enumerate(np.arange(106, 255, 21)): add(arco(a, 50 + J(5), (-1, .0, .0) if abs(a - 180) < 50 else (-.7, 0, .5 if a < 180 else -.5), 56 + J(8), .7, 1.0, .24 + J(.06), onda=.45 * (-1)**i), .0210, .0110, r=.6, ex=1.25)
    for i, a in enumerate(np.arange(112, 249, 19.5)): add(arco(a, 20 + J(5), (-1, .0, .0) if abs(a - 180) < 50 else (-.8, 0, .4 if a < 180 else -.4), 50 + J(8), .6, .92, .28 + J(.06), onda=-.45 * (-1)**i), .0195, .0105, r=.6, ex=1.25)
    for i, a in enumerate(np.arange(120, 241, 20)): add(arco(a, -10 + J(5), (-1, 0, 0), 46 + J(8), .4, .78, .30 + J(.07), onda=.4 * (-1)**i), .0180, .0095, r=.6, ex=1.25)
    for i, (x, z) in enumerate(((-.050, 1.486), (-.031, 1.462), (-.010, 1.478), (.010, 1.452), (.031, 1.474), (.050, 1.462))): add([(x * .8, .112 - abs(x) * .5, 1.570), (x, .108 - abs(x) * .5, 1.535), (x * 1.1, .096 - abs(x) * .4, 1.505), (x * 1.25 + .012 * (-1)**i, .106 - abs(x) * .3, z)], .0165, .0080, r=.7, ex=1.25)
    return L


def sdf_casco(p):
    """Base oscura del pelo bajo los mechones, con la linea de nacimiento."""
    y, z, x = p[..., 1], p[..., 2], np.abs(p[..., 0]); c, r = CR0 + (CR1 - CR0) * .55, RR0 + (RR1 - RR0) * .55
    linea = np.interp(y, [-.090, -.070, -.050, -.034, -.020, -.004, .010, .035, .050, .075, .110], [1.662, 1.651, 1.636, 1.620, 1.604, 1.606, 1.606, 1.600, 1.555, 1.512, 1.498])
    linea = np.where(y < -.058, 1.6570 - .0130 * np.clip((x - .016) / .018, 0, 1), linea)
    d = np.maximum(np.minimum(ell(p, c, r), sdf_craneo(p) - .0060), (linea - z) * .8); return np.minimum(d, np.maximum(ell(p, (0, .062, 1.560), (.064, .058, .085)), (linea - z) * .8))


def mat_pelo():
    s = P.NT('j_pelo'); geo = s.n('ShaderNodeNewGeometry'); dot = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); s.l(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = P.LIGHT
    at = lambda n: s.n('ShaderNodeAttribute', attribute_name=n).outputs['Fac']; u, v, q = at('u'), at('v'), at('sem')
    t = s.val('ADD', dot.outputs['Value'], s.val('MULTIPLY', s.val('SUBTRACT', u, .50), .85))
    out = s.mix(s.step(t, 1.02, .012), s.mix(s.step(t, .56, .012), lin(PELO[2]), lin(PELO[1])), lin(PELO[0]))
    k = s.val('SUBTRACT', 1, s.val('POWER', s.val('ABSOLUTE', s.val('DIVIDE', s.val('SUBTRACT', u, .30), .26)), 2)); ray = s.val('SUBTRACT', s.val('MULTIPLY', k, .085), s.val('ABSOLUTE', s.val('SUBTRACT', v, s.val('SUBTRACT', s.val('MULTIPLY', q, .9), .45))))
    ray = s.val('MULTIPLY', s.step(ray, 0, .01), s.step(q, .38, .001)); out = s.mix(ray, out, lin((92, 98, 176)))
    em = s.n('ShaderNodeEmission'); o = s.n('ShaderNodeOutputMaterial'); s.l(out, em.inputs[0]); s.l(em.outputs[0], o.inputs[0]); return s.m


def pelo():
    """Mechones y casco, sin material."""
    return A.mechones('j_pelo', peinado(), CR0), A.malla('j_casco', sdf_casco, (-.115, -.115, 1.47), (.125, .160, 1.775), .0035)
