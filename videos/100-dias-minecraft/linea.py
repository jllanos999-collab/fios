"""Linea de tiempo del cuerpo: cuando empieza cada frase y cada plano (segundos del video entero)."""
import os, json
AQUI = os.path.dirname(os.path.abspath(__file__)); FPS = 30
INI = dict(a1=10.35, a2=16.55, a3=19.95, a4=25.35, b1=28.65, b2=34.50, b3=37.50, b4=39.75, c1=43.20, c2=48.75, c3=51.30, c4=52.85, d1=55.05, d2=63.15, d3=68.95, d4=72.05,
           e1=75.50, e2=81.75, e3=85.80, e4=89.75, e5=92.45, f1=94.95, f2=100.20, g1=102.10, g2=104.30, g3=108.85, g4=111.80, g5=113.80, g6=119.25, g7=122.05, g8=127.40)
PAL = {k: json.load(open(f'{AQUI}/entrega/voz/{k}.json')) for k in INI}
_c = [('a_llegan', 10.10), ('a_tala', 12.55), ('a_pega', 16.45), ('a_duele', 19.85), ('a_ramas', 25.25), ('b_entran', 28.55), ('b_pica', 31.00), ('b_cubo', 34.40), ('b_rompe', 37.40), ('b_lava', 39.65),
      ('c_mansion', 43.10), ('c_choza', 48.65), ('c_horno', 51.20), ('c_techo', 52.75), ('d_bolsa', 54.95), ('d_64', 59.60), ('d_torres', 63.05), ('d_capa', 68.85), ('d_bloque', 71.95),
      ('e_obsi', 75.40), ('e_martillo', 81.65), ('e_vidrio', 85.70), ('e_lava', 89.65), ('e_fuego', 92.35), ('f_fin', 94.85), ('f_regla', 96.95), ('f_miro', 100.10), ('f_ojos', 100.85),
      ('g_llega', 102.00), ('g_brinca', 104.20), ('g_cristal', 105.40), ('g_pega', 106.60), ('g_saca', 108.75), ('g_rinde', 111.70), ('g_dato', 113.70), ('g_bum', 117.75), ('g_dormido', 119.15), ('g_casa', 121.95), ('g_choza', 127.00)]
FIN = 130.40; NEGRO = 101.60                                                            # fin del video; corte a negro tras los ojos
PLANOS = {n: (a, _c[i + 1][1] if i + 1 < len(_c) else FIN) for i, (n, a) in enumerate(_c)}
def cu(k, w, n=0):
    """Segundo en que suena la palabra w de la frase k."""
    return [x['start'] for x in PAL[k] if x['text'].lower().strip('.,:!¡') == w][n] + INI[k]
def dur(n): return round((PLANOS[n][1] - PLANOS[n][0]) * FPS)
def en(k, w, n, i=0):
    """La misma palabra, en segundos del plano n."""
    return cu(k, w, i) - PLANOS[n][0]


_o = list(INI)
for _a, _b in zip(_o, _o[1:]): assert INI[_a] + PAL[_a][-1]['end'] <= INI[_b] + .001, ('frases encimadas', _a, _b)
