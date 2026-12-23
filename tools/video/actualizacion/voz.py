"""Voz de Fia para los videos hechos por partes (actualizacion, fundadores). Cada escena se arma con partes:
  - texto nuevo: se pide a ElevenLabs (modelo de media tarifa) y se guarda en voz/partes/ para no pagarlo dos veces;
  - {"de": escena, "t": frase}: se recorta de la voz ya grabada del tutorial (../tutorial/voz), sin gastar caracteres.
  - {"t": frase, "cambia": "financie", "di": "la fináncie"}: si la última palabra de una frase salió mal acentuada, se
    graba solo ese trozo (escrito como suena) y se pone en su sitio, sin pagar la frase entera otra vez.
Uso:  [FIOS_VIDEO=fundadores] python3 voz.py [--gasto] [escena,escena]     (--gasto solo cuenta letras)
La llave la pone el entorno (secreto de red); aquí no se escribe ninguna."""
import base64, hashlib, json, os, subprocess, sys
import numpy as np
A = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(A, '..', os.environ.get('FIOS_VIDEO', 'actualizacion')); TV = os.path.join(A, '..', 'tutorial', 'voz'); OUT = os.path.join(H, 'voz'); PT = os.path.join(OUT, 'partes')
G = json.load(open(os.path.join(H, 'guion.json'), encoding='utf-8')); V = G['voz']; SR = 44100
KS = ('characters', 'character_start_times_seconds', 'character_end_times_seconds')
limpio = lambda t: t.replace('*', '')

def dec(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).astype(np.float64)

def archivo(t, ctx=None): return os.path.join(PT, hashlib.sha1((t + json.dumps(V, sort_keys=True) + (json.dumps(ctx) if ctx else '')).encode()).hexdigest()[:12])

def nueva(t, ctx=None):  # ctx = (texto de antes, texto de después): da la entonación y no se paga
    f = archivo(t, ctx)
    if not os.path.exists(f + '.json'):
        body = {'text': t, 'model_id': V['model_id'], 'language_code': 'es', 'voice_settings': V['voice_settings'], 'seed': 7}
        if ctx: body.update(previous_text=ctx[0], next_text=ctx[1])
        hd = f + '.hdr'
        r = subprocess.run(['curl', '-s', '-D', hd, '-X', 'POST', f"https://api.elevenlabs.io/v1/text-to-speech/{V['voice_id']}/with-timestamps?output_format=mp3_44100_128",
                            '-H', 'Content-Type: application/json', '--data-binary', '@-', '-w', '\n%{http_code}'], input=json.dumps(body).encode(), capture_output=True)
        raw, code = r.stdout.rsplit(b'\n', 1)
        cost = [l.strip() for l in open(hd, errors='replace') if l.lower().startswith('character-cost')]; os.remove(hd)
        if code.strip() != b'200': raise SystemExit(f'ElevenLabs {code.decode()}: {raw[:300].decode(errors="replace")}')
        d = json.loads(raw); open(f + '.mp3', 'wb').write(base64.b64decode(d['audio_base64']))
        json.dump({'texto': t, 'alignment': d.get('alignment') or d['normalized_alignment']}, open(f + '.json', 'w'), ensure_ascii=False)
        print('  nueva', len(t), 'letras', cost)
    return dec(f + '.mp3'), json.load(open(f + '.json'))['alignment']

def recorte(p):
    d = json.load(open(os.path.join(TV, p['de'] + '.json'))); a = d['alignment']; t = limpio(p['t']); i = ''.join(a['characters']).index(t); j = i + len(t)
    S, E = a[KS[1]], a[KS[2]]; x = dec(os.path.join(TV, p['de'] + '.mp3'))
    t0 = max(0, S[i] - .05 - p.get('antes', 0), (E[i - 2] + .02) if i > 1 else 0); t1 = min(len(x) / SR, E[j - 1] + .12, S[j + 1] - .04 if j + 1 < len(S) else 1e9)
    y = x[int(t0 * SR):int(t1 * SR)].copy(); n = int(.012 * SR); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
    return y, {KS[0]: a['characters'][i:j], KS[1]: [max(0, s - t0) for s in S[i:j]], KS[2]: [e - t0 for e in E[i:j]]}

def arreglo(p):  # cambia la última palabra de una frase por otra toma: se une en su primera letra y el final cae en la pausa
    t, pal, di = limpio(p['t']), p['cambia'], p['di']; i = t.index(pal); j = i + len(pal); q = len(di) - len(pal)
    x, a = nueva(t); y, b = nueva(di, (t[:t.rindex(' ', 0, i - 1)], t[j:])); S, E = a[KS[1]], a[KS[2]]
    pot = lambda z, s0, s1: np.sqrt((z[int(s0 * SR):int(s1 * SR)] ** 2).mean()); y = y * pot(x, S[i], E[i + 1]) / pot(y, b[KS[1]][q], b[KS[2]][q + 1])
    n = int(.012 * SR); A = int((S[i] - .005) * SR); B = int((b[KS[1]][q] - .005) * SR); f = np.linspace(0, 1, n)
    y = y[B:].copy(); m = int(.06 * SR); y[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2; y[:n] = x[A:A + n] * (1 - f) + y[:n] * f
    k = next(c for c in range(j, len(t)) if t[c].isalnum()); C = int((S[k] - .03) * SR); sil = np.zeros(int(p.get('pausa', .26) * SR)); z = x[C:].copy(); z[:n] *= f
    r = np.concatenate([x[:A], y, sil, z]); d0 = (A - B) / SR; fin = (A + len(y)) / SR; d1 = fin + (len(sil) - C) / SR  # tiempos: palabra nueva, punto y resto
    s0 = S[:i] + [v + d0 for v in b[KS[1]][q:]] + [fin] * (k - j) + [v + d1 for v in S[k:]]; s1 = E[:i] + [min(v + d0, fin) for v in b[KS[2]][q:]] + [fin] * (k - j) + [v + d1 for v in E[k:]]
    return r, {KS[0]: a[KS[0]], KS[1]: s0, KS[2]: s1}

def nivel(x):  # volumen medio de las partes con voz: iguala lo nuevo y lo recortado
    n = int(.03 * SR); r = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)); return np.sqrt((r[r > r.max() * .1] ** 2).mean())

def main():
    arg = [a for a in sys.argv[1:] if not a.startswith('--')]; solo = arg[0].split(',') if arg else None; os.makedirs(PT, exist_ok=True)
    if '--gasto' in sys.argv:
        L = [limpio(p if isinstance(p, str) else p['t']) for s in G['escenas'] for p in s['partes'] if isinstance(p, str) or 'cambia' in p]; f = [t for t in L if not os.path.exists(archivo(t) + '.json')]
        print('letras nuevas', sum(map(len, L)), '· faltan', sum(map(len, f)), '· gasto aprox.', sum(-(-len(t) // 2) for t in f)); return
    for s in G['escenas']:
        if solo and s['id'] not in solo: continue
        buf, al, T = [], {k: [] for k in KS}, 0
        for k, p in enumerate(s['partes']):
            x, a = nueva(limpio(p)) if isinstance(p, str) else arreglo(p) if 'cambia' in p else recorte(p); x = x * (.09 / nivel(x))
            if k:
                g = .32 - (0 if isinstance(p, str) else p.get('antes', 0));  # 'antes' recorta la frase un poco antes sin mover los tiempos
                buf.append(np.zeros(int(g * SR))); al[KS[0]].append(' '); al[KS[1]].append(T); al[KS[2]].append(T + g); T += g
            buf.append(x); al[KS[0]] += a[KS[0]]; al[KS[1]] += [T + v for v in a[KS[1]]]; al[KS[2]] += [T + v for v in a[KS[2]]]; T += len(x) / SR
        y = np.concatenate(buf); y = np.clip(y, -.98, .98)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-i', '-', '-b:a', '160k', os.path.join(OUT, s['id'] + '.mp3')], input=y.astype(np.float32).tobytes(), check=True)
        json.dump({'texto': ''.join(al[KS[0]]), 'alignment': al}, open(os.path.join(OUT, s['id'] + '.json'), 'w'), ensure_ascii=False)
        print('voz', s['id'], round(T, 2), 's')
main()
