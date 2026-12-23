"""Base de la dirección: tiempos de la narración, cortes, cámaras, presentador y rótulos."""
import json, unicodedata, re, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
from piezas import *
J = json.load(open(os.path.join(AQUI, "tiempos.json"))); PAL = J["palabras"]; LIN = {l["id"]: l for l in J["lineas"]}; CAP = J["capitulos"]; TOTAL = J["total"]; VOZ[:] = [(a, b) for a, b, _, _ in PAL]
_n = lambda s: re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("ñ", "\0")) if unicodedata.category(c) != "Mn").replace("\0", "ñ"))
def pal(id, tx, n=1):
    k = 0
    for a, b, p, l in PAL:
        if l == id and (_n(p) == _n(tx) if len(_n(tx)) <= 3 else _n(p).startswith(_n(tx))):
            k += 1
            if k == n: return a
    raise KeyError((id, tx, n))
TOMAS = []; FX = []
def toma(id, tx=None, n=1, dt=-.12, trans="corte"):
    ini = (0. if id == "gancho.1" and not tx else (pal(id, tx, n) if tx else LIN[id]["a"])+dt)
    def dec(f): TOMAS.append((ini, id, f, trans)); return f
    return dec
def capitulo(id): return toma(id, dt=-1.95, trans="cap")
class Rel:
    def __init__(s, ini, id): s.i, s.id = ini, id
    def __call__(s, tx, n=1, id=None, dt=0.): return pal(id or s.id, tx, n)-s.i+dt
CONF = dict(estudio=dict(exp=4.3, dof=1.0, borde=(.35, .3, .3), bloom=.2, ks=.45), datos=dict(exp=1.75, espejo=.42, borde=(.25, .27, .33), radio=5., bloom=.2), calle=dict(exp=1.25, borde=(.35, .22, .16), bloom=.25), campus=dict(exp=1.15, borde=(.1, .1, .1), bloom=.15), guru=dict(exp=2.6, bloom=.2, borde=(.2, .2, .22)), taller=dict(exp=1.5, bloom=.2, borde=(.15, .14, .12)), terreno=dict(exp=1.3, bloom=.15, borde=(.15, .13, .1)), casino=dict(exp=3.9, bloom=.22, borde=(.5, .2, .16), espejo=0.), sala=dict(exp=3.4, bloom=.22, borde=(.3, .22, .16)), sala_bruno=dict(exp=3.4, bloom=.22, borde=(.2, .24, .34)), oficina=dict(exp=1.35, bloom=.15), guagua=dict(exp=1.35, bloom=.15))
def lug(e, n, **k):
    e.lugar = n
    for a, v in dict(CONF[n], **k).items(): setattr(e, a, v)
def cam(e, t, d, ojo, obj, fov=32, ojo1=None, obj1=None, fov1=None, lin=False, mano_=.012):
    u = lim(t/d) if lin else suave(t/d); o = mix(V(*ojo), V(*(ojo1 or ojo)), u); b = mix(V(*obj), V(*(obj1 or obj)), u); n = V(ruido(e.T*.55, 1), ruido(e.T*.5, 2), ruido(e.T*.6, 3))*mano_; e.camara(o+n, b+n*.5, mix(fov, fov1 or fov, u))
ANG = dict(centro=((.08, -3.7, 1.36), (.0, 0, 1.13), 27), izq=((.35, -3.6, 1.36), (.62, 0, 1.13), 29), der=((-.35, -3.6, 1.36), (-.66, 0, 1.13), 29), tres=((-2.2, -2.5, 1.42), (.1, 0, 1.12), 28), ancho=((2.4, -3.5, 1.75), (-.25, .3, 1.15), 36), cerca=((.28, -2.7, 1.36), (.0, 0, 1.2), 22), cerca_izq=((.1, -2.9, 1.36), (.42, 0, 1.18), 25))
def host(e, t, d, ang="centro", plan="mesa", zoom=.12, mira=(0, 0, 0)):
    """Luo en el estudio, hablando a cámara. ang 'izq' lo deja a la izquierda para poner texto a la derecha."""
    lug(e, "estudio"); o, b, f = ANG[ang]; o = V(*o); b = V(*b); cam(e, t, d, o, b, f, tuple(o+(b-o)*zoom)); e.foco = float(np.linalg.norm(o+(b-o)*zoom*suave(t/d)-V(0, 0, 1.2))); g = math.degrees(math.atan2(o[0]*.55, -o[1])); actor(e, "luo", (0, .14, 0), g*.25, plan, (g*.5+mira[0], mira[1], mira[2]), 1., voz=True); P(e, "taza", T(.36, -.8, .752)@Es(1.15)); e.centro = V(0, -.2, 1); e.radio = 1.6
def rotulo(e, t, tx, ini, fin=99, y=870, tam=84, x=960, al="c", ac=AMBAR, col=BLANCO, peso="Black"):
    u = sale(t, ini, .35)*(1-rampa(t, fin-.25, fin)); letra(e, tx, x-(1-u)*(60 if al == "l" else 0), y+(0 if al == "l" else (1-u)*26), tam, col, u, al, peso, ac)
def dato(e, t, ini, val, sub="", x=960, y=380, tam=190, col=AMBAR, al="c", fin=99, stam=44):
    u = rebote(t, ini, .4); a = lim(u*1.4)*(1-rampa(t, fin-.25, fin))
    letra(e, val, x, y, tam, col, a, al, "Black", esc=.7+.3*u)
    if sub: letra(e, sub, x, y+tam*.72, stam, "#DDE3EE", a, al, "SemiBold")
def cuenta(t, a, b, v0, v1): return v0+(v1-v0)*(1-(1-lim((t-a)/max(b-a, .01)))**2)
def barra3(e, t, ini, x, h, col, val=None, nom=None, y=.5, an=.8, tam=.34, dur=.7, sube=None):
    u = sale(t, ini, dur) if sube is None else sube; H = max(.02, h*u); cubo(e, (x, y, .005), (an, an, H), col)
    if val and u > .02: texto3(e, val(u) if callable(val) else val, (x, y-.1, H+tam*.75), tam, BLANCO, .5)
    if nom: texto3(e, nom, (x, y-an*.5-.16, .13), .2, "#DDE3EE", .45)
PIR = ("#8E2F33", "#B83C3F", "#E0524F", "#FFB25A"); PIN = ("LIQUIDEZ", "HABILIDAD", "ACTIVOS", "MERCADOS"); PIW = (3.5, 2.72, 1.94, 1.16); PIH = .62
def pir(e, us, inv=False, M=np.eye(4), nombres=True, tinte=None):
    for i, u in enumerate(us):
        if u <= 0: continue
        w = PIW[i]; w2 = w-.7; z = i*PIH if not inv else (3-i)*PIH; dz = (1-u)*3.2; a, b = (w, w2) if not inv else (w2, w); k = ("pir", i, inv)
        e.pon(k, (lambda a=a, b=b, i=i: Malla().cil((0, 0, 0), a/2**.5, PIH-.05, PIR[i], v=4, r2=b/2**.5)), M@T(0, 0, z+PIH/2+dz))
        if nombres: tm = min(.3, (w+w2)/2*.8/ancho3(PIN[i])); ang = math.degrees(math.atan2(.35, PIH-.05)); y = -(w+w2)/4; texto3(e, PIN[i], (0, y-.012, z+PIH/2+dz), tm, BLANCO, .55, rx=-ang if not inv else ang, M=M)
def carro(e, p, rz, quien=None, plan="volante", mira=(0, 0, 0), M=np.eye(4), **k):
    Q = M@T(*p)@Rz(rz); P(e, "deportivo", Q); 
    if quien: actor(e, quien, (-.42, .4, .1), 90, plan, mira, 1., M=Q, **k)
    P(e, "parabrisas", Q, alfa=.22, som=False)
def monedas(e, p, n, u=1., rnd=3):
    r = random.Random(rnd)
    for i in range(int(n*u)): P(e, "moneda", T(p[0]+r.uniform(-.012, .012), p[1]+r.uniform(-.012, .012), p[2]+.02+i*.038)@Rz(r.uniform(0, 90)))
TIT = {"v1": "GANAR MÁS\n*NO TE VA*\n*A SALVAR*", "v2": "LA UNIVERSIDAD NO ES\nUNA ESTAFA. *TAMPOCO*\n*UNA GARANTÍA*", "v3": "EL QUE VENDE EL ATAJO\n*VIVE DE QUE LO SIGAS*\n*BUSCANDO*", "v4": "TU PASIÓN\n*NO PAGA LA LUZ*", "v5": "EL CARRO: LA FORMA\nMÁS CÓMODA DE\n*QUEDARSE POBRE*", "v6": "UN TERRENO TAMBIÉN\n*PUEDE HUNDIRTE*", "v7": "LA MAYORÍA\nNO INVIERTE.\n*APUESTA,*\n*CON CORBATA*"}
def portada(e, t, d, R, cap):
    """Entrada de capítulo: número enorme, título que entra con la voz y barra de avance."""
    n = int(cap[1]); u = sale(t, .1, .6); sombra_lado(e, "l", .93, 1500); velo(e, .22); letra(e, "VERDAD", 150, 300-(1-u)*40, 54, "#DDE3EE", u, "l", "Bold"); s = rebote(t, .22, .55); letra(e, str(n), 138, 505, 430, ROJO, lim(s*1.5), "l", "Black", esc=.6+.4*s)
    v = sale(t, 1.95+.75, .5); L = TIT[cap].count("\n"); letra(e, TIT[cap], 480-(1-v)*70, 505, 108 if L < 2 else 92, BLANCO, v, "l", "Black", AMBAR, inter=1.1)
    for i in range(7): f = rampa(t, .5, 1.1) if i == n-1 else 1. if i < n-1 else 0.; barra(e, 150+48+i*108, 800, 96, 10, "#4A5268", u*.8, 5); barra(e, 150+48*f+i*108, 800, 96*f, 10, ROJO, u, 5)
def hud(e, T):
    c = [k for k in CAP if CAP[k]-.1 <= T]; k = c[-1] if c else ""
    if not k.startswith("v"): return
    n = int(k[1]); ini = LIN[k+".1"]["b"]+.6; sig = {"v7": "cierre"}.get(k, f"v{n+1}"); a = rampa(T, ini, ini+.5)*(1-rampa(T, CAP[sig]-2.5, CAP[sig]-2.1)); barra(e, 244, 76, 390, 88, "#0C1020", a*.5, 18); letra(e, f"VERDAD *{n}* DE 7", 70, 58, 30, "#E8ECF4", a*.95, "l", "Bold", "#FF7A70"); p = lim((T-CAP[k])/(CAP[sig]-2-CAP[k]))
    for i in range(7): f = p if i == n-1 else float(i < n-1); barra(e, 72+22+i*50, 98, 44, 6, "#FFFFFF", a*.28, 3); barra(e, 72+22*f+i*50, 98, 44*f, 6, "#FF5A52", a, 3)
def dibuja(m, i):
    T_ = i/FPS; k = max(j for j, x in enumerate(TOMAS) if x[0] <= T_+1e-6); ini, id, f, tr = TOMAS[k]; fin = TOMAS[k+1][0] if k+1 < len(TOMAS) else TOTAL; e = Escena(i, T_-ini); e.T = T_; f(e, T_-ini, fin-ini, Rel(ini, id)); hud(e, T_)
    if tr == "cap" and T_-ini < .3: velo(e, 1-(T_-ini)/.3)
    if k+1 < len(TOMAS) and TOMAS[k+1][3] == "cap" and fin-T_ < .3: velo(e, 1-(fin-T_)/.3)
    return e
