"""Tomas del video "¿A dónde se fue tu sueldo?".
python tomas.py TOMA carpeta [porcentaje] [cada_n_cuadros | t1,t2,...]"""
import sys, os, json, math, random
AQUI_V = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI_V, "..", "escenarios"))
from escenarios import *
import utileria as U
FPS, END = 24, 33.4
def F(t): return int(round(t*FPS)) + 1
AQUI_V = os.path.dirname(os.path.abspath(__file__))
PAL = json.load(open(os.path.join(AQUI_V, "words_trim.json")))
TOMAS = dict(A=(0, 1.45, "oficina"), B=(1.45, 3.2, "oficina"), C=(3.2, 4.95, "oficina"), D=(4.95, 7.35, "colmado"), E=(7.35, 11.5, "colmado"),
             F=(11.5, 14.0, "supermercado"), G=(14.0, 16.85, "supermercado"), H=(16.85, 18.9, "azotea"), I=(18.9, 21.88, "azotea"), J=(21.88, 24.52, "banco"),
             K=(24.52, 28.48, "banco"), L=(28.48, 30.65, "guagua"), M=(30.65, END, "playa"))
# ---------- animación ----------
def interp(k): bpy.context.preferences.edit.keyframe_new_interpolation_type = k
def k(o, path, t, v): setattr(o, path, v); o.keyframe_insert(path, frame=F(t))
def pop(o, t, s=1.0): k(o, "scale", t-.05, (.001,)*3); k(o, "scale", t+.12, (s*1.18,)*3); k(o, "scale", t+.22, (s,)*3)
def fuera(o, t, s=1.0): k(o, "scale", t, (s,)*3); k(o, "scale", t+.04, (s*1.1,)*3); k(o, "scale", t+.14, (.001,)*3)
def cae(o, t, p, alto=.35, dur=.22):
    p = Vector(p); k(o, "scale", t-.05, (.001,)*3); k(o, "scale", t, (1,)*3); interp('LINEAR'); k(o, "location", t, p+Vector((0, 0, alto))); interp('BEZIER'); k(o, "location", t+dur, p); k(o, "location", t+dur+.07, p+Vector((0, 0, alto*.09))); k(o, "location", t+dur+.14, p)
def salto(o, t, a, b, alto=.12, dur=.4):
    a, b = Vector(a), Vector(b)
    for i in range(7): u = i/6; k(o, "location", t+dur*u, a.lerp(b, u)+Vector((0, 0, alto*4*u*(1-u))))
def brinca(o, t, p, alto=.03, n=1, dur=.24):
    p = Vector(p)
    for i in range(n): k(o, "location", t+i*dur, p); k(o, "location", t+(i+.5)*dur, p+Vector((0, 0, alto)))
    k(o, "location", t+n*dur, p)
def niega(o, t, g=22, n=3):
    k(o, "rotation_euler", t, (0, 0, 0))
    for i in range(n): k(o, "rotation_euler", t+.11*(i+1), (0, 0, R(g if i % 2 else -g)))
    k(o, "rotation_euler", t+.11*(n+1), (0, 0, 0))
def cam(claves, lens=32):
    c = camara("CAM_toma", claves[0][1], claves[0][2], lens); c.rotation_mode = 'QUATERNION'
    for t, loc, tgt in claves:
        c.location = loc; c.rotation_quaternion = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y'); c.keyframe_insert("location", frame=F(t)); c.keyframe_insert("rotation_quaternion", frame=F(t))
    bpy.context.scene.camera = c; return c
class Actor:
    H = ("upperarm.R", "forearm.R", "upperarm.L", "forearm.L")
    def __init__(s, luo):
        s.l, s.pb = luo, luo.pb; s.base = s.foto()
        h = s.pb["head"].rotation_euler; s.h0 = (math.degrees(h.y), math.degrees(h.x))
    def foto(s): return {n: tuple(s.pb[n].rotation_euler) for n in s.H}
    def aplica(s, p):
        for n, e in p.items(): s.pb[n].rotation_euler = e
        bpy.context.view_layer.update()
    def pose(s, Rm=None, Lm=None):
        """Pose nueva a partir de la base: Rm/Lm = (mano, codo) en coordenadas del personaje."""
        m = s.l.arm.matrix_world.copy(); s.l.arm.matrix_world = Matrix(); s.aplica(s.base)
        for lado, d in (("R", Rm), ("L", Lm)):
            if d: s.l.mano(lado, *d)
        p = s.foto(); s.aplica(s.base); s.l.arm.matrix_world = m; bpy.context.view_layer.update(); return p
    def key(s, t, p):
        for n, e in p.items(): s.pb[n].rotation_euler = e; s.pb[n].keyframe_insert("rotation_euler", frame=F(t))
    def ir(s, t, a, b, dur=.28): s.key(t, a); s.key(t+dur, b)
    def cabeza(s, t0, t1, guia):
        """La cabeza sigue la guía [(t, giro, inclinación)] y acompaña cada palabra."""
        def g(t):
            if t <= guia[0][0]: return guia[0][1:]
            for a, b in zip(guia, guia[1:]):
                if t <= b[0]: u = (t-a[0])/(b[0]-a[0]); u = u*u*(3-2*u); return tuple(x+(y-x)*u for x, y in zip(a[1:], b[1:]))
            return guia[-1][1:]
        ts = {round(t0, 2): 0, round(t1, 2): 0}; sg = 1
        for a, b, w in PAL:
            if t0 < a < t1 and len(w.strip("¿?.,:")) > 3: ts[round(a+.04, 2)] = 1; ts[round(min(b, a+.3), 2)] = 0
        for t, *_ in guia: ts.setdefault(round(t, 2), 0)
        for t in sorted(ts):
            y, p = g(t); sg = -sg if ts[t] else sg
            s.pb["head"].rotation_euler = (R(p+5*ts[t]), R(y+1.5*sg), R(2.2*sg*ts[t])); s.pb["head"].keyframe_insert("rotation_euler", frame=F(t))
    def respira(s, t0, t1):
        t, i = t0, 0
        while t < t1+.6: s.pb["chest"].rotation_euler = (R(1.6 if i % 2 else -.8), R(1.5*math.sin(i*1.3)), R(1.2*math.cos(i*1.7))); s.pb["chest"].keyframe_insert("rotation_euler", frame=F(t)); t += .55; i += 1
# ---------- objetos ----------
def producto(loc, tipo, c, c2="#FFFFFF"):
    def f(q):
        if tipo == "caja": q.caja((0, 0, .055), (.075, .05, .11), mat(c, .55)); q.caja((0, -.001, .06), (.077, .052, .035), mat(c2, .55))
        elif tipo == "lata": q.cil((0, 0, .04), .03, .08, mat(c, .4), 12); q.cil((0, 0, .04), .031, .035, mat(c2, .5), 12)
        elif tipo == "botella": q.cil((0, 0, .05), .026, .1, mat(c, .35), 12); q.cil((0, 0, .115), .01, .035, mat("#FFFFFF", .5), 8)
        elif tipo == "bolsa": q.caja((0, 0, .05), (.09, .035, .1), mat(c, .6)); q.caja((0, 0, .106), (.095, .012, .014), mat(c2, .6)); q.ico((0, -.017, .05), .024, mat(c2, .6), (1, .35, 1))
    return U._armar(loc, tipo, f)
def leche(loc):
    def f(q):
        q.caja((0, 0, .06), (.07, .07, .12), mat("#FFFFFF", .5)); q.caja((0, -.0005, .045), (.071, .071, .045), mat("#3E8EE8", .5))
        for s in (-1, 1): q.caja((0, s*.0175, .133), (.07, .043, .006), mat("#FFFFFF", .5), (R(-38*s), 0, 0))
        q.caja((0, 0, .153), (.07, .008, .022), mat("#3E8EE8", .5))
    return U._armar(loc, "leche", f, 1.25)
def moneda(loc): return U._armar(loc, "moneda", lambda q: (q.cil((0, 0, .006), .036, .0115, mat("#F4B92E", .3, .25, metal=.6), 14), q.cil((0, 0, .0125), .024, .001, mat("#D99A1C", .4, metal=.5), 12)))
def caja_fuerte(loc):
    def f(q):
        g, g2, o = mat("#8E99A8", .35, metal=.5), mat("#C3CAD4", .3, metal=.6), mat("#F0B73A", .3, .2, metal=.7)
        q.caja((0, 0, .1), (.19, .15, .18), g); q.caja((0, -.077, .1), (.155, .012, .145), g2); q.cil((0, -.09, .1), .038, .014, o, 16, (R(90), 0, 0))
        for i in range(3): a = R(120*i+90); q.tubo((0, -.098, .1), (math.cos(a)*.052, -.098, .1+math.sin(a)*.052), .006, o)
        q.caja((0, 0, .1905), (.09, .022, .003), mat("#22242B", .8)); [q.caja((x, y, .006), (.03, .03, .012), mat("#22242B", .8)) for x in (-.07, .07) for y in (-.05, .05)]
    return U._armar(loc, "caja_fuerte", f)
V = lambda *a: Vector(a)
def pila(p, n, base=0): return [moneda(p+V(random.uniform(-.003, .003), random.uniform(-.003, .003), (base+i)*.0125)) for i in range(n)]
# ---------- tomas ----------
def construir(id_):
    t0, t1, lugar = TOMAS[id_]; luo, kit, m = cargar(lugar); S = bpy.context.scene; S.render.fps = FPS; random.seed(5); interp('BEZIER'); a = Actor(luo); a.respira(t0, t1); B = a.base
    G = lambda n: kit.padre(n)
    if id_ == "A":
        p = a.pose(Rm=((-.27, -.33, 1.30), (-.36, -.05, 1.08))); q = a.pose(Rm=((-.33, -.36, 1.20), (-.37, -.05, 1.06)))
        a.ir(0, p, q, .5); a.ir(.62, q, p, .3); a.key(1.45, p); a.cabeza(t0, t1, [(0, 6, -2), (1.4, 3, 0)])
        cam([(0, (.34, -2.12, 1.55), (.05, 0, 1.47)), (.45, (.26, -1.78, 1.56), (.04, 0, 1.46)), (1.45, (.23, -1.66, 1.56), (.03, 0, 1.46))])
    elif id_ == "B":
        ml = U.mini_luo(m+V(-.145, -.02, 0), 1.25); xs = (-.02, .06, .14, .22)
        for i, x in enumerate(xs):
            for j, c in enumerate(pila(m+V(x, .02, 0), 4+i*2)):
                p = c.location.copy(); t = 1.86+.26*i+.012*j; k(c, "location", t, p); k(c, "location", t+.3, p+V(.1, .05, .55)); fuera(c, t+.16)
        d1 = U.etiqueta("DÍA 15", .05, m+V(.02, .06, .32), "#1FA64A"); d2 = U.etiqueta("DÍA 20", .05, m+V(.02, .06, .32), "#E53935"); fuera(d1, 1.66); pop(d2, 1.8)
        brinca(ml, 1.45, m+V(-.145, -.02, 0), .025, 1); niega(ml, 2.55, 26, 4); G("laptop").hide_render = True; [setattr(o, "hide_render", True) for o in G("laptop").children]
        cam([(1.45, m+V(.02, -1.0, .46), m+V(.03, .05, .19)), (3.2, m+V(.02, -.86, .4), m+V(.03, .05, .17))])
    elif id_ == "C":
        q = a.pose(Rm=((-.44, -.28, 1.15), (-.38, .02, 1.08)), Lm=((.36, -.30, 1.14), (.37, .0, 1.08))); a.key(3.2, B); a.ir(3.36, B, q, .3); a.key(4.95, q)
        a.cabeza(t0, t1, [(3.2, -14, 6), (3.5, 12, -3), (4.2, -10, -3), (4.9, 0, -2)])
        cam([(3.2, (-.28, -1.95, 1.5), (.0, 0, 1.44)), (4.95, (-.16, -1.6, 1.52), (.0, 0, 1.46))])
    elif id_ == "D":
        s_ = a.pose(Rm=((-.20, -.30, 1.32), (-.36, -.04, 1.10))); a.key(4.95, B); a.ir(5.9, B, s_, .35); a.key(7.35, s_); a.cabeza(t0, t1, [(4.95, -30, 0), (5.5, -26, 0), (6.1, 4, 0), (7.35, 0, 0)])
        cam([(4.95, (1.15, -4.7, 1.55), (.35, 0, 1.55)), (5.7, (.7, -3.3, 1.55), (.12, 0, 1.5)), (7.35, (.45, -2.6, 1.55), (.05, 0, 1.47))])
    elif id_ == "E":
        ml = U.mini_luo(m+V(-.18, -.03, 0), 1.25); caf = U._armar(m+V(-.02, -.02, 0), "cafe", lambda q: (q.cil((0, 0, .055), .034, .11, mat("#FFFFFF", .5), 14, r2=.044), q.cil((0, 0, .055), .041, .045, mat("#A86B3C", .6), 14), q.cil((0, 0, .114), .047, .012, mat("#5B3A22", .5), 14))); emp = U._armar(m+V(.1, -.05, 0), "empanada", lambda q: (q.cil((0, 0, .004), .07, .008, mat("#FFFFFF", .5), 16), q.ico((0, 0, .03), .05, mat("#E0A24A", .7), (1.05, .62, .5), 2)))
        pop(caf, 7.5); pop(emp, 7.68); e1 = U.etiqueta("$200 AL DÍA", .042, m+V(.02, .06, .29), "#2F7FD6"); pop(e1, 7.55); fuera(e1, 10.0)
        brinca(ml, 8.42, m+V(-.18, -.03, 0), .03, 2); fuera(caf, 9.5); fuera(emp, 9.5)
        for i in range(30):      # 30 monedas = 30 días
            c = moneda(m); cae(c, 9.62+i*.045, m+V(-.07+.082*(i % 5), .015-.02*(i % 2), .0125*(i//5)), .3, .16)
        e2 = U.etiqueta("$6,000 AL MES", .046, m+V(.02, .06, .29), "#E53935"); pop(e2, 10.3); niega(ml, 10.55, 24, 4)
        cam([(7.35, m+V(-.04, -.95, .44), m+V(0, .05, .17)), (9.4, m+V(.02, -.86, .4), m+V(.0, .05, .16)), (9.9, m+V(.04, -1.0, .46), m+V(.02, .05, .18)), (11.5, m+V(.06, -.92, .42), m+V(.02, .05, .17))])
    elif id_ == "F":
        q = a.pose(Lm=((.42, -.28, 1.20), (.37, .0, 1.10))); a.key(11.5, B); a.ir(12.8, B, q, .3); a.key(14, q); a.cabeza(t0, t1, [(11.5, -28, 0), (12.1, -24, 0), (12.7, 26, 0), (13.3, 4, 0), (14, 0, 0)])
        cam([(11.5, (.75, -3.3, 1.6), (.1, 0, 1.5)), (12.2, (.4, -2.35, 1.58), (.06, 0, 1.48)), (14, (.3, -2.05, 1.56), (.05, 0, 1.46))])
    elif id_ == "G":
        ml = U.mini_luo(m+V(-.19, -.08, 0), 1.2); le = leche(m); k(le, "location", 14.0, m+V(.38, 0, 0)); k(le, "location", 14.55, m+V(0, 0, 0)); k(le, "location", 15.25, m+V(0, 0, 0)); k(le, "location", 15.45, m+V(-.08, .0, 0))
        e1 = U.etiqueta("LECHE", .046, m+V(0, .06, .29), "#3E8EE8"); pop(e1, 14.7); fuera(e1, 15.3); random.seed(2)
        P = [(.03, .02, "caja", "#E53935", "#FFD93B"), (.12, -.01, "lata", "#8E6CEF", "#FFFFFF"), (.21, .02, "bolsa", "#F5C431", "#E53935"), (.02, .14, "botella", "#3DBE5C", "#FFFFFF"), (.12, .13, "caja", "#F06C9B", "#FFFFFF"), (.22, .13, "caja", "#26C6C6", "#FFF36B"), (-.17, .15, "bolsa", "#F07C2A", "#FFFFFF"), (-.07, .13, "caja", "#3E8EE8", "#FFFFFF"), (.29, -.06, "lata", "#E53935", "#FFFFFF"), (.05, -.08, "lata", "#F5C431", "#3DBE5C"), (.15, -.1, "bolsa", "#EC4F93", "#FFF36B")]
        for i, (x, y, t_, c, c2) in enumerate(P): o = producto(m, t_, c, c2); o.rotation_euler.z = random.uniform(-.35, .35); cae(o, 15.36+i*.075, m+V(x, y, 0), .42, .2)
        for i, (x, y, t_, c, c2) in enumerate([(.03, .06, "caja", "#8E6CEF", "#FFFFFF"), (.17, .13, "lata", "#3DBE5C", "#FFFFFF"), (-.12, .13, "botella", "#E53935", "#FFFFFF"), (.2, .03, "bolsa", "#3E8EE8", "#FFF36B")]): o = producto(m, t_, c, c2); o.rotation_euler.z = random.uniform(-.5, .5); cae(o, 16.18+i*.08, m+V(x, y, .108), .4, .2)
        e2 = U.etiqueta("¿Y TODO ESTO?", .046, m+V(0, .06, .34), "#E53935"); pop(e2, 15.95); niega(ml, 16.05, 26, 4)
        cam([(14.0, m+V(-.02, -.9, .42), m+V(0, .05, .17)), (15.3, m+V(.0, -.86, .4), m+V(0, .05, .17)), (15.75, m+V(.02, -1.04, .5), m+V(.01, .05, .19)), (16.85, m+V(.04, -.98, .47), m+V(.01, .05, .19))])
    elif id_ == "H":
        s_ = a.pose(Rm=((-.33, -.36, 1.44), (-.39, -.08, 1.14))); a.key(16.85, B); a.ir(17.8, B, s_, .3); a.key(18.9, s_); a.cabeza(t0, t1, [(16.85, 30, -6), (17.5, 24, -5), (18.0, -4, -3), (18.9, 0, -2)])
        cam([(16.85, (-.75, -4.3, 1.5), (.4, 0, 1.62)), (17.6, (-.25, -3.0, 1.52), (.12, 0, 1.55)), (18.9, (-.1, -2.35, 1.54), (.04, 0, 1.5))])
    elif id_ == "I":
        am = [U.ficha(m+V(x, y, 0), c, h, 1.15) for x, y, c, h in ((-.12, .10, "#26A69A", "#F2C9A0"), (.0, .14, "#F5C431", "#B07B4C"), (-.02, .02, "#8E6CEF", "#E0B08A"))]; ml = U.mini_luo(m+V(-.2, -.02, 0), 1.25)
        for i, o in enumerate(am+[ml]): brinca(o, 18.95+i*.06, o.location.copy(), .035, 5, .28)
        for i, x in enumerate((.12, .21)):
            for j, c in enumerate(pila(m+V(x, 0, 0), 8)):
                if i:
                    p = c.location.copy(); t = 20.48+(7-j)*.07; k(c, "location", t, p); k(c, "location", t+.4, p+V(.1+.03*(j % 3), -.02, .5)); fuera(c, t+.24)
        e1 = U.etiqueta("SOLO UN RATITO...", .036, m+V(0, .06, .3), "#8E6CEF"); pop(e1, 19.0); fuera(e1, 20.3); e2 = U.etiqueta("-50% QUINCENA", .042, m+V(0, .06, .3), "#E53935"); pop(e2, 20.6); niega(ml, 21.0, 26, 4)
        cam([(18.9, m+V(-.1, -.98, .46), m+V(0, .05, .18)), (20.3, m+V(.0, -.9, .42), m+V(0, .05, .17)), (21.88, m+V(.08, -.84, .4), m+V(.02, .05, .17))])
    elif id_ == "J":
        q = a.pose(Rm=((-.30, -.42, 1.26), (-.36, -.10, 1.10)), Lm=((.40, -.06, .84), None)); a.key(21.88, B); a.ir(22.2, B, q, .32); a.key(24.52, q); a.cabeza(t0, t1, [(21.88, -4, 6), (22.3, 2, -2), (24.5, 0, 0)])
        cam([(21.88, (.35, -2.7, 1.5), (.02, 0, 1.46)), (22.35, (.24, -1.95, 1.55), (.02, 0, 1.46)), (24.52, (.16, -1.68, 1.55), (.02, 0, 1.46))])
    elif id_ == "K":
        cf = caja_fuerte(m+V(.17, .06, 0)); ml = U.mini_luo(m+V(-.2, .08, 0), 1.2); C = []
        for i in range(10): c = moneda(m); p = m+V(-.2+.078*(i % 5), -.09+.085*(i//5)-.02, 0); cae(c, 24.56+i*.035, p, .22, .14); C.append((c, p))
        c, p = C[9]; top = m+V(.17, .06, .2); salto(c, 25.2, p, top, .16, .42); k(c, "location", 25.7, top-V(0, 0, .05)); k(c, "scale", 25.64, (1,)*3); k(c, "scale", 25.72, (.001,)*3)
        e1 = U.etiqueta("10%", .06, m+V(.17, .06, .29), "#1FA64A"); pop(e1, 25.3); 
        for t in (25.68, 26.72, 27.12, 27.52): k(cf, "scale", t, (1, 1, 1)); k(cf, "scale", t+.07, (1.08, 1.08, .92)); k(cf, "scale", t+.18, (1, 1, 1))
        e2 = U.etiqueta("AUTOMÁTICO", .038, m+V(-.1, .1, .29), "#2F7FD6"); pop(e2, 26.48)
        for t in (26.5, 26.9, 27.3): c = moneda(m); k(c, "scale", t-.05, (.001,)*3); k(c, "scale", t, (1,)*3); k(c, "location", t, top+V(0, 0, .16)); k(c, "location", t+.2, top-V(0, 0, .03)); k(c, "scale", t+.2, (1,)*3); k(c, "scale", t+.25, (.001,)*3)
        brinca(ml, 26.5, m+V(-.2, .08, 0), .035, 4, .3)
        cam([(24.52, m+V(-.06, -1.02, .5), m+V(-.01, .04, .14)), (26.3, m+V(.02, -.94, .44), m+V(0, .04, .15)), (28.48, m+V(-.03, -.9, .42), m+V(-.01, .04, .15))])
    elif id_ == "L":
        c = G("ciudad"); c.animation_data_clear(); interp('LINEAR'); k(c, "location", t0, (-1, 0, 0)); k(c, "location", t1, (-12.5, 0, 0)); interp('BEZIER')
        luo.arm.location.x = 1.46; a.key(28.48, B); a.cabeza(t0, t1, [(28.48, 34, 0), (29.3, 28, 0), (29.8, 4, 0), (30.65, 0, 0)])
        for i in range(5): t = 28.48+i*.45; luo.arm.location.z = .008*(i % 2); luo.arm.keyframe_insert("location", index=2, frame=F(t))
        cam([(28.48, (2.2, -3.5, 1.55), (1.88, 0, 1.68)), (30.65, (1.85, -2.8, 1.52), (1.76, 0, 1.6))])
    elif id_ == "M":
        s_ = a.pose(Rm=((-.24, -.40, 1.44), (-.36, -.12, 1.16))); a.key(30.65, B); a.ir(31.2, B, s_, .35); a.key(END, s_); a.cabeza(t0, t1, [(30.65, -16, -3), (31.2, 2, -2), (33.4, 0, -2)])
        cam([(30.65, (-.5, -3.3, 1.45), (.25, 0, 1.55)), (31.5, (.1, -2.35, 1.5), (.08, 0, 1.5)), (END, (.18, -1.95, 1.52), (.05, 0, 1.47))])
    return t0, t1
if __name__ == "__main__":
    id_, d = sys.argv[1], sys.argv[2]; pct = int(sys.argv[3]) if len(sys.argv) > 3 else 67; modo = sys.argv[4] if len(sys.argv) > 4 else "1"
    t0, t1 = construir(id_); S = bpy.context.scene; S.render.resolution_percentage = pct; S.render.use_persistent_data = True; S.eevee.taa_render_samples = int(os.environ.get("MUESTRAS", "2"))   # nativo 1080p + 2 muestras: más nítido y rápido que 67% + 8
    fr = [F(float(x)) for x in modo.split(",")] if "," in modo or "." in modo else [f for f in range(F(t0), F(t1)) if modo in ("par", "impar") and f % 2 == (modo == "impar")] or range(F(t0), F(t1), int(modo) if modo.isdigit() else 1)
    for f in fr:
        p = os.path.join(d, f"f_{f:04d}.png")
        if os.path.exists(p) and open(p, "rb").read()[-12:-4] == b"\0\0\0\0IEND": continue      # ya está completo
        S.frame_set(f); S.render.filepath = p; bpy.ops.render.render(write_still=True)
    print("LISTO", id_)
