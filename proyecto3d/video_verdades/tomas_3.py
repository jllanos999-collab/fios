"""Tomas: verdades 6 y 7, cierre y pantalla final."""
from direccion import *
from tomas_1 import lapidas
from tomas_2 import leo_repara
# ================= VERDAD 6 =================
@capitulo("v6.1")
def _(e, t, d, R): lug(e, "terreno", vin=.8); cam(e, t, d, (-3.4, -5.6, 1.6), (-1.1, 2.5, 1.7), 42, (-2.4, -4.6, 1.5)); actor(e, "bruno", (1.85, .1, .02), 28, "cintura", (-40+110*suave((t-1)/2.5), 0, 0)); portada(e, t, d, R, "v6")
@toma("v6.2")
def _(e, t, d, R): lug(e, "terreno"); cam(e, t, d, (.5, -4.2, 1.5), (0, .3, 1.35), 34, (.1, -3.7, 1.5)); actor(e, "papa", (-.55, 0, .02), 22, [(0, "explica"), (R("eso"), "dos"), (R("Lo"), "abre")]); actor(e, "leo", (.55, 0, .02), -26, [(0, "cruza")], (-6, 0, 0)); rotulo(e, t, "«ESO NO SE *PIERDE*»", R("eso")-.1, R("Lo")); rotulo(e, t, "ES *MEDIA* VERDAD", R("media")-.2)
@toma("v6.3")
def _(e, t, d, R):
    lug(e, "terreno"); cam(e, t, d, (3.4, -2.2, 1.8), (.2, 2.6, 1.0), 38, (2.4, -1.8, 1.6), (-.3, 2.4, 1.0)); actor(e, "bruno", (-.4, .95, -.02), 20, [(0, ((-.2, -.45, 1.15), (.2, -.45, 1.15))), (R("deuda"), "cabeza")], (0, 14, 0), 1., pecho=(0, 8, 0)); cubo(e, (-.4, 1.05, .02), (.8, .4, .38), "#A3A09A"); sombra_lado(e, "r", .5); q = sale(t, .2); f = R("columnas"); letra(e, "Dinero para la obra", 1210, 260, 44, "#DDE3EE", q, "l", "SemiBold"); v = cuenta(t, R("dinero")-1.6, f+.3, 20000, 0); letra(e, "$"+cifra(round(v, -2)), 1205, 350, 120, "#FF6A62" if v < 6000 else AMBAR, q, "l"); s = sale(t, R("deuda")-.1); letra(e, "Deuda *corriendo*", 1210, 490, 64, BLANCO, s, "l", "ExtraBold", "#FF6A62")
SEPIA = dict(tin=(1.18, 1.0, .72), exp=1.15)
@toma("v6.4")
def _(e, t, d, R): lug(e, "terreno", **SEPIA); cam(e, t, d, (-2.2, -4.6, 1.5), (0, .6, 1.2), 36, (-1.4, -4.4, 1.45)); P(e, "zinc", T(0, .9, .02)); actor(e, "papa", (-.6, -.3, .02), 10, "cintura"); actor(e, "mama", (.2, -.3, .02), -6, "junta"); actor(e, "chico", (.85, -.35, .02), -14, "abajo", tam=.62); rotulo(e, t, "HACE *30* AÑOS", R("treinta")-.2, y=170, tam=92)
@toma("v6.4", "Años", 2)
def _(e, t, d, R): lug(e, "terreno", **SEPIA); cam(e, t, d, (1.6, -3.2, 1.2), (.1, .6, 1.2), 34, (1.1, -2.9, 1.2)); P(e, "zinc", T(0, .9, .02)); w, m_ = camina(t, .55); actor(e, "papa", (-.9+t*.15, -.3, .02), 70, ((-.2, -.5, 1.2), (.2, -.5, 1.2)), pies=w, pecho=(0, 10, 0)); [cubo(e, (-.9+t*.15+.48, -.12-i*0, 1.1+i*.19), (.39, .18, .18), "#A3A09A") for i in range(2)]; actor(e, "mama", (1.25, .35, .02), -34, "junta"); rotulo(e, t, "AÑOS DE *SACRIFICIO*", .1, R("Y")-.1); rotulo(e, t, "ESE MERCADO YA *NO EXISTE*", R("Y")-.05, ac="#FF7A70")
@toma("v6.5")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (1.8, -5.6, 3.0), (0, 0, .45), 36, (1.0, -5.2, 2.6)); c = R("esquina")-.1; u = suave((t-c)/.6)*(1-suave((t-c-1.9)/.5)); P(e, "lote", T(0, .2, .02)@Es((1.35, 1.35, 1))); P(e, "casita", T(-.7, .5, .25)@Es(1.15)); P(e, "lote_esq", T(1.05+.75*u, -.62-.35*u, .06+.75*u)@Rz(-12*u)); texto3(e, "$", (1.05+.75*u, -.62-.35*u, .62+.75*u), .42*max(u, .001), AMBAR, .9); rotulo(e, t, "NO SE PUEDE", c+1.8, R("eso")-.05, ac="#FF7A70"); rotulo(e, t, "NO TIENES *LIQUIDEZ*", R("eso")+.4)
@toma("v6.6")
def _(e, t, d, R):
    k = 1.; lug(e, "terreno", exp=.72, tin=(.8, .92, 1.15), kcielo=.8); cam(e, t, d, (-1.2, -4.0, 1.1), (.2, .8, 1.45), 36, (-.8, -3.6, 1.1)); actor(e, "leo", (.35, .2, .02), -8, "cintura", (0, -8, 0)); r = random.Random(7)
    for i in range(90): x, y, o = r.uniform(-3, 3), r.uniform(-2.6, 3), r.random(); z = 3.4-((t*6+o*3.4) % 3.4); e.pon(("gota",), lambda: Malla().cil((0, 0, 0), .006, .34, "#BFD6EA", v=4, emi=.5), T(x+z*.06, y, z)@Ry(4), alfa=.55, som=False)
    letra(e, "ESTABILIDAD NO ES\nTENER LADRILLOS", 960, 250, 84, a=sale(t, .1)); rotulo(e, t, "ES PODER *SOSTENERLOS*", R("Es", 2)-.05, y=870)
@toma("v6.7")
def _(e, t, d, R): lug(e, "terreno", dof=.5); cam(e, t, d, (.9, -4.3, 1.5), (1.1, .4, 1.35), 34, (.9, -3.9, 1.5)); actor(e, "luo", (0, 0, .02), 8, [(0, "dedo"), (R("costo"), "explica"), (R("plan"), "dos")], voz=True); sombra_lado(e, "r", .6); tarjetas(e, t, [(R("colchon")-.3, "Tu colchón intacto"), (R("costo")-.15, "El costo completo,\npor escrito"), (R("plan")-.15, "Un plan por etapas,\nsin correr")], 1000, 300, 180, 780, h=152, tam=46)
@toma("v6.8")
def _(e, t, d, R): lug(e, "sala"); cam(e, t, d, (1.6, -3.6, 1.55), (.1, -.2, 1.05), 34, (1.2, -3.4, 1.5)); pareja(e, t, [(0, "mesa"), (2.0, "explica"), (5, "mesa")], [(0, "junta"), (3.4, "dos"), (6, "junta")]); rotulo(e, t, "HABLEN DE *NÚMEROS*", R("numeros")-.1)
def pareja(e, t, pl, pa):
    P(e, "silla_", T(-.62, .2, 0)@Rz(-14)); P(e, "silla_", T(.72, .2, 0)@Rz(20)); actor(e, "leo", (-.62, .16, .03), 24, pl, (22, 0, 0), .97); actor(e, "ana", (.72, .16, .03), -28, pa, (-22, 0, 0), .97); [P(e, "papel", T(x, y, .757)@Rz(a)) for x, y, a in ((-.1, -.6, 8), (.2, -.72, -14))]; P(e, "taza", T(-.55, -.72, .752)); P(e, "taza", T(.62, -.75, .752))
@toma("v6.8", "quien")
def _(e, t, d, R): lug(e, "sala", dof=.4); cam(e, t, d, (-1.3, -3.2, 1.5), (.62, -.1, 1.1), 36, (-1.0, -3.1, 1.5)); pareja(e, t, [(0, "dedo"), (2.4, "mesa")], [(0, "mesa"), (1.8, "explica"), (5, "junta")]); sombra_lado(e, "r", .6); tarjetas(e, t, [(0, "¿Quién paga qué?"), (R("nombre")-.25, "¿A nombre de\nquién queda?"), (R("pasa")-.25, "¿Y si uno pierde\nel trabajo?")], 1130, 270, 176, 690, h=148, tam=44); rotulo(e, t, "Media hora incómoda. *No tenerla puede costar años.*", R("Es")-.05, y=885, tam=50, peso="Bold")
@toma("v6.9")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (.2, -7.2, 1.9), (.4, .8, .85), 36, (.6, -6.3, 1.5), (.8, 0, .85)); lapidas(e, 9, 7, 7, av=suave((t-.5)/1.1)); rotulo(e, t, "LA QUE *VACÍA* MÁS CUENTAS", R("vacia")-.1, y=190, ac="#FF7A70", tam=92)
# ================= VERDAD 7 =================
def ruleta(e, t, v=140): a = -t*v; e.pon("casinomov_ruleta", None, T(-.62, -.62, .985)@Rz(a)); b = rad(t*v*1.6); bola(e, (-.62+.335*math.cos(b), -.62+.335*math.sin(b), 1.03), .017, "#FFFFFF", .5)
@capitulo("v7.1")
def _(e, t, d, R): lug(e, "casino", vin=.8); cam(e, t, d, (-.9, -4.6, 1.7), (-.5, 0, 1.45), 38, (-.6, -3.9, 1.65)); actor(e, "traje", (1.55, .28, 0), -8, [(0, "cintura"), (2.4, "abre")]); ruleta(e, t); portada(e, t, d, R, "v7")
@toma("v7.2")
def _(e, t, d, R): lug(e, "casino"); u = suave((t-1.0)/1.6); cam(e, t, d, (1.8, -2.5, 1.6), (.4, -.4, 1.1), 36, (1.4, -2.3, 1.55)); actor(e, "bruno", (.55, .28, 0), 0, (((-.15, -.45-.2*u, 1.05), (.17, -.45-.2*u, 1.05))), (0, 14, 0), pecho=(0, 12*u, 0)); [monedas(e, (.42+i*.16, -.22-.22*u, .895), 5+i*2) for i in range(3)]; ruleta(e, t)
@toma("v7.2", "lo")
def _(e, t, d, R): lug(e, "casino"); cam(e, t, d, (-1.9, -3.4, 2.1), (.2, .4, 1.4), 40, (-1.4, -3.5, 1.9)); actor(e, "bruno", (.55, .28, 0), -6, "arriba", (0, -6, 0)); actor(e, "traje", (-1.5, .9, 0), 20, "cruza"); ruleta(e, t, 220); rotulo(e, t, "UN CASINO QUE PARECE *OFICINA*", R("casino")-.1, tam=74)
@toma("v7.3")
def _(e, t, d, R): host(e, t, d, "izq", [(0, "explica"), (R("como"), "dedo"), (R("que", 2), "izq")]); sombra_lado(e, "r", .6); rotulo(e, t, "EN *2 FRASES*:", R("dos")-.1, y=250, tam=84, x=1040, al="l"); tarjetas(e, t, [(R("como")-.1, "¿Cómo gana dinero\nlo que compraste?"), (R("romper")-.9, "¿Qué lo puede romper?")], 1030, 430, 184, 780, h=152, tam=46)
@toma("v7.3", "Si")
def _(e, t, d, R): lug(e, "casino", dof=.5); cam(e, t, d, (-.62, -1.9, 1.75), (-.62, -.6, 1.0), 36, (-.55, -1.55, 1.6)); ruleta(e, t, 260*max(.12, 1-t/d*.9)); velo(e, .28); rotulo(e, t, "NO ES INVERSIÓN", R("inversion")-.3, y=400, tam=110, col="#C9D0DE"); s = R("Es"); u = rebote(t, s-.05, .4); letra(e, "ES UNA *APUESTA*", 960, 570, 150, a=lim(u*2), esc=.75+.25*u, ac="#FF5A52")
@toma("v7.4")
def _(e, t, d, R):
    lug(e, "sala"); cam(e, t, d, (.4, -3.7, 1.5), (.8, 0, 1.1), 34, (.4, -3.4, 1.48)); B = actor(e, "leo", (0, .14, 0), 4, [(0, "mesa")], (6, 12, 0), 1.); P(e, "taza", T(.32, -.62, .752)); g = suave(t/d); P(e, "planta", T(-.62, -.62, .752)@Es(.8)); [P(e, "hoja", T(-.62, -.62, .97+i*.07*g)@Rz(i*137)@Es(.35+.75*g*(1-i*.08))) for i in range(6)]; sombra_lado(e, "r", .65); letra(e, "INVERTIR BIEN ES *ABURRIDO*", 1030, 215, 52, a=sale(t, .1), al="l")
    L = (("cuando", "Para cuándo lo necesito"), ("repartirlo", "Repartirlo"), ("comisiones", "Comisiones e impuestos"), ("quieto", "Dejarlo quieto")); tarjetas(e, t, [(R(w)-.1, x) for w, x in L], 1030, 345, 122, 740, True, "#4CC38A", h=102, tam=42)
@toma("v7.5")
def _(e, t, d, R): lug(e, "casino"); cam(e, t, d, (-3.2, .4, 2.0), (-2.2, 3.2, 2.05), 42, (1.2, .5, 2.0), (1.9, 3.2, 2.05), lin=True); rotulo(e, t, "¿Y EL *TRADING*?", .1, 2.6, 860, 110)
@toma("v7.5", "En")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (-.9, -7.2, 2.7), (0, .6, .7), 36, (.3, -6.7, 2.4)); gente(e, t, .1); rotulo(e, t, "BRASIL: LOS QUE EMPEZARON EN *2013-2015*", .2, y=140, tam=64); fuente_(e, sale(t, 1.0))
def fuente_(e, a): barra(e, 960, 905, 1450, 56, "#0C1020", a*.72, 14); letra(e, "Fuente: Chague, De-Losso y Giovannetti, «Day Trading for a Living?» (documento de trabajo, 2019)", 960, 905, 30, "#E3E8F2", a, peso="SemiBold")
def _bloque(estado):
    """100 figuras en una sola malla. estado: tupla con 0 neutro, 1 pierde, 2 gana."""
    M = Malla()
    for i, s in enumerate(estado): M.une(_FIG[s], T(-2.66+(i % 20)*.28, 1.7-(i//20)*.42, .01)@Es(.78))
    return M
_FIG = [None]*3
def gente(e, t, ini, pierde=None, gana=False):
    if _FIG[0] is None:
        for i, n in enumerate(("monito", "monito_off", "monito_on")): _FIG[i] = PIEZAS[n]()
    ord_ = list(range(100)); random.Random(4).shuffle(ord_); k = 0 if pierde is None else int(97*lim((t-pierde)/1.5)); g = ord_[99]; est = [0]*100
    for j in ord_[:k]: est[j] = 1
    if gana: est = [1 if i in ord_[:97] else 0 for i in range(100)]; est[g] = 2
    e.pon(("gente", tuple(est)), lambda: _bloque(est)); return -2.66+(g % 20)*.28, 1.7-(g//20)*.42
@toma("v7.6")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (.3, -6.7, 2.4), (0, .6, .95), 36, (0, -6.3, 2.2)); s = R("noventa"); gente(e, 9, 0, None) if t < s-.1 else gente(e, t, 0, s-.1); rotulo(e, t, "MÁS DE *300* DÍAS OPERANDO", R("trescientos")-.2, s-.15, 160, 72); dato(e, t, s, "97 %", "perdió dinero", y=230, tam=230, col="#FF5A52", stam=60); fuente_(e, 1)
@toma("v7.7")
def _(e, t, d, R): lug(e, "datos"); x, y = gente(e, t, 0, None, True); cam(e, t, d, (.2, -6.3, 2.2), (0, .6, .95), 36, (x*.7+.5, y-3.0, 1.0), (x*.8, y, .62)); rotulo(e, t, "*1* DE CADA *100* GANÓ MÁS QUE EL MÍNIMO", R("uno")-.1, y=150, tam=66, ac="#6BE0A6"); fuente_(e, 1)
@toma("v7.8")
def _(e, t, d, R):
    lug(e, "casino"); cam(e, t, d, (0, -3.9, 1.0), (.1, .3, 1.45), 40, (0, -3.5, .95)); ruleta(e, t); k = R("contra"); [actor(e, "traje", (x, 1.5+abs(x)*.1, 0), -x*8, "cruza", (0, 8, 0), tam=1.32, s=i*5, tinte=(1, 1, 1)) for i, x in enumerate((-1.35, .1, 1.55))]; actor(e, "bruno", (.35, .3, 0), 0, [(0, "mesa"), (k, "cabeza")], (0, 0, 0)); rotulo(e, t, "NO ES INGRESO *PASIVO*", R("pasivo")-.2, k-.1)
    for i, (w, x, tx) in enumerate((("dinero", 480, "MÁS DINERO"), ("datos", 960, "MÁS DATOS"), ("calma", 1440, "MÁS CALMA"))): q = rebote(t, R(w)-.1, .35); barra(e, x, 865, 430, 92, "#141824", lim(q*2)*.95, 22, ROJO); letra(e, tx, x, 863, 50, a=lim(q*2))
@toma("v7.9")
def _(e, t, d, R): host(e, t, d, "izq", [(0, "dos"), (R("cuenta"), "explica"), (R("limite"), "izq"), (R("cada"), "dedo")]); sombra_lado(e, "r", .6); tarjetas(e, t, [(R("cuenta")-.1, "Cuenta aparte"), (R("limite")-.1, "Límite de pérdida,\npor escrito"), (R("cada")-.1, "Cada operación anotada")], 1040, 300, 180, 760, h=150, tam=46)
@toma("v7.9", "Y", 2)
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (.8, -5.6, 1.8), (0, 0, .95), 36, (.3, -5.0, 1.6)); P(e, "colchon", T(0, .1, 0)); u = rebote(t, R("dinero")-.3, .5); P(e, "candado", T(0, -.35, 1.2+(1-u)*1.6)@Rz(10*math.sin(t*2))@Es(2.0)) if u > 0 else None; [monedas(e, (x, .3, .6), 7, 1, i) for i, x in enumerate((-.9, -.55, .55, .9))]; rotulo(e, t, "NUNCA CON TU *COLCHÓN*", .3, ac="#FF7A70", tam=96)
# ================= CIERRE =================
@toma("cierre.1", dt=-1.3, trans="cap")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (0, -5.4, 1.55), (0, 0, 1.1), 34, (0, -4.6, 1.5)); actor(e, "bruno", (-1.1, 0, 0), 14, "cintura"); actor(e, "leo", (1.1, 0, 0), -14, "cruza"); texto3(e, "BRUNO", (-1.1, -1.0, .16), .27, "#FFB27A", .8); texto3(e, "LEO", (1.1, -1.0, .16), .27, "#8CC4F2", .8)
@toma("cierre.2")
def _(e, t, d, R): lug(e, "sala_bruno"); cam(e, t, d, (1.6, -3.2, 1.5), (0, 0, 1.05), 34, (1.2, -2.9, 1.45)); actor(e, "bruno", (0, .14, 0), 8, [(0, "mesa"), (R("Solo"), "piensa")], (0, 12, 0), 1., pecho=(0, 5, 0)); r = random.Random(2); [P(e, ("papel", "sobre_")[i % 2], T(r.uniform(-.75, .75), r.uniform(-.95, -.45), .757+i*.006)@Rz(r.uniform(-60, 60))) for i in range(14)]; rotulo(e, t, "TRABAJÓ *MUCHÍSIMO*", R("muchisimo")-.2, R("Solo")-.05); rotulo(e, t, "EN EL ORDEN *EQUIVOCADO*", R("orden")-.2, ac="#FF7A70")
@toma("cierre.3")
def _(e, t, d, R):
    lug(e, "datos"); W_ = [R("huecos"), R("colchon"), R("oficio"), R("demas")]; u = [rebote(t, w-.25, .5) for w in W_]; q = suave((t-W_[0]+1.6)/(W_[3]-W_[0]+1.2)); cam(e, t, d, (0, 0, 0), (0, 0, 0)); e.camara(mix(V(-2.2, -4.3, 1.5), V(1.6, -8.6, 2.4), q), mix(V(-2.9, .3, 1.12), V(.1, 0, 1.95), q), 36+2*q)
    for i, tx in enumerate(("SIN HUECOS", "COLCHÓN", "OFICIO", "LO DEMÁS")):
        if u[i] > 0: h = .5; x = -1.8+i*1.15; H = h*(i+1)*u[i]; cubo(e, (x, .3, .005), (1.12, 1.3, H), PIR[i]); texto3(e, tx, (x, -.38, H-.22), min(.2, .98/ancho3(tx)), BLANCO, .8)
    k = sum(suave((t-w-.35)/.5) for w in W_); x = -3.0+k*1.15; z = .5*k+.18*math.sin(math.pi*(k % 1)); actor(e, "leo", (x, .3, z), 70-50*rampa(t, W_[3]+.6, W_[3]+1), [(0, "abajo"), (W_[3]+.8, "arriba")])
@toma("cierre.4")
def _(e, t, d, R):
    host(e, t, d, "der", [(0, "dedo"), (R("una"), "dos"), (R("cinco"), "junta")]); sombra_lado(e, "l", .65); u = sale(t, .3); letra(e, "¿CUÁNTAS\n*ROMPISTE*?", 100, 235, 92, a=u, al="l", ac="#FF6A62"); a, b = R("una"), R("cinco")
    for i in range(7): on = (t >= a and i < 2 and t < b-.1) or (t >= b and i >= 4); barra(e, 135+i*98, 490, 84, 104, ("#2F8F6B" if i < 2 else "#B83C3F") if on else "#1D2434", u, 18, "#4A5268"); letra(e, str(i+1), 135+i*98, 488, 56, a=u)
    rotulo(e, t, "1 o 2: *vas muy bien*", a, b-.1, 640, 56, 100, "l", "#7DD6A4", peso="Bold"); rotulo(e, t, "5 o más: *respira*", b, 99, 640, 56, 100, "l", "#FFB25A", peso="Bold")
@toma("cierre.4", "respira")
def _(e, t, d, R): host(e, t, d, "cerca", [(0, "mesa"), (R("todas")-.5, "explica")], .16); rotulo(e, t, "NO TIENES QUE ARREGLARLAS *TODAS*", R("No")-.05, tam=70)
def _dia(e, i, on, u=1.): pass
def calendario(e, t, sem, ini=0., x0=0.):
    """Mes de 30 días en cuatro semanas; la semana activa se enciende."""
    for i in range(28):
        f, c = divmod(i, 7); on = f == sem; hecho = f < sem; v = sale(t, ini+c*.05, .3) if on else 1.; col = ROJO if on and v > .3 else "#3E8F6B" if hecho else "#4B5264"; dy = .1*v if on else 0; cubo(e, (x0-1.62+c*.54, 1.0-dy, 2.25-f*.52), (.48, .1, .46), col, .15 if on else 0); texto3(e, str(i+1), (x0-1.62+c*.54, .93-dy, 2.48-f*.52), .19, BLANCO, .7)
@toma("cierre.5")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (.8, -6.4, 1.8), (0, .5, 1.45), 36, (.2, -5.9, 1.7)); s = R("treinta"); calendario(e, t, -1); letra(e, "ARREGLA *UNA*", 960, 140, 110, a=sale(t, R("una")-.1)); rotulo(e, t, "EN *30 DÍAS*", s-.1, y=905, tam=100)
def semana(e, t, d, R, n, tit, extra):
    lug(e, "datos"); cam(e, t, d, (.5, -6.3, 1.75), (.25, .3, 1.3), 36, (.2, -5.9, 1.7)); calendario(e, t, n, .1, -1.55); extra(); letra(e, f"SEMANA *{n+1}*", 1370, 170, 96, a=sale(t, .05), ac="#FF6A62"); rotulo(e, t, tit, .5, y=885, tam=66)
@toma("cierre.6")
def _(e, t, d, R):
    def x(): u = suave((t-R("aparentar")+.3)/.5); P(e, "telefono", T(1.25, .1, 1.35+.05*math.sin(t*2)-u*2.2)@Rz(20+t*20)@Es(1.0)); P(e, "copa", T(2.2, .3, .9+.05*math.sin(t*2+1)-u*2.2)@Es(1.0))
    semana(e, t, d, R, 0, "CORTA UN GASTO DE *APARIENCIA*", x)
@toma("cierre.7")
def _(e, t, d, R):
    def x():
        n = 3.4*lim((t-R("cuantos"))/2.2); P(e, "colchon", T(1.75, .5, 0)@Es(.72)); [monedas(e, (1.05+i*.47, .3, .46), 9, lim(n-i)) for i in range(4)]; actor(e, "leo", (2.95, .2, 0), -24, "piensa", tam=.95)
    semana(e, t, d, R, 1, "¿CUÁNTOS *MESES* AGUANTAS SIN SUELDO?", x); 
@toma("cierre.8")
def _(e, t, d, R): lug(e, "taller", dof=.5); cam(e, t, d, (2.2, -2.7, 1.55), (.95, .1, 1.25), 36, (1.8, -2.7, 1.5)); leo_repara(e, t); letra(e, "SEMANA *3*", 1450, 170, 96, a=sale(t, .05), ac="#FF6A62"); rotulo(e, t, "*1 HORA* AL DÍA", R("hora")-.4, y=885, tam=84)
@toma("cierre.9")
def _(e, t, d, R):
    def x(): P(e, "alcancia", T(1.75, .2, .5)@Rz(-28)@Es(1.35)); cubo(e, (1.75, .2, .005), (1.3, 1.0, .5), "#3A3E4B"); [P(e, "moneda", T(1.75-.02, .2, 1.4+1.6*(1-((t*.9+i/3) % 1)))@Rz(60)@Rx(90)@Es(.8)) for i in range(3)]
    semana(e, t, d, R, 3, "AHORRO *AUTOMÁTICO*, EL DÍA QUE COBRAS", x)
@toma("cierre.10")
def _(e, t, d, R): lug(e, "datos"); a = rad(-34+56*t/d); cam(e, t, d, (6.6*math.sin(a), -6.6*math.cos(a), 1.9), (0, 0, 1.25), 38); e.ojo = V(6.6*math.sin(a), -6.6*math.cos(a), 1.6+.5*t/d); pir(e, [1]*4); actor(e, "luo", (0, 0, 4*PIH-.02), 0, "cruza") if False else None; rotulo(e, t, "EN EL ORDEN *CORRECTO*", R("orden")-.2, y=140, tam=96)
@toma("cierre.11")
def _(e, t, d, R): lug(e, "casino"); cam(e, t, d, (-1.0, -3.2, 1.9), (.2, .4, 1.4), 38, (-.7, -2.9, 1.8)); actor(e, "bruno", (.55, .28, 0), 0, "arriba"); actor(e, "traje", (-.7, .5, 0), 10, "arriba"); ruleta(e, t, 260); r = random.Random(8); [P(e, "billete", T(r.uniform(-1.4, 1.6), r.uniform(-.6, .8), 2.9-((t*.8+r.random()*2.2) % 2.2))@Rz(i*40+t*60)@Rx(30*math.sin(t*3+i))@Es(.7)) for i in range(24)]; rotulo(e, t, "NO SUENA A *FIESTA*", R("fiesta")-.3)
@toma("cierre.11", "No", 2)
def _(e, t, d, R): lug(e, "calle"); X = -13+t*6.5; cam(e, t, d, (-7.2, -2.4, .7), (0, 1.7, .8), 40); e.obj = V(lim((X+13)/11)*9-11.5, 1.7, .85); carro(e, (X, 1.7, -.03), 0, "bruno"); e.centro = V(X, 1.7, .6); e.radio = 3.2; rotulo(e, t, "NO SUENA A *MOTOR*", R("motor")-.3)
@toma("cierre.11", "Suena", 3)
def _(e, t, d, R):
    lug(e, "sala"); cam(e, t, d, (-1.1, -3.4, 1.4), (.0, -.1, 1.08), 33, (-.6, -2.7, 1.35)); s = R("factura")-1.2; u = suave((t-.6)/.9); k = suave((t-s-.7)/.6); sorb = suave((t-s-1.1)/.7); R_ = mix(V(-.2, -.5, 1.17), V(-.05, -.3, 1.44), sorb); L_ = mix(V(.2, -.52, 1.17), V(.16, -.5, 1.17), k); B = actor(e, "leo", (0, .14, 0), -4, ((tuple(R_), tuple(L_))), (0, 10-8*k, 0), 1.); h = mano(B, "R"); P(e, "taza", T(h[0]-.0, h[1]-.09, h[2]-.05)); P(e, "sobre_", T(1.05-.85*u, -.72, .762)@Rz(20-34*u)); P(e, "papel", T(.1, -.6, .757)@Rz(5)); rotulo(e, t, "SUENA A *SILENCIO*", .35, 99, 170, 104, ac="#BFD9EE")
@toma("cierre.12")
def _(e, t, d, R):
    host(e, t, d, "der", [(0, "senala"), (R("Y"), "dos"), (R("Con"), "junta")]); sombra_lado(e, "l", .65); u = sale(t, .1); letra(e, "ESCRIBE\nTU *NÚMERO*", 100, 270, 100, a=u, al="l", ac="#FF6A62"); k = int(max(0, t-R("del"))/.13); [(barra(e, 135+i*98, 530, 84, 104, ROJO if i <= k and t > R("del") else "#1D2434", u, 18, "#4A5268"), letra(e, str(i+1), 135+i*98, 528, 56, a=u)) for i in range(7)]; rotulo(e, t, "¿Conoces a un *Bruno*? Mándaselo.", R("conoces")-.1, 99, 690, 46, 100, "l", "#FFB27A", peso="Bold")
@toma("cierre.13")
def _(e, t, d, R):
    host(e, t, d, "ancho", [(0, "explica"), (R("Nos")-.1, "saluda"), (3.6, "mesa")], .1); u = sale(t, 3.7, .6)
    if u > 0:
        velo(e, .5*u); f = 1-rampa(t, d-.8, d); letra(e, "SIGUE POR AQUÍ", 960, 170, 84, a=u*f)
        for x in (520, 1400): barra(e, x, 520, 680, 392, "#10141F", .75*u*f, 26, "#FF5A52")
        letra(e, "LUO *FINANZAS*", 960, 860, 72, a=u*f, ac="#FF6A62"); letra(e, "Contenido educativo. No es asesoría financiera.", 960, 940, 30, "#AEB6C8", u*f, peso="Medium"); velo(e, 1-f, "#000000")
