"""Graba la narracion con tiempos por palabra: python voz.py CARPETA [linea...]  (ElevenLabs, voz Brian). Con --sfx graba efectos y musica."""
import sys, os, json, base64, urllib.request
from concurrent.futures import ThreadPoolExecutor
VOZ = 'nPczCjzI2devNBz1zQrb'
LINEAS = {
    'h1': 'Steve carga seis torres Eiffel en la bolsa.', 'h2': 'Este tipo no puede ni con un bloque.', 'h3': 'Y en cien días... tiene que matar a una dragona.',
    'a1': 'Semana uno: madera. Steve tira un árbol a puñetazos. Tres segundos por bloque.', 'a2': 'El humano también pega.', 'a3': 'El árbol, bien. La mano, hasta seis semanas inmovilizada.', 'a4': 'Al final junta ramitas. Del piso.',
    'b1': 'Semana tres: la mina. Steve saca un metro cúbico de piedra en menos de un segundo.', 'b2': 'Ese cubo pesa más de dos toneladas y media.', 'b3': 'Al humano se le rompe el pico.', 'b4': 'Encuentra un carbón... y lava.',
    'c1': 'Semana cinco: la casa. Steve hace una mansión antes de que anochezca.', 'c2': 'El humano hace... esto.', 'c3': 'Tiene cocina.', 'c4': 'Tenía techo.',
    'd1': 'Semana siete: mudanza. Steve tiene treinta y seis espacios, y en cada uno caben sesenta y cuatro bloques de oro.', 'd2': 'Son cuarenta y cuatro mil toneladas. Seis torres Eiffel. Y salta.', 'd3': 'Superman pidió permiso para retirarse.', 'd4': 'Un solo bloque pesa diecinueve toneladas.',
    'e1': 'Semana nueve: otra dimensión. Steve tarda nueve segundos en sacar cada bloque de obsidiana.', 'e2': 'El humano le da un martillazo... ¡y la rompe a la primera!', 'e3': 'Porque es vidrio de volcán. Y la hizo pedacitos.', 'e4': 'Adentro, Steve pasea entre lava.', 'e5': 'El humano dura once segundos.',
    'f1': 'Semana doce: el Fin. Regla uno: no mires a los altos a los ojos.', 'f2': 'Los miró.',
    'g1': 'Día cien. La dragona.', 'g2': 'Steve brinca, rompe los cristales, y pega como en película.', 'g3': 'El humano hace lo que mejor le sale.', 'g4': 'Rendirse.', 'g5': 'Dato: en esta dimensión, las camas explotan.', 'g6': 'La mató... dormido.', 'g7': 'Cien días de Minecraft son treinta y tres horas. Él necesitó cien de verdad.', 'g8': 'Y la choza... ya no está.'}
SFX = dict(calma=('Playful calm sandbox building game background music, soft plucky marimba and warm electric piano, light shaker groove, 100 bpm, cheerful and curious, seamless loop, instrumental, no vocals', 20, .5),
           batalla=('Epic comedic boss battle music, fast 8-bit chiptune lead with orchestral drums and brass stabs, 150 bpm, seamless loop, instrumental, no vocals', 15, .5),
           explosion=('Huge deep cartoon explosion, massive low boom with debris falling, no music', 3, .5),
           mecha=('Fuse hissing rising in intensity right before an explosion, close, no explosion', 1.5, .5),
           portal=('Magic portal opening whoosh, deep swirling warbling ethereal drone', 3, .5),
           cerdo=('Single short cute cartoon pig oink', 1, .5),
           vidrio=('Thick volcanic glass block shattering into many pieces after a heavy sledgehammer hit', 1.5, .5),
           fuego=('Roaring flames burning close, crackling fire', 2.5, .5),
           ronquido=('Funny cartoon man snoring peacefully, one inhale snore and one whistling exhale', 2.8, .5),
           crujido=('Comedic wooden tool snapping and splintering, single crack', 1.2, .5),
           musica=('Energetic playful chiptune adventure loop with punchy orchestral drums, plucky square-wave melody, driving bass, heroic and funny, instrumental, 128 bpm, seamless loop', 15, .35), rugido=('Gigantic dragon roar, deep and terrifying, close up, long tail echo', 3, .5), caida=('Huge heavy iron structure slams onto metal platform, single massive clang impact, short', 1.2, .5),
           aleteo=('Giant dragon wings flapping, two heavy slow whooshes of air', 2, .5), resbala=('Cartoon rubber sandals squeaking and slipping on ground, fast scrabble, then slip', 1.5, .5), oro=('Person straining and grunting with effort pushing something very heavy, comedic', 1.8, .5))


def pide(ruta, cuerpo): return urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/' + ruta, json.dumps(cuerpo).encode(), {'Content-Type': 'application/json'}), timeout=90).read()


def linea(out, k):
    K = list(LINEAS); i = K.index(k)
    if os.path.exists(f'{out}/{k}.json'): return
    d = json.loads(pide(f'text-to-speech/{VOZ}/with-timestamps?output_format=mp3_44100_128', dict(text=LINEAS[k], model_id='eleven_multilingual_v2', language_code='es', previous_text=' '.join(LINEAS[q] for q in K[max(0, i - 2):i]), next_text=LINEAS[K[i + 1]] if i + 1 < len(K) else '', voice_settings=dict(stability=.42, similarity_boost=.8, style=.30, speed=1.06))))
    open(f'{out}/{k}.mp3', 'wb').write(base64.b64decode(d['audio_base64'])); a = d['alignment']; pal, w = [], None
    for c, s, e in zip(a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']):
        if c.isspace(): w = None; continue
        if w is None: w = dict(text='', start=s, end=e); pal.append(w)
        w['text'] += c; w['end'] = e
    json.dump(pal, open(f'{out}/{k}.json', 'w'), ensure_ascii=False); print(k, round(pal[-1]['end'], 2), flush=True)


def sfx(out, k):
    if os.path.exists(f'{out}/{k}.mp3'): return
    t, d, p = SFX[k]; open(f'{out}/{k}.mp3', 'wb').write(pide('sound-generation?output_format=mp3_44100_128', dict(text=t, duration_seconds=d, prompt_influence=p))); print(k, flush=True)


if __name__ == '__main__':
    out = sys.argv[1]; q = [x for x in sys.argv[2:] if x != '--sfx']; os.makedirs(out, exist_ok=True); f, L = (sfx, SFX) if '--sfx' in sys.argv else (linea, LINEAS)
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda k: f(out, k), q or L))
