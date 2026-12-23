"""Subtítulos de una línea: subs.ass (para quemar) y subtitulos.srt (para subir a YouTube). python subs.py carpeta"""
import json, sys
J = json.load(open("tiempos.json")); P = J["palabras"]; MAX = 46
G = []; cur = []
ANCLA = {"y", "o", "de", "del", "la", "el", "los", "las", "un", "una", "a", "al", "en", "que", "se", "su", "tu", "te", "lo", "no", "por", "con", "para", "ni", "si", "es", "son", "unos", "más", "esos", "mismos", "cuando", "cada", "doscientos", "trescientas", "sesenta"}
def corta(L):
    """Divide una frase en líneas parejas, sin dejar artículos o preposiciones colgando."""
    tx = " ".join(w[2] for w in L)
    if len(tx) <= MAX: return [L]
    n = -(-len(tx)//MAX); obj = len(tx)/n; mejor = None; ac = 0
    for i in range(1, len(L)):
        ac += len(L[i-1][2])+1; c = abs(ac-obj)*.8+(14 if L[i-1][2].lower().strip("¿¡,.") in ANCLA else 0)-(12 if L[i-1][2][-1] in ",:;" else 0)+(60 if ac-1 > MAX else 0)-(L[i][0]-L[i-1][1])*14
        if mejor is None or c < mejor[0]: mejor = (c, i)
    return corta(L[:mejor[1]])+corta(L[mejor[1]:])
for i, w in enumerate(P):
    cur.append(w)
    if w[2][-1] in ".?!:" or i+1 == len(P) or P[i+1][3] != w[3]: G += corta(cur); cur = []
E = []
for i, g in enumerate(G):
    a = g[0][0]-.04; sig = G[i+1][0][0]-.04 if i+1 < len(G) else 1e9; E.append((max(0, a), min(sig, g[-1][1]+.45), " ".join(w[2] for w in g)))
T = lambda t, c=",": f"{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d}{c}{int(round(t%1*1000))%1000:03d}"; A = lambda t: f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
open("subtitulos.srt", "w").write("\n".join(f"{i+1}\n{T(a)} --> {T(b)}\n{x}\n" for i, (a, b, x) in enumerate(E)))
open(sys.argv[1]+"/subs.ass", "w").write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,Inter SemiBold,46,&H00FFFFFF,&H00FFFFFF,&H30100C0A,&H80000000,0,0,0,0,100,100,0,0,1,3.2,1.5,2,120,120,44,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""+"\n".join(f"Dialogue: 0,{A(a)},{A(b)},S,,0,0,0,,{x}" for a, b, x in E)+"\n")
print(len(E), "líneas; la más larga", max(len(x) for _, _, x in E), "; más rápida", round(max(len(x)/(b-a) for a, b, x in E), 1), "letras/s"); [print(x) for x in [x for _, _, x in E][:14]+[x for _, _, x in E if x.split()[-1].lower() in ANCLA]]
