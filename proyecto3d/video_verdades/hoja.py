"""Hoja de contactos: python hoja.py carpeta_sets salida.jpg modulo[,modulo] desde hasta (o lista 3,7,9 y un 0) [fracciones]"""
import sys, importlib, traceback
from direccion import *
import direccion as DD
sets, sal, mods = sys.argv[1:4]; L = [int(x) for x in sys.argv[4].split(",")] if "," in sys.argv[4] else list(range(*map(int, sys.argv[4:6]))); fr = [float(x) for x in sys.argv[6].split(",")] if len(sys.argv) > 6 else [.35, .92]
for m in mods.split(","): importlib.import_module(m)
TOMAS.sort(key=lambda x: x[0]); m = Motor(sets, 960, 540, 0); abre_elenco(sets+"/luo.npz"); abre_letras(sets+"/letras.npz"); im = []; w, h = 640, 360
for k in [x for x in L if x < len(TOMAS)]:
    ini, id, f, tr = TOMAS[k]
    fin = TOMAS[k+1][0] if k+1 < len(TOMAS) else TOTAL
    for q in fr:
        try: x = Image.frombytes("RGB", (960, 540), m.cuadro(dibuja(m, int(round((ini+(fin-ini)*q)*FPS))))).resize((w, h), Image.LANCZOS)
        except Exception as ex: x = Image.new("RGB", (w, h), (90, 0, 0)); tb = traceback.extract_tb(ex.__traceback__); print("ERROR", k, id, q, repr(ex)[:200], [(t.filename.split("/")[-1], t.lineno) for t in tb[-3:]])
        ImageDraw.Draw(x).text((6, h-16), f"{k} {id} {ini+(fin-ini)*q:.1f}s", fill=(255, 255, 0)); im.append(x)
c = 4; S = Image.new("RGB", (c*w, -(-len(im)//c)*h)); [S.paste(x, (i % c*w, i//c*h)) for i, x in enumerate(im)]; S.save(sal, quality=86); print(len(im), "cuadros")
