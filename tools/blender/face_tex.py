"""Dibuja la cara de Fia (ojos, cejas, boca, rubor) como textura, al estilo de los modelos anime/MMD.

La textura cubre x en [-0.5, 0.5] y z en [-0.65, 0.35] (coordenadas locales de la cabeza) y se
proyecta de frente sobre la cara. Uso: python3 face_tex.py <carpeta>  -> face_<expresion>.png
"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 4096                      # se dibuja grande y se reduce (antialias)
OUT = 2048
X0, Z1, SPAN = -0.5, 0.35, 1.0

def P(x, z):
    return ((x - X0) / SPAN * S, (Z1 - z) / SPAN * S)

def poly(pts):
    return [P(x, z) for x, z in pts]

def ell_pts(cx, cz, rx, rz, n=90, a0=0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cz + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

def stroke(dr, pts, w0, w1, col, wmid=None):
    """Trazo con grosor variable (como un pincel)."""
    n = len(pts)
    for i in range(n - 1):
        t = i / (n - 1)
        w = (w0 + (w1 - w0) * t) if wmid is None else (w0 + (wmid - w0) * (t / .5) if t < .5 else wmid + (w1 - wmid) * ((t - .5) / .5))
        a, b = P(*pts[i]), P(*pts[i + 1]); r = w * S / 2
        dr.line([a, b], fill=col, width=max(1, int(r * 2)))
        dr.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=col)

def grad_layer(cx, cz, rz, top, bot):
    """Degradado vertical (oscuro arriba, claro abajo) para el iris."""
    g = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    y0 = P(0, cz + rz)[1]; y1 = P(0, cz - rz)[1]
    for y in range(int(y0), int(y1) + 1):
        t = min(1, max(0, (y - y0) / max(1, (y1 - y0)))) ** 1.15
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,)
        d.line([(0, y), (S, y)], fill=c)
    return g

def mask(shape_pts):
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).polygon(poly(shape_pts), fill=255); return m

LASH = (28, 18, 48, 255)
LINE = (60, 34, 52, 255)

EZ, EX = -0.12, 0.18          # altura y separación de los ojos (los usa también el modelo 3D)

def eye_open_curves(cx, cz, side):
    """Contorno del ojo abierto: párpado superior, inferior y el iris (centro y radios)."""
    w, h = 0.122, 0.135
    inn, out = cx - side * w, cx + side * w
    top = bez((inn, cz + 0.01), (inn + side * 0.03, cz + h * 1.05), (out - side * 0.04, cz + h * 1.1), (out, cz + h * 0.55))
    bot = bez((out, cz + h * 0.55), (out - side * 0.01, cz - h * 0.7), (inn + side * 0.06, cz - h * 0.95), (inn, cz + 0.01))
    return top, bot, (cx - side * 0.004, cz - 0.004), (0.088, 0.116)

def eye_closed_curve(cx, cz, side, smile=True):
    w = 0.1; inn, out = cx - side * w, cx + side * w
    if smile:
        return bez((inn, cz - 0.01), (inn + side * 0.05, cz + 0.06), (out - side * 0.05, cz + 0.06), (out, cz - 0.005), 30)
    return bez((inn, cz + 0.01), (inn + side * 0.05, cz - 0.04), (out - side * 0.05, cz - 0.04), (out, cz + 0.015), 30)

def eye_open(img, cx, cz, side, look=(0, 0)):
    """side=+1 ojo derecho de la pantalla, -1 izquierdo."""
    w, h = 0.122, 0.135
    inn, out = cx - side * w, cx + side * w
    # forma del ojo (párpado superior más curvo, inferior más plano)
    top = bez((inn, cz + 0.01), (inn + side * 0.03, cz + h * 1.05), (out - side * 0.04, cz + h * 1.1), (out, cz + h * 0.55))
    bot = bez((out, cz + h * 0.55), (out - side * 0.01, cz - h * 0.7), (inn + side * 0.06, cz - h * 0.95), (inn, cz + 0.01))
    shape = top + bot
    m = mask(shape)
    # esclerótica con sombra azulada bajo el párpado
    scl = Image.new('RGBA', (S, S), (252, 252, 255, 255))
    sh = Image.new('RGBA', (S, S), (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon(poly(top + [(out, cz + h * 0.25), (inn, cz - 0.02)]), fill=(150, 165, 215, 105))
    sh = sh.filter(ImageFilter.GaussianBlur(S * 0.006)); scl.alpha_composite(sh)
    # iris
    ix, iz = cx + look[0] * 0.03 - side * 0.004, cz - 0.004 + look[1] * 0.02
    irx, irz = 0.088, 0.116
    ir = grad_layer(ix, iz, irz, (12, 22, 90), (70, 165, 255))
    im = Image.new('L', (S, S), 0); dm = ImageDraw.Draw(im); dm.ellipse([*P(ix - irx, iz + irz), *P(ix + irx, iz - irz)], fill=255)
    dr = ImageDraw.Draw(ir)
    # anillo exterior oscuro y detalles radiales
    for k in range(48):
        a = k / 48 * 2 * math.pi
        p0 = P(ix + math.cos(a) * irx * 0.45, iz + math.sin(a) * irz * 0.45); p1 = P(ix + math.cos(a) * irx * 0.9, iz + math.sin(a) * irz * 0.9)
        dr.line([p0, p1], fill=(150, 210, 255, 30), width=int(S * 0.0015))
    ring = Image.new('L', (S, S), 0); dd = ImageDraw.Draw(ring)
    dd.ellipse([*P(ix - irx, iz + irz), *P(ix + irx, iz - irz)], outline=255, width=int(S * 0.006))
    ir.paste((8, 14, 60, 255), mask=ring.filter(ImageFilter.GaussianBlur(S * 0.002)))
    # pupila
    dr.ellipse([*P(ix - irx * 0.42, iz + irz * 0.48), *P(ix + irx * 0.42, iz - irz * 0.4)], fill=(6, 10, 45, 255))
    # brillo inferior (reflejo suave)
    glow = Image.new('RGBA', (S, S), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([*P(ix - irx * 0.6, iz - irz * 0.1), *P(ix + irx * 0.6, iz - irz * 0.95)], fill=(140, 230, 255, 150))
    ir.alpha_composite(glow.filter(ImageFilter.GaussianBlur(S * 0.008)))
    scl.paste(ir, mask=im)
    # sombra del párpado sobre el iris
    sh2 = Image.new('RGBA', (S, S), (0, 0, 0, 0)); ImageDraw.Draw(sh2).polygon(poly(top + [(out, cz + h * 0.35), (inn, cz - 0.0)]), fill=(10, 15, 60, 120))
    scl.alpha_composite(sh2.filter(ImageFilter.GaussianBlur(S * 0.005)))
    # brillos
    d2 = ImageDraw.Draw(scl)
    hx, hz = ix - side * 0.028, iz + 0.04
    d2.ellipse([*P(hx - 0.026, hz + 0.03), *P(hx + 0.026, hz - 0.03)], fill=(255, 255, 255, 255))
    d2.ellipse([*P(ix + side * 0.035 - 0.011, iz - 0.045 + 0.011), *P(ix + side * 0.035 + 0.011, iz - 0.045 - 0.011)], fill=(255, 255, 255, 235))
    img.paste(scl, mask=m)
    dr = ImageDraw.Draw(img)
    # pestaña superior gruesa con "ala" exterior
    stroke(dr, top, 0.007, 0.016, LASH, wmid=0.017)
    wing = bez((out - side * 0.005, cz + h * 0.62), (out + side * 0.015, cz + h * 0.72), (out + side * 0.03, cz + h * 0.8), (out + side * 0.04, cz + h * 0.9), 12)
    stroke(dr, wing, 0.012, 0.002, LASH)
    for k in range(2):
        t = 0.68 + k * 0.16; p = top[int(t * (len(top) - 1))]
        q = bez(p, (p[0] + side * 0.006, p[1] + 0.008), (p[0] + side * 0.014, p[1] + 0.012), (p[0] + side * 0.022, p[1] + 0.011), 8)
        stroke(dr, q, 0.006, 0.001, LASH)
    # pestaña inferior fina (mitad exterior)
    stroke(dr, bot[2:22], 0.004, 0.0015, LINE)
    # pliegue del párpado
    crease = bez((inn + side * 0.03, cz + h * 1.12), (inn + side * 0.08, cz + h * 1.3), (out - side * 0.05, cz + h * 1.3), (out - side * 0.01, cz + h * 0.98), 24)
    stroke(dr, crease, 0.002, 0.003, (150, 90, 100, 200))

def eye_closed(img, cx, cz, side, smile=True):
    dr = ImageDraw.Draw(img); w = 0.1
    inn, out = cx - side * w, cx + side * w
    if smile:   # ojo cerrado feliz (arco hacia arriba)
        arc = bez((inn, cz - 0.01), (inn + side * 0.05, cz + 0.06), (out - side * 0.05, cz + 0.06), (out, cz - 0.005), 30)
    else:       # ojo cerrado relajado (arco hacia abajo, como dormido)
        arc = bez((inn, cz + 0.01), (inn + side * 0.05, cz - 0.04), (out - side * 0.05, cz - 0.04), (out, cz + 0.015), 30)
    stroke(dr, arc, 0.006, 0.011, LASH, wmid=0.013)
    if not smile:
        for k in range(4):
            p = arc[8 + k * 6]
            stroke(dr, [p, (p[0] + side * 0.012, p[1] - 0.018)], 0.005, 0.001, LASH)
    else:
        stroke(dr, [arc[-1], (out + side * 0.03, cz + 0.02)], 0.009, 0.002, LASH)

def brow(img, cx, cz, side, lift=0.0):
    dr = ImageDraw.Draw(img); inn, out = cx - side * 0.07, cx + side * 0.085
    b = bez((inn, cz + 0.205 + lift), (inn + side * 0.05, cz + 0.235 + lift), (out - side * 0.04, cz + 0.235 + lift), (out, cz + 0.2 + lift), 24)
    stroke(dr, b, 0.007, 0.003, (70, 40, 70, 230))

def mouth(img, kind):
    dr = ImageDraw.Draw(img); cz = -0.39
    if kind == 'smile':
        m = bez((-0.045, cz + 0.008), (-0.02, cz - 0.014), (0.02, cz - 0.014), (0.045, cz + 0.008), 24)
        stroke(dr, m, 0.004, 0.004, (120, 50, 60, 255), wmid=0.006)
    elif kind in ('open', 'a', 'o', 'e'):
        w, h = {'open': (0.05, 0.05), 'a': (0.04, 0.06), 'o': (0.026, 0.04), 'e': (0.052, 0.024)}[kind]
        top = (cz + 0.012) if kind != 'o' else cz + 0.01
        shp = bez((-w, top), (-w * 0.6, top - h * 1.25), (w * 0.6, top - h * 1.25), (w, top), 30) if kind in ('open', 'e') else \
            ell_pts(0, top - h * 0.55, w, h * 0.6)
        if kind in ('open', 'e'): shp = shp + bez((w, top), (w * 0.3, top + 0.006), (-w * 0.3, top + 0.006), (-w, top), 10)
        dr.polygon(poly(shp), fill=(110, 30, 50, 255))
        lay = Image.new('RGBA', (S, S), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.ellipse([*P(-w * 0.7, top - h * 0.45), *P(w * 0.7, top - h * 1.3)], fill=(240, 110, 130, 255))
        mm = mask(shp); img.paste(lay, mask=ImageChops.multiply(mm, lay.split()[3]))
        if kind in ('open', 'a'):
            dr2 = ImageDraw.Draw(img); dr2.polygon(poly(bez((-w * 0.75, top - 0.002), (-w * 0.3, top - 0.012), (w * 0.3, top - 0.012), (w * 0.75, top - 0.002), 16)), fill=(255, 255, 255, 235))
        stroke(dr, shp, 0.003, 0.003, (90, 30, 45, 255))

def blush(img):
    lay = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sx in (-1, 1):
        cx, cz = 0.2 * sx, -0.23
        d.ellipse([*P(cx - 0.075, cz + 0.035), *P(cx + 0.075, cz - 0.035)], fill=(255, 120, 140, 110))
    lay = lay.filter(ImageFilter.GaussianBlur(S * 0.012))
    d = ImageDraw.Draw(lay)
    for sx in (-1, 1):
        for k in range(3):
            x = 0.17 * sx + (k - 1) * 0.022
            d.line([P(x + 0.006, -0.215), P(x - 0.006, -0.245)], fill=(235, 110, 130, 150), width=int(S * 0.002))
    img.alpha_composite(lay)

def nose(img):
    d = ImageDraw.Draw(img); stroke(d, [(0.006, -0.27), (0.0, -0.285)], 0.004, 0.002, (215, 150, 140, 200))

def make(expr, mouth_kind=None):
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    blush(img)
    ez = EZ
    for side in (-1, 1):
        cx = EX * side
        if expr == 'closed' or (expr == 'wink' and side == -1):
            eye_closed(img, cx, ez, side, smile=True)
        elif expr == 'sleepy':
            eye_closed(img, cx, ez, side, smile=False)
        else:
            eye_open(img, cx, ez, side)
        brow(img, cx, ez, side, lift=0.01 if expr in ('happy', 'wink') else 0)
    nose(img)
    mouth(img, mouth_kind or {'happy': 'open', 'wink': 'open', 'closed': 'smile', 'sleepy': 'smile', 'neutral': 'smile'}.get(expr, 'smile'))
    return img.resize((OUT, OUT), Image.LANCZOS)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    for e in ('happy', 'wink', 'closed', 'neutral'):
        make(e).save(os.path.join(out, 'face_%s.png' % e))
    for mk in ('a', 'o', 'e', 'smile'):      # bocas para hablar (sincronía de labios)
        make('neutral', mk).save(os.path.join(out, 'face_talk_%s.png' % mk))
    print('ok')
