"""Dibuja todos los gestos de los caballeros y de Ocaso en entrega/caras: python caras.py quien..."""
import sys, os
import bpy, estilo as X, guardianes as G
G.GESTOS.update(calma=dict(boca='seria', cerrado=1), sonrisa=dict(boca='risa'))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'entrega', 'caras'); os.makedirs(OUT, exist_ok=True); _r = X.rostro_a; K = {}
X.rostro_a = lambda k, e, p: (K.setdefault('k', k), _r(k, e, p))[1]
for q in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); K.clear(); import tempfile; X.crea_e(q, tempfile.mkdtemp()); [_r(K['k'], e, f'{OUT}/{q}_{e}.png') for e in G.GESTOS]; print(q, list(G.GESTOS), flush=True)
