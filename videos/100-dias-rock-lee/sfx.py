"""Musica y efectos: python sfx.py CARPETA [nombre...]"""
import sys, os
from concurrent.futures import ThreadPoolExecutor
from voz import V
V.SFX = SFX = dict(
    entrena=('Energetic Japanese ninja training montage music, shamisen riff, taiko drums, shakuhachi flute accents, driving electric bass, 140 bpm, heroic and playful, seamless loop, instrumental, no vocals', 15, .4),
    grillos=('Quiet night garden, gentle crickets chirping, soft breeze, no music', 5, .5),
    jadeo=('Young man panting hard with exhaustion while doing push-ups, close, rhythmic breaths', 3, .5),
    ventana=('Glass window smashing outward, shards falling on grass, single impact', 1.6, .5),
    cuerpo=('Body dropping heavily face down onto grass, single dull thud', 1, .5),
    quejido=('Comedic man straining groan that ends in a defeated wheeze', 1.6, .5))
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda k: V.sfx(out, k), sys.argv[2:] or SFX))
