# Arma subtítulos ASS, etiquetas y efectos de sonido sincronizados con la voz.
import json, random, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/947719347072/scratchpad/v3d/"
W = json.load(open("/tmp/claude-0/s/947719347072/scratchpad/vid2/words.json"))
FPS = 12
def F(t): return int(round(t * FPS)) + 1
def T(f): return (f - 1) / FPS

# ---------- texto corregido ----------
fix = {19: "qué", 49: "ganas", 67: "duermes.", 114: "En", 154: "truco:", 159: "mano.", 160: "automatiza"}
merge_next = {53, 95, 130, 143, 160, 179}   # "25"+"%", "automátis"+"a", "puedes"+"hacer"
words = []; i = 0
while i < len(W):
    s, e, w = W[i]; w = fix.get(i, w)
    if i in merge_next:
        nxt = W[i+1][2]
        w = (w + nxt) if nxt == "%" else w
        if i == 179: w = "posees"
        e = W[i+1][1]; i += 1
    words.append([s, e, w]); i += 1
words[-1][1] = max(words[-1][1], 66.0)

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

# ---------- etiquetas de concepto ----------
GREEN, RED, BLUE, GREY, YEL, ORA, GOLD = "3DBE5C", "E53935", "3E8EE8", "8A93A3", "F5C431", "FF7A2F", "F4B92E"
LABELS = [(0.25, 1.45, "VIERNES: +$1,000", GREEN), (1.6, 4.95, "MARTES: $0", RED),
          (12.3, 15.45, "25 / 15 / 50 / 10", GOLD), (15.6, 17.6, "SUELDO: $1,000", GREEN),
          (17.9, 27.0, "25% CRECIMIENTO · $250", GREEN), (28.6, 32.2, "INTERÉS COMPUESTO", GREEN),
          (32.4, 36.0, "15% ESTABILIDAD · $150", BLUE), (36.0, 39.1, "META: 6 MESES", BLUE),
          (41.9, 44.2, "NADA DE RIESGO", RED), (44.4, 50.2, "50% NECESIDADES · $500", GREY),
          (50.5, 54.5, "10% DISFRUTE · $100", YEL), (57.2, 62.1, "AUTOMATIZA", ORA), (62.3, 66.3, "POSEE ACTIVOS", ORA)]
def bgr(h): return h[4:6] + h[2:4] + h[0:2]
for a, b, txt, col in LABELS:
    txtcol = "&H202020&" if col in (YEL, GOLD) else "&HFFFFFF&"
    ev.append(f"Dialogue: 2,{ts(a)},{ts(b)},Lab,,0,0,0,,{{\\3c&H{bgr(col)}&\\c{txtcol}\\fscx70\\fscy70\\t(0,140,\\fscx108\\fscy108)\\t(140,220,\\fscx100\\fscy100)\\fad(0,120)}}{txt}")
ev.append(f"Dialogue: 0,{ts(0)},{ts(66.3)},Foot,,0,0,0,,Contenido educativo, no es asesoría financiera.")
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
SR = 48000; N = int(66.4 * SR); fx = np.zeros(N)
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
put(.35, ding(), .5)
for t in (1.45, 4.95, 8.6, 17.6, 27.0, 32.2, 39.1, 44.2, 50.2, 53.5, 54.5, 62.1): put(t - .2, whoosh(), .18)
for t in (13.10, 13.90, 14.40, 15.10, 15.55, 21.5, 33.9, 45.96, 51.86): put(t, pop(), .45)
FALLS = [(19.40, 10), (32.45, 6), (44.50, 18), (50.60, 4)]
for t0, n in FALLS:
    for c in range(n):
        f0 = F(t0) + c*2 if n < 12 else F(t0) + c
        put(T(f0 + 4), clink(), .22)
put(11.62, clink(), .2); put(11.75, clink(), .15)
put(28.6, shimmer(), .18)
put(41.9, buzz(), .12)
put(53.9, clink(), .35); put(53.95, clink(), .25)
for i in range(4): put(57.2 + i*.45 + .55, click(), .35)
# cama musical suave (acordes con pad)
pad = np.zeros(N); chords = [(261.6, 329.6, 392.0, 493.9), (220.0, 261.6, 329.6, 392.0), (174.6, 220.0, 261.6, 329.6), (196.0, 246.9, 293.7, 392.0)]
bar = 2.4; t = np.arange(int(bar*SR))/SR
for k in range(int(66.4/bar)+1):
    ch = chords[k % 4]; x = sum(np.sin(2*np.pi*f*t)*.6 + np.sin(2*np.pi*f*2*t + 1)*.1 for f in ch)
    e = np.minimum(1, t/.6) * np.minimum(1, (bar - t)/.6); i = int(k*bar*SR); seg = (x*e)[:N-i]; pad[i:i+len(seg)] += seg
    for j, f in enumerate((ch[3]*2, ch[2]*2, ch[1]*2, ch[2]*2)):   # arpegio suave tipo lo-fi
        put(k*bar + j*bar/4, tone(f, .5, .18) * .5, .05)
pad = pad/np.abs(pad).max()
fx += pad * .045
fx[int(62.0*SR):] *= 1.0
sf.write(D + "fx.wav", np.clip(fx, -1, 1).astype(np.float32), SR)
print("chunks", len(chunks), "events", len(ev))
