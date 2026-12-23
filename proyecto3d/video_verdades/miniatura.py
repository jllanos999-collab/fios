"""Miniatura de YouTube (1280x720): python miniatura.py <sets> <carpeta>"""
import sys
from direccion import *
S, D = sys.argv[1:3]; m = Motor(S, 2560, 1440, 4); abre_elenco(S+"/luo.npz"); abre_letras(S+"/letras.npz")
def base(e, fov=27):
    lug(e, "datos", dof=0, vin=.35, exp=2.1); e.camara(V(0, -5.0, 1.42), V(0, 0, 1.41), fov); r = random.Random(3)
    actor(e, "luo", (0, -1.75, 0), 0, "cruza", (0, -3, 0), t=.4); actor(e, "bruno", (-1.36, .1, 0), 14, "cabeza", (0, 2, 0), t=.4, tam=1.02); actor(e, "leo", (1.36, .1, 0), -14, "cruza", (-6, -2, 0), t=.4, tam=1.02)
    for x, z, g in ((-1.98, 1.95, 30), (-1.9, 1.5, -20), (-.78, 1.93, -35), (-.72, 1.42, 15), (-2.02, 1.05, 12), (-.8, .98, 40), (-1.45, 2.12, -12)): P(e, ("papel", "sobre_")[int(x*100) % 2], T(x, -.25+r.uniform(-.1, .1), z)@Ry(g)@Rx(75)@Es(1.15))
    for i, x in enumerate((.72, 2.0, 1.72)): monedas(e, (x, .75-.3*(i == 1), 0), (38, 46, 54)[i], 1, i)
def a(e): base(e); letra(e, "7 VERDADES", 960, 142, 212, a=1); barra(e, 960, 938, 1500, 200, ROJO, 1, 26); letra(e, "QUE NADIE TE CUENTA", 960, 934, 126, a=1)
def b(e): base(e, 25); letra(e, "ENDEUDADO", 330, 905, 104, "#FF6A62"); letra(e, "LIBRE", 1610, 905, 130, "#6BE0A6"); letra(e, "7 VERDADES", 960, 130, 200)
for n, f in (("a", a), ("b", b)):
    e = Escena(10, .4); e.T = 700.; f(e); im = Image.frombytes("RGB", (2560, 1440), m.cuadro(e)).resize((1280, 720), Image.LANCZOS); im.save(f"{D}/mini_{n}.jpg", quality=93)
