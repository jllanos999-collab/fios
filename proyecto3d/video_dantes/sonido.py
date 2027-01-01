"""Música original y efectos sintetizados del anuncio. python sonido.py carpeta tomas(segundos separados por coma)"""
import sys, json, subprocess, numpy as np, soundfile as sf
D = sys.argv[1]; C = [float(x) for x in sys.argv[2].split(",")]; SR = 48000; J = json.load(open("tiempos.json")); TOT = J["total"]; N = int(TOT*SR); rng = np.random.default_rng(8); TAU = 2*np.pi; M = np.zeros((N, 2)); F = np.zeros((N, 2)); A = lambda n: 440*2**((n-69)/12)
def pon(B, t, x, g=1., p=0.):
    i = int(t*SR)
    if i < 0: x = x[-i:]; i = 0
    x = x[:max(0, N-i)]; B[i:i+len(x), 0] += g*x*np.sqrt((1-p)/2); B[i:i+len(x), 1] += g*x*np.sqrt((1+p)/2)
T = lambda d: np.arange(int(d*SR))/SR
def fil(x, lo, hi): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR)+1e-6; return np.fft.irfft(X/(1+(f/hi)**4)/(1+(lo/f)**4), len(x))
ru = lambda d: rng.standard_normal(int(d*SR))
def bombo(): t = T(.45); return np.sin(TAU*np.cumsum(46+110*np.exp(-t/.025))/SR)*np.exp(-t/.15)
def b808(f, d): t = T(d); return np.tanh(2.2*np.sin(TAU*np.cumsum(f*(1+.5*np.exp(-t/.02)))/SR))*np.exp(-t/.5)*np.minimum(1, (d-t)/.04)
def caja(): t = T(.25); return fil(ru(.25), 900, 7000)*np.exp(-t/.07)*1.3+np.sin(TAU*190*t)*np.exp(-t/.05)*.5
def hat(d=.05): t = T(d); return fil(ru(d), 7000, 14000)*np.exp(-t/.014)
def pluck(f): t = T(.9); return sum(np.sin(TAU*f*h*t)*np.exp(-t*h/.35)/h for h in (1, 2, 3, 5))
def pad(ns, d): t = T(d); return sum(sum(np.sin(TAU*A(n)*(1+q)*h*t+rng.uniform(0, 6))/h**1.9 for h in (1, 2, 3, 4)) for n in ns for q in (-.003, .003))*np.clip(np.minimum(t/.5, (d-t)/.5), 0, 1)
def golpe(): t = T(1.8); return np.sin(TAU*np.cumsum(36+80*np.exp(-t/.06))/SR)*np.exp(-t/.5)+fil(ru(1.8), 80, 1500)*np.exp(-t/.08)
def soplo(d=.35): t = T(d)/d; return fil(ru(d), 500, 4000)*np.sin(np.pi*t**.7)**2*2
def sube(d): t = T(d)/d; return fil(ru(d), 700, 6000)*t**3*1.5+np.sin(TAU*np.cumsum(160+400*t**2)/SR)*t**3*.3
def blip(f=880): t = T(.25); return (np.sin(TAU*f*t)+.3*np.sin(TAU*2*f*t))*np.exp(-t/.05)
def vib(): t = T(.32); return np.sin(TAU*150*t)*np.sign(np.sin(TAU*24*t))*.5*np.minimum(1, (.32-t)/.05)
drop = C[3]; NEG = 60/94; COM = NEG*4; AC = [(45, (57, 60, 64, 69)), (41, (57, 60, 65, 69)), (43, (55, 59, 62, 67)), (40, (56, 59, 64, 68))]
# antes de Luo: tensión; desde su entrada: ritmo
pon(M, 0, pad((45, 57, 60), drop+.3), .05); [pon(M, x*.64, hat(.03), .05) for x in range(int(drop/.64))]; pon(M, drop-1.5, sube(1.5), .16)
i = 0; t = drop+.55; fin = TOT-2.2
while t < fin:
    b, ac = AC[i % 4]; d = min(COM, TOT-t); pon(M, t, pad(ac[:3], COM+.4), .022)
    for s in (0, 1.5, 2.5): pon(M, t+s*NEG, bombo(), .34); pon(M, t+s*NEG, b808(A(b-12), .6), .17)
    for s in (1, 3): pon(M, t+s*NEG, caja(), .13)
    for s in range(16):
        if s % 2 == 0 or (i % 2 and s > 11): pon(M, t+s*NEG/4, hat(), .055 if s % 4 else .08, .25)
    for s, n in ((0, 0), (.75, 2), (1.5, 1), (2.25, 3), (3, 2), (3.5, 1)): pon(M, t+s*NEG, pluck(A(ac[n]+12)), .035, rng.uniform(-.5, .5)); pon(M, t+(s+.75)*NEG, pluck(A(ac[n]+12)), .012, rng.uniform(-.8, .8))
    t += COM; i += 1
pon(M, TOT-2.3, pad((45, 57, 60, 64), 2.2), .05)
for k, c in enumerate(C[1:], 1): pon(F, c-.15, soplo(), .10, rng.uniform(-.4, .4))
for k in (3, 5, 12): pon(F, C[k], golpe(), .5)
for k in (2, 6, 7, 9): pon(F, C[k]+.05, golpe(), .22)
for x in (.1, .8, C[1]+.1, C[1]+.65, C[1]+1.2): pon(F, x, vib(), .07); pon(F, x, blip(1318), .07)
for x in [C[7]+.7+i*.62 for i in range(4)]+[C[8]+.05+i*.36 for i in range(4)]: pon(F, x, blip(784), .06); pon(F, x+.07, blip(1175), .05)
for i in range(13): pon(F, C[6]+.4+i*.15, blip(520+i*40), .025)
for i in range(12): pon(F, [w[0] for w in J["palabras"] if w[2].startswith("construimos") or w[2] == "Lo"][-1]+.15+i*.035, blip(300+i*30), .035)
pon(F, [w[0] for w in J["palabras"] if w[2] == "siguiente"][0]-1.0, sube(1.2), .14); pon(F, [w[0] for w in J["palabras"] if w[2].startswith("Escr")][0], golpe(), .28)
v, _ = sf.read(D+"/voz.wav"); e = np.sqrt(np.convolve(v[::480]**2, np.ones(12)/12, "same")); duck = 1-.42*np.clip(e/.04, 0, 1); duck = np.convolve(duck, np.ones(14)/14, "same"); duck = np.interp(np.arange(N), np.arange(len(duck))*480, duck); M *= duck[:, None]; f = int(.5*SR); M[-f:] *= np.linspace(1, 0, f)[:, None]
sf.write(D+"/mus.wav", np.tanh((M+F)*.95).astype("f4"), SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", D+"/voz.wav", "-i", D+"/mus.wav", "-filter_complex", "[0:a]pan=stereo|c0=c0|c1=c0,volume=2.2dB[v];[1:a]volume=-3dB[m];[v][m]amix=inputs=2:normalize=0,alimiter=limit=0.84:level=false:attack=4:release=80", "-ar", "48000", "-c:a", "pcm_s16le", D+"/mezcla.wav"], check=True)
