"""Objetos pequeños para las tomas de mesa: mini Luo, monedas, casa, flecha y etiquetas. Cada uno devuelve un 'empty' para animarlo."""
from kit import *
def _vacio(loc, n, esc=1.0):
    e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.location = loc; e.scale = (esc,)*3; return e
def _armar(loc, n, f, esc=1.0):
    k = Kit(); k.grupo("p"); e = _vacio(loc, n, esc); k.grupos["p"] = e; f(k); k.cerrar(); return e
def ficha(loc, color="#C62828", cabeza="#C9CDD6", esc=1.0, luo=False):
    def f(k):
        c, h, d = mat(color, .55), mat(cabeza, .3, metal=.3), mat("#222428", .5)
        k.cil((0, 0, .008), .045, .016, c, 14); k.cil((0, 0, .06), .04, .09, c, 14, r2=.024); k.ico((0, 0, .128), .032, h, sub=2)
        if luo:
            for i in range(10): a, b = math.pi*i/10, math.pi*(i+1)/10; k.tubo((math.cos(a)*.036, 0, .13+math.sin(a)*.036), (math.cos(b)*.036, 0, .13+math.sin(b)*.036), .005, d)
            for x in (-1, 1): k.cil((x*.034, 0, .128), .013, .012, d, 10, (0, R(90), 0))
            for j in range(5): k.tubo(((j-2)*.009, .004, .15), ((j-2)*.017, .012, .185-abs(j-2)*.004), .012, h, .001, 4)
    return _armar(loc, "ficha", f, esc)
def mini_luo(loc, esc=1.0): return ficha(loc, esc=esc, luo=True)
def monedas(loc, n=5, esc=1.0):
    rnd = random.Random(n); return _armar(loc, "monedas", lambda k: [k.cil((rnd.uniform(-.004, .004), rnd.uniform(-.004, .004), .006+i*.012), .034, .0105, mat("#F4B92E", .3, .25, metal=.6), 12) for i in range(n)], esc)
def casa(loc, esc=1.0):
    def f(k): k.caja((0, 0, .035), (.09, .08, .07), mat("#FFFFFF", .5)); k.cil((0, 0, .1), .08, .06, mat("#D9534F", .7), 4, (0, 0, R(45)), r2=.001); k.caja((0, -.041, .02), (.022, .005, .04), mat("#222428", .5))
    return _armar(loc, "casa", f, esc)
def flecha(loc, color="#1FA64A", esc=1.0):
    return _armar(loc, "flecha", lambda k: (k.caja((0, 0, .07), (.04, .03, .14), mat(color, .5, .6)), k.cil((0, 0, .175), .06, .07, mat(color, .5, .6), 4, (0, 0, R(45)), r2=.001)), esc)
def etiqueta(t, tam, loc, color="#1FA64A", letra="#FFFFFF"):
    w, h = len(t)*tam*.68 + tam*.8, tam*1.6; e = _armar(loc, "et_"+t[:8], lambda k: k.caja((0, 0, 0), (w, .008, h), mat(color, .6, .08)))
    o = Kit().texto(t, tam, (0, -.007, 0), mat(letra, .5, 1)); o.parent = e; return e
