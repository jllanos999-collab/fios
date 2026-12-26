"""Video completo: python final.py DIBUJOS_GANCHO DIBUJOS_CUERPO SALIDA.mp4 [segundos... | sonido]
Une el gancho aprobado con el cuerpo (15 dibujos por segundo), los planos dibujados, los subtitulos, los rotulos, el progreso y el sonido."""
import sys, os, subprocess
_a = sys.argv[1:]; GA, CU, SAL = _a[:3]; sys.argv = ['montaje.py', GA, SAL]
import montaje as M, linea as L, dosd as D2
from montaje import *
from PIL import ImageDraw, ImageFilter
D2.CU = CU; GF, FIN = L.GF, L.FIN; CAR = os.path.dirname(os.path.abspath(SAL)); ft = B.ft; GRIS, MORA = (92, 100, 122), (122, 52, 180); P = lambda n, t=0.: L.PLANOS[n][0] + t; cu = L.cu

# ---------- subtitulos: '|' separa grupos, '_' junta palabras habladas, '=' cambia lo que se escribe, '*' '#' '~' '+' dan color ----------
TX = dict(s1='Lee no sabe|~ninjutsu|ni ~genjutsu.|Solo +taijutsu.|Y así es|su *semana.', s2='*Lunes,|lagartijas.|*Martes,|vueltas.|*Miércoles,|tronco.|*Jueves,|patadas.|*Viernes,|vueltas, pero|*de *manos.|*Sábado,|#todo #junto.', s3='¿Y el *domingo?|Si ~falló|en algo...|*el *doble.',
          a1='Semana_uno:=SEMANA_1:|*lagartijas.|Récord|del humano:|*seis.=*6', a2='Lee tiene|una #regla:|si no cumple,|se castiga con|algo ~peor.', a3='A un chico|de dieciséis=16|le bastaron|*cincuenta=50 *diarias,|*tres=3 *días|*seguidos,|para acabar|en el ~hospital:|el músculo|se ~deshace|y pasa a la|~sangre.', a4='Versión #humana:|pocas,|bien hechas,|*un *día *sí|y un día no.|Cierre|de semana:|+diez.=10',
          b1='Semana_tres:=SEMANA_3:|*vueltas|a la aldea.|El humano|aguanta|*dos=2 *minutos.', b2='A Lee,|las vueltas|se las ponen|de ~castigo.|Y *sonríe.', b3='Correr diario|desde cero|no te hace|ninja:|te puede dejar|las ~espinillas|~ardiendo.', b4='Versión #humana:|correr,|*caminar,|correr.|Cierre:|+diez=10 +minutos|sin parar.',
          c1='Semana_cinco:=SEMANA_5:|el *secreto|*de *Lee.', c2='Cuando|se las quitó|contra *Gaara...|~rompieron|~el ~piso.', c3='Correr con|*once=11 *kilos|encima|ya sube|las señales|de riesgo|de ~fractura|en la tibia.', c4='Versión #humana:|*medio_kilo=½_KILO|por tobillo,|y *caminando.|Cierre:|se las quita...|y por fin|+salta la +cerca.',
          d1='Semana_siete:=SEMANA_7:|*golpear|*un *tronco.|El humano pega|~una ~vez.', d2='Debajo|de las vendas,|Lee tiene|las manos|~cosidas de|tanto entrenar.', d3='Primero|se abre|la ~piel.|Y con un|mal golpe,|*truena|el ~hueso|del meñique.', d4='Versión #humana:|vendas, *guantes|y *saco.|Cierre:|+treinta=30 +golpes|sin bajar|la guardia.',
          e1='Semana_nueve:=SEMANA_9:|*Remolino|*de *la *Hoja.|El humano|sube la pierna|hasta...|~la ~rodilla.', e2='Una patada|*alta para que|te cubras,|y una ~baja|que no|ves venir.|Ni *Sasuke,|con *Sharingan,|la pudo parar.', e3='Pero patear|de más|te puede ~rasgar|atrás del muslo.|Hay bailarines|que tardaron|~casi ~un ~año|en recuperarse.', e4='Versión #humana:|patear hasta|donde *controlas.|Cierre:|+a +la +cintura,|y sin caerse.',
          f1='Semana_doce:=SEMANA_12:|las +Ocho|+Puertas.|El cuerpo|se *guarda parte|de su fuerza;|las puertas|quitan el ~freno.', f2='Lee abrió|+cinco=5 a los|*trece=13 años.', f3='Le costó|los ~huesos|y los ~músculos.|La *octava|cuesta ~la ~vida.', f4='El humano|abre *una.=*1.', f5='Aunque el freno|sí se *afloja|*entrenando:|al principio|te haces fuerte|porque|tu #cerebro|#aprende a usar|*más *músculo.', f6='Cierre:|carga a +Lee|en la espalda.|+Con +pesas.',
          g1='*Día_cien.=DÍA_100|El mismo pasto.', g2='El primer día|hizo ~seis.=~6|Hoy hace|+cuarenta=40|seguidas.', g3='Descansa.|*Sigue.|Descansa.|*Sigue.', g4='Ciento|noventa|y *ocho.|Ciento|noventa|y ~nueve.', g5='+Doscientas.=200', g6='Lee no es|un ~genio.|Es un genio|del *esfuerzo.|Y eso|sí se puede|+copiar.', g7='Bueno.|Un día sí,|un día no.')
lim = lambda x: x.strip('.,:;¡!¿?'); COL = {'*': (255, 214, 64), '#': (120, 206, 255), '~': (255, 110, 92), '+': (124, 230, 130)}; GRU = []
for _k in L.LIN:
    _w = [dict(q, start=q['start'] + L.INI[_k], end=q['end'] + L.INI[_k]) for q in L.PAL[_k]]; _i = 0
    for _g in TX[_k].split('|'):
        _r = []
        for q in _g.split(' '):
            c = COL.get(q[0]); q = q[1:] if c else q; h, _, e = q.partition('='); ha = h.split('_'); assert [lim(x['text']) for x in _w[_i:_i + len(ha)]] == [lim(x) for x in ha], (_k, h, [x['text'] for x in _w[_i:_i + len(ha)]])
            if e and e[0] in COL: c = COL[e[0]]; e = e[1:]
            _r.append(((e if '=' in q else h).replace('_', ' ').upper().replace('...', '').strip(',.:;'), _w[_i]['start'], _w[_i + len(ha) - 1]['end'], c)); _i += len(ha)
        GRU.append(_r)
    assert _i == len(_w), (_k, 'faltan palabras')


def subtitulo(im, t):
    for i, g in enumerate(GRU):
        a = g[0][1] - .04; b = GRU[i + 1][0][1] - .04 if i + 1 < len(GRU) else FIN
        if not a <= t < min(b, g[-1][2] + .30): continue
        tx = ' '.join(q[0] for q in g); s = 106
        while ft(s).getlength(tx) > W * .86: s -= 3
        f = ft(s * (1 + .15 * max(0, 1 - (t - a) / .12))); x = W / 2 - f.getlength(tx) / 2; y = 1570; d = ImageDraw.Draw(im); e = max(8, int(f.size * .12)); d.text((x + 5, y + 9), tx, font=f, anchor='lm', fill=(18, 12, 26), stroke_width=e, stroke_fill=(18, 12, 26))
        for q, a_, b_, c in g: k = (c or (255, 226, 92)) if a_ - .03 <= t and (c or t < b_ + .05) else (255, 255, 255); d.text((x, y), q, font=f, anchor='lm', fill=k, stroke_width=e, stroke_fill=(18, 12, 26)); x += f.getlength(q + ' ')


# ---------- golpes: salen de las mismas palabras que mueven a los monos ----------
SEIS_A, RAS, DIEZ = cu('a1', 'seis') + .10, cu('a3', 'deshace') + .05, cu('a4', 'diez'); CAE3 = cu('a3', 'para') + .05; TRONCO = [P('l_mie', q) for q in (.12, .36, .60, .84)]; PATA = P('l_jue', .36); PLAF_V = P('l_vie', 1.05); JABS = [cu('s1', 'taijutsu') + q for q in (.12, .30, .48)]
UNO = [P('a_uno', t) for n in range(1, 9) if (t := (-1.6 + (2.56 + 3 * n)**.5) / 1.5) < 3]; SUELTA = cu('c2', 'quitó') + .30; BOOM = P('c_boom', .04); TIESO = cu('c3', 'tibia') + .10; TIRA = cu('c4', 'quita'); SALTA = cu('c4', 'salta') - .12; TOCA = SALTA + .70
TAC = cu('d1', 'una') + .08; RAFA = [P('d_lee', .10 + .18 * i) for i in range(int((cu('d2', 'tanto') - P('d_lee')) / .18))]; CRAC = cu('d3', 'truena') + .05; PIEL = cu('d3', 'piel') - .08; G0, G1 = cu('d4', 'treinta') - .1, cu('d4', 'guardia') + .25; SACO = [P('d_guar', q) for q in (.9, 1.5, 2.1)]; TREN = list(np.arange(G0, G1, .1333))
ROD = cu('e1', 'rodilla') + .06; ALTA = cu('e2', 'patada') + .30; BAJA = cu('e2', 'ves') + .10; SIGUE_ = cu('e2', 'pudo') + .10; SUELO = SIGUE_ + .26; TRIC = cu('e3', 'rasgar') + .05; MEDIA = cu('e4', 'controlas') - .10; CINT = cu('e4', 'cintura') + .10; FESTEJA = cu('e4', 'caerse') + .15
FRENO = cu('f1', 'quitan') + .02; CINCO = cu('f2', 'cinco'); HUE, MUS, VIDA = cu('f3', 'huesos'), cu('f3', 'músculos'), cu('f3', 'vida'); PRRT = cu('f4', 'una') + .22; CAEN = cu('g4', 'nueve') + .30; ARRIBA_ = P('g_200', .30); AMAN = P('g_amanece'); TING2 = cu('g6', 'copiar') + .05; PUL = cu('g6', 'y') + .10
TEM = [(q, 9, .05) for q in JABS + TRONCO + RAFA] + [(q, 6, .05) for q in UNO] + [(q, 12, .06) for q in SACO] + [(q, 9, .05) for q in TREN] + [(PATA, 20, .10), (PLAF_V, 22, .10), (SEIS_A, 26, .11), (CAE3, 26, .11), (RAS, 28, .12), (SUELTA, 12, .08), (BOOM, 60, .42), (TIESO, 32, .13), (TOCA, 16, .09), (TAC, 36, .13), (CRAC, 38, .14), (ROD, 12, .07), (ALTA, 24, .10), (BAJA, 26, .10), (SUELO, 28, .12), (TRIC, 34, .13), (CINT, 24, .10), (FRENO, 22, .20), (CINCO, 50, .40), (HUE, 24, .10), (MUS, 24, .10), (PRRT, 22, .12), (CAEN, 22, .10), (AMAN, 20, .16)]

# (desde, hasta, texto, tamano, color)
ROJO, AZUL, VERDE, ORO = M.ROJO, M.AZUL, M.VERDE, M.ORO; _s = lambda k, d=1.95: (cu(k), cu(k) + d); hasta = lambda n: P(n) - .02
DIAS = [('l_lun', 'LUNES'), ('l_mar', 'MARTES'), ('l_mie', 'MIÉRCOLES'), ('l_jue', 'JUEVES'), ('l_vie', 'VIERNES'), ('l_sab', 'SÁBADO')]
ROT = [(P(n), P(n) + (L.PLANOS[n][1] - L.PLANOS[n][0]) - .02, x, 100 if n != 'l_mie' else 92, (ROJO, ORO, VERDE, AZUL, MORA, ROJO)[i]) for i, (n, x) in enumerate(DIAS)] + [
    (cu('s3', 'domingo'), cu('s3', 'si') - .1, 'DOMINGO', 100, ORO), (cu('s3', 'el', n=1) - .05, hasta('a_seis'), 'DOMINGO: ×2', 100, ROJO), (*_s('a1', 2.0), 'SEMANA 1 · LAGARTIJAS', 62, ROJO), (cu('a2', 'si') - .1, hasta('a_tres'), 'SI FALLA: CASTIGO', 70, AZUL), (cu('a3', 'dieciséis'), cu('a3', 'cincuenta') - .1, 'CASO REAL · 16 AÑOS', 66, ORO), (RAS + .35, hasta('a_diez'), 'RABDOMIÓLISIS', 78, ROJO), (cu('a4', 'un') - .05, cu('a4', 'cierre') - .15, 'UN DÍA SÍ · UN DÍA NO', 62, AZUL),
    (*_s('b1', 1.9), 'SEMANA 3 · CORRER', 70, ROJO), (cu('b2', 'castigo') - .05, hasta('b_espi'), 'CASTIGO: DE MANOS', 70, AZUL), (cu('b3', 'espinillas'), hasta('b_corre'), '13–17 DE CADA 100 NOVATOS', 52, ROJO), (*_s('c1', 2.4), 'SEMANA 5 · LAS PESAS', 66, ROJO), (cu('c3', 'once') - .05, cu('c3', 'riesgo') - .1, '11 KILOS', 100, ORO), (cu('c3', 'riesgo'), hasta('c_anda'), 'TIBIA EN RIESGO', 76, ROJO), (cu('c4', 'medio') - .05, hasta('c_salta'), '½ KILO POR TOBILLO', 66, AZUL),
    (*_s('d1', 2.0), 'SEMANA 7 · EL TRONCO', 64, ROJO), (TAC, hasta('d_lee'), '1 GOLPE', 100, GRIS), (cu('d2', 'manos') - .05, hasta('d_mano'), 'LEE: PUNTADAS', 80, AZUL), (PIEL, cu('d3', 'y') - .05, 'PRIMERO: LA PIEL', 74, ORO), (CRAC, hasta('d_guar'), 'FRACTURA DEL BOXEADOR', 60, ROJO), (cu('d4', 'vendas') - .05, cu('d4', 'cierre') - .1, 'GUANTES Y SACO', 76, AZUL),
    (*_s('e1', 2.2), 'SEMANA 9 · REMOLINO', 66, ROJO), (ROD, hasta('e_remo'), 'ALTURA: RODILLA', 78, GRIS), (cu('e2', 'alta') - .15, cu('e2', 'y') - .05, '1: ALTA', 100, AZUL), (cu('e2', 'baja') - .05, cu('e2', 'ni') - .1, '2: BAJA', 100, ROJO), (cu('e2', 'sasuke') - .05, hasta('e_tric'), 'SASUKE: TAMPOCO', 74, MORA), (cu('e3', 'tardaron') - .05, hasta('e_cint'), 'HASTA 50 SEMANAS', 74, ROJO), (cu('e4', 'patear') - .05, cu('e4', 'cierre') - .1, 'HASTA DONDE CONTROLAS', 58, AZUL),
    (*_s('f1', 2.0), 'SEMANA 12 · 8 PUERTAS', 62, ROJO), (FRENO, hasta('f_cinco'), 'SIN FRENO', 100, VERDE), (CINCO, hasta('f_roto'), 'PUERTA 5: ABIERTA', 74, VERDE), (cu('f3', 'octava') - .05, hasta('f_una'), '8.ª: LA MUERTE', 84, ROJO), (PRRT + .1, hasta('f_cere'), 'PUERTA 1: GAS', 84, (128, 140, 52)), (cu('f5', 'freno'), cu('f5', 'al') - .1, 'EL FRENO SÍ SE AFLOJA', 60, AZUL), (cu('f5', 'usar'), hasta('f_carga'), 'MÁS MÚSCULO EN USO', 64, VERDE)]
# cierres con lo logrado: (desde, hasta, texto, tamano, cuantas van)
LOGRO = [(DIEZ, hasta('b_dos'), 'LAGARTIJAS: 6 → 10', 72, 1), (cu('b4', 'sin') + .1, hasta('c_pesas'), 'CORRER: 2 → 10 MIN', 70, 2), (TOCA + .05, hasta('d_tac'), 'LA CERCA: SALTADA', 72, 3), (G1 + .02, hasta('e_rod'), 'GOLPES: 1 → 30', 78, 4), (CINT + .1, hasta('f_silu'), 'RODILLA → CINTURA', 72, 5), (cu('f6', 'con') - .05, hasta('g_pasto'), 'CARGA A LEE', 84, 6)]
R_, A_, V_, N_ = (232, 48, 44), (60, 132, 214), (44, 150, 84), (232, 130, 40)
ONO = [('¡PUM!', JABS[0], (.76, .30), 110, N_, .16, 8), ('¡PUM!', JABS[1], (.24, .34), 120, N_, .16, -8), ('¡PUM!', JABS[2], (.74, .36), 140, R_, .30, 6), ('¡TAC!', TRONCO[0], (.30, .24), 130, N_, .22, 8), ('¡TAC!', TRONCO[1], (.66, .20), 140, N_, .22, -8), ('¡TAC!', TRONCO[2], (.34, .26), 150, N_, .22, 6), ('¡TAC!', TRONCO[3], (.62, .22), 170, R_, .30, -6), ('¡FIUUU!', PATA, (.62, .27), 170, V_, .55, 8), ('¡PLAF!', PLAF_V, (.66, .52), 150, R_, .50, 8), ('¡TODO!', cu('s2', 'todo'), (.5, .37), 250, R_, .80, 6), ('¡PLAF!', SEIS_A, (.62, .44), 170, R_, .55, 8), ('¡PLAF!', CAE3, (.60, .40), 180, R_, .55, -7),
       ('¡AAAH!', cu('b3', 'espinillas') + .1, (.30, .22), 140, R_, .8, 8), ('¡JE!', cu('b2', 'sonríe'), (.24, .56), 120, V_, .5, 8), ('¡BOOOOM!', BOOM, (.5, .20), 200, R_, 1.1, 5), ('¡PUM!', TIESO, (.40, .46), 190, R_, .55, 7), ('¡FUERA!', TIRA + .05, (.5, .20), 170, A_, .55, 6), ('¡HOP!', SALTA + .05, (.30, .24), 160, V_, .5, 9), ('¡TAC!', TAC, (.34, .24), 210, R_, .45, 8), ('¡TA-TA-TA!', RAFA[1], (.52, .17), 150, N_, 1.4, 5), ('¡CRAC!', CRAC, (.62, .62), 220, R_, .75, 7),
       ('¡TOC!', ROD, (.70, .40), 120, GRIS, .45, 8), ('¡ZAS!', ALTA, (.62, .23), 180, A_, .40, 8), ('¡FUAA!', BAJA, (.40, .30), 190, V_, .50, -6), ('¡PLAF!', SUELO, (.62, .36), 170, R_, .50, 7), ('¡TRIC!', TRIC, (.36, .22), 230, R_, .70, 8), ('¡PAF!', CINT, (.70, .28), 180, V_, .50, 8), ('¡FWOOOSH!', CINCO, (.5, .22), 156, V_, .80, 5), ('¡CRAC!', HUE, (.27, .27), 140, R_, .40, 8), ('¡RAS!', MUS, (.74, .30), 170, N_, .40, -8), ('¡PRRRT!', PRRT, (.70, .60), 135, (128, 140, 52), .75, -8), ('¡TING!', TING2, (.5, .60), 150, (232, 160, 20), .75, 6)]
SEMANAS = [P(n) for n in ('a_seis', 'b_dos', 'c_pesas', 'd_tac', 'e_rod', 'f_silu')]; NEGRO = P('g_pasto')


def logro(im, t):
    for a, b, tx, s, n in LOGRO:
        if not a <= t < b: continue
        placa(im, tx, 250, s, VERDE, reb(t, a)); d = ImageDraw.Draw(im); w = 74; x0 = W / 2 - 3 * w + 6
        for i in range(6): e = reb(t, a + .15) if i == n - 1 else 1.; x = x0 + i * w + 31; r = 27 * (e if t > a + .15 or i != n - 1 else .6); on = i < n and (i != n - 1 or t > a + .15); d.rectangle([x - r - 7, 372 - r - 7, x + r + 7, 372 + r + 7], fill=(18, 12, 26)); d.rectangle([x - r, 372 - r, x + r, 372 + r], fill=(124, 230, 130) if on else (92, 100, 122)); on and d.line([(x - r * .5, 372), (x - r * .1, 372 + r * .42), (x + r * .55, 372 - r * .45)], fill=(18, 12, 26), width=9, joint='curve')


def reloj(im, t):
    """Cronometro de las carreras."""
    for a, b, q, m0, m1 in ((cu('b1', 'el') - .1, hasta('b_manos'), cu('b1', 'minutos') + .2, 0, 120), (P('b_corre', .1), cu('b4', 'sin') + .08, cu('b4', 'minutos') + .3, 0, 600)):
        if a <= t < b: v = m0 + (m1 - m0) * c01((t - a) / (q - a))**1.2; placa(im, f'{int(v) // 60}:{int(v) % 60:02d}', 250, 128, ORO if v < m1 else VERDE if m1 == 600 else ROJO, reb(t, a) * (1 + .20 * max(0, 1 - abs(t - q) / .10)))


def cuentas(im, t):
    p = lambda n, m, c, s=118: placa(im, f'{n} / 200' if m else str(n), 250, s, c, 1 + .28 * max(0, 1 - (t - p.t) / .12))
    if cu('a1', 'récord') - .05 <= t < hasta('a_uno'): Q = [cu('a1', 'récord') - .05, cu('a1', 'del') + .3, SEIS_A]; i = sum(t >= x for x in Q) - 1; p.t = Q[i]; placa(im, f'{4 + i} LAGARTIJAS' if i < 2 else 'RÉCORD: 6', 250, 84, AZUL if i < 2 else ROJO, 1 + .28 * max(0, 1 - (t - Q[i]) / .12))
    if cu('a3', 'cincuenta') - .05 <= t < hasta('a_fibra'): Q = [cu('a3', 'cincuenta') - .05, cu('a3', 'tres') - .02, cu('a3', 'días') + .1]; i = sum(t >= x for x in Q) - 1; placa(im, f'DÍA {i + 1}: 50 MÁS' if i else 'DÍA 1: 50', 250, 86, (ORO, N_, ROJO)[i], 1 + .28 * max(0, 1 - (t - Q[i]) / .12))
    if G0 <= t < G1: n = min(30, 1 + int((t - G0) / (G1 - G0 - .1) * 29.99)); p.t = G0 + (n - 1) / 30 * (G1 - G0 - .1); placa(im, f'{n} / 30', 250, 118, VERDE, 1 + .12 * max(0, 1 - (t - p.t) / .05))
    if P('g_pasto') <= t < cu('g1', 'el') - .05: placa(im, 'DÍA 100', 250, 120, ORO, reb(t, P('g_pasto')))
    if P('g_cuar') <= t < P('g_sigue'):
        a, q = cu('g2', 'hoy') - .05, cu('g2', 'cuarenta') + .15; n = 6 if t < a else int(6 + 34 * c01((t - a) / (q - a))); p.t = q if n == 40 else a if n > 6 else P('g_cuar'); p(n, 1, AZUL if t < a else VERDE)
    if P('g_sigue') <= t < P('g_199'):
        W_ = [cu('g3', 'descansa'), cu('g3', 'sigue'), cu('g3', 'descansa', n=1), cu('g3', 'sigue', n=1)]; n = 80 if t < W_[1] else int(80 + 60 * c01((t - W_[1]) / .7)) if t < W_[2] else 140 if t < W_[3] else int(140 + 52 * c01((t - W_[3]) / .6)); p.t = max([w for w in W_ if w <= t], default=0); p(n, 1, GRIS if t < W_[1] or W_[2] <= t < W_[3] else VERDE)
    if P('g_199') <= t < P('g_200'): Q = [P('g_199'), cu('g4', 'ocho'), cu('g4', 'nueve')]; i = sum(t >= x for x in Q) - 1; p.t = Q[i]; p(197 + i, 1, ROJO if t >= CAEN else VERDE)
    if P('g_200') <= t < AMAN: q = cu('g5') + .05; p.t = q; p(200 if t >= q else 199, 1, ORO if t >= q else ROJO, 132)


def tablero(im, t):
    """Al amanecer: todo lo que cambio en cien dias."""
    a, b = cu('g6', 'es', n=1) - .1, PUL + .02
    if not a <= t < b: return
    for i, (tx, c) in enumerate((('LAGARTIJAS: 6 → 200', VERDE), ('CORRER: 2 → 10 MIN', ORO), ('GOLPES: 1 → 30', ROJO), ('PATADA: A LA CINTURA', AZUL))):
        q = a + .20 * i
        if t >= q: placa(im, tx, 190 + 112 * i, 54, c, reb(t, q) if t < b - .1 else max(.02, (b - t) / .1))


def chapas(im, t):
    for i, (p, tx, c) in enumerate((('ninjutsu', 'NINJUTSU ✗', GRIS), ('genjutsu', 'GENJUTSU ✗', GRIS), ('taijutsu', 'TAIJUTSU ✓', VERDE))):
        a = cu('s1', p)
        if a <= t < cu('s1', 'así') - .1: placa(im, tx, 190 + 132 * i, 74, c, reb(t, a))


def cuadro(i):
    if i < round(GF * 30): return M.cuadro(i)
    t = i / 30; n = next(k for k, (a, b) in L.PLANOS.items() if round(a * 30) <= i < round(b * 30)); j = (i - round(L.PLANOS[n][0] * 30)) // 2; dib = i // 2
    im = getattr(D2, n)(j / 15) if n in L.D2 else Image.open(f'{CU}/{n}_{j:03d}.png').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    im = Image.fromarray((np.asarray(im, np.float32) * B.VIN).clip(0, 255).astype(np.uint8)); tem = sum(k * np.exp(-(t - q) / d) for q, k, d in TEM if 0 <= t - q < 2)
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(dib * 2.9), tem * np.cos(dib * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    for a, c, d, col in ((JABS[2], (.5, .4), .25, (255, 255, 255)), (PATA, (.45, .5), .30, (255, 255, 255)), (BOOM, (.45, .6), .6, (255, 240, 200)), (TAC, (.45, .38), .30, (255, 255, 255)), (ALTA, (.55, .42), .25, (255, 255, 255)), (BAJA, (.5, .55), .30, (255, 255, 255)), (TRIC, (.62, .5), .35, (255, 230, 220)), (CINCO, (.5, .5), .8, (210, 255, 210)), (CINT, (.6, .5), .25, (255, 255, 255)), (CAEN, (.5, .5), 0, (0, 0, 0))):
        if a <= t < a + d: lineas(im, (W * c[0], H * c[1]), dib, int(150 * (1 - (t - a) / d)), .60, col)
    if UNO[2] <= t < P('a_tres') or RAFA[2] <= t < RAFA[-1] or G0 <= t < G1: lineas(im, (W * .5, H * .5), dib, 85, .64)
    if dib == round(BOOM * 15): m = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2))) > 120; im = Image.fromarray(np.where(m[..., None], [255, 236, 200], [96, 26, 20]).astype(np.uint8))              # un dibujo de impacto
    for a, d, k in ((BOOM + .06, .25, .85), (CINCO, .22, .75), (FRENO, .20, .45), (AMAN, .40, .95), (CRAC, .12, .55), (TRIC, .10, .45)):
        if a <= t < a + d: im = Image.blend(im, Image.new('RGB', im.size, (255, 252, 240)), k * (1 - (t - a) / d))
    for a, b, tx, s, c in ROT:
        if a <= t < b: placa(im, tx, 250, s, c, reb(t, a) if t < b - .10 else max(.02, (b - t) / .10))
    chapas(im, t); reloj(im, t); cuentas(im, t); logro(im, t); tablero(im, t)
    for tx, a, xy, s, c, d, g in ONO: onoma(im, tx, t, a, xy, s, c, d, g)
    if t > cu('g7', 'un', n=1) - .1:
        d = ImageDraw.Draw(im)
        for k in range(3): u = ((t - 175) * .55 + k / 3) % 1; s = 46 + 80 * u; d.text((.42 * W + 40 * np.sin(u * 5 + k) + 130 * u, .60 * H - 300 * u), 'Z', font=ft(s), anchor='mm', fill=(255, 255, 255), stroke_width=int(s * .13), stroke_fill=(40, 60, 130))
    subtitulo(im, t)
    if any(0 <= t - a < 1.5 / 30 for a in SEMANAS): im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), .30)
    if NEGRO <= t < NEGRO + .45: im = Image.blend(Image.new('RGB', im.size), im, .15 + .85 * c01((t - NEGRO) / .45))
    if FIN - t < .20: im = Image.blend(im, Image.new('RGB', im.size), c01(1 - (FIN - t) / .20))
    return im


# ---------- sonido ----------
def lufs(f): r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(r[r.rindex('I:') + 2:].split()[0])
def sonido():
    norm, T, agudo, bom, cuad, tono, filtro = B.norm, B.T, B.agudo, B.bom, B.cuad, B.tono, B.filtro; N = int(round(FIN * SR)); g = np.random.default_rng(2); v, s = np.zeros(N), np.zeros((N, 2))
    for k in L.LIN: x = B.lee(f'{L.VR}/{k}.wav'); x = x[:int((L.PAL[k][-1]['end'] + .06) * SR)]; x = x / np.sqrt((x[np.abs(x) > .01]**2).mean()) * .14; x[-480:] *= np.linspace(1, 0, 480); i = int(L.INI[k] * SR); b = min(N, i + len(x)); v[i:b] += x[:b - i]
    v = filtro(v, 75); v = v + .22 * filtro(v, 2600, 7500); v = B.comprime(v); MC, JO = f'{AQUI}/../100-dias-minecraft/entrega/sfx', f'{AQUI}/../entrenamiento-100-dias/entrega/sfx'
    X = {k: norm(B.lee(f'{d}/{k}.mp3')) for d, K in ((f'{ENT}/sfx', ('grillos', 'jadeo', 'cuerpo', 'quejido')), (MC, ('caida', 'aleteo', 'explosion', 'ronquido', 'crujido', 'fuego', 'portal')), (JO, ('golpes', 'hueso', 'roca'))) for k in K}
    def pon(t0, x, k, pan=0.):
        a = int(t0 * SR); x = x[max(0, -a):]; a = max(0, a); b = min(N, a + len(x))
        if b > a: s[a:b, 0] += k * x[:b - a] * np.cos((pan + 1) * np.pi / 4) * 1.414; s[a:b, 1] += k * x[:b - a] * np.sin((pan + 1) * np.pi / 4) * 1.414
    def soplo(d, lo, hi, p=1.): x = T(d); return norm(filtro(g.normal(size=len(x)), lo, hi)) * np.sin(np.pi * x / d)**p
    def corto(x, d): n = int(d * SR); x = x[:n].copy(); m = min(len(x), int(.12 * SR)); x[-m:] *= np.linspace(1, 0, m); return x
    def nota(t, L_, k=.07, d=.22, p=.08): [pon(t + p * i, cuad(d, f, 12), k) for i, f in enumerate(L_)]
    def golpe(t, k=1., f=130, pan=0): pon(t, bom(.30, f), .42 * k, pan); pon(t, soplo(.07, 300, 5200, .3), .34 * k, pan); pon(t, cuad(.07, f * 1.5, 36), .22 * k, pan)
    def cae(t, k=1.): pon(t - .13, X['cuerpo'], .56 * k); pon(t, bom(.6, 110), .46 * k)
    def paso(t, k=.16, pan=0): pon(t, soplo(.06, 120, 1500, .4), k, pan); pon(t, bom(.10, 85), k * .9, pan)
    gana = lambda t: nota(t, (523, 659, 784, 1047, 1319), .075, .30, .07); triste = lambda t: nota(t, (311, 262), .06, .28, .15); zas = lambda t, k=.30, d=.20, pan=0: pon(t - d * .7, soplo(d, 700, 8000), k, pan)
    for n, (a, _) in L.PLANOS.items():
        if n not in ('c_boom', 'g_pasto', 'g_200', 'g_amanece', 'g_duerme'): pon(a - .13, soplo(.24, 500, 6000), .13 if a in SEMANAS else .07)
    for a in SEMANAS: pon(a + .02, tono(.7, 1568, 6) + .6 * tono(.7, 2349, 7), .06)
    # la semana de Lee
    for p, f in (('ninjutsu', 262), ('genjutsu', 247)): pon(cu('s1', p) + .1, cuad(.20, f, 9), .09)
    pon(cu('s1', 'ninjutsu'), soplo(.35, 200, 1800), .14); nota(cu('s1', 'taijutsu'), (659, 988), .08)
    for i, q in enumerate(JABS): zas(q, .24); golpe(q, .55, 150 + 12 * i)
    for i in range(5): pon(P('l_lun', .17 + .345 * i), bom(.15, 150), .26)
    for i in range(6): paso(P('l_mar', .19 * i), .20, -.6 + .24 * i)
    for i, q in enumerate(TRONCO): golpe(q, .85, 175 + 14 * i); pon(q, corto(X['crujido'], .22), .14)
    zas(PATA, .42, .34); pon(PATA, bom(.35, 120), .30); [paso(P('l_vie', .16 * i), .16, -.3) for i in range(12)]; cae(PLAF_V, .8); to = cu('s2', 'todo'); [golpe(to - .30 + .09 * i, .35, 140 + 20 * i) for i in range(4)]; pon(to, bom(.7, 100), .55); nota(to, (784, 1047, 1319, 1568), .07); pon(cu('s3', 'si'), X['quejido'], .10); do = cu('s3', 'el', n=1); pon(do, bom(.7, 90), .48); nota(do, (392, 311), .08, .3, .12)
    # semana 1
    pon(P('a_seis', .4), corto(X['jadeo'], 2.6), .15); cae(SEIS_A); triste(SEIS_A + .2); [(pon(q, bom(.16, 130 + 8 * i), .30), pon(q, cuad(.06, 420 * 1.12**i, 30), .07)) for i, q in enumerate(UNO)]
    for q in (cu('a3', 'cincuenta') - .05, cu('a3', 'tres') - .02, cu('a3', 'días') + .1): pon(q, tono(.3, 988, 9), .09); pon(q, bom(.2, 100), .22)
    pon(cu('a3', 'tres'), corto(agudo(X['jadeo'], .85), 1.2), .18); cae(CAE3); pon(RAS, X['crujido'], .40); pon(RAS, soplo(.14, 400, 7000, .3), .34); pon(RAS + .3, filtro(soplo(1.1, 60, 600), 0, 600), .20); [pon(cu('a4', p, n=k) , tono(.2, f, 12), .07) for p, k, f in (('pocas', 0, 784), ('hechas', 0, 988), ('sí', 0, 1319))]; pon(DIEZ, bom(.4, 110), .30); gana(DIEZ)
    # semana 3
    [paso(P('b_dos', .19 * i), .16) for i in range(19)]; pon(cu('b1', 'aguanta'), corto(X['jadeo'], 1.7), .20); triste(cu('b1', 'minutos') + .35); [paso(P('b_manos', .15 * i), .14, -.8 + .07 * i) for i in range(20)]; pon(cu('b2', 'sonríe'), tono(.6, 2093, 6) + .5 * tono(.6, 3136, 7), .08); [paso(P('b_espi', .22 * i), .14 + .008 * i) for i in range(16)]; pon(cu('b3', 'espinillas'), corto(X['fuego'], 1.2), .26); pon(cu('b3', 'espinillas') + .1, X['quejido'], .16)
    [paso(P('b_corre', .19 * i), .16) for i in range(26)]; [pon(P('b_corre', .1) + .26 * i, cuad(.03, 1000 + 30 * i, 60), .05) for i in range(16)]; gana(cu('b4', 'minutos') + .3)
    # semana 5: silencio, y truena el piso
    [pon(q, X['hueso'][:int(.12 * SR)], .12) for q in (P('c_pesas', .5), P('c_pesas', 1.4))]; pon(SUELTA, soplo(.5, 300, 3200), .20); x = T(1.05); pon(SUELTA + .1, np.sin(2 * np.pi * np.cumsum(1250 - 780 * x) / SR) * np.minimum(1, x * 12) * np.minimum(1, (1.05 - x) * 8), .06)
    pon(BOOM, X['explosion'], .62); pon(BOOM, X['roca'], .30); pon(BOOM, bom(1.8, 130), .62); pon(BOOM, soplo(1.1, 40, 700, .3), .26); pon(BOOM + .25, X['quejido'], .16, .5)
    pon(P('c_incl', .1), X['hueso'][:int(.2 * SR)], .16); pon(P('c_incl', .5), corto(X['quejido'], .9), .16); x = T(1.6); pon(cu('c3', 'ya'), norm(filtro(X['crujido'], 0, 1500))[:len(x)], .12); x = T(.30); pon(TIESO - .30, np.sin(2 * np.pi * np.cumsum(900 - 2000 * x) / SR) * np.sin(np.pi * x / .30), .10); cae(TIESO, 1.2); [paso(P('c_anda', .24 * i), .12) for i in range(17)]; zas(TIRA + .1, .30, .3); nota(TIRA + .05, (784, 1175), .07); [paso(q, .18) for q in np.arange(cu('c4', 'y', n=1), SALTA, .16)]; x = T(.42); pon(SALTA, np.sin(2 * np.pi * np.cumsum(300 + 1500 * x) / SR) * np.sin(np.pi * x / .42), .12); paso(TOCA, .5); pon(TOCA, bom(.4, 110), .36); gana(TOCA + .08)
    # semana 7
    golpe(TAC, 1.25, 150); pon(TAC, X['hueso'], .22); x = T(.8); pon(TAC + .42, np.sin(2 * np.pi * np.cumsum(900 - 400 * x + 40 * np.sin(x * 40)) / SR) * np.sin(np.pi * x / .8), .05); pon(TAC + .45, X['quejido'], .20); [golpe(q, .70, 150 + 6 * (i % 5), -.2 + .4 * (i % 2)) for i, q in enumerate(RAFA)]; [pon(PIEL + .07 * i, soplo(.07, 900, 7000, .4), .20) for i in range(4)]; pon(CRAC, X['hueso'], .80); pon(CRAC, bom(.5, 120), .52); [golpe(q, .75, 105) for q in SACO]; [golpe(q, .50, 100 + 2 * i, -.2 + .4 * (i % 2)) for i, q in enumerate(TREN)]; gana(G1 + .02)
    # semana 9
    for i in range(4): zas(P('e_rod', .25 + .40 * i), .20, .34, -.4 + .25 * i)
    pon(P('e_rod', 2.9), corto(X['quejido'], .9), .13); golpe(ROD, .5, 200); triste(ROD + .12); zas(ALTA, .40, .34); golpe(ALTA, 1., 130); zas(BAJA, .46, .36); golpe(BAJA, .9, 110); x = T(SIGUE_ - BAJA - .3); pon(BAJA + .25, norm(filtro(g.normal(size=len(x)), 80, 420)) * np.sin(np.pi * x / x[-1]), .12); pon(cu('e2', 'sharingan'), tono(1.0, 311, 3) + .8 * tono(1.0, 330, 3), .08); cae(SUELO)
    zas(TRIC - .03, .30); pon(TRIC, X['crujido'], .50); pon(TRIC, soplo(.10, 700, 8000, .3), .42); pon(TRIC, cuad(.12, 830, 22), .16); pon(TRIC + .25, X['quejido'], .24); triste(cu('e3', 'año')); golpe(MEDIA, .45, 170); zas(CINT, .34); golpe(CINT, 1., 130); gana(FESTEJA)
    # semana 12
    for i in range(8): pon(cu('f1', 'ocho') - .05 + .13 * i, tono(.5, 523 * 1.122**i if i < 7 else 196, 6), .09)
    pon(FRENO, X['hueso'][:int(.25 * SR)], .30); pon(FRENO, bom(.7, 80), .44); pon(FRENO, norm(filtro(X['portal'], 0, 1600))[:int(.8 * SR)], .22); x = T(CINCO - P('f_cinco')); pon(P('f_cinco'), norm(filtro(g.normal(size=len(x)), 60, 900)) * (x / x[-1])**2, .26); pon(CINCO, X['explosion'], .42); pon(CINCO, bom(1.6, 110), .50); pon(CINCO, corto(X['fuego'], 1.9), .20); pon(CINCO, corto(X['roca'], 1.6), .10)
    pon(HUE, X['hueso'], .45); pon(HUE, bom(.4, 110), .34); pon(MUS, X['crujido'], .46); pon(MUS, bom(.4, 95), .34); [pon(cu('f3', 'octava') + .45 * i + d, bom(.22, 62), .60 * k) for i in range(3) for d, k in ((0, 1), (.15, .7)) if cu('f3', 'octava') + .45 * i < VIDA]; pon(VIDA + .1, bom(1.0, 48), .60)
    pon(P('f_una', .1), corto(agudo(X['quejido'], .8), 1.0), .18); x = T(.62); pr = np.sign(np.sin(2 * np.pi * np.cumsum(105 + 38 * np.sin(x * 38) - 40 * x) / SR)) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 31 * x))); pon(PRRT, norm(filtro(pr + .3 * g.normal(size=len(x)), 90, 1300)) * np.minimum(1, x * 40) * np.minimum(1, (.62 - x) * 12), .46)
    [pon(q, tono(.25, f, 11), .08) for q, f in ((cu('f5', 'principio') + .2, 659), (cu('f5', 'aprende') - .35, 740), (cu('f5', 'aprende') - .05, 831), (cu('f5', 'aprende') + .2, 932), (cu('f5', 'usar') + .02, 1047), (cu('f5', 'usar') + .16, 1175), (cu('f5', 'usar') + .30, 1319))]; [paso(P('f_carga', .55 + 1.39 * i), .30) for i in range(2)]; pon(P('f_carga', .5), corto(X['jadeo'], 1.8), .14); gana(cu('f6', 'pesas') + .25)
    # dia 100: grillos, y el 199 sin musica
    n = int((AMAN - NEGRO) * SR); gr = np.tile(X['grillos'], 5)[:n].copy(); gr[:4800] *= np.linspace(0, 1, 4800); gr[-2400:] *= np.linspace(1, 0, 2400); pon(NEGRO, gr, .13)
    [pon(P('g_cuar', t_), bom(.14, 125), .20) for t_ in [(-1.7 + (2.89 + k)**.5) / .5 for k in range(1, 12)] if t_ < 3.1]; [cae(cu('g3', 'descansa', n=k) + .06, .45) for k in (0, 1)]; [pon(cu('g3', 'sigue', n=k) + .3 * i, bom(.14, 130), .24) for k in (0, 1) for i in range(2)]; pon(P('g_199', .2), agudo(X['jadeo'], .82)[:int(2.6 * SR)], .22); pon(cu('g4', 'ocho'), cuad(.12, 700, 20), .08); pon(cu('g4', 'nueve'), cuad(.16, 830, 14), .10); cae(CAEN, .9)
    x = T(AMAN - ARRIBA_); pon(ARRIBA_, norm(filtro(g.normal(size=len(x)), 120, 3000)) * (x / x[-1])**2.5, .26); pon(ARRIBA_, corto(agudo(X['quejido'], .8), 1.1), .20); pon(AMAN, bom(1.6, 100), .62); pon(AMAN, soplo(1.8, 200, 3000, .4), .30); [pon(AMAN + .05 * i, tono(1.4, f, 3), .07) for i, f in enumerate((523, 659, 784, 1047, 1319, 1568))]; pon(AMAN + 1.6, soplo(2.4, 120, 1100), .12); [pon(cu('g6', 'es', n=1) - .1 + .2 * i, cuad(.08, 784 * 1.122**(2 * i), 26), .06) for i in range(4)]
    pon(PUL, soplo(.16, 400, 4000), .16); [pon(TING2 + .035 * i, tono(.9, f, 5), .12) for i, f in enumerate((2093, 2637, 3136, 4186))]; pon(P('g_duerme', .1), X['ronquido'], .30); [paso(P('g_duerme', .2 + .13 * i), .10, -.7 + .06 * i) for i in range(22)]
    # musica por tramos
    m = np.zeros(N); R = {'entrena': norm(B.lee(f'{ENT}/sfx/entrena.mp3')), 'batalla': norm(B.lee(f'{MC}/batalla.mp3')), 'calma': norm(B.lee(f'{MC}/calma.mp3'))}
    TR = [('entrena', GF, P('a_fibra'), 1., 1.), ('entrena', P('a_diez'), SUELTA, 1., 1.), ('entrena', P('c_anda'), P('d_mano'), 1., 1.), ('entrena', P('d_guar'), BAJA, 1., 1.), ('entrena', P('e_cint'), P('f_silu') - .02, 1., 1.), ('batalla', CINCO, P('f_roto') - .02, 1., 1.), ('entrena', P('f_cere'), NEGRO - .02, 1., .9), ('calma', P('g_cuar'), P('g_199', .1), .84, .8), ('entrena', AMAN, FIN, 1., 1.15)]
    for k, a, b, r, q in TR:
        x = agudo(R[k], r) if r != 1 else R[k]; o = int(.05 * SR); u = x.copy(); u[:o] *= np.linspace(0, 1, o); u[-o:] *= np.linspace(1, 0, o); z = np.zeros(int((b - a) * SR) + len(u) + SR); p = 0
        while p < (b - a) * SR: z[p:p + len(u)] += u; p += len(u) - o
        z = z[:int((b - a) * SR)]; z /= np.sqrt((z**2).mean()); f = int(.05 * SR); z[-f:] *= np.linspace(1, 0, f); z[:f // 4] *= np.linspace(0, 1, f // 4); i = int(a * SR); z = z[:N - i]; m[i:i + len(z)] += z * q
    t = np.arange(N) / SR; e = np.ones(N)
    for a, b, k in ((SEIS_A, SEIS_A + .55, .12), (CAE3, P('a_fibra'), .10), (cu('s3', 'algo') + .4, cu('s3', 'el', n=1) - .02, 0), (TAC, TAC + .75, .10), (cu('e1', 'hasta') + .35, ROD, 0), (cu('g7', 'un', n=1) - .1, FIN, .45)): e = np.where((t > a) & (t < b), k, e)
    e = np.convolve(e, np.ones(1200) / 1200, 'same'); duck = np.clip(np.convolve(np.abs(v), np.ones(5000) / 5000, 'same') / .05, 0, 1); m = m * .055 * e * (1 - .58 * duck); mus = np.stack([m, .75 * m + .25 * np.roll(m, int(.011 * SR))], 1); fx = s * .52 * (1 - .50 * duck[:, None]); y = np.tanh((v[:, None] + fx + mus) * 1.35) / 1.35; y[-9600:] *= np.linspace(1, 0, 9600)[:, None]
    M.sonido(); h = np.fromfile(f'{GA}/mezcla.f32', np.float32).reshape(-1, 2).astype(float); n = int(GF * SR); f_ = f'{CAR}/tmp.f32'; y[n:].astype(np.float32).tofile(f_); lc = lufs(f_); lh = lufs(f'{GA}/mezcla.f32'); h = h[:n] * 10**((lc - lh) / 20); y[:n] = 0; y[:len(h)] = h; y *= .9 / np.abs(y).max(); y.astype(np.float32).tofile(f'{CAR}/mezcla-final.f32'); os.remove(f_)
    print('gancho', lh, 'cuerpo', lc, 'LUFS antes de igualar'); o = (fx + mus).mean(1); r = lambda q: np.sqrt((q[np.abs(v) > .01]**2).mean()); print('voz sobre lo demas:', round(20 * np.log10(r(v) / r(o)), 1), 'dB')
    for k in L.LIN: a = int(L.INI[k] * SR); b = int(L.acaba(k) * SR); q = np.abs(v[a:b]) > .01; print(k, round(20 * np.log10(np.sqrt((v[a:b][q]**2).mean() / ((o[a:b][q]**2).mean() + 1e-12))), 1), end='  ')
    print()


def volumen(f): return f'volume={-14 - lufs(f) + .4:.2f}dB,aresample=192000,alimiter=limit=0.68:attack=3:release=60:level=0,aresample={SR}'            # ganancia fija: no aplasta los silencios


if __name__ == '__main__':
    ex = _a[3:]
    for a, b, tx, s, c in ROT:
        an = ft(s).getlength(tx) + s
        if an > 1040 or b - a < .5: print('ojo rotulo', tx, int(an), round(b - a, 2))
    if ex == ['sonido']: sonido(); sys.exit()
    if ex: [cuadro(round(float(q) * 30)).save(f'{CAR}/f_{q}.png') for q in ex]; sys.exit()
    z = f'{CAR}/mezcla-final.f32'; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', z, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', volumen(z), '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest', SAL], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(3) as po:
        for im in po.imap(cuadro, range(round(FIN * 30)), 4): p.stdin.write(im.tobytes())
    p.stdin.close(); sys.exit(p.wait())
