"""Genera la voz de Fia (ElevenLabs, voz Jessica) para cada escena del guion, con tiempos por letra.

La llave de ElevenLabs la pone el entorno (secreto de red); aquí no se escribe ninguna llave.
Si una escena ya tiene su audio con el mismo texto, no se vuelve a pedir (no gasta caracteres).

Uso:  python3 voz.py            # todas las escenas que falten
      python3 voz.py 00-hola     # solo esas (separadas por coma); --forzar las rehace
"""
import json, os, sys, base64, hashlib, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'voz')
G = json.load(open(os.path.join(HERE, 'guion.json'), encoding='utf-8'))
V = G['voz']

def limpio(t):
    return t.replace('*', '')

def pedir(texto):
    body = {'text': texto, 'model_id': V['model_id'], 'language_code': 'es',
            'voice_settings': V['voice_settings'], 'seed': 7}
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{V['voice_id']}/with-timestamps?output_format=mp3_44100_128"
    r = subprocess.run(['curl', '-s', '-X', 'POST', url, '-H', 'Content-Type: application/json',
                        '--data-binary', '@-', '-w', '\n%{http_code}'], input=json.dumps(body).encode(), capture_output=True)
    raw, code = r.stdout.rsplit(b'\n', 1)
    if code.strip() != b'200':
        raise SystemExit(f'ElevenLabs respondió {code.decode()}: {raw[:300].decode(errors="replace")}')
    return json.loads(raw)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    solo = set(args[0].split(',')) if args else None
    forzar = '--forzar' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    for s in G['escenas']:
        if solo and s['id'] not in solo: continue
        texto = limpio(s['texto']); h = hashlib.sha1((texto + json.dumps(V, sort_keys=True)).encode()).hexdigest()[:12]
        jf = os.path.join(OUT, s['id'] + '.json')
        if not forzar and os.path.exists(jf) and json.load(open(jf)).get('hash') == h:
            print('ya está', s['id']); continue
        d = pedir(texto)
        open(os.path.join(OUT, s['id'] + '.mp3'), 'wb').write(base64.b64decode(d['audio_base64']))
        al = d.get('alignment') or d.get('normalized_alignment')
        json.dump({'hash': h, 'texto': texto, 'alignment': al}, open(jf, 'w'), ensure_ascii=False)
        print('voz', s['id'], len(texto), 'letras', round(al['character_end_times_seconds'][-1], 2), 's')

if __name__ == '__main__':
    main()
