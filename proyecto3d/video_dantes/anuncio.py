"""Anuncio vertical de Dante's Servicios Digitales con Luo.
python anuncio.py hoja salida.jpg t1,t2,...   |   python anuncio.py render carpeta parte total"""
import sys, os, json, subprocess, bisect
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQ+"/../motor")
from piezas import *
import piezas as Z
SETS = os.environ.get("SETS", "/tmp/claude-0/s/947719347072/scratchpad/v6/sets"); J = json.load(open(AQ+"/tiempos.json")); PAL, LIN, TOTAL = J["palabras"], J["lineas"], J["total"]; VOZ[:] = [(a, b) for a, b, _, _ in PAL]; RO, BL, GR = "#FF2226", "#F3F4F8", "#B9BCC8"; K_ = 1920/1080
def pal(i, tx, n=1):
    for a, b, p, l in PAL:
        if l == i and p.lower().strip("¿¡.,:;?!").startswith(tx):
            n -= 1
            if not n: return a
    raise KeyError((i, tx))
# ---------- 2D en coordenadas de 1080x1920 ----------
def tx(e, t, x, y, tam, col=BL, a=1., al="c", peso="Black", ac=RO, esc=1., inter=1.08): letra(e, t, x*K_, y*K_, round(tam*K_), col, a, al, peso, ac, esc, 0, inter)
def pn(e, x, y, w, h, col, a=1., r=8, borde=None): barra(e, x*K_, y*K_, w*K_, h*K_, col, a, r*K_, borde)
def oscuro(e, a): e.sprite(("neg",), lambda: Image.new("RGBA", (8, 8), (4, 4, 6, 255)), 960, 1707, a, 430)
def _degr():
    y = np.linspace(0, 1, 512); a = np.clip((y-.25)/.75, 0, 1)**1.3*215; im = np.zeros((512, 8, 4), 'u1'); im[..., :3] = (4, 4, 6); im[..., 3] = a[:, None]; return Image.fromarray(im).resize((1080, 900))
def piso2d(e, a=1.): e.sprite(("degr",), _degr, 960, (1920-450)*K_, a, K_)
def _logo(caja):
    im = Image.open(AQ+"/logo_v2.png").convert("RGB"); s = im.width/1254; a = np.asarray(im).astype('f4').copy()
    if caja != TEL: a[:int(462*s), :int(145*s)] = 0; a[:int(462*s), int(1085*s):] = 0; a[:int(156*s), int(925*s):] = 0; a[:int(496*s), int(1040*s):] *= (np.arange(int(496*s)) < 455*s)[:, None, None]     # solo el logo, sin los adornos del fondo
    a = a[int(caja[1]*s):int(caja[3]*s), int(caja[0]*s):int(caja[2]*s)]; m = a.max(-1); al = np.clip((m-9)/60, 0, 1); c = a/np.maximum(al, .05)[..., None]; return Image.fromarray(np.dstack([np.clip(np.where(al[..., None] > .98, a, c), 0, 255), al*255]).astype('u1'), "RGBA")
LG = (140, 128, 1090, 455); LT = (22, 128, 1232, 532); TEL = (160, 968, 1092, 1088)
def _halo():
    y, x = np.mgrid[-1:1:256j, -1:1:256j]; im = np.zeros((256, 256, 4), 'u1'); im[..., :3] = (4, 4, 6); im[..., 3] = np.clip((1-np.sqrt(x*x+y*y))*2.2, 0, 1)**1.2*235; return Image.fromarray(im).resize((1080, 620))
def logo(e, x, y, w, a=1., esc=1., caja=LG, cl=(0, 0, 1, 1)): e.sprite(("halo",), _halo, x*K_, y*K_, a, K_*1.35); e.sprite(("logo", caja), lambda: _logo(caja), x*K_, y*K_, a, w*K_/(_logo_w(caja))*esc, cl=cl)
@functools.lru_cache(None)
def _logo_w(c): return _logo(c).width
def boton(e, y, t_, a=1., w=900, tam=50):
    """Marco hexagonal como el del logo."""
    def f():
        s = 2; W_, H_ = w*s, 130*s; im = Image.new("RGBA", (W_, H_)); d = ImageDraw.Draw(im); q = 44*s; p = [(q, 6), (W_-q, 6), (W_-6, H_/2), (W_-q, H_-6), (q, H_-6), (6, H_/2)]; d.polygon(p, fill=(12, 8, 10, 235)); d.line(p+[p[0], p[1]], fill=(255, 30, 34, 255), width=5*s, joint="curve"); return im
    e.sprite(("hex", w), f, 540*K_, y*K_, a, K_/2); t_ and tx(e, t_, 540, y, tam, BL, a, peso="Black")
# ---------- subtítulos: dos o tres palabras, la que suena en rojo ----------
def _grupos():
    G = []; g = []
    for w in PAL:
        if g and (g[-1][3] != w[3] or len(" ".join(x[2] for x in g))+len(w[2]) > 17 or g[-1][2][-1] in ".?:,…"): G.append(g); g = []
        g.append(w)
    return G+[g]
GRU = _grupos()
def subt(e, T, y=1452):
    for i, g in enumerate(GRU):
        fin = min(g[-1][1]+.25, GRU[i+1][0][0]-.02 if i+1 < len(GRU) else 99)
        if g[0][0]-.04 <= T < fin:
            k = max([j for j, w in enumerate(g) if w[0]-.04 <= T] or [0]); s = " ".join(("*%s*" if j == k else "%s") % w[2].upper() for j, w in enumerate(g)); n = len(s); tam = min(84, 84*13/max(13, n-2)**1.0*1.08); u = sale(T, g[0][0]-.04, .14); tx(e, s, 540, y, int(tam), BL, 1, esc=.9+.1*u); return
# ---------- piezas nuevas ----------
@pieza
def celular(m):
    m.caja((0, 0, 0), (.50, .05, 1.02), "#0D0E12", met=.3); m.caja((0, -.024, 0), (.475, .012, .99), "#1A1B22"); m.caja((0, -.030, 0), (.455, .006, .96), "#0E1220", emi=.9); m.caja((0, -.034, .425), (.455, .006, .11), "#8E1B20", emi=1.3); m.cil((-.17, -.039, .425), .035, .006, "#F3F4F8", v=18, rot=Rx(90), emi=1); m.caja((.03, -.039, .44), (.24, .005, .022), "#F3F4F8", emi=1); m.caja((-.02, -.039, .405), (.14, .005, .014), "#E8A0A2", emi=.8)
    m.caja((-.03, -.034, -.435), (.34, .006, .06), "#2A2E40", emi=.8); m.cil((.185, -.036, -.435), .034, .006, "#E0262B", v=18, rot=Rx(90), emi=1.2)
@pieza
def robot(m):
    c, g, r = "#F1F2F6", "#8E919C", "#FF2226"; m.cil((0, 0, .03), .20, .06, g, v=8, r2=.15); m.cil((0, 0, .09), .07, .08, g, v=8)
    pr = lambda w, h, y0, y1, col, **k: [m.poli([(a*(w-.07), y, b*h) for a, b in ()], col) for y in ()]
    def bloque(w, d, h, b, col, **k):                    # cubo con bordes biselados
        for y0, y1, e0, e1 in ((-d, -d+b, b, 0), (-d+b, d-b, 0, 0), (d-b, d, 0, b)):
            f = lambda y, q: [(x, y, z+.36) for x, z in ((-w+b+q, -h+q), (w-b-q, -h+q), (w-q, -h+b+q), (w-q, h-b-q), (w-b-q, h-q), (-w+b+q, h-q), (-w+q, h-b-q), (-w+q, -h+b+q))]; A, B = f(y0, e0), f(y1, e1); [m.poli([A[i], B[i], B[(i+1) % 8], A[(i+1) % 8]][::-1], col, **k) for i in range(8)]
            if y0 == -d: m.poli(A, col, **k)
            if y1 == d: m.poli(B[::-1], col, **k)
    bloque(.31, .2, .235, .06, c); [m.caja((s*.335, 0, .36), (.06, .16, .2), g) or m.caja((s*.375, 0, .36), (.03, .11, .14), c) for s in (-1, 1)]; m.tubo((0, 0, .58), (0, 0, .72), .018, g); m.ico((0, 0, .75), .04, r, emi=2.5)
    m.poli([(-.24, -.204, .30), (-.19, -.204, .25), (.19, -.204, .25), (.24, -.204, .30), (.24, -.204, .44), (.19, -.204, .49), (-.19, -.204, .49), (-.24, -.204, .44)], "#0B0B0F")
@pieza
def engrane(m):
    c = "#E6E7EC"; n = 9; m.cil((0, 0, 0), .30, .12, c, v=36, rot=Rx(90), met=.3); [m.caja((.33*math.cos(a), 0, .33*math.sin(a)), (.13, .12, .13), c, rot=Ry(-math.degrees(a)), met=.3) for a in (2*math.pi*i/n for i in range(n))]; m.cil((0, -.062, 0), .15, .01, "#15151A", v=28, rot=Rx(90)); m.cil((0, -.068, 0), .09, .01, "#FF2226", v=28, rot=Rx(90), emi=1.6)
def caja_r(col, emi=0, met=0): return lambda: Malla().caja((0, 0, 0), (1, 1, 1), col, emi=emi, met=met)
def bl(e, M, p, t, col, emi=0, alfa=1., met=0, som=True): e.pon(("blq", col, emi, met), caja_r(col, emi, met), M@T(*p)@Es(t), alfa=alfa, som=som)
def burbuja(e, M, x, z, w, h, t_, u, mio=False, tam=.05, col=None, lin=1):
    """Burbuja de chat en 3D sobre la pantalla; u = aparición."""
    if u <= 0: return
    N = M@T(x+(w/2 if mio else -w/2)*(1-u), -.045, z)@Es(max(u, .01)); c = col or ("#E0262B" if mio else "#E9EBF2"); bl(e, N, (0, 0, 0), (w, .012, h-.03), c, .9); bl(e, N, (0, 0, 0), (w-.03, .012, h), c, .9); L = t_.split("\n")
    for i, l in enumerate(L): texto3(e, l, (0, -.012, ((len(L)-1)/2-i)*tam*1.15), tam, "#FFFFFF" if mio or col else "#000000", .9 if mio or col else 0, M=N, som=False)
def puntos(e, M, x, z, t):
    bl(e, M, (x, -.045, z), (.13, .012, .05), "#2F3448", .9)
    for i in range(3): bl(e, M, (x-.035+i*.035, -.054, z+.008*max(0, math.sin(t*9-i*.9))), (.016, .008, .016), "#F3F4F8", 1.2)
def ojos_robot(e, M, t, feliz=0.):
    c = .12 if (t % 2.3) < .1 else 1.
    for s in (-1, 1): bl(e, M, (s*.105, -.212, .375), (.075, .014, .075*c), "#FF2226", 3.)
    if feliz > 0: bl(e, M, (0, -.212, .295), (.12*feliz, .012, .016), "#FF6A66", 2.)
# ---------- ambiente ----------
def nuc(e, **k):
    e.lugar = "nucleo"; d = dict(exp=1.65, espejo=.5, borde=(.42, .08, .07), bloom=.22, ks=.55, vin=.4, radio=2.2, dof=0.); d.update(k); [setattr(e, a, v) for a, v in d.items()]; e.centro = V(0, 0, 1.)
def tie(e, **k):
    e.lugar = "tienda"; d = dict(exp=3.4, espejo=.25, borde=(.10, .13, .24), bloom=.25, ks=.5, vin=.55, radio=1.6, dof=.7); d.update(k); [setattr(e, a, v) for a, v in d.items()]; e.centro = V(0, -.2, 1.1)
def cam(e, t, d, o0, b0, f0, o1=None, b1=None, f1=None, m=.010, lin=False, giro=0):
    u = lim(t/d) if lin else suave(t/d); n = V(ruido(e.T*.7, 1), ruido(e.T*.6, 2), ruido(e.T*.8, 3))*m; e.camara(mix(V(*o0), V(*(o1 or o0)), u)+n, mix(V(*b0), V(*(b1 or b0)), u)+n*.4, mix(f0, f1 or f0, u), giro)
AB = ((-.30, -.08, .90), (.30, -.08, .90)); CR = ((.13, -.235, 1.16), (-.12, -.255, 1.20)); CIN = ((-.24, -.10, 1.0), (.24, -.10, 1.0)); EXP = ((-.30, -.36, 1.28), (.30, -.36, 1.28))
BU = ("Hola, ¿están\nabiertos?", "¿Cuánto cuesta?", "¿Hola?")
def particulas(e, t, n=26, x=2.2, col="#FF3A36", y=(-1.4, 2.4), h=3.6):
    r = random.Random(4)
    for i in range(n): a, b, c, v, s = r.uniform(-x, x), r.uniform(*y), r.uniform(0, h), r.uniform(.08, .25), r.uniform(.006, .014); z = (c+t*v) % h; bola(e, (a+.05*math.sin(t+i), b, z), s, col, 2.5, som=False, alfa=.9 if .2 < z < h-.3 else .5)
TOM = []
def toma(ini):
    def d(f): TOM.append((ini, f)); return f
    return d
# 1 ─ el problema
@toma(0.)
def a1(e, t, d, T_):
    tie(e); cam(e, t, d, (.25, -4.1, 1.62), (0, 0, 1.48), 40, (.12, -2.9, 1.48), (0, 0, 1.38), 38); v = math.sin(t*70)*.006*(1 if (t % .9) < .35 else 0); M = T(.05+v, -.22, 1.30)@Rx(-8)@Es(.5); P(e, "celular", M); bl(e, T(.05, -.17, 1.06), (0, 0, 0), (.2, .16, .03), "#2A2C35")
    for i in range(3):
        u = rebote(t, .1+i*.7, .3); burbuja(e, M, -.02, .25-i*.16, .34, .12, BU[i].replace("\n", " ") if i else "¿Hola?", u, tam=.045)
    u = rebote(t, 0, .35); tx(e, "11:00 PM", 540, 520, 150, BL, 1, esc=.9+.1*u); tx(e, "Y TU NEGOCIO *CERRADO*", 540, 635, 54, BL, sale(t, .35, .3), peso="Bold")
@toma(pal(0, "un", 1)-.08)
def a2(e, t, d, T_):
    tie(e, dof=1.1, exp=2.6); nad = pal(0, "nadie")-.05-TOM[1][0]; k = suave((t-nad)/.8); cam(e, t, d, (.10, -1.62, 1.40), (.0, 0, 1.30), 30, (-.12, -1.40, 1.36), (.0, 0, 1.28), 30, giro=-4*k); M = T(0, -.22, 1.30)@Rx(-4)@Rz(5*math.sin(t*.8))@Es(.62); P(e, "celular", M)
    for i, (x, z, w, h) in enumerate(((-.045, .285, .33, .15), (-.045, .135, .33, .09), (-.12, .02, .18, .09))): burbuja(e, M, x, z, w, h, BU[i], rebote(t, .1+i*.55, .28), tam=.047)
    if t > nad: a = rampa(t, nad, nad+.2); bl(e, M, (0, -.045, -.16), (.40, .01, .004), "#FF2226", 1.5*a); texto3(e, "Sin respuesta", (0, -.055, -.21), .046, "#FF5A55", 1.2, M=M, som=False)
    e.osc = 1-.25*k
@toma(LIN[1]["a"]-.1)
def a3(e, t, d, T_):
    tie(e, dof=1.0, exp=2.6, borde=(.4, .08, .1)); z = math.exp(-t*7)*.05; cam(e, t, d, (z*math.sin(t*60), -1.42, 1.33+z*math.cos(t*50)), (.0, 0, 1.28), 30, (0, -1.15, 1.30), (0, 0, 1.27), 29, giro=3); M = T(0, -.22, 1.30)@Rx(-4)@Rz(-6)@Es(.62); P(e, "celular", M); k = sale(t, .0, .3)
    for i, (x, z_, w, h) in enumerate(((-.045, .305, .33, .09), (-.12, .195, .18, .09))): burbuja(e, M, x, z_, w, h, BU[1+i], 1, tam=.047)
    burbuja(e, M, 0, .02, .43, .17, "Ya compré\nen otro lado", rebote(t, .12, .35), tam=.066, col="#B3181D")
    u = rebote(t, pal(1, "otro")-TOM[2][0]-.05, .3)
    if u > 0: tx(e, "CLIENTE PERDIDO", 540, 1230, 104, RO, 1, esc=.7+.3*u)
# 2 ─ Luo
@toma(LIN[1]["b"]+.28)
def b1(e, t, d, T_):
    lz = pal(2, "somos")-TOM[3][0]-.25; k = rampa(t, lz-.35, lz); nuc(e, exp=mix(.25, 1.65, k)*(1 if t > lz or int(t*18) % 3 else .5), borde=(1.1, .12, .1)); cam(e, t, d, (.9, -4.3, .55), (0, 0, 1.05), 31, (.25, -3.2, .85), (0, 0, 1.18), 31); actor(e, "luod", (0, 0, .04), 8, [(0, AB), (lz+.05, CR)], (0, mix(14, -2, rampa(t, lz-.1, lz+.25)), 0), t=t, pecho=(0, mix(5, 0, rampa(t, lz-.1, lz+.3)), 0)); particulas(e, t)
@toma(pal(2, "y", 1)-.14)
def b2(e, t, d, T_):
    nuc(e, dof=.9); cam(e, t, d, (-.55, -2.25, 1.62), (-.03, 0, 1.47), 31, (-.25, -1.95, 1.60), (-.03, 0, 1.49), 31); actor(e, "luod_s", (0, 0, .04), -6, [(0, CR), (.15, ((-.19, -.40, 1.40), (.24, -.10, 1.0)))], (4, -1, 0), voz=True)
@toma(pal(2, "dante")-.1)
def b3(e, t, d, T_):
    nuc(e, exp=1.5, emi=.35); cam(e, t, d, (.35, -4.6, 1.35), (0, 0, 1.62), 36, (-.2, -4.2, 1.30), (0, 0, 1.62), 36); actor(e, "luod", (0, 0, .04), 0, CR, (0, -2, 0)); particulas(e, t); u = rebote(t, 0, .4); logo(e, 540, 420, 900, lim(t/.12), .75+.25*u); tx(e, "SERVICIOS DIGITALES", 540, 645, 58, BL, sale(t, pal(2, "servicios")-pal(2, "dante")+.1-.05, .3), peso="Bold")
def titulo(e, t, n, s, t0=.1):
    u = sale(t, t0, .3); tx(e, n, 92, 250, 200, RO, u, "l", esc=.8+.2*u); tx(e, s, 400, 250, 76, BL, sale(t, t0+.12, .3), "l", inter=1.05)
# 3 ─ páginas web: la página se arma sola
@toma(LIN[3]["a"]-.18)
def c1(e, t, d, T_):
    i0 = TOM[6][0]; nuc(e, exp=1.65); cam(e, t, d, (.45, -6.0, 1.45), (.0, 0, 1.32), 38, (-.35, -5.3, 1.40), (.0, 0, 1.34), 38); s = [pal(3, "modernas")-i0, pal(3, "rápidas")-i0, pal(3, "y")-i0]
    actor(e, "luod_s", (-.60, -.35, .04), 24, [(0, AB), (.25, ((-.05, -.42, 1.50), (.42, -.10, .95)))], (18, -2, 0), voz=True, t=e.T); particulas(e, t, 14)
    M = T(.24, .55, 1.74)@Rz(-7+2*math.sin(t*.8))@Es(.44+.44*rebote(t, .1, .4)); N = M; bl(e, N, (0, .03, 0), (1.66, .05, 1.96), "#16171E", .3); bl(e, N, (0, -.004, .92), (1.66, .03, .12), "#2A2C38", .8)
    for i, c in enumerate(("#FF4A48", "#F3B23C", "#5CC070")): e.pon(("pt", c), lambda c=c: Malla().cil((0, 0, 0), .022, .02, c, v=14, rot=Rx(90), emi=1.2), N@T(-.75+i*.07, -.024, .92))
    bl(e, N, (.12, -.02, .92), (1.1, .01, .06), "#15161C", .5); r = s[2]+.2; H = "#E0262B" if t < r else ("#E0262B", "#2F7BD9", "#2E9E62")[int((t-r)/.33) % 3]
    def pieza_(k, p, tm, col, emi=.9):
        u = sale(t, .35+k*.13 if k < 4 else s[0]-.05+(k-4)*.13, .3)
        if u > 0: bl(e, N, (p[0]*u+(1-u)*1.6*(1 if k % 2 else -1), -.02-.5*(1-u), p[2]), tm, col, emi)
        return u
    pieza_(0, (0, 0, .50), (1.54, .02, .58), H); pieza_(1, (-.36, 0, .62), (.62, .035, .085), "#FFFFFF", 1); pieza_(2, (-.42, 0, .50), (.5, .035, .045), "#F3D9DA", .8); pieza_(3, (-.53, 0, .36), (.28, .04, .10), "#15161C", .6)
    if sale(t, .5, .3) > .9: u = rebote(t, .8, .3); bl(e, N, (.42, -.05, .50), (.44*u, .03, .42*u), "#F3F4F8", .9); [bl(e, N@T(.42+x*u, -.07, .5+z*u)@Ry(g), (0, 0, 0), (.03*u+.001, .02, l*u+.001), "#15161C", .1) for x, z, g, l in ((-.13, .033, 45, .11), (-.13, -.033, -45, .11), (.13, .033, -45, .11), (.13, -.033, 45, .11), (0, 0, 20, .2))]
    for i in range(3):
        x = -.52+i*.52; pieza_(4+i, (x, 0, -.14), (.46, .025, .56), "#2A2C38", .9); u = pieza_(7+i, (x, 0, -.02), (.38, .04, .24), ("#F3B23C", "#4FA8D9", "#8E6FD0")[i], .9); pieza_(7+i, (x-.04, 0, -.23), (.30, .04, .04), "#F3F4F8"); pieza_(7+i, (x-.08, 0, -.32), (.22, .04, .05), H)
    pieza_(10, (0, 0, -.70), (1.54, .025, .36), "#1E2029", .9); pieza_(11, (-.3, 0, -.66), (.75, .035, .05), "#9AA0B4"); pieza_(12, (.48, 0, -.70), (.40, .04, .13), H)
    titulo(e, t, "01", "PÁGINAS\nWEB")
    for i, (q, w) in enumerate(zip(s, ("MODERNAS", "RÁPIDAS", "A TU MEDIDA"))):
        u = rebote(t, q, .3)
        if u > 0: x = (215, 522, 845)[i]; W_ = (290, 250, 330)[i]; pn(e, x, 1310, W_*(.7+.3*u), 78, "#B3181D", 1, 39); tx(e, w, x, 1308, 38, BL, 1, peso="Bold")
# 4 ─ chatbot
CH = (("¿Cuánto cuesta?", 0), ("¡Hola! Te ayudo\nahora mismo", 1), ("Quiero uno", 0), ("Pedido recibido", 1))
def chat(e, M, t, t0, paso=.55):
    Z_ = (.285, .135, -.01, -.125)
    for i, (s, mio) in enumerate(CH): L = s.count("\n"); w = (.33, .36, .24, .33)[i]; burbuja(e, M, (.215-w/2) if mio else (-.215+w/2), Z_[i], w, .15 if L else .09, s, rebote(t, t0+i*paso, .26), bool(mio), tam=.044)
    n = sum(t > t0+i*paso for i in range(4))
    if n < 4: puntos(e, M, -.13, (.285, .135, -.01, -.125)[min(n, 3)], t)
@toma(LIN[4]["a"]-.18)
def d1(e, t, d, T_):
    i0 = TOM[7][0]; nuc(e, exp=1.7); cam(e, t, d, (-.5, -5.3, 1.5), (.03, 0, 1.38), 37, (.3, -4.7, 1.45), (.03, 0, 1.40), 37); y = .04*math.sin(t*2.2); a = rebote(t, .1, .45); R_ = T(-.38, -.25, 1.18+y+(1-a)*1.5)@Rz(10+6*math.sin(t*1.3))@Es(1.1); P(e, "robot", R_); ojos_robot(e, R_, t, sale(t, .9, .3))
    cilindro(e, (-.38, -.25, .03), .32, 1.0, "#1B1B21", met=.3); cilindro(e, (-.38, -.25, 1.02), .34, .03, "#FF2226", 2.5); cilindro(e, (.5, -.1, .03), .28, .95, "#1B1B21", met=.3); M = T(.5, -.12, 1.62)@Rz(-13)@Es(1.12*rebote(t, .2, .4)+.001); P(e, "celular", M); chat(e, M, t, .7, .62); particulas(e, t, 14); titulo(e, t, "02", "CHATBOTS\nCON IA")
@toma(pal(4, "incluso")-.1)
def d2(e, t, d, T_):
    tie(e, exp=3.0, borde=(.25, .10, .14), dof=.35); cam(e, t, d, (.4, -3.9, 1.62), (.0, 0, 1.52), 40, (-.1, -3.3, 1.52), (0, 0, 1.49), 40); R_ = T(-.30, -.2, 1.05)@Rz(14)@Es(.72); P(e, "robot", R_); ojos_robot(e, R_, t, 1); M = T(.30, -.22, 1.40)@Rx(-3)@Rz(-10)@Es(.66); P(e, "celular", M); chat(e, M, t, .05, .36); bl(e, T(.30, -.17, 1.06), (0, 0, 0), (.24, .16, .03), "#2A2C35")
    for i in range(4):
        u = rampa(t, .35+i*.45, .6+i*.45)
        if u > 0: q = (t-.35-i*.45); texto3(e, "$", (.0+.10*math.sin(q*3+i*2), -.5, 1.45+q*.35), .15*u, "#6BE0A6", 1.6, alfa=lim(1.7-q), som=False)
    tx(e, "ABIERTO *24/7*", 540, 560, 124, BL, 1, esc=.8+.2*rebote(t, .1, .35), ac="#6BE0A6")
# 5 ─ software
@toma(LIN[5]["a"]-.18)
def f1(e, t, d, T_):
    i0 = TOM[9][0]; q = pal(5, "tu")-i0; nuc(e, exp=1.65); cam(e, t, d, (.4, -5.6, 1.5), (0, 0, 1.38), 37, (-.2, -4.9, 1.45), (0, 0, 1.40), 37); k = rampa(t, q-.1, q+.35)
    actor(e, "luod_a", (-.50, -.25, .04), 22, [(0, AB), (.2, ((-.12, -.42, 1.28), (.34, -.34, 1.30)))], (20, 0, 0), voz=True); M = T(.36, .25, 1.60)@Rz(-14+4*math.sin(t*.9))
    for p, s, v in (((0, 0, .0), .95, 40), ((.20, .05, .56), .60, -63), ((-.16, .05, -.57), .60, -63)): u = rebote(t, .2+(1.05-s)*.6, .4); P(e, "engrane", M@T(*p)@Ry(t*v)@Es(max(.001, s*u))); 
    particulas(e, t, 14); titulo(e, t, "03", "SOFTWARE\nA MEDIDA")
@toma(pal(5, "tu")-.1)
def f2(e, t, d, T_):
    i0 = TOM[10][0]; lo = pal(5, "lo")-i0; nuc(e, exp=1.7); z = .05*math.exp(-max(0, t-lo-.45)*6)*(t > lo+.45); cam(e, t, d, (-.7, -6.2, 1.35), (0, 0, 1.38), 37, (.35, -5.9+z*math.sin(t*70), 1.5+z*math.cos(t*60)), (0, 0, 1.45), 37)
    r = random.Random(2); n = 0
    for iz in range(5):
        for ix in range(7):
            x, zz = -.72+ix*.24, 1.02+iz*.24; n += 1; u = suave((t-lo-.02*((ix*3+iz*5) % 12))/.42); a, b, c = r.uniform(-1.5, 1.5), r.uniform(-.7, 1.6), r.uniform(.4, 3.0); fl = V(a, b, c+.06*math.sin(t*1.7+n)); p = mix(fl, V(x, .1, zz), u); g = (1-u)*(t*40+n*31); c_ = "#E0262B" if (ix, iz) in ((1, 1), (2, 1), (4, 1), (1, 2), (4, 2), (5, 2), (4, 3), (5, 3)) else "#2E303C"; e.pon(("cb", c_), lambda c_=c_: Malla().caja((0, 0, 0), (1, 1, 1), c_, emi=.5 if c_ != "#2E303C" else .25, met=.2), T(*p)@Rz(g)@Rx(g*.7)@Es(mix(.15, .232, u)))
    v = rebote(t, lo+.5, .35)
    if v > 0:
        bl(e, T(0, .1, 1.5), (0, .0, 0), (1.80*v, .2, 1.34*v), "#F1F2F6", .1); bl(e, T(0, .1, 1.5), (0, -.11, 0), (1.66*v, .02, 1.20*v), "#101118", .8); P(e, "engrane", T(0, -.1, 1.62)@Ry(t*60)@Es(.78*v)); bl(e, T(0, .1, .72), (0, 0, 0), (.3, .16, .32), "#C9CCD6"); bl(e, T(0, .05, .56), (0, 0, 0), (.8, .36, .04), "#C9CCD6")
        for i, h in enumerate((.10, .16, .13, .22, .28)): bl(e, T(-.5+i*.25, -.03, 1.0+h*.5), (0, 0, 0), (.15, .03, h*sale(t, lo+.6+i*.06, .3)+.001), "#E0262B", 1.)
    else: tx(e, "?", 540, 640, 420, RO, .9*sale(t, .2, .4)*(1-rampa(t, lo-.05, lo+.1)), esc=1+.03*math.sin(t*4))
    if v > 0: tx(e, "LO CONSTRUIMOS", 540, 330, 108, BL, 1, esc=.8+.2*v)
    cilindro(e, (0, 0, .03), .95, .5, "#1B1B21", met=.3); cilindro(e, (0, 0, .5), .97, .025, "#FF2226", 2.5)
# 6 ─ siguiente nivel
@toma(LIN[6]["a"]-.18)
def g1(e, t, d, T_):
    i0 = TOM[11][0]; s = pal(6, "la")-i0; nuc(e, exp=1.8, espejo=.5, radio=2.0); h = 3.4*suave((t-s)/(d-s+.6))**1.1 if t > s else 0.; e.centro = V(0, 0, 1+h); cam(e, t, d, (.5, -3.0, 1.35), (0, 0, 1.30), 36, (-.35, -3.7, .95), (0, 0, 1.45), 36); e.ojo = e.ojo+V(0, 0, h*.93); e.obj = e.obj+V(0, 0, h)
    B = actor(e, "luod_a", (0, 0, .04+h), 6, [(0, ((-.16, -.38, 1.20), (.27, -.10, .95))), (s, ((-.24, -.34, 1.62), (.27, -.10, .95)))], (-6, -2-5*rampa(t, s, s+.4), 0), voz=True); p = mano(B, "R", ART2)+V(0, -.03, .17); b = 1+.08*math.sin(t*6); k = rebote(t, .15, .4); bola(e, p, .075*b*k+.001, "#FFB0A0", 4, som=False); bola(e, p, .115*b*k+.001, "#FF2226", 1.2, alfa=.35, som=False)
    for i in range(3): a = rad(t*170+i*120); bola(e, p+V(.16*math.cos(a), .16*math.sin(a), .04*math.sin(a*2)), .014, "#FFFFFF", 3, som=False)
    cilindro(e, (0, 0, h-.06), .62, .1, "#1B1B21", met=.3); cilindro(e, (0, 0, h-.005), .64, .03, "#FF2226", 3.)
    if h > .02:
        r = random.Random(7)
        for i in range(34): a, rr = r.uniform(0, 6.28), r.uniform(.9, 2.3); z = (r.uniform(0, 7)-t*3.2) % 7; bl(e, T(rr*math.cos(a), rr*math.sin(a)*.8+.3, z-1+h*.6), (0, 0, 0), (.012, .012, .5), "#FF4A46" if i % 3 else "#FFFFFF", 2.2, som=False)
    u = sale(t, pal(6, "siguiente")-i0-.05, .3); tx(e, "SIGUIENTE\n*NIVEL*", 540, 250+(1-u)*80, 128, BL, u, inter=1.0)
# 7 ─ cierre
@toma(LIN[7]["a"]-.2)
def h1(e, t, d, T_):
    i0 = TOM[12][0]; nuc(e, exp=1.5, emi=.3); cam(e, t, d, (.5, -4.7, 1.15), (0, 0, 1.78), 38, (0, -4.3, 1.20), (0, 0, 1.78), 38); es = pal(7, "escr")-i0
    actor(e, "luod_s" if t > es-.1 else "luod", (0, 0, .04), 0, [(0, CR), (es, ((-.20, -.42, 1.36), (.27, -.10, .98)))], (0, -2, 0), voz=True); particulas(e, t); u = rebote(t, .02, .45); logo(e, 540, 440, 1000, lim(t/.12), .8+.2*u, LT); piso2d(e, .95)
    for i, s in enumerate(("PÁGINAS WEB", "CHATBOTS CON IA", "SOFTWARE")): a = sale(t, .9+i*.18, .3); tx(e, s, (190, 540, 890)[i], 1585, 34, GR, a, peso="Bold")
    v = rebote(t, es-.05, .4)
    if v > 0: tx(e, "ESCRÍBENOS *HOY*", 540, 1330, 66, BL, lim(v), esc=.8+.2*v); boton(e, 1455, "", lim(v), 940); im = (TEL, 740); e.sprite(("logo", TEL), lambda: _logo(TEL), 540*K_, 1455*K_, lim(v), im[1]*K_/_logo_w(TEL)*(.8+.2*v+.012*math.sin(t*6)))
    e.osc = 1-rampa(T_, TOTAL-.35, TOTAL-.02)
TOM.sort(key=lambda x: x[0]); INI = [x[0] for x in TOM]
def dibuja(m, T_, i=0):
    k = bisect.bisect_right(INI, T_+1e-6)-1; ini, f = TOM[k]; fin = INI[k+1] if k+1 < len(INI) else TOTAL; e = Escena(i, T_-ini); e.T = T_; f(e, T_-ini, fin-ini, T_)
    if k < 12: piso2d(e, .8); subt(e, T_)
    fl = max(0, 1-(T_-ini)/.13) if k in (2, 3, 4, 9, 12) else 0
    if fl > 0: e.sprite(("rojo",), lambda: Image.new("RGBA", (8, 8), (255, 40, 40, 255)), 960, 1707, fl*.45, 430)
    return e
if __name__ == "__main__":
    m = Motor(SETS, 1080, 1920, 4); abre_elenco(SETS+"/luo.npz"); abre_letras(SETS+"/letras.npz")
    if sys.argv[1] == "hoja":
        L = [INI[int(x[1:].split(".")[0])]+float("0."+x.split(".")[1]) * ((INI+[TOTAL])[int(x[1:].split(".")[0])+1]-INI[int(x[1:].split(".")[0])]) if x[0] == "k" else float(x) for x in sys.argv[3].split(",")]; im = [Image.frombytes("RGB", (1080, 1920), m.cuadro(dibuja(m, t, 5))).resize((432, 768), Image.LANCZOS) for t in L]; c = min(6, len(im)); W_ = Image.new("RGB", (432*c, 768*((len(im)+c-1)//c))); [W_.paste(x, (432*(i % c), 768*(i//c))) for i, x in enumerate(im)]; W_.save(sys.argv[2], quality=92)
    else:
        D, p, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); N = int(TOTAL*FPS); a, b = (N*p//n, N*(p+1)//n) if n > 0 else (p, N+n if n < 0 else N); f = f"{D}/p{p}.mp4"; q = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "8", "-pix_fmt", "yuv444p", "-threads", "1", f], stdin=subprocess.PIPE)
        for i in range(a, b): q.stdin.write(m.cuadro(dibuja(m, i/FPS, i)))
        q.stdin.close(); sys.exit(q.wait())
