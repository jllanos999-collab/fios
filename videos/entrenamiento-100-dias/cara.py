"""Caras 2D (estilo anime) que se proyectan sobre la cabeza 3D. Una textura por expresion."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

X0, X1, Z0, Z1 = -.115, .115, 1.455, 1.725      # ventana de la cara en metros
W = 2048
H = int(W * (Z1 - Z0) / (X1 - X0))
INK = (24, 14, 16, 255)

# ojo: apertura arriba/abajo, ceja (alto, inclinacion), pupila, boca
EXPR = {
    'chill':    dict(up=.0044, lo=.0036, brow=0,     tilt=0,     px=0, py=0, mouth='smirk'),
    'decidido': dict(up=.0072, lo=.0044, brow=-.004, tilt=.0065, px=0, py=0, mouth='firme'),
    'dolor':    dict(up=.0000, lo=.0000, brow=-.004, tilt=.0060, px=0, py=0, mouth='dientes', shut=True, sweat=True),
    'susto':    dict(up=.0135, lo=.0095, brow=.0090, tilt=-.004, px=0, py=0, mouth='o', small=True, sweat=True),
    'feliz':    dict(up=.0000, lo=.0000, brow=.0040, tilt=-.002, px=0, py=0, mouth='risa', smile_eyes=True),
    'cansado':  dict(up=.0030, lo=.0040, brow=.0020, tilt=-.0065, px=0, py=-.001, mouth='jadeo', sweat=True, bags=True),
}


def P(x, z):
    return ((x - X0) / (X1 - X0) * W, (Z1 - z) / (Z1 - Z0) * H)


def curve(pts, n=40):
    """Catmull-Rom por los puntos dados."""
    p = np.array(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.vstack(out + [p[-2:-1]])


def poly(dr, pts, fill):
    dr.polygon([P(*q) for q in pts], fill=fill)


def stroke(dr, pts, w, fill=INK, taper=(0.15, 0.15)):
    """Trazo de tinta con grosor variable (w en metros)."""
    c = curve(pts)
    t = np.linspace(0, 1, len(c))
    k = np.minimum(1, np.minimum(taper[0] + t * 4, taper[1] + (1 - t) * 4))
    for (x, z), kk in zip(c, k):
        r = w * kk / 2 / (X1 - X0) * W
        u, v = P(x, z)
        dr.ellipse([u - r, v - r, u + r, v + r], fill=fill)


def face(expr='chill', out=None):
    e = EXPR[expr]
    im = Image.new('RGBA', (W, H), (70, 36, 26, 0))
    dr = ImageDraw.Draw(im)
    # sombra del flequillo y barba incipiente, translucidas
    lay = Image.new('RGBA', (W, H), (60, 26, 26, 0)); dl = ImageDraw.Draw(lay); xs = np.linspace(-.115, .115, 300)
    top = 1.652 + .005 * np.sin(xs * 150) + .003 * np.sin(xs * 330 + 1) - .9 * np.abs(xs)**1.6 * 3
    dl.polygon([P(-.115, 1.73)] + [P(a, b) for a, b in zip(xs, top)] + [P(.115, 1.73)], fill=(66, 26, 30, 120))
    barb = Image.new('RGBA', (W, H), (52, 30, 32, 0)); db = ImageDraw.Draw(barb)
    db.ellipse([*P(-.024, 1.503), *P(.024, 1.474)], fill=(52, 30, 32, 95)); barb = barb.filter(ImageFilter.GaussianBlur(26))
    im = Image.alpha_composite(Image.alpha_composite(im, lay), barb); dr = ImageDraw.Draw(im)
    ez, ex, hw = 1.598, .0400, .0205
    for s in (-1, 1):
        f = lambda x, z: (s * (ex + x), ez + z)
        shut, smile = e.get('shut'), e.get('smile_eyes')
        if shut or smile:
            b = .008 if smile else -.004
            stroke(dr, [f(-hw, -b * .5), f(-.004, b * .6), f(.008, b * .5), f(hw, -b * .6)], .0050)
            if shut:
                stroke(dr, [f(hw * .9, .004), f(hw * .45, .000)], .0026)
                stroke(dr, [f(-hw * 1.0, .010), f(-hw * .6, .002)], .0026)
        else:
            up, lo = e['up'], e['lo']
            top = curve([f(-hw, -.0025), f(-.010, up * .85), f(.003, up), f(.013, up * .75), f(hw, .0010)])
            bot = curve([f(hw, .0010), f(.010, -lo * .85), f(-.002, -lo), f(-.012, -lo * .8), f(-hw, -.0025)])
            eye = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d2 = ImageDraw.Draw(eye)
            poly(d2, np.vstack([top, bot]), (250, 246, 240, 255))
            mask = eye.split()[3]
            iris = Image.new('RGBA', (W, H), (250, 246, 240, 255))
            d3 = ImageDraw.Draw(iris)
            r = .0052 if e.get('small') else .0088
            cx, cz = f(0, 0); cx += e['px']; cz += e['py'] + .0008
            for rr, col in ((r, (38, 20, 14)), (r * .80, (92, 52, 30)), (r * .48, (16, 8, 8))):
                a, b = P(cx - rr, cz + rr), P(cx + rr, cz - rr)
                d3.ellipse([a, b], fill=col + (255,))
            a, b = P(cx - r * .55, cz + r * .75), P(cx - r * .05, cz + r * .25)
            d3.ellipse([a, b], fill=(255, 255, 255, 255))
            # sombra del parpado
            poly(d3, np.vstack([top + [0, .004], (top - [0, .0022])[::-1]]), (150, 128, 132, 255))
            im.paste(iris, (0, 0), mask)
            dr = ImageDraw.Draw(im)
            stroke(dr, [f(-hw, -.0025), f(-.010, up * .85), f(.003, up), f(.013, up * .75), f(hw + .003, -.0002)], .0048, taper=(.3, .4))
            stroke(dr, [f(.014, -lo * .55), f(-.002, -lo), f(-.012, -lo * .7)], .0016)
            stroke(dr, [f(-.013, up + .0052), f(.002, up + .0072), f(.017, up + .0040)], .0017, (74, 38, 28, 255))
            if e.get('bags'):
                stroke(dr, [f(-.012, -lo - .006), f(.002, -lo - .0085), f(.014, -lo - .005)], .0020, (92, 50, 42, 255))
        # ceja: gruesa por dentro, fina por fuera
        bz, t = .0215 + e['brow'], e['tilt']
        c = curve([f(-.0215, bz - .0005 - t), f(-.006, bz + .0014 - t * .3), f(.010, bz + .0024 + t * .3), f(.0275, bz - .0022 + t * .5)])
        n = np.linspace(0, 1, len(c)); th = .0043 * (1 - n**2.2 * .85) * np.minimum(1, .55 + n * 5)
        poly(dr, np.vstack([c + np.c_[0 * th, th], (c - np.c_[0 * th, th])[::-1]]), (26, 15, 15, 255))
    # nariz ancha: aletas y sombra bajo la punta
    nz = 1.5530
    for s in (-1, 1):
        stroke(dr, [(s * .0240, nz + .008), (s * .0282, nz + .001), (s * .0225, nz - .0055)], .0021)
        stroke(dr, [(s * .0150, nz - .0062), (s * .0090, nz - .0042), (s * .0045, nz - .0064)], .0028)
    # bigote fino, con hueco bajo la nariz y caido en las comisuras
    mz = 1.5345
    lift = {'risa': .004, 'o': .003, 'jadeo': .002}.get(e['mouth'], 0)
    for s in (-1, 1):
        c = curve([(s * .0030, mz + .0002 + lift), (s * .014, mz + .0018 + lift), (s * .027, mz - .0008 + lift), (s * .0365, mz - .0070)])
        n = np.linspace(0, 1, len(c)); th = .0026 * np.minimum(1, .35 + n * 3) * (1 - n**3 * .8)
        poly(dr, np.vstack([c + np.c_[0 * th, th], (c - np.c_[0 * th, th])[::-1]]), (34, 20, 19, 255))
    # boca
    bz, m = 1.5190, e['mouth']
    LIP = (138, 72, 62, 255)
    if m == 'smirk':
        poly(dr, curve([(-.020, bz), (-.008, bz - .0085), (.008, bz - .0088), (.021, bz + .001), (0, bz - .001), (-.020, bz)]), LIP)
        stroke(dr, [(-.0310, bz + .0028), (-.018, bz - .0006), (.004, bz - .0010), (.021, bz + .0016), (.0325, bz + .0066)], .0028)
        stroke(dr, [(.0350, bz + .0102), (.0368, bz + .0055), (.0350, bz + .0012)], .0018)
    elif m == 'firme':
        poly(dr, curve([(-.018, bz - .001), (-.006, bz - .0085), (.006, bz - .0085), (.018, bz - .001), (0, bz - .001), (-.018, bz - .001)]), LIP)
        stroke(dr, [(-.0245, bz - .003), (-.010, bz), (.010, bz), (.0245, bz - .003)], .0030)
    elif m in ('dientes', 'risa', 'o', 'jadeo'):
        sh = {'dientes': [(-.029, bz + .002), (0, bz + .0055), (.029, bz + .002), (.026, bz - .0095), (0, bz - .0110), (-.026, bz - .0095), (-.029, bz + .002)],
              'risa': [(-.030, bz + .0075), (0, bz + .0035), (.030, bz + .0075), (.021, bz - .0115), (0, bz - .0180), (-.021, bz - .0115), (-.030, bz + .0075)],
              'o': [(-.0115, bz - .003), (0, bz + .0065), (.0115, bz - .003), (.0105, bz - .013), (0, bz - .0190), (-.0105, bz - .013), (-.0115, bz - .003)],
              'jadeo': [(-.020, bz - .003), (0, bz + .0045), (.020, bz - .003), (.015, bz - .0125), (0, bz - .0155), (-.015, bz - .0125), (-.020, bz - .003)]}[m]
        c = curve(sh)
        lay = Image.new('RGBA', (W, H), (78, 20, 26, 255)); dl = ImageDraw.Draw(lay)
        if m == 'dientes':
            dl.rectangle([0, 0, W, H], fill=(248, 244, 236, 255))
            stroke(dl, [(-.03, bz - .0030), (0, bz - .0025), (.03, bz - .0030)], .0016, taper=(1, 1))
            for k in np.arange(-.021, .022, .007):
                stroke(dl, [(k, bz + .008), (k, bz - .014)], .0010, (150, 130, 126, 255), (1, 1))
        else:
            a, b = P(-.016, bz - .0100), P(.016, bz - .030); dl.ellipse([a, b], fill=(196, 84, 84, 255))
            if m != 'o':
                poly(dl, [(-.035, bz + .02), (.035, bz + .02), (.030, bz + .0012), (0, bz - .0012), (-.030, bz + .0012)], (248, 244, 236, 255))
        mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([P(*q) for q in c], fill=255)
        im.paste(lay, (0, 0), mk); dr = ImageDraw.Draw(im)
        stroke(dr, sh, .0026, taper=(1, 1))
    # sombra bajo el labio y barbita corta
    stroke(dr, [(-.0085, 1.5015 - (.007 if m in ('o', 'risa', 'jadeo') else 0)), (.0085, 1.5015 - (.007 if m in ('o', 'risa', 'jadeo') else 0))], .0022, (86, 46, 36, 255))
    if e.get('sweat'):
        for x, z, k in ((.070, 1.622, 1), (-.074, 1.600, .8)):
            c = curve([(x, z + .012 * k), (x + .0045 * k, z), (x, z - .0055 * k), (x - .0045 * k, z), (x, z + .012 * k)])
            poly(dr, c, (190, 228, 248, 255)); stroke(dr, c[::20], .0014, taper=(1, 1))
    im = im.resize((W // 2, H // 2), Image.LANCZOS)
    if out:
        im.save(out)
    return im


if __name__ == '__main__':
    import sys
    for k in EXPR:
        face(k, f'{sys.argv[1]}/cara_{k}.png')
