"""Mete las frases regrabadas en su hueco exacto, sin mover el resto: python injerta_voz.py carpeta linea:toma ...  (voz_base.wav -> voz.wav; tiempos_base.json -> tiempos.json)"""
import json, subprocess, sys, os, numpy as np, soundfile as sf
d = sys.argv[1]; T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiempos_base.json"))); P = T["palabras"]; v, SR = sf.read(f"{d}/voz_base.wav", dtype="float32"); o = v.copy(); peor = 0; N = [list(w) for w in P]
def frases(W):  # corta donde acaba una frase: punto, interrogación, dos puntos o puntos suspensivos
    F = [[]]
    for w in W:
        F[-1].append(w)
        if w[2][-1] in ".?:!": F.append([])
    return [f for f in F if f]
def lee(f, filtro): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-af", filtro, "-ar", str(SR), "-ac", "1", f"{d}/p/_.wav"], check=True); return sf.read(f"{d}/p/_.wav", dtype="float32")[0]
rms = lambda x: np.sqrt(np.mean(x[np.abs(x) > .01]**2))
for arg in sys.argv[2:]:
    id, tk = arg.split(":"); f = f"{d}/p/{id}_{tk}"; al = json.load(open(f+".json")); W = []; c = None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace(): c = None; continue
        if c is None: c = [s, e, ""]; W.append(c)
        c[1] = e; c[2] += ch
    i0 = next(i for i, w in enumerate(P) if w[3] == id); n = sum(w[3] == id for w in P); V = P[i0:i0+n]; assert len(W) == n, (id, len(W), n); sig = P[i0+n][0] if i0+n < len(P) else V[-1][1]+2
    a = lee(f+".mp3", "acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90"); A, B = frases(V), frases(W); ini, fin = int((V[0][0]-.06)*SR), int((sig-.06)*SR); g = rms(v[ini:fin])/rms(a); o[ini:fin] = 0; inf = []
    D_ = [y[-1][1]-y[0][0] for y in B]; O = [x[0][0] for x in A]; r = .99; S0 = None
    while S0 is None:  # la velocidad mínima con la que todo cabe, dejando que cada frase se adelante un poco
        r += .01; q = sig-.16+.0; s_ = []
        for k in reversed(range(len(B))): q = min(O[k], q-D_[k]/r-(.17 if k+1 < len(B) else 0)); s_.insert(0, q)
        if s_[0] >= O[0]-.12: S0 = s_
    peor = max(peor, r); inf = [f"{r:.2f}", f"adelanto {max(o_-s for o_, s in zip(O, S0)):.2f}"]
    for k, y in enumerate(B):
        s0 = max(0, y[0][0]-.05); s1 = min(len(a)/SR, y[-1][1]+.12, B[k+1][0][0]-.03 if k+1 < len(B) else 99); sf.write(f"{d}/p/t.wav", np.clip(a[int(s0*SR):int(s1*SR)], -1, 1), SR)
        q = lee(f"{d}/p/t.wav", f"atempo={r:.4f},volume={g:.4f},alimiter=limit=.8:level=false:attack=3:release=60"); m = 384; q[:m] *= np.linspace(0, 1, m); q[-m:] *= np.linspace(1, 0, m); p = int((S0[k]-.05/r)*SR); e = min(p+len(q), len(o)); o[p:e] += q[:e-p]
    j = i0
    for k, y in enumerate(B):
        for w in y: N[j][0], N[j][1] = round(S0[k]+(w[0]-y[0][0])/r, 3), round(S0[k]+(w[1]-y[0][0])/r, 3); j += 1
    print(id, tk, "ajuste", *inf)
pk = np.abs(o).max(); print("pico", round(float(pk), 3), "peor ajuste", round(peor, 2)); sf.write(f"{d}/voz.wav", o*min(1, .9/pk), SR)
for l in T["lineas"]: q = [w for w in N if w[3] == l["id"]]; l["a"], l["b"] = q[0][0], q[-1][1]
T["palabras"] = N; json.dump(T, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiempos.json"), "w"), ensure_ascii=False)
