"""Personaje recortado y pasado a trama de serigrafía: python personaje.py <sets> -> personaje_trama.png"""
import sys, os; A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A+"/../../motor")
from piezas import *
S = sys.argv[1]; W_, H_ = 1500, 1700; m = Motor(S, W_, H_, 4); abre_elenco(S+"/luo.npz"); s = m.set("nucleo"); s["fijo"] = s["piso"] = None; s["mov"] = {}; s["lut"].write(np.zeros((256, 1, 3), 'f2').tobytes())
def f(plano):
    e = Escena(0, 0.); e.T = 0; e.lugar = "nucleo"; e.exp = 3.4 if not plano else 1; e.borde = (.9, .9, .9) if not plano else (0, 0, 0); e.bloom = 0; e.vin = 0; e.ks = .7; e.radio = 1.2; e.centro = V(0, 0, 1.3); e.dir_luz = (-.8, -.7, .9); e.camara(V(-.5, -4.2, 1.42), V(0, 0, 1.30), 17.5)
    actor(e, "luod", (0, 0, 0), 4, ((.13, -.235, 1.16), (-.12, -.255, 1.20)), (-4, -2, 0), t=0, plano=plano, tinte=(1, 1, 1) if not plano else (400, 400, 400)); return np.asarray(Image.frombytes("RGB", (W_, H_), m.cuadro(e)).convert("RGB")).astype('f4')/255
a, k = f(0), f(9.)[..., :].max(-1) > .25; Image.fromarray((a*255).astype('u1')).save("/tmp/claude-0/s/947719347072/scratchpad/fly/pj.png"); Image.fromarray((k*255).astype('u1')).save("/tmp/claude-0/s/947719347072/scratchpad/fly/pjm.png")
g = a@np.array([.3, .59, .11]); r = (a[..., 0]-a[..., 1] > .33) & (a[..., 0] > .55) & (a[..., 2] < a[..., 0]*.55) & (a[..., 1] < a[..., 0]*.5); z = 2
from PIL import ImageFilter
up = lambda q: np.asarray(Image.fromarray((np.clip(q, 0, 1)*255).astype('u1')).resize((W_*z, H_*z), Image.LANCZOS)).astype('f4')/255
G, K, R_ = up(g), up(k.astype('f4')) > .5, up(r.astype('f4')) > .5; K = np.asarray(Image.fromarray((K*255).astype('u1')).filter(ImageFilter.MinFilter(17)).filter(ImageFilter.MaxFilter(17))) > 127; G = np.clip((G-.10)/.62, 0, 1)**.85; y, x = np.mgrid[0:H_*z, 0:W_*z]; p = 15.; u, v = (x+y)/2**.5, (x-y)/2**.5; c = (np.cos(u*2*np.pi/p)+np.cos(v*2*np.pi/p))/4+.5; luz = G > np.clip(c*.86+.07, 0, 1)
o = np.zeros((H_*z, W_*z, 4), 'u1'); o[K] = (10, 18, 48, 255); o[K & luz] = (240, 233, 220, 255); o[K & R_] = (43, 102, 255, 255); Image.fromarray(o).resize((W_, H_), Image.LANCZOS).save(A+"/personaje_trama.png")
