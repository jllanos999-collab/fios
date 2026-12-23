"""Une los bloques de voz: tope de pausas, volumen parejo y tiempos por palabra y por frase. python audio.py carpeta"""
import json, subprocess, sys, numpy as np, soundfile as sf
d = sys.argv[1]; SR = 48000; ORD = ["gancho", "v1", "v2", "v3", "v4", "v5", "v6", "v7", "cierre"]
ANTES = {b: 2.0 for b in ORD}; ANTES.update(gancho=.25, cierre=1.6); COLA, TOPE = 9.0, .85
t = 0; pal = []; lin = []; cap = {}; out = []
for b in ORD:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/voz_{b}.mp3", "-af", "acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90,loudnorm=I=-16:TP=-2:LRA=7", "-ar", str(SR), "-ac", "1", f"{d}/v_{b}.wav"], check=True)
    a, _ = sf.read(f"{d}/v_{b}.wav", dtype="float32"); al = json.load(open(f"{d}/al_{b}.json")); W = []; cur = None; L = 0
    for c, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if c.isspace():
            if cur: W.append(cur); cur = None
            if c == "\n": L += 1
            continue
        if not cur: cur = [s, e, "", L//2]
        cur[1] = e; cur[2] += c
    if cur: W.append(cur)
    cortes = [(x[1]+TOPE/2, y[0]-TOPE/2) for x, y in zip(W, W[1:]) if y[0]-x[1] > TOPE]; F = int(.01*SR); y = None; p0 = 0
    for s, e in cortes+[(len(a)/SR, None)]:
        p = a[int(p0*SR):int(s*SR)]; r = np.linspace(0, 1, F, dtype="f4"); y = p if y is None else np.concatenate([y[:-F], y[-F:]*(1-r)+p[:F]*r, p[F:]]); p0 = e
    def m(x):
        q = 0
        for s, e in cortes:
            if x >= e: q += e-s-.01
        return x-q
    fin = m(W[-1][1])+.25; y = y[:int(fin*SR)]; y[-960:] *= np.linspace(1, 0, 960); t += ANTES[b]; cap[b] = round(t, 3); out += [np.zeros(int(round(t*SR))-sum(map(len, out)), "f4"), y]
    n0 = len(pal); pal += [[round(t+m(s), 3), round(t+m(e), 3), w, f"{b}.{l+1}"] for s, e, w, l in W]
    for w in pal[n0:]:
        if not lin or lin[-1]["id"] != w[3]: lin.append(dict(id=w[3], a=w[0], b=w[1], txt=w[2]))
        else: lin[-1]["b"] = w[1]; lin[-1]["txt"] += " "+w[2]
    t += len(y)/SR
total = round(t+COLA, 2); out.append(np.zeros(int(total*SR)-sum(map(len, out)), "f4")); v = np.concatenate(out); sf.write(f"{d}/voz.wav", v, SR)
json.dump(dict(palabras=pal, lineas=lin, capitulos=cap, total=total), open("tiempos.json", "w"), ensure_ascii=False)
print("total", total, f"= {int(total//60)}:{total%60:04.1f}", cap); [print(f'{l["id"]:10s}{l["a"]:7.2f}-{l["b"]:7.2f} {l["b"]-l["a"]:5.1f}s {l["txt"][:70]}') for l in lin]
