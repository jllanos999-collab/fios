import json, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
x, sr = sf.read("voz_in.wav"); W = json.load(open("/tmp/claude-0/s/947719347072/scratchpad/vid2/words.json"))
meter = pyln.Meter(sr, block_size=0.2)
# segmentos cortos: grupos de palabras de ~0.6-1.2 s, cortando en huecos
segs = []; cur = [W[0][0], W[0][1]]
for s, e, _ in W[1:]:
    if s - cur[1] < 0.2 and e - cur[0] < 1.3: cur[1] = e
    else: segs.append(cur); cur = [s, e]
segs.append(cur)
CH = "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=150:makeup=2,alimiter=limit=0.89"
def loud(y, a, b):
    seg = y[int(a*sr):int(b*sr)]
    if len(seg) < int(.45*sr): seg = np.pad(seg, (0, int(.45*sr)-len(seg)))
    return meter.integrated_loudness(seg)
gdb = np.zeros(len(segs)); t = np.arange(len(x))/sr
for it in range(4):
    pts_t = []; pts_g = []
    for (a, b), gi in zip(segs, gdb): pts_t += [a-.03, b+.03]; pts_g += [gi, gi]
    y = x * 10**(np.interp(t, pts_t, pts_g)/20)
    sf.write("tmp_lvl.wav", y, sr)
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i","tmp_lvl.wav","-af",CH,"tmp_out.wav"], check=True)
    z, _ = sf.read("tmp_out.wav")
    L = np.array([loud(z, a, b) for a, b in segs]); ok = np.isfinite(L)
    tgt = np.median(L[ok])
    print(f"pasada {it}: rango {L[ok].max()-L[ok].min():.1f} dB, desviación {L[ok].std():.2f} dB")
    gdb = np.clip(gdb + np.where(ok, (tgt - L)*0.8, 0), -8, 8)
sf.write("voz_lvl.wav", y, sr)
