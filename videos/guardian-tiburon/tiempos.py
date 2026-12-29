"""Linea de tiempo del cuerpo (despues del gancho): python tiempos.py la imprime."""
import os, json
AQUI = os.path.dirname(os.path.abspath(__file__)); FPS, GF = 15, 14.2; D = json.load
LIN = 's1 s2 s3 o1 o2 o3 i1 i2 i3 i4 i5 t1 t2 t3 t4 n1 n2 n3 n4 c1 c2 c3 c4 a1 a2 b1 b2 b3 b4 k1 k2 k3 k4 k5 f1 f2 f3 f4 f5 f6 e1 e2 e3'.split()
PAUSA = dict(s1=.55, s2=.35, s3=.85, o1=.30, o2=.65, o3=.55, i1=.45, i2=.30, i3=.35, i4=.45, i5=1.0, t1=.30, t2=1.0, t3=.40, t4=.85, n1=.25, n2=.45, n3=.55, n4=1.1, c1=.25, c2=.75, c3=.40, c4=1.3, a1=1.35, a2=.75, b1=.35, b2=.25, b3=.45, b4=1.4,
             k1=.55, k2=.55, k3=.90, k4=1.35, k5=.55, f1=.45, f2=.45, f3=.65, f4=1.5, f5=.75, f6=.75, e1=1.5, e2=1.1, e3=1.6)
PAL, INI, t = {}, {}, GF + .12
for k in LIN: PAL[k] = D(open(f'{AQUI}/entrega/voz/{k}.json')); INI[k] = t; t += PAL[k][-1]['end'] + PAUSA[k]
FIN = round(t * FPS) / FPS


def cu(k, palabra=None, fin=False, n=0): w = PAL[k][0] if palabra is None else [w for w in PAL[k] if w['text'].lower().strip('¿¡').startswith(palabra)][n]; return INI[k] + (w['end'] if fin else w['start'])
def acaba(k): return INI[k] + PAL[k][-1]['end']


_a = lambda k, p=None, d=.06, **q: cu(k, p, **q) - d
_L = [('s_cae', GF), ('s_ver', _a('s2')), ('s_cielo', _a('s2', 'cada')), ('s_pecho', _a('s3')), ('o_fila', _a('o1')), ('o_el', _a('o2')), ('o_arm', _a('o3')),
      ('i_sube', _a('i1')), ('i_colib', _a('i2')), ('i_muere', _a('i2', 'el', n=1)), ('i_ritmo', _a('i3')), ('i_mes', _a('i4')), ('i_seis', _a('i4', 'el', n=1)), ('i_luz', _a('i5')), ('t_tadeo', _a('t1')), ('t_champu', _a('t2')), ('t_cerebro', _a('t3')), ('t_aguanta', _a('t4')),
      ('n_muro', _a('n1')), ('n_pega', _a('n2')), ('n_mira', _a('n3')), ('n_rompe', _a('n4')), ('c_ciro', _a('c1')), ('c_chancla', _a('c2', 'una')), ('c_pega', _a('c3')), ('c_cruza', _a('c4')), ('a_luces', _a('a1')), ('a_tib', _a('a2')),
      ('b_bruno', _a('b1')), ('b_pega', _a('b2')), ('b_cuatro', _a('b3')), ('b_sienta', _a('b4')), ('k_cielo', _a('k1')), ('k_cinco', _a('k2')), ('k_sola', _a('k2', 'a', n=1)), ('k_llega', _a('k3')), ('k_dedo', _a('k4')), ('k_chan', _a('k5')),
      ('f_queda', _a('f1')), ('f_cuatro', _a('f2')), ('f_siete', _a('f3')), ('f_control', _a('f4')), ('f_ocaso', _a('f5')), ('f_clic', _a('f6')), ('e_llama', _a('e1')), ('e_cinco', _a('e1', 'llamó')), ('e_espera', _a('e2')), ('e_fin', _a('e3'))]
PLANOS = {n: (round(a * FPS) / FPS, round((_L[i + 1][1] if i + 1 < len(_L) else FIN) * FPS) / FPS) for i, (n, a) in enumerate(_L)}
if __name__ == '__main__':
    for n, (a, b) in PLANOS.items(): print(f'{n:10s} {a:7.2f} {b - a:5.2f} s {round((b - a) * FPS):4d}')
    for k in LIN: print(k, ' '.join(f"{w['text']}:{INI[k] + w['start']:.2f}" for w in PAL[k]))
    print('fin', FIN, 'dibujos', sum(round((b - a) * FPS) for a, b in PLANOS.values()))
