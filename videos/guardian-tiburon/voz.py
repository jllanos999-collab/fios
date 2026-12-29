"""Voz del narrador (Brian) con tiempos por palabra: python voz.py CARPETA [linea...]. Con --cuenta solo suma caracteres."""
import sys, os, importlib.util
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('voz_mc', os.path.join(AQUI, '..', '100-dias-minecraft', 'voz.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.LINEAS = LINEAS = {
    'h1': 'Este tipo está frente al ser que apaga las estrellas. Sin armadura. Y en chanclas.',
    'h2': 'Solo tiene que aguantar hasta que lleguen los otros Guardianes.',
    'h3': 'Pero hace tres años, lo más pesado que levantaba era el control de la tele.'}
V.SFX = SFX = dict(
    epica=('Original epic cinematic boss battle music, deep choir pads, huge taiko drums, low brass, ticking tension, 120 bpm, seamless loop, instrumental, no vocals', 11, .4),
    sala=('Goofy lazy living room comedy music, pizzicato strings, ukulele and tuba, slow, instrumental', 5, .4),
    coloso=('Giant stone colossus slowly moving, deep grinding rock rumble', 3, .5),
    golpe=('Massive stone fist impact shockwave, explosion of dust and debris', 2, .5),
    ocaso=('Dark cosmic ambient drone with deep choir pad and slow taiko pulse, ominous and majestic, building tension, instrumental, no vocals', 10, .5),
    sofa=('Lazy goofy tuba and pizzicato comedy music, slow, funny, seamless loop, instrumental, no vocals', 6, .5),
    apaga=('A star being snuffed out: bright shimmering bell tone sucked away into a deep low thud and silence', 2, .5),
    chancla=('Rubber flip-flop strap snapping, single comedic elastic pop then a small slap on sand', 1, .5),
    piedra=('Colossal stone giant slowly moving its arm, deep grinding rumble', 3, .5),
    esfuerzo=('Young man straining comically while lifting something, trembling groan, ends in a defeated exhale', 2.2, .5),
    papas=('Small plastic object dropping into a bowl of potato chips, single crunchy clatter', 1, .5))
if __name__ == '__main__':
    out = sys.argv[1]; q = [x for x in sys.argv[2:] if x[0] != '-']; os.makedirs(out, exist_ok=True); s = '--sfx' in sys.argv
    if '--cuenta' in sys.argv: print('caracteres', sum(len(LINEAS[k]) for k in q or LINEAS)); sys.exit()
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda k: (V.sfx if s else V.linea)(out, k), q or (SFX if s else LINEAS)))
