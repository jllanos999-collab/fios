"""Narración del anuncio: python voz.py carpeta -> voz.wav (limpia, pausas medidas) y tiempos.json"""
import json, subprocess, base64, sys, os, numpy as np, soundfile as sf
d = sys.argv[1]; SR = 48000; L = [l.strip() for l in open("guion.txt") if l.strip()]; PAUSA = [.15, .28, .75, .55, .5, .5, .55, .5]
def graba(nom, texto, **extra):
    if os.path.exists(f"{d}/{nom}.mp3") and os.path.exists(f"{d}/al_{nom}.json" if nom != "v" else d+"/al.json"): return
    json.dump({"text": texto, **extra, "model_id": "eleven_turbo_v2_5", "language_code": "es", "voice_settings": {"stability": .45, "similarity_boost": .8, "style": .2, "use_speaker_boost": True, "speed": 1.03}}, open(d+"/b.json", "w"))
    r = subprocess.run(["curl", "-s", "--max-time", "100", "-H", "Content-Type: application/json", "--data-binary", f"@{d}/b.json", "https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"], capture_output=True, text=True); j = json.loads(r.stdout)
    if "audio_base64" not in j: sys.exit(str(j)[:400])
    open(f"{d}/{nom}.mp3", "wb").write(base64.b64decode(j["audio_base64"])); json.dump(j["alignment"], open(f"{d}/al_{nom}.json" if nom != "v" else d+"/al.json", "w"))
def lee(nom, al):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/{nom}.mp3", "-af", "highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90,loudnorm=I=-16:TP=-2:LRA=7", "-ar", str(SR), "-ac", "1", f"{d}/{nom}.wav"], check=True)
    a, _ = sf.read(f"{d}/{nom}.wav", dtype="float32"); al = json.load(open(d+"/"+al)); W = []; cur = None; n = 0
    for c, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if c.isspace():
            if cur: W.append(cur); cur = None
            if c == "\n": n += 1
            continue
        cur = cur or [s, e, "", n//2]; cur[1] = e; cur[2] += c
    return a, W+[cur] if cur else W
graba("v", "\n\n".join(L)); graba("linea2", L[2], previous_text=L[1], next_text=L[3])      # la línea 2 se grabó aparte
TOMAS = {None: lee("v", "al.json"), 2: lee("linea2", "al_linea2.json")}
out = np.zeros(0, "f4"); pal = []; lin = []; en = lambda a, t: float(np.sqrt(np.mean(a[int(t*SR):int(t*SR)+480]**2)+1e-12))
for i in range(len(L)):
    a, W = TOMAS.get(i, TOMAS[None]); W = [[*x[:3], i] for x in W] if i in TOMAS else W; w = [x for x in W if x[3] == i]; ant = [x for x in W if x[3] == i-1]; sig = [x for x in W if x[3] == i+1]; lo = (ant[-1][1]+w[0][0])/2 if ant else 0; hi = (w[-1][1]+sig[0][0])/2 if sig else len(a)/SR
    p = max(lo, w[0][0]-.12); q = w[-1][1]
    while q < hi-.01 and en(a, q) > .004: q += .01
    q = min(hi, q+.08); x = a[int(p*SR):int(q*SR)].copy(); f = 480; x[:f] *= np.linspace(0, 1, f); x[-f*2:] *= np.linspace(1, 0, f*2); out = np.concatenate([out, np.zeros(int(PAUSA[i]*SR), "f4")]); t = len(out)/SR-p; out = np.concatenate([out, x]); ws = [[round(s+t, 3), round(e+t, 3), z, i] for s, e, z, _ in w]; pal += ws; lin.append(dict(a=ws[0][0], b=ws[-1][1], txt=L[i]))
total = round(len(out)/SR+2.6, 2); v = np.zeros(int(total*SR), "f4"); v[:len(out)] = out; sf.write(d+"/voz.wav", v, SR); json.dump(dict(palabras=pal, lineas=lin, total=total), open("tiempos.json", "w"), ensure_ascii=False); print(total, *[f'\n{l["a"]}-{l["b"]} {l["txt"]}' for l in lin])
