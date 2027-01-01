"""Motor rápido de Luo Finanzas: dibuja escenarios con luz precalculada, personajes, objetos y gráficos."""
import moderngl, numpy as np, math, os, sys, random, functools
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1920, 1080, 24
V = lambda *a: np.array(a, 'f8'); rad = math.radians
def hexl(h): h = h.lstrip('#'); return tuple((int(h[i:i+2], 16)/255)**2.2 for i in (0, 2, 4))
def hexs(h, a=255): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))+(int(a),)
# ---------- matemáticas ----------
def T(x=0, y=0, z=0):
    if hasattr(x, "__len__"): x, y, z = x
    m = np.eye(4); m[:3, 3] = (x, y, z); return m
def Es(s): m = np.eye(4); m[0, 0], m[1, 1], m[2, 2] = (s, s, s) if np.isscalar(s) else s; return m
def Rx(a): c, s = math.cos(rad(a)), math.sin(rad(a)); m = np.eye(4); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m
def Ry(a): c, s = math.cos(rad(a)), math.sin(rad(a)); m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m
def Rz(a): c, s = math.cos(rad(a)), math.sin(rad(a)); m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m
def nor(v): return v/max(np.linalg.norm(v), 1e-9)
def rot_ab(a, b):
    a, b = nor(a), nor(b); v = np.cross(a, b); c = float(a@b)
    if c < -.9999: q = nor(np.cross(a, V(1, 0, .01))); return 2*np.outer(q, q)-np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
def sobre(R, p): return T(*p)@R@T(*[-x for x in p])
def mirar(ojo, obj, giro=0):
    f = nor(np.asarray(obj, 'f8')-np.asarray(ojo, 'f8')); s = nor(np.cross(f, V(0, 0, 1))); u = np.cross(s, f); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, u, -f; return Rz(giro)@m@T(*[-x for x in ojo])
def persp(fov, asp, n=.05, f=300): t = 1/math.tan(rad(fov)/2); m = np.zeros((4, 4)); m[0, 0], m[1, 1], m[2, 2], m[2, 3], m[3, 2] = t/asp, t, (f+n)/(n-f), 2*f*n/(n-f), -1; return m
def lim(x, a=0., b=1.): return max(a, min(b, x))
def suave(x): x = lim(x); return x*x*(3-2*x)
def rampa(t, a, b): return suave((t-a)/(b-a)) if b > a else float(t >= a)
def sale(t, a, d=.35): x = lim((t-a)/d); return 1-(1-x)**3                      # entra rápido y frena
def rebote(t, a, d=.45):
    x = (t-a)/d
    if x <= 0: return 0.
    if x >= 1: return 1.
    return 1+2.2*(x-1)**3+1.2*(x-1)**2
def mix(a, b, u): return a+(b-a)*u
def ruido(t, s=0): return math.sin(t*1.3+s*2.1)*.5+math.sin(t*2.17+s*5.3)*.3+math.sin(t*.53+s)*.2
# ---------- mallas ----------
class Malla:
    """Triángulos planos con color, emisión, metal y hueso."""
    def __init__(s): s.d = []
    def tri(s, P, c, emi=0, met=0, h=0):
        P = np.asarray(P, 'f8').reshape(-1, 3, 3); n = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); L = np.linalg.norm(n, axis=1); ok = L > 1e-12; P, n = P[ok], n[ok]/L[ok, None]; c = hexl(c) if isinstance(c, str) else c; k = len(P)*3
        s.d.append(np.c_[P.reshape(-1, 3), np.repeat(n, 3, 0), np.tile([*c[:3], emi, met, h], (k, 1))]); return s
    def poli(s, pts, c, M=None, **k):
        p = np.asarray(pts, 'f8'); p = p if M is None else p@M[:3, :3].T+M[:3, 3]; return s.tri([[p[0], p[i], p[i+1]] for i in range(1, len(p)-1)], c, **k)
    def caja(s, loc, tam, c, rot=None, **k):
        x, y, z = [a/2 for a in tam]; v = np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]); M = T(*loc)@(np.eye(4) if rot is None else rot); v = v@M[:3, :3].T+M[:3, 3]
        return s.tri([v[list(t)] for t in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))], c, **k)
    def cil(s, loc, r, alto, c, v=16, rot=None, r2=None, **k):
        r2 = r if r2 is None else r2; M = T(*loc)@(np.eye(4) if rot is None else rot); a = [2*math.pi*i/v+(math.pi/4 if v == 4 else 0) for i in range(v+1)]; t = []
        for i in range(v):
            A, B = (r*math.cos(a[i]), r*math.sin(a[i]), -alto/2), (r*math.cos(a[i+1]), r*math.sin(a[i+1]), -alto/2); C, D = (r2*math.cos(a[i]), r2*math.sin(a[i]), alto/2), (r2*math.cos(a[i+1]), r2*math.sin(a[i+1]), alto/2)
            t += [(A, B, D), (A, D, C), ((0, 0, -alto/2), B, A), ((0, 0, alto/2), C, D)]
        P = np.array(t).reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; return s.tri(P, c, **k)
    def tubo(s, a, b, r, c, r2=None, v=8, **k):
        a, b = np.asarray(a, 'f8'), np.asarray(b, 'f8'); m = np.eye(4); m[:3, :3] = rot_ab(V(0, 0, 1), b-a); return s.cil((a+b)/2, r, np.linalg.norm(b-a), c, v=v, rot=m, r2=r2, **k)
    def ico(s, loc, r, c, esc=(1, 1, 1), sub=1, **k):
        g = (1+5**.5)/2; v = [nor(V(*p)) for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
        F = [(v[a], v[b], v[c_]) for a, b, c_ in ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))]
        for _ in range(sub): F = [q for a, b, c_ in F for ab, bc, ca in [(nor(a+b), nor(b+c_), nor(c_+a))] for q in ((a, ab, ca), (b, bc, ab), (c_, ca, bc), (ab, bc, ca))]
        return s.tri(np.array(F).reshape(-1, 3)*r*np.array(esc)+np.array(loc), c, **k)
    def une(s, otra, M=np.eye(4), h=None):
        a = otra.arr().astype('f8').copy(); a[:, :3] = a[:, :3]@M[:3, :3].T+M[:3, 3]; n = a[:, 3:6]@np.linalg.inv(M[:3, :3]); a[:, 3:6] = n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        if h is not None: a[:, 11] = h
        s.d.append(a); return s
    def arr(s): return np.concatenate(s.d).astype('f4') if s.d else np.zeros((0, 12), 'f4')
# ---------- personajes ----------
HUE = ["hips", "spine", "chest", "neck", "head", "upperarm.L", "forearm.L", "hand.L", "thigh.L", "shin.L", "foot.L", "upperarm.R", "forearm.R", "hand.R", "thigh.R", "shin.R", "foot.R"]; HI = {n: i for i, n in enumerate(HUE)}
ART = {}
for _s, _x in (("L", 1), ("R", -1)): ART.update({"sh"+_s: V(_x*.24, 0, 1.38), "el"+_s: V(_x*.33, 0, 1.10), "wr"+_s: V(_x*.40, -.01, .86), "hd"+_s: V(_x*.43, -.015, .74), "hp"+_s: V(_x*.11, 0, .9), "kn"+_s: V(_x*.13, 0, .5), "an"+_s: V(_x*.15, 0, .1)})
def ik(a, b, meta, l1, l2, polo):
    d = meta-a; D = lim(np.linalg.norm(d), abs(l1-l2)+.01, l1+l2-.004); u = nor(d); x = (l1*l1-l2*l2+D*D)/(2*D); h = math.sqrt(max(l1*l1-x*x, 0)); p = polo-a; p = nor(p-u*(p@u)); return a+u*x+p*h, a+u*D
def pose_huesos(raiz=np.eye(4), R=None, L=None, cabeza=(0, 0, 0), pecho=(0, 0, 0), sentado=0., pies=None, codoR=None, codoL=None, art=None):
    """R/L: mano en coordenadas del personaje (frente -Y). cabeza/pecho: (giro, inclinación, ladeo) en grados."""
    A_ = art or ART; B = np.tile(np.eye(4), (17, 1, 1)); base = raiz@T(0, 0, -.40*sentado); gy, gp, gr = pecho; C = sobre(Rz(gy)@Rx(gp)@Ry(gr), (0, 0, 1.0)); hy, hp, hr = cabeza; Cb = C@sobre(Rz(hy)@Rx(hp)@Ry(hr), (0, 0, 1.5)); Ci = np.linalg.inv(C)
    for n in ("hips", "spine"): B[HI[n]] = base
    for n in ("chest", "neck"): B[HI[n]] = base@C
    B[HI["head"]] = base@Cb
    for s, x, meta, codo in (("L", 1, L, codoL), ("R", -1, R, codoR)):
        sh, el, hd = A_["sh"+s], A_["el"+s], A_["hd"+s]
        meta = V(x*.37, -.10, .74) if meta is None else np.asarray(meta, 'f8'); m = (Ci@np.r_[meta, 1])[:3]; po = V(x*.62, .30, .95) if codo is None else np.asarray(codo, 'f8')
        e, h = ik(sh, None, m, np.linalg.norm(el-sh), np.linalg.norm(hd-el), po); U = np.eye(4); U[:3, :3] = rot_ab(el-sh, e-sh); U[:3, 3] = sh-U[:3, :3]@sh; Fo = np.eye(4); Fo[:3, :3] = rot_ab(hd-el, h-e); Fo[:3, 3] = e-Fo[:3, :3]@el
        B[HI["upperarm."+s]] = base@C@U; B[HI["forearm."+s]] = B[HI["hand."+s]] = base@C@Fo
        hpj, kn, an = A_["hp"+s], A_["kn"+s], A_["an"+s]
        if sentado > 0 or pies is not None:
            pie = V(x*.15, -.42*sentado, .1+.40*sentado) if pies is None else np.asarray(pies[s], 'f8')+V(0, 0, .40*sentado); k, a_ = ik(hpj, None, pie, np.linalg.norm(kn-hpj), np.linalg.norm(an-kn), V(x*.16, -3, 1.2)); Q = np.eye(4); Q[:3, :3] = rot_ab(kn-hpj, k-hpj); Q[:3, 3] = hpj-Q[:3, :3]@hpj; Z = np.eye(4); Z[:3, :3] = rot_ab(an-kn, a_-k); Z[:3, 3] = k-Z[:3, :3]@kn
            B[HI["thigh."+s]] = base@Q; B[HI["shin."+s]] = base@Z; B[HI["foot."+s]] = base@T(*(a_-an))
        else:
            for n in ("thigh.", "shin.", "foot."): B[HI[n+s]] = base
    return B
def cargar_luo(ruta):
    z = np.load(ruta); hu = np.array([HI[n] for n in z["huesos"]])[z["hueso"]]; col = z["color"][z["mat"]]; return dict(a=np.c_[z["p"], z["n"], col[:, :5], hu].astype('f4'), mat=np.array([m.replace("c_", "") for m in z["mats"]])[z["mat"]], h=hu)
def persona(luo, colores, extra=None, quita=("silver", "grey")):
    """Otro personaje con el mismo cuerpo: colores por parte y accesorios. Sin audífonos ni guantes."""
    a = luo["a"].copy(); m, h = luo["mat"], luo["h"]; hd = h == HI["head"]; ok = ~(hd & np.isin(m, ("silver", "grey", "boot"))); tri = np.repeat(ok.reshape(-1, 3).all(1), 3)
    c = dict(colores); manos = np.isin(h, (HI["hand.L"], HI["hand.R"])) & (m == "black")
    for parte, col in c.items():
        if parte == "manga": q = np.isin(h, (HI["forearm.L"], HI["forearm.R"])) & (m == "skin")
        elif parte == "manos": q = manos
        else: q = (m == parte) & (~manos if parte == "black" else True)
        a[q, 6:9] = hexl(col)
    if "manos" not in c: a[manos, 6:9] = hexl(c.get("skin", "#F2C9A0"))
    M = Malla(); M.d.append(a[tri]); 
    if extra: extra(M)
    return M
# ---------- motor ----------
GL_COMUN = '''#version 330
uniform mat4 VP; uniform mat4 LVP; uniform vec3 ojo; uniform vec4 corte;
'''
SH = 'uniform vec3 sh[9]; vec3 irr(vec3 n){return max(sh[0]+sh[1]*n.x+sh[2]*n.y+sh[3]*n.z+sh[4]*n.x*n.y+sh[5]*n.y*n.z+sh[6]*(3.*n.z*n.z-1.)+sh[7]*n.x*n.z+sh[8]*(n.x*n.x-n.y*n.y),vec3(0.));}\n'
SOMBRA = '''uniform sampler2DShadow smap; uniform float ks;
float sombra(vec3 p,vec3 n){vec4 q=LVP*vec4(p+n*.012,1.);vec3 s=q.xyz*.5+.5;if(ks<=0.||any(lessThan(s,vec3(0.)))||any(greaterThan(s,vec3(1.))))return 1.;float a=0.;float r=1.6/1024.;a+=texture(smap,vec3(s.xy+vec2(-r,-r*.4),s.z-.002));a+=texture(smap,vec3(s.xy+vec2(r*.4,-r),s.z-.002));a+=texture(smap,vec3(s.xy+vec2(r,r*.4),s.z-.002));a+=texture(smap,vec3(s.xy+vec2(-r*.4,r),s.z-.002));return a*.25;}
'''
class Motor:
    def __init__(s, carpeta, w=W, h=H, ms=4):
        s.c = c = moderngl.create_standalone_context(backend='egl'); s.w, s.h, s.dir = w, h, carpeta; s.cache = {}; s.tex = {}; s.sets = {}
        s.fb = c.framebuffer([c.renderbuffer((w, h), 4, samples=ms, dtype='f2')], c.depth_renderbuffer((w, h), samples=ms)); s.hdr = c.texture((w, h), 4, dtype='f2'); s.dep = c.depth_texture((w, h)); s.dep.compare_func = ''; s.res = c.framebuffer([s.hdr], s.dep)
        s.et = c.texture((w//2, h//2), 4, dtype='f2'); s.et.repeat_x = s.et.repeat_y = False; s.fe = c.framebuffer([s.et], c.depth_renderbuffer((w//2, h//2))); s.q = [(c.texture((w//4, h//4), 4, dtype='f2')) for _ in range(4)]; [setattr(t, r_, False) for t in s.q+[s.hdr] for r_ in ('repeat_x', 'repeat_y')]; s.qf = [c.framebuffer([t]) for t in s.q]; s.ldr = c.texture((w, h), 3); s.sal = c.framebuffer([s.ldr])
        s.sm = c.depth_texture((1024, 1024)); s.sm.compare_func = '<='; s.sm.repeat_x = s.sm.repeat_y = False; s.smf = c.framebuffer(depth_attachment=s.sm)
        s.pf = c.program(vertex_shader=GL_COMUN+'''in vec3 p; in vec3 n; in vec3 col; in vec2 em; in vec2 uv; out vec3 P,N,C; out vec2 E,U; void main(){P=p;N=n;C=col;E=em;U=uv;gl_Position=VP*vec4(p,1.);gl_ClipDistance[0]=dot(corte,vec4(p,1.));}''',
            fragment_shader=GL_COMUN+SOMBRA+'''in vec3 P,N,C; in vec2 E,U; out vec4 o; uniform sampler2D luz; uniform float exp0; uniform float emi; uniform float alfa; uniform vec3 niebla; uniform float kn; uniform sampler2D refl; uniform float krefl; uniform vec2 pant; void main(){vec3 L=texture(luz,U).rgb;L*=mix(1.-ks,1.,sombra(P,N));vec3 c=C*L+C*E.x*emi;if(E.y>.01){vec3 r=reflect(normalize(P-ojo),N);c+=C*E.y*L*(.35+.9*pow(max(r.z*.6+.4,0.),3.));}c*=exp0;if(krefl>0.){vec2 q=gl_FragCoord.xy/pant;float y=1./pant.y;vec3 m=(texture(refl,q).rgb*2.+texture(refl,q+vec2(y*2.,y*3.)).rgb+texture(refl,q-vec2(y*2.,y*3.)).rgb+texture(refl,q+vec2(-y*3.,y*6.)).rgb+texture(refl,q+vec2(y*3.,-y*6.)).rgb)/6.;float f=pow(1.-max(normalize(ojo-P).z,0.),4.);c+=min(m,vec3(6.))*krefl*(.35+1.6*f);}float d=length(P-ojo);c=mix(c,niebla,1.-exp(-d*kn));o=vec4(c,alfa);}''')
        s.pd = c.program(vertex_shader=GL_COMUN+'''uniform mat4 M; uniform mat4 B[17]; uniform int piel; in vec3 p; in vec3 n; in vec3 col; in vec2 em; in float hu; out vec3 P,N,C; out vec2 E; mat4 hueso(float x){int k=int(x+.5);mat4 a=B[k%32];float w=float(k/1024)/8.;return w>0.?a*(1.-w)+B[(k/32)%32]*w:a;} void main(){mat4 m=piel==1?hueso(hu):M;vec4 q=m*vec4(p,1.);P=q.xyz;N=transpose(inverse(mat3(m)))*n;C=col;E=em;gl_Position=VP*q;gl_ClipDistance[0]=dot(corte,q);}''',
            fragment_shader=GL_COMUN+SH+SOMBRA+'''in vec3 P,N,C; in vec2 E; out vec4 o; uniform float exp0; uniform float alfa; uniform vec3 borde; uniform vec3 tinte; uniform float plano; uniform vec3 niebla; uniform float kn; uniform int facetas; void main(){vec3 n=normalize(N);vec3 v=normalize(ojo-P);if(facetas==1){vec3 g=normalize(cross(dFdx(P),dFdy(P)));n=dot(g,v)<0.?-g:g;}vec3 L=irr(n)*mix(1.-ks,1.,sombra(P,n));if(plano>0.)L=vec3(plano);vec3 c=C*tinte*(L+E.x);float f=pow(1.-max(dot(n,v),0.),3.);c+=borde*f*max(.25+n.z*.75,0.);if(E.y>.01){vec3 r=reflect(-v,n);c+=C*E.y*irr(r)*(.5+1.6*pow(max(r.z,0.),6.));}c*=exp0;float d=length(P-ojo);c=mix(c,niebla,1.-exp(-d*kn));o=vec4(c,alfa);}''')
        s.ps = c.program(vertex_shader='''#version 330
uniform mat4 LVP; uniform mat4 M; uniform mat4 B[17]; uniform int piel; in vec3 p; in float hu; mat4 hueso(float x){int k=int(x+.5);mat4 a=B[k%32];float w=float(k/1024)/8.;return w>0.?a*(1.-w)+B[(k/32)%32]*w:a;} void main(){mat4 m=piel==1?hueso(hu):M;gl_Position=LVP*m*vec4(p,1.);}''', fragment_shader='#version 330\nvoid main(){}')
        VS = '#version 330\nout vec2 u; void main(){vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2);u=q;gl_Position=vec4(q*2.-1.,.99999,1.);}'
        s.pc = c.program(vertex_shader=VS, fragment_shader='#version 330\nin vec2 u; out vec4 o; uniform mat4 iVP; uniform vec3 ojo; uniform sampler2D lut; uniform float exp0; void main(){vec4 a=iVP*vec4(u*2.-1.,1.,1.);vec3 d=normalize(a.xyz/a.w-ojo);o=vec4(texture(lut,vec2(clamp(d.z,0.,1.),.5)).rgb*exp0,1.);}')
        s.pb = c.program(vertex_shader=VS, fragment_shader='''#version 330
in vec2 u; out vec4 o; uniform sampler2D t; uniform vec2 d; uniform float um; void main(){if(um>=0.){vec3 c=vec3(0.);for(int i=0;i<2;i++)for(int j=0;j<2;j++)c+=min(texture(t,u+(vec2(i,j)-.5)*d*2.).rgb,vec3(12.));c*=.25;float l=max(c.r,max(c.g,c.b));o=vec4(c*max(l-um,0.)/max(l,1e-4),1.);}
else{vec3 c=texture(t,u).rgb*.227;float w[4]=float[4](.1945,.1216,.054,.0162);for(int i=1;i<5;i++){c+=texture(t,u+d*float(i)*1.3).rgb*w[i-1];c+=texture(t,u-d*float(i)*1.3).rgb*w[i-1];}o=vec4(c,1.);}}''')
        s.pp = c.program(vertex_shader=VS.replace('out vec2 u','out vec2 v').replace('u=q','v=q'), fragment_shader='''#version 330
in vec2 v; out vec4 o; uniform sampler2D t,bl,des,dep; uniform float foco,cdof,kbl,semilla,vin,osc; uniform vec3 tin;
vec3 agx(vec3 c){c=mat3(.842479062,.042328242,.042375655,.0784336,.878468636,.0784336,.079223745,.079166127,.879142974)*c;c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.);vec3 a=c*c,b=a*a;c=15.5*b*a-40.14*b*c+31.96*b-6.868*a*c+.4298*a+.1191*c-.00232;
c=pow(max(c,0.),vec3(1.18));float l=dot(c,vec3(.2126,.7152,.0722));c=l+1.28*(c-l);return clamp(mat3(1.196879,-.0528968,-.0529716,-.0980209,1.151903,-.0980434,-.0990297,-.0989612,1.1510737)*c,0.,1.);}
void main(){vec2 u=vec2(v.x,1.-v.y);vec3 c=texture(t,u).rgb;if(cdof>0.){float z=texture(dep,u).r;float d=2.*.05*300./(300.05-(z*2.-1.)*299.95);float k=clamp(cdof*abs(1./foco-1./d)*foco-.12,0.,1.);c=mix(c,texture(des,u).rgb,k);}
c+=texture(bl,u).rgb*kbl;c=agx(c*tin);vec2 q=u-.5;c*=1.-vin*dot(q,q)*1.6;float g=fract(sin(dot(gl_FragCoord.xy+semilla,vec2(12.9898,78.233)))*43758.5453);c+=(g-.5)*.012;o=vec4(c*osc,1.);}''')
        s.p2 = c.program(vertex_shader='#version 330\nuniform vec4 r; uniform vec2 S; uniform float g; uniform vec4 cl; out vec2 u; void main(){vec2 q=vec2(gl_VertexID&1,(gl_VertexID>>1)&1);q=mix(cl.xy,cl.zw,q);u=vec2(q.x,q.y);vec2 p=(q-.5)*r.zw;float a=cos(g),b=sin(g);p=vec2(a*p.x-b*p.y,b*p.x+a*p.y)+r.xy;gl_Position=vec4(p.x/S.x*2.-1.,p.y/S.y*2.-1.,0.,1.);}', fragment_shader='#version 330\nin vec2 u; out vec4 o; uniform sampler2D t; uniform float a; void main(){vec4 c=texture(t,u);o=vec4(c.rgb,c.a*a);}')
        s.nada = c.vertex_array(s.pc, []); s.vb = c.vertex_array(s.pb, []); s.vp_ = c.vertex_array(s.pp, []); s.v2 = c.vertex_array(s.p2, []); s.blanco = c.texture((1, 1), 3, np.ones(3, 'f2').tobytes(), dtype='f2')
    def malla(s, clave, f):
        """f() -> Malla; se sube una sola vez."""
        if clave not in s.cache:
            m = f() if callable(f) else f; a = m.arr() if isinstance(m, Malla) else m; b = s.c.buffer(a.tobytes()); s.cache[clave] = (s.c.vertex_array(s.pd, [(b, '3f 3f 3f 2f 1f', 'p', 'n', 'col', 'em', 'hu')]), s.c.vertex_array(s.ps, [(b, '3f 32x 1f', 'p', 'hu')]) if len(a) else None)
        return s.cache[clave]
    def set(s, n):
        if n not in s.sets:
            z = np.load(os.path.join(s.dir, n+".npz")); c = s.c; r = {}; p, no, m, uv = z["fijo_p"], z["fijo_n"], z["fijo_m"], z["fijo_uv"]; a = np.c_[p, no, m[:, :3], m[:, 3:5], uv].astype('f4'); tri = a.reshape(-1, 3, 13); piso = ((tri[:, :, 2] < .065) & (tri[:, :, 2] > -.06) & (tri[:, :, 5] > .95)).all(1)
            va = lambda x: c.vertex_array(s.pf, [(c.buffer(x.reshape(-1, 13).tobytes()), '3f 3f 3f 2f 2f', 'p', 'n', 'col', 'em', 'uv')]) if len(x) else None
            r["fijo"], r["piso"] = va(tri[~piso]), va(tri[piso]); L = z["luz"]; r["luz"] = c.texture(L.shape[1::-1], 3, L.astype('f2').tobytes(), dtype='f2'); r["lut"] = c.texture((256, 1), 3, z["cielo"].astype('f2').tobytes(), dtype='f2'); r["lut"].repeat_x = r["lut"].repeat_y = False; r["sondas"], r["sh"] = z["sondas"], z["sh"]; r["mov"] = {}
            for k in z.files:
                if k.endswith("_p") and k[:3] in ("mov", "vid"): q = k[:-2]; m = z[q+"_m"]; s.malla(n+q, np.c_[z[k], z[q+"_n"], m[:, :5], np.zeros(len(m))].astype('f4')); r["mov"][q] = (n+q, float(m[:, 5].mean()))
            s.sets[n] = r
        return s.sets[n]
    def cuadro(s, e):
        """Dibuja una Escena y devuelve los bytes RGB."""
        c = s.c; S = s.set(e.lugar) if e.lugar else None; mat = lambda M: np.asarray(M, 'f4').T.tobytes(); fov = e.fov; VP = persp(fov, s.w/s.h)@mirar(e.ojo, e.obj, e.giro); e.VP = VP
        # luz dominante para sombras de personajes y objetos
        foco = np.asarray(e.centro if e.centro is not None else e.obj, 'f8'); sh = s._sh(S, foco); d = np.array([sh[1].sum(), sh[2].sum(), sh[3].sum()]); d = nor(d+V(0, 0, .35*np.linalg.norm(d)+1e-3)) if e.dir_luz is None else nor(V(*e.dir_luz)); d[2] = max(d[2], .45); d = nor(d); R = e.radio
        Vl = mirar(foco+d*8, foco) if abs(d[2]) < .99 else mirar(foco+nor(d+V(.02, .02, 0))*8, foco); O = np.diag([1/R, 1/R, -1/8., 1.]); O[2, 3] = -1.0; LVP = O@Vl
        s.smf.use(); s.smf.clear(depth=1.); c.enable(c.DEPTH_TEST); c.disable(c.BLEND); s.ps['LVP'].write(mat(LVP)); dibu = [x for x in e.dib if x["alfa"] >= .99 and x["som"]]
        for x in dibu: s._uni(s.ps, x); s.malla(x["k"], x["f"])[1].render()
        s.fb.use(); s.fb.clear(*[v for v in (0, 0, 0)], 1., depth=1.)
        def pase(VP_, corte, espejo):
            des = s.fe if espejo else s.fb; c.disable(c.BLEND)
            if S and not espejo or (S and e.espejo_set):
                p = s.pf; S["luz"].use(0); s.sm.use(1); p['luz'] = 0; p['smap'] = 1; p['VP'].write(mat(VP_)); p['LVP'].write(mat(LVP)); p['ojo'] = tuple(e.ojo); p['corte'] = corte; p['exp0'] = e.exp; p['emi'] = e.emi; p['ks'] = e.ks; p['alfa'] = 1.; p['krefl'] = 0.; p['niebla'] = e.niebla; p['kn'] = e.kn
                if S["fijo"]: S["fijo"].render()
            p = s.pd; p['VP'].write(mat(VP_)); p['LVP'].write(mat(LVP)); p['ojo'] = tuple(e.ojo); p['corte'] = corte; p['exp0'] = e.exp; s.sm.use(1); p['smap'] = 1; p['niebla'] = e.niebla; p['kn'] = e.kn
            for x in sorted(e.dib, key=lambda q: q["alfa"] < .99):
                if x["alfa"] < .99: c.enable(c.BLEND); des.depth_mask = False
                else: c.disable(c.BLEND); des.depth_mask = True
                s._uni(p, x); M0 = x["M"] if x["B"] is None else x["B"][2]; p['sh'].write((s._sh(S, M0[:3, 3]+V(0, 0, x["dz"]))*x["kl"]).astype('f4').tobytes()); p['alfa'] = x["alfa"]; p['borde'] = x["borde"] if x["borde"] is not None else e.borde; p['tinte'] = x["tinte"]; p['plano'] = x["plano"]; p['facetas'] = int(x.get("fac", 0)); p['ks'] = e.ks if x["som"] else 0.; s.malla(x["k"], x["f"])[0].render()
            c.disable(c.BLEND); des.depth_mask = True
        if S: S["lut"].use(0); s.pc['lut'] = 0; s.pc['iVP'].write(mat(np.linalg.inv(VP))); s.pc['ojo'] = tuple(e.ojo); s.pc['exp0'] = e.exp*e.kcielo; s.fb.depth_mask = False; c.disable(c.DEPTH_TEST); s.nada.render(moderngl.TRIANGLES, vertices=3); c.enable(c.DEPTH_TEST); s.fb.depth_mask = True
        c.enable_direct(0x3000); c.blend_func = c.SRC_ALPHA, c.ONE_MINUS_SRC_ALPHA
        if e.espejo > 0 and S and S["piso"]: s.fe.use(); s.fe.clear(0, 0, 0, 1, depth=1.); pase(VP@np.diag([1, 1, -1, 1.]), (0, 0, 1, -.004), True); s.fb.use()
        pase(VP, (0, 0, 0, 1.), False)
        if S and S["piso"]:
            p = s.pf; S["luz"].use(0); s.sm.use(1); p['VP'].write(mat(VP)); p['corte'] = (0, 0, 0, 1.); p['ks'] = e.ks; p['alfa'] = 1.; p['exp0'] = e.exp; p['krefl'] = e.espejo; p['pant'] = (s.w, s.h)
            if e.espejo > 0: s.et.use(2); p['refl'] = 2
            S["piso"].render()
        c.disable_direct(0x3000); c.copy_framebuffer(s.res, s.fb); c.disable(c.DEPTH_TEST); tri = moderngl.TRIANGLES
        def b(i, t, d, um): s.qf[i].use(); t.use(0); s.pb['t'] = 0; s.pb['d'] = d; s.pb['um'] = um; s.vb.render(tri, vertices=3)
        px, py = 4/s.w, 4/s.h; b(0, s.hdr, (1/s.w, 1/s.h), 1.1); b(1, s.q[0], (px*1.6, 0), -1.); b(0, s.q[1], (0, py*1.6), -1.); b(1, s.q[0], (px*3.2, 0), -1.); b(0, s.q[1], (0, py*3.2), -1.)
        if e.dof > 0: b(2, s.hdr, (1/s.w, 1/s.h), 0.); b(3, s.q[2], (px, 0), -1.); b(2, s.q[3], (0, py), -1.)
        s.sal.use(); p = s.pp
        for i, (n, t) in enumerate((("t", s.hdr), ("bl", s.q[0]), ("des", s.q[2]), ("dep", s.dep))): t.use(i); p[n] = i
        p['foco'] = float(e.foco if e.foco else np.linalg.norm(np.asarray(e.ojo)-np.asarray(e.obj))); p['cdof'] = e.dof; p['kbl'] = e.bloom; p['semilla'] = float(e.i % 97); p['vin'] = e.vin; p['osc'] = e.osc; p['tin'] = e.tin; s.vp_.render(tri, vertices=3)
        c.enable(c.BLEND)
        for h in e.hud: s._sprite(h)
        c.disable(c.BLEND); return s.sal.read(components=3, alignment=1)
    def _sh(s, S, p):
        if S is None: a = np.zeros((9, 3), 'f4'); a[0] = .8; a[3] = .4; return a
        d = np.linalg.norm(S["sondas"]-np.asarray(p, 'f4'), axis=1); w = 1/(d+.05)**3; return np.tensordot(w/w.sum(), S["sh"], 1)
    def _uni(s, p, x):
        if x["B"] is not None: p['piel'] = 1; p['B'].write(x["B"].transpose(0, 2, 1).astype('f4').tobytes())
        else: p['piel'] = 0; p['M'].write(np.asarray(x["M"], 'f4').T.tobytes())
    def imagen(s, clave, f):
        if clave not in s.tex:
            if len(s.tex) > 500: [t.release() for t in s.tex.values()]; s.tex.clear()
            im = f().convert("RGBA"); t = s.c.texture(im.size, 4, im.tobytes()); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.repeat_x = t.repeat_y = False; s.tex[clave] = t
        return s.tex[clave]
    def _sprite(s, h):
        if h["a"] <= .003: return
        t = s.imagen(h["k"], h["f"]); t.use(0); p = s.p2; k = h["esc"]; r = s.w/1920; p['t'] = 0; p['r'] = (h["x"]*r, h["y"]*r, t.width*k*r/h["ss"], t.height*k*r/h["ss"]); p['S'] = (s.w, s.h); p['g'] = rad(h["g"]); p['a'] = lim(h["a"]); p['cl'] = h["cl"]; s.v2.render(moderngl.TRIANGLE_STRIP, vertices=4)
class Escena:
    """Todo lo que hay en un cuadro."""
    def __init__(s, i, t): s.i, s.t = i, t; s.lugar = None; s.ojo, s.obj, s.fov, s.giro = V(0, -4, 1.5), V(0, 0, 1.2), 32, 0; s.dib = []; s.hud = []; s.exp = 1.; s.emi = 1.; s.ks = .5; s.centro = None; s.radio = 2.6; s.dir_luz = None; s.espejo = 0.; s.espejo_set = True; s.dof = 0.; s.foco = None; s.bloom = .55; s.vin = .55; s.osc = 1.; s.borde = (.0, .0, .0); s.niebla = (0., 0., 0.); s.kn = 0.; s.kcielo = 1.; s.tin = (1., 1., 1.)
    def camara(s, ojo, obj, fov=32, giro=0): s.ojo, s.obj, s.fov, s.giro = np.asarray(ojo, 'f8'), np.asarray(obj, 'f8'), fov, giro
    def pon(s, k, f, M=np.eye(4), B=None, alfa=1., som=True, borde=None, tinte=(1, 1, 1), plano=0., kl=1., dz=0.): s.dib.append(dict(k=k, f=f, M=np.asarray(M), B=B, alfa=alfa, som=som, borde=borde, tinte=tinte, plano=plano, kl=kl, dz=dz))
    def sprite(s, k, f, x, y, a=1., esc=1., g=0, ss=1, cl=(0, 0, 1, 1)): s.hud.append(dict(k=k, f=f, x=x, y=y, a=a, esc=esc, g=g, ss=ss, cl=cl))
    def proyecta(s, p, w=1920, h=1080): q = persp(s.fov, w/h)@mirar(s.ojo, s.obj, s.giro)@np.r_[np.asarray(p, 'f8'), 1]; return (q[0]/q[3]*.5+.5)*w, (.5-q[1]/q[3]*.5)*h, q[3]
