"""Elenco, utilería y textos para videos largos (motor rápido)."""
from motor import *
ROJO, AMBAR, BLANCO, GRIS, VERDE = "#FF4B45", "#FFC24B", "#FFFFFF", "#AEB6C8", "#4CC38A"
BRU, LEO = "#E07B30", "#3D8FD1"                       # color fijo de cada personaje en gráficos
FD = "/usr/share/fonts/opentype/inter/"
@functools.lru_cache(200)
def fuente(peso, tam): return ImageFont.truetype(FD+("InterDisplay-" if tam >= 40 else "Inter-")+peso+".otf", tam)
# ---------- texto y paneles 2D ----------
def _trozos(t, col, ac):
    out = []; on = False
    for i, s in enumerate(t.split("*")):
        if s: out.append((s, ac if i % 2 else col))
    return out
def img_texto(t, tam, col, ac, peso, al, inter, tacha):
    f = fuente(peso, tam); L = [_trozos(l, col, ac) for l in t.split("\n")]; an = [sum(f.getlength(s) for s, _ in l) for l in L]; w = int(max(an))+tam; lh = int(tam*inter); h = lh*len(L)+int(tam*.6); im = Image.new("RGBA", (w, h)); base = Image.new("RGBA", (w, h)); 
    from PIL import ImageFilter
    for capa in (0, 1):
        dr = ImageDraw.Draw(base if capa == 0 else im)
        for j, l in enumerate(L):
            x = tam/2+(0 if al == "l" else (max(an)-an[j])/(2 if al == "c" else 1)); y = tam*.2+j*lh
            for s, c in l:
                dr.text((x, y+(tam*.035 if capa == 0 else 0)), s, font=f, fill=(0, 0, 0, 190) if capa == 0 else hexs(c)); x += f.getlength(s)
    out = base.filter(ImageFilter.GaussianBlur(max(3, tam*.09))); out.alpha_composite(im); return out
def letra(e, t, x, y, tam, col=BLANCO, a=1., al="c", peso="Black", ac=AMBAR, esc=1., g=0, inter=1.12, tacha=0.):
    if a <= .003: return
    k = ("t", t, tam, col, ac, peso, al, inter); f = fuente(peso, tam); w = max(sum(f.getlength(s) for s, _ in _trozos(l, col, ac)) for l in t.split("\n")); n = t.count("\n")+1
    X = x if al == "c" else x+w/2 if al == "l" else x-w/2; e.sprite(k, lambda: img_texto(t, tam, col, ac, peso, al, inter, 0), X, y+tam*.1, a, esc, g)
    if tacha > 0: barra(e, X-w/2+w*tacha/2, y+tam*.04, (w+20)*tacha, max(5, tam*.1), ROJO, a, 3)
    return w
def _panel(w, h, col, r, borde):
    s = 2; im = Image.new("RGBA", (w*s, h*s)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w*s-1, h*s-1), r*s, fill=hexs(col)); 
    if borde: d.rounded_rectangle((s, s, w*s-1-s, h*s-1-s), r*s, outline=hexs(borde), width=3*s)
    return im
def barra(e, x, y, w, h, col, a=1., r=8, borde=None, g=0):
    w, h = int(w), int(h)
    if w < 2 or h < 2 or a <= .003: return
    e.sprite(("p", w, h, col, r, borde), lambda: _panel(w, h, col, min(r, w//2, h//2), borde), x, y, a, 1, g, 2)
def velo(e, a, col="#07080D"): e.sprite(("v", col), lambda: Image.new("RGBA", (8, 8), hexs(col)), 960, 540, a, 240)
def _grad(lado):
    x = np.linspace(1, 0, 256)**1.4 if lado == "l" else np.linspace(0, 1, 256)**1.4; a = np.zeros((4, 256, 4), 'u1'); a[..., :3] = (7, 8, 13); a[..., 3] = x*255; return Image.fromarray(a)
def sombra_lado(e, lado, a=.8, w=1100): e.hud.append(dict(k=("g", lado, w), f=lambda: _grad(lado).resize((w, 1080)), x=w/2 if lado == "l" else 1920-w/2, y=540, a=a, esc=1, g=0, ss=1, cl=(0, 0, 1, 1)))
def tarjetas(e, t, items, x, y0, paso=132, w=760, num=True, col=ROJO, ini=1, h=108, tam=38):
    """items: [(segundo en que aparece, texto)]. La última que apareció queda resaltada."""
    vivos = [i for i, (s, _) in enumerate(items) if t >= s]
    for i, (s, tx) in enumerate(items):
        u = sale(t, s, .4)
        if u <= 0: continue
        act = i == vivos[-1]; dx = (1-u)*90; y = y0+i*paso; barra(e, x+w/2+dx, y, w, h, "#1A2030" if act else "#141824", u*(.96 if act else .82), 18, col if act else "#2C3448")
        if num: barra(e, x+58+dx, y, 62, 62, col if act else "#39425A", u, 31); letra(e, str(i+ini), x+58+dx, y-2, 40, a=u, peso="Black")
        letra(e, tx, x+(112 if num else 40)+dx, y-2, tam, BLANCO if act else "#C9D0DE", u, "l", "Bold", inter=1.16)
def cifra(n, dec=0): return f"{n:,.{dec}f}"
# ---------- texto 3D ----------
_G = {}
def abre_letras(ruta): z = np.load(ruta); _G.update({k: z[k] for k in z.files})
def malla_texto(t, col, emi=0, al="c", met=0):
    M = Malla(); x = 0; P = []
    for c in t:
        if c == " ": x += .28; continue
        g = _G[f"g{ord(c)}"].reshape(-1, 3).astype('f8'); P.append(g+np.array([x, 0, 0])); x += float(_G[f"a{ord(c)}"])
    P = np.concatenate(P); P[:, 0] -= {"c": x/2, "l": 0, "r": x}[al]; P[:, 2] -= .36
    M.tri(P[:, :], col, emi=emi, met=met); return M
def ancho3(t): return sum(.28 if c == " " else float(_G[f"a{ord(c)}"]) for c in t)
def texto3(e, t, p, tam, col=BLANCO, emi=.35, rz=0, al="c", rx=0, alfa=1., M=None, som=True): e.pon(("t3", t, col, emi, al), lambda: malla_texto(t, col, emi, al), (np.eye(4) if M is None else M)@T(*p)@Rz(rz)@Rx(rx)@Es(tam), alfa=alfa, som=som)
# ---------- utilería ----------
def P(e, nombre, M=np.eye(4), **k):
    f = PIEZAS[nombre]; e.pon(("pz", nombre), f, M, **k)
PIEZAS = {}
def pieza(f): PIEZAS[f.__name__] = lambda: f(Malla()) or None; g = PIEZAS[f.__name__]; PIEZAS[f.__name__] = lambda: _haz(f); return f
def _haz(f): m = Malla(); f(m); return m
def cubo(e, p, tam, col, emi=0, met=0, M=None, **k): e.pon(("cubo", col, emi, met), lambda: Malla().caja((0, 0, .5), (1, 1, 1), col, emi=emi, met=met), (np.eye(4) if M is None else M)@T(*p)@Es(tam), **k)
def bola(e, p, r, col, emi=0, met=0, esc=(1, 1, 1), **k): e.pon(("bola", col, emi, met), lambda: Malla().ico((0, 0, 0), 1, col, sub=2, emi=emi, met=met), T(*p)@Es((r*esc[0], r*esc[1], r*esc[2])), **k)
def cilindro(e, p, r, h, col, emi=0, met=0, M=None, v=36, **k): e.pon(("cili", col, emi, met, v), lambda: Malla().cil((0, 0, .5), 1, 1, col, v=v, emi=emi, met=met), (np.eye(4) if M is None else M)@T(*p)@Es((r, r, h)), **k)
@pieza
def moneda(m): m.cil((0, 0, 0), .15, .035, "#E0A93B", v=22, met=.6, emi=.15); m.cil((0, 0, 0), .115, .042, "#F6CC62", v=22, met=.6, emi=.2); m.caja((0, 0, 0), (.03, .1, .05), "#B9812A"); m.caja((0, 0, 0), (.075, .025, .05), "#B9812A")
@pieza
def billete(m): m.caja((0, 0, 0), (.36, .16, .012), "#5FA777"); m.caja((0, 0, .002), (.32, .125, .012), "#8CCB9B"); m.cil((0, 0, .005), .042, .012, "#3E7D57", v=14)
def _rueda(m, x, y, r=.31):
    R = Rx(90); m.cil((x, y, r), r, .2, "#15161B", v=20, rot=R); m.cil((x, y, r), r*.66, .215, "#C9CDD6", v=20, rot=R, met=.6); m.cil((x, y, r), r*.52, .225, "#4B4F5C", v=20, rot=R)
    for i in range(5): a = 72*i; m.caja((x+r*.3*math.cos(rad(a)), y, r+r*.3*math.sin(rad(a))), (r*.6, .23, .045), "#C9CDD6", rot=Ry(-a), met=.6)
def _perfil(m, sec, col, **k):
    """sec: [(x, ancho, z_abajo, z_arriba, ancho_arriba)] de atrás hacia adelante."""
    for (x0, w0, a0, b0, t0), (x1, w1, a1, b1, t1) in zip(sec, sec[1:]):
        A = [(x0, -w0, a0), (x0, w0, a0), (x0, t0, b0), (x0, -t0, b0)]; B = [(x1, -w1, a1), (x1, w1, a1), (x1, t1, b1), (x1, -t1, b1)]
        for i in range(4): j = (i+1) % 4; q = [A[i], B[i], B[j], A[j]]; m.poli(q[::-1], col, **k)
    for S, inv in ((sec[0], 0), (sec[-1], 1)): x, w, a, b, t = S; q = [(x, -w, a), (x, -t, b), (x, t, b), (x, w, a)]; m.poli(q[::-1] if inv else q, col, **k)
@pieza
def deportivo(m):
    """Convertible amarillo. Frente hacia +X, 4 m de largo."""
    c, o = "#F2B72E", "#D9982A"; _perfil(m, [(-2.0, .78, .32, .72, .70), (-1.75, .9, .24, .86, .8), (-1.0, .93, .2, .88, .82), (-.95, .93, .2, .62, .86), (.62, .93, .2, .62, .86), (.67, .93, .2, .84, .8), (1.3, .92, .2, .72, .78), (1.85, .86, .24, .56, .72), (2.08, .74, .3, .46, .66)], c, met=.25)
    for s in (-1, 1): m.caja((-.16, s*.87, .7), (1.62, .1, .34), c, met=.25); m.caja((-.1, s*.935, .36), (2.1, .03, .12), o); m.caja((1.98, s*.52, .5), (.12, .3, .09), "#FFF6DA", emi=2.4, rot=Ry(18)); m.caja((-1.99, s*.52, .64), (.06, .36, .08), "#FF3B36", emi=2.0); m.caja((.5, s*1.02, .92), (.12, .16, .1), c); [_rueda(m, x, s*.84) for x in (-1.28, 1.28)]
    m.caja((-.2, 0, .36), (1.6, 1.62, .06), "#2A2C35"); m.caja((2.06, 0, .36), (.06, 1.0, .1), "#1B1C23"); m.caja((-2.0, 0, .42), (.06, 1.1, .14), "#1B1C23"); m.caja((-1.86, 0, .98), (.3, 1.6, .035), o); [m.caja((-1.86, s*.6, .9), (.08, .05, .16), o) for s in (-1, 1)]
    for s in (-1, 1): m.caja((-.42, s*.4, .52), (.5, .5, .16), "#8C2F2B"); m.caja((-.72, s*.4, .84), (.14, .5, .62), "#8C2F2B", rot=Ry(-12)); m.caja((-.8, s*.4, 1.16), (.1, .26, .14), "#8C2F2B", rot=Ry(-12)); m.tubo((.66, s*.78, .8), (.34, s*.7, 1.18), .025, "#1B1C23")
    m.tubo((.34, -.7, 1.18), (.34, .7, 1.18), .025, "#1B1C23"); m.caja((.5, 0, .74), (.22, 1.5, .2), "#1B1C23"); m.cil((.28, .4, .84), .16, .03, "#1B1C23", v=18, rot=Ry(-68)); m.cil((.28, .4, .84), .12, .035, "#4B4F5C", v=18, rot=Ry(-68))
@pieza
def parabrisas(m): m.poli([(.66, -.76, .8), (.66, .76, .8), (.34, .69, 1.17), (.34, -.69, 1.17)], "#CFE6F2"); m.poli([(.66, -.76, .8), (.66, .76, .8), (.34, .69, 1.17), (.34, -.69, 1.17)][::-1], "#CFE6F2")
def _sedan(c):
    def f(m):
        _perfil(m, [(-2.0, .74, .3, .78, .7), (-1.8, .86, .24, .84, .78), (1.4, .86, .22, .82, .78), (1.95, .8, .26, .66, .7), (2.02, .7, .32, .56, .66)], c, met=.15); _perfil(m, [(-1.55, .76, .82, .84, .76), (-1.1, .76, .82, 1.34, .62), (.25, .76, .82, 1.36, .62), (.95, .76, .82, .84, .76)], "#26303F", met=.3); m.caja((-.42, 0, 1.36), (1.36, 1.24, .05), c)
        for s in (-1, 1): m.caja((1.96, s*.5, .6), (.1, .28, .1), "#FFF6DA", emi=2.2); m.caja((-1.99, s*.5, .68), (.06, .3, .1), "#FF3B36", emi=1.6); [_rueda(m, x, s*.78, .29) for x in (-1.2, 1.2)]
    return f
for _n, _c in (("sedan_a", "#B9C4CF"), ("sedan_b", "#6D8FA8"), ("sedan_c", "#A84B44"), ("sedan_d", "#E9E4D8")): PIEZAS[_n] = (lambda f: lambda: _haz(f))(_sedan(_c))
@pieza
def telefono(m): m.caja((0, 0, 0), (.5, .06, 1.0), "#1B1C23", met=.3); m.caja((0, -.032, 0), (.45, .01, .92), "#3C7BD9", emi=.9); m.caja((0, -.039, .2), (.36, .006, .3), "#FFD27A", emi=1); [m.caja((x, -.039, z), (.1, .006, .1), c, emi=1) for x, z, c in ((-.13, -.12, "#FF6B5E"), (0, -.12, "#7BE0A8"), (.13, -.12, "#FFFFFF"), (-.13, -.27, "#FFFFFF"), (0, -.27, "#C58CFF"), (.13, -.27, "#FF9F4A"))]; m.cil((.13, .035, .36), .06, .03, "#4B4F5C", rot=Rx(90))
@pieza
def edificio(m):
    m.caja((0, 0, .6), (.6, .5, 1.2), "#E3CFA0"); m.caja((0, 0, 1.23), (.66, .56, .06), "#C9684A")
    for i in range(3):
        for j in range(4): m.caja((-.18+i*.18, -.255, .22+j*.26), (.11, .02, .15), "#FFD48A" if (i+j) % 3 else "#5E8FB8", emi=.9)
@pieza
def copa(m): m.cil((0, 0, .02), .16, .03, "#DDE6EE", v=20); m.cil((0, 0, .2), .02, .36, "#DDE6EE"); m.cil((0, 0, .52), .02, .3, "#DDE6EE", v=20, r2=.27); m.cil((0, 0, .56), .1, .2, "#FF6B5E", v=20, r2=.24, emi=.5); m.tubo((.05, 0, .5), (.24, 0, .9), .014, "#FFFFFF"); m.ico((.2, 0, .72), .07, "#E9433B")
@pieza
def tarjeta(m): m.caja((0, 0, 0), (1.7, .05, 1.06), "#B8262C", met=.25); m.caja((0, -.028, -.02), (1.7, .004, .3), "#D8383C", met=.25); m.caja((-.55, -.032, .16), (.26, .012, .2), "#E9C46A", met=.6, emi=.2); [m.caja((-.6+i*.4, -.032, -.12), (.3, .01, .07), "#F6E3E0", emi=.4) for i in range(4)]; [m.caja((.5+i*.1, -.032, -.4+i*.04), (.06, .012, .1+i*.08), "#FFE0A6", emi=.4) for i in range(3)]; m.caja((0, .028, .3), (1.7, .006, .2), "#15161B")
@pieza
def silla_ruedas(m):
    c, n = "#7B5233", "#3A2A20"; m.caja((0, .02, .5), (.5, .46, .05), c); m.caja((0, .27, .78), (.5, .04, .5), c); [m.caja((s*.27, .0, .7), (.04, .42, .04), n) for s in (-1, 1)]; m.caja((0, -.42, .12), (.4, .16, .03), n); [m.tubo((s*.15, -.2, .48), (s*.15, -.4, .13), .015, n) for s in (-1, 1)]; [m.tubo((s*.22, .29, 1.0), (s*.22, .42, 1.02), .018, n) for s in (-1, 1)]
    for s in (-1, 1):
        m.cil((s*.31, .1, .36), .06, .04, "#C9A24B", v=10, rot=Ry(90)); m.cil((s*.2, -.33, .09), .09, .03, n, v=12, rot=Ry(90))
        for i in range(16):
            a = i*math.pi/8; b = a+math.pi/8; m.tubo((s*.31, .1+.34*math.cos(a), .36+.34*math.sin(a)), (s*.31, .1+.34*math.cos(b), .36+.34*math.sin(b)), .022, n, v=6)
            if i % 2: m.tubo((s*.31, .1, .36), (s*.31, .1+.34*math.cos(a), .36+.34*math.sin(a)), .008, "#C9A24B", v=4)
@pieza
def llave(m): c = "#C9CDD6"; m.tubo((0, .9, 0), (0, -.1, 0), .13, c, v=16, met=.6); m.tubo((0, -.1, .02), (0, -.1, -.34), .13, c, v=16, met=.6); m.ico((0, -.1, 0), .145, c, met=.6); m.cil((0, -.1, -.36), .16, .08, c, v=16, met=.6); m.tubo((0, .25, .1), (0, .25, .34), .05, c, met=.6)
@pieza
def valvula(m): m.tubo((-.26, 0, 0), (.26, 0, 0), .05, "#C73B35"); m.tubo((0, -.26, 0), (0, .26, 0), .05, "#C73B35"); m.cil((0, 0, 0), .09, .1, "#C73B35"); [m.ico(p, .07, "#C73B35") for p in ((-.26, 0, 0), (.26, 0, 0), (0, -.26, 0), (0, .26, 0))]
@pieza
def balde(m):
    n = 28; c, d = "#7F8FA6", "#5F6E86"
    for i in range(n):
        a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; p = lambda u, r, z: (r*math.cos(u), r*math.sin(u), z)
        m.poli([p(a, .62, 0), p(b, .62, 0), p(b, .84, 1.25), p(a, .84, 1.25)], c, met=.35); m.poli([p(b, .56, .06), p(a, .56, .06), p(a, .78, 1.25), p(b, .78, 1.25)], d); m.poli([p(a, .84, 1.25), p(b, .84, 1.25), p(b, .78, 1.25), p(a, .78, 1.25)], "#A9B6C8", met=.4); m.tubo(p(a, .85, 1.25), p(b, .85, 1.25), .03, "#A9B6C8", met=.4); m.tubo(p(a, .705, .45), p(b, .705, .45), .014, "#A9B6C8", met=.4)
    m.cil((0, 0, .04), .6, .05, d, v=n)
    for a, z in HUECOS: r = .62+.22*z/1.25+.004; q = V(math.cos(a), math.sin(a), 0); M = np.eye(4); M[:3, :3] = rot_ab(V(0, 0, 1), nor(q+V(0, 0, -.17))); m.cil(q*r+V(0, 0, z), .06, .02, "#10131C", v=14, rot=M)
HUECOS = [(-1.95, .28), (-1.2, .5), (-1.62, .82), (-.65, .24), (-2.55, .62)]
@pieza
def colchon(m):
    for i, c in enumerate(("#E9E4D8", "#DAD2C0")): m.caja((0, 0, .16+i*.3), (2.6, 1.7, .26), c); m.caja((0, 0, .16+i*.3), (2.66, 1.76, .06), LEO)
    for x in range(-3, 4):
        for y in range(-2, 3): m.cil((x*.36, y*.34, .595), .03, .02, LEO, v=8)
@pieza
def muela(m): c = "#F7F3EA"; m.ico((0, 0, .3), .3, c, (1.1, .85, .9)); m.ico((-.15, 0, .48), .15, c); m.ico((.15, 0, .48), .15, c); [m.cil((s*.15, 0, .02), .05, .4, c, r2=.13, v=8) for s in (-1, 1)]; m.tubo((.02, -.26, .55), (.1, -.27, .38), .02, "#6B3B2A"); m.tubo((.1, -.27, .38), (.03, -.28, .25), .02, "#6B3B2A")
@pieza
def goma(m):
    n = 22; 
    for i in range(n): a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; p = lambda u, r: (r*math.cos(u), 0, r*math.sin(u)); m.tubo(p(a, .33), p(b, .33), .13, "#1D1E25", v=10)
    m.cil((0, 0, 0), .2, .12, "#B9C0CC", v=18, rot=Rx(90), met=.5); m.tubo((.22, -.13, .3), (.3, -.3, .42), .02, "#C9CDD6", met=.5); m.cil((.31, -.31, .43), .05, .02, "#C9CDD6", rot=rot4((.08, -.17, .12)))
def rot4(d): M = np.eye(4); M[:3, :3] = rot_ab(V(0, 0, 1), V(*d)); return M
@pieza
def sobre_(m): m.caja((0, 0, 0), (.42, .26, .014), "#F6F1E4"); m.poli([(-.21, .13, .009), (0, -.02, .011), (.21, .13, .009)][::-1], "#E3D9C3"); m.caja((-.1, -.07, .009), (.14, .02, .003), "#C73B35"); m.caja((-.11, -.1, .009), (.1, .01, .003), "#9AA0AE")
@pieza
def papel(m): m.caja((0, 0, 0), (.22, .3, .006), "#FBF8F0"); m.caja((-.03, .11, .004), (.12, .03, .003), "#C73B35"); [m.caja((-.01, .05-i*.032, .004), (.17-.03*(i % 3), .009, .003), "#9AA0AE") for i in range(6)]
@pieza
def taza(m): m.cil((0, 0, .05), .042, .1, "#E9433B", v=16, r2=.048); m.cil((0, 0, .098), .042, .006, "#4A2A1A", v=16); m.tubo((.045, 0, .075), (.08, 0, .06), .009, "#E9433B"); m.tubo((.08, 0, .06), (.045, 0, .025), .009, "#E9433B")
@pieza
def cinta(m):
    m.caja((0, 0, .12), (.95, 2.3, .16), "#2A2E3B", met=.3); m.caja((0, 0, .21), (.76, 2.1, .02), "#15161B")
    for s in (-1, 1): m.caja((s*.43, 0, .23), (.08, 2.3, .05), "#8A93A6", met=.4); m.tubo((s*.43, -.95, .2), (s*.43, -1.05, 1.15), .035, "#8A93A6", met=.4); m.tubo((s*.43, -1.05, 1.15), (s*.43, -.45, 1.05), .03, "#1B1C23")
    m.caja((0, -1.08, 1.18), (.95, .08, .3), "#2A2E3B", rot=Rx(-18)); m.caja((0, -1.03, 1.2), (.7, .03, .18), "#7BE0A8", rot=Rx(-18), emi=.8)
@pieza
def trofeo(m): c = "#E9B949"; m.caja((0, 0, .06), (.3, .3, .12), "#4A2A1A"); m.cil((0, 0, .2), .04, .2, c, met=.7); m.cil((0, 0, .45), .07, .34, c, v=20, r2=.21, met=.7, emi=.2); [m.tubo((s*.2, 0, .56), (s*.3, 0, .48), .02, c) or m.tubo((s*.3, 0, .48), (s*.12, 0, .34), .02, c) for s in (-1, 1)]
@pieza
def billetera(m): m.caja((0, .05, 0), (1.9, .05, 1.1), "#5A3322"); m.caja((0, -.09, -.12), (1.9, .05, .86), "#6E4029"); [m.caja((s*.925, -.02, -.1), (.05, .18, .9), "#4A2A1A") for s in (-1, 1)]; m.caja((0, -.02, -.53), (1.9, .18, .05), "#4A2A1A"); [m.caja((x, -.118, .27), (.09, .004, .02), "#E9C46A") for x in np.linspace(-.85, .85, 12)]
@pieza
def laptop(m): m.caja((0, 0, .02), (.9, .6, .04), "#B9C0CC", met=.4); m.caja((0, -.02, .042), (.78, .32, .006), "#2A2E3B"); m.caja((0, .33, .33), (.9, .035, .6), "#B9C0CC", rot=Rx(-12), met=.4); m.caja((0, .308, .33), (.82, .02, .52), "#122033", rot=Rx(-12), emi=.6); [m.caja((-.24+i*.05*(i % 3), .29-.012*i*.6, .5-i*.07), (.26-.04*(i % 3), .01, .026), c, rot=Rx(-12), emi=1.4) for i, c in enumerate(("#7BE0A8", "#FFD27A", "#7FB6E8", "#FF8A7A", "#7BE0A8"))]
@pieza
def apreton(m): m.caja((0, 0, .26), (.86, .6, .08), "#8F5F3C"); m.caja((-.0, -.05, .33), (.34, .44, .02), "#FBF8F0"); [m.caja((-.0, .08-i*.05, .343), (.24, .012, .004), "#9AA0AE") for i in range(4)]; m.tubo((.12, -.2, .36), (.3, -.12, .6), .02, LEO); [m.tubo((x, y, 0), (x, y, .24), .035, "#6E4029") for x in (-.36, .36) for y in (-.24, .24)]
@pieza
def engranes(m):
    for (x, z, r, c) in ((-.2, .4, .26, "#B9C0CC"), (.22, .62, .2, "#FFC24B")): m.cil((x, 0, z), r, .12, c, v=20, rot=Rx(90), met=.4); [m.caja((x+math.cos(a)*r, 0, z+math.sin(a)*r), (.1, .12, .09), c, rot=Ry(-math.degrees(a)), met=.4) for a in np.arange(10)*math.pi/5]; m.cil((x, -.005, z), r*.35, .13, "#2A2E3B", v=14, rot=Rx(90))
@pieza
def barritas(m): [m.caja((-.27+i*.18, 0, .06+h/2), (.13, .2, h), c, emi=.3) for i, (h, c) in enumerate(((.25, "#3D8FD1"), (.42, "#3D8FD1"), (.36, "#3D8FD1"), (.68, "#4CC38A")))]; m.caja((0, 0, .03), (.8, .34, .05), "#4B5672")
@pieza
def herram(m): R = Ry(28); m.caja((-.1, 0, .42), (.09, .06, .7), "#B9C0CC", rot=R, met=.6); m.cil((.09, 0, .78), .13, .07, "#B9C0CC", v=6, rot=Rx(90), met=.6); m.cil((-.28, 0, .1), .11, .07, "#B9C0CC", v=12, rot=Rx(90), met=.6); R = Ry(-30); m.caja((.12, -.08, .3), (.09, .09, .34), "#C73B35", rot=R); m.caja((-.06, -.08, .62), (.035, .035, .4), "#DDE3EA", rot=R, met=.6)
@pieza
def candado(m): m.caja((0, 0, 0), (.34, .16, .28), "#E9B949", met=.5); [m.tubo((.11*math.cos(a), 0, .15+.12*math.sin(a)), (.11*math.cos(b), 0, .15+.12*math.sin(b)), .028, "#C9CDD6", met=.6) for a, b in [(math.pi*i/8, math.pi*(i+1)/8) for i in range(8)]]; m.cil((0, -.085, .0), .04, .02, "#4A2A1A", v=12, rot=Rx(90))
@pieza
def alcancia(m): c = "#EFA0A6"; m.ico((0, 0, .36), .32, c, (1.25, .95, .95), sub=2); m.cil((.4, 0, .34), .1, .1, "#E58A92", v=12, rot=Ry(90)); [m.cil((x, y, .08), .06, .18, "#E58A92", v=8) for x in (-.2, .2) for y in (-.14, .14)]; [m.cil((.2, s*.16, .66), .07, .13, "#E58A92", v=4, r2=.01) for s in (-1, 1)]; [m.ico((.33, s*.15, .46), .025, "#1B1C23") for s in (-1, 1)]; m.caja((-.02, 0, .67), (.2, .04, .02), "#5A2C30")
@pieza
def planta(m): m.cil((0, 0, .14), .13, .28, "#D9644A", v=14, r2=.19); m.cil((0, 0, .27), .17, .02, "#5A3A2A", v=14)
@pieza
def hoja(m): m.tubo((0, 0, 0), (0, 0, .2), .014, "#3E9E54"); m.poli([(0, 0, .16), (.14, .05, .24), (.3, 0, .3), (.14, -.05, .22)], "#5CC070"); m.poli([(0, 0, .16), (.14, .05, .24), (.3, 0, .3), (.14, -.05, .22)][::-1], "#4CAF62")
@pieza
def lote(m):
    m.caja((0, 0, .1), (2.4, 1.8, .2), "#A87B50"); m.caja((0, 0, .21), (2.4, 1.8, .03), "#7DB35A")
@pieza
def lote_esq(m): m.caja((0, 0, .1), (.8, .7, .2), "#A87B50"); m.caja((0, 0, .21), (.8, .7, .03), "#8CC468")
@pieza
def casita(m): m.caja((0, 0, .3), (.8, .6, .6), "#F1E4CC"); m.poli([(-.46, -.36, .58), (.46, -.36, .58), (.46, 0, .95), (-.46, 0, .95)], "#C9684A"); m.poli([(.46, .36, .58), (-.46, .36, .58), (-.46, 0, .95), (.46, 0, .95)], "#B85B3E"); [m.poli([(s*.4, -.3, .6), (s*.4, .3, .6), (s*.4, 0, .9)][::s], "#F1E4CC") for s in (-1, 1)]; m.caja((.0, -.305, .2), (.17, .02, .4), "#7B4A35"); [m.caja((x, -.305, .36), (.17, .02, .17), "#7FB6E8", emi=.3) for x in (-.25, .25)]
@pieza
def zinc(m):
    for i in range(18): x = -1.9+i*.224; m.caja((x, 0, 2.05+(i % 2)*.03), (.2, 2.4, .03), "#A9A59A" if i % 3 else "#A06A4A", rot=Rx(7), met=.2)
    [m.tubo((x, y, 0), (x, y, 2.0+y*.12), .05, "#7B5A3C") for x in (-1.8, 1.8) for y in (-1, 1)]; m.caja((0, 1.0, 1.0), (3.6, .05, 2.0), "#9A7450"); [m.caja((x, .97, 1.0), (.03, .02, 2.0), "#7B5A3C") for x in np.linspace(-1.6, 1.6, 9)]; m.caja((.9, .96, .9), (.8, .03, 1.8), "#5F432C")
@pieza
def monito(m): m.cil((0, 0, .2), .11, .4, "#E8ECF4", v=8, r2=.09); m.ico((0, 0, .53), .1, "#E8ECF4")
@pieza
def monito_off(m): m.cil((0, 0, .2), .11, .4, "#7A2A30", v=8, r2=.09); m.ico((0, 0, .53), .1, "#7A2A30")
@pieza
def monito_on(m): m.cil((0, 0, .2), .11, .4, "#4CC38A", v=8, r2=.09, emi=1.2); m.ico((0, 0, .53), .1, "#4CC38A", emi=1.2)
@pieza
def mochila(m): m.caja((0, .2, 1.22), (.34, .18, .44), "#C9574A"); m.caja((0, .31, 1.12), (.26, .06, .2), "#B0473B"); [m.caja((s*.14, -.0, 1.3), (.05, .3, .3), "#8F382E") for s in (-1, 1)]
@pieza
def cartel(m): m.caja((0, 0, 0), (1.0, .05, .62), "#F6F1E4"); m.tubo((0, .03, -.3), (0, .03, -1.1), .03, "#A9713F")
@pieza
def silla_(m): c = "#7B5A3C"; m.caja((0, 0, .44), (.46, .46, .05), c); m.caja((0, .22, .82), (.46, .05, .5), c); [m.caja((x, y, .22), (.05, .05, .44), c) for x in (-.19, .19) for y in (-.19, .19)]
@pieza
def reja(m): pass
# ---------- elenco ----------
hd = HI["head"]; ch = HI["chest"]
def _ojos(m, c="#1B1412", dy=0): [m.caja((s*.045, -.122+dy, 1.63), (.026, .014, .032), c, h=hd) for s in (-1, 1)]
def _cejas(m, c, a=0): [m.caja((s*.046, -.121, 1.668), (.05, .014, .011), c, rot=Ry(s*a), h=hd) for s in (-1, 1)]
def _pelo_corto(m, c, z=1.69, fr=.0): m.ico((0, .022, z), .146, c, (1.0, 1.0, .86), h=hd); m.caja((0, -.088+fr, 1.752), (.2, .08, .05), c, rot=Rx(12), h=hd); [m.caja((s*.125, .01, 1.645), (.022, .1, .1), c, h=hd) for s in (-1, 1)]
def x_bruno(m):
    c = "#2A1A14"; _pelo_corto(m, c, 1.685); [m.caja((x, -.055, 1.80+.012*(1-abs(x)*8)), (.075, .19, .075), c, rot=Rx(16)@Rz(x*60), h=hd) for x in (-.07, 0, .07)]; _ojos(m); _cejas(m, c, 8)
    m.caja((0, -.134, 1.255), (.05, .014, .05), "#F2C14E", h=ch, met=.7); [m.caja((s*.045, -.137, 1.315), (.013, .012, .13), "#F2C14E", rot=Ry(s*32), h=ch, met=.7) for s in (-1, 1)]
def x_leo(m):
    c = "#17110E"; _pelo_corto(m, c, 1.68, .012); _ojos(m); _cejas(m, c, -4); m.caja((0, -.118, 1.515), (.055, .03, .03), c, h=hd); m.caja((.1, -.141, 1.27), (.08, .012, .07), "#2F6FA3", h=ch)
def x_guru(m):
    c = "#D9B25F"; _pelo_corto(m, c, 1.685); m.caja((0, .1, 1.7), (.24, .12, .14), c, h=hd); m.caja((0, -.13, 1.632), (.21, .02, .05), "#101116", h=hd, met=.4); m.caja((0, -.121, 1.508), (.062, .022, .034), "#8A6A2B", h=hd); m.caja((0, -.128, 1.566), (.09, .012, .012), "#8A6A2B", h=hd); m.caja((0, -.134, 1.24), (.07, .016, .07), "#F2C14E", h=ch, met=.7, emi=.3); [m.caja((s*.05, -.137, 1.315), (.018, .012, .14), "#F2C14E", rot=Ry(s*32), h=ch, met=.7) for s in (-1, 1)]; m.caja((.4, -.01, .86), (.1, .1, .04), "#F2C14E", h=HI["hand.L"], met=.7)
def x_ana(m): c = "#5A2E1E"; m.ico((0, .03, 1.69), .155, c, (1.0, 1.0, .9), h=hd); m.caja((0, .1, 1.53), (.27, .1, .32), c, h=hd); [m.caja((s*.13, .03, 1.56), (.035, .15, .26), c, h=hd) for s in (-1, 1)]; m.caja((-.03, -.1, 1.735), (.2, .06, .05), c, rot=Ry(-14), h=hd); _ojos(m); _cejas(m, c, -3)
def x_doc(m): x_ana(m); [m.tubo((s*.07, -.14, 1.4), (s*.05, -.15, 1.2), .012, "#3D8FD1", h=ch) for s in (-1, 1)]; m.cil((0, -.155, 1.17), .03, .02, "#C9CDD6", rot=Rx(90), h=ch)
def x_ing(m): _ojos(m); _cejas(m, "#3A2418"); m.ico((0, .01, 1.71), .165, "#F2B72E", (1, 1.05, .8), h=hd); m.cil((0, -.03, 1.70), .185, .02, "#F2B72E", v=18, h=hd); [m.caja((s*.09, -.142, 1.2), (.05, .012, .4), "#F5F0A0", h=ch, emi=.3) for s in (-1, 1)]
def x_abo(m): _pelo_corto(m, "#4A4640"); _ojos(m); _cejas(m, "#4A4640"); m.caja((0, -.15, 1.2), (.05, .012, .34), "#9E2A2F", h=ch); [m.cil((s*.047, -.13, 1.63), .032, .01, "#1B1C23", rot=Rx(90), v=12, h=hd) for s in (-1, 1)]
def x_papa(m): _pelo_corto(m, "#A9A59C"); _ojos(m); _cejas(m, "#A9A59C"); m.cil((0, .0, 1.735), .24, .02, "#D9C08A", v=18, h=hd); m.cil((0, .0, 1.79), .14, .11, "#D9C08A", v=16, r2=.12, h=hd); m.cil((0, 0, 1.755), .145, .03, "#7B4A35", v=16, h=hd); m.caja((0, -.13, 1.565), (.1, .02, .022), "#A9A59C", h=hd)
def x_mama(m): m.ico((0, .03, 1.69), .152, "#8C8780", (1, 1, .9), h=hd); m.ico((0, .13, 1.77), .08, "#8C8780", h=hd); _ojos(m); _cejas(m, "#8C8780", -3)
def x_chico(m): _pelo_corto(m, "#3A2418"); _ojos(m); _cejas(m, "#3A2418", -5)
def x_traje(m): _pelo_corto(m, "#1B1C23"); m.caja((0, -.13, 1.632), (.2, .02, .045), "#101116", h=hd); m.caja((0, -.15, 1.2), (.05, .012, .34), "#B8262C", h=ch)
def x_johnny(m):
    c, g = "#E9CF86", "#6FA8DC"; _ojos(m, "#2F6FA3"); _cejas(m, "#C9A95C"); m.cil((0, .01, 1.735), .158, .1, g, v=14, r2=.15, h=hd); m.ico((0, .02, 1.78), .15, g, (1, 1.02, .62), h=hd); m.cil((0, .01, 1.692), .164, .03, "#F3EFE6", v=14, h=hd)
    [m.caja((s*.03, -.15, 1.75), (.014, .02, .06), "#F0B9C8", rot=Ry(s*10), h=hd, emi=.2) for s in (-1, 1)]; m.caja((0, -.15, 1.775), (.05, .02, .014), "#F0B9C8", h=hd, emi=.2); [m.caja((s*.135, .02, 1.58), (.035, .15, .22), c, rot=Ry(-s*8), h=hd) for s in (-1, 1)]; m.caja((0, .12, 1.57), (.25, .06, .24), c, h=hd)
    [m.caja((x, -.135, z), (.045, .012, .045), "#F6D75B", rot=Ry(45), h=ch, emi=.2) for x, z in ((-.07, 1.3), (.07, 1.3), (0, 1.2))]
def x_gyro(m):
    c, g = "#E8C95E", "#8A5A3C"; _ojos(m, "#3E8F6A"); _cejas(m, "#B9983C"); m.cil((0, 0, 1.72), .29, .025, g, v=18, h=hd); m.cil((0, 0, 1.79), .165, .13, g, v=16, r2=.13, h=hd); m.cil((0, 0, 1.745), .17, .035, "#D9B25F", v=16, h=hd); [m.caja((s*.06, -.165, 1.775), (.07, .02, .04), "#2E2320", h=hd) for s in (-1, 1)]
    [m.caja((s*.13, .03, 1.46), (.05, .14, .46), c, rot=Ry(-s*5), h=hd) for s in (-1, 1)]; m.caja((0, .13, 1.42), (.28, .07, .55), c, h=hd); [m.caja((x, -.122, 1.508), (.016, .02, .05), "#B9983C", h=hd) for x in (-.05, 0, .05)]; m.caja((0, -.128, 1.558), (.06, .012, .012), "#5FAE7B", h=hd)
    m.caja((0, .02, 1.36), (.42, .3, .07), "#C9A3C4", h=ch); m.cil((.13, -.12, 1.02), .05, .05, "#4FA36A", v=12, rot=Rx(90), h=HI["hips"], met=.5); m.cil((-.13, -.12, 1.02), .05, .05, "#4FA36A", v=12, rot=Rx(90), h=HI["hips"], met=.5)
ELENCO = dict(
    bruno=(dict(skin="#D9A07A", hair="#2A1A14", red=BRU, red2="#BF6322", black="#F4EFE6", manga=BRU, pants="#2F3B55", boot="#F1EDE4", grey="#D9A441"), x_bruno),
    leo=(dict(skin="#8F5F40", hair="#17110E", red=LEO, red2="#2F74AE", black="#E4EAEE", pants="#454B5C", boot="#5A3A2A", grey="#C9CDD6"), x_leo),
    guru=(dict(skin="#E8B48C", red="#F4F1EA", red2="#DAD5C8", black="#3B1F47", manga="#F4F1EA", pants="#F4F1EA", boot="#C9A24B", grey="#F2C14E"), x_guru),
    ana=(dict(skin="#B97D55", red="#4E9E84", red2="#3E8570", black="#F4EFE6", pants="#5A4B6B", boot="#8C2F39", grey="#E9C46A"), x_ana),
    doc=(dict(skin="#C98F62", red="#F3F6F8", red2="#DDE4EA", black="#5FA7B8", manga="#F3F6F8", pants="#5FA7B8", boot="#F3F6F8", grey="#C9CDD6"), x_doc),
    ing=(dict(skin="#8F5F40", red="#E8762E", red2="#C9611F", black="#3A4A66", pants="#3A4A66", boot="#7B5233", grey="#C9CDD6"), x_ing),
    abo=(dict(skin="#EBC09A", red="#2B3145", red2="#20263A", black="#F4F6FA", manga="#2B3145", pants="#2B3145", boot="#15161B", grey="#C9CDD6"), x_abo),
    papa=(dict(skin="#A8714A", red="#D8C9A6", red2="#C3B28C", black="#F4EFE6", pants="#5B6B52", boot="#5A3A2A", grey="#C9A24B"), x_papa),
    mama=(dict(skin="#A8714A", red="#B4587A", red2="#9A4767", black="#F4EFE6", manga="#B4587A", pants="#5A4B6B", boot="#5A3A2A", grey="#E9C46A"), x_mama),
    chico=(dict(skin="#D9A07A", red="#5E9E6A", red2="#4C8757", black="#F4EFE6", pants="#3F5C8C", boot="#F1EDE4", grey="#5A3A2A"), x_chico),
    johnny=(dict(skin="#F0C8A4", red="#8FC1E8", red2="#6FA8DC", black="#F3EFE6", manga="#F0C8A4", pants="#5E8FC4", boot="#D9B25F", grey="#F6D75B"), x_johnny),
    gyro=(dict(skin="#EDBE96", red="#8E6FA8", red2="#765A90", black="#4F8F6E", pants="#6B5140", boot="#4A3226", grey="#D9B25F"), x_gyro),
    traje=(dict(skin="#D9B08C", red="#15171F", red2="#0E1016", black="#E8ECF2", manga="#15171F", pants="#15171F", boot="#0B0C10", grey="#8A93A6"), x_traje))
_L = {}
def abre_elenco(ruta):
    L = cargar_luo(ruta); m = Malla(); m.d.append(L["a"]); _L["luo"] = m
    for n, (c, x) in ELENCO.items(): _L[n] = persona(dict(L, a=L["a"], mat=np.where(np.isin(L["mat"], ("hair", "eye")), "X", L["mat"])), c, None); M = _L[n]; a = M.d[0]; keep = ~((a[:, 11] == hd) & np.isin(_mats_vivos(L), ("hair", "eye"))) ; t = np.repeat(keep.reshape(-1, 3).all(1), 3); M.d[0] = a[t]; x(M)
    f2 = os.path.join(os.path.dirname(ruta), "luo2.npz")
    if os.path.exists(f2):                            # diseño nuevo de Luo; el resto del elenco usa el cuerpo anterior
        z = np.load(f2); ART2.update({str(n): v for n, v in zip(z["artn"], z["art"])})
        for n in z.files:
            if n.startswith("luo"): m = Malla(); m.d.append(z[n]); _L[n] = m
ART2 = {}
def _mats_vivos(L): m, h = L["mat"], L["h"]; ok = ~((h == hd) & np.isin(m, ("silver", "grey", "boot"))); t = np.repeat(ok.reshape(-1, 3).all(1), 3); return m[t]
REP = dict(mesa=((-.2, -.5, 1.2), (.2, -.52, 1.2)), explica=((-.3, -.44, 1.42), (.2, -.52, 1.2)), dos=((-.36, -.42, 1.36), (.36, -.42, 1.36)), dedo=((-.27, -.34, 1.56), (.2, -.52, 1.2)), senala=((-.12, -.56, 1.42), (.2, -.52, 1.2)), piensa=((-.05, -.24, 1.47), (.18, -.42, 1.2)), junta=((-.05, -.42, 1.3), (.05, -.42, 1.3)), izq=((-.2, -.5, 1.2), (.34, -.42, 1.44)), abajo=(None, None), cintura=((-.3, -.1, 1.0), (.3, -.1, 1.0)), cabeza=((-.13, -.2, 1.6), (.13, -.2, 1.6)), abre=((-.52, -.2, 1.25), (.52, -.2, 1.25)), saluda=((-.42, -.2, 1.72), (.2, -.52, 1.2)), volante=((-.17, -.48, 1.3), (.17, -.48, 1.3)), telefono=((-.1, -.36, 1.38), (.12, -.36, 1.36)), repara=((-.12, -.5, 1.18), (.16, -.5, 1.05)), cruza=((.14, -.2, 1.2), (-.14, -.24, 1.24)), arriba=((-.34, -.1, 1.85), (.34, -.1, 1.85)))
def _p(r, i): q = REP[r][i] if isinstance(r, str) else r[i]; return V(-.37 if i == 0 else .37, -.10, .74) if q is None else V(*q)
def gesto(t, plan):
    """plan: [(segundo, pose)]. Transición suave entre poses."""
    a = b = plan[0][1]; u = 1.
    for i, (s, p) in enumerate(plan):
        if t >= s-.12: a = plan[i-1][1] if i else p; b = p; u = suave((t-s+.12)/.38)
    return [mix(_p(a, i), _p(b, i), u) for i in (0, 1)]
VOZ = []                                              # inicio y fin de cada palabra narrada
def habla(T):
    """Movimiento de cabeza siguiendo las palabras de la narración."""
    import bisect
    i = bisect.bisect_right(VOZ, (T, 9e9))-1; y = 0
    for k in (i-1, i):
        if 0 <= k < len(VOZ): a, b = VOZ[k][:2]; x = (T-a)/max(.26, b-a+.08); y += math.sin(math.pi*lim(x))*(.6+.4*math.sin(k*2.3)) if 0 <= x <= 1 else 0
    return y
def actor(e, n, p=(0, 0, 0), rz=0, plan="abajo", mira=(0, 0, 0), sentado=0., voz=False, pies=None, pecho=(0, 0, 0), t=None, borde=None, tam=1., tinte=(1, 1, 1), M=None, codos=(None, None), s=0, plano=0.):
    nuevo = bool(ART2) and n.startswith("luo"); t = e.t if t is None else t; s = s or (hash(n) % 97 if False else sum(map(ord, n)) % 17); R, L = gesto(t, [(0, plan)]) if isinstance(plan, str) or (isinstance(plan, tuple) and len(plan) == 2 and not isinstance(plan[0], (int, float)) and (plan[0] is None or len(plan[0]) == 3)) else gesto(t, plan)
    b = math.sin(t*1.9+s)*.006; v = habla(e.T) if voz else 0; R = R+V(0, -.012*v, b*1.5+.022*v); L = L+V(0, 0, b*1.5+.012*v); cab = (mira[0]+2.2*ruido(t*.6, s)+(1.5*v if voz else 0), mira[1]+1.2*ruido(t*.5, s+3)-(4.2*v if voz else 0), mira[2]+1.2*ruido(t*.4, s+7)); pies = dict(L=V(.185, -.01, .1), R=V(-.185, -.01, .1)) if nuevo and pies is None and not sentado else pies; raiz = (np.eye(4) if M is None else M)@T(p[0], p[1], p[2]+b*.5)@Rz(rz)@Es(tam)
    B = pose_huesos(raiz, R, L, cab, (pecho[0], pecho[1]+b*60-(1.0*v if voz else 0), pecho[2]), sentado, pies, *codos, art=ART2 if nuevo else None); e.pon(("act", n), _L[n], B[0]*0, B=B, borde=borde, tinte=tinte, dz=.9*tam, plano=plano); e.dib[-1]["fac"] = nuevo; return B
def camina(t, v=1.2, paso=.62):
    f = t*v/paso*math.pi; S = lambda q: V(0, -.30*math.sin(q), .1+.13*max(0, math.cos(q))); a, b = S(f), S(f+math.pi); return dict(L=a+V(.13, 0, 0), R=b+V(-.13, 0, 0)), ((-.38, -.12-.2*math.sin(f), .84), (.38, -.12+.2*math.sin(f), .84))
def mano(B, lado, art=None): return (B[HI["hand."+lado]]@np.r_[(art or ART)["hd"+lado], 1])[:3]
