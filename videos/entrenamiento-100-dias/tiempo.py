"""Linea de tiempo: cada plano empieza en una palabra de la narracion y dura hasta el siguiente. Segundos del cuerpo (el gancho va aparte)."""
import json, os
FPS, GANCHO = 15, 10.3333
AQUI = os.path.dirname(os.path.abspath(__file__)); VOZ = os.path.join(AQUI, 'entrega', 'voz')
LIN = 'a1 a2 a3 a4 b1 b2 b3 c1 c2 c3 d1 d2 d3 d4 e1 e2 e3 e4 f1 f2 f3 g1 g2 g3 g4 g5 g6 g7'.split()
PAUSA = dict(a4=.38, b3=.38, c3=.55, d2=.30, d3=.55, d4=.45, e2=.60, e4=.45, f2=.65, f3=.45, g1=.30, g2=1.75, g3=1.0, g4=.12, g5=1.15, g6=.45, g7=1.5)
PAL, INI, t = {}, {}, .12
for k in LIN: PAL[k] = json.load(open(f'{VOZ}/{k}.json')); INI[k] = t; t += PAL[k][-1]['end'] + PAUSA.get(k, .20)
FIN = round(t * FPS) / FPS


def cu(k, palabra=None, fin=False):
    """Segundo (del cuerpo) en que empieza o acaba una palabra de la linea k."""
    w = PAL[k][0] if palabra is None else next(w for w in PAL[k] if w['text'].lower().startswith(palabra.lower())); return INI[k] + (w['end'] if fin else w['start'])


def acaba(k): return INI[k] + PAL[k][-1]['end']


# (plano, inicio)
_L = [('inhala', 0), ('desmayo', cu('a2') - .08), ('cerebro', cu('a3') - .08), ('aparato', cu('a4') - .08), ('fondo', cu('b1') - .08), ('hundido', cu('b2') - .08), ('socorrista', cu('b3') - .08),
      ('ring', cu('c1') - .08), ('frenesi', cu('c2') - .08), ('rinon', cu('c2', 'el') - .05), ('saco', cu('c3') - .08), ('siesta', cu('c3', 'días') - .10), ('fluye', cu('d1') - .08), ('camina', cu('d2') - .08), ('chapuzon', cu('d3') - .08), ('grulla', cu('d4') - .08),
      ('vino', cu('e1') - .08), ('espada', cu('e1', 'espada') - .12), ('toxina', cu('e1', 'hasta') - .08), ('puja', cu('e2') - .08), ('organos', cu('e3') - .08), ('escoba', cu('e4') - .08),
      ('alza', cu('f1') - .08), ('espalda', cu('f2') - .08), ('muerto', cu('f3') - .08), ('cien', cu('g1') - .08), ('puno', cu('g2') - .08), ('yeso', cu('g3') - .10), ('calendario', cu('g4') - .08), ('martillo', cu('g5') - .08), ('partida', acaba('g5') + .22), ('manana', cu('g7') - .10)]
PLANOS = {n: (round(a * FPS) / FPS, round((_L[i + 1][1] if i + 1 < len(_L) else FIN) * FPS) / FPS) for i, (n, a) in enumerate(_L)}
DIBUJO2D = ('cerebro', 'rinon', 'organos', 'calendario')
if __name__ == '__main__':
    for n, (a, b) in PLANOS.items(): print(f'{n:11s} {a:6.2f} {b - a:5.2f} s {round((b - a) * FPS):4d}')
    print('cuerpo', FIN, 'total', FIN + GANCHO, 'dibujos 3D', sum(round((b - a) * FPS) for n, (a, b) in PLANOS.items() if n not in DIBUJO2D))
