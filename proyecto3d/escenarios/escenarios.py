"""Los lugares de Luo Finanzas. Uso:  python escenarios.py colmado   ->  guarda colmado.blend
Desde otro guion:  from escenarios import cargar; luo, kit, mesa = cargar("playa")"""
import sys, os, random, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

def taza(k):
    k.grupo("taza"); k.cil((0, 0, 0), .05, .11, mat("#FFFFFF", .4)); k.cil((0, 0, 0), .052, .035, mat("#F07C2A", .5)); k.caja((.068, 0, 0), (.03, .012, .06), mat("#FFFFFF", .4)); k.grupo("fijo")

# ------------------------------------------------------------------ 1. COLMADO
def colmado(k, luo):
    rnd = random.Random(4)
    cielo([(0, "#BFE6FA"), (.12, "#8CD0F5"), (.6, "#3F9BE6")], .9); sol((48, 0, -38), "#FFE2B0", 4.2)
    area((-1.8, -3.2, 2.6), (0, 0, 1.2), 2.5, 90, "#FFF1DD")
    # calle y acera
    k.caja((0, 1, -.05), (14, 4, .1), mat("#CFC4B2", .9)); k.caja((0, -5, -.17), (14, 8, .1), mat("#5B5E68", .95))
    for i in range(12): k.caja((-5.5+i, -1.03, -.06), (1, .08, .13), mat("#F2B632" if i % 2 else "#F4F0E6", .8))
    for i in range(9): k.caja((-4+i, .98, .002), (.02, 3.9, .004), mat("#AFA493", .9))
    # colmado: pared con hueco
    P, y = mat("#19A79B", .85), 2.5; z2 = mat("#E9702E", .8)
    k.caja((-2.05, y, 1.65), (.9, .2, 3.3), P); k.caja((1.45, y, 1.65), (.7, .2, 3.3), P); k.caja((-.25, y, 2.85), (2.7, .2, .9), P); k.caja((-.25, y, .45), (2.7, .2, .9), P)
    k.caja((-.35, y-.11, .16), (4.3, .04, .32), z2)
    k.caja((-.25, y-.16, .95), (2.8, .5, .08), mat("#A86B3C", .7))
    k.caja((-.25, y+1.4, 1.6), (3.2, .1, 3.2), mat("#F3D58B", .9)); k.caja((-.25, y+.7, 2.6), (3.2, 1.5, .05), mat("#D9BB77", .9))
    punto((-.25, y+.6, 2.3), 45, "#FFD79A")
    cols = ["#E53935", "#F5C431", "#3E8EE8", "#3DBE5C", "#F07C2A", "#FFFFFF", "#8E6CEF", "#F06C9B"]
    for j in range(4):
        z = 1.02+j*.38; k.caja((-.25, y+1.2, z), (2.9, .3, .03), mat("#8A5A3B", .7))
        x = -1.6
        while x < 1.1:
            c = mat(rnd.choice(cols), .6)
            if rnd.random() < .5: k.cil((x, y+1.12, z+.13), .05, .2, c, 8); k.cil((x, y+1.12, z+.26), .02, .07, c, 6)
            else: k.caja((x, y+1.12, z+.12), (.11, .1, rnd.uniform(.16, .24)), c)
            x += rnd.uniform(.13, .17)
    # toldo a rayas y letrero
    for i in range(12): k.caja((-1.72+i*.27, 1.98, 2.42), (.27, 1.05, .03), mat("#E53935" if i % 2 else "#FFF7EA", .8), (R(17), 0, 0)); k.caja((-1.72+i*.27, 1.48, 2.18), (.27, .03, .16), mat("#E53935" if i % 2 else "#FFF7EA", .8))
    k.caja((-.25, y-.14, 3.02), (3.0, .06, .5), mat("#F7C531", .6)); k.caja((-.25, y-.12, 3.02), (3.1, .04, .6), mat("#C62828", .6))
    k.texto("COLMADO LA ESQUINA", .205, (-.25, y-.19, 3.02), mat("#B3201F", .6))
    k.caja((-.35, y, 3.36), (4.5, .5, .12), mat("#F4F0E6", .8))
    # casas vecinas
    def casa(x, w, h, c, puerta, borde):
        k.caja((x, y+.1, h/2), (w, .2, h), mat(c, .85)); k.caja((x, y-.02, .15), (w, .06, .3), mat(borde, .8)); k.caja((x-w*.24, y-.03, 1.02), (.78, .06, 2.04), mat(borde, .8)); k.caja((x-w*.24, y-.05, 1.0), (.64, .06, 1.92), mat(puerta, .7))
        k.ico((x-w*.24+.24, y-.1, 1.0), .035, mat("#F4B92E", .3, metal=.6)); xv = x+w*.24
        k.caja((xv, y-.03, 1.55), (.95, .06, 1.0), mat(borde, .8)); k.caja((xv, y-.045, 1.55), (.8, .06, .85), mat("#35506B", .3))
        for i in range(6): k.tubo((xv-.35+i*.14, y-.11, 1.12), (xv-.35+i*.14, y-.11, 1.98), .012, mat("#FFFFFF", .5))
        for zz in (1.2, 1.9): k.tubo((xv-.42, y-.11, zz), (xv+.42, y-.11, zz), .012, mat("#FFFFFF", .5))
        k.caja((xv, y-.16, 1.02), (.9, .16, .1), mat(borde, .8))
        for i in range(5): k.ico((xv-.34+i*.17, y-.17, 1.14), .08, mat(["#E53977", "#F5C431", "#3E9E54"][i % 3], .8))
        n = int(w/.2)
        for i in range(n): k.caja((x-w/2+(i+.5)*w/n, y-.1, h+.1+(.02 if i % 2 else 0)), (w/n*.98, 1.0, .03), mat("#B9C2CC" if i % 2 else "#A2ACB8", .4, metal=.4), (R(12), 0, 0))
    casa(3.25, 2.9, 2.7, "#F2799A", "#2C6FBB", "#FFF7EA"); casa(-4.05, 3.0, 2.6, "#F6C84C", "#3E9E54", "#FFF7EA")
    # palmas, nubes, poste con cables
    k.palma((-2.6, 5.4, 0), 5.1, (.7, 0), rnd=rnd); k.palma((3.6, 6.2, 0), 5.8, (-.6, 0), rnd=rnd); k.palma((1.0, 7.5, 0), 6.2, (.5, 0), rnd=rnd)
    for c, r in (((-6, 24, 9.5), 1.5), ((4.5, 26, 12), 1.8), ((-1, 30, 15), 1.4), ((9, 24, 8), 1.3)): k.nube(c, r, mat("#FFFFFF", 1, .35), rnd)
    pm = mat("#7D6652", .95); k.cil((2.75, 1.75, 2.6), .08, 5.2, pm, 8, r2=.06); k.caja((2.75, 1.75, 4.7), (1.1, .08, .1), pm); k.cil((2.75, 1.6, 4.2), .14, .4, mat("#8E98A5", .5), 10)
    for dx in (-.45, 0, .45):
        for s2 in (-1, 1):
            p = Vector((2.75+dx, 1.75, 4.77))
            for i in range(8):
                t = (i+1)/8; q = Vector((2.75+dx+s2*t*7, 1.75+dx*t, 4.77-.75*math.sin(math.pi*t)+.1*t)); k.tubo(p, q, .012, mat("#22242B", .8), v=4); p = q
    # cajas de frutas junto al mostrador
    def cajon(x, yy, fruta):
        k.caja((x, yy, .28), (.62, .42, .5), mat("#B98350", .85)); k.caja((x, yy-.215, .28), (.62, .015, .05), mat("#8A5A3B", .85)); k.caja((x, yy-.215, .42), (.62, .015, .05), mat("#8A5A3B", .85))
        for i in range(5):
            for j in range(3):
                q = (x-.23+i*.115, yy-.13+j*.13, .57+rnd.uniform(0, .04))
                if fruta == "platano": k.caja(q, (.07, .2, .06), mat("#7DBB3C" if (i+j) % 3 else "#C9C63A", .7), (rnd.uniform(-.2, .2), 0, rnd.uniform(-.3, .3)))
                else: k.ico(q, .068, mat(fruta, .6))
    cajon(-1.55, 1.75, "#F07C2A"); cajon(-.88, 1.75, "platano"); cajon(.95, 1.8, "#E53935")
    # mesa de dominó con sillas plásticas
    MX, MY = 1.75, .15; k.caja((MX, MY, .73), (.86, .86, .04), mat("#2F8F6B", .8)); 
    for a in (-1, 1): k.caja((MX, MY+a*.43, .74), (.92, .05, .06), mat("#8A5A3B", .7)); k.caja((MX+a*.43, MY, .74), (.05, .92, .06), mat("#8A5A3B", .7))
    for a in (-1, 1):
        for b in (-1, 1): k.caja((MX+a*.36, MY+b*.36, .36), (.05, .05, .72), mat("#8A5A3B", .7))
    def silla(x, yy, rz, c="#FFFFFF"):
        m = mat(c, .5); B = Matrix.Translation((x, yy, 0)) @ Matrix.Rotation(R(rz), 4, 'Z')
        def c_(l, t): k.caja(B @ Vector(l), t, m, (0, 0, R(rz)))
        c_((0, 0, .44), (.46, .44, .04)); c_((0, .21, .92), (.46, .03, .08))
        for i in range(4): c_((-.15+i*.1, .215, .68), (.05, .025, .46))
        for sx in (-1, 1): c_((sx*.21, .2, .46), (.04, .04, .92)); c_((sx*.21, -.19, .33), (.04, .04, .66)); c_((sx*.21, 0, .66), (.05, .42, .03))
    silla(MX+.05, MY+.95, 8); silla(MX+.95, MY+.1, -80, "#E8483F"); silla(MX-.72, MY+.75, 50, "#3E8EE8")
    k.grupo("domino"); fx = MX-.3
    for i in range(6): k.caja((MX-.36+i*.075, MY+.3, .765), (.07, .042, .02), mat("#FFFDF5", .4)); k.caja((MX-.36+i*.075, MY+.3, .776), (.006, .04, .002), mat("#1C1C22", .6))
    for i in range(4): k.caja((MX+.12+i*.045, MY+.3, .785), (.042, .02, .08), mat("#FFFDF5", .4))
    k.grupo("fijo")
    taza(k); luo.mano("R", (-.27, -.27, 1.10)); luo.relajar("L"); luo.cabeza(-8, 0); luo.poner((0, 0, 0), 5); luo.agarra = ("R", "taza")
    return (MX, MY, .752)

# ------------------------------------------------------------------ 2. AZOTEA
def azotea(k, luo):
    rnd = random.Random(9)
    cielo([(0, "#C064B8"), (.14, "#8450B4"), (.36, "#43409C"), (1, "#1C2A74")], .95); sol((52, 0, 25), "#8FA0FF", 1.5)
    area((-1.6, -2.6, 2.4), (0, 0, 1.3), 1.8, 120, "#FFC98F"); area((2.2, 1.6, 2.6), (0, 0, 1.4), 1.0, 80, "#7F8CFF")
    k.caja((.5, 0, -.05), (7.4, 5.6, .1), mat("#5C5A78", .95))
    for i in range(8): k.caja((-3+i, 0, .003), (.025, 5.6, .006), mat("#47456A", .95))
    for j in range(6): k.caja((.5, -2.5+j, .003), (7.4, .025, .006), mat("#47456A", .95))
    pr, tp = mat("#8D7FA8", .9), mat("#C9BEDD", .8)
    k.caja((.5, 2.6, .45), (7.4, .2, .9), pr); k.caja((.5, 2.6, .93), (7.5, .32, .07), tp); k.caja((-3.1, 0, .45), (.2, 5.4, .9), pr); k.caja((-3.1, 0, .93), (.32, 5.5, .07), tp); k.caja((4.1, 0, .45), (.2, 5.4, .9), pr); k.caja((4.1, 0, .93), (.32, 5.5, .07), tp)
    # ciudad
    W = [mat("#FFD277", .6, 3.2), mat("#FFE9B8", .6, 2.4), mat("#8FD8FF", .6, 2.2), mat("#FF9E6B", .6, 2.6)]
    for fila, (y, h0, h1, c, n) in enumerate([(7, 1.0, 4.2, "#5A55A8", 12), (11, 3, 8.5, "#49469A", 14), (17, 6, 13, "#3B3A8C", 15)]):
        for i in range(n):
            w = rnd.uniform(1.1, 1.9)*(1+fila*.35); x = (i-(n-1)/2)*(1.55+fila*.75)+rnd.uniform(-.2, .2)
            k.edificio(x, y+rnd.uniform(-.6, .6), -8, w, 1.2, 8+rnd.uniform(h0, h1), mat(c, .9), W, .42 if fila else .5, (.42+fila*.12, .6+fila*.15), (.18+fila*.07, .26+fila*.08), rnd)
    for x, y, z, w, h, c in ((-3.1, 6.2, 2.6, .16, 1.5, "#FF4FA0"), (4.6, 6.2, 2.0, 1.1, .3, "#3BE0E8")): k.caja((x, y, z), (w, .1, h), mat(c, .5, 5))
    k.ico((-5.0, 34, 17), 1.9, mat("#FFF3D0", 1, 3.0), sub=3)
    for i in range(110): k.ico((rnd.uniform(-24, 24), 42, rnd.uniform(9, 34)), rnd.uniform(.04, .1), mat("#FFFFFF", 1, 4))
    # guirnaldas
    po = mat("#3A3550", .8); bom = mat("#FFD27A", .4, 9)
    for x, y in ((-2.9, 2.4), (3.9, 2.4), (-2.9, -1.6), (3.9, -1.6)): k.cil((x, y, 1.5), .035, 3.0, po, 8)
    def guirn(a, b, caida, n):
        a, b = Vector(a), Vector(b); p = a
        for i in range(n):
            t = (i+1)/n; q = a.lerp(b, t) - Vector((0, 0, caida*4*t*(1-t))); k.tubo(p, q, .008, po, v=4)
            if i < n-1: k.cil(q-Vector((0, 0, .05)), .016, .05, po, 6); k.ico(q-Vector((0, 0, .11)), .048, bom)
            p = q
    guirn((-2.9, 2.4, 2.95), (3.9, 2.4, 2.95), .55, 16); guirn((-2.9, -1.6, 2.95), (3.9, 2.4, 2.95), .5, 16); guirn((-2.9, 2.4, 2.95), (3.9, -1.6, 2.95), .5, 16)
    for p in ((-1.2, 2.0, 2.2), (1.9, 1.5, 2.2), (.4, .9, 2.3)): punto(p, 34, "#FFC070", .3)
    # tinaco, antena, aire acondicionado, plantas
    for a in (-1, 1): k.caja((-1.95+a*.4, 1.75, .3), (.18, .9, .6), mat("#A39BB8", .9))
    k.caja((-1.95, 1.75, .64), (1.15, 1.0, .08), mat("#A39BB8", .9)); tq = mat("#2D7CC9", .5)
    k.cil((-1.95, 1.75, 1.22), .47, 1.08, tq, 16); [k.cil((-1.95, 1.75, z), .485, .05, mat("#2566A8", .5), 16) for z in (.9, 1.2, 1.5)]; k.cil((-1.95, 1.75, 1.85), .47, .2, tq, 16, r2=.2); k.cil((-1.95, 1.75, 1.98), .17, .08, mat("#1D4F85", .5), 12)
    k.caja((3.3, 1.9, .35), (.95, .5, .7), mat("#D5D3E2", .6)); k.cil((3.2, 1.64, .36), .25, .03, mat("#4A4763", .6), 14, (R(90), 0, 0)); [k.caja((3.2, 1.62, .36), (.46, .02, .05), mat("#B8B4CC", .5), (0, R(a), 0)) for a in (0, 60, 120)]
    k.tubo((2.55, 2.55, .95), (2.55, 2.55, 1.6), .025, mat("#D5D3E2", .5)); k.cil((2.5, 2.42, 1.72), .05, .14, mat("#EDEBF5", .5), 14, (R(65), 0, R(20)), r2=.36); k.tubo((2.5, 2.42, 1.72), (2.4, 2.1, 1.85), .012, mat("#D5D3E2", .5))
    k.maceta((1.05, 2.15, 0), .95, "#2F8F63", "#C9603F", rnd); k.maceta((-.95, 2.25, 0), .7, "#3AA06A", "#E0B04A", rnd)
    # mesa de paletas y cojines
    MX, MY = 1.75, .25; wd, wd2 = mat("#B07B4C", .85), mat("#8D5E38", .85)
    for z in (.1, .3, .5): 
        for i in range(6): k.caja((MX-.45+i*.18, MY, z+.05), (.155, .9, .035), wd)
        for a in (-1, 0, 1): k.caja((MX, MY+a*.38, z), (1.08, .08, .08), wd2)
    for x, y, c in ((MX-.15, MY+1.0, "#E8483F"), (MX+.95, MY+.45, "#F5C431"), (MX+.55, MY+1.15, "#26A69A")): k.ico((x, y, .16), .3, mat(c, .95), (1, 1, .55), 2)
    k.grupo("velas"); [ (k.cil((MX+x, MY+.32, .60), .035, .1, mat("#FFF3DD", .6), 10), k.ico((MX+x, MY+.32, .675), .016, mat("#FFB347", .5, 12), (1, 1, 1.7))) for x in (-.4, .4)]; k.grupo("fijo")
    taza(k); luo.mano("R", (-.16, -.3, 1.22)); luo.relajar("L"); luo.cabeza(14, -4); luo.poner((0, 0, 0), -6); luo.agarra = ("R", "taza")
    return (MX, MY, .57)

# ------------------------------------------------------------------ 3. BANCO
def banco(k, luo):
    rnd = random.Random(2)
    cielo([(0, "#DDE9EE"), (1, "#EAF3F6")], .45); area((-1.8, -3, 3), (0, 0, 1.2), 2.2, 110, "#FFF2E0"); area((1.2, 1.2, 3.7), (1.2, 1.2, 0), 3, 95, "#FFFFFF"); area((-.5, 1.0, 3.6), (-.5, 3.4, 1.6), 1.4, 60, "#FFE3B0")
    for i in range(12):
        for j in range(12): k.caja((-4.2+i*.8, -4+j*.8, -.02), (.8, .8, .04), mat("#EDE8DE" if (i+j) % 2 else "#2F6B5E", .25))
    Y = 3.5; k.caja((.5, Y+.1, 2.1), (9.5, .2, 4.2), mat("#1F5C50", .8)); k.caja((.5, Y-.02, .4), (9.5, .08, .8), mat("#8A5A3B", .6)); k.caja((.5, Y-.05, .83), (9.5, .12, .07), mat("#D9A441", .35, metal=.6)); k.caja((.5, Y-.1, 3.72), (9.5, .4, .16), mat("#F3ECDC", .7))
    k.caja((.5, 0, 4.0), (9.5, 8, .1), mat("#F3ECDC", .9))
    for x in (-2.0, 1.0, 4.0): k.caja((x, 1.2, 3.93), (1.6, .35, .05), mat("#FFFFFF", .5, 5))
    # bóveda detrás de Luo
    cx, cz = -.48, 1.8; ac, os_, or_ = mat("#B9C1CC", .28, metal=.75), mat("#6C7685", .35, metal=.7), mat("#F0B73A", .3, metal=.7); r90 = (R(90), 0, 0)
    k.cil((cx, Y-.08, cz), 1.5, .16, os_, 28, r90); k.cil((cx, Y-.2, cz), 1.32, .2, ac, 28, r90); k.cil((cx, Y-.33, cz), 1.02, .1, os_, 28, r90); k.cil((cx, Y-.38, cz), .9, .1, ac, 28, r90)
    for i in range(14): a = 2*math.pi*i/14; k.cil((cx+math.cos(a)*1.17, Y-.33, cz+math.sin(a)*1.17), .06, .08, or_, 8, r90)
    for i in range(5): a = 2*math.pi*i/5+.3; k.tubo((cx, Y-.52, cz), (cx+math.cos(a)*.56, Y-.52, cz+math.sin(a)*.56), .032, or_); k.ico((cx+math.cos(a)*.6, Y-.52, cz+math.sin(a)*.6), .065, or_)
    for i in range(24): a, b = 2*math.pi*i/24, 2*math.pi*(i+1)/24; k.tubo((cx+math.cos(a)*.4, Y-.52, cz+math.sin(a)*.4), (cx+math.cos(b)*.4, Y-.52, cz+math.sin(b)*.4), .026, or_)
    k.cil((cx, Y-.5, cz), .13, .16, or_, 12, r90); k.caja((cx-1.42, Y-.22, cz+.55), (.22, .24, .5), os_); k.caja((cx-1.42, Y-.22, cz-.55), (.22, .24, .5), os_)
    for x in (-2.75, 4.3): k.cil((x, 2.75, 1.95), .24, 3.7, mat("#F6F0E2", .5), 12); k.caja((x, 2.75, .12), (.66, .66, .24), mat("#F3ECDC", .6)); k.caja((x, 2.75, 3.8), (.66, .66, .2), mat("#D9A441", .35, metal=.6))
    # mostrador
    MX, MY = 2.15, 1.45; k.caja((2.55, MY+.05, .5), (2.8, .72, 1.0), mat("#8A5A3B", .55)); k.caja((2.55, MY+.02, 1.03), (2.95, .86, .06), mat("#F6F0E2", .25))
    for i in range(5): k.caja((1.45+i*.55, MY-.325, .5), (.44, .03, .7), mat("#9E6A46", .55))
    k.caja((2.55, MY-.34, .92), (2.85, .03, .05), mat("#D9A441", .35, metal=.6))
    for x, w in ((2.1, 1.9), (3.53, .9)): k.caja((x, MY+.42, 1.62), (w, .02, 1.05), mat("#CFEFFF", .05, alpha=.07))
    for x in (1.13, 3.06, 4.0): k.caja((x, MY+.42, 1.62), (.05, .05, 1.12), mat("#D9A441", .35, metal=.6))
    k.caja((2.55, MY+.42, 2.2), (2.95, .08, .1), mat("#D9A441", .35, metal=.6))
    k.caja((2.25, Y-.02, 3.12), (1.9, .06, .5), mat("#123B34", .6)); k.texto("BANCO", .34, (2.25, Y-.08, 3.11), mat("#FFD36B", .4, 1.2))
    k.cil((3.35, Y-.05, 2.55), .3, .07, mat("#FFFFFF", .5), 20, r90); k.caja((3.35, Y-.1, 2.64), (.03, .02, .19), mat("#1C1C22", .5)); k.caja((3.42, Y-.1, 2.55), (.15, .02, .025), mat("#1C1C22", .5))
    k.caja((2.0, Y-.03, 2.0), (1.2, .06, .8), mat("#F6F0E2", .5)); 
    for i, h in enumerate((.12, .2, .17, .3, .42, .55)): k.caja((1.56+i*.175, Y-.08, 1.72+h/2), (.12, .03, h), mat("#1FA64A" if i != 2 else "#D32F2F", .6))
    # fila, cajero y plantas
    for x in (-1.55, -.75): k.cil((x, .95, .5), .03, 1.0, or_, 10); k.cil((x, .95, .03), .15, .06, or_, 14); k.ico((x, .95, 1.03), .055, or_)
    p = Vector((-1.55, .95, .9))
    for i in range(8): t = (i+1)/8; q = Vector((-1.55+.8*t, .95, .9-.22*math.sin(math.pi*t))); k.tubo(p, q, .028, mat("#B3201F", .8)); p = q
    k.maceta((-2.1, 2.3, 0), 1.25, "#3E9E54", "#F3ECDC", rnd); k.maceta((3.9, 2.95, 0), 1.2, "#3E9E54", "#F3ECDC", rnd)
    k.grupo("lampara"); k.cil((3.05, MY+.15, 1.08), .08, .03, or_, 12); k.tubo((3.05, MY+.15, 1.08), (3.05, MY+.15, 1.34), .012, or_); k.cil((3.05, MY+.15, 1.38), .13, .1, mat("#2FA37C", .4, .8), 12, r2=.07); k.grupo("fijo")
    luo.mano("R", (-.03, -.29, 1.20), (-.33, -.05, 1.12)); luo.mano("L", (.03, -.24, 1.07), (.33, -.04, 1.10)); luo.cabeza(-6, 2); luo.poner((0, 0, 0), 4)
    return (MX, MY-.02, 1.06)

# ------------------------------------------------------------------ 4. SUPERMERCADO
def supermercado(k, luo):
    rnd = random.Random(6)
    cielo([(0, "#FFF6E6"), (1, "#FFFFFF")], .85); area((-1.5, -3, 2.9), (0, 0, 1.2), 2.4, 85, "#FFF6EA"); area((0, 3.4, 3.2), (0, 3.4, 0), 3.5, 190, "#FFF9EF"); area((1.8, -.6, 3.1), (1.8, .6, .8), 1.6, 45, "#FFFFFF")
    for i in range(14):
        for j in range(20): k.caja((-3.9+i*.6, -3+j*.6, -.02), (.6, .6, .04), mat("#FFF8EA" if (i+j) % 2 else "#FFD98A", .25))
    k.caja((.5, 8.6, 1.9), (9, .2, 3.8), mat("#FFE7B8", .8)); k.caja((.5, 2.8, 3.65), (9, 12, .1), mat("#FFFFFF", .9, .45))
    for y in (.6, 2.4, 4.2, 6.0): 
        for x in (0, 2.9): k.caja((x, y, 3.56), (.28, 1.35, .06), mat("#FFFFFF", .5, 7))
    cols = [mat(c, .55) for c in ("#E53935", "#F5C431", "#3E8EE8", "#3DBE5C", "#F07C2A", "#8E6CEF", "#F06C9B", "#26C6C6", "#FFFFFF")]; g, gb = mat("#F7F9FB", .5), mat("#D4DCE4", .7)
    def producto(x, y, z, dx=.13, dy=.11):
        c = rnd.choice(cols); t = rnd.random(); h = rnd.uniform(.17, .29)
        if t < .45: k.caja((x, y, z+h/2), (dx, dy, h), c); k.caja((x, y, z+h*.55), (dx*1.02, dy*1.02, h*.3), rnd.choice(cols))
        elif t < .8: k.cil((x, y, z+.1), .052, .2, c, 9); k.cil((x, y, z+.1), .054, .09, rnd.choice(cols), 9)
        else: k.cil((x, y, z+.1), .05, .2, c, 9, r2=.045); k.cil((x, y, z+.24), .02, .08, cols[-1], 7)
    niv = (.14, .54, .94, 1.34, 1.74)
    def gondola(sg, y0, y1):   # estante a lo largo del pasillo
        x = sg*1.42; L = y1-y0; k.caja((x+sg*.24, (y0+y1)/2, 1.1), (.06, L, 2.2), gb); k.caja((x, (y0+y1)/2, .06), (.52, L, .12), gb); k.caja((x, (y0+y1)/2, 2.17), (.52, L, .06), g)
        for y in (y0, y1): k.caja((x, y, 1.1), (.54, .04, 2.2), g)
        for z in niv:
            k.caja((x-sg*.02, (y0+y1)/2, z-.015), (.48, L, .03), g); k.caja((x-sg*.265, (y0+y1)/2, z-.02), (.012, L, .06), mat("#E8483F" if sg > 0 else "#2F7FD6", .5)); y = y0+.12
            while y < y1-.08:
                producto(x-sg*.15, y, z, .11, .13)
                if rnd.random() < .3: k.caja((x-sg*.275, y, z-.02), (.01, .09, .05), mat("#FFF36B", .5, .5))
                y += .155
    gondola(-1, .3, 7.6); gondola(1, 1.75, 7.6)
    # cabecera de oferta detrás de la caja
    ex, ey = 1.95, 1.62; k.caja((ex, ey+.06, 1.1), (1.62, .05, 2.2), mat("#E8483F", .6)); k.caja((ex, ey-.12, .07), (1.62, .42, .14), gb)
    for z in (.14, .54, .94, 1.34, 1.74):
        k.caja((ex, ey-.12, z-.015), (1.62, .4, .03), g); k.caja((ex, ey-.325, z-.02), (1.62, .012, .06), mat("#F5C431", .5)); x = ex-.72
        while x < ex+.75: producto(x, ey-.18, z); x += .165
    k.caja((ex, ey-.02, 2.42), (1.62, .06, .42), mat("#F5C431", .5, .4)); k.texto("¡OFERTA!", .3, (ex, ey-.07, 2.41), mat("#C62828", .5, .3))
    # letreros colgantes
    for x, y, t, c in ((-1.02, 2.6, "NECESIDADES", "#2F7FD6"), (.98, 4.3, "DESEOS", "#EC4F93")):
        k.caja((x, y, 2.78), (1.3, .05, .36), mat(c, .5, .5)); k.texto(t, .155 if len(t) > 8 else .22, (x, y-.04, 2.775), mat("#FFFFFF", .5, 1.2)); [k.tubo((x+a*.55, y, 2.95), (x+a*.55, y, 3.6), .008, mat("#8A93A3", .5), v=4) for a in (-1, 1)]
    # nevera al fondo
    for i in range(4): k.caja((-1.35+i*.9, 8.3, 1.15), (.86, .4, 2.3), mat("#36506B", .5)); k.caja((-1.35+i*.9, 8.08, 1.2), (.76, .03, 1.95), mat("#BFEFFF", .2, 1.6))
    # caja registradora con banda = mesa
    MX, MY = 1.8, -.05; k.caja((MX+.1, MY, .4), (1.7, .7, .8), mat("#2F7FD6", .6)); k.caja((MX+.1, MY, .83), (1.8, .78, .06), mat("#F7F9FB", .4)); k.caja((MX+.1, MY, .862), (1.62, .5, .01), mat("#3A3F4B", .7)); k.caja((MX+.1, MY-.36, .6), (1.7, .02, .09), mat("#F5C431", .5))
    k.grupo("registradora"); k.caja((MX+.72, MY+.2, 1.0), (.3, .26, .26), mat("#2A2F3A", .5)); k.caja((MX+.72, MY+.16, 1.24), (.32, .03, .22), mat("#2A2F3A", .5), (R(-12), 0, 0)); k.caja((MX+.72, MY+.142, 1.24), (.28, .01, .18), mat("#7FE3B0", .4, 1.6), (R(-12), 0, 0)); k.grupo("fijo")
    # carrito
    k.grupo("carrito"); a = mat("#AEB8C4", .3, metal=.6); X0, X1, Y0, Y1 = -.27, .27, -.4, .4
    for z, e in ((.45, .85), (.6, .9), (.75, .95), (.95, 1.0)):
        P = [Vector((x*e, y*e, z)) for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1))]
        for i in range(4): k.tubo(P[i], P[(i+1) % 4], .012, a, v=5)
    for i in range(6):
        t = i/5; [k.tubo((x*.85, (Y0+(Y1-Y0)*t)*.85, .45), (x, Y0+(Y1-Y0)*t, .95), .008, a, v=4) for x in (X0, X1)]
    for i in range(4):
        t = i/3; [k.tubo(((X0+(X1-X0)*t)*.85, y*.85, .45), (X0+(X1-X0)*t, y, .95), .008, a, v=4) for y in (Y0, Y1)]
    k.caja((0, 0, .45), (.46, .68, .015), a); k.tubo((X0, Y0-.12, 1.03), (X1, Y0-.12, 1.03), .022, mat("#E8483F", .5)); [k.tubo((x, Y0, .95), (x, Y0-.12, 1.03), .012, a) for x in (X0, X1)]
    for x in (-.2, .2):
        for y in (-.3, .3): k.tubo((x, y, .45), (x, y, .1), .013, a); k.cil((x, y, .06), .06, .035, mat("#22242B", .6), 10, (0, R(90), 0))
    for x, y, z, t, c in ((-.1, -.1, .56, (.16, .1, .22), "#F5C431"), (.1, .12, .58, (.14, .12, .26), "#E53935"), (-.06, .2, .55, (.2, .14, .2), "#3DBE5C"), (.09, -.16, .54, (.14, .14, .16), "#FFFFFF")): k.caja((x, y, z), t, mat(c, .6), (0, 0, x*2))
    k.grupo("fijo"); k.padre("carrito").location = (-.72, .75, 0); k.padre("carrito").rotation_euler.z = R(-16)
    luo.mano("R", (-.40, -.02, .84)); luo.mano("L", (.05, -.19, 1.46), (.30, -.10, 1.13)); luo.cabeza(12, 3); luo.poner((.12, 0, 0), 4)
    return (MX, MY, .868)

# ------------------------------------------------------------------ 5. GUAGUA
def guagua(k, luo):
    rnd = random.Random(8)
    cielo([(0, "#D8F0FF"), (.15, "#8FD0F7"), (.6, "#4AA3E8")], .85); sol((52, 0, 155), "#FFE0AE", 3.4); area((-1.3, -2.5, 2.2), (0, .1, 1.3), 2, 85, "#FFF1DE"); area((1.6, -1.6, 2.2), (1.4, .8, .8), 1.5, 40, "#FFF6EA")
    Y = 1.15; bl, az, am = mat("#F2F0E8", .6), mat("#1E8C9E", .6), mat("#F6B92C", .45)
    k.caja((.4, -3, -.05), (8, 8.6, .1), mat("#6B7486", .9)); 
    for i in range(40): k.caja((-3.4+i*.2, -.35, .003), (.09, 1.4, .006), mat("#5A6274", .9))
    k.caja((.4, Y+.05, .45), (8, .1, .9), bl); k.caja((.4, Y-.01, .12), (8, .05, .24), az); k.caja((.4, Y+.05, 2.33), (8, .1, .76), bl); k.caja((.4, -2.9, 2.72), (8, 8.4, .08), mat("#F4F2EA", .8, .25)); k.caja((.4, -1.6, 2.66), (8, .22, .05), mat("#FFFFFF", .5, 4))
    k.caja((.4, .25, 2.66), (8, .22, .05), mat("#FFFFFF", .5, 4))
    for i in range(7): x = -3.0+i*1.2; k.caja((x, Y+.03, 1.42), (.13, .14, 1.1), bl); k.caja((x+.6, Y+.05, 1.62), (1.08, .04, .025), mat("#3A4150", .5))
    for z in (.93, 1.93): k.caja((.4, Y+.02, z), (8, .13, .05), mat("#3A4150", .5))
    # ruta con paradas
    k.caja((.4, Y-.02, 2.32), (6.6, .03, .5), mat("#FFFFFF", .5, .3)); k.caja((.4, Y-.045, 2.22), (6.4, .015, .04), az)
    for i, t in enumerate(["DEUDAS", "AHORRO", "FONDO", "INVERSIÓN", "LIBERTAD"]):
        x = -1.9+i*1.08; k.cil((x, Y-.05, 2.22), .075, .02, mat("#E8483F" if i == 0 else "#F6B92C" if i < 4 else "#3DBE5C", .5, .5), 14, (R(90), 0, 0)); k.texto(t, .15, (x, Y-.05, 2.42), mat("#24435A", .6))
    # asientos
    for i in range(13):
        x = -2.9+i*.54; c = mat("#F0702E" if i % 2 else "#1E8C9E", .7)
        if i == 9: continue
        w = 1.04 if i == 8 else .5; x += .27 if i == 8 else 0      # asiento doble = mesa
        k.caja((x, Y-.29, .43), (w, .52, .07), c); k.caja((x, Y-.07, .65), (w, .07, .38), c, (R(-6), 0, 0))
    k.caja((.4, Y-.3, .35), (7.2, .46, .1), mat("#4A5264", .6)); [k.caja((-3+i*1.1, Y-.3, .16), (.06, .4, .32), mat("#4A5264", .6)) for i in range(7)]
    # tubos y agarraderas
    k.tubo((-3.6, .18, 2.06), (4.4, .18, 2.06), .02, am, v=8); [k.tubo((x, .18, 0), (x, .18, 2.70), .022, am, v=8) for x in (-.95, .82, 2.55)]
    for i in range(12):
        x = -2.75+i*.55
        if abs(x+.0) < .02: continue
        k.caja((x, .18, 1.97), (.035, .012, .18), mat("#2A2F3A", .7)); A = [Vector((x, .18, 1.89)), Vector((x-.06, .18, 1.78)), Vector((x+.06, .18, 1.78))]; [k.tubo(A[j], A[(j+1) % 3], .011, mat("#FFFFFF", .5)) for j in range(3)]
    # ciudad que pasa por la ventana (grupo animado, se repite cada 16 m)
    k.grupo("ciudad"); col = ["#F2799A", "#F6C84C", "#19A79B", "#F0702E", "#6FA8E8", "#FFF1D6", "#B58CE0"]; vn = [mat("#35506B", .4), mat("#F9F3E3", .6)]
    r2 = random.Random(5); mod = [(i*2.0+r2.uniform(-.2, .2), r2.uniform(1.6, 1.95), r2.uniform(2.0, 4.4), col[i % 7], r2.random()) for i in range(8)]
    for vuelta in (-1, 0, 1):
        r2 = random.Random(5)   # misma ciudad en cada vuelta: el bucle no salta
        for x, w, h, c, q in mod:
            X = x+vuelta*16-8; k.edificio(X, 7.5, -.8, w, 1, h, mat(c, .85), vn, .95, (.6, .8), (.28, .4), r2)
            if q < .45: k.palma((X+1.0, 5.2, -.8), 2.9+q, (.3, 0), rnd=r2)
        k.caja((vuelta*16, 6, -.85), (16, 5, .1), mat("#BDB4A6", .9)); [k.nube((vuelta*16+dx, 20, z), 1.1, mat("#FFFFFF", 1, .35), r2) for dx, z in ((-4, 7), (3.5, 8.5))]
    k.grupo("fijo"); c = k.padre("ciudad"); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    c.location.x = 0; c.keyframe_insert("location", index=0, frame=1); c.location.x = -16; c.keyframe_insert("location", index=0, frame=73); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'BEZIER'
    luo.mano("R", (-.36, -.02, 1.82)); luo.relajar("L"); luo.cabeza(12, 0); luo.poner((.12, .14, 0), 8)
    k.caja((-.24, .18, 1.97), (.035, .012, .18), mat("#2A2F3A", .7))
    return (1.69, Y-.33, .467)

# ------------------------------------------------------------------ 6. PLAYA
def playa(k, luo):
    rnd = random.Random(12)
    cielo([(0, "#FFB35C"), (.06, "#FF8A5E"), (.2, "#F0608A"), (.45, "#8A52B8"), (1, "#3A3C8C")], .85); sol((72, 0, 172), "#FF9A4F", 3.6, 5); area((-1.8, -2.8, 2.2), (0, 0, 1.3), 2.2, 95, "#FFC79A"); area((2.4, -1.4, 2.2), (1.7, .3, .6), 1.6, 40, "#FFB0A0")
    k.malla(34, 26, -9, 10, -5, 5.6, lambda i, j: (rnd.uniform(-.035, .02) if 11 < i < 26 and j < 17 else rnd.uniform(-.09, .09)) - max(0, j-20)*.055, mat("#F2CB8E", .95))
    k.malla(46, 40, -60, 60, 5.0, 90, lambda i, j: -.17+rnd.uniform(-.05, .05)*(1+j*.05), mat("#2C8FB8", .18))
    for y, w, a in ((5.15, .22, .95), (6.1, .14, .8), (7.6, .12, .7)):
        for i in range(40): k.caja((-10+i*.5, y+.12*math.sin(i*.9+y), -.08), (.53, w, .03), mat("#FFF2E2", .7, .15), (0, 0, .2*math.cos(i*.9+y)))
    k.cil((-1.5, 88, 8.5), 7.2, .2, mat("#FFE08A", 1, 5), 40, (R(90), 0, 0))
    for c, r in (((-16, 80, 24), 3), ((13, 80, 30), 3.6), ((14, 80, 15), 2.4), ((-20, 80, 40), 3)): k.nube(c, r, mat("#FFB7A0", 1, .5), rnd)
    for x, r, h in ((-24, 7, 5), (-17, 5, 3.2), (17, 8, 4)): k.ico((x, 70, -.5), r, mat("#6B4A8F", .9), (1.5, .5, h/r))
    # velero
    k.caja((4.6, 34, .25), (2.6, .7, .5), mat("#FFFFFF", .6)); k.tubo((4.6, 34, .4), (4.6, 34, 4.6), .05, mat("#8A5A3B", .7)); k.cara([(4.75, 34, .8), (6.2, 34, .8), (4.75, 34, 4.4)], mat("#FFF3E0", .8, .3)); k.cara([(4.45, 34, .8), (3.4, 34, .8), (4.45, 34, 3.7)], mat("#FF7A5C", .8, .3))
    k.palma((-1.75, 1.9, -.1), 3.6, (.75, 0), rnd=rnd); k.palma((-2.9, 3.4, -.1), 4.6, (.9, 0), rnd=rnd); k.palma((3.7, 3.3, -.1), 4.2, (-.9, 0), rnd=rnd)
    # sombrilla y silla
    ux, uy = 2.75, 1.9; k.tubo((ux, uy, 0), (ux-.1, uy, 2.25), .028, mat("#FFFFFF", .5))
    for i in range(12):
        a, b = 2*math.pi*i/12, 2*math.pi*(i+1)/12; k.cara([(ux-.1, uy, 2.32), (ux-.1+math.cos(a)*1.05, uy+math.sin(a)*1.05, 1.92), (ux-.1+math.cos(b)*1.05, uy+math.sin(b)*1.05, 1.92)], mat("#26B5A5" if i % 2 else "#FFF7EA", .8))
    wd = mat("#C08A5E", .75); sx, sy = 2.45, 1.25
    for i in range(8): k.caja((sx, sy-.35+i*.11, .33), (.62, .085, .03), wd)
    for i in range(7): k.caja((sx, sy+.52+i*.075, .38+i*.085), (.62, .03, .09), mat("#F6B92C" if i % 2 else "#FFF7EA", .85), (R(-42), 0, 0))
    for a in (-1, 1): k.caja((sx+a*.31, sy+.05, .3), (.045, .95, .06), wd); [k.caja((sx+a*.31, sy+b, .14), (.045, .05, .32), wd) for b in (-.36, .42)]; k.tubo((sx+a*.31, sy+.42, .3), (sx+a*.31, sy+1.02, .95), .022, wd)
    # tabla de surf, balón, estrella
    k.ico((-1.05, 2.5, .95), 1.0, mat("#19A7B8", .4), (.26, .045, 1.12), 3); k.caja((-1.05, 2.452, .95), (.05, .02, 1.9), mat("#FFF7EA", .5)); 
    k.ico((1.0, 2.3, .17), .19, mat("#E8483F", .5), sub=2)
    # mesita
    MX, MY = 1.6, .1; [k.caja((MX-.36+i*.145, MY, .56), (.13, .74, .035), wd) for i in range(6)]
    for a in (-1, 1): k.caja((MX, MY+a*.28, .52), (.86, .06, .05), mat("#A06F45", .8)); [k.caja((MX+b*.36, MY+a*.28, .25), (.055, .055, .55), mat("#A06F45", .8)) for b in (-1, 1)]
    def coco(p, esc=1):
        x, y, z = p; k.ico((x, y, z), .085*esc, mat("#5E9E46", .8), (1, 1, 1.05), 2); k.cil((x, y, z+.078*esc), .05*esc, .02*esc, mat("#FFFDF0", .6), 12); k.tubo((x+.015, y, z+.06*esc), (x+.06*esc, y, z+.2*esc), .008*esc, mat("#FF5C8A", .5)); k.cil((x-.045*esc, y, z+.12*esc), .055*esc, .012, mat("#FFB02E", .6, .2), 12, (R(80), 0, R(20)))
    k.grupo("cocos"); coco((MX+.33, MY+.25, .665)); k.grupo("coco_mano"); coco((0, 0, 0)); k.grupo("fijo")
    luo.mano("R", (-.13, -.32, 1.18)); luo.relajar("L"); luo.cabeza(-10, -3); luo.poner((0, 0, 0), 6); luo.agarra = ("R", "coco_mano")
    return (MX, MY, .58)

LUGARES = dict(colmado=colmado, azotea=azotea, banco=banco, supermercado=supermercado, guagua=guagua, playa=playa)
def cargar(nombre):
    inicio(); luo = Luo(); luo.agarra = None; k = Kit(); mesa = LUGARES[nombre](k, luo); k.cerrar()
    if luo.agarra: luo.en_mano(luo.agarra[0], k.padre(luo.agarra[1]))
    for f in list(bpy.data.fonts): bpy.data.fonts.remove(f)
    camaras(mesa); return luo, k, Vector(mesa)
if __name__ == "__main__":
    n = sys.argv[1]; cargar(n); d = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, n + ".blend"), compress=True); print("OK", n)
