import json, random, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/947719347072/scratchpad/v2/"
FPS = 12
def F(t): return int(round(t * FPS)) + 1
def T(f): return (f - 1) / FPS
END = 81.9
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
LABELS = [(0.2, 1.4, "QUINCENA: +$1,000", GREEN), (1.6, 3.8, "¿Y EL DINERO?", RED), (5.4, 7.3, "SIN RUTINA", RED),
  (7.4, 11.1, "LA RUTINA: 5 PASOS", GOLD), (11.2, 15.0, "1 · NECESIDADES VS. DESEOS", GREY), (15.0, 17.3, "REVISA 6 MESES", GREY),
  (17.4, 23.1, "NECESIDADES ≤ 50%", GREY), (23.2, 29.4, "2 · FONDO DE EMERGENCIA: 20%", BLUE), (29.5, 32.1, "EN OTRO BANCO", BLUE),
  (32.1, 35.6, "META: 3–6 MESES", BLUE), (35.7, 40.7, "3 · DEUDAS CARAS", RED), (40.8, 45.0, "MÉTODO AVALANCHA", RED),
  (45.0, 47.3, "AHORRAS MILES", GREEN), (47.4, 52.2, "4 · INVERSIÓN", GREEN), (52.2, 56.0, "FONDO INDEXADO · S&P 500", GREEN),
  (56.0, 61.7, "AUTOMATÍZALO", ORA), (61.8, 68.1, "5 · NEGOCIO: HASTA 10%", ORA), (68.2, 74.9, "CRIPTO: MÁX. 5%", ORA),
  (75.0, END, "PRIMERO EL SISTEMA", GOLD)]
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

put(.3, ding(), .5)
for t in (1.4, 3.8, 7.3, 11.1, 17.3, 23.1, 29.4, 35.6, 40.7, 47.3, 55.95, 61.7, 68.1, 74.9): put(t - .2, whoosh(), .18)
for c in range(8): put(1.6 + c*.18, clink(), .12)
for i in range(5): put(7.9 + i*.5, pop(), .4)
for t in (12.0, 13.6, 21.6, 23.3, 29.6, 33.2, 54.3, 65.3, 69.1): put(t, pop(), .45)
for k in range(6): put(15.0 + k*.18 + .3, whoosh(.15), .08)
for t in (17.39, 18.01, 18.87, 19.5, 19.9): put(t + .33, pop(), .3)
for c in range(10): put(T(F(26.1) + c*2 + 4), clink(), .22)
for i in range(3): put(38.44 + i*.25, pop(), .35)
for t in (42.9, 43.8, 44.6): put(t, buzz(), .14); put(t + .17, whoosh(.2), .2)
for c in range(14): put(T(F(45.8) + c % 5 + 12), clink(), .16)
for i in range(9): put(48.4 + i*.45, click(), .25)
for i in range(12): put(56.1 + i*.22, click(), .3)
put(75.0, shimmer(), .16)
pad = np.zeros(N); chords = [(261.6, 329.6, 392.0, 493.9), (220.0, 261.6, 329.6, 392.0), (174.6, 220.0, 261.6, 329.6), (196.0, 246.9, 293.7, 392.0)]
bar = 2.4; t = np.arange(int(bar*SR))/SR
for k in range(int(END/bar)+1):
    ch = chords[k % 4]; x = sum(np.sin(2*np.pi*f*t)*.6 + np.sin(2*np.pi*f*2*t + 1)*.1 for f in ch)
    e = np.minimum(1, t/.6) * np.minimum(1, (bar - t)/.6); i = int(k*bar*SR); seg = (x*e)[:N-i]; pad[i:i+len(seg)] += seg
    for j, f in enumerate((ch[3]*2, ch[2]*2, ch[1]*2, ch[2]*2)): put(k*bar + j*bar/4, tone(f, .5, .18) * .5, .05)
fx += pad/np.abs(pad).max() * .045
sf.write(D + "fx.wav", np.clip(fx, -1, 1).astype(np.float32), SR)
print("eventos", len(ev))
