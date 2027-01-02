"""Luo, versión nueva: malla facetada fiel al diseño de referencia, con pliegues que doblan en codos y rodillas.
python luo.py carpeta   -> luo2.npz (una malla por gesto de mano)"""
import sys, os, numpy as np, math
V = lambda *a: np.array(a, 'f8'); nor = lambda v: v/max(np.linalg.norm(v), 1e-9)
HUE = ["hips", "spine", "chest", "neck", "head", "upperarm.L", "forearm.L", "hand.L", "thigh.L", "shin.L", "foot.L", "upperarm.R", "forearm.R", "hand.R", "thigh.R", "shin.R", "foot.R"]; HI = {n: i for i, n in enumerate(HUE)}
ART = {}
for s, x in (("L", 1), ("R", -1)): ART.update({"sh"+s: V(x*.185, 0, 1.375), "el"+s: V(x*.30, 0, 1.14), "wr"+s: V(x*.40, -.01, .965), "hd"+s: V(x*.45, -.015, .87), "hp"+s: V(x*.095, 0, .9), "kn"+s: V(x*.125, 0, .53), "an"+s: V(x*.15, 0, .1)})
COL = dict(piel="#E0AC82", pielo="#B98560", pelo="#B9B3C2", pelo2="#9A94A8", rojo="#8F2429", rojo2="#6E181D", rojo3="#A12E32", negro="#1E1F23", negro2="#15161A", pant="#2B2B2F", rod="#1B1D22", bota="#26262A", suela="#17171A", gris="#6A6B70", plata="#D4D2D8", plata2="#9C9AA3", ojo="#08080A", guante="#212226")
COL.update(forro=COL["rojo2"], canto=COL["rojo3"], cejas=COL["piel"]); NEON = (0, 0); UNIFORME = False
def uniforme_dantes():
    """Uniforme del personaje de Dante's: pelo negro, chaqueta negra con circuitos azules y audífonos con luz."""
    global NEON, UNIFORME
    UNIFORME, NEON = True, (2.0, 0); COL.update(pelo="#23232B", pelo2="#17171D", rojo="#2A2B33", rojo2="#1C1D23", rojo3="#383A45", forro="#16389C", canto="#2B66FF", negro="#131317", plata="#30313A", plata2="#1D1E24", neon="#2B66FF", guante="#26272E")
def hexl(h): h = h.lstrip('#'); return tuple((int(h[i:i+2], 16)/255)**2.2 for i in (0, 2, 4))
def hue(a, b=None, w=0.):
    """Un hueso, o mezcla de dos (w = peso del segundo), en un solo número."""
    i = HI[a]; return float(i) if b is None or w <= 0 else float(i+32*HI[b]+1024*round(w*8))
class Cuerpo:
    def __init__(s): s.t, s.c, s.h, s.e = [], [], [], []
    def tri(s, a, b, c, col, h, em=(0, 0)):
        h = h if isinstance(h, (tuple, list)) else (h, h, h); a, b, c = (np.asarray(p, 'f8') for p in (a, b, c))
        if np.linalg.norm(np.cross(b-a, c-a)) < 1e-9: return
        s.t.append((a, b, c)); s.c.append(hexl(COL.get(col, col))); s.h.append(h); s.e.append(em)
    def cara(s, pts, col, h, em=(0, 0)):
        hs = h if isinstance(h, (tuple, list)) else [h]*len(pts)
        for i in range(1, len(pts)-1): s.tri(pts[0], pts[i], pts[i+1], col, (hs[0], hs[i], hs[i+1]), em)
    def piel(s, R, hs, col, cerrado=True, tapa=(False, False), em=(0, 0), vuelta=False):
        """Une anillos de igual número de puntos. col: nombre o función (fila, lado)."""
        n = len(R[0]); m = n if cerrado else n-1; f = col if callable(col) else lambda i, j: col
        # orienta hacia afuera
        cen = [np.mean(r, 0) for r in R]; sg = 0
        if cerrado:
            for i in range(len(R)-1):
                for j in range(m): a, b, d = R[i][j], R[i][(j+1) % n], R[i+1][j]; sg += np.cross(b-a, d-a)@(a-cen[i])
        fl = (sg < 0) != vuelta
        for i in range(len(R)-1):
            for j in range(m):
                a, b, c, d = R[i][j], R[i][(j+1) % n], R[i+1][(j+1) % n], R[i+1][j]; c_ = f(i, j); A, B = hs[i], hs[i+1]
                for T, H in ((((a, b, c)), (A, A, B)), ((a, c, d), (A, B, B))): s.tri(*(T[::-1] if fl else T), c_, H[::-1] if fl else H, em)
        for k, q in ((0, tapa[0]), (-1, tapa[1])):
            if q: p = list(R[k]); p = p if (k == 0) == fl else p[::-1]; s.cara(p, q if isinstance(q, str) else f(0 if k == 0 else len(R)-2, 0), hs[k], em)
    def placa(s, pts, gr, col, h, canto=None, em=(0, 0)):
        """Lámina con grosor; pts en orden visto desde afuera (antihorario)."""
        p = [np.asarray(q, 'f8') for q in pts]; n = nor(sum(np.cross(p[i]-p[0], p[i+1]-p[0]) for i in range(1, len(p)-1))); q = [a-n*gr for a in p]; s.cara(p, col, h, em); s.cara(q[::-1], canto or col, h, em)
        for i in range(len(p)): j = (i+1) % len(p); s.cara([p[j], p[i], q[i], q[j]], canto or col, h, em)
    def caja(s, c, t, col, h, M=np.eye(3), em=(0, 0)):
        x, y, z = [a/2 for a in t]; v = [np.asarray(c)+M@V(a, b, d) for d in (-z, z) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]
        for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): s.cara([v[i] for i in f], col, h, em)
def anillo(c, eje, rx, ry, n=6, giro=0., ref=(0, 1, 0)):
    e = nor(np.asarray(eje, 'f8')); v = nor(np.asarray(ref, 'f8')-e*(np.asarray(ref)@e)); u = np.cross(v, e); return [np.asarray(c)+u*rx*math.cos(a)+v*ry*math.sin(a) for a in (giro+2*math.pi*i/n for i in range(n))]
def mechon(K, P, w, gr, col, h, cen=(0, .01, 1.64), o=None):
    """Mechón de pelo: sección en rombo con lomo hacia afuera, termina en punta."""
    P = [np.asarray(p, 'f8') for p in P]; R = []
    for i, p in enumerate(P):
        t = nor(P[min(i+1, len(P)-1)]-P[max(i-1, 0)]); ou = np.asarray(o, 'f8') if o is not None else p-np.asarray(cen); ou = nor(ou-t*(ou@t)); s = np.cross(t, ou); f = w[i]; g = gr*min(1, f/max(w)+.15) if f > 0 else 0; R.append([p+s*f, p+ou*g+s*f*.12, p-s*f, p-ou*g*.6])
    c2 = "pelo2" if col == "pelo" else col; K.piel(R, [h]*len(P), lambda i, j: col if j < 2 else c2, tapa=(True, False))
def espejo(p, x): return V(p[0]*x, p[1], p[2])
def cabeza(K):
    h = hue("head"); sim = lambda L: [V(*p) for p in L]+[V(-p[0], *p[1:]) for p in L[-2:0:-1]]
    # cráneo: cresta al centro de la cara, mandíbula en V
    r = [sim([(0, -.112, 1.507), (.030, -.098, 1.521), (.066, -.066, 1.548), (.068, .0, 1.562), (.055, .07, 1.565), (0, .085, 1.565)]),
         sim([(0, -.121, 1.575), (.044, -.106, 1.58), (.079, -.074, 1.588), (.083, .0, 1.592), (.068, .085, 1.60), (0, .10, 1.60)]),
         sim([(0, -.119, 1.648), (.044, -.106, 1.648), (.082, -.078, 1.648), (.086, .0, 1.65), (.07, .09, 1.66), (0, .105, 1.66)]),
         sim([(0, -.098, 1.74), (.04, -.088, 1.74), (.070, -.064, 1.74), (.075, .0, 1.74), (.06, .08, 1.74), (0, .09, 1.74)])]
    K.piel(r, [h]*4, "piel", tapa=(True, True))
    yc = lambda x: -.1205+.34*abs(x) if abs(x) < .044 else -.1055+.85*(abs(x)-.044)
    for x in (1, -1):
        for q in ([(.015, 1.626), (.044, 1.626), (.044, 1.6515), (.015, 1.641)], [(.044, 1.626), (.068, 1.630), (.070, 1.655), (.044, 1.6515)]):
            L = [V(x*a, yc(a)-.006, z) for a, z in q]; K.cara(L if x > 0 else L[::-1], "ojo", h)
        # ceño: lámina de piel que cae hacia el centro
        b = [V(x*.006, -.130, 1.641), V(x*.072, yc(.07)-.012, 1.655), V(x*.072, yc(.07)-.002, 1.672), V(x*.006, -.120, 1.662)]; b = b if x > 0 else b[::-1]; K.cara(b, "piel", h); c = [b_ for b_ in ((V(x*.006, -.130, 1.641), V(x*.006, -.117, 1.639), V(x*.072, yc(.07), 1.653), V(x*.072, yc(.07)-.012, 1.655)))]; K.cara(c if x > 0 else c[::-1], "pielo", h)
    # casco de pelo
    def sec(z, rx, ry, cy, n=10): return [V(rx*math.sin(a), cy-ry*math.cos(a), z+(.012 if i % 2 else 0)) for i, a in enumerate(2*math.pi*(i+.5)/n for i in range(n))]
    K.piel([sec(1.70, .104, .108, .004), sec(1.745, .101, .106, .004), sec(1.782, .072, .078, .005), sec(1.797, .03, .034, .006)], [h]*4, lambda i, j: "pelo" if (i+j) % 3 else "pelo2", tapa=(False, True))
    atr = [V(.100*math.cos(a), .012+.100*math.sin(a), 0) for a in np.linspace(0, math.pi, 7)]; K.piel([[p+V(0, 0, 1.71) for p in atr], [p*V(1.02, 1.04, 1)+V(0, 0, 1.62) for p in atr], [p*V(.86, .9, 1)+V(0, 0, 1.545) for p in atr]], [h]*3, lambda i, j: "pelo" if (i+j) % 2 else "pelo2", cerrado=False); K.piel([[p*.97+V(0, 0, 1.71) for p in atr], [p*.97+V(0, 0, 1.62) for p in atr], [p*.83+V(0, 0, 1.545) for p in atr]], [h]*3, "pelo2", cerrado=False, vuelta=True)
    # flequillo: un mechón fino al centro y dos grandes que abren hacia los lados
    F = [([(.004, -.055, 1.822), (-.008, -.108, 1.765), (-.006, -.132, 1.70), (.000, -.133, 1.628)], [.016, .024, .017, 0], .012),
         ([(-.012, -.045, 1.838), (-.044, -.106, 1.792), (-.060, -.122, 1.705), (-.063, -.116, 1.625)], [.030, .038, .026, 0], .016),
         ([(.018, -.045, 1.842), (.042, -.108, 1.795), (.055, -.124, 1.71), (.058, -.120, 1.636)], [.030, .036, .024, 0], .016),
         ([(-.045, -.03, 1.826), (-.090, -.076, 1.778), (-.099, -.080, 1.685), (-.090, -.074, 1.585)], [.034, .040, .030, 0], .016),
         ([(.050, -.03, 1.828), (.092, -.078, 1.780), (.100, -.082, 1.69), (.092, -.078, 1.582)], [.034, .040, .030, 0], .016),
         ([(-.06, .0, 1.80), (-.103, -.035, 1.75), (-.114, -.040, 1.65), (-.096, -.048, 1.525)], [.034, .038, .028, 0], .014),
         ([(.06, .0, 1.80), (.103, -.035, 1.75), (.114, -.040, 1.65), (.098, -.048, 1.518)], [.034, .038, .028, 0], .014)]
    for P, w, g in F: mechon(K, P, w, g, "pelo", h)
    # coronilla y nuca
    for i, (a, z, l) in enumerate(((60, 1.50, .9), (95, 1.475, 1), (130, 1.468, 1), (165, 1.452, 1), (200, 1.462, 1), (235, 1.475, 1), (270, 1.47, 1), (300, 1.50, .9))):
        a = math.radians(a); d = V(math.sin(a), -math.cos(a), 0); q = V(0, .008, 0); mechon(K, [q+d*.05+V(0, 0, 1.826), q+d*.106+V(0, 0, 1.768), q+d*(.116+.004*(i % 2))+V(0, 0, 1.64), q+d*.094+V(0, 0, 1.54), q+d*(.102 if 2 <= i <= 5 else .088)+V(0, 0, z)], [.030, .042, .040, .026, 0], .013, "pelo" if i % 2 else "pelo2", h)
    for x, y, a, b in ((-.03, .015, -.055, .06), (.035, .02, .07, .05), (.0, .045, .0, .10)): mechon(K, [(x, y-.03, 1.812), (x+a*.4, y+b*.35, 1.842), (x+a, y+b, 1.808)], [.026, .024, 0], .012, "pelo", h, o=(0, 0, 1))
    # audífonos
    A = [(.137, 1.655), (.139, 1.705), (.126, 1.755), (.088, 1.795), (.03, 1.812)]; A = [(-x, z) for x, z in A]+[(x, z) for x, z in A[::-1]]
    R = []
    for i, (x, z) in enumerate(A):
        a, b = A[max(i-1, 0)], A[min(i+1, len(A)-1)]; t = nor(V(b[0]-a[0], 0, b[1]-a[1])); o = V(-t[2], 0, t[0]); p = V(x, .018, z); R.append([p+V(0, -.017, 0)-o*.005, p+V(0, -.013, 0)+o*.007, p+V(0, .013, 0)+o*.007, p+V(0, .017, 0)-o*.005])
    K.piel(R, [h]*len(R), "negro")
    for x in (1, -1):
        c = lambda d: V(x*d, .008, 1.632); e = V(x, 0, .05); K.piel([anillo(c(.100), e, .040, .046, 10), anillo(c(.123), e, .046, .053, 10)], [h]*2, "negro2", tapa=(True, True)); K.piel([anillo(c(.123), e, .051, .058, 10), anillo(c(.142), e, .051, .058, 10), anillo(c(.153), e, .040, .046, 10)], [h]*3, lambda i, j: "plata" if i else "plata2", tapa=(True, True), em=(0, .25)); UNIFORME and (K.piel([anillo(c(.136), e, .0530, .060, 10), anillo(c(.1435), e, .0530, .060, 10)], [h]*2, "neon", em=NEON), signo(K, c(.1555), V(0, x, 0), V(0, 0, 1), V(x, 0, 0), .024, .0058, h)); K.caja((x*.139, .018, 1.69), (.014, .026, .05), "plata2", h, em=(0, .25)); K.piel([anillo(c(.153), e, .022, .026, 10), anillo(c(.1555), e, .020, .024, 10)], [h]*2, "plata2", tapa=(False, True))
def torso(K):
    ch, hp = hue("chest"), hue("hips"); mz = hue("hips", "chest", .5); sim = lambda L: [V(*p) for p in L]+[V(-p[0], *p[1:]) for p in L[-2:0:-1]]
    n_, he = hue("neck"), hue("head"); K.piel([anillo((0, .012, 1.385), (0, 0, 1), .078, .066, 8, math.pi/8), anillo((0, .010, 1.45), (0, 0, 1), .054, .053, 8, math.pi/8), anillo((0, .004, 1.56), (0, 0, 1), .051, .052, 8, math.pi/8)], [ch, hue("chest", "head", .25), he], "piel")
    c = [sim([(0, -.098, .96), (.07, -.092, .96), (.118, -.05, .96), (.125, 0, .96), (.09, .08, .96), (0, .088, .96)]), sim([(0, -.098, 1.10), (.06, -.092, 1.10), (.098, -.05, 1.10), (.105, 0, 1.10), (.08, .07, 1.10), (0, .078, 1.10)]),
         sim([(0, -.118, 1.25), (.07, -.110, 1.25), (.118, -.06, 1.25), (.13, 0, 1.25), (.10, .08, 1.25), (0, .09, 1.25)]), sim([(0, -.108, 1.345), (.07, -.10, 1.345), (.12, -.055, 1.345), (.14, 0, 1.345), (.10, .075, 1.345), (0, .085, 1.345)]), sim([(0, -.058, 1.418), (.05, -.05, 1.420), (.08, -.03, 1.42), (.09, 0, 1.42), (.07, .05, 1.42), (0, .06, 1.42)])]
    K.piel(c, [hp, mz, ch, ch, ch], "negro", tapa=(False, True)); K.cara([V(0, -.1135, 1.336), V(.055, -.055, 1.424), V(0, -.065, 1.423)], "piel", ch); K.cara([V(0, -.1135, 1.336), V(0, -.065, 1.423), V(-.055, -.055, 1.424)], "piel", ch)
    # cinturón, hebilla y cadera
    r = lambda z, k: sim([(0, -.108*k, z), (.075*k, -.10*k, z), (.128*k, -.05*k, z), (.137*k, 0, z), (.10*k, .088*k, z), (0, .098*k, z)]); K.piel([r(.962, 1.02), r(1.004, 1.0)], [hp]*2, "negro2", tapa=(True, True)); K.piel([r(.845, .96), r(.90, 1.07), r(.965, .99)], [hp]*3, "pant", tapa=(True, False))
    for p, t in (((0, -.118, 1.008), (.078, .014, .012)), ((0, -.118, .958), (.078, .014, .012)), ((-.033, -.118, .983), (.012, .014, .05)), ((.033, -.118, .983), (.012, .014, .05))): K.caja(p, t, "gris", hp, em=(0, .2))
    K.caja((0, -.113, .983), (.05, .01, .036), "negro2", hp)
    # chaqueta abierta: capa de afuera y forro
    J = [((.142, -.128, .905), (.178, -.100, .935), (.203, -.01, .94), (.135, .112, .935), (0, .128, .93)), ((.124, -.133, 1.0), (.160, -.10, 1.0), (.182, -.005, 1.0), (.12, .104, 1.0), (0, .116, 1.0)), ((.096, -.124, 1.13), (.124, -.09, 1.13), (.139, 0, 1.13), (.098, .09, 1.13), (0, .099, 1.13)),
         ((.078, -.132, 1.245), (.138, -.108, 1.25), (.170, 0, 1.25), (.125, .100, 1.25), (0, .112, 1.25)), ((.072, -.118, 1.345), (.142, -.100, 1.345), (.188, 0, 1.345), (.14, .095, 1.345), (0, .11, 1.345)), ((.066, -.062, 1.418), (.125, -.045, 1.428), (.178, 0, 1.418), (.12, .055, 1.43), (0, .068, 1.435))]
    Q = [[V(*p) for p in f]+[V(-p[0], *p[1:]) for p in f[-2::-1]] for f in J]; hs = [hp, hp, mz, ch, ch, ch]; cj = lambda i, j: "rojo2" if (i, j) in ((3, 1), (3, 6), (1, 0), (1, 7)) else "rojo"
    K.piel(Q, hs, cj, cerrado=False); cen = V(0, 0, 0); D = [[p*V(.94, .93, 1) for p in f] for f in Q]; K.piel(D, hs, "forro", cerrado=False, vuelta=True)
    for L, M in ((0, 0), (-1, -1)):
        for i in range(5): a, b, c_, d = Q[i][L], Q[i+1][L], D[i+1][L], D[i][L]; q = [a, b, c_, d]; w = [hs[i], hs[i+1], hs[i+1], hs[i]]; K.cara(q if L else q[::-1], "canto", w if L else w[::-1], NEON)
    for j in range(8): K.cara([Q[0][j+1], Q[0][j], D[0][j], D[0][j+1]], "rojo2", hp)
    if UNIFORME: circuitos(K, Q)
    for x in (1, -1):
        # solapa en punta
        a, b, c_, d = V(x*.064, -.083, 1.415), V(x*.150, -.108, 1.378), V(x*.160, -.122, 1.352), V(x*.080, -.146, 1.232); p = [a, d, c_, b]; p = p if x > 0 else p[::-1]; m = V(x*.073, -.140, 1.33); q = [[a, m, b], [b, m, c_], [m, d, c_]]
        for t in q: K.cara(t if x > 0 else t[::-1], "rojo3", ch)
        g = V(0, .016, 0); B = [a, m, d, c_, b]; B = B if x > 0 else B[::-1]
        for i in range(5): u, w = B[i], B[(i+1) % 5]; K.cara([w, u, u+g, w+g], "rojo2", ch)
        # cuello levantado
        ba = [V(x*.062, -.080, 1.408), V(x*.100, -.030, 1.420), V(x*.082, .045, 1.428), V(0, .066, 1.432)]; ar = [V(x*.160, -.092, 1.478), V(x*.138, -.020, 1.530), V(x*.100, .070, 1.548), V(0, .098, 1.552)]
        for i in range(3):
            A, B_, C, D_ = ba[i], ba[i+1], ar[i+1], ar[i]; o = [A, B_, C, D_]; K.cara(o if x > 0 else o[::-1], "rojo3" if i == 0 else "rojo", ch); k = lambda p: p*V(.93, .93, 1)+V(0, -.001, .003); I = [k(A), k(D_), k(C), k(B_)]; K.cara(I if x > 0 else I[::-1], "forro" if UNIFORME or i else "rojo", ch); T = [D_, C, k(C), k(D_)]; K.cara(T if x > 0 else T[::-1], "canto", ch, NEON)
        T = [ba[0], ar[0], ar[0]*V(.93, .93, 1)+V(0, -.001, .003), ba[0]*V(.93, .93, 1)+V(0, -.001, .003)]; K.cara(T if x > 0 else T[::-1], "canto", ch, NEON)
def linea(K, P, N, an, hs, col="neon", nodo=True):
    """Tira luminosa que sigue una superficie: puntos, normales y ancho."""
    P = [p+nor(n)*.0035 for p, n in zip(P, N)]
    for i in range(len(P)-1):
        t = nor(P[i+1]-P[i]); a, b = (nor(np.cross(nor(N[j]), t))*an/2 for j in (i, i+1)); K.cara([P[i]-a, P[i+1]-b+t*an*.4, P[i+1]+b+t*an*.4, P[i]+a][::-1], col, [hs[i], hs[i+1], hs[i+1], hs[i]], NEON)
    if nodo:
        n = nor(N[-1]); u = nor(np.cross(n, V(0, 0, 1))); w = np.cross(u, n); r_ = an*1.7; c = P[-1]; K.cara([c+u*r_*math.cos(q)+w*r_*math.sin(q)+n*.001 for q in np.linspace(0, 2*math.pi, 9)[:-1]], "#F3F4F8", hs[-1], (1.2, 0))
def signo(K, c, u, w, n, e, an, h):
    """El </> del logo."""
    for L in (((-.55, .5), (-1, 0), (-.55, -.5)), ((.55, .5), (1, 0), (.55, -.5)), ((.2, .62), (-.2, -.62))): linea(K, [c+u*a*e+w*b*e for a, b in L], [n]*len(L), an, [h]*len(L), nodo=False)
def circuitos(K, Q):
    Q = np.array(Q)
    def S(v, u):                                          # v: fila (abajo-arriba), u: columna (derecha-espalda-izquierda)
        i, j = min(int(v), len(Q)-2), min(int(u), Q.shape[1]-2); a, b = v-i, u-j; p = (Q[i, j]*(1-b)+Q[i, j+1]*b)*(1-a)+(Q[i+1, j]*(1-b)+Q[i+1, j+1]*b)*a; n = np.cross(Q[i, j+1]-Q[i, j], Q[i+1, j]-Q[i, j]); c = V(0, 0, p[2]); n = n if n@(p-c) > 0 else -n; w = np.interp(v, [0, 1, 2, 3, 5], [0, 0, .5, 1, 1]); return p, nor(n), hue("hips", "chest", w)
    def camino(L, an):
        R = []
        for (v0, u0), (v1, u1) in zip(L, L[1:]):         # puntos extra en cada doblez de la tela
            cs = sorted({0.}|{(k-v0)/(v1-v0) for k in range(7) if v1 != v0 and 0 < (k-v0)/(v1-v0) < 1}|{(k-u0)/(u1-u0) for k in range(10) if u1 != u0 and 0 < (k-u0)/(u1-u0) < 1}); R += [S(v0+(v1-v0)*c, u0+(u1-u0)*c) for c in cs]
        R.append(S(*L[-1])); linea(K, [q[0] for q in R], [q[1] for q in R], an, [q[2] for q in R])
    for m in (lambda u: u, lambda u: 8-u):
        for L, an in (([(.06, .55), (.8, .55), (1.25, .95), (1.85, .95)], .007), ([(.06, 1.35), (1.1, 1.35), (1.6, 1.75), (2.7, 1.75)], .007), ([(.06, 2.5), (1.3, 2.5), (1.9, 2.15), (3.5, 2.15)], .008), ([(.06, 3.3), (.9, 3.3), (1.4, 2.9), (2.6, 2.9)], .007)): camino([(v, m(u)) for v, u in L], an)
    p, n, h = S(3.55, 4.0001); signo(K, V(0, p[1], p[2]), V(-1, 0, 0), V(0, 0, 1), V(0, 1, 0), .085, .014, h)
DEDOS = dict(suelta=(38, 42, 46, 52, 20), senala=(4, 88, 92, 95, 40), abierta=(4, 2, 4, 8, -12), puno=(85, 88, 90, 92, 45))
def brazo(K, s, gesto):
    x = 1 if s == "L" else -1; sh, el, wr, hd = (ART[k+s] for k in ("sh", "el", "wr", "hd")); ch, ua, fa = hue("chest"), hue("upperarm."+s), hue("forearm."+s); e1, e2 = nor(el-sh), nor(wr-el); em = nor(e1+e2); g = math.pi/6
    A = lambda p, e, a, b, gi=g: anillo(p, e, a, b, 6, gi)
    K.piel([A(V(x*.125, .0, 1.375), V(x, 0, -.35), .052, .070), A(sh+V(x*.010, 0, -.006), V(x*.8, 0, -.8), .064, .080), A(sh+e1*.09, e1, .064, .072), A(sh+e1*.185, e1, .060, .065), A(el+em*.004, em, .061, .066), A(el+e2*.035, e2, .068, .071), A(el+e2*.048, e2, .060, .063)], [ch, hue("chest", "upperarm."+s, .5), ua, ua, hue("upperarm."+s, "forearm."+s, .5), fa, fa], lambda i, j: "rojo2" if (i, j % 6) in ((3, 1), (4, 4), (2, 0 if x > 0 else 2)) else "rojo")
    K.piel([A(el+e2*.040, e2, .060, .064), A(el+e2*.036, e2, .078, .082), A(el+e2*.108, e2, .074, .077), A(el+e2*.110, e2, .058, .060)], [fa]*4, lambda i, j: "rojo3" if i == 1 and j % 3 == 1 else ("rojo2" if i != 1 else "rojo"))
    if UNIFORME:
        R = A(el+e2*.036, e2, .0795, .0835); R2 = A(el+e2*.050, e2, .0785, .0825); K.piel([R, R2], [fa]*2, "neon", em=NEON)
        q = nor(V(x, 0, .45)-e1*(V(x, 0, .45)@e1)); linea(K, [sh+e1*a+q*b for a, b in ((.075, .0665), (.13, .0625), (.185, .0605))], [q]*3, .008, [ua]*3); q2 = nor(q*.75+V(0, -.66, 0)); linea(K, [sh+e1*a+q2*b for a, b in ((.10, .066), (.15, .0625), (.20, .0615))], [q2]*3, .006, [ua]*3)
    K.piel([A(el+e2*.085, e2, .050, .052), A(el+e2*.14, e2, .047, .049), A(wr-e2*.012, e2, .033, .037)], [fa]*3, "piel", tapa=(True, False))
    K.piel([A(wr-e2*.034, e2, .036, .040), A(wr-e2*.036, e2, .046, .050), A(wr+e2*.010, e2, .042, .047), A(wr+e2*.012, e2, .032, .038)], [fa]*4, lambda i, j: "guante" if i == 1 else "negro2")
    h = hue("hand."+s); d = nor(hd-wr); ou = nor(np.cross(d, V(0, 1, 0)))*x; ou = ou if ou[0]*x > 0 else -ou; fr = nor(np.cross(ou, d)); fr = fr if fr[1] < 0 else -fr   # ou: dorso de la mano; fr: lado del pulgar
    sec = lambda p, a, b: [p+fr*a*c+ou*b*q for c, q in ((1, .35), (.8, 1), (-.8, 1), (-1, .35), (-.85, -.9), (.85, -.9))]
    K.piel([sec(wr+d*.005, .034, .026), sec(wr+d*.045, .046, .027), sec(wr+d*.088, .047, .023), sec(wr+d*.100, .042, .016)], [h]*4, "guante", tapa=(True, True)); cu = DEDOS[gesto]
    def dedo(p, dr, lar, r, curva, do):
        q = p.copy(); R = [(p, dr, r)]; eje = nor(np.cross(dr, do))
        for i, l in enumerate((.38, .34, .28)):
            a = math.radians(curva*(.55 if i == 0 else 1.0 if i == 1 else .7)); dr = nor(dr*math.cos(a)-do*math.sin(a)); do = nor(np.cross(eje, dr)); q = q+dr*lar*l; R.append((q, dr, r*(1-.07*(i+1)-(.16 if i == 2 else 0))))
        an = [anillo(a, b, c_, c_*1.05, 5, .3, ref=fr) for a, b, c_ in R]; K.piel(an, [h]*4, lambda i, j: "guante" if i == 0 else "piel", tapa=(True, True))
    for i, (o, l) in enumerate(((.034, .070), (.0115, .077), (-.0115, .071), (-.033, .058))): dedo(wr+d*.090+fr*o, nor(d+fr*o*1.3), l, .0118, cu[i], ou)
    dedo(wr+d*.032+fr*.038-ou*.006, nor(d*.72+fr*.62-ou*.22), .066, .0132, cu[4], ou)
def pierna(K, s):
    x = 1 if s == "L" else -1; hp, th, si = hue("hips"), hue("thigh."+s), hue("shin."+s); ro = hue("thigh."+s, "shin."+s, .5); E = (0, 0, 1)
    def A(cx, z, a, b, cy=0): return [V(x*cx+x*a*p, cy+b*q, z) for p, q in ((-.05, -1), (.72, -.72), (1, 0), (.72, .75), (-.1, 1), (-.75, .72), (-.95, 0), (-.72, -.72))]
    K.piel([A(.078, .935, .078, .092), A(.090, .845, .092, .099), A(.110, .70, .084, .091), A(.122, .60, .073, .080), A(.126, .535, .066, .074), A(.131, .46, .069, .076), A(.142, .31, .074, .079), A(.150, .195, .079, .084)], [hue("hips", "thigh."+s, .25), hue("hips", "thigh."+s, .875), th, th, ro, si, si, si], lambda i, j: "rod" if i in (3, 4) or (i, j) == (1, 6) else "pant")
    y = -.0775
    K.cara([V(x*.131-.046, y+.021, .458), V(x*.139, y-.0035, .375), V(x*.131+.046, y+.021, .458)], "rod", si)
    K.piel([A(.151, .205, .078, .083), A(.151, .208, .093, .098), A(.153, .112, .090, .096), A(.153, .110, .066, .072)], [si]*4, lambda i, j: "pant" if i == 1 else "rod")
    f = hue("foot."+s); a = math.radians(16*x); c, n_ = math.cos(a), math.sin(a); W = lambda X, Y, Z: V(x*.153+X*c-Y*n_, X*n_+Y*c, Z)
    K.piel([[W(*(p*V(1, 1, 0)+V(0, .012, z))) for p in anillo((0, 0, 0), E, r, r*1.12, 8, math.pi/8)] for z, r in ((.05, .060), (.165, .056))], [f]*2, "bota")
    # suela con tacón y empeine facetado
    pl = lambda k, z, dy=0: [W(X*k, Y*(1 if Y > 0 else k)+dy, z) for X, Y in ((.030, -.222), (.060, -.180), (.064, -.110), (.054, -.030), (.052, .050), (.032, .082), (-.032, .082), (-.050, .050), (-.050, -.030), (-.058, -.110), (-.052, -.180), (-.026, -.222))]
    K.piel([pl(1.0, .022), pl(1.05, .030), pl(1.05, .052)], [f]*3, "suela", tapa=(True, False)); K.piel([pl(1.06, .0)[3:9], pl(1.06, .03)[3:9]], [f]*2, "suela", tapa=(True, True)); K.piel([pl(1.06, .0)[:3]+pl(1.06, .0)[9:], pl(1.06, .03)[:3]+pl(1.06, .03)[9:]], [f]*2, "suela", tapa=(True, True))
    pa = lambda z, kx, yd, yt: [W(X*kx, max(Y, yd) if Y < 0 else Y*yt, z if Y < -.1 else z2) for (X, Y), z2 in zip(((.030, -.222), (.060, -.180), (.064, -.110), (.054, -.030), (.052, .050), (.032, .082), (-.032, .082), (-.050, .050), (-.050, -.030), (-.058, -.110), (-.052, -.180), (-.026, -.222)), (z,)*12)]
    b0 = pl(1.0, .052); b1 = [p+V(0, 0, q) for p, q in zip(pl(.97, .052), (.026, .036, .05, .06, .06, .06, .06, .06, .06, .05, .036, .026))]; b2 = [W(X, Y, Z) for X, Y, Z in ((.018, -.165, .096), (.034, -.145, .102), (.042, -.085, .125), (.046, -.03, .150), (.046, .045, .150), (.028, .070, .150), (-.028, .070, .150), (-.046, .045, .150), (-.046, -.03, .150), (-.040, -.085, .125), (-.032, -.145, .102), (-.016, -.165, .096))]; K.piel([b0, b1, b2], [f]*3, "bota", tapa=(False, True))
def construye(der="suelta", izq="suelta"):
    K = Cuerpo(); cabeza(K); torso(K); brazo(K, "L", izq); brazo(K, "R", der); pierna(K, "L"); pierna(K, "R"); return K
def parte(P, H, k, mx=.045):
    """Divide los triángulos grandes para que la sombra de contacto tenga detalle."""
    while True:
        L = np.stack([np.linalg.norm(P[:, i]-P[:, (i+1) % 3], axis=1) for i in range(3)], 1); i = L.argmax(1); g = L.max(1) > mx
        if not g.any(): return P, H, k
        r = np.arange(len(P)); a, b, c = P[r, i], P[r, (i+1) % 3], P[r, (i+2) % 3]; m = (a+b)/2; ha, hb, hc = H[r, i], H[r, (i+1) % 3], H[r, (i+2) % 3]; ig = (ha == hb); g &= ig
        if not g.any(): return P, H, k
        P = np.concatenate([P[~g], np.stack([a, m, c], 1)[g], np.stack([m, b, c], 1)[g]]); H = np.concatenate([H[~g], np.stack([ha, ha, hc], 1)[g], np.stack([hb, hb, hc], 1)[g]]); k = np.concatenate([k[~g], k[g], k[g]])
def oclusion(P, N, T, mx=.20, n=40):
    """Cuánto cielo ve cada punto: rayos contra el propio cuerpo."""
    i = np.arange(n)+.5; ph = np.pi*(1+5**.5)*i; z = np.sqrt(1-i/n); r = np.sqrt(1-z*z); D0 = np.c_[r*np.cos(ph), r*np.sin(ph), z]; A, E1, E2 = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; out = np.ones(len(P))
    for q in range(len(P)):
        o = P[q]+N[q]*.0025; ok = (np.linalg.norm(T.mean(1)-o, axis=1) < mx+.12); a, e1, e2 = A[ok], E1[ok], E2[ok]; u = nor(np.cross(N[q], V(0, 0, 1) if abs(N[q][2]) < .9 else V(1, 0, 0))); D = D0@np.stack([u, np.cross(N[q], u), N[q]])
        h = np.cross(D[:, None], e2[None]); de = (h*e1).sum(-1); inv = np.where(np.abs(de) > 1e-12, 1/np.where(np.abs(de) > 1e-12, de, 1), 0); s = o-a; U = (h*s).sum(-1)*inv; c = np.cross(s, e1); W = (D@c.T)*inv; t = (c*e2).sum(-1)*inv; hit = (inv != 0) & (U >= 0) & (W >= 0) & (U+W <= 1) & (t > 1e-4); t = np.where(hit, t, 9).min(1); out[q] = np.clip(t/mx, 0, 1).mean()
    return out
if __name__ == "__main__":
    d = sys.argv[1]; pre = "luod" if "dantes" in sys.argv else "luo"; pre == "luo" or uniforme_dantes(); rapido = "rapido" in sys.argv; sal = dict(art=np.array([ART[k] for k in sorted(ART)], 'f8'), artn=np.array(sorted(ART)))
    for nom, der, izq in (("luo", "suelta", "suelta"), ("luo_s", "senala", "suelta"), ("luo_a", "abierta", "abierta"), ("luo_p", "puno", "puno"))[:1 if rapido else 4]:
        K = construye(der, izq); T = np.array(K.t); H = np.array(K.h, 'f8'); C = np.c_[np.array(K.c), np.array(K.e)]; P, H, k = parte(T, H, np.arange(len(T))); N = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); p = P.reshape(-1, 3); n = np.repeat(N, 3, 0); c = np.repeat(C[k], 3, 0)
        clave = np.round(np.c_[p, n], 4); _, ia, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True); q = (p[ia]*.96+np.repeat(P.mean(1), 3, 0)[ia]*.04); ao = oclusion(q, n[ia], T)[inv.ravel()] if not rapido else np.ones(len(p)); c[:, :3] *= np.where(c[:, 3:4] > .5, 1, .30+.70*ao[:, None]**1.15); sal[nom.replace("luo", pre)] = np.c_[p, n, c, H.ravel()].astype('f4'); print(nom, len(T), "caras;", len(P), "con detalle")
    np.savez(os.path.join(d, "luo2.npz" if pre == "luo" else "luo2_dantes.npz"), **sal)
