"""Ejecuta todas las tomas sin dibujar: detecta palabras mal referenciadas y tomas demasiado cortas o largas."""
import sys, traceback
from direccion import *
import tomas_1, tomas_2, tomas_3
S = sys.argv[1]; abre_elenco(S+"/luo.npz"); abre_letras(S+"/letras.npz"); TOMAS.sort(key=lambda x: x[0]); mal = 0
for k, (ini, id, f, tr) in enumerate(TOMAS):
    fin = TOMAS[k+1][0] if k+1 < len(TOMAS) else TOTAL
    if not 1.2 < fin-ini < 16: print("DURACIÓN", k, id, round(fin-ini, 1))
    for q in (.01, .3, .6, .99):
        try:
            e = dibuja(None, int((ini+(fin-ini)*q)*FPS)+1)
            for x in e.dib:
                if x["k"][0] in ("t3", "pz"): x["f"]()
        except Exception as ex: mal += 1; tb = traceback.extract_tb(ex.__traceback__); print("ERROR", k, id, q, repr(ex)[:120], [(t.filename.split("/")[-1], t.lineno) for t in tb[-3:]]); break
print(len(TOMAS), "tomas,", mal, "con error; duración media", round(TOTAL/len(TOMAS), 1))
