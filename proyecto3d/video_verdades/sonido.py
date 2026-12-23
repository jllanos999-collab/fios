"""Música y efectos sintetizados, y mezcla con la voz. python sonido.py carpeta  (usa voz.wav y eventos.json; deja mezcla.wav)"""
import json, sys, numpy as np, soundfile as sf
D = sys.argv[1]; SR = 48000; J = json.load(open("tiempos.json")); E = json.load(open(D+"/eventos.json")); N = int(J["total"]*SR); CAP = J["capitulos"]; rng = np.random.default_rng(5); TAU = 2*np.pi
def pal(id, tx, n=1):
    k = 0
    for a, b, p, l in J["palabras"]:
        if l == id and p.lower().strip("¿¡.,:;?!").startswith(tx): k += 1
        if l == id and p.lower().strip("¿¡.,:;?!").startswith(tx) and k == n: return a
    raise KeyError((id, tx, n))
mus = np.zeros((N, 2), "f4"); rev = np.zeros((N, 2), "f4"); fx = np.zeros((N, 2), "f4")
def pon(B, t, x, g=1., pan=0.):
    i = int(t*SR)
    if i < 0: x = x[-i:]; i = 0
    x = x[:max(0, N-i)]; B[i:i+len(x), 0] += g*x*np.sqrt(.5*(1-pan)); B[i:i+len(x), 1] += g*x*np.sqrt(.5*(1+pan))
def filtra(x, lo, hi, s=.35):
    """Pasabanda suave en log-frecuencia."""
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1/SR)+1e-6; w = 1/(1+(f/hi)**4)*(1/(1+(lo/f)**4)); return np.fft.irfft(X*(w if x.ndim == 1 else w[:, None]), len(x), axis=0).astype("f4")
def ruido(d): return rng.standard_normal(int(d*SR)).astype("f4")
def tono(f, d, tau, arm=((1, 1.),), at=.004):
    t = np.arange(int(d*SR))/SR; return (sum(g*np.sin(TAU*f*h*t)*np.exp(-t/(tau/h**.5)) for h, g in arm)*np.minimum(1, t/at)*np.minimum(1, (d-t)/.02)).astype("f4")
# ---------- instrumentos ----------
def pad(f, d, br):
    t = np.arange(int(d*SR))/SR; x = np.zeros((len(t), 2))
    for c in (0, 1):
        for de in (-.0025, .0028): x[:, c] += sum(np.sin(TAU*f*(1+de*(1 if c else -1)+de*.3)*h*t+rng.uniform(0, 6))/h**(2.3-br) for h in range(1, 7))
    return (x*np.clip(np.minimum(t/1.1, (d-t)/1.1), 0, 1)[:, None]**1.2).astype("f4")
def tecla(f): return tono(f, 2.4, .75, ((1, 1), (2, .35), (3, .12), (4, .06), (6.3, .02)), .006)
def bajo(f, d): t = np.arange(int(d*SR))/SR; return (np.tanh(1.6*np.sin(TAU*f*t)+.25*np.sin(TAU*2*f*t))*np.minimum(1, t/.012)*np.exp(-t/1.1)*np.minimum(1, (d-t)/.05)).astype("f4")
def bombo(): t = np.arange(int(.5*SR))/SR; return (np.sin(TAU*np.cumsum(45+75*np.exp(-t/.03))/SR)*np.exp(-t/.13)*np.minimum(1, t/.002)).astype("f4")
def brillo(): return filtra(ruido(.09), 6000, 12000)*np.exp(-np.arange(int(.09*SR))/SR/.018).astype("f4")
A = lambda n: 440*2**((n-69)/12)
AC = dict(Am=(45, 57, 60, 64), F=(41, 57, 60, 65), C=(48, 55, 60, 64), G=(43, 55, 59, 62), Dm=(50, 57, 62, 65), E=(40, 56, 59, 64), Em=(40, 55, 59, 64))
PR = dict(gancho="Am F C G", v1="Am F C G", v2="F G Am Em", v3="Am Dm F E", v4="C G Am F", v5="Am Dm F E", v6="Am F Dm E", v7="Am Am F E", cierre="F C G Am"); NEG = 60/80; COM = 4*NEG
sil0, sil1 = pal("cierre.11", "suena", 3)-.15, pal("cierre.12", "escribe")-.1; orden = list(CAP); BRI = dict(v4=.45, cierre=.5, v3=.15, v5=.15, v7=.1)
bom, bri_ = bombo(), brillo(); MOT = [(0, 3), (1.5, 1), (2, 2), (3, 3), (3.5, 1)]
for k, c in enumerate(orden):
    a = CAP[c]-(0 if k == 0 else 1.9); b = CAP[orden[k+1]]-1.9 if k+1 < len(orden) else J["total"]; nc = int(np.ceil((b-a)/COM)); pr = PR[c].split()
    for i in range(nc):
        t = a+i*COM; f = AC[pr[i % 4]]; d = min(COM+1.0, b-t+.9)
        if d < 1.2: continue
        q = t-a; fin = b-t; r = i % 8
        for n in f[1:]: x = pad(A(n), d, BRI.get(c, .25)); j = int(t*SR); x = x[:N-j]; mus[j:j+len(x)] += x*.05; rev[j:j+len(x)] += x*.02
        if q >= 5 or k == 0:
            pon(mus, t, bajo(A(f[0]-12 if f[0] > 47 else f[0]), 1.4), .2)
            if fin > 6: pon(mus, t+2.5*NEG, bajo(A(f[0]-12 if f[0] > 47 else f[0]), .9), .13)
        if (q >= 11 or k == 0) and fin > 7:
            for n in (0, 2): pon(mus, t+n*NEG, bom, .2 if n == 0 else .15)
            for n in range(8):
                if n % 2: pon(mus, t+n*NEG/2, bri_, .035, .3)
        if q >= 17 and fin > 4 and (i//4) % 4 != 3:
            for s, n in MOT if r % 2 == 0 else MOT[:3]:
                if rng.random() < .85: x = tecla(A(f[n]+12)); p = rng.uniform(-.5, .5); pon(mus, t+s*NEG+rng.uniform(0, .008), x, .055, p); pon(rev, t+s*NEG, x, .07, -p)
# ---------- efectos ----------
def soplo(d=.5, lo=300, hi=2600): n = int(d*SR); t = np.arange(n)/n; return filtra(ruido(d)[:n], lo, hi)*(np.sin(np.pi*t**.7)**2).astype("f4")*2.2
def golpe(): t = np.arange(int(2.2*SR))/SR; return (np.sin(TAU*np.cumsum(34+62*np.exp(-t/.07))/SR)*np.exp(-t/.55)*np.minimum(1, t/.003)).astype("f4")+filtra(ruido(2.2), 60, 900)*np.exp(-t/.09).astype("f4")*.9
def subida(d=1.6): t = np.arange(int(d*SR))/SR; return filtra(ruido(d), 500, 5000)*((t/d)**3).astype("f4")*1.4+(np.sin(TAU*np.cumsum(180+260*(t/d)**2)/SR)*(t/d)**3*.25).astype("f4")
def burbuja(i=0): f = 520*2**([0, 3, 7, 10, 12][min(i, 4)]/12); return tono(f, .5, .09, ((1, 1), (2, .25), (3, .08)), .002)
def campana(): x = tono(1046, 1.3, .3, ((1, 1), (2.01, .35), (3.02, .12))); y = tono(1568, 1.2, .3, ((1, .7), (2.01, .2))); x[int(.07*SR):int(.07*SR)+len(y)-int(.07*SR)] += y[:len(x)-int(.07*SR)][:len(y)-int(.07*SR)]; return x
def grave(): return tono(92, .9, .22, ((1, 1), (2, .5), (3, .25), (5, .08)), .003)
def moneda(): f = rng.uniform(2500, 3300); return tono(f, .3, .06, ((1, 1), (1.51, .5), (2.37, .3)), .001)
def tic(): return tono(1900, .06, .008, ((1, 1), (2.7, .4)), .0005)
T = E["tomas"]
for i, (a, b, id, tr, lug) in enumerate(T):
    if tr == "cap" and i: pon(fx, a-1.5, subida(1.6), .085); pon(fx, a+.1, golpe(), .5); pon(rev, a+.1, golpe(), .12)
    elif i: ot = T[i-1][4] != lug; pon(fx, a-.22, soplo(.5 if ot else .35), .085 if ot else .035, rng.uniform(-.4, .4))
pon(fx, .02, golpe(), .42)
for tipo, t, i in E["ev"]:
    if tipo == "tarjeta": pon(fx, t+.03, burbuja(i), .12); pon(rev, t+.03, burbuja(i), .05)
    elif tipo == "dato": pon(fx, t+.03, grave() if i else campana(), .26 if i else .08); pon(rev, t+.03, grave() if i else campana(), .03)
    else: pon(fx, t+.02, tic(), .05); pon(fx, t-.05, soplo(.22, 900, 5000), .025)
def tomas_de(p): return [(a, b) for a, b, id, tr, l in T if id == p]
for a, b in tomas_de("v6.6"): x = filtra(ruido(b-a), 700, 7000); t = np.arange(len(x))/SR; pon(fx, a, x*np.clip(np.minimum(t/.5, (b-a-t)/.4), 0, 1).astype("f4"), .05)
def ruleta(a, b, v0, v1, g):
    t = a
    while t < b-.05: q = (t-a)/(b-a); pon(fx, t, tic(), g*rng.uniform(.7, 1), -.2); t += 1/(v0+(v1-v0)*q)
R7 = [(a, b, id) for a, b, id, tr, l in T if l == "casino"]
for a, b, id in R7:
    if id in ("v7.1", "v7.2", "cierre.11"): ruleta(a+.2, b, 15, 13, .025)
    if id == "v7.3": ruleta(a, b, 17, 3, .05)
for a, b, id, tr, l in T:
    if id == "cierre.11" and l == "calle": t = np.arange(int((b-a)*SR))/SR; f = 62+34*np.minimum(1, t/1.1); x = np.tanh(2*sum(np.sin(TAU*np.cumsum(f)*h/SR)/h**.7 for h in range(1, 9))); pon(fx, a, filtra(x.astype("f4"), 50, 1400)*np.clip(np.minimum(t/.25, (b-a-t)/.35), 0, 1).astype("f4"), .075)
    if id == "cierre.11" and l == "casino": x = filtra(ruido(b-a), 500, 2600); t = np.arange(len(x))/SR; pon(fx, a, x*(np.clip(np.minimum(t/.2, (b-a-t)/.2), 0, 1)*(1+.35*np.sin(TAU*7*t))).astype("f4"), .06)
    if l == "taller" and id in ("v4.4", "cierre.8"): [pon(fx, a+.5+j*.42, tic(), .04, .2) for j in range(int((b-a-.8)/.42))]
f_ = pal("cierre.11", "factura"); pon(fx, f_-.75, filtra(ruido(.45), 1500, 7000)*np.sin(np.pi*np.linspace(0, 1, int(.45*SR))).astype("f4"), .07); pon(fx, f_+1.25, tono(780, .35, .05, ((1, 1), (2.6, .5), (4.1, .2)), .001), .06)
s = int((sil0-.4)*SR); e = int(sil0*SR); r = int(sil1*SR)
# ---------- reverberación, atenuación bajo la voz y mezcla ----------
L = int(2.6*SR); t = np.arange(L)/SR; W = np.zeros_like(rev)
for c in (0, 1):
    ir = filtra(ruido(2.6), 250, 5200)*np.exp(-t/.55).astype("f4"); ir /= np.sqrt((ir**2).sum()); n = N+L; W[:, c] = np.fft.irfft(np.fft.rfft(rev[:, c], n)*np.fft.rfft(ir, n), n)[:N]
mus += W*.8; sil = np.ones(N, "f4"); sil[s:e] = np.linspace(1, 0, e-s)**2; sil[e:r] = 0; sil[r:r+SR] = np.linspace(0, 1, SR); mus *= sil[:, None]; fin = np.ones(N, "f4"); fin[-3*SR:] = np.linspace(1, 0, 3*SR)**1.5; mus *= fin[:, None]
voz, _ = sf.read(D+"/voz.wav", dtype="float32"); voz = np.pad(voz, (0, max(0, N-len(voz))))[:N]
P = 480; act = np.zeros(N//P+1)
for a, b, _, _ in J["palabras"]: act[int(a*SR/P):int(b*SR/P)+1] = 1
k = np.ones(55)/55; duc = np.convolve(np.maximum(act, 0), k, "same"); duc = np.interp(np.arange(N), np.arange(len(duc))*P, np.clip(duc*1.5, 0, 1)); g = (1-.42*duc).astype("f4")
rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
mus *= 10**((-27.5-rms(mus))/20); mus *= g[:, None]
mz = np.stack([voz, voz], 1)*1.17+mus+fx*.9; print("voz", round(rms(voz), 1), "música", round(rms(mus), 1), "efectos", round(rms(fx), 1), "pico", round(float(np.abs(mz).max()), 2)); sf.write(D+"/mezcla_cruda.wav", mz, SR, subtype="FLOAT"); sf.write(D+"/musica.wav", mus+fx*.9, SR, subtype="FLOAT")
