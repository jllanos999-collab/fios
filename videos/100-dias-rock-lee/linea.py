"""Linea de tiempo del cuerpo (el gancho va aparte): python linea.py. Con --ritmo rehace la voz un poco mas rapida en entrega/voz_r (mismo tono)."""
import os, json, sys, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__)); VO, VR = f'{AQUI}/entrega/voz', f'{AQUI}/entrega/voz_r'; FPS, GF, RITMO = 15, 179 / 15, 1.13
LIN = 's1 s2 s3 a1 a2 a3 a4 b1 b2 b3 b4 c1 c2 c3 c4 d1 d2 d3 d4 e1 e2 e3 e4 f1 f2 f3 f4 f5 f6 g1 g2 g3 g4 g5 g6 g7'.split()


def ritmo():
    import numpy as np; os.makedirs(VR, exist_ok=True)
    for k in LIN:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{VO}/{k}.mp3', '-af', f'atempo={RITMO}', f'{VR}/{k}.wav'], check=True); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{VR}/{k}.wav', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
        e = np.sqrt((x[:len(x) // 960 * 960].reshape(-1, 960)**2).mean(1)); fin = (np.nonzero(e > e.max() * .02)[0][-1] + 1) * .02; w = json.load(open(f'{VO}/{k}.json'))
        for q in w: q['start'] /= RITMO; q['end'] = min(q['end'] / RITMO, fin)
        json.dump(w, open(f'{VR}/{k}.json', 'w'), ensure_ascii=False)


if '--ritmo' in sys.argv: ritmo()
PAUSA = dict(s1=.10, s2=.22, s3=.55, a1=.18, a3=.12, a4=.55, b1=.30, b3=.15, b4=.50, c1=.45, c2=1.0, c3=.55, c4=.75, d1=.60, d3=.12, d4=.50, e1=.35, e2=.45, e3=.35, e4=.55, f1=.15, f2=.75, f3=.70, f4=1.15, f6=.75, g1=.30, g4=1.25, g5=.55, g6=.45, g7=1.05)
PAL, INI, t = {}, {}, GF + .12
for k in LIN: PAL[k] = json.load(open(f'{VR}/{k}.json')); INI[k] = t; t += PAL[k][-1]['end'] + PAUSA.get(k, .14)
FIN = round(t * FPS) / FPS


def cu(k, palabra=None, fin=False, n=0):
    w = PAL[k][0] if palabra is None else [w for w in PAL[k] if w['text'].lower().strip('¿¡').startswith(palabra)][n]; return INI[k] + (w['end'] if fin else w['start'])


def acaba(k): return INI[k] + PAL[k][-1]['end']



# (plano, inicio). Los D2 se dibujan en final.py sin pasar por Blender.
_a = lambda k, p=None, d=.06, **q: cu(k, p, **q) - d
_L = [('s_lee', GF), ('l_lun', _a('s2')), ('l_mar', _a('s2', 'martes')), ('l_mie', _a('s2', 'miércoles')), ('l_jue', _a('s2', 'jueves')), ('l_vie', _a('s2', 'viernes')), ('l_sab', _a('s2', 'sábado')), ('l_dom', _a('s3')),
      ('a_seis', _a('a1')), ('a_uno', _a('a2')), ('a_tres', _a('a3')), ('a_fibra', _a('a3', 'músculo', .22)), ('a_diez', _a('a4')), ('b_dos', _a('b1')), ('b_manos', _a('b2')), ('b_espi', _a('b3')), ('b_corre', _a('b4')),
      ('c_pesas', _a('c1')), ('c_boom', _a('c2', 'rompieron', .30)), ('c_incl', _a('c3')), ('c_anda', _a('c4')), ('c_salta', _a('c4', 'cierre')), ('d_tac', _a('d1')), ('d_lee', _a('d2')), ('d_mano', _a('d3')), ('d_guar', _a('d4')),
      ('e_rod', _a('e1')), ('e_remo', _a('e2')), ('e_tric', _a('e3')), ('e_cint', _a('e4')), ('f_silu', _a('f1')), ('f_cinco', _a('f2')), ('f_roto', _a('f3')), ('f_una', _a('f4')), ('f_cere', _a('f5')), ('f_carga', _a('f6')),
      ('g_pasto', _a('g1')), ('g_cuar', _a('g2')), ('g_sigue', _a('g3')), ('g_199', _a('g4')), ('g_200', _a('g5', None, .25)), ('g_amanece', acaba('g5') + .12), ('g_duerme', _a('g7'))]
PLANOS = {n: (round(a * FPS) / FPS, round((_L[i + 1][1] if i + 1 < len(_L) else FIN) * FPS) / FPS) for i, (n, a) in enumerate(_L)}
D2 = ('l_sab', 'a_fibra', 'd_mano', 'f_silu', 'f_roto', 'f_cere')


if __name__ == '__main__':
    print('fin', FIN)
    for k in LIN: print(k, round(INI[k], 2), ' '.join(f"{w['text']}:{w['start']:.1f}" for w in PAL[k]))
    for n, (a, b) in PLANOS.items(): print(f'{n:10s} {a:7.2f} {b - a:5.2f} s {round((b - a) * FPS):4d}', '2D' if n in D2 else '')
    print('dibujos 3D', sum(round((b - a) * FPS) for n, (a, b) in PLANOS.items() if n not in D2))
