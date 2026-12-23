"""Escenarios horizontales para videos largos. Cada función construye el lugar y devuelve qué se anima y dónde se mide la luz."""
from kit import *
r90 = (R(90), 0, 0); m_ = mat
def cuarto(k, x0, x1, y1, h, pared, piso, y0=-4.5, techo=None, zoc="#F4F1EA", tabla=0):
    w = m_(pared, .9); k.caja(((x0+x1)/2, y1+.06, h/2), (x1-x0+.24, .12, h), w); k.caja((x0-.06, (y0+y1)/2, h/2), (.12, y1-y0, h), w); k.caja((x1+.06, (y0+y1)/2, h/2), (.12, y1-y0, h), w)
    if techo: k.caja(((x0+x1)/2, (y0+y1)/2, h+.05), (x1-x0+.24, y1-y0+.2, .1), m_(techo, .9))
    if tabla:
        n = int((x1-x0)/tabla)
        for i in range(n): k.caja((x0+(i+.5)*(x1-x0)/n, (y0+y1)/2, -.025), ((x1-x0)/n-.008, y1-y0, .05), m_(piso[i % len(piso)], .7))
    else: k.caja(((x0+x1)/2, (y0+y1)/2, -.025), (x1-x0, y1-y0, .05), m_(piso[0], .8))
    z = m_(zoc, .7); k.caja(((x0+x1)/2, y1-.015, .06), (x1-x0, .03, .12), z)
def ventana(k, x, y, z, w, h, marco="#2A2C35", cols=2, filas=2):
    m = m_(marco, .6)
    for s in (-1, 1): k.caja((x+s*w/2, y, z), (.07, .14, h+.07), m); k.caja((x, y, z+s*h/2), (w+.07, .14, .07), m)
    for i in range(1, cols): k.caja((x-w/2+i*w/cols, y, z), (.04, .08, h), m)
    for i in range(1, filas): k.caja((x, y, z-h/2+i*h/filas), (w, .08, .04), m)
def pared_hueco(k, x0, x1, y, h, wx, wz, ww, wh, color):
    w = m_(color, .9); a, b, c, d = wx-ww/2, wx+ww/2, wz-wh/2, wz+wh/2
    k.caja(((x0+a)/2, y+.06, h/2), (a-x0, .12, h), w); k.caja(((b+x1)/2, y+.06, h/2), (x1-b, .12, h), w); k.caja((wx, y+.06, c/2), (ww, .12, c), w); k.caja((wx, y+.06, (d+h)/2), (ww, .12, h-d), w)
def ciudad_noche(k, y, rnd, n=11, z0=-7, cols=("#1B2138", "#232B47", "#181D30")):
    V = [m_("#FFD48A", .5, 2.2), m_("#FFE9BE", .5, 1.6), m_("#7FB6E8", .5, 1.0), m_("#2C3557", .5)]
    for f, (dy, e) in enumerate(((0, 1), (7, 1.5))):
        for i in range(n): k.edificio((i-(n-1)/2)*2.1*e+rnd.uniform(-.3, .3), y+dy, z0, rnd.uniform(1.4, 2.0)*e, 1.4, 6.5+rnd.uniform(1.5, 5)*e, m_(rnd.choice(cols), .9), V, .55, (.6*e, .8*e), (.26*e, .34*e), rnd)
def libros(k, x0, x1, y, z, rnd, hmax=.26):
    x = x0; cs = ("#9E2A2F", "#E0C9A0", "#2F4A6B", "#D98B3A", "#3E6B57", "#EDE7DA", "#57324F")
    while x < x1-.05: w = rnd.uniform(.025, .055); h = hmax*rnd.uniform(.7, 1); k.caja((x+w/2, y, z+h/2), (w-.004, .17, h), m_(rnd.choice(cs), .8)); x += w
def silla(k, x, y, c="#23252E", rz=0, h=.42):
    B = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(R(rz), 4, 'Z'); m, p = m_(c, .8), m_("#15161B", .5, 0, 1, .4)
    k.caja(B @ Vector((0, 0, h-.04)), (.5, .5, .08), m, (0, 0, R(rz))); k.caja(B @ Vector((0, .25, h+.42)), (.46, .07, .72), m, (R(-6), 0, R(rz))); k.cil(B @ Vector((0, 0, h/2)), .03, h, p, 8)
    for i in range(5): a = 2*math.pi*i/5; k.tubo(B @ Vector((0, 0, .07)), B @ Vector((.28*math.cos(a), .28*math.sin(a), .04)), .02, p)
def cuadro(k, x, y, z, w, h, fondo, marco="#15161B"): k.caja((x, y, z), (w+.05, .04, h+.05), m_(marco, .6)); k.caja((x, y-.025, z), (w, .01, h), m_(fondo, .8))
def arbol(k, x, y, e=1, c=("#4C9A55", "#5DB063"), rnd=random):
    k.cil((x, y, .6*e), .1*e, 1.2*e, m_("#7A5236", .9), 7, r2=.07*e)
    for i in range(5): k.ico((x+rnd.uniform(-.4, .4)*e, y+rnd.uniform(-.3, .3)*e, (1.5+i*.22)*e), rnd.uniform(.42, .62)*e, m_(c[i % len(c)], .9))

def estudio(k):
    """Estudio nocturno del presentador: escritorio, micrófono, luz cálida y ciudad de fondo."""
    rnd = random.Random(4); cielo([(0, "#3B3A66"), (.15, "#1C2145"), (.7, "#0C1026")], .7)
    k.caja((0, -1.2, -.025), (9, 7.4, .05), m_("#3A2A22", .5)); 
    for i in range(16): k.caja((-4.4+i*.58, -1.2, .002), (.57, 7.4, .004), m_("#4A3428" if i % 2 else "#432F25", .55))
    pared_hueco(k, -4.5, 4.5, 2.4, 3.2, 1.95, 1.75, 2.7, 1.9, "#262A3A"); [k.caja((s*4.56, -1.2, 1.6), (.12, 7.4, 3.2), m_("#222533", .9)) for s in (-1, 1)]; k.caja((0, -1.2, 3.25), (9.2, 7.4, .1), m_("#1C1E29", .9))
    ventana(k, 1.95, 2.42, 1.75, 2.7, 1.9, "#14161E", 3, 1); ciudad_noche(k, 11, rnd)
    # panel de listones con luz cálida detrás
    k.caja((-1.75, 2.36, 1.6), (3.0, .04, 2.9), m_("#1A1512", .9))
    for i in range(24): k.caja((-3.17+i*.1235, 2.31, 1.6), (.075, .07, 2.9), m_("#8C5B38" if i % 3 else "#7C4F30", .7))
    for x in (-3.32, -.18): k.caja((x, 2.33, 1.6), (.035, .035, 2.9), m_("#FF9A4A", .5, 9))
    k.texto("LUO", .62, (-1.75, 2.2, 2.35), m_("#FF3B3B", .5, 5)); k.texto("FINANZAS", .17, (-1.75, 2.2, 1.93), m_("#FFE2C8", .5, 3))
    # repisa baja
    k.caja((-1.75, 2.1, .42), (2.9, .42, .84), m_("#2B2019", .7)); k.caja((-1.75, 2.08, .86), (3.0, .48, .05), m_("#6E4529", .6))
    libros(k, -3.1, -2.45, 2.1, .885, rnd); libros(k, -1.2, -.75, 2.1, .885, rnd, .22); k.maceta((-2.1, 2.08, .885), .55, "#3E7D55", "#D9D2C5", rnd)
    k.cil((-1.6, 2.05, .93), .07, .08, m_("#D9A441", .3, 0, 1, .8), 12); k.ico((-1.6, 2.05, 1.05), .09, m_("#D9A441", .3, 0, 1, .8)); k.cil((-.42, 2.05, 1.0), .05, .24, m_("#EFE6D6", .5), 10); k.ico((-.42, 2.05, 1.2), .13, m_("#FFC98A", .5, 5), (1, 1, .9))
    k.maceta((3.95, 1.7, 0), 1.5, "#2F6B4A", "#E7E1D6", rnd); k.cil((.32, 2.0, .9), .012, 1.8, m_("#15161B", .4), 6); k.cil((.32, 2.0, 1.86), .17, .26, m_("#FFD9A6", .5, 4), 14, r2=.11)
    # escritorio
    wd = m_("#7B4E30", .45); k.caja((0, -.62, .72), (2.5, .85, .055), wd); [k.caja((s*1.15, -.62, .35), (.07, .75, .7), m_("#15161B", .5)) for s in (-1, 1)]; k.caja((0, -.28, .45), (2.2, .03, .42), m_("#1B1C23", .7))
    k.caja((-.02, -.72, .749), (.9, .4, .006), m_("#23252E", .9))
    pg = m_("#C9CDD6", .35, 0, 1, .5); k.caja((.72, -.55, .757), (.42, .28, .018), pg, (0, 0, R(-20))); k.caja((.765, -.41, .9), (.42, .014, .27), pg, (R(-14), 0, R(-20)))
    k.caja((-.72, -.72, .765), (.24, .32, .03), m_("#9E2A2F", .8), (0, 0, R(14))); k.caja((-.72, -.72, .782), (.22, .3, .006), m_("#F1ECDF", .8), (0, 0, R(14))); k.tubo((-.62, -.85, .79), (-.58, -.66, .79), .007, m_("#15161B", .4))
    # micrófono de brazo
    bk = m_("#15161B", .4, 0, 1, .5); k.cil((-1.08, -.45, .78), .05, .07, bk, 10); k.tubo((-1.08, -.45, .8), (-1.0, -.5, 1.36), .014, bk); k.tubo((-1.0, -.5, 1.36), (-.46, -.62, 1.16), .014, bk); k.tubo((-.46, -.62, 1.17), (-.34, -.6, 1.07), .042, m_("#23252E", .5), v=12); k.tubo((-.34, -.6, 1.07), (-.31, -.595, 1.045), .046, m_("#8A8F9C", .4, 0, 1, .6), v=12)
    # sillón
    c = m_("#2D2F3A", .8); k.caja((0, .22, .36), (.56, .56, .12), c); k.caja((0, .5, .92), (.56, .1, 1.02), c, (R(-7), 0, 0)); k.cil((0, .22, .16), .035, .3, bk, 8); [k.caja((s*.33, .22, .56), (.06, .36, .05), bk) for s in (-1, 1)]
    k.caja((0, .1, .004), (3.4, 2.4, .012), m_("#571F27", .95))
    area((-1.9, -2.6, 2.3), (0, -.1, 1.15), 1.3, 85, "#FFE3C4"); area((2.6, 1.0, 2.3), (0, 0, 1.2), .9, 60, "#6FA8FF"); area((1.2, -3.0, 1.6), (0, 0, 1.0), 1.6, 14, "#B9CCFF"); punto((.32, 1.85, 1.6), 12, "#FFC98A", .12); area((-1.75, 1.6, 2.9), (-1.75, 2.3, 1.2), .8, 16, "#FFB070")
    return dict(sondas=[(0, -.1, 1.2), (0, -.1, .8), (-.4, -.75, .95), (.45, -.8, .95), (0, -.3, .5)])

def datos(k):
    """Escenario oscuro para gráficos en 3D: piso que refleja y horizonte de luz."""
    cielo([(0, "#1A2036"), (.4, "#0C0F1C"), (1, "#06070D")], .5); k.caja((0, 2, -.025), (44, 34, .05), m_("#2B2C34", .3))
    n = 40; c = m_("#33353F", .9)
    for i in range(n):
        a, b = math.pi*i/n, math.pi*(i+1)/n; p = lambda u, r, z: Vector((r*math.cos(u), r*math.sin(u)*.75+1, z)); k.cara([p(b, 13, 0), p(a, 13, 0), p(a, 13.5, 9), p(b, 13.5, 9)], c); k.cara([p(b, 12.9, .02), p(a, 12.9, .02), p(a, 12.9, .1), p(b, 12.9, .1)], m_("#FF5A4A", .5, 3))
    [k.tubo((2.93*math.cos(2*math.pi*i/72), .3+2.93*math.sin(2*math.pi*i/72), .012), (2.93*math.cos(2*math.pi*(i+1)/72), .3+2.93*math.sin(2*math.pi*(i+1)/72), .012), .014, m_("#FF6A55", .5, 2.2)) for i in range(72)]
    area((-2.6, -4.4, 5.2), (0, .3, .5), 3.0, 700, "#FFF0E0"); area((4.6, 2.6, 4.0), (0, .3, 1), 1.6, 330, "#C6D4FF"); area((0, 6.5, 8), (0, 11, 1.5), 8, 1500, "#A9B2DC"); area((-7, 4, 6), (-9.5, 8, 1.5), 4, 500, "#C08AA8")
    return dict(sondas=[(0, 0, .5), (0, 0, 1.5), (-1.6, 0, .8), (1.6, 0, .8), (0, -1.5, .8), (0, 1.6, .8)])

def calle(k):
    """Avenida al atardecer: edificios, árboles, parada y pista larga para mover carros."""
    rnd = random.Random(11); cielo([(0, "#FFC48A"), (.12, "#FF9F86"), (.35, "#A98BC4"), (1, "#4F6FB0")], 1.0); sol((66, 0, 122), "#FFC592", 4.2, 2)
    as_, ac = m_("#4A4C58", .95), m_("#B9B1A6", .9); k.caja((0, 3.1, -.06), (130, 5.4, .06), as_); k.caja((0, -2.3, -.02), (130, 5.4, .1), ac); k.caja((0, 7.9, -.02), (130, 4.2, .1), ac)
    for x in range(-62, 63, 2): k.caja((x, 3.1, -.027), (1.0, .1, .01), m_("#F2E6C8", .8))
    for y in (.42, 5.78): k.caja((0, y, .0), (130, .1, .1), m_("#DDD5C8", .9))
    for i in range(-44, 45): k.caja((i*1.45, -2.3, .031), (.02, 5.4, .004), m_("#A59D92", .9))
    V = [m_("#FFD48A", .5, 1.6), m_("#5E7FA8", .3), m_("#7B9CC0", .3), m_("#3F5878", .3)]; cs = ("#E8A07A", "#D9C3A5", "#A8B8C9", "#C97F6B", "#8FA79B", "#E3CFA0", "#B48FA0")
    x = -58
    while x < 58:
        w = rnd.uniform(4.2, 6.8); h = rnd.uniform(4.5, 11); k.edificio(x+w/2, 12.4, 0, w-.15, 5, h, m_(rnd.choice(cs), .9), V, .8, (1.0, 1.25), (.52, .7), rnd); t = m_(rnd.choice(("#C24A3E", "#2F7F86", "#E3B04B", "#3F5C8C")), .8); k.caja((x+w/2, 9.75, 2.25), (w-.7, .9, .08), t, (R(14), 0, 0)); k.caja((x+w/2, 9.93, 1.05), (w-1, .08, 1.9), m_("#2C3646", .4)); k.caja((x+w/2, 9.86, 1.1), (w-1.4, .05, 1.5), m_("#FFDFA6", .5, .9)); x += w
    for i in range(14): k.edificio(-52+i*8, 27, 0, 6, 5, rnd.uniform(11, 20), m_(rnd.choice(("#9C86B0", "#B596A8", "#8C8FB8")), .9), V, .5, (1.3, 1.7), (.6, .8), rnd)
    for x in range(-54, 55, 9): arbol(k, x+2, 7.3, 1.35, ("#5C8F4E", "#76A657"), rnd)
    for x in range(-52, 53, 13):
        k.cil((x, 6.3, 2.2), .05, 4.4, m_("#2C2F3A", .5), 8); k.tubo((x, 6.3, 4.35), (x, 5.3, 4.5), .04, m_("#2C2F3A", .5)); k.caja((x, 5.2, 4.47), (.18, .5, .07), m_("#FFE7B8", .5, 4))
    # parada de guagua (acera de acá)
    b = m_("#2F7F86", .6); [k.cil((X, .1, 1.2), .035, 2.4, b, 8) for X in (2.4, 5.0)]; k.caja((3.7, -.15, 2.42), (3.0, 1.1, .08), b); k.caja((3.7, .12, .48), (1.9, .34, .06), m_("#B9794A", .7)); [k.caja((X, .12, .23), (.06, .3, .45), m_("#2C2F3A", .6)) for X in (3.0, 4.4)]; k.caja((5.0, -.2, 1.9), (.06, .5, .5), m_("#F0B73D", .6)); k.texto("P", .3, (4.96, -.2, 1.9), m_("#2C2F3A", .6), (R(90), 0, R(-90)))
    return dict(sondas=[(0, -.6, 1.1), (3.7, -.2, 1.0), (-20, 2, .9), (-8, 2, .9), (4, 2, .9), (16, 2, .9), (28, 2, .9), (0, 4, .9)])

def campus(k):
    """Universidad: escalinata, columnas, jardín."""
    rnd = random.Random(3); cielo([(0, "#FFF0D8"), (.15, "#CBE8F5"), (.7, "#6FB4E6")], 1.0); sol((48, 0, 38), "#FFF0D2", 4.4, 2)
    k.caja((0, 6, -.04), (60, 50, .06), m_("#7DB35A", .95)); k.caja((0, 0, -.015), (4.2, 26, .05), m_("#D9CDB8", .9)); k.caja((0, -.2, -.012), (16, 3, .05), m_("#D9CDB8", .9))
    for i in range(-8, 9): k.caja((0, i*1.4, .012), (4.2, .02, .004), m_("#C4B69E", .9))
    pi, st = m_("#EFE3CC", .85), m_("#DCCBAE", .85); Y = 9
    for i in range(6): k.caja((0, Y-1.5+i*.32, .08+i*.16), (11-i*.25, .5+(6-i)*.0, .16), st)
    k.caja((0, Y+5, .5), (17, 9, 1.0), st); k.caja((0, Y+6.2, 3.3), (15.5, 6.5, 4.6), m_("#E6B08A", .9)); k.caja((0, Y+2.0, 5.35), (12.4, 3.2, .6), pi); k.cara([(-6.4, Y+.4, 5.65), (6.4, Y+.4, 5.65), (0, Y+.4, 7.5)], pi); k.cara([(-6.4, Y+.4, 5.65), (0, Y+.4, 7.5), (0, Y+4, 7.5), (-6.4, Y+4, 5.65)][::-1], m_("#C9684A", .9)); k.cara([(6.4, Y+.4, 5.65), (0, Y+.4, 7.5), (0, Y+4, 7.5), (6.4, Y+4, 5.65)], m_("#C9684A", .9))
    for x in (-5.2, -3.15, -1.1, 1.1, 3.15, 5.2): k.cil((x, Y+.9, 3.0), .33, 4.1, pi, 14, r2=.27); k.caja((x, Y+.9, 1.02), (.85, .85, .14), pi); k.caja((x, Y+.9, 5.0), (.8, .8, .14), pi)
    k.texto("UNIVERSIDAD", .56, (0, Y+.36, 5.35), m_("#7B4A35", .8)); k.caja((0, Y+2.9, 2.2), (1.9, .1, 2.6), m_("#5A3A2A", .7)); [k.caja((x, Y+2.92, 2.6), (1.1, .08, 1.9), m_("#5E8FB8", .3)) for x in (-6.4, -4.2, -2.2, 2.2, 4.2, 6.4)]
    k.caja((0, Y+6.5, 5.9), (15.9, 7.0, .3), m_("#C9684A", .9))
    for x, y, e in ((-4.6, 3.6, 1.5), (4.8, 4.4, 1.7), (-8, 6.4, 1.9), (8.6, 7, 1.8), (-6.4, -1.4, 1.4), (7.2, -.6, 1.4), (-12, 3, 2), (12.5, 3, 2.1)): arbol(k, x, y, e, rnd=rnd)
    for x in (-2.9, 2.9): k.caja((x, 2.2, .42), (1.4, .42, .06), m_("#A9713F", .7)); k.caja((x, 2.42, .7), (1.4, .05, .34), m_("#A9713F", .7)); [k.caja((x+s*.55, 2.2, .2), (.07, .36, .4), m_("#3A3D48", .6)) for s in (-1, 1)]
    for x in (-2.35, 2.35):
        for y in (-2.4, .9, 4.4): k.cil((x, y, 1.2), .035, 2.4, m_("#3A3D48", .6), 8); k.ico((x, y, 2.5), .15, m_("#FFF6DE", .5, .6))
    for i in range(6): k.nube((rnd.uniform(-22, 22), 42, rnd.uniform(9, 20)), 2.1, m_("#FFFFFF", 1, .35), rnd)
    return dict(sondas=[(0, 0, 1.2), (1.2, 0, 1.2), (-1.2, 0, 1.2), (0, 4, 1.2)])

def guru(k):
    """Set falso del vendehumo: de cerca parece una mansión, de lejos es un panel pintado en un almacén."""
    cielo([(0, "#0E1018"), (1, "#0A0B11")], .4); k.caja((0, 0, -.025), (16, 15, .05), m_("#6B6A70", .9))
    for x, a in ((-7.5, 0), (7.5, 0)): k.caja((x, 0, 2.6), (.15, 15, 5.2), m_("#5A4B4A", .95))
    k.caja((0, 7.0, 2.6), (15, .15, 5.2), m_("#5A4B4A", .95)); [k.caja((x, 6.9, 2.6), (.25, .1, 5.2), m_("#40373A", .8)) for x in (-6, -3, 0, 3, 6)]; [k.caja((0, y, 5.0), (15, .14, .3), m_("#2C2A30", .7)) for y in (-3, 0, 3, 6)]
    # panel pintado
    Y = 2.6; k.caja((0, Y+.04, 1.9), (6.6, .06, 3.8), m_("#6FC0EE", .9)); k.caja((0, Y, 1.35), (6.6, .02, 1.9), m_("#A9DBF2", .9)); k.caja((0, Y-.01, .42), (6.6, .02, .84), m_("#6DB356", .9))
    c, v = m_("#FBF6EA", .9), m_("#4F87B5", .8); k.caja((.4, Y-.03, 1.45), (3.9, .02, 1.5), c); k.caja((-.6, Y-.04, 2.45), (1.7, .02, .6), c); k.caja((.4, Y-.05, 2.22), (4.1, .02, .1), m_("#D98A5A", .9)); k.caja((-.6, Y-.05, 2.78), (1.9, .02, .1), m_("#D98A5A", .9))
    for x in (-1.2, -.5, .9, 1.5, 2.05): k.caja((x, Y-.045, 1.72), (.38, .02, .5), v)
    for x in (-.95, -.35): k.caja((x, Y-.055, 2.48), (.34, .02, .34), v)
    k.caja((.2, Y-.045, 1.12), (.5, .02, .84), m_("#8A5A3A", .9)); [k.caja((x, Y-.05, 1.25), (.1, .02, 1.1), c) for x in (-.2, .6)]; k.caja((.2, Y-.052, 1.82), (1.0, .02, .1), c); k.caja((1.6, Y-.05, .62), (1.9, .02, .22), m_("#58C5DE", .7))
    for x, h in ((-2.5, 2.1), (2.9, 1.8)):
        k.caja((x, Y-.06, .5+h/2), (.12, .02, h), m_("#9C6B42", .9))
        for a in range(-80, 261, 34): q = Vector((math.cos(R(a)), 0, math.sin(R(a))*.75)); p = Vector((x, Y-.07, .5+h)); w = Vector((-q.z, 0, q.x))*.09; F = [p, p+q*.35+w, p+q*.78, p+q*.35-w]; k.cara(F if (F[1]-F[0]).cross(F[2]-F[0]).y < 0 else F[::-1], m_("#2FA35A", .9))
    k.cil((-1.9, Y-.02, 3.2), .3, .02, m_("#FFE07A", .8, .6), 24, r90)
    wd = m_("#B98650", .8); [k.caja((x, Y+.12, 1.9), (.09, .07, 3.8), wd) for x in (-3.25, -1.6, 0, 1.6, 3.25)]; [k.caja((0, Y+.12, z), (6.6, .07, .09), wd) for z in (.05, 1.9, 3.75)]; [k.tubo((x, Y+.15, 2.6), (x, Y+1.7, 0), .035, wd) for x in (-3.2, 0, 3.2)]
    k.caja((0, .8, .006), (6.6, 3.7, .012), m_("#5FA84C", .95))
    # aro de luz, focos y cámara
    bk = m_("#1B1C23", .5); k.cil((-.95, -2.7, .75), .018, 1.5, bk, 6); [k.tubo((-.95, -2.7, .35), (-.95+.34*math.cos(a), -2.7+.34*math.sin(a), .01), .014, bk) for a in (0, 2.1, 4.2)]
    for i in range(24): a, b = 2*math.pi*i/24, 2*math.pi*(i+1)/24; p = lambda u: Vector((-.95+.3*math.cos(u), -2.7, 1.78+.3*math.sin(u))); k.tubo(p(a), p(b), .032, m_("#FFF6EA", .5, 7))
    for s in (-1, 1):
        k.cil((s*3.1, -1.9, 1.05), .02, 2.1, bk, 6); [k.tubo((s*3.1, -1.9, .4), (s*3.1+.4*math.cos(a), -1.9+.4*math.sin(a), .01), .014, bk) for a in (0, 2.1, 4.2)]; k.caja((s*3.05, -1.86, 2.25), (.8, .24, .62), bk, (R(18), 0, R(-s*32))); k.caja((s*2.98, -1.73, 2.21), (.72, .02, .54), m_("#FFF3DF", .5, 4.5), (R(18), 0, R(-s*32)))
    [k.caja((x, y, z), (w, w, w*.8), m_("#C49A66", .9), (0, 0, R(a))) for x, y, z, w, a in ((4.9, 3.6, .3, .75, 12), (5.6, 4.0, .28, .7, -20), (5.1, 3.7, .84, .6, 30), (-5.2, 4.2, .32, .8, 8))]
    k.caja((4.6, .2, .75), (.06, 1.0, .7), m_("#F6F1E4", .8), (0, 0, R(-35))); k.cil((4.6, .2, .2), .03, .4, bk, 6)
    area((-2.6, -2.6, 3), (0, 1.2, 1.1), 1.2, 170, "#FFF1DC"); area((2.8, -2.4, 3), (0, 1.2, 1.1), 1.2, 120, "#FFF6EA"); area((0, 5, 4.8), (0, 5, 0), 3, 60, "#8FA6D9"); area((-5, -1, 4.6), (-4, 1, 0), 2, 60, "#8FA6D9"); area((5, -1, 4.6), (4, 1, 0), 2, 60, "#8FA6D9")
    return dict(sondas=[(0, 0, 1.2), (1.9, .9, .7), (-1, -1, 1.2), (3, -.5, .8)])

def taller(k):
    """Taller de refrigeración: banco de trabajo, herramientas y aires acondicionados."""
    rnd = random.Random(8); cielo([(0, "#FFE7C9"), (.2, "#BFE0F2"), (1, "#7DBBE8")], 1); cuarto(k, -4, 4.2, 2.6, 3.2, "#D8B98C", ("#8D8A86",), techo="#CFC5B4", zoc="#6E5B48")
    k.caja((-1.0, 2.55, 1.95), (3.3, .05, 1.35), m_("#C98F52", .9))
    for x in np_lin(-2.5, .5, 13):
        for z in (1.45, 1.65, 1.85, 2.05, 2.25, 2.45): k.caja((x, 2.52, z), (.02, .01, .02), m_("#8E5F33", .9))
    ac, ro, ne, az, am = m_("#AEB4C0", .35, 0, 1, .7), m_("#C73B35", .6), m_("#23252E", .6), m_("#2F6FB0", .6), m_("#EDB33B", .6)
    for i, h in enumerate((.42, .38, .34, .3, .27)): k.tubo((-2.4+i*.17, 2.5, 2.4), (-2.4+i*.17, 2.5, 2.4-h), .018, ac); k.ico((-2.4+i*.17, 2.5, 2.4), .035, ac); k.ico((-2.4+i*.17, 2.5, 2.4-h), .032, ac)
    for i, c in enumerate((ro, am, az, ro)): x = -1.35+i*.16; k.tubo((x, 2.5, 2.42), (x, 2.5, 2.27), .028, c, v=8); k.tubo((x, 2.5, 2.27), (x, 2.5, 2.05), .009, ac)
    k.tubo((-.55, 2.5, 2.4), (-.55, 2.5, 2.0), .02, m_("#B9794A", .7)); k.caja((-.55, 2.5, 2.42), (.26, .06, .08), ne); k.caja((-.15, 2.5, 2.25), (.07, .05, .4), ro); k.tubo((-.15, 2.5, 2.05), (.05, 2.5, 2.12), .02, ro); k.cil((.32, 2.5, 2.2), .17, .05, am, 18, r90); k.cil((.32, 2.47, 2.2), .1, .06, m_("#C98F52", .9), 18, r90)
    k.caja((-1.0, 2.2, .88), (3.4, .75, .08), m_("#9C6A3E", .6)); [k.caja((x, 2.2, .42), (.09, .65, .84), m_("#6E4A2B", .7)) for x in (-2.6, -1, .6)]; k.caja((-1, 2.25, .3), (3.2, .6, .05), m_("#8A5E38", .7)); [k.caja((x, 2.2, .5), (.5, .42, .34), c) for x, c in ((-2.1, ro), (-1.5, az), (.05, m_("#C49A66", .9)))]
    def aire(x, y, z, w=.95, h=.72):
        b = m_("#E9E6DD", .6); k.caja((x, y, z+h/2), (w, .4, h), b); k.cil((x-.14, y-.205, z+h/2), .27, .03, ne, 24, r90); k.cil((x-.14, y-.215, z+h/2), .24, .03, m_("#4B4F5C", .6), 24, r90); k.cil((x-.14, y-.235, z+h/2), .06, .03, b, 12, r90)
        for i in range(6): a = i*math.pi/3; k.tubo((x-.14, y-.236, z+h/2), (x-.14+.25*math.cos(a), y-.236, z+h/2+.25*math.sin(a)), .008, ac)
        for i in range(7): k.caja((x+w*.34, y-.205, z+.12+i*.08), (w*.2, .02, .03), m_("#BDB9AE", .7))
    aire(-1.9, 2.15, .92, .8, .6); aire(2.55, 2.1, 0); aire(2.55, 2.1, .74); aire(3.55, 1.5, 0); aire(1.35, .15, .62, .95, .72)
    k.caja((1.35, .15, .58), (1.3, .7, .07), m_("#9C6A3E", .6)); [k.caja((1.35+s*.55, .15, .28), (.07, .6, .56), m_("#4B4F5C", .6)) for s in (-1, 1)]
    k.caja((2.55, 2.56, 2.35), (1.5, .04, 1.0), m_("#DDF0F8", .5, 1.6)); ventana(k, 2.55, 2.53, 2.35, 1.5, 1.0, "#6E5B48", 2, 1); k.caja((-.1, 2.1, 1.02), (.34, .22, .2), ro); k.caja((-.1, 2.1, 1.14), (.3, .03, .03), ne); k.cil((.4, 2.1, 1.0), .06, .16, m_("#E9E6DD", .5), 12)
    k.cil((-1.0, 1.7, 2.9), .012, .6, ne, 6); k.cil((-1.0, 1.7, 2.6), .28, .16, m_("#2F7F86", .5), 18, r2=.08); k.ico((-1.0, 1.7, 2.54), .07, m_("#FFE7B8", .5, 8)); k.maceta((-3.5, 2.1, 0), 1.2, rnd=rnd); k.caja((-3.3, 2.55, 1.9), (.9, .03, 1.1), m_("#F4EFE2", .8)); k.texto("AIRES", .22, (-3.3, 2.52, 2.2), m_("#2F6FB0", .7)); k.texto("Y REFRIGERACIÓN", .078, (-3.3, 2.52, 2.0), m_("#23252E", .7)); k.cil((-3.3, 2.52, 1.68), .16, .02, m_("#58B7DE", .7), 18, r90)
    area((-1.4, -2.8, 2.8), (0, .4, 1), 1.8, 130, "#FFF0DC"); area((2.4, 1.4, 2.7), (.8, .2, .8), 1.2, 55, "#CFE8FF"); punto((-1.0, 1.7, 2.4), 28, "#FFD9A0", .1); area((1, -1, 3.1), (1, 0, 0), 2.4, 40, "#FFFFFF")
    return dict(sondas=[(0, 0, 1.2), (.6, -.3, 1.1), (1.4, -.4, 1.2), (-1, 1.2, 1.2)])
def np_lin(a, b, n): return [a+(b-a)*i/(n-1) for i in range(n)]

def terreno(k):
    """Solar con la casa a medio construir."""
    rnd = random.Random(21); cielo([(0, "#F6E3C4"), (.12, "#D9DDE0"), (.6, "#8FB0C9")], 1.0); sol((56, 0, -42), "#FFE2B6", 3.6, 3)
    k.malla(26, 20, -26, 26, -12, 28, lambda i, j: 0 if 8 <= i <= 18 and 3 <= j <= 12 else rnd.uniform(-.05, .16)-.03, m_("#A8A35E", .95)); k.caja((0, 3.2, .0), (12, 13, .04), m_("#B98A5E", .95))
    for i in range(38): x, y = rnd.uniform(-5.8, 5.8), rnd.uniform(-2.8, 9); k.ico((x, y, .03), rnd.uniform(.03, .1), m_(rnd.choice(("#9C7450", "#CBA57B", "#8F8A82")), .95))
    ce, bl, fe = m_("#B8B4AC", .9), m_("#A3A09A", .95), m_("#9A5A3C", .7); k.caja((.6, 4.6, .11), (7.0, 5.0, .2), ce)
    for x in (-2.7, -.5, 1.7, 3.9):
        for y in (2.3, 4.6, 6.9):
            h = 2.7 if y > 3 else (2.7, 2.0, 2.7, 1.3)[int((x+2.7)/2.2+.1)]; k.caja((x, y, .2+h/2), (.24, .24, h), ce); [k.tubo((x+a*.07, y+b*.07, h+.15), (x+a*.07+rnd.uniform(-.05, .05), y+b*.07, h+.2+rnd.uniform(.35, .6)), .011, fe, v=5) for a in (-1, 1) for b in (-1, 1)]
    def muro(x0, x1, y, filas, eje=0, hueco=None):
        n = int((x1-x0)/.4)
        for f in range(filas):
            for i in range(n):
                x = x0+(i+.5+(f % 2)*.5)*.4
                if x > x1 or (hueco and hueco[0] < x < hueco[1] and hueco[2] <= f <= hueco[3]) or (f >= filas-2 and rnd.random() < .45): continue
                k.caja((x, y, .3+f*.2) if not eje else (y, x, .3+f*.2), (.385, .15, .185) if not eje else (.15, .385, .185), bl if rnd.random() < .7 else m_("#B0ACA4", .95))
    muro(-2.6, -.5, 2.3, 7, hueco=(-1.9, -1.1, 4, 9)); muro(-.4, 1.6, 2.3, 4); muro(-2.6, 3.8, 6.9, 11, hueco=(.2, 1.4, 5, 9)); muro(2.4, 6.8, -2.7, 9, 1); muro(2.4, 6.8, 3.9, 5, 1)
    for i in range(5):
        for j in range(4-i//2):
            for f in range(3-(i > 2)): k.caja((-4.6+i*.42, 1.0+j*.2, .13+f*.2), (.39, .17, .185), bl)
    k.malla(6, 6, 3.4, 5.6, .2, 2.0, lambda i, j: max(0, .75-((i-3)**2+(j-3)**2)*.085)+.02, m_("#D8BE93", .95)); k.tubo((4.3, 1.1, .5), (4.75, .75, 1.35), .02, m_("#A9713F", .7)); k.caja((4.24, 1.15, .42), (.2, .04, .26), m_("#4B4F5C", .5), (R(30), 0, 0))
    k.caja((-3.4, -.1, .42), (.62, .42, .26), m_("#D9843B", .6)); k.cil((-3.72, -.1, .2), .17, .07, m_("#23252E", .7), 14, r90); [k.tubo((-3.6, -.1+s*.2, .38), (-2.6, -.1+s*.24, .52), .018, m_("#4B4F5C", .5)) for s in (-1, 1)]; [k.tubo((-3.1, -.1+s*.2, .4), (-3.05, -.1+s*.2, .02), .018, m_("#4B4F5C", .5)) for s in (-1, 1)]
    for i in range(5): k.caja((2.6+rnd.uniform(-.1, .1), .2+i*.02, .08+i*.11), (.62, .38, .11), m_("#D8D2C4", .9), (0, 0, R(rnd.uniform(-8, 8))))
    for x in range(-6, 7, 2): k.cil((x, 9.6, .6), .05, 1.2, m_("#8A6239", .9), 6)
    [k.tubo((-6, 9.6, z), (6, 9.6, z), .012, m_("#6B6E78", .6)) for z in (.5, .95)]
    for x, y, e in ((-8, 9, 1.8), (-10.5, 13, 2.1), (9, 11, 1.9), (12, 8, 1.7), (-3.5, 15, 1.8), (5, 16, 2)): arbol(k, x, y, e, ("#6B8F45", "#82A251"), rnd)
    for x, y, r, h, c in ((-20, 46, 17, 9, "#7F9A78"), (4, 52, 22, 12, "#8FA58C"), (28, 48, 18, 8, "#86A07F")): k.cil((x, y, h/2-1), r, h, m_(c, .95), 9, r2=r*.25)
    for i in range(6): k.nube((rnd.uniform(-30, 30), 62, rnd.uniform(15, 27)), 3.0, m_("#F2EFEA", 1, .25), rnd)
    return dict(sondas=[(0, 0, 1.2), (-1.5, 0, 1.2), (1.4, 0, 1.0), (0, 2, 1)])

def casino(k):
    """Un casino que parece una oficina: ruleta, fichas y pantallas de precios."""
    rnd = random.Random(5); cielo([(0, "#0D0A10"), (1, "#07060A")], .3); cuarto(k, -4.6, 4.6, 3.4, 3.6, "#4A1620", ("#5B1A25",), techo="#1E0F14", zoc="#C99A3F")
    for i in range(12):
        for j in range(10): k.caja((-4.2+i*.77, -4+j*.77, .003), (.3, .3, .006), m_("#7A2632" if (i+j) % 2 else "#8E6A2E", .95), (0, 0, R(45)))
    oro = m_("#D9A441", .3, 0, 1, .8); [(k.cil((x, 3.1, 1.8), .16, 3.6, oro, 12), k.cil((x, 3.1, .15), .24, .3, oro, 12), k.cil((x, 3.1, 3.45), .24, .3, oro, 12)) for x in (-4.1, -1.42, 1.42, 4.1)]
    ne = m_("#0E1118", .5)
    for c, x in enumerate((-2.76, 0, 2.76)):
        k.caja((x, 3.3, 2.05), (2.25, .08, 1.45), ne); k.caja((x, 3.25, 2.05), (2.13, .02, 1.33), m_("#0B1626", .5, .6)); y = 0
        for i in range(17):
            d = rnd.uniform(-.17, .17)+(-.012 if c == 1 else .012); a, b = y, max(-.5, min(.5, y+d)); y = b; X = x-.96+i*.12; m = m_("#3FD98A" if b > a else "#FF5252", .5, 2.6); k.caja((X, 3.235, 2.05+(a+b)/2), (.07, .01, abs(b-a)+.02), m); k.caja((X, 3.236, 2.05+(a+b)/2), (.012, .01, abs(b-a)+rnd.uniform(.08, .22)), m)
        [k.caja((x, 3.238, 2.05+z), (2.05, .004, .006), m_("#33507A", .5, .8)) for z in (-.4, -.13, .13, .4)]
    # mesa de ruleta
    ma, pa = m_("#5A2C1B", .4), m_("#1F7A4C", .95); k.caja((.3, -.55, .4), (2.7, .8, .8), ma); k.caja((.3, -.62, .84), (3.1, 1.25, .1), ma); k.caja((.3, -.62, .892), (2.95, 1.1, .012), pa); [k.caja((.3, -.62+s*.6, .9), (3.1, .06, .06), oro) for s in (-1, 1)]
    for i in range(9):
        for j in range(3): k.caja((.35+i*.145, -.8+j*.16, .9), (.13, .145, .005), m_("#B32430" if (i+j) % 2 else "#15161B", .8))
    k.cil((-.62, -.62, .93), .43, .09, ma, 32); k.cil((-.62, -.62, .975), .41, .01, oro, 32)
    for x, y, n, c in ((.55, -1.02, 7, "#E0E4EA"), (.72, -1.0, 4, "#C73B35"), (.9, -1.03, 9, "#2F6FB0"), (1.55, -.7, 6, "#D9A441"), (.5, -.65, 2, "#C73B35")):
        for i in range(n): k.cil((x+rnd.uniform(-.006, .006), y, .905+i*.016), .052, .014, m_(c if i % 2 else "#F4F1EA", .6), 14)
    k.grupo("ruleta"); k.cil((0, 0, 0), .37, .02, ma, 36)
    for i in range(36):
        a, b = 2*math.pi*i/36, 2*math.pi*(i+1)/36; p = lambda u, r, z: (r*math.cos(u), r*math.sin(u), z); k.cara([p(a, .24, .014), p(a, .36, .024), p(b, .36, .024), p(b, .24, .014)], m_("#2E9E5C" if i == 0 else "#B32430" if i % 2 else "#15161B", .6))
    k.cil((0, 0, .02), .23, .03, ma, 30, r2=.1); k.cil((0, 0, .07), .03, .12, oro, 10); [k.tubo((0, 0, .1), (.12*math.cos(a), .12*math.sin(a), .1), .012, oro) for a in (0, math.pi/2, math.pi, 3*math.pi/2)]; k.grupo("fijo")
    for x in (-.6, .95): k.cil((x, -.55, 3.1), .012, 1.0, oro, 6); k.cil((x, -.55, 2.58), .34, .2, m_("#1F5A40", .5), 24, r2=.12); k.cil((x, -.55, 2.485), .3, .012, m_("#FFE3AE", .5, 7), 24)
    area((-2.2, -3.2, 2.7), (0, 0, 1.3), 1.4, 85, "#FFD9B0"); [punto((x, -.55, 2.35), 42, "#FFDCA8", .15) for x in (-.6, .95)]; area((2.8, 1.8, 2.8), (0, .2, 1.3), .8, 45, "#FF5A66"); area((0, 2.4, 3.4), (0, 3.2, 1), 1.5, 25, "#FFB070")
    return dict(sondas=[(0, .15, 1.2), (.4, -.6, 1.1), (-.62, -.62, 1.1), (1.2, .15, 1.2)], moviles=["ruleta"])

def sala(k, lujo=False):
    """Sala de casa de noche. Con lujo=True es la de Bruno: más cosas, menos paz."""
    rnd = random.Random(9); cielo([(0, "#5A4A7E"), (.15, "#2B2E5E"), (.7, "#121737")], .8); P = "#7D8FA6" if lujo else "#C98F62"; W = 5.0
    k.caja((0, -1, -.025), (9, 7, .05), m_("#6B4630", .6)); [k.caja((-4.2+i*.6, -1, .002), (.585, 7, .004), m_("#8A5D3F" if i % 2 else "#80553A", .6)) for i in range(15)]
    pared_hueco(k, -4.4, 4.4, 2.5, 3.0, -1.7, 1.7, 1.9, 1.5, P); [k.caja((s*4.46, -1, 1.5), (.12, 7, 3), m_(P, .9)) for s in (-1, 1)]; k.caja((0, -1, 3.05), (9, 7, .1), m_("#E8DFD0", .9)); k.caja((0, 2.48, .06), (8.8, .04, .12), m_("#F4EDE0", .7)); ventana(k, -1.7, 2.5, 1.7, 1.9, 1.5, "#F1E8DA", 2, 1); ciudad_noche(k, 12, rnd)
    for s in (-1, 1): [k.caja((-1.7+s*(1.0+i*.09), 2.42-(i % 2)*.03, 1.62), (.085, .05, 2.05), m_("#8C2F39" if lujo else "#E6D9BE", .9)) for i in range(4)]
    so = m_("#23252E" if lujo else "#4F7A74", .9); k.caja((2.2, 1.9, .28), (2.3, .85, .36), so); k.caja((2.2, 2.25, .68), (2.3, .22, .62), so); [k.caja((2.2+s*1.12, 1.88, .37), (.24, .93, .66), so) for s in (-1, 1)]; [k.caja((2.2+s*.45, 1.98, .62), (.42, .16, .4), m_(c, .9), (R(-14), 0, R(s*6))) for s, c in ((-1, "#E0A84B"), (1, "#C9574A"))]
    k.cil((3.75, 2.0, .85), .018, 1.7, m_("#2C2A30", .5), 6); k.cil((3.75, 2.0, 1.75), .22, .32, m_("#FFD79E", .5, 3.2), 16, r2=.14)
    if lujo:
        k.caja((2.15, 2.44, 1.9), (2.3, .06, 1.25), m_("#0B0C11", .4)); k.caja((2.15, 2.4, 1.9), (2.2, .01, 1.15), m_("#2B6FB8", .5, 1.6)); k.caja((2.6, 2.39, 1.75), (.7, .01, .5), m_("#FFB347", .5, 2)); k.caja((1.7, 2.39, 2.05), (.6, .01, .35), m_("#E9F3FF", .5, 1.6))
        for x, y, z, w, d, h, c, a in ((-3.4, 1.7, 0, .9, .7, .6, "#C49A66", 8), (-3.3, 1.75, .6, .7, .6, .45, "#D6AE79", -12), (-3.45, 1.7, 1.05, .5, .45, .35, "#B9894F", 20), (-2.5, 1.95, 0, .6, .5, .4, "#D6AE79", -6), (3.6, .3, 0, .7, .7, .5, "#C49A66", 15), (3.55, .3, .5, .5, .5, .35, "#D6AE79", -10)): k.caja((x, y, z+h/2), (w, d, h), m_(c, .9), (0, 0, R(a))); k.caja((x, y, z+h/2), (.09, d+.01, h+.01), m_("#E9D9B8", .8), (0, 0, R(a)))
    else:
        cuadro(k, 1.6, 2.47, 1.95, .7, .9, "#E9C98F"); cuadro(k, 2.7, 2.47, 1.95, .9, .65, "#7FA8A0"); k.ico((2.7, 2.43, 1.95), .16, m_("#E0784B", .8), (1, .1, 1)); k.caja((-3.55, 2.2, .95), (1.1, .4, 1.9), m_("#8F5F3C", .7)); [k.caja((-3.55, 2.0, .35+i*.5), (.96, .06, .42), m_("#5C3B25", .8)) for i in range(4)]; [libros(k, -3.98, -3.98+w, 1.98, .16+i*.5, rnd, .3) for i, w in enumerate((.8, .5, .75, .6))]; k.maceta((.55, 2.05, 0), 1.3, rnd=rnd)
    tb = m_("#C9CDD6" if lujo else "#A9713F", .4); k.caja((0, -.62, .72), (1.9, .85, .06), tb); [k.caja((sx*.85, -.62+sy*.34, .35), (.07, .07, .7), tb) for sx in (-1, 1) for sy in (-1, 1)]; silla(k, 0, .22, "#5B3A26" if not lujo else "#23252E"); k.caja((0, .1, .006), (3.6, 2.6, .012), m_("#B9524A" if not lujo else "#3A3F55", .95))
    k.cil((0, -.55, 2.75), .012, .6, m_("#2C2A30", .5), 6); k.cil((0, -.55, 2.4), .3, .2, m_("#E8DCC4" if not lujo else "#23252E", .6), 20, r2=.12); k.cil((0, -.55, 2.305), .26, .012, m_("#FFE2B0", .5, 7), 20)
    area((-1.9, -2.9, 2.4), (0, 0, 1.1), 1.6, 46, "#FFDFBE" if not lujo else "#C9D6FF"); punto((0, -.55, 2.2), 34 if not lujo else 26, "#FFD9A0" if not lujo else "#E9EEFF", .15); punto((3.75, 1.8, 1.7), 14, "#FFC98A", .12); area((-1.7, 2.2, 1.7), (0, 0, 1), 1.2, 20, "#7F8FE0")
    return dict(sondas=[(0, -.1, 1.2), (0, -.1, .8), (.4, -.7, .95), (-.4, -.7, .95), (-1, 0, 1.2), (1.1, 0, 1.2)])
def sala_bruno(k): return sala(k, True)

LARGOS = dict(estudio=estudio, datos=datos, calle=calle, campus=campus, guru=guru, taller=taller, terreno=terreno, casino=casino, sala=sala, sala_bruno=sala_bruno)
