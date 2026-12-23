"""Tomas: verdades 3, 4 y 5."""
from direccion import *
# ================= VERDAD 3 =================
def pose_guru(e, t, plan="abre", x=-.75, y=.2, rz=6, **k): return actor(e, "guru", (x, y, 0), rz, plan, **k)
def captura(e, x, y, val, u, g=0, a=1.): barra(e, x, y, 430, 170, "#0F2A20", u*.96*a, 24, VERDE, g); letra(e, val, x, y-18, 74, "#6BE8AE", u*a, g=g); letra(e, "ganancia de hoy", x, y+48, 28, "#BFE9D4", u*a, peso="SemiBold", g=g)
@capitulo("v3.1")
def _(e, t, d, R): lug(e, "guru", vin=.8); cam(e, t, d, (-1.15, -2.9, 1.3), (-.6, 1, 1.25), 40, (-.95, -2.5, 1.3)); carro(e, (1.9, 1.9, 0), 196); pose_guru(e, t, [(0, "cruza"), (2.6, "abre")], .7, .1, -8); e.radio = 3.4; portada(e, t, d, R, "v3")
@toma("v3.2")
def _(e, t, d, R): lug(e, "guru"); cam(e, t, d, (-.6, -1.6, .65), (.4, 1.4, .7), 34, (.6, -1.5, .7), (.9, 1.4, .7)); carro(e, (1.0, 1.35, 0), 196); e.radio = 3.2; rotulo(e, t, "EL *DEPORTIVO*", R("deportivo")-.1)
@toma("v3.2", "mansion", dt=-.3)
def _(e, t, d, R): lug(e, "guru"); cam(e, t, d, (.4, -1.4, 1.35), (.4, 2.6, 1.75), 38, (.3, -.9, 1.4)); rotulo(e, t, "LA *MANSIÓN*", .15)
@toma("v3.2", "capturas", dt=-.3)
def _(e, t, d, R): lug(e, "guru", dof=.7); cam(e, t, d, (-.55, -2.4, 1.45), (-.2, 0, 1.4), 32, (-.5, -2.1, 1.45)); pose_guru(e, t, "abre", -.75, .1, 0); [captura(e, x, y, v, rebote(t, .1+i*.22, .35), g) for i, (x, y, v, g) in enumerate(((1370, 260, "+$4,870", 4), (1480, 480, "+$9,315", -3), (1340, 690, "+$12,640", 3)))]
@toma("v3.3")
def _(e, t, d, R):
    lug(e, "guru"); u = suave((t-.5)/4.2); cam(e, t, d, (0, -2.3, 1.45), (0, 1, 1.45), 38, mano_=.008); e.ojo = mix(V(0, -2.3, 1.45), V(4.9, -7.0, 3.5), u); e.obj = mix(V(0, 1, 1.45), V(.1, .9, 1.0), u); e.fov = mix(38, 44, u); carro(e, (1.35, 1.45, 0), 196); pose_guru(e, t, "abre", -.75, .1, 0); actor(e, "chico", (-1.55, -2.9, 0), 160, "telefono"); e.radio = 4.2; k = pal("v3.4", "El")-LIN["v3.3"]["a"]
    for w, tx, p, n in (("carro", "SE ALQUILA POR *HORAS*", (1.35, 1.2, 1.55), 1), ("casa", "PINTADA. SE ALQUILA POR *UN DÍA*", (-1.9, 2.4, 3.95), 1)):
        c = R(w, n, "v3.4"); q = rebote(t, c, .4); X, Y, _z = e.proyecta(p); wd = 60+len(tx)*20; barra(e, X, Y, wd, 74, "#141824", lim(q*2)*.95, 18, ROJO); letra(e, tx, X, Y-2, 36, a=lim(q*2), peso="ExtraBold")
    c = R("capturas", 1, "v3.4"); q = rebote(t, c, .4); captura(e, 330, 330, "+$9,315", q, -4); letra(e, "EDITADA EN 2 MINUTOS", 330, 470, 40, "#FF7A70", sale(t, R("editan", 1, "v3.4")), peso="ExtraBold", g=-4)
@toma("v3.5")
def _(e, t, d, R): host(e, t, d, "izq", [(0, "dedo"), (R("Un"), "explica"), (R("El", 2), "dos"), (R("promesa"), "junta")]); sombra_lado(e, "r", .6); u = sale(t, R("Un")); v = sale(t, R("El", 2)); barra(e, 1395, 335, 760, 190, "#10141F", u*.82, 22, "#2F8F6B"); barra(e, 1395, 615, 760, 190, "#10141F", v*.82, 22, "#B83C3F"); letra(e, "Vender información", 1050, 300, 66, BLANCO, u, "l", "ExtraBold"); letra(e, "✓", 1050, 0, 10, a=0); letra(e, "Bien hecha, ahorra *años de errores*", 1050, 385, 42, "#DDE3EE", u, "l", "SemiBold", "#7DD6A4"); letra(e, "Vender una identidad", 1050, 580, 66, BLANCO, v, "l", "ExtraBold"); letra(e, "y una *promesa imposible*", 1050, 665, 42, "#DDE3EE", v, "l", "SemiBold", "#FF7A70")
@toma("v3.6")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (3.6, -4.6, 1.8), (0, -.6, 1.0), 36, (3.0, -4.9, 1.6)); P(e, "cinta", T(0, 0, 0)@Es(1.1)); w, m_ = camina(t, 2.6, .8); actor(e, "bruno", (0, .1, .24), 0, m_, pies=w, pecho=(0, 6, 0)); P(e, "trofeo", T(0, -2.6, .55+.05*math.sin(t*2))@Es(1.15)); cubo(e, (0, -2.6, .005), (.6, .6, .5), "#3A3E4B")
    for i in range(6): f = (t*1.2+i/6) % 1; cubo(e, (0, -1.05+f*2.1, .235), (.78, .05, .008), "#4B5672", som=False)
    rotulo(e, t, "LA *SENSACIÓN* DE AVANZAR", R("sensacion")-.1)
@toma("v3.7")
def _(e, t, d, R): lug(e, "guru", dof=.6); cam(e, t, d, (3.0, -4.9, 1.9), (1.35, .6, 1.3), 38, (2.6, -4.5, 1.8)); actor(e, "luo", (.1, -.6, 0), 24, [(0, "explica"), (R("Uno"), "dedo"), (R("Dos"), "izq"), (R("Tres"), "dos")], (0, 0, 0), voz=True); sombra_lado(e, "r", .6); tarjetas(e, t, [(R("Uno")-.05, "¿Promete resultados\ncon fecha?"), (R("Dos")-.05, "¿Gana más haciéndolo,\no enseñándolo?"), (R("Tres")-.05, "¿Puedo verificar un\nsolo caso real?")], 1000, 300, 180, 800, h=152, tam=44)
@toma("v3.8")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (.5, -4.6, 1.5), (0, 0, 1.05), 34, (.2, -4.2, 1.4)); u = suave((t-R("guarda")+.1)/.7); P(e, "billetera", T(0, 0, .75)@Rx(-8)); P(e, "tarjeta", T(0, -.03, 1.95-.95*u+.03*math.sin(t*2)*(1-u))@Rx(-8)@Rz(8*(1-u))@Es(.98)); rotulo(e, t, "GUARDA LA *TARJETA*", R("guarda")-.1)
@toma("v3.9")
def _(e, t, d, R): host(e, t, d, "cerca", [(0, "piensa"), (R("en"), "senala")]); rotulo(e, t, "¿EN QUÉ TE VUELVES *BUENO*?", R("en")-.05)
# ================= VERDAD 4 =================
def leo_repara(e, t, voz=False): f = math.sin(t*5.5)*(1 if math.sin(t*1.1) > -.3 else .1); B = actor(e, "leo", (.38, .12, 0), 90, (((-.14+.02*f, -.55, 1.38), (.18, -.5, 1.42))), (8*math.sin(t*.5), 14, 0), pecho=(0, 8, 0)); M = B[HI["hand.R"]]; h = mano(B, "R"); e.pon(("dest",), lambda: Malla().cil((0, 0, .03), .022, .1, "#E8762E").cil((0, 0, -.07), .007, .14, "#C9CDD6", met=.6), T(*(h+V(.03, 0, -.02)))@Ry(12)@Rz(80*f)); return B
@capitulo("v4.1")
def _(e, t, d, R): lug(e, "taller", vin=.8); cam(e, t, d, (-.5, -4.3, 1.45), (-.45, 0, 1.25), 38, (-.3, -3.6, 1.4)); leo_repara(e, t); portada(e, t, d, R, "v4")
def guino(e, t, x, y=6.5, rz=14):
    """Johnny y Gyro en la acera del fondo: solo un guiño, sin protagonismo."""
    f = (t*.8) % 1; P(e, "silla_ruedas", T(x, y, .04)@Rz(rz)); actor(e, "johnny", (x, y, .04), rz, ((-.2, -.3, 1.12), (.2, -.3, 1.12)), (-18, 0, 0), .93); actor(e, "gyro", (x+.95, y+.05, .04), rz-26, ((-.26, -.36, 1.12), (.32, -.08, 1.0)), (22, 4, 0)); e.pon(("bola",), lambda: Malla().ico((0, 0, 0), .06, "#4FA36A", met=.5, emi=.2), T(x+.75, y-.35, 1.2+1.5*f*(1-f)))
@toma("v4.2")
def _(e, t, d, R): lug(e, "calle", exp=1.15); cam(e, t, d, (1.1, -3.4, 1.35), (3.4, 0, 1.15), 36, (1.6, -3.1, 1.3)); actor(e, "chico", (3.5, .06, .06), -14, [(0, ((-.1, -.4, 1.1), (.1, -.4, 1.1)))], (0, 0, 0), .93); e.centro = V(3.5, 0, .8); guino(e, t, 2.72); X = 14-t*4.5; P(e, "sedan_b", T(X, 4.4, -.03)@Rz(180)); P(e, "sedan_d", T(X-13+t*10, 1.8, -.03)); rotulo(e, t, "«HAZ LO QUE *AMAS*»", R("haz")-.1, R("Suena"))
@toma("v4.2", "Y", 2)
def _(e, t, d, R): lug(e, "calle", exp=.95, tin=(.82, .9, 1.12)); cam(e, t, d, (5.6, -3.0, 1.3), (3.5, 0, 1.1), 34, (5.2, -2.7, 1.2)); actor(e, "chico", (3.5, .06, .06), 26, [(0, "piensa")], (0, 10, 6), .93); e.centro = V(3.5, 0, .8); guino(e, t, 2.72); X = -16+t*9; P(e, "sedan_a", T(X, 1.8, -.03)); rotulo(e, t, "ESPERANDO UNA *SEÑAL*", R("esperando")-.1, ac="#8CC4F2")
@toma("v4.3")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (-.8, -6.9, 2.1), (-.3, .2, 1.05), 36, (.6, -6.4, 1.9), (.2, .2, 1.05)); L = (("TE VUELVES", "BUENO", "herram", R("Primero"), "#6E7686"), ("TE PAGAN", "BIEN", "moneda", R("Despues"), "#D0484A"), ("TE EMPIEZA", "A GUSTAR", "trofeo", R("entonces"), "#E9A93B"))
    for i, (a, b, p, w, c) in enumerate(L):
        u = rebote(t, w-.1, .5); x = -2.0+i*2.0; h = .7+i*.35
        if u <= 0: continue
        cubo(e, (x, .3, .005), (1.55, .9, h*u), c); texto3(e, a, (x, -.18, h*u-.24), .16, "#F1F3F8", .5); texto3(e, b, (x, -.18, h*u-.47), .25, BLANCO, .7); z = h*u+.08+.04*math.sin(t*2+i); P(e, p, T(x, .3, z+(.32 if p == "moneda" else 0))@Rz(t*50)@(Rx(90)@Es(1.9) if p == "moneda" else Es(.95)))
        if i: v = sale(t, w-.25, .3); texto3(e, ">", (x-1.0, -.1, .5), .4*max(v, .001), AMBAR, .8) if ">" in "" else cubo(e, (x-1.0, -.1, .42), (.34*v+.001, .08, .08), AMBAR, .5)
    rotulo(e, t, "FUNCIONA AL *REVÉS*", .3, y=140, tam=92)
@toma("v4.4")
def _(e, t, d, R): lug(e, "taller", dof=.5); cam(e, t, d, (2.5, -2.7, 1.55), (.75, .1, 1.2), 34, (2.0, -2.8, 1.5)); leo_repara(e, t)
@toma("v4.4", "Pero")
def _(e, t, d, R): lug(e, "taller", dof=.6); cam(e, t, d, (.9, -2.3, 1.5), (.75, .1, 1.22), 34, (1.1, -1.9, 1.48)); leo_repara(e, t); sombra_lado(e, "r", .55); [letra(e, "✓"*0+tx, 1230+(1-sale(t, R(w)))*50, 380+i*125, 68, a=sale(t, R(w)), al="l", peso="ExtraBold") for i, (w, tx) in enumerate((("hacia", "Hacía *falta*"), ("pagaban", "Pagaban *bien*"), ("podia", "Lo *aguantaba*")))]
def aro(col, emi=.5):
    m = Malla(); n = 56; k = 8; r, s = 1., .055
    for i in range(n):
        a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n
        for j in range(k): p = lambda u, v: ((r+s*math.cos(v))*math.cos(u), s*math.sin(v), (r+s*math.cos(v))*math.sin(u)); c, d_ = 2*math.pi*j/k, 2*math.pi*(j+1)/k; m.poli([p(a, c), p(b, c), p(b, d_), p(a, d_)][::-1], col, emi=emi)
    return m
@toma("v4.5")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (0, -7.4, 1.8), (0, 0, 1.68), 38, (0, -6.7, 1.75), (0, 0, 1.6)); j = suave((t-R("lo", 2))/1.6)*0+suave((t-.4)/6.5)
    for i, (a, tx, w, c) in enumerate(((90, "LO PAGAN CARO", "mercado", "#FFB25A"), (210, "LO PUEDES\nDEMOSTRAR", "demostrar", "#FF6B5E"), (330, "LO AGUANTAS\n5 AÑOS", "aguantes", "#C9CDD6"))):
        r = 1.75-1.1*j; x, z = r*math.cos(rad(a)), 1.55+r*math.sin(rad(a))*.82; u = rebote(t, .1+i*.15, .5); e.pon(("aro", c), lambda c=c: aro(c), T(x, .2+i*.03, z)@Es(max(u, .01)*.98)); v = sale(t, R(w)-.1); x2, z2 = x+1.42*math.cos(rad(a))*(1 if i else 0), z+(1.24 if not i else -.55); X, Y, _q = e.proyecta((x2+(0 if not i else .68*np.sign(x2)), .2, z2)); letra(e, tx, X, Y, 48, c, v, "c", "ExtraBold")
    u = rebote(t, R("cinco")+.3, .5); bola(e, (0, .15, 1.55), .3*u+.001, "#FFF0C8", 1.6, som=False); letra(e, "AQUÍ", *e.proyecta((0, 0, 1.55))[:2], 44, "#5A2C1B", lim(u*2)) if u > .3 else None
@toma("v4.6")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (-1.6, -6.3, 1.8), (-.4, .2, .95), 36, (1.4, -6.1, 1.7), (.4, .2, .95))
    for i, (w, p, tx, s) in enumerate((("Ventas", "apreton", "VENTAS", .95), ("programacion", "laptop", "PROGRAMACIÓN", .85), ("datos", "barritas", "DATOS", .95), ("operaciones", "engranes", "OPERACIONES", .9), ("oficios", "herram", "OFICIOS", .95))): u = rebote(t, R(w)-.1, .45); x = -2.6+i*1.3; y = .1+.35*abs(i-2)*0+.2; (cilindro(e, (x, y, .005), .56, .62*u, "#3A3E4B"), P(e, p, T(x, y, .64*u+.02)@Rz(12*math.sin(t+i))@Es(s*u)), texto3(e, tx, (x, y-.6, .3*u), min(.19, .98/ancho3(tx)), BLANCO, .8)) if u > 0 else None
@toma("v4.6", "No")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (.6, -5.6, 1.1), (0, 0, 1.0), 36, (.2, -5.0, 1.05)); s = R("Tiene", 2); u = rebote(t, s-.1, .5); a = 1-rampa(t, s-.2, s+.1); X, Y, _q = e.proyecta((0, 0, 2.35)); letra(e, "tu sueño", X, Y, 96, "#8C95A8", a*sale(t, .2), peso="ExtraBold", tacha=sale(t, s-.5, .3)); cubo(e, (0, 0, .005), (3.2, 1.5, .5*u), "#B83C3F") if u > 0 else None; texto3(e, "TU PISO", (0, -.78, .27*u), .36, BLANCO, .8) if u > .3 else None; actor(e, "leo", (0, 0, .5*u), 0, [(0, "piensa"), (s, "cintura")])
@toma("v4.7")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (-1.2, -5.4, 3.6), (0, .7, .3), 38, (.6, -5.9, 3.0)); s, f = .5, R("Casi")-.3; n = int(cuenta(t, s, f, 0, 365)+.5)
    m = e  # 365 cubitos: una malla por fila para no repetir trabajo
    for j in range(13):
        k = min(29, max(0, n-j*29)) if j < 12 else min(17, max(0, n-12*29))
        if k: e.pon(("fila", k), lambda k=k: _fila(k), T(0, 2.0-j*.2, .01))
    letra(e, f"*{n}* HORAS", 960, 150, 120); rotulo(e, t, "Casi nadie las pone. Por eso *casi nadie cobra caro*.", R("Casi"), y=890, tam=52, peso="Bold")
def _fila(k): M = Malla(); [M.caja((-2.8+i*.2, 0, .075), (.16, .16, .15), "#E0524F" if (i % 7) else "#FFB25A", emi=.12) for i in range(k)]; return M
@toma("v4.8")
def _(e, t, d, R): lug(e, "taller"); cam(e, t, d, (.0, -2.9, 1.5), (.1, 0, 1.25), 34, (-.1, -2.5, 1.45)); actor(e, "leo", (0, 0, 0), 0, [(0, "cintura"), (R("dinero"), "dos")], (0, 4, 0)); r = random.Random(5); [P(e, "moneda", T(r.uniform(-.9, .9), r.uniform(-.7, -.25), 2.6-((t*1.0+r.random()*2.4) % 2.4))@Rx(t*200+i*40)@Rz(i*33)@Es(.62)) for i in range(22)]; rotulo(e, t, "EMPIEZA A *ENTRAR*", R("empieza")-.1)
@toma("v4.8", "Y", 2)
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (3.9, -4.6, 1.0), (0, .2, .75), 36, (2.8, -5.0, 1.2)); carro(e, (0, .3, .0), 200+t*16); rotulo(e, t, "LA PRUEBA DONDE CAE *MEDIA FAMILIA*", R("media")-.6, tam=70)
# ================= VERDAD 5 =================
@capitulo("v5.1")
def _(e, t, d, R): lug(e, "calle", vin=.8); cam(e, t, d, (-6.6, -3.2, .8), (-9.0, 1.7, .95), 38, (-7.0, -2.7, .85)); carro(e, (-7.6, 1.7, -.03), 0, "bruno", mira=(-34, -4, 0)); e.radio = 3.2; e.centro = V(-7.6, 1.7, .6); portada(e, t, d, R, "v5")
@toma("v5.2")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (.6, -7.2, 1.9), (1.05, 0, .95), 34, (.9, -6.7, 1.8)); carro(e, (-.55, .3, 0), 215+t*11); sombra_lado(e, "r", .55)
    for i, (w, v, s, n) in enumerate((("doce", "$12,000", "precio", 1), ("cinco", "5 años", "de cuotas", 1), ("doce", "12 %", "interés anual", 2), ("doscientos", "$267", "cada mes", 1))): q = sale(t, R(w, n)-.05); y = 215+i*180; c = "#FF6A62" if i == 3 else AMBAR; letra(e, v, 1330+(1-q)*60, y, 104, c, q, "l"); letra(e, s, 1336+(1-q)*60, y+74, 38, "#DDE3EE", q, "l", "SemiBold")
@toma("v5.3")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (1.0, -6.6, 1.9), (.2, .2, 1.25), 36, (.3, -6.1, 1.8)); z = .005; L = (("CUOTA  $267", 1.55, "#B83C3F", -9, None), ("SEGURO", .3, "#E0762E", R("seguro"), 0), ("GASOLINA", .26, "#EE9340", R("gasolina"), 0), ("MANTENIMIENTO", .22, "#FFB25A", R("mantenimiento"), 0))
    for tx, h, c, s, _k in L: u = rebote(t, s-.1, .45); (cubo(e, (-1.0, .3, z+(1-u)*2.2), (2.5, 1, h-.025), c), texto3(e, tx, (-1.0, -.22, z+h/2+(1-u)*2.2), min(.3 if h > 1 else .17, 2.2/ancho3(tx)), BLANCO, .7)) if u > 0 else None; z += h
    s = R("unos"); letra(e, "+$130", 1340, 420, 100, "#FFB25A", sale(t, s)); c = R("casi"); u = rebote(t, c-.05, .4); letra(e, "≈ $400" if False else "Casi *$400*", 1340, 600, 130, a=lim(u*2), esc=.7+.3*u, ac="#FF6A62"); letra(e, "todos los meses", 1340, 700, 44, "#DDE3EE", sale(t, c+.1), peso="SemiBold")
@toma("v5.4")
def _(e, t, d, R):
    lug(e, "datos"); cam(e, t, d, (.7, -6.8, 1.9), (0, .3, 1.0), 36, (0, -6.3, 1.8)); s = R("cuatro", 2)-.1
    for i in range(10): x, z = -2.16+(i % 5)*1.08, 1.32-(i//5)*1.0; u = sale(t, .1+i*.05, .35); v = sale(t, s+i*.16, .35) if i < 4 else 0; M = T(x, .3, z+.44)@Rz(180*v)@Es(max(u, .01)); cubo(e, (0, 0, -.44), (.98, .14, .88), BRU if v > .5 else "#4B5264", .1 if v > .5 else 0, M=M); texto3(e, f"DÍA {i+1}", (x, .2, z+.44), .2, BLANCO, .7) if u > .9 else None
    rotulo(e, t, "*$400* DE UN SUELDO DE *$1,000*", .1, R("De", 3)-.1, 150, 84); rotulo(e, t, "*4* DE CADA *10* DÍAS SON PARA EL CARRO", R("De", 3), y=150, tam=74, ac="#FFA05C")
@toma("v5.5")
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (-.7, -6.9, 2.0), (0, .2, 1.25), 36, (.2, -6.4, 1.8)); barra3(e, t, R("pagado")-.2, -1.15, 2.4, "#B83C3F", lambda u: "$"+cifra(round(16000*u, -2)), "PAGÓ", .3, 1.15, .4, 1.0); barra3(e, t, R("vale")-.2, 1.15, .9, "#6E7686", lambda u: "$"+cifra(round(6000*u, -2)), "VALE, CON SUERTE", .3, 1.15, .4, .8); P(e, "deportivo", T(1.15, .3, .92+.55)@Rz(200+t*14)@Es(.42*max(.001, sale(t, R("vale"))))) if t > R("vale") else None
@toma("v5.6")
def _(e, t, d, R):
    lug(e, "guagua"); cam(e, t, d, (.75, -2.1, 1.35), (.05, .8, 1.0), 38, (.45, -1.75, 1.32)); e.pon("guaguamov_ciudad", None, T((3+t*4.2) % 16, 0, 0)); b = .012*math.sin(t*9)*math.sin(t*2.3)
    actor(e, "leo", (-.2, .8, b), 4, [(0, ((-.13, -.42, .72), (.14, -.42, .72)))], (-38+30*rampa(t, 1.2, 2.0), 0, 0), 1.); actor(e, "ana", (-1.28, .8, b*.8), 6, [(0, ((-.12, -.36, 1.05), (.1, -.38, 1.02)))], (10, 16, 0), 1.); actor(e, "papa", (1.42, .8, b*.9), -4, [(0, ((-.13, -.42, .72), (.14, -.42, .72)))], (8, 6, 0), 1.); rotulo(e, t, "LEO SIGUIÓ EN *GUAGUA*", .1, ac="#8CC4F2")
@toma("v5.6", "En", 2)
def _(e, t, d, R): lug(e, "datos"); cam(e, t, d, (.9, -6.6, 1.9), (0, .2, 1.2), 36, (.2, -6.0, 1.7)); barra3(e, t, .1, 0, 2.2, LEO, lambda u: "$"+cifra(round(16000*u, -2)), "SON SUYOS", .3, 1.3, .44, 1.3); actor(e, "leo", (1.45, 0, 0), -10, [(0, "cintura"), (R("Y"), "abre")]); actor(e, "bruno", (-1.45, 0, 0), 14, "piensa", (-20, -4, 0))
@toma("v5.7")
def _(e, t, d, R): host(e, t, d, "der", [(0, "dos"), (R("Te", 2), "explica"), (R("tres"), "dedo")]); rotulo(e, t, "*3 PRUEBAS*", R("tres")-.1, y=430, tam=130, x=520)
@toma("v5.8")
def _(e, t, d, R): lug(e, "calle", dof=.5); cam(e, t, d, (-2.5, -3.2, 1.2), (1.55, 1.2, 1.15), 38, (-2.0, -3.3, 1.2)); carro(e, (-.4, 1.8, -.03), 0); actor(e, "luo", (-.75, -.3, .03), -18, [(0, "explica"), (R("Que", 2), "izq"), (R("Y"), "dos")], voz=True, tinte=(1.75, 1.6, 1.4)); e.radio = 3.2; sombra_lado(e, "r", .6); tarjetas(e, t, [(0, "Te da dinero, o te\ndevuelve tiempo"), (R("Que", 2)-.05, "La cuota no toca\ntu ahorro"), (R("Y")-.05, "Puedes pagarlo aunque\npierdas un sueldo")], 1040, 300, 180, 780, h=152, tam=44)
@toma("v5.9")
def _(e, t, d, R): host(e, t, d, "tres", [(0, "dos"), (R("Si", 2), "mesa")]); rotulo(e, t, "¿PASA LAS 3? *SIN CULPA*", R("compralo")-.1, ac="#7DD6A4")
@toma("v5.9", "Estas")
def _(e, t, d, R): lug(e, "calle"); X = -5.5+t*2.6; cam(e, t, d, (1.5, -3.6, 1.45), (.2, 1.2, 1.15), 40, (1.3, -3.4, 1.42)); carro(e, (X, 1.75, -.03), 0, "bruno", ((-.17, -.48, 1.3), (.4, -.2, 1.65)), (-45, 0, 0)); u = lim((X+3)/6); actor(e, "papa", (.75, -.6, .03), 18, "cintura", (-78+150*u, 0, 0)); e.radio = 3.6; rotulo(e, t, "LA *CARA* DE TU VECINO", R("cara")-.1)
@toma("v5.10")
def _(e, t, d, R): lug(e, "sala"); cam(e, t, d, (.9, -3.8, 1.6), (0, .1, 1.2), 36, (.5, -3.4, 1.55)); actor(e, "leo", (0, .14, 0), 0, [(0, "mesa"), (1.2, "dos")], (0, 0, 0), 1.); actor(e, "papa", (-1.35, -.1, 0), 42, [(0, "senala"), (1.0, "dedo"), (2.0, "senala")]); actor(e, "mama", (1.35, -.05, 0), -42, [(0, "cintura"), (1.4, "dos")])
