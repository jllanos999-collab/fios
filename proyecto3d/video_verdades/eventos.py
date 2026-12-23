"""Recorre las tomas y anota cuándo aparece cada texto, tarjeta o dato, para que el sonido caiga justo ahí."""
import json, sys
from direccion import *
import direccion, tomas_1, tomas_2, tomas_3
S = sys.argv[1]; abre_elenco(S+"/luo.npz"); abre_letras(S+"/letras.npz"); TOMAS.sort(key=lambda x: x[0]); EV = {}; act = [0, 0]
def nota(tipo, s, i=0):
    T = act[0]+s
    if act[0]+.15 < T < act[1]-.05: EV[(tipo, round(T, 2))] = i
o_t, o_r, o_d = direccion.tarjetas, direccion.rotulo, direccion.dato
def tarjetas_(e, t, items, *a, **k): [nota("tarjeta", s, i) for i, (s, _) in enumerate(items)]; return o_t(e, t, items, *a, **k)
def rotulo_(e, t, tx, ini, *a, **k): nota("rotulo", ini); return o_r(e, t, tx, ini, *a, **k)
def dato_(e, t, ini, val, *a, **k): nota("dato", ini, int(k.get("col") in ("#FF5A52", "#FF6A62", "#FF7A70"))); return o_d(e, t, ini, val, *a, **k)
for m in (direccion, tomas_1, tomas_2, tomas_3): m.tarjetas, m.rotulo, m.dato = tarjetas_, rotulo_, dato_
sets = []
for k, (ini, id, f, tr) in enumerate(TOMAS):
    act[:] = [ini, TOMAS[k+1][0] if k+1 < len(TOMAS) else TOTAL]
    for q in (.02, .3, .6, .95): e = dibuja(None, int((act[0]+(act[1]-act[0])*q)*FPS)+1)
    sets.append([round(ini, 3), round(act[1], 3), id, tr, e.lugar])
json.dump(dict(tomas=sets, ev=sorted([t, T, i] for (t, T), i in EV.items())), open(sys.argv[2], "w")); print(len(sets), "tomas", len(EV), "eventos")
