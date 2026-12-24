"""Video completo: python final.py DIBUJOS_GANCHO DIBUJOS_CUERPO SALIDA.mp4 [segundos... | sonido]
Une el gancho aprobado con el cuerpo, los subtitulos, los rotulos, el marcador y el sonido."""
import sys, os
_a = sys.argv[1:]; GA, CU, SAL = _a[:3]; sys.argv = ['montaje.py', GA, SAL]
import montaje as M, linea as L
from montaje import *
M.FIN = 99; FIN = L.FIN; GF = 10.10; CAR = os.path.dirname(os.path.abspath(SAL))
ROJO, AGUA, ORO, GRIS, MORA, VERDE = (206, 58, 48), (34, 122, 132), (214, 150, 30), (92, 100, 122), (122, 52, 180), (62, 140, 58)
P = lambda n, t=0.: L.PLANOS[n][0] + t

# ---------- subtitulos: '|' separa grupos, '_' junta palabras habladas, '=' cambia lo que se escribe, '*' '#' '~' dan color ----------
TX = dict(a1='Semana_uno=SEMANA_1:|*madera.|Steve tira|un árbol|a *puñetazos.|*Tres=3 *segundos|por bloque.', a2='El humano|también *pega.', a3='El árbol,|#bien.|La mano,|hasta *seis=6|*semanas|inmovilizada.', a4='Al final|junta *ramitas.|Del *piso.',
          b1='Semana_tres:=SEMANA_3:|la *mina.|Steve saca|un #metro #cúbico|de piedra|en menos de|*un=1 *segundo.', b2='Ese cubo pesa|más de|*dos=2.5 *toneladas|y_media.=', b3='Al humano|se le rompe|el *pico.', b4='Encuentra|un #carbón...|y *lava.',
          c1='Semana_cinco:=SEMANA_5:|la *casa.|Steve hace|una #mansión|antes de que|anochezca.', c2='El humano hace...|*esto.', c3='Tiene #cocina.', c4='*Tenía techo.',
          d1='Semana_siete:=SEMANA_7:|*mudanza.|Steve tiene|*treinta_y_seis=36 *espacios,|y en cada uno|caben *sesenta_y_cuatro=64|bloques de *oro.', d2='Son *cuarenta_y_cuatro_mil=44,000|*toneladas.|*Seis=6 torres|Eiffel.|Y #salta.', d3='*Superman|pidió permiso|para retirarse.', d4='Un solo bloque|pesa *diecinueve=19|*toneladas.',
          e1='Semana_nueve:=SEMANA_9:|otra ~dimensión.|Steve tarda|*nueve=9 *segundos|en sacar|cada bloque|de ~obsidiana.', e2='El humano|le da un|*martillazo...|¡y la *rompe|a_la=A_LA *primera!', e3='Porque es|#vidrio de *volcán.|Y la hizo|*pedacitos.', e4='Adentro, Steve|pasea entre *lava.', e5='El humano dura|*once=11 *segundos.',
          f1='Semana_doce:=SEMANA_12:|el ~Fin.|Regla_uno:=REGLA_1:|*no *mires|a los altos|a los ~ojos.', f2='Los ~miró.', g1='*Día_cien.=DÍA_100|La ~dragona.', g2='Steve brinca,|rompe los|#cristales,|y pega como|en *película.', g3='El humano hace|lo que mejor|le *sale.', g4='*Rendirse.', g5='Dato:|en esta|~dimensión,|las camas|*explotan.',
          g6='La mató...|*dormido.', g7='*Cien_días=100_DÍAS|de Minecraft son|*treinta_y_tres=33 *horas.|Él necesitó|*cien=100 de *verdad.', g8='Y la choza...|*ya no está.')
lim = lambda x: x.strip('.,:¡!'); COL = {'*': (255, 214, 64), '#': (110, 236, 226), '~': (226, 130, 255)}; GRU = []
for _k in L.INI:
    _w = [dict(q, start=q['start'] + L.INI[_k], end=q['end'] + L.INI[_k]) for q in L.PAL[_k]]; _i = 0
    for _g in TX[_k].split('|'):
        _r = []
        for q in _g.split(' '):
            c = COL.get(q[0]); q = q[1:] if c else q; h, _, e = q.partition('='); ha = h.split('_'); assert [lim(x['text']) for x in _w[_i:_i + len(ha)]] == [lim(x) for x in ha], (_k, h, [x['text'] for x in _w[_i:_i + len(ha)]])
            _r.append(((e if '=' in q else h).replace('_', ' ').upper().replace('...', '').strip(',.:'), _w[_i]['start'], _w[_i + len(ha) - 1]['end'], c)); _i += len(ha)
        if _r[0][0]: GRU.append(_r)
        else: GRU[-1][-1] = (*GRU[-1][-1][:2], _r[-1][2], GRU[-1][-1][3])
    assert _i == len(_w), (_k, 'faltan palabras')


def subtitulo(im, t):
    for i, g in enumerate(GRU):
        a = g[0][1] - .04; b = GRU[i + 1][0][1] - .04 if i + 1 < len(GRU) else FIN
        if not a <= t < min(b, g[-1][2] + .30): continue
        tx = ' '.join(q[0] for q in g); s = 106
        while ft(s).getlength(tx) > W * .86: s -= 3
        f = ft(s * (1 + .15 * max(0, 1 - (t - a) / .12))); x = W / 2 - f.getlength(tx) / 2; y = 1450; d = ImageDraw.Draw(im); e = max(8, int(f.size * .12)); d.text((x + 5, y + 9), tx, font=f, anchor='lm', fill=(18, 12, 26), stroke_width=e, stroke_fill=(18, 12, 26))
        for q, a_, b_, c in g: k = (c or (255, 226, 92)) if a_ - .03 <= t and (c or t < b_ + .05) else (255, 255, 255); d.text((x, y), q, font=f, anchor='lm', fill=k, stroke_width=e, stroke_fill=(18, 12, 26)); x += f.getlength(q + ' ')


# ---------- tiempos de los golpes (salen de las constantes de cada plano) ----------
TALA = [P('a_tala', .25 + .30 * i) for i in range(10)]; PEGA = P('a_pega', 1.86); PICA = [P('b_pica', .42 + .33 * i) for i in range(8)]; CUBO = P('b_cubo', .34); CUBO2 = P('b_cubo', 2.36); QUI = [P('b_rompe', .62), P('b_rompe', 1.36)]; HORNO = P('c_horno', .40); TECHO = [P('c_techo', .95), P('c_techo', 1.50)]
CAPAS = [P('d_64', q) for q in (.35, .62, .89, 1.16)]; CHUPA = P('d_64', 2.62); SALTA, TIERRA = P('d_torres', 4.42), P('d_torres', 4.88); CAIDO = P('d_bloque', 2.82); PICO9 = [P('e_obsi', .55 + .5 * i) for i in range(11)]; TRUENA = P('e_martillo', 2.06); GANA = P('e_martillo', 2.62); PORTAL = P('e_vidrio', 3.1)
GRITO = P('f_ojos', .20); CRIS = [P('g_cristal', .50), P('g_cristal', .84)]; TAJO = [P('g_pega', q) for q in (.40, .88, 1.42)]; CAMA = P('g_saca', 1.98); ECHA, MANTA = P('g_rinde', .30), P('g_rinde', .78); BUM = P('g_bum'); XP = P('g_dormido', .35); FINAL = P('g_choza', 1.16); PASA = P('g_llega', 1.05)
MANS = [P('c_mansion', 1.0 + 3.35 * (i / 15)**.92) for i in range(16)]
TEM = [(q, 7, .06) for q in TALA] + [(PEGA, 34, .13)] + [(q, 7, .06) for q in PICA] + [(CUBO, 28, .12), (QUI[0], 10, .07), (QUI[1], 24, .10), (HORNO, 12, .08), (TECHO[0], 18, .09), (TECHO[1], 26, .12)] + [(q, 16, .08) for q in CAPAS] + [(TIERRA, 36, .16), (CAIDO, 15, .09)] + [(q, 6, .05) for q in PICO9] + [(TRUENA, 34, .14), (PORTAL, 14, .16), (GRITO, 26, .30), (CRIS[0], 18, .09), (CRIS[1], 12, .08)] + [(q, 20, .09) for q in TAJO] + [(PASA, 20, .20), (CAMA, 14, .08), (ECHA, 10, .07), (BUM, 52, .42), (FINAL, 40, .30)]

# (desde, hasta, texto, tamano, color)
ROT = [(10.35, 12.45, 'SEMANA 1 · MADERA', 70, ROJO), (14.69, 16.40, '3 s POR BLOQUE', 74, AGUA), (20.23, 21.60, 'ÁRBOL: BIEN', 78, VERDE), (22.97, 24.10, 'MANO: 6 SEMANAS', 72, ROJO), (28.65, 30.80, 'SEMANA 3 · LA MINA', 70, ROJO), (32.31, 34.30, '1 m³ EN MENOS DE 1 s', 64, AGUA), (35.96, 37.35, '2,600 KILOS', 84, ORO), (40.34, 41.30, '+1 CARBÓN', 78, GRIS), (43.20, 45.50, 'SEMANA 5 · LA CASA', 70, ROJO), (46.50, 48.60, 'MANSIÓN: 1 DÍA', 74, AGUA), (51.64, 52.72, '+ COCINA', 84, VERDE), (55.05, 57.30, 'SEMANA 7 · MUDANZA', 70, ROJO),
       (61.35, 63.00, '36 × 64 = 2,304 BLOQUES', 58, ORO), (65.55, 67.35, '= 6 TORRES EIFFEL', 70, ROJO), (70.49, 71.90, 'SUPERMAN: JUBILADO', 64, AGUA), (73.40, 74.42, '1 BLOQUE = 19 TONELADAS', 60, ORO), (75.50, 77.70, 'SEMANA 9 · OTRA DIMENSIÓN', 56, ROJO), (86.37, 87.90, 'OBSIDIANA = VIDRIO', 68, MORA), (88.82, 89.62, 'PORTAL: LISTO', 78, MORA), (90.86, 92.32, 'PASEO DE DOMINGO', 68, AGUA), (94.95, 96.90, 'SEMANA 12 · EL FIN', 70, ROJO), (97.30, 99.95, 'REGLA 1: NO MIRAR', 70, MORA),
       (102.10, 103.00, 'DÍA 100', 96, ROJO), (111.95, 113.65, 'PLAN B: SIESTA', 78, AGUA), (113.80, 115.90, 'DATO REAL', 84, VERDE), (119.45, 120.30, '+12,000 XP', 88, VERDE), (122.45, 124.85, '100 DÍAS = 33 h 20 min', 62, AGUA), (125.03, 126.95, 'ÉL: 100 DÍAS REALES', 66, ROJO), (129.05, 130.4, 'COCINA: INTACTA', 76, VERDE)]
# marcador: (desde, hasta, steve, humano, quien anota)
MAR = [(24.20, 25.22, 1, 0, 0), (42.20, 43.08, 2, 0, 0), (54.05, 54.93, 3, 0, 0), (74.50, 75.38, 4, 0, 0), (84.45, 85.68, 4, 1, 1), (93.98, 94.83, 5, 1, 0), (120.45, 121.93, 5, 6, 1)]
ONO = [('¡TOC!', TALA[0], (.62, .33), 130, (232, 130, 40), .28, 8), ('¡TOC!', TALA[3], (.70, .30), 140, (232, 130, 40), .28, -8), ('¡TOC!', TALA[6], (.62, .27), 150, (232, 130, 40), .28, 8), ('¡CRAC!', PEGA, (.55, .24), 210, (232, 48, 44), .60, 8), ('¡LOGRO: PALITO!', L.cu('a4', 'del') + .05, (.5, .15), 96, (232, 150, 30), 1.05, 3), ('¡PUM!', CUBO, (.70, .30), 190, (232, 48, 44), .45, 9), ('¡CRAC!', QUI[1], (.62, .25), 180, (232, 48, 44), .50, 8), ('¡TA-DÁ!', L.cu('c2', 'esto'), (.5, .16), 170, (232, 150, 30), .85, 5), ('¡PAF!', TECHO[0], (.35, .22), 150, (232, 130, 40), .36, 9), ('¡CATAPLÚM!', TECHO[1], (.5, .225), 126, (232, 48, 44), .50, -5),
       ('¡PLOP!', CHUPA + .42, (.40, .24), 130, (34, 140, 146), .38, 9), ('¡BUUUM!', TIERRA, (.5, .18), 210, (232, 48, 44), .80, 5), ('¡CRAAAC!', TRUENA, (.5, .17), 200, (150, 52, 214), .52, 6), ('¡TSSS!', P('e_fuego', .15), (.66, .30), 130, (232, 110, 30), .60, 8), ('¡SKRIII!', GRITO + .05, (.5, .13), 190, (190, 70, 255), .50, 5), ('¡CRASH!', CRIS[0], (.40, .62), 140, (190, 70, 230), .40, 6), ('¡ZAS!', TAJO[0], (.28, .62), 170, (34, 150, 160), .34, 9), ('¡ZAS!', TAJO[1], (.72, .62), 190, (34, 150, 160), .34, -9), ('¡ZAAAS!', TAJO[2], (.5, .59), 210, (232, 48, 44), .55, 6), ('¡PLOP!', CAMA, (.70, .30), 160, (34, 140, 146), .50, 9), ('¡NOOO!', P('g_dato', 2.2), (.25, .30), 140, (232, 48, 44), .85, 9),
       ('¡BOOOOM!', BUM + .04, (.5, .30), 188, (232, 90, 30), .95, 6), ('¡SSSSS!', P('g_choza', .50), (.36, .22), 150, (62, 150, 58), .62, 5), ('¡BOOM!', FINAL, (.5, .24), 230, (232, 90, 30), .62, 6)]


def marcador(im, t):
    for a, b, s, h, q in MAR:
        if a <= t < b:
            z = [min(1, .5 + (t - a) / .16), min(1, .5 + (t - a) / .16)]; z[q] = reb(t, a + .12) * 1.12 if t > a + .12 else .7
            placa(im, f'STEVE {s}', 250, 66, AGUA, z[0], W * .27); placa(im, f'HUMANO {h}', 250, 66, ORO if q else GRIS, z[1], W * .71)
            if q: placa(im, '¡PUNTO!' if h == 1 else 'DRAGONA = 5 PUNTOS', 385, 50, VERDE, reb(t, a + .28) if t > a + .28 else .02)


def barra(im, t):
    """Barra de vida de la dragona."""
    if not (103.10 <= t < 108.72 or BUM <= t < BUM + 1.35): return
    V = [(0, 1.), (CRIS[0], .82), (TAJO[0], .60), (TAJO[1], .38), (TAJO[2], .16), (BUM + .05, 0.)]; v, u = 1., 1.
    for a, x in V:
        if t >= a: k = c01((t - a) / .35); u = u + (x - u) * k; v = x
    d = ImageDraw.Draw(im); w, y = 820, 285; x = W / 2 - w / 2; d.text((W / 2, y - 66), 'LA DRAGONA', font=ft(68), anchor='mm', fill=(240, 200, 255), stroke_width=9, stroke_fill=(18, 12, 26)); d.rectangle([x - 10, y - 10, x + w + 10, y + 42], fill=(18, 12, 26)); d.rectangle([x, y, x + w, y + 32], fill=(66, 28, 84))
    if u > .005: d.rectangle([x, y, x + w * u, y + 32], fill=(255, 250, 255))
    if v > .005: d.rectangle([x, y, x + w * v, y + 32], fill=(214, 60, 226) if v > .2 else (232, 48, 44)); d.rectangle([x, y, x + w * v, y + 9], fill=(244, 150, 250) if v > .2 else (255, 130, 120))
    for i in range(1, 10): d.rectangle([x + w * i / 10 - 2, y, x + w * i / 10 + 2, y + 32], fill=(18, 12, 26))


INV0, INV1 = 57.50, 59.55; CADA = [58.03 + 1.05 * i / 36 for i in range(36)]
def inventario(im, t):
    if not INV0 <= t < INV1: return
    q = 78; x0, y0 = W / 2 - 4.5 * q, 150; d = ImageDraw.Draw(im); d.rectangle([x0 - 24, y0 - 16, x0 + 9 * q + 24, y0 + 4 * q + 16], fill=(18, 12, 26)); d.rectangle([x0 - 16, y0 - 24, x0 + 9 * q + 16, y0 + 4 * q + 24], fill=(18, 12, 26)); d.rectangle([x0 - 14, y0 - 14, x0 + 9 * q + 14, y0 + 4 * q + 14], fill=(196, 194, 202))
    for i, a in enumerate(CADA):
        x, y = x0 + (i % 9) * q, y0 + (i // 9) * q; d.rectangle([x + 4, y + 4, x + q - 4, y + q - 4], fill=(96, 94, 106)); d.rectangle([x + 9, y + 9, x + q - 4, y + q - 4], fill=(140, 138, 150))
        if t >= a: g = 5 * max(0, 1 - (t - a) / .10); d.rectangle([x + 15 - g, y + 15 - g, x + q - 11 + g, y + q - 11 + g], fill=(150, 96, 20)); d.rectangle([x + 19 - g, y + 19 - g, x + q - 15 + g, y + q - 15 + g], fill=(250, 204, 60)); d.rectangle([x + 19 - g, y + 19 - g, x + q - 34, y + 27], fill=(255, 240, 160))


def zetas(im, t, a, b, xy, n=3):
    if not a <= t < b: return
    d = ImageDraw.Draw(im)
    for i in range(n): u = ((t - a) * .55 + i / n) % 1; s = 46 + 80 * u; d.text((xy[0] * W + 40 * np.sin(u * 5 + i) + 130 * u, xy[1] * H - 300 * u), 'Z', font=ft(s), anchor='mm', fill=(255, 255, 255) if u < .85 else (200, 200, 230), stroke_width=int(s * .13), stroke_fill=(40, 60, 130))


SEMANAS = [P(n) for n in ('a_llegan', 'b_entran', 'c_mansion', 'd_bolsa', 'e_obsi', 'e_lava', 'f_fin', 'g_llega', 'g_casa')]; IMPACTO = {round(PEGA * FPS): ([255, 236, 214], [126, 16, 20]), round(TAJO[2] * FPS): ([236, 255, 255], [60, 10, 92])}


def cuadro(i):
    if i < round(GF * FPS): return M.cuadro(i)
    t = i / FPS
    if L.NEGRO - .001 <= t < P('g_llega') - .001: return Image.new('RGB', (W, H))
    n = next(k for k, (a, b) in L.PLANOS.items() if round(a * FPS) <= i < round(b * FPS)); j = i - round(L.PLANOS[n][0] * FPS); im = Image.open(f'{CU}/{n}_{j:03d}.png').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    im = Image.fromarray((np.asarray(im, np.float32) * VIN).clip(0, 255).astype(np.uint8)); tem = sum(k * np.exp(-(t - q) / d) for q, k, d in TEM if 0 <= t - q < 2)
    if tem > .8: z = 1 + tem / 420; dx, dy = tem * np.sin(i * 2.9), tem * np.cos(i * 4.3); w, h = W / z, H / z; x = min(max((W - w) / 2 + dx, 0), W - w); y = min(max((H - h) / 2 + dy, 0), H - h); im = im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))
    for a, c, d, col in ((PEGA, (.40, .45), .30, (255, 255, 255)), (TRUENA, (.5, .5), .35, (226, 190, 255)), (GRITO, (.5, .45), .70, (226, 150, 255)), (TAJO[2], (.5, .45), .35, (255, 255, 255)), (BUM, (.5, .55), .60, (255, 236, 180)), (FINAL, (.5, .5), .40, (255, 236, 180))):
        if a <= t < a + d: lineas(im, (W * c[0], H * c[1]), i // 2, int(150 * (1 - (t - a) / d)), .60, col)
    if i in IMPACTO: m = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2))) > 84; im = Image.fromarray(np.where(m[..., None], *IMPACTO[i]).astype(np.uint8))
    for a, d, k in ((BUM, .30, .95), (FINAL, .16, .75), (PORTAL, .22, .45), (GANA, .12, .30)):
        if a <= t < a + d: im = Image.blend(im, Image.new('RGB', im.size, (255, 252, 240)), k * (1 - (t - a) / d))
    for a, b, tx, s, c in ROT:
        if a <= t < b: placa(im, tx, 250, s, c, reb(t, a) if t < b - .10 else max(.02, (b - t) / .10))
    if P('d_torres', .1) <= t < 65.50: v = c01((t - 63.20) / 1.55)**.7; placa(im, f'{int(44518 * v):,} TONELADAS', 250, 74, AGUA, reb(t, P('d_torres', .1)) * (1 + .20 * max(0, 1 - abs(t - 64.75) / .10)))
    if 77.80 <= t < 81.55: v = 9.4 * c01((t - PICO9[0]) / 5.0); placa(im, f'{v:.1f} s', 250, 100, AGUA if v < 9.4 else ROJO, reb(t, 77.80) * (1 + .22 * max(0, 1 - abs(t - PICO9[-1]) / .10)))
    if P('e_fuego', .1) <= t < 93.95: v = c01((t - 92.45) / 1.15); placa(im, f'{int(11 * v)} s', 250, 110, ROJO, reb(t, P('e_fuego', .1)) * (1 + .22 * max(0, 1 - abs(t - 93.60) / .10)))
    inventario(im, t); barra(im, t); marcador(im, t); zetas(im, t, 116.35, BUM, (.55, .52)); zetas(im, t, P('g_dormido', .1), P('g_casa'), (.60, .60))
    for tx, a, xy, s, c, d, g in ONO: onoma(im, tx, t, a, xy, s, c, d, g)
    subtitulo(im, t)
    if any(0 <= t - a < 1.5 / FPS for a in SEMANAS): im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), .30)
    if FIN - t < .20: im = Image.blend(im, Image.new('RGB', im.size), c01(1 - (FIN - t) / .20))
    return im


def sonido():
    N = int(FIN * SR); g = np.random.default_rng(1); v = voces(N, {**VOZ, **L.INI}); s, pon = efectos(N, g); s[int((GF + .12) * SR):] = 0; g = np.random.default_rng(2)
    X = {k: norm(lee(f'{ENT}/sfx/{k}.mp3')) for k in ('rugido', 'caida', 'aleteo', 'oro', 'explosion', 'mecha', 'portal', 'cerdo', 'vidrio', 'fuego', 'ronquido', 'crujido')}
    def soplo(d, lo, hi, p=1.): x = T(d); return norm(filtro(g.normal(size=len(x)), lo, hi)) * np.sin(np.pi * x / d)**p
    def plop(t, k=.36, r=1.): x = T(.11); pon(t, np.sin(2 * np.pi * (260 * x + 3600 * x * x) * r) * np.exp(-x * 26), k)
    def toc(t, f=180, k=.30, pan=0): pon(t, soplo(.05, 300, 4200, .3), k * .8, pan); pon(t, cuad(.09, f, 34), k * .6, pan); pon(t, bom(.18, f * .6), k * .8, pan)
    def nota(t, L_, k=.07, d=.22, p=.08): [pon(t + p * i, cuad(d, f, 12), k) for i, f in enumerate(L_)]
    punto = lambda t: nota(t, (784, 988, 1319), .06); triste = lambda t: nota(t, (392, 349, 311), .06, .28, .15)
    for n, (a, _) in L.PLANOS.items():
        if n not in ('f_ojos', 'g_llega', 'g_bum', 'g_dormido', 'f_miro'): pon(a - .13, soplo(.24, 500, 6000), .13 if a in SEMANAS else .07)
    for a in SEMANAS: pon(a + .02, tono(.7, 1568, 6) + .6 * tono(.7, 2349, 7), .06)
    # semanas 1 y 3
    for i, q in enumerate(TALA): toc(q, 170 + 12 * i, .30, .2); i in (3, 6, 9) and (pon(q, soplo(.12, 200, 2500, .4), .22, .2), plop(q + .36, .26, 1 + .12 * i / 3))
    pon(16.7, X['cerdo'], .14, .6); pon(P('a_pega', .75), soplo(.5, 200, 1800), .10); pon(PEGA, bom(.6, 130), .60); pon(PEGA, X['crujido'], .55); pon(PEGA, soplo(.09, 500, 7000, .3), .40); x = T(.9); pon(PEGA + .45, np.sin(2 * np.pi * np.cumsum(900 - 500 * x + 40 * np.sin(x * 40)) / SR) * np.sin(np.pi * x / .9), .05)
    pon(20.72, tono(.4, 1319, 8), .09); plop(L.cu('a3', 'inmovilizada'), .34); triste(24.32); pon(26.4, X['cerdo'], .12, .5); nota(L.cu('a4', 'del') + .05, (523, 659, 784, 1047), .07)
    for i, q in enumerate(PICA): toc(q, 240 + 10 * i, .30, .2); plop(q + .27, .16, 1.1 + .06 * i)
    pon(CUBO, bom(.8, 100), .66); pon(CUBO, X['caida'], .22); pon(CUBO, soplo(.3, 100, 1600, .4), .30); plop(CUBO2 + .3, .40); toc(QUI[0], 260, .34); pon(QUI[1], X['crujido'], .55); toc(QUI[1], 210, .40); x = T(.35); pon(QUI[1] + .28, np.sin(2 * np.pi * np.cumsum(1300 - 2600 * x) / SR) * np.sin(np.pi * x / .35), .09)
    ca, la = L.cu('b4', 'carbón'), L.cu('b4', 'lava'); nota(ca, (784, 1175), .07); pon(la - .1, X['fuego'], .34, .1); pon(la - .05, bom(.9, 70), .40); triste(42.24)
    # semanas 5 y 7
    for i, q in enumerate(MANS): toc(q, 150 + 9 * i, .20, -.4 + .05 * i)
    nota(P('c_mansion', 4.4), (523, 659, 784, 1047, 1319), .06, .3); e = L.cu('c2', 'esto'); nota(e, (523, 523, 784), .08, .3, .12); pon(HORNO, X['caida'], .20); pon(HORNO, bom(.4, 100), .34); pon(HORNO + .25, X['fuego'][:int(.8 * SR)] * np.linspace(1, 0, int(.8 * SR)), .10); pon(TECHO[0] - .3, X['crujido'], .30); toc(TECHO[0], 190, .45); pon(TECHO[1], bom(.6, 110), .50); pon(TECHO[1], soplo(.4, 120, 2600, .4), .34); triste(54.12)
    for q in np.arange(P('d_bolsa', .3), 57.4, .40): plop(q, .16, .9 + .3 * ((q * 7) % 1))
    for i, q in enumerate(CADA): pon(q, cuad(.05, 660 * 1.022**i, 46), .05, -.5 + (i % 9) / 8)
    pon(59.5, X['oro'], .16)
    for i, q in enumerate(CAPAS): pon(q, bom(.4, 105), .42); pon(q, agudo(X['caida'], .95 + .08 * i), .20)
    x = T(.45); pon(CHUPA, np.sin(2 * np.pi * np.cumsum(1500 - 2500 * x) / SR) * np.sin(np.pi * x / .45), .11); plop(CHUPA + .43, .42)
    for i in range(16): pon(63.20 + 1.55 * (i / 16)**1.3, cuad(.03, 1000 + 40 * i, 60), .06)
    pon(64.75, cuad(.35, 880, 8), .07); pon(L.cu('d2', 'seis'), bom(.5, 90), .40); pon(L.cu('d2', 'seis'), X['caida'], .26); x = T(.42); pon(SALTA, np.sin(2 * np.pi * np.cumsum(300 + 1500 * x) / SR) * np.sin(np.pi * x / .42), .12); pon(TIERRA, bom(1.3, 90), .72); pon(TIERRA, X['explosion'], .30); pon(TIERRA, soplo(.6, 60, 900, .4), .34)
    pon(P('d_capa', .1), soplo(1.6, 200, 1500), .20, .2); pon(P('d_capa', 2.3), tono(.8, 2637, 5) + .5 * tono(.8, 3951, 6), .07); pon(P('d_bloque', .1), soplo(1.6, 80, 420), .14); plop(P('d_bloque', 2.74), .40); pon(CAIDO, bom(.4, 120), .42); pon(CAIDO, soplo(.18, 150, 2200, .4), .26); triste(74.55)
    # semana 9
    for i, q in enumerate(PICO9[:-1]): toc(q, 330, .24, -.3); pon(q, tono(.14, 2100 + 60 * (i % 3), 26), .06, -.3)
    pon(PICO9[-1], X['vidrio'], .30); plop(PICO9[-1] + .34, .30); pon(TRUENA - .24, soplo(.24, 300, 4000), .26); pon(TRUENA, bom(.9, 110), .66); pon(TRUENA, X['vidrio'], .62); pon(TRUENA, X['caida'], .34); nota(GANA, (523, 659, 784, 1047, 1319, 1568), .08, .35, .07); punto(84.60)
    pp = L.cu('e3', 'pedacitos'); [pon(pp + .16 * i, tono(.2, 1800 + 300 * i, 20), .12, .3 * (-1)**i) for i in range(4)]; pon(PORTAL - .08, X['portal'], .42); pon(PORTAL, bom(.8, 70), .36); pon(P('e_lava'), filtro(X['fuego'], 0, 900), .26); pon(P('e_lava', 1.2), agudo(X['rugido'], 1.7)[:int(1.4 * SR)], .08, .5)
    pon(P('e_fuego'), X['fuego'], .40)
    for i in range(11): pon(92.50 + 1.10 * i / 11, cuad(.04, 900 + 50 * i, 50), .07)
    pon(93.60, cuad(.35, 392, 8), .08); triste(94.05)
    # semana 12: zumbido bajo que se corta con la mirada
    x = T(5.2); z = filtro(np.tile(agudo(X['portal'], .5), 2)[:len(x)], 0, 700); z = np.pad(z, (0, len(x) - len(z))); pon(P('f_fin'), norm(z) * np.minimum(1, x / .8) * np.minimum(1, (5.2 - x) / .1), .20); pon(P('f_fin', .3), agudo(X['rugido'], .8), .12, .5); [pon(P('f_regla', .2 + .47 * i), soplo(.06, 200, 1500, .4), .10) for i in range(5)]
    mi = P('f_miro', .28); x = T(.5); pon(mi, np.sin(2 * np.pi * 1245 * x) * np.exp(-x * 7) + .7 * np.sin(2 * np.pi * 1318 * x) * np.exp(-x * 7), .16); x = T(.70); al = np.sign(np.sin(2 * np.pi * np.cumsum(620 + 900 * x + 260 * np.sin(x * 61)) / SR)); pon(GRITO, filtro(al * norm(filtro(g.normal(size=len(x)), 300, 6000)), 200, 6500) * np.minimum(1, x * 20), .34); pon(GRITO, agudo(X['rugido'], 1.5)[:int(.54 * SR)], .50); pon(GRITO, bom(.8, 120), .50); s[int((L.NEGRO + .01) * SR):int(P('g_llega') * SR)] = 0
    # dia 100
    pon(P('g_llega', .1), X['aleteo'], .40, .1); pon(PASA - .25, X['rugido'], .50); pon(PASA, soplo(.8, 60, 1200), .40); pon(P('g_brinca', .34), soplo(.5, 300, 5000), .28); x = T(.3); pon(P('g_brinca', .36), np.sin(2 * np.pi * np.cumsum(260 + 1800 * x) / SR) * np.sin(np.pi * x / .3), .12)
    for q, k in zip(CRIS, (.55, .36)): pon(q, X['vidrio'], k); pon(q, tono(.6, 2093, 6), .09); pon(q, bom(.5, 100), .34)
    for i, q in enumerate(TAJO): pon(q - .10, soplo(.16, 1200, 9000), .34, (-.4, .4, 0)[i]); pon(q, bom(.5, 125), .46 + .07 * i); toc(q, 260, .30); pon(q, tono(.25, 2600 + 200 * i, 16), .07)
    pon(TAJO[2] + .05, agudo(X['rugido'], 1.25), .30); [pon(q, soplo(.10, 300, 2200), .12, z) for q, z in ((P('g_saca', .40), .5), (P('g_saca', 1.02), -.4))]; plop(CAMA - .02, .50); pon(CAMA, bom(.4, 110), .34); nota(CAMA + .08, (659, 784, 1047), .06); pon(P('g_rinde', .02), soplo(.3, 300, 2500), .16); pon(ECHA, bom(.4, 85), .34); pon(ECHA, soplo(.2, 100, 900, .4), .26); pon(MANTA, soplo(.28, 200, 1800, .5), .24); pon(P('g_rinde', 1.2), X['aleteo'][:int(.8 * SR)], .16)
    for q in (P('g_dato', .5), P('g_dato', 1.4)): pon(q, soplo(.5, 120, 800), .22)
    pon(116.20, X['ronquido'][:int(.95 * SR)] * np.minimum(1, (.95 - T(.95)) * 10), .30); s[int(117.20 * SR):int(BUM * SR)] *= .05                                    # silencio antes de tronar
    pon(BUM, X['explosion'], .95); pon(BUM, bom(2.2, 130), .85); pon(BUM, soplo(1.3, 40, 700, .3), .45); pon(BUM + .25, agudo(X['rugido'], .85)[:int(1.6 * SR)] * np.linspace(1, 0, int(1.6 * SR)), .40)
    pon(P('g_dormido', .1), X['ronquido'], .26); [pon(XP + .10 * i + .02 * (i % 3), tono(.18, 1200 * 1.06**(i % 9), 18), .06, -.6 + .15 * (i % 9)) for i in range(16)]; nota(120.60, (523, 659, 784, 1047, 784, 1047, 1319), .08, .35, .09)
    pon(P('g_choza', .45), X['mecha'][:int(.71 * SR)], .42, -.2); q = int(.55 * SR); pon(FINAL, X['explosion'][:q] * np.linspace(1, 0, q)**1.5, .72); pon(FINAL, bom(.5, 110), .60); pon(129.10, tono(.6, 1319, 6), .10); triste(129.55)
    # musica por tramos; se calla para los remates
    R = {k: norm(lee(f'{ENT}/sfx/{k}.mp3')) for k in ('musica', 'calma', 'batalla')}; m = np.zeros(N); C = R['calma']; TR = [('musica', 0, GF + .05, 1., 1.), ('calma', GF, PEGA - .42, 1., 1.), ('calma', PEGA + 1.35, 89.65, 1., 1.), ('calma', 89.65, 94.80, .84, 1.), ('batalla', 102.95, TAJO[2] + .30, 1., 1.25), ('calma', P('g_saca', .15), 116.35, .75, .75), ('calma', P('g_casa') - .02, FINAL - .02, 1., .95)]
    for k, a, b, r, q in TR:
        x = agudo(R[k], r) if r != 1 else R[k]; o = int(.05 * SR); u = x.copy(); u[:o] *= np.linspace(0, 1, o); u[-o:] *= np.linspace(1, 0, o); z = np.zeros(int((b - a) * SR) + len(u) + SR); p = 0
        while p < (b - a) * SR: z[p:p + len(u)] += u; p += len(u) - o
        z = z[:int((b - a) * SR)]; z /= np.sqrt((z**2).mean()); f = int(.03 * SR); z[-f:] *= np.linspace(1, 0, f); a > 1 and z.__setitem__(slice(0, f), z[:f] * np.linspace(0, 1, f)); i = int(a * SR); z = z[:N - i]; m[i:i + len(z)] += z * q
    t = np.arange(N) / SR; e = np.minimum(1, t / .03 + .3)
    for a, b, k in ((RUGE - .08, RUGE + .95, .22), (ROMPE, GF, 0), (QUI[1], QUI[1] + .8, .25), (L.cu('c2', 'hace') + .35, e_ := L.cu('c2', 'esto') - .02, 0), (TECHO[0] - .02, TECHO[1] + .55, .10), (TIERRA - .05, TIERRA + .75, .15), (TRUENA - .30, TRUENA + .50, .10), (pp + .1, pp + .9, .35)): e = np.where((t > a) & (t < b), k, e)
    e = np.convolve(e, np.ones(1200) / 1200, 'same'); duck = np.clip(np.convolve(np.abs(v), np.ones(5000) / 5000, 'same') / .05, 0, 1); m = m * .055 * e * (1 - .58 * duck); mus = np.stack([m, .75 * m + .25 * np.roll(m, int(.011 * SR))], 1); fx = s * .52 * (1 - .50 * duck[:, None])
    y = np.tanh((v[:, None] + fx + mus) * 1.35) / 1.35; y[-4800:] *= np.linspace(1, 0, 4800)[:, None]; y *= .9 / np.abs(y).max(); y.astype(np.float32).tofile(f'{CAR}/mezcla-final.f32')
    f = lambda q: np.sqrt((q[np.abs(v) > .01]**2).mean()); print('voz sobre lo demas:', round(20 * np.log10(f(v) / f((fx + mus).mean(1))), 1), 'dB'); o = (fx + mus).mean(1)
    for k in L.INI: a = int(L.INI[k] * SR); b = int((L.INI[k] + L.PAL[k][-1]['end']) * SR); h = np.abs(v[a:b]) > .01; print(k, round(20 * np.log10(np.sqrt((v[a:b][h]**2).mean() / ((o[a:b][h]**2).mean() + 1e-12))), 1), end='  ')
    print()


def volumen(f):
    """Lleva la mezcla a -14 LUFS con ganancia fija (no aplasta los silencios) y un limitador a -2 dB."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; i = float(r[r.rindex('I:') + 2:].split()[0]); return f'volume={-14 - i + .4:.2f}dB,aresample=192000,alimiter=limit=0.776:attack=3:release=60:level=0,aresample={SR}'


if __name__ == '__main__':
    ex = _a[3:]
    if ex == ['sonido']: sonido(); sys.exit()
    if ex: [cuadro(round(float(q) * FPS)).save(f'{CAR}/f_{q}.png') for q in ex]; sys.exit()
    z = f'{CAR}/mezcla-final.f32'; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', z, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', volumen(z), '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest', SAL], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(3) as po:
        for im in po.imap(cuadro, range(round(FIN * FPS)), 4): p.stdin.write(im.tobytes())
    p.stdin.close(); sys.exit(p.wait())
