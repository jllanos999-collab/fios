"""Voz del narrador (Brian) con tiempos por palabra: python voz.py CARPETA [linea...]. Con --cuenta solo suma caracteres."""
import sys, os, importlib.util
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('voz_mc', os.path.join(AQUI, '..', '100-dias-minecraft', 'voz.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.LINEAS = LINEAS = {
    'h1': 'Este tipo está frente al ser que apaga las estrellas. Sin armadura. Y en chanclas.',
    'h2': 'Solo tiene que aguantar hasta que lleguen los otros caballeros.',
    'h3': 'Pero hace tres años, lo más pesado que levantaba era el control de la tele.',
    's1': 'Esa noche, una estrella se cayó del cielo. Directo a sus papas.',
    's2': 'No era un deseo. Era un trabajo. Cada estrella tiene a alguien que la cuida. Y si se apaga, se apaga para siempre.',
    's3': 'Él la quiso devolver. Ella se le metió en el pecho.',
    'o1': 'Así llegó a la Orden de la Última Luz. Cinco caballeros. Cinco estrellas.',
    'o2': 'Y él.',
    'o3': 'Aquí la armadura no se compra. Te crece de la estrella, cada vez que no te rindes.',
    'i1': 'Primera prueba: tres mil escalones. Itzel, del Colibrí, los sube antes de que acabe esta frase.',
    'i2': 'El corazón de un colibrí llega a latir mil doscientas veces por minuto. El de él, a ciento ochenta, ya estaba escribiendo su testamento.',
    'i3': 'No corras, le dijo ella. Un paso, una respiración.',
    'i4': 'El primer mes, cien escalones. El sexto, los tres mil. Sin tirar una sola papa.',
    'i5': 'Y en el pecho, algo se encendió.',
    't1': 'Segunda: Tadeo, de la Tortuga. La regla es fácil. Quédate ahí.',
    't2': 'Cada metro cúbico de agua pesa una tonelada. Él entró con champú.',
    't3': 'Las primeras semanas casi no te crece el músculo. Es tu cerebro, aprendiendo a usar el que ya tenías.',
    't4': 'Tres segundos. Veinte. Un minuto. Hasta que la cascada se aburrió de él.',
    'n1': 'Tercera: Nara, del Búho. Un muro de hielo del tamaño de un edificio.',
    'n2': 'Él le pegó quinientas veces. El muro ni se enteró.',
    'n3': 'Nara solo miró. Una hora. Y luego tocó un punto.',
    'n4': 'Una grieta junta toda la fuerza en la punta. No es pegar más duro. Es saber dónde.',
    'c1': 'Cuarta: Ciro, del Escorpión. Cruzar un río de lava, piedra por piedra.',
    'c2': 'La lava pasa de los mil grados. Una chancla se ablanda antes de los cien.',
    'c3': '¡Regrésate!, le gritaron. No puedo, dijo. Se me pegó la chancla.',
    'c4': 'Y como no podía regresar... cruzó.',
    'a1': 'Dos años y medio. Cuatro luces. Y por fin, la estrella le prestó su forma.',
    'a2': 'Un tiburón. Obvio.',
    'b1': 'Faltaba el examen: Bruno, la Muralla. No hay que tumbarlo. Hay que seguir de pie cuando él se canse.',
    'b2': 'A máxima potencia, tus músculos se gastan casi toda su energía rápida en menos de medio minuto.',
    'b3': 'Así que respiró como Itzel. Aguantó como Tadeo. Miró como Nara. Y no se regresó, como Ciro.',
    'b4': 'A los cuarenta segundos, Bruno se sentó.',
    'k1': 'Pero la luz de una estrella tarda años en llegar. Por eso nadie notó que Ocaso llevaba siglos apagándolas.',
    'k2': 'Los cinco salieron a defender el cielo. A él le dejaron la última. La más chiquita. La suya.',
    'k3': 'Y Ocaso fue por esa.',
    'k4': 'Le bastó un dedo.',
    'k5': 'Sin armadura. Y en chanclas. ¿Te suena?',
    'f1': 'Así que hizo lo único que sabía. No ganar. Quedarse.',
    'f2': 'Respiró. Aguantó. Miró. Y no se regresó.',
    'f3': 'Un minuto. Tres. Siete. Hasta que ya no pudo ni levantar los brazos.',
    'f4': 'Entonces sacó lo más pesado que había levantado en su vida.',
    'f5': 'Ocaso llevaba mil años apagando luces. Nunca había visto a nadie con el botón de encender.',
    'f6': 'Clic.',
    'e1': 'Y la última estrella llamó a las demás.',
    'e2': 'No lo vencieron. A la noche nadie la vence. Solo la hicieron esperar.',
    'e3': 'Así que si una noche ves una estrella que no se apaga... hay un tipo en chanclas cuidándola.'}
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
