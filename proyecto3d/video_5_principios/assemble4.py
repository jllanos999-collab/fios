import json, random, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/947719347072/scratchpad/v4/"
FPS = 12
def F(t): return int(round(t * FPS)) + 1
def T(f): return (f - 1) / FPS
END = 85.6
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
LABELS = [(0.2, 5.26, "DESDE CERO", GREY), (5.3, 10.37, "5 PRINCIPIOS HONESTOS", GOLD),
  (10.4, 17.96, "1 · AFILA TU HACHA", RED), (18.0, 26.88, "HABILIDADES DE ALTOS INGRESOS", GREEN),
  (26.9, 35.31, "2 · NO TOQUES TUS INVERSIONES", RED), (35.35, 42.83, "ACTIVOS A LARGO PLAZO", GREEN),
  (42.85, 48.82, "3 · USA TU TIEMPO", RED), (48.85, 55.47, "FRACASAR = APRENDER", BLUE),
  (55.5, 64.44, "4 · ESTUDIANTE ETERNO", RED), (64.47, 70.89, "NUNCA DEJES DE APRENDER", BLUE),
  (70.92, 80.84, "5 · MEJORA TU CÍRCULO", RED), (80.87, END, "GUARDA Y COMPARTE", GOLD)]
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

CUTS = [5.26, 10.37, 17.96, 26.88, 35.31, 42.83, 48.82, 55.47, 64.44, 70.89, 80.84]
for t in CUTS: put(t - .2, whoosh(), .18)
put(.1, whoosh(.7), .2)
POPS = [1.75, 2.75, 3.73, 5.0, 10.5, 12.6, 13.3, 14.1, 22.5, 25.7, 28.4, 35.4, 35.7, 36.5, 36.9, 37.9, 39.7, 40.4, 41.7,
        43.0, 46.1, 47.6, 48.9, 49.3, 49.6, 49.9, 51.5, 53.9, 55.6, 56.7, 59.7, 62.2, 65.24, 66.26, 66.4, 68.4, 69.6, 71.0, 71.9, 74.1, 76.95, 78.6, 79.5]
for t in POPS: put(t, pop(), .4)
for j in range(8): put(11.3 + j*.12, clink(), .18)
for t in (17.96, 19.11, 19.86, 21.18): put(t + .33, pop(), .45)
for j in range(3): put(24.9 + j*.35, click(), .3)
for i in range(7): put(27.0 + i*.12, pop(), .25)
for k in range(10): put(34.15 + k*.05, pop(), .2)
for j in range(3): put(38.75 + j*.2, clink(), .22)
put(39.6, buzz(), .12)
put(53.9, shimmer(), .12)
for i in range(0, 40, 4): put(58.3 + i*.035, click(), .2)
put(64.6, pop(), .45)
put(69.6, buzz(), .15)
for j in range(6): put(73.7 + j*.06, pop(), .25)
for j in range(6): put(74.3 + j*.08, clink(), .15)
put(79.9, shimmer(), .14)
put(80.9, ding(), .35)
pad = np.zeros(N); chords = [(261.6, 329.6, 392.0, 493.9), (220.0, 261.6, 329.6, 392.0), (174.6, 220.0, 261.6, 329.6), (196.0, 246.9, 293.7, 392.0)]
bar = 2.4; t = np.arange(int(bar*SR))/SR
for k in range(int(END/bar)+1):
    ch = chords[k % 4]; x = sum(np.sin(2*np.pi*f*t)*.6 + np.sin(2*np.pi*f*2*t + 1)*.1 for f in ch)
    e = np.minimum(1, t/.6) * np.minimum(1, (bar - t)/.6); i = int(k*bar*SR); seg = (x*e)[:N-i]; pad[i:i+len(seg)] += seg
    for j, f in enumerate((ch[3]*2, ch[2]*2, ch[1]*2, ch[2]*2)): put(k*bar + j*bar/4, tone(f, .5, .18) * .5, .05)
fx += pad/np.abs(pad).max() * .045
sf.write(D + "fx.wav", np.clip(fx, -1, 1).astype(np.float32), SR)
print("eventos", len(ev))
