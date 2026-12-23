"""Miniatura de YouTube (1280x720): python miniatura.py <sets> <carpeta>"""
import sys
from direccion import *
S, D = sys.argv[1:3]; m = Motor(S, 2560, 1440, 4); abre_elenco(S+"/luo.npz"); abre_letras(S+"/letras.npz")
def a(e):
    lug(e, "datos", dof=0, vin=.5); e.camara(V(0, -4.6, 1.25), V(0, 0, 1.18), 33); actor(e, "luo", (0, -.9, 0), 0, "cruza", (0, 0, 0), t=.4); actor(e, "bruno", (-1.75, .1, 0), 20, "cabeza", (0, 8, 0), t=.4); actor(e, "leo", (1.75, .1, 0), -20, "cruza", (-6, 0, 0), t=.4); r = random.Random(3)
    for i in range(16): P(e, ("papel", "sobre_")[i % 2], T(-1.75+r.uniform(-.75, .75), r.uniform(-.4, .5), r.uniform(.25, 2.2))@Rz(r.uniform(-60, 60))@Rx(r.uniform(20, 80))@Es(.9))
    for i in range(5): monedas(e, (1.05+i*.36, .55, 0), 8+i*5, 1, i)
    velo(e, .1); letra(e, "7 VERDADES", 960, 150, 225, a=1, ac="#FF4B45"); barra(e, 960, 930, 1240, 170, ROJO, 1, 24); letra(e, "QUE NADIE TE CUENTA", 960, 926, 104, a=1)
def b(e):
    lug(e, "datos", dof=0, vin=.5); e.camara(V(0, -4.3, 1.4), V(0, 0, 1.3), 33); actor(e, "luo", (.95, -.7, 0), -10, "senala", (0, 0, 0), t=.4); e.pon(("n",), lambda: Malla(), np.eye(4)) if False else None
    letra(e, "RICO", 90, 330, 380, AMBAR, al="l"); letra(e, "7 VERDADES QUE\nNADIE TE CUENTA", 100, 650, 118, al="l"); 
    for i in range(6): monedas(e, (-1.95+i*.36, -.2, 0), 4+i*3, 1, i)
for n, f in (("a", a), ("b", b)):
    e = Escena(10, .4); e.T = 700.; f(e); im = Image.frombytes("RGB", (2560, 1440), m.cuadro(e)).resize((1280, 720), Image.LANCZOS); im.save(f"{D}/mini_{n}.jpg", quality=93)
