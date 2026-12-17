import json, random, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/947719347072/scratchpad/v3/"
FPS = 12
def F(t): return int(round(t * FPS)) + 1
def T(f): return (f - 1) / FPS
END = 107.4
words = [list(w) for w in json.load(open(D + "words_trim.json"))]
words[-1][1] = max(words[-1][1], END - .4)
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
# grupos de hasta 3 palabras, cortando en puntuación
chunks = []; cur = []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w[2][-1] in ".,?:!" : chunks.append(cur); cur = []
if cur: chunks.append(cur)
ev = []
for ci, ch in enumerate(chunks):
    nxt = chunks[ci+1][0][0] if ci+1 < len(chunks) else ch[-1][1] + .5
    end_chunk = min(nxt, ch[-1][1] + .6)
    for wi, w in enumerate(ch):
        st = w[0]; en = ch[wi+1][0] if wi+1 < len(ch) else end_chunk
        parts = []
        for wj, x in enumerate(ch):
            txt = x[2].upper()
            parts.append(r"{\c&H00D7FF&\fscx108\fscy108}" + txt + r"{\c&HFFFFFF&\fscx100\fscy100}" if wj == wi else txt)
        pre = r"{\fad(60,0)}" if wi == 0 else ""
        ev.append(f"Dialogue: 1,{ts(st)},{ts(en)},Cap,,0,0,0,,{pre}" + " ".join(parts))


GREEN, RED, BLUE, GREY, YEL, ORA, GOLD = "3DBE5C", "E53935", "3E8EE8", "8A93A3", "F5C431", "FF7A2F", "F4B92E"
PURP = "8E6CEF"
LABELS = [(0.2, 3.55, "LUJO EN REDES", PURP), (5.3, 7.7, "TRANQUILO", GREEN), (7.8, 12.3, "7 ERRORES", RED),
  (12.4, 18.85, "1 · TRABAJAR SOLO POR DINERO", RED), (18.9, 24.85, "HABILIDADES DE ALTOS INGRESOS", GREEN),
  (24.9, 28.85, "GÁNATE UNA PARTE", GOLD), (28.9, 35.95, "2 · LUJO ANTES DE TIEMPO", RED), (36.0, 42.4, "PRIMERO, ACTIVOS", GREEN),
  (42.5, 47.95, "3 · HACERLO TODO SOLO", RED), (48.0, 51.3, "ASÓCIATE Y DELEGA", BLUE), (51.35, 54.75, "MODERNIZA NEGOCIOS", BLUE),
  (54.8, 60.15, "4 · DEMASIADAS OPINIONES", RED), (60.2, 65.3, "SOLO QUIEN YA LO LOGRÓ", GOLD), (65.35, 70.35, "5 · EL EGO", RED),
  (70.4, 74.7, "PASOS PEQUEÑOS", BLUE), (74.75, 82.35, "6 · CULPAR A LOS DEMÁS", RED), (82.4, 87.9, "TOMA EL ESPEJO", GREEN),
  (87.95, 94.95, "7 · ZONA DE CONFORT", RED), (95.0, 103.15, "RIESGOS CALCULADOS", ORA), (103.2, END, "GUARDA ESTO", GOLD)]
def bgr(h): return h[4:6] + h[2:4] + h[0:2]
for a, b, txt, col in LABELS:
    txtcol = "&H202020&" if col in (YEL, GOLD) else "&HFFFFFF&"
    ev.append(f"Dialogue: 2,{ts(a)},{ts(b)},Lab,,0,0,0,,{{\\3c&H{bgr(col)}&\\c{txtcol}\\fscx70\\fscy70\\t(0,140,\\fscx108\\fscy108)\\t(140,220,\\fscx100\\fscy100)\\fad(0,120)}}{txt}")
ev.append(f"Dialogue: 0,{ts(0)},{ts(END)},Foot,,0,0,0,,Contenido educativo, no es asesoría financiera.")
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Display Black,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,7,3,2,60,60,520,1
Style: Lab,Inter Display Black,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,3,18,0,8,60,60,250,1
Style: Foot,Inter Display,30,&H90FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2,0,2,40,40,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
open(D + "subs.ass", "w").write(ass)
# ---------- efectos de sonido (sintetizados) ----------
SR = 48000; N = int((END + .1) * SR); fx = np.zeros(N)
rng = np.random.default_rng(1)
def put(t, x, g=1.0):
    i = int(t * SR); x = x[:max(0, N - i)]; fx[i:i+len(x)] += g * x
def env(n, a=.005, d=.2):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def tone(f, dur, d=.2, harm=((1, 1),)):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(g * np.sin(2*np.pi*f*h*t) for h, g in harm) * env(n, d=d)
def ding(): return tone(1318, .9, .25, ((1, 1), (2, .3), (3, .1))) + .6 * np.pad(tone(1760, .7, .22, ((1, 1), (2, .2))), (int(.09*SR), int(.9*SR)))[:int(.9*SR)]
def pop():
    n = int(.12*SR); t = np.arange(n)/SR; f = 300 + 900*np.exp(-t/.02)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * env(n, .002, .04)
def clink():
    f0 = rng.uniform(2400, 3400); return tone(f0, .25, .05, ((1, 1), (1.51, .5), (2.37, .3)))
def whoosh(dur=.45, up=False):
    n = int(dur*SR); x = rng.standard_normal(n); t = np.arange(n)/SR
    from numpy.fft import rfft, irfft
    X = rfft(x); fr = np.fft.rfftfreq(n, 1/SR); X *= np.exp(-((fr-1500)/1200)**2); x = irfft(X, n)
    e = np.sin(np.pi*t/dur)**2; return x/np.abs(x).max()*e
def buzz():
    n = int(.35*SR); t = np.arange(n)/SR; x = np.sign(np.sin(2*np.pi*140*t)) * .5 + np.sin(2*np.pi*280*t)*.3
    return x * env(n, .005, .2)
def click(): return tone(2000, .04, .008) + pop()[:int(.04*SR)]*.5
def shimmer():
    out = np.zeros(int(1.2*SR))
    for k, f in enumerate([1568, 1976, 2349, 2637, 3136, 3520]):
        x = tone(f, .8, .3); i = int(k*.09*SR); out[i:i+len(x)] += x[:len(out)-i]
    return out

CUTS = [3.55, 7.7, 12.3, 18.85, 24.85, 28.85, 35.95, 42.4, 47.95, 51.3, 54.75, 60.15, 65.3, 67.2, 70.35, 74.7, 82.35, 87.9, 94.95, 103.15]
for t in CUTS: put(t - .2, whoosh(), .18)
put(.15, whoosh(.7), .25)
for i in range(7): put(8.3 + i*.4, pop(), .4)
POPS = [1.4, 2.3, 12.5, 13.2, 14.2, 17.6, 18.9, 19.0, 19.9, 25.1, 25.5, 27.4, 29.8, 30.3, 30.7, 36.5, 36.8, 37.9, 38.5, 40.0, 41.0,
        49.2, 51.4, 51.6, 52.5, 53.4, 59.1, 60.4, 60.7, 61.4, 63.35, 66.4, 67.8, 69.3, 71.0, 77.9, 79.2, 80.45, 81.5, 81.9, 82.8, 84.1, 85.2, 86.6,
        89.9, 90.3, 95.4, 97.2, 98.6]
for t in POPS: put(t, pop(), .4)
for t in (21.38, 22.22, 23.47): put(t + .33, pop(), .45)
for k in range(14): put(34.2 + k*.08 + .3, clink() if k % 3 else pop(), .15)
for c in range(8): put(T(F(40.1) + c*2 + 8), clink(), .2)
for j in range(4): put(46.6 + j*.1, pop(), .3)
put(47.0, whoosh(.9), .25)
for j in range(5): put(48.2 + j*.12, pop(), .3)
for j in range(12): put(55.9 + j*.17, pop(), .25)
for j in range(6): put(61.9 + j*.12, click(), .25)
for j in range(6): put(72.1 + j*.33 + .25, click(), .3)
put(93.4, buzz(), .2)
put(101.0, shimmer(), .14)
put(103.3, ding(), .35)
pad = np.zeros(N); chords = [(261.6, 329.6, 392.0, 493.9), (220.0, 261.6, 329.6, 392.0), (174.6, 220.0, 261.6, 329.6), (196.0, 246.9, 293.7, 392.0)]
bar = 2.4; t = np.arange(int(bar*SR))/SR
for k in range(int(END/bar)+1):
    ch = chords[k % 4]; x = sum(np.sin(2*np.pi*f*t)*.6 + np.sin(2*np.pi*f*2*t + 1)*.1 for f in ch)
    e = np.minimum(1, t/.6) * np.minimum(1, (bar - t)/.6); i = int(k*bar*SR); seg = (x*e)[:N-i]; pad[i:i+len(seg)] += seg
    for j, f in enumerate((ch[3]*2, ch[2]*2, ch[1]*2, ch[2]*2)): put(k*bar + j*bar/4, tone(f, .5, .18) * .5, .05)
fx += pad/np.abs(pad).max() * .045
sf.write(D + "fx.wav", np.clip(fx, -1, 1).astype(np.float32), SR)
print("eventos", len(ev))
