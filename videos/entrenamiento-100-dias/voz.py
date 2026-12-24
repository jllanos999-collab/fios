"""Graba la narracion linea por linea con tiempos por palabra: python voz.py CARPETA  (ElevenLabs, voz Brian)"""
import sys, os, json, base64, urllib.request
VOZ = 'nPczCjzI2devNBz1zQrb'
# id: (texto que se lee, texto en pantalla si cambia)
LINEAS = {
    'a1': 'Semana uno: respirar. Jonathan saca energía del aire.', 'a2': 'Él respira rápido y fuerte... y se apaga.', 'a3': 'Sin ce o dos, al cerebro le llega menos sangre.', 'a4': 'Versión humana: treinta respiraciones al día, contra resistencia.',
    'b1': 'Semana dos: el fondo del lago, con pesas amarradas.', 'b2': 'Tú te desmayas sin aviso. Y con pesas, no flotas.', 'b3': 'Versión humana: pesas en tierra, y piscina con alguien mirando.',
    'c1': 'Semana cuatro: boxeo. Jonathan pelea contra su maestro todos los días.', 'c2': 'Si te matas de golpe, el músculo se rompe, pasa a la sangre, y daña los riñones.', 'c3': 'Versión humana: vendas, guantes, saco... y días de descanso.',
    'd1': 'Semana seis: equilibrio. Postura, meditación, y movimientos lentos en el río.', 'd2': 'Con la Onda, Jonathan camina sobre el agua.', 'd3': 'Tú das un paso... y te hundes. Quince centímetros de corriente rápida bastan para tumbarte.', 'd4': 'Versión humana: en la orilla. Lento, en un pie, respirando.',
    'e1': 'Semana ocho: Jonathan pasa su energía por el vino, y por su espada, Luck and Pluck. Se defiende con ella, y hasta expulsa toxinas.', 'e2': 'Él aprieta la copa y puja. Solo suda vino.', 'e3': 'Tus toxinas las sacan el hígado y los riñones.', 'e4': 'Lo que sí puedes canalizar es fuerza: del pie, a la cadera, a la mano.',
    'f1': 'Semana diez: cargar una roca gigante.', 'f2': 'La espalda dice que no.', 'f3': 'Versión humana: peso muerto, sumando poquito cada semana.',
    'g1': 'Día cien. La roca.', 'g2': 'Un puño no parte una roca.', 'g3': 'Parte el brazo.', 'g4': 'Doce semanas después, con permiso del médico...', 'g5': 'trajo un martillo.', 'g6': 'Más fuerte, con más aire, y vivo.', 'g7': 'Mañana empieza el día ciento uno.'}


def pide(ruta, cuerpo):
    r = urllib.request.Request('https://api.elevenlabs.io/v1/' + ruta, json.dumps(cuerpo).encode(), {'Content-Type': 'application/json'}); return urllib.request.urlopen(r, timeout=90).read()


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); K = list(LINEAS)
    for i, k in enumerate(K):
        if os.path.exists(f'{out}/{k}.json'): continue
        d = json.loads(pide(f'text-to-speech/{VOZ}/with-timestamps?output_format=mp3_44100_128', dict(text=LINEAS[k], model_id='eleven_multilingual_v2', language_code='es', previous_text=' '.join(LINEAS[q] for q in K[max(0, i - 2):i]), next_text=LINEAS[K[i + 1]] if i + 1 < len(K) else '', voice_settings=dict(stability=.45, similarity_boost=.8, style=.25, speed=1.05))))
        open(f'{out}/{k}.mp3', 'wb').write(base64.b64decode(d['audio_base64'])); a = d['alignment']; pal, w = [], None
        for c, s, e in zip(a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']):
            if c.isspace(): w = None; continue
            if w is None: w = dict(text='', start=s, end=e); pal.append(w)
            w['text'] += c; w['end'] = e
        json.dump(pal, open(f'{out}/{k}.json', 'w'), ensure_ascii=False); print(k, round(pal[-1]['end'], 2), flush=True)
