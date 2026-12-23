"""Tomas: gancho, verdad 1 y verdad 2."""
from direccion import *
# ================= GANCHO =================
@toma("gancho.1")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (0, -5.9, 1.5), (0, 0, 1.2), 33, (0, -5.3, 1.45)); actor(e, "bruno", (-1.35, .1, 0), 8, [(0, "cintura"), (R("exactamente"), "abre")], (4, 0, 0)); actor(e, "leo", (1.35, .1, 0), -8, [(0, "abajo"), (R("exactamente"), "abre")], (-4, 0, 0))
    texto3(e, "BRUNO", (-1.35, -1.0, .16), .27, "#FFB27A", .8); texto3(e, "LEO", (1.35, -1.0, .16), .27, "#8CC4F2", .8); a = R("mil")
    letra(e, "MISMO SUELDO", 960, 120, 112, a=1); 
    for x in (-1.35, 1.35): u = 1. if t < .6 else 1.; X, Y, _q = e.proyecta((x, 0, 2.12)); s = rebote(t, a, .4); letra(e, "$1,000", X, Y, 96, AMBAR, .0+lim(s*2), esc=.7+.3*s)
@toma("gancho.2")
def _(e, t, d, R):
    lug(e, "sala"); cam(e, t, d, (1.5, -3.3, 1.55), (-.1, 0, 1.08), 34, (1.1, -3.1, 1.5)); actor(e, "leo", (0, .16, 0), 6, [(0, ((-.2, -.42, 1.3), (.2, -.5, 1.18)))], (0, 6, 0), 1.); P(e, "taza", T(-.2, -.32, .93)); rotulo(e, t, "10 AÑOS DESPUÉS", .1, 2.6, 170, 60, col="#DDE3EE"); rotulo(e, t, "DUERME *TRANQUILO*", R("duerme"), y=870, ac="#7DBBF0")
@toma("gancho.2", "El")
def _(e, t, d, R):
    lug(e, "sala_bruno"); cam(e, t, d, (-1.3, -3.0, 1.5), (.05, 0, 1.08), 32, (-1.0, -2.7, 1.45)); actor(e, "bruno", (0, .14, 0), -6, "cabeza", (0, 14, 0), 1., pecho=(0, 7, 0), codos=((-.42, -.35, 1.1), (.42, -.35, 1.1)))
    r = random.Random(2)
    for i in range(16): u = sale(t, -.4+i*.12, .4); P(e, ("papel", "sobre_")[i % 2], T(r.uniform(-.75, .75), r.uniform(-.95, -.45), .757+i*.006+(1-u)*.8)@Rz(r.uniform(-60, 60))) if u > 0 else None
    rotulo(e, t, "DEBE MÁS DE LO QUE *TIENE*", .5, ac="#FF7A70")
@toma("gancho.2", "y", dt=-.25)
def _(e, t, d, R):
    lug(e, "calle"); X = -9+t*5.2; cam(e, t, d, (X+4.4, -2.6, 1.1), (X+.2, 1.6, .95), 36, lin=True, mano_=.03); e.ojo = V(X+4.6-.35*t, -2.5, 1.05); e.obj = V(X+.1, 1.5, 1.0); carro(e, (X, 1.7, -.03), 0, "bruno", mira=(-28, -4, 0)); e.centro = V(X, 1.7, .6); e.radio = 3.2; rotulo(e, t, "EL CARRO MÁS *BONITO* DE LA CUADRA", .35, tam=70)
@toma("gancho.3")
def _(e, t, d, R):
    lug(e, "calle"); cam(e, t, d, (2.9, -2.4, .75), (-.1, 1.7, 1.0), 34, (1.6, -2.9, .85)); carro(e, (0, 1.7, -.03), 0, "bruno", ((-.17, -.48, 1.3), (.52, -.3, 1.5)), (-38, -6, 0)); e.radio = 3.2; e.centro = V(0, 1.7, .6)
    for x, n in ((-3.6, "ana"), (-2.75, "chico")): actor(e, n, (x+.3, 5.9, .06), 40 if x < -3 else 25, "junta"); 
    rotulo(e, t, "¿*EXITOSO*?", R("exitoso"), tam=150, y=840)
@toma("gancho.4")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (-1.2, -7.4, 1.9), (0, 0, 1.15), 36, (.5, -6.6, 1.6)); s = R("Los", 2); k = rampa(t, s-.1, s+.5)*.98
    for x, n, w in ((-1.7, "SUERTE", "suerte"), (1.7, "TALENTO", "talento")): c = R(w); q = lim((t-c-.2)/.5)**2; cubo(e, (x, .4, .01-k), (1.9, .55, 1.0), "#4A4E5C"); texto3(e, n, (x, .1, .5-k), .36, "#C9D0DE" if t < c+.25 else "#7D8494", .4)
    for x, w in ((-1.7, "suerte"), (1.7, "talento")): u = sale(t, R(w)+.12, .25); cubo(e, (x, .06, .475-k), (2.1*u+.001, .05, .055), ROJO, .8)
    u = rebote(t, R("orden")-.1, .5)
    if u > 0: cubo(e, (0, -.7, .01), (3.4, .7, 1.25*u), ROJO, .1); texto3(e, "EL ORDEN", (0, -1.08, .62*u), .56*u, BLANCO, .8)
@toma("gancho.5")
def _(e, t, d, R):
    host(e, t, d, "izq", [(0, "mesa"), (.1, "saluda"), (1.3, "mesa"), (R("formula"), "explica"), (R("curso"), "dos"), (R("libertad"), "izq")]); sombra_lado(e, "r", .55)
    for i, (tx, w, n) in enumerate((("Una fórmula", "formula", 1), ("Un curso", "curso", 1), ("Libertad en 6 meses", "libertad", 1))): c = R(w, n); u = sale(t, c-.05, .3); letra(e, tx, 1080+(1-u)*60, 350+i*130, 70, "#FFFFFF" if t < c+.55 else "#8F97A8", u, "l", "ExtraBold", tacha=sale(t, c+.5, .3))
    if t < 1.6: rotulo(e, t, "SOY *LUO*", .0, 1.6, 420, 130, 1080, "l", "#FF6A62")
def lapidas(e, t, n, sel=None, ini=0., paso=.12, av=0.):
    """Siete lápidas numeradas en arco."""
    for i in range(7):
        a = rad(-51+i*17); x, y = 3.7*math.sin(a), 3.4-3.0*math.cos(a); u = rebote(t, ini+i*paso, .5) if n > i else 0
        if u <= 0: continue
        on = sel == i+1; w = av if on else 0.; M = T(x+(1.1-x)*w, y+(-2.2-y)*w, .25*math.sin(math.pi*w))@Rz(-math.degrees(a)*.75*(1-w)); cubo(e, (0, 0, .005), (.78, .2, 1.35*u), ROJO if on else "#3A3E4B", .55 if on else 0, M=M); texto3(e, str(i+1), (0, -.12, .7*u), .74, BLANCO, 1.1 if on else .5, M=M)
@toma("gancho.6")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (0, -8.4, 2.5), (0, .4, 1.0), 34, (0, -7.2, 1.9)); lapidas(e, t, 7, None, R("siete")-.1); letra(e, "TODO LO QUE TIENES QUE SABER", 960, 150, 74, a=sale(t, .1)); letra(e, "SI QUIERES SER *RICO*", 960, 250, 112, a=sale(t, .35)); rotulo(e, t, "Verdades que nadie te cuenta", R("casi"), y=905, tam=54, col="#DDE3EE", peso="Bold")
@toma("gancho.7")
def _(e, t, d, R):
    host(e, t, d, "der", [(0, "explica"), (R("cuantas"), "dedo"), (R("Al"), "mesa"), (R("numero"), "senala")]); sombra_lado(e, "l", .5); u = sale(t, .5); barra(e, 420, 470, 560, 330, "#141824", u*.92, 28, "#2C3448"); letra(e, "VERDADES QUE ROMPES", 420, 365, 34, "#AEB6C8", u, peso="Bold"); k = R("cuantas"); n = 0 if t < k else min(3, 1+int((t-k)/.55)); letra(e, f"*{n}* / 7", 420, 485, 170, a=u, ac="#FF6A62"); [barra(e, 246+i*58, 595, 46, 12, ROJO if i < n else "#39425A", u, 6) for i in range(7)]
@toma("gancho.8")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (-.4, -7.2, 1.8), (.2, .8, .85), 36, (.6, -6.2, 1.5), (.75, 0, .9)); lapidas(e, 9, 7, 7, av=suave((t-R("septima")+.3)/1.0)); rotulo(e, t, "LA *7* VACÍA MÁS CUENTAS", R("vacia"), y=190, tam=92, ac="#FF7A70")
# ================= VERDAD 1 =================
@capitulo("v1.1")
def _(e, t, d, R): lug(e, "oficina", dof=.8, vin=.8); cam(e, t, d, (.1, -4.9, 1.5), (.0, 0, 1.25), 38, (.15, -4.4, 1.45), (.1, 0, 1.25)); actor(e, "leo", (1.5, .1, 0), -14, "cintura"); actor(e, "bruno", (2.15, .35, 0), -20, "cruza"); portada(e, t, d, R, "v1")
def agua(e, t, abre=1., nivel=.55, chorros=1.):
    """Balde con huecos: la llave llena, los huecos vacían."""
    P(e, "llave", T(0, .0, 2.55)); P(e, "valvula", T(0, .25, 2.92)@Rz(-t*140 if abre > 1 else 0)); P(e, "balde", T(0, -.1, .02)); r = .04*abre**.7; c = "#58B7EE"; z = .1+nivel*1.05; cilindro(e, (0, -.1, z), r, 2.1-z, c, .25, som=False); cilindro(e, (0, -.1, z-.02), .56+.22*nivel, .02, "#4AA9E4", .22)
    for j in range(5): f = (t*1.6+j/5) % 1; e.pon(("anillo", 0), lambda: _anillo(), T(0, -.1, z+.012)@Es((.12+f*.45, .12+f*.45, 1)), alfa=(1-f)*.5, som=False)
    from piezas import HUECOS
    for i, (a, h) in enumerate(HUECOS):
        if h > nivel*1.25: continue
        q = V(math.cos(a), math.sin(a), 0); p0 = q*(.62+.22*h/1.25)+V(0, -.1, h+.02); v = (1.1+.8*nivel)*chorros
        for k in range(16): f = ((t*2.2+k/16+i*.13) % 1); s = f*.62; p = p0+q*v*s-V(0, 0, 4.9*s*s); (bola(e, p, .034*(1-.3*f), c, .3, som=False) if p[2] > .02 else None)
        cilindro(e, p0+q*v*.38+V(0, 0, -p0[2]+.004), .2+.05*math.sin(t*5+i), .006, "#4AA9E4", .25, som=False)
def _anillo():
    m = Malla(); n = 28
    for i in range(n): a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; m.poli([(math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0), (.86*math.cos(b), .86*math.sin(b), 0), (.86*math.cos(a), .86*math.sin(a), 0)], "#DDF2FF", emi=.6)
    return m
@toma("v1.2")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (1.7, -5.4, 2.1), (0, 0, 1.3), 36, (.8, -4.9, 1.8)); s = R("abrir"); agua(e, t, 1+2.6*rampa(t, s, s+.8), .5+.1*rampa(t, s, s+1.2)); texto3(e, "TU SUELDO", (.95, .2, 2.62), .24, "#8CD0F6", .8, al="l")
@toma("v1.2", "y")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (-1.9, -3.3, .75), (-.1, -.2, .5), 34, (-1.2, -3.0, .6)); agua(e, t+3, 3.6, .62-.12*t/d, 1.2); rotulo(e, t, "SE SIGUE *YENDO*", .3, ac="#6CC4F5")
@toma("v1.3")
def _(e, t, d, R):
    host(e, t, d, "izq", [(0, "explica"), (R("como"), "dedo"), (R("Es:", 2), "dos"), (R("sangrando"), "junta")]); sombra_lado(e, "r", .6); a, b = R("como"), R("por", 2); u = sale(t, a-.05); letra(e, "¿Cómo gano más?", 1050, 380, 72, "#FFFFFF" if t < b-.3 else "#8F97A8", u, "l", "ExtraBold", tacha=sale(t, b-.45, .3)); v = sale(t, b-.05); letra(e, "¿Por dónde estoy\n*sangrando?*", 1050-(1-v)*50, 590, 92, a=v, al="l", ac="#FF6A62")
@toma("v1.4")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (0, -7.4, 2.1), (0, .2, 1.25), 36, (0, -6.8, 1.9)); actor(e, "bruno", (-1.5, -.1, 0), 8, [(0, "abre"), (R("telefono"), "arriba")], (0, -6, 0)); actor(e, "leo", (1.5, -.1, 0), -8, "abajo")
    for x, c in ((-1.5, BRU), (1.5, LEO)): u = sale(t, .3, .6); cubo(e, (x+(-.95 if x < 0 else .95), .7, .005), (.5, .5, .7+.7*u), c); texto3(e, "+$", (x+(-.95 if x < 0 else .95), .5, 1.65), .3, BLANCO, .6)
    for w, n, x, z, s in (("telefono", "telefono", -2.15, 2.15, .62), ("apartamento", "edificio", -1.5, 2.2, .62), ("salidas", "copa", -.85, 2.2, .72)): u = rebote(t, R(w)-.05, .4); P(e, n, T(x, .1, z+.05*math.sin(t*2+x)-(0 if n == "telefono" else .25))@Rz(20*math.sin(t+x))@Es(s*max(u, .001)))
    k = R("Leo"); u = sale(t, k, .5); letra(e, "SUBIÓ TODO", *e.proyecta((-1.5, 0, 2.95))[:2], 50, "#FFB27A", sale(t, R("salidas")+.2)); letra(e, "NO CAMBIÓ NADA", *e.proyecta((1.5, 0, 2.15))[:2], 50, "#8CC4F2", sale(t, R("cambio")))
@toma("v1.5")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (.6, -6.8, 2.2), (.0, .3, 1.35), 36, (-.2, -6.3, 2.0)); s = R("Tu"); h = .7+sum(.55*suave((t-s-i*.75)/.5) for i in range(3)); barra3(e, t, 0, -1.24, 1, "#4CA878", "SUELDO", None, .4, 1.1, .26, sube=h); barra3(e, t, 0, 1.24, 1, BRU, "GASTOS", None, .4, 1.1, .26, sube=max(.4, h-.12*(1-rampa(t, s, s+2.2)))); rotulo(e, t, "INFLACIÓN DEL *EGO*", R("inflacion"), s+.1, 170, 100); dato(e, t, R("sigues"), "$0", "a fin de mes", y=190, tam=150, col="#FF6A62")
@toma("v1.6")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (.0, -5.6, 1.6), (.0, 0, 1.25), 36, (0, -4.9, 1.5)); u = sale(t, .1, .7); P(e, "tarjeta", T(-1.05, .1, 1.3+.05*math.sin(t*1.5))@Rz(-200*(1-u)+14+6*math.sin(t*.9))@Rx(-6)@Es(1.15)); sombra_lado(e, "r", .35)
    for i, (w, v, s) in enumerate((("dos", "$2,000", "debes"), ("sesenta", "60 %", "interés anual"), ("cien", "$100", "al mes, solo de intereses"))): q = sale(t, R(w)-.05); y = 270+i*215; letra(e, v, 1090+(1-q)*60, y, 128, AMBAR if i < 2 else "#FF6A62", q, "l"); letra(e, s, 1096+(1-q)*60, y+92, 42, "#DDE3EE", q, "l", "SemiBold")
@toma("v1.7")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (.4, -7.0, 2.0), (.0, 1, 1.55), 36, (0, -6.5, 1.9)); f = R("Cuanto"); n = 0
    for i in range(12):
        s = .25+i*(f-.6)/12; u = sale(t, s, .3); n += u > .5; x, z = -2.25+(i % 6)*.9, 1.75-(i//6)*.72; M = T(x, 1, z+.3)@Rx(180*u); cubo(e, (0, 0, -.3), (.82, .12, .6), "#B8443F" if u > .5 else "#3A3E4B", .1, M=M); texto3(e, "$100", (x, .92, z+.3), .23, BLANCO, .6) if u > .6 else texto3(e, str(i+1), (x, .92, z+.3), .3, "#7D8494", .4)
    letra(e, f"PAGASTE *${cifra(n*100)}*", 960, 150, 84); s = R("Dos"); u = rebote(t, s-.05, .4); velo(e, .5*lim(u)); letra(e, "SIGUES DEBIENDO", 960, 420, 62, "#DDE3EE", lim(u*2), peso="Bold"); letra(e, "$2,000", 960, 590, 260, "#FF5A52", lim(u*2), esc=.7+.3*u)
@toma("v1.8")
def _(e, t, d, R):
    lug(e, "datos"); u = lim(t/d); a = rad(-22+44*u); cam(e, t, d, (6.9*math.sin(a)-.9, -6.9*math.cos(a), 1.5+.9*u), (-1.25, 0, .8+.4*u), 36); us = [rebote(t, R(w)-.15, .55) for w in ("liquidez", "habilidad", "activos", "mercados")]; pir(e, us); rotulo(e, t, "EL *ORDEN*\nCORRECTO", .1, R("liquidez")-.1, 480, 120, 110, "l")
    for w, a_, b_ in (("*Tu colchón:*\nde 3 a 6 meses\nde gastos", R("colchon"), R("Despues")), ("Algo que sepas\nhacer y *paguen\nbien*", R("habilidad"), R("Despues", 2)), ("Cosas que\n*producen dinero*", R("activos"), R("Y")), ("Y de *último*,\nlos mercados", R("ultimo"), 99)): rotulo(e, t, w, a_, b_-.05, 480, 76, 110, "l")
@toma("v1.9")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (1.4, -6.2, 1.9), (0, 0, 1.2), 36, (.5, -5.6, 1.7)); P(e, "colchon", T(0, 0, 0)); actor(e, "leo", (0, .1, .6), 0, [(0, "cintura"), (R("Sin"), "cruza")])
    for w, n, x, s in (("muela", "muela", -.95, .9), ("goma", "goma", .95, .72)):
        c = R(w)+.05; q = t-c
        if q > -.35: z = .62+max(0, 2.6*(-q/.35)**2) if q < 0 else .62+abs(math.sin(q*5.2))*1.0*math.exp(-q*1.5); P(e, n, T(x+(.06*q if q > 0 else 0)*np.sign(x), -.45, z+(.34 if n == "goma" else .1))@Ry(x*60*min(max(q, 0), 1.2))@Es(s))
    rotulo(e, t, "TE HACE DIFÍCIL DE *TUMBAR*", R("dificil"), R("Sin")-.05); rotulo(e, t, "SIN COLCHÓN = *PRÉSTAMO*", R("prestamo")-.35, ac="#FF7A70")
@toma("v1.10")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (0, -7.4, 1.9), (.3, 0, 1.25), 36, (.3, -6.9, 1.7)); c = R("cae")-.55; q = max(0, t-c); ang = 3.5*math.sin(t*3.2)*min(1, t)*(1-min(1, q*3))+(54*(q/.55)**2 if q < .55 else 54-5*abs(math.sin((q-.55)*9))*math.exp(-(q-.55)*5)); M = T(-.9, 0, 0)@Ry(ang); pir(e, [1]*4, True, M); k = rampa(t, c, c+.45); actor(e, "bruno", (1.25+.25*k, -.55-1.0*k, 0), 60-60*k, [(0, "arriba"), (c+.1, "cabeza")], (0, -14+30*k, 0), .55*k, pecho=(0, 16*k, 0)); rotulo(e, t, "AL *REVÉS*", R("reves"), y=170, tam=120)
@toma("v1.11")
def _(e, t, d, R): host(e, t, d, "der", [(0, "explica"), (R("si"), "dedo"), (R("comida"), "dos"), (R("no"), "mesa"), (R("disfrazado"), "senala")]); sombra_lado(e, "l", .6); tarjetas(e, t, [(R("comida")-.05, "Recortas comida"), (R("salud")-.05, "Recortas salud"), (R("ahorro")-.05, "Recortas ahorro")], 110, 300, 124, 600, False)
@toma("v1.11", "Es", 3)
def _(e, t, d, R): lug(e, "calle"); cam(e, t, d, (2.6, -3.2, 1.0), (0, 1.7, .9), 34, (2.0, -2.8, .9)); carro(e, (0, 1.7, -.03), 0); e.centro = V(0, 1.7, .6); e.radio = 3.2; actor(e, "bruno", (.7, .35, .06), 0, "cintura"); rotulo(e, t, "UN ALQUILER\nDISFRAZADO DE *ORGULLO*", .1, y=835, tam=88)
@toma("v1.12")
def _(e, t, d, R):
    lug(e, "campus"); cam(e, t, d, (0, -5.6, 1.5), (0, 1, 1.75), 40, (0, -4.9, 1.45)); actor(e, "chico", (-1.55, .2, .02), 28, [(0, "senala"), (1.4, "dos")]); actor(e, "abo", (1.55, .2, .02), -28, [(0, "abre"), (1.8, "senala")]); actor(e, "luo", (0, .5, .02), 0, "cruza", (18*math.sin(t*1.3), 0, 0))
    for x, tx, c, w in ((-1.55, "¡ESTAFA!", "#FF6A62", "dos"), (1.55, "¡GARANTÍA!", "#7DD6A4", "bandos")): X, Y, _q = e.proyecta((x, .2, 2.3)); u = rebote(t, R(w)-.1, .4); barra(e, X, Y, 400, 104, "#141824", lim(u*1.5)*.92, 26, c); letra(e, tx, X, Y, 58, c, lim(u*1.5))
    rotulo(e, t, "LOS DOS SE *EQUIVOCAN*", R("equivocados")-.1)
# ================= VERDAD 2 =================
@capitulo("v2.1")
def _(e, t, d, R): lug(e, "campus", vin=.8); cam(e, t, d, (-2.4, -7.4, 1.2), (1.2, 6, 3.0), 44, (-1.2, -4.8, 1.5)); w, m_ = camina(t, 1.0); actor(e, "chico", (1.1, -2.2+t*.75, .02), 180, m_, pies=w); P(e, "mochila", T(1.1, -2.2+t*.75, .02)@Rz(180)); portada(e, t, d, R, "v2")
@toma("v2.2")
def _(e, t, d, R):
    lug(e, "campus"); cam(e, t, d, (.5, -4.8, 1.45), (0, 0, 1.3), 34, (0, -4.3, 1.4)); 
    for n, x, w, p in (("doc", -1.25, "medico", "cintura"), ("ing", 0, "ingeniera", "cruza"), ("abo", 1.25, "abogado", "piensa")): u = sale(t, R(w)-.25, .4); (actor(e, n, (x, (1-u)*2.4, .02), 0, p) if u > 0 else None)
    rotulo(e, t, "AQUÍ EL TÍTULO *NO SE DISCUTE*", R("titulo"))
@toma("v2.2", "Nadie")
def _(e, t, d, R): lug(e, "campus", dof=1.2); cam(e, t, d, (.75, -2.6, 1.6), (.0, 0, 1.45), 30, (.55, -2.3, 1.58)); B = actor(e, "doc", (0, 0, .02), 10, "telefono", (0, 16, 0)); a, b = mano(B, "R"), mano(B, "L"); P(e, "telefono", T(*((a+b)/2+V(0, -.02, .06)))@Rz(190)@Rx(28)@Es(.3)); u = sale(t, .4); barra(e, 1430, 420, 620, 300, "#141824", u*.94, 26, "#2C3448"); barra(e, 1430, 395, 560, 190, "#26303F", u, 14); e.sprite(("tri",), lambda: _tri(), 1435, 393, u, 1, 0, 2); letra(e, "CÓMO OPERAR EN 5 MINUTOS", 1430, 525, 32, a=u, peso="Bold")
def _tri(): im = Image.new("RGBA", (160, 160)); ImageDraw.Draw(im).polygon([(30, 15), (30, 145), (145, 80)], fill=hexs(ROJO)); return im
@toma("v2.3")
def _(e, t, d, R):
    lug(e, "campus"); z = -4+t*.55; cam(e, t, d, (2.0, z-3.8, 1.5), (0, z+.4, 1.3), 34, lin=True); e.ojo = V(2.0-.1*t, z-3.8, 1.5); e.obj = V(.35, z+.4, 1.25); w, m_ = camina(t, .8); actor(e, "chico", (0, z, .02), 180-8, m_, (30, 6, 0), pies=w); P(e, "mochila", T(0, z, .02)@Rz(172)); e.centro = V(0, z, .9)
    rotulo(e, t, "«POR SI *ACASO*»", R("acaso")-.1, R("Cuatro"), 190, 110); s = R("Cuatro"); n = min(5, 1+int(max(0, t-s)/.62)); u = sale(t, s); barra(e, 1480, 330, 560, 300, "#141824", u*.93, 26, "#2C3448"); letra(e, f"AÑO *{n}*", 1480, 265, 92, a=u); letra(e, "deuda", 1480, 350, 34, "#AEB6C8", u, peso="SemiBold"); letra(e, "$"+cifra(cuenta(t, s, s+3.4, 0, 12000)//100*100), 1480, 415, 72, "#FF6A62", u)
@toma("v2.4")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (1.1, -6.6, 2.0), (.5, .2, 1.3), 36, (.5, -6.2, 1.8)); z = 0
    for tx, h, c, w, n in (("MATRÍCULA", .6, "#6E7686", "matricula", 1), ("LO QUE NO GANASTE", 1.0, "#D0484A", "ganaste", 1), ("LO QUE NO APRENDISTE", .85, "#FF8A5C", "aprendiste", 1)): u = rebote(t, R(w, n)-.2, .5); (cubo(e, (-.6, .3, z+.01+(1-u)*2.5), (2.9, 1.0, h-.04), c), texto3(e, tx, (-.6, -.22, z+h/2+(1-u)*2.5), min(.26, 2.6/ancho3(tx)), BLANCO, .6)) if u > 0 else None; z += h
    actor(e, "chico", (1.9, -.1, 0), -30, [(0, "piensa"), (R("aprendiste"), "cabeza")], (-10, -12, 0)); rotulo(e, t, "EL PRECIO *REAL*", .15, y=170, tam=92)
@toma("v2.5")
def _(e, t, d, R): host(e, t, d, "tres", [(0, "explica"), (R("ni"), "izq"), (R("Hazle"), "mesa"), (R("tres"), "dedo")]); rotulo(e, t, "HAZLE *3 PREGUNTAS*", R("tres")-.1)
@toma("v2.6")
def _(e, t, d, R): lug(e, "campus", dof=.8); cam(e, t, d, (.9, -4.2, 1.45), (1.15, 0, 1.35), 32, (.9, -3.8, 1.45)); actor(e, "luo", (0, 0, .02), 8, [(0, "dedo"), (R("Cuanto"), "explica"), (R("Y"), "dos")], voz=True); sombra_lado(e, "r", .5); tarjetas(e, t, [(0, "¿Es obligatorio para lo\nque quiero hacer?"), (R("Cuanto")-.05, "¿Cuánto gana quien se\ngraduó hace 5 años?"), (R("Y")-.05, "¿Qué haría con ese\ntiempo si no entro?")], 960, 300, 180, 820, h=152, tam=44)
@toma("v2.7")
def _(e, t, d, R): lug(e, "sala"); cam(e, t, d, (1.1, -1.7, 1.35), (2.15, 1.8, .92), 36, (1.4, -1.2, 1.25)); B = actor(e, "chico", (2.1, 1.66, .06), -8, "telefono", (0, 18, 0), .95, pecho=(0, -6, 0)); a, b = mano(B, "R"), mano(B, "L"); P(e, "telefono", T(*((a+b)/2+V(0, -.02, .05)))@Rz(172)@Rx(30)@Es(.26)); e.centro = V(2.1, 1.6, .8); rotulo(e, t, "SIN PLAN = PERDER EL TIEMPO *GRATIS*", R("Es", 2)-.1, tam=70, ac="#FF7A70")
@toma("v2.8")
def _(e, t, d, R): lug(e, "guru"); cam(e, t, d, (.35, -2.5, 1.35), (.2, 1.2, 1.35), 38, (.2, -2.1, 1.3)); s = R("aparece")-.3; u = sale(t, s, .9); carro(e, (1.2+(1-u)*5.5, 1.45, 0), 180+16); q = lim((t-s+1.3)/1.5); w, m_ = camina(t, 1.3); k = 1-suave((q-.8)/.2); w = {p: k*w[p]+(1-k)*V(.13 if p == "L" else -.13, 0, .1) for p in w}; actor(e, "guru", (-2.7+1.95*(1-(1-q)**1.35), .2, 0), 4+72*(1-suave((q-.62)/.38)), [(0, m_), (s-.1, "cintura"), (s+.6, "abre")], pies=w) if q > 0 else None; e.radio = 3.4; rotulo(e, t, "UN CARRO *ALQUILADO*", R("alquilado")-.1)
