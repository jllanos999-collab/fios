import json, random, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/947719347072/scratchpad/v5/"
FPS = 24
def F(t): return int(round(t * FPS)) + 1
def T(f): return (f - 1) / FPS
END = 33.4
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


GREEN, RED, BLUE, GREY, YEL, ORA, GOLD = "1FA64A", "E53935", "2F7FD6", "8A93A3", "F5C431", "FF7A2F", "F4B92E"
PURP = "8E6CEF"
LABELS = [(3.2, 4.95, "¿A DÓNDE SE FUE?", GOLD), (4.98, 11.5, "FUGA 1 · EL COLMADO", RED), (11.53, 16.85, "FUGA 2 · SÚPER SIN LISTA", ORA),
  (16.88, 21.88, "FUGA 3 · EL VIERNES", PURP), (21.91, 28.48, "LA SOLUCIÓN", GREEN), (28.51, 30.65, "PRÓXIMA PARADA: LIBERTAD", BLUE), (30.68, END, "GUARDA ESTE VIDEO", GOLD)]
def bgr(h): return h[4:6] + h[2:4] + h[0:2]
for a, b, txt, col in LABELS:
    txtcol = "&H202020&" if col in (YEL, GOLD) else "&HFFFFFF&"
    ev.append(f"Dialogue: 2,{ts(a)},{ts(b)},Lab,,0,0,0,,{{\\3c&H{bgr(col)}&\\c{txtcol}\\fscx70\\fscy70\\t(0,140,\\fscx108\\fscy108)\\t(140,220,\\fscx100\\fscy100)\\fad(0,120)}}{txt}")
# gancho grande visible desde el primer cuadro (sin animación de entrada)
ev.append(f"Dialogue: 3,{ts(0)},{ts(3.17)},Hook,,0,0,0,,TU SUELDO\\NDURA {{\\c&H00D7FF&}}5 DÍAS")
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
Style: Hook,Inter Display Black,124,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,10,4,8,40,40,190,1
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

CUTS = [1.45, 3.2, 4.95, 7.35, 11.5, 14.0, 16.85, 18.9, 21.88, 24.52, 28.48, 30.65]
for t in CUTS: put(t - .2, whoosh(.4), .16)
put(0, pop(), .5); put(.02, clink(), .2)
put(1.85, buzz(), .12)
for i in range(4): put(1.95 + i*.26, whoosh(.3), .14); put(1.98 + i*.26, clink(), .16)
for t in (7.5, 7.68, 7.55): put(t, pop(), .35)
for i in range(30): put(9.76 + i*.045, clink(), .13)
put(10.35, buzz(), .14); put(10.3, pop(), .4)
put(14.72, pop(), .35)
for i in range(11): put(15.54 + i*.075, pop(), .28)
for i in range(4): put(16.36 + i*.08, pop(), .28)
put(15.97, buzz(), .1)
for i in range(4): put(18.95 + i*.28, click(), .22)
put(19.0, pop(), .35)
for i in range(8): put(20.5 + i*.07, clink(), .15)
put(20.62, buzz(), .15)
put(22.05, ding(), .22)
for i in range(10): put(24.68 + i*.035, clink(), .13)
put(25.2, whoosh(.4), .14); put(25.68, clink(), .3); put(25.72, ding(), .22); put(25.32, pop(), .3); put(26.5, pop(), .35)
for t in (26.72, 27.12, 27.52): put(t, clink(), .28); put(t+.02, pop(), .22)
put(29.0, ding(), .16); put(30.7, shimmer(), .13); put(31.3, clink(), .14)
pad = np.zeros(N); chords = [(261.6, 329.6, 392.0, 493.9), (220.0, 261.6, 329.6, 392.0), (174.6, 220.0, 261.6, 329.6), (196.0, 246.9, 293.7, 392.0)]
bar = 2.09; t = np.arange(int(bar*SR))/SR
for k in range(int(END/bar)+1):
    ch = chords[k % 4]; x = sum(np.sin(2*np.pi*f*t)*.6 + np.sin(2*np.pi*f*2*t + 1)*.1 for f in ch)
    e = np.minimum(1, t/.6) * np.minimum(1, (bar - t)/.6); i = int(k*bar*SR); seg = (x*e)[:N-i]; pad[i:i+len(seg)] += seg
    for j, f in enumerate((ch[3]*2, ch[2]*2, ch[1]*2, ch[2]*2)): put(k*bar + j*bar/4, tone(f, .5, .18) * .5, .05)
fx += pad/np.abs(pad).max() * .05
sf.write(D + "fx.wav", np.clip(fx, -1, 1).astype(np.float32), SR)
print("eventos", len(ev))
