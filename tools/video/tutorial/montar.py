"""Monta el tutorial: voz de Fia en su lugar exacto + música de fondo + efectos suaves, y une el video.

La música se compone aquí mismo (acordes, bajo, arpegio y percusión suave), así no tiene problemas de derechos.
Uso:  python3 montar.py audio     -> out/tutorial/audio.wav
      python3 montar.py video     -> out/tutorial/FiOS-tutorial-Fia3D.mp4 y un clip por escena
"""
import importlib.util, json, os, re, subprocess, sys
import numpy as np

VIDEO = os.environ.get('FIOS_VIDEO', 'tutorial')  # 'tutorial', 'actualizacion' o 'fundadores'
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', VIDEO)
OUT = os.path.join(HERE, '..', 'out', VIDEO)
SR = 44100
TL = json.load(open(os.path.join(OUT, 'timeline.json')))
TOTAL = TL['total']; N = int(round(TOTAL * SR))
rng = np.random.default_rng(11)

def decode(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)

def put(buf, x, t):
    i = int(round(t * SR)); j = min(len(buf), i + len(x))
    if j > i: buf[i:j] += x[: j - i]

# ------------------------------------------------------------------ voz
def corte(a, fin, sig):
    """Punto más silencioso entre el final de una palabra y el inicio de la siguiente (para que la pausa no se oiga)."""
    i, j = int((fin - 0.03) * SR), int(((sig if sig else fin + 0.1) + 0.02) * SR); w = int(0.012 * SR); j = min(len(a), max(j, i + 3 * w))
    e = np.convolve(a[i:j] ** 2, np.ones(w) / w, 'same')[w:-w]
    return i + w + int(np.flatnonzero(e <= max(e.min() * 2, 1e-9))[0])

def borde(x, ms=8):
    x = x.copy(); n = min(len(x) // 2, int(ms / 1000 * SR))
    if n: x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x

def voice():
    v = np.zeros(N)
    for s in TL['scenes']:
        a = decode(os.path.join(HERE, 'voz', s['id'] + '.mp3'))
        parts, last = [], 0
        for h in s['holds']:  # silencios extra en mitad de la frase (para que la app alcance)
            k = corte(a, h['afterAudio'], h.get('next'))
            parts += [borde(a[last:k]), np.zeros(int(round(h['sec'] * SR)))]; last = k
        parts.append(borde(a[last:]))
        put(v, np.concatenate(parts), s['start'] + s['lead'])
    return v

# ------------------------------------------------------------------ música
def midi(n): return 440.0 * 2 ** ((n - 69) / 12)
BPM = 82; BEAT = 60 / BPM; BAR = 4 * BEAT; CH = 2 * BAR
# Re mayor: Dmaj9, Bm9, Gmaj9, A9sus4
CHORDS = [[50, 57, 61, 64, 66], [47, 54, 57, 62, 64], [43, 50, 54, 59, 64], [45, 52, 55, 59, 62]]
ROOTS = [38, 35, 31, 33]

def osc_saw(f, t, nh=7, tilt=1.7, ph=0.0):
    y = np.zeros_like(t)
    for h in range(1, nh + 1):
        if f * h > 9000: break
        y += np.sin(2 * np.pi * f * h * t + ph * h) / h ** tilt
    return y

def music():
    L = np.zeros(N); R = np.zeros(N); t_all = np.arange(N) / SR
    nchords = int(np.ceil(TOTAL / CH)) + 1
    # pad: cada acorde entra y sale en fundido largo
    for c in range(nchords):
        t0 = c * CH - 1.2; t1 = (c + 1) * CH + 1.2
        i0 = max(0, int(t0 * SR)); i1 = min(N, int(t1 * SR))
        if i1 <= i0: continue
        t = t_all[i0:i1]; u = (t - t0) / (t1 - t0)
        env = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.5
        for k, n in enumerate(CHORDS[c % 4]):
            f = midi(n + 12 if k == 0 else n)
            for det, pan in ((-0.0025, 0.3), (0.0025, 0.7)):
                y = osc_saw(f * (1 + det), t, ph=k * 1.3 + det * 400) * env * 0.022
                L[i0:i1] += y * (1 - pan); R[i0:i1] += y * pan
    # bajo suave en los tiempos 1 y 3
    for b in range(int(TOTAL / BEAT) + 1):
        if b % 2: continue
        tb = b * BEAT; c = int(tb // CH) % 4
        i0 = int(tb * SR); n = int(1.3 * SR); i1 = min(N, i0 + n)
        if i1 <= i0: continue
        t = np.arange(i1 - i0) / SR
        y = (np.sin(2 * np.pi * midi(ROOTS[c]) * t) + 0.25 * np.sin(4 * np.pi * midi(ROOTS[c]) * t)) * np.minimum(1, t / 0.02) * np.exp(-t / 0.55) * 0.09
        L[i0:i1] += y; R[i0:i1] += y
    # arpegio con eco (entra después de la portada y sale antes del cierre)
    pat = [0, 2, 1, 3, 2, 4, 3, 1]
    s1 = TL['scenes'][1]['start']; s_end = TL['scenes'][-1]['start'] + 1.0
    aL = np.zeros(N); aR = np.zeros(N)
    for k in range(int(TOTAL / (BEAT / 2)) + 1):
        tk = k * BEAT / 2
        if tk < s1 - 0.5 or tk > s_end: continue
        c = int(tk // CH) % 4; n = CHORDS[c][pat[k % 8]] + 12
        i0 = int(tk * SR); i1 = min(N, i0 + int(0.9 * SR)); t = np.arange(i1 - i0) / SR
        f = midi(n); y = (np.sin(2 * np.pi * f * t) + 0.22 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / 0.004) * np.exp(-t / 0.22) * 0.03
        pan = 0.35 + 0.3 * ((k * 3) % 5) / 4
        aL[i0:i1] += y * (1 - pan); aR[i0:i1] += y * pan
    d = int(BEAT * 0.75 * SR)
    for _ in range(4):  # eco de corchea con puntillo, alternando lados
        eL = np.zeros(N); eR = np.zeros(N); eL[d:] = aR[:-d] * 0.38; eR[d:] = aL[:-d] * 0.38
        aL, aR = aL + eL, aR + eR
    L += aL; R += aR
    # percusión muy suave
    p0 = TL['scenes'][1]['start']; p1 = TL['scenes'][-1]['start']
    for b in range(int(TOTAL / BEAT) + 1):
        tb = b * BEAT
        if tb < p0 or tb > p1: continue
        if b % 2 == 0:
            i0 = int(tb * SR); i1 = min(N, i0 + int(0.35 * SR)); t = np.arange(i1 - i0) / SR
            f = 52 + 60 * np.exp(-t / 0.03); ph = 2 * np.pi * np.cumsum(f) / SR
            y = np.sin(ph) * np.exp(-t / 0.13) * 0.11; L[i0:i1] += y; R[i0:i1] += y
        for off in (0.5,):
            i0 = int((tb + off * BEAT) * SR); i1 = min(N, i0 + int(0.06 * SR)); t = np.arange(i1 - i0) / SR
            nz = np.diff(rng.standard_normal(i1 - i0 + 1)); y = nz * np.exp(-t / 0.012) * 0.006
            L[i0:i1] += y * 0.8; R[i0:i1] += y
    # reverb: ruido con caída exponencial (convolución por bloques)
    ir_n = int(1.9 * SR); ti = np.arange(ir_n) / SR
    irL = rng.standard_normal(ir_n) * np.exp(-ti / 0.45); irR = rng.standard_normal(ir_n) * np.exp(-ti / 0.45)
    irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
    def conv(x, ir):
        B = 1 << 18; nfft = 1 << int(np.ceil(np.log2(B + len(ir)))); H = np.fft.rfft(ir, nfft); y = np.zeros(len(x) + len(ir))
        for i in range(0, len(x), B):
            seg = x[i:i + B]; yy = np.fft.irfft(np.fft.rfft(seg, nfft) * H, nfft)[: len(seg) + len(ir) - 1]; y[i:i + len(yy)] += yy
        return y[: len(x)]
    L = L + 0.32 * conv(L, irL); R = R + 0.32 * conv(R, irR)
    # fundido de entrada y salida
    fade = np.ones(N); fi = int(1.5 * SR); fo = int(3.0 * SR)
    fade[:fi] = np.linspace(0, 1, fi) ** 2; fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
    return L * fade, R * fade

# ------------------------------------------------------------------ efectos
def sfx():
    L = np.zeros(N); R = np.zeros(N)
    # "whoosh" suave en cada cambio de escena
    for s in TL['scenes'][1:]:
        n = int(0.7 * SR); t = np.arange(n) / SR
        w = np.cumsum(rng.standard_normal(n)); w -= np.convolve(w, np.ones(64) / 64, 'same'); w /= np.abs(w).max() + 1e-9
        env = np.sin(np.pi * t / t[-1]) ** 3 * 0.035
        pan = t / t[-1]
        i0 = int((s['start'] - 0.35) * SR)
        if i0 < 0: continue
        put(L, w * env * (1 - pan), i0 / SR); put(R, w * env * pan, i0 / SR)
    # campanita al principio y al final
    for tb, notes in ((0.35, [74, 81]), (TL['scenes'][-1]['start'] + 0.4, [74, 78, 81])):
        for k, n in enumerate(notes):
            m = int(2.5 * SR); t = np.arange(m) / SR; f = midi(n + 12)
            y = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.15)) * np.exp(-t / 0.7) * 0.05
            put(L, y, tb + k * 0.12); put(R, y, tb + k * 0.12 + 0.01)
    return L, R

def duck(v, baja=0.5, margen=0):
    env = np.abs(v); k = int(0.05 * SR); c = np.cumsum(np.concatenate([[0], env])); m = (c[k:] - c[:-k]) / k
    m = np.concatenate([m, np.full(len(v) - len(m), m[-1] if len(m) else 0)])
    on = (m > 0.01).astype(float)
    if margen:  # la música ya está abajo cuando empieza la frase y no sube hasta que termina la última sílaba
        a = int(margen * SR); c3 = np.cumsum(np.concatenate([np.zeros(a + 1), on, np.zeros(a)])); on = (c3[2 * a:] - c3[: len(v) + 1])[: len(v)] > 0.5; on = on.astype(float)
    k2 = int(0.35 * SR); c2 = np.cumsum(np.concatenate([[0], on])); sm = (c2[k2:] - c2[:-k2]) / k2
    sm = np.concatenate([np.zeros(k2 // 2), sm, np.zeros(len(v) - len(sm) - k2 // 2)])[: len(v)]
    return 1 - baja * sm

def write(path, L, R):
    x = np.stack([L, R], 1).astype(np.float32).tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', path], input=x, check=True)

def audio_propio(ruta):
    """Video con su propia música y efectos (musica.py): mezcla con volumen fijo, sin que el nivel suba y baje solo."""
    e = importlib.util.spec_from_file_location('musica', ruta); m = importlib.util.module_from_spec(e); e.loader.exec_module(m)
    p = m.pistas(TL, N, SR); vz = os.path.join(OUT, 'voz.wav'); v = voice(); write(vz, v, v)
    # voz: compresión ligera; y a su altura se ponen la música y los efectos
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', vz, '-af', 'highpass=f=75,acompressor=threshold=-21dB:ratio=2.4:attack=5:release=120:makeup=1.35', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).astype(np.float64)[:N]; v = np.pad(v, (0, N - len(v))); g = duck(v, p['baja'], 0.17)
    M = [p['mL'] * p['vol'] * g, p['mR'] * p['vol'] * g]; h = duck(v, p.get('baja_fx', 0), 0.05); F = [p['sL'] * h, p['sR'] * h]; mez = os.path.join(OUT, 'audio_mezcla.wav'); write(mez, v + M[0] + F[0], v + M[1] + F[1])
    r = subprocess.run(['ffmpeg', '-i', mez, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mez, '-af', f'volume={-15 - I:.2f}dB,alimiter=limit=0.82:attack=3:release=60:level=false', '-ar', str(SR), os.path.join(OUT, 'audio.wav')], check=True)
    np.savez_compressed(os.path.join(OUT, 'pistas.npz'), v=v.astype(np.float32), m=((M[0] + M[1]) / 2).astype(np.float32), f=((F[0] + F[1]) / 2).astype(np.float32))
    print('AUDIO', os.path.join(OUT, 'audio.wav'), f'{TOTAL:.2f} s · mezcla {I:.1f} LUFS -> -15')

def audio():
    propia = os.path.join(HERE, 'musica.py')
    if os.path.exists(propia): return audio_propio(propia)
    v = voice(); mL, mR = music(); sL, sR = sfx()
    g = duck(v); peak = max(np.abs(mL).max(), np.abs(mR).max())
    mus = 0.10 / peak
    L = v + mL * mus * g + sL; R = v + mR * mus * g + sR
    raw = os.path.join(OUT, 'audio_mezcla.wav'); write(raw, L, R)
    # voz con un poco de compresión y todo a -16 LUFS (lo normal en redes)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'acompressor=threshold=-21dB:ratio=2.2:attack=6:release=140,loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', str(SR), os.path.join(OUT, 'audio.wav')], check=True)
    print('AUDIO', os.path.join(OUT, 'audio.wav'), f'{TOTAL:.2f} s')

def video():
    fr = os.path.join(OUT, 'frames'); final = os.path.join(OUT, f'FiOS-{VIDEO}-Fia3D.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(TL['fps']), '-i', os.path.join(fr, '%05d.jpg'), '-i', os.path.join(OUT, 'audio.wav'),
                    # los JPG usan la matriz de color antigua (bt601): se pasa a bt709, la que esperan los teléfonos en HD
                    '-vf', 'scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', final], check=True)
    print('VIDEO', final)
    cd = os.path.join(OUT, 'clips'); os.makedirs(cd, exist_ok=True)
    for s in TL['scenes']:
        a = max(0, s['start'] - 0.1); b = s['start'] + s['dur'] + 0.1
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-to', f'{b:.3f}', '-i', final, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                        '-af', 'afade=t=in:d=0.15,afade=t=out:st=%.3f:d=0.3' % (b - a - 0.3), '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', os.path.join(cd, s['id'] + '.mp4')], check=True)
    print('CLIPS', cd)

if __name__ == '__main__':
    {'audio': audio, 'video': video}[sys.argv[1] if len(sys.argv) > 1 else 'audio']()
