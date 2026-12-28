"""Thanatos, dios de la Muerte, y Seiya de Pegaso: python personajes.py SALIDA thanatos|caido|seiya toma... [--res N] [--blend ARCHIVO]"""
import sys, os, math, time
from armadura import *
import cara, hoja as H, arte as A
from PIL import Image, ImageDraw
from tiburon import luz_sigue, D
from mathutils import Vector, Matrix

OBSID = ((236, 246, 255), (60, 69, 94), (29, 33, 50), (10, 10, 18)); PLATA = ((255, 255, 255), (206, 218, 232), (138, 152, 178), (60, 66, 90)); JADE = ((240, 255, 250), (176, 196, 190), (124, 146, 148), (58, 70, 80)); ZAFIRO = ((226, 240, 255), (54, 92, 210), (26, 46, 140), (10, 16, 64))
CROMO = ((255, 255, 255), (228, 233, 244), (156, 164, 190), (38, 36, 54)); ROJA = ((255, 206, 200), (206, 34, 54), (142, 18, 40), (70, 8, 24)); BANDAS = ((.10, .16, 3), (.60, .66, 2), (.70, .73, 3)); DORADO = ((255, 252, 214), (244, 196, 70), (190, 126, 36), (96, 52, 24))
_T = dict(esc=1.10, cab=1.04, piel=(240, 204, 180), sombra=(176, 122, 108), iris=((186, 194, 200), (112, 120, 130)), ceja=(74, 78, 90), ojo=(1.06, .0100, .0092), grueso=.0092, traje=(34, 38, 52), pelo=(158, 166, 178), musculo=1.16)
QUIEN = dict(thanatos=dict(_T, estrella=False), caido=dict(_T, estrella=True), seiya=dict(esc=.955, cab=1.12, piel=(247, 202, 160), sombra=(196, 124, 90), iris=((126, 92, 74), (52, 34, 32)), ceja=(52, 30, 26), ojo=(1.16, .0148, .0118), grueso=.0122, traje=(198, 30, 52), pelo=(84, 50, 38), musculo=1.15, estrella=False))
#          apertura, giro ceja, alto ceja, boca, pupila
EXPR = dict(dolor=(.80, .0080, -.003, 'apretada', .8), calma=(.86, .0020, .000, 'linea', 1), desden=(.70, .0050, -.002, 'media', 1), furia=(1.05, .0100, -.003, 'grito', .75), susto=(1.35, -.0030, .007, 'abierta', .6), decidido=(.95, .0070, -.002, 'firme', 1), sonrisa=(.92, .0030, .001, 'dientes', 1), grito=(1.0, .0100, -.003, 'grito', .9))
INK = (30, 18, 28, 255)


def estrella(cx, cz, r, g=0): return [(cx + (r if i % 2 == 0 else r * .40) * math.sin(math.pi * i / 5 + g), cz + (r if i % 2 == 0 else r * .40) * math.cos(math.pi * i / 5 + g)) for i in range(10)]


def rostro(q, expr, out):
    """Rostro a la Shingo Araki: ojos rasgados de pestana gruesa, nariz recta de una linea y menton fino."""
    ab, gi, ce, bo, pu = EXPR[expr]; W, HH = cara.W, cara.H; pi = q['piel']; im = Image.new('RGBA', (W, HH), (*pi, 0)); dr = ImageDraw.Draw(im); T = lambda p, w, c=INK, t=(.12, .12): cara.stroke(dr, p, w, c, t); so = (*q['sombra'], 255); k, h, R0 = q['ojo']; ez = 1.5795; ex = .0385
    for s in (-1, 1):
        f = lambda x, z: (s * (ex + x * k), ez + z); u = h * ab
        up = cara.curve([f(-.0200, -.0050), f(-.0120, u * .70), f(.0010, u), f(.0140, u * .80), f(.0235, .0020)]); lo = cara.curve([f(.0235, .0020), f(.0150, -.0055), f(.0010, -.0082 * min(1, .5 + ab / 2)), f(-.0120, -.0078 * min(1, .5 + ab / 2)), f(-.0200, -.0050)])
        mk = Image.new('L', (W, HH), 0); ImageDraw.Draw(mk).polygon([cara.P(*p) for p in np.vstack([up, lo])], fill=255); e = Image.new('RGBA', (W, HH), (250, 249, 252, 255)); d = ImageDraw.Draw(e); el = lambda x, z, a, b, c: d.ellipse([*cara.P(x - a, z + b), *cara.P(x + a, z - b)], fill=c)
        cx, cz = s * (ex + .0012), ez + h * .10; R = R0 * (.82 + .18 * pu); el(cx, cz, R + .0012, (R + .0012) * 1.16, INK); el(cx, cz, R, R * 1.16, (*q['iris'][1], 255)); el(cx, cz - .0035, R * .82, R * .74, (*q['iris'][0], 255)); el(cx, cz, .0044 * pu, .0056 * pu, INK); el(cx - .0036, cz + .0050, .0030, .0036, (255, 255, 255, 255)); el(cx + .0034, cz - .0050, .0016, .0018, (255, 255, 255, 255))
        d.polygon([cara.P(*p) for p in np.vstack([up, (up - [0, .0030])[::-1]])], fill=(190, 184, 206, 120)); im.paste(e, (0, 0), mk); dr = ImageDraw.Draw(im)
        T(up, .0060, t=(.5, .8)); T([f(.0205, .0045), f(.0285, .0085)], .0036, t=(1, .1)); T([f(.0215, .0020), f(.0280, .0030)], .0026, t=(1, .1)); T(lo[8:-30], .0016, t=(.5, .2)); T([f(-.0110, u + .0042), f(.0030, u + .0066), f(.0170, u + .0036)], .0014, so)
        z = h + .0118 + ce; c = np.array([f(-.0205, z - gi - .0010), f(-.004, z + .0010), f(.012, z + .0052 + gi * .3), f(.0290, z + .0010 + gi * .8)]); c = cara.curve(c); n = np.linspace(0, 1, len(c)); th = q['grueso'] * (1 - n**2.2) + .0006
        cara.poly(dr, np.vstack([c + np.c_[0 * th, th * .5], (c - np.c_[0 * th, th * .5])[::-1]]), (*q['ceja'], 255)); T(c - np.c_[0 * th, th * .5], .0012, INK)
    T([(.0035, 1.5700), (.0072, 1.5480), (.0052, 1.5432)], .0018, so); T([(.0072, 1.5440), (.0010, 1.5400), (-.0040, 1.5418)], .0022, INK); T([(-.0060, 1.5900), (-.0050, 1.5760)], .0014, so)
    z = 1.5085; rojo = (138, 38, 50, 255)
    if bo in ('linea', 'firme', 'media'):
        g = dict(linea=0, firme=-.0024, media=.0040)[bo]; T([(-.0190, z - (.001 if bo == 'media' else g * -.2)), (-.006, z + .0008), (.006, z + .0006), (.0200, z + g)], .0024); T([(-.0070, z - .0078), (.0070, z - .0078)], .0016, so)
    else:
        sh = dict(grito=[(-.0180, z + .0060), (0, z + .0085), (.0180, z + .0060), (.0165, z - .0090), (.008, z - .0170), (-.008, z - .0170), (-.0165, z - .0090)], abierta=[(-.010, z + .003), (0, z + .006), (.010, z + .003), (.008, z - .009), (0, z - .012), (-.008, z - .009)], apretada=[(-.0170, z + .0050), (0, z + .0062), (.0170, z + .0050), (.0150, z - .0060), (0, z - .0085), (-.0150, z - .0060)], dientes=[(-.0220, z + .0030), (0, z + .0012), (.0240, z + .0060), (.0180, z - .0060), (0, z - .0100), (-.0160, z - .0065)])[bo]; sh = sh + sh[:1]
        mk = Image.new('L', (W, HH), 0); ImageDraw.Draw(mk).polygon([cara.P(*p) for p in cara.curve(sh)], fill=255); l = Image.new('RGBA', (W, HH), (250, 248, 244, 255) if bo in ('dientes', 'apretada') else rojo); d = ImageDraw.Draw(l)
        if bo == 'grito': cara.poly(d, [(-.03, z + .02), (.03, z + .02), (.02, z + .0020), (-.02, z + .0020)], (250, 248, 244, 255)); cara.poly(d, [(-.012, z - .0130), (0, z - .0100), (.012, z - .0130), (.012, z - .03), (-.012, z - .03)], (216, 100, 104, 255))
        if bo == 'apretada': cara.stroke(d, [(-.02, z - .001), (.02, z - .001)], .0014, INK, (1, 1))
        im.paste(l, (0, 0), mk); dr = ImageDraw.Draw(im); T(sh, .0020, t=(1, 1))
    if q['estrella']:
        [T([(x * g_, z_), (x * g_ + .013, z_ - .018)], .0020) for g_ in (1,) for x, z_ in ((-.060, 1.556), (-.054, 1.560), (-.048, 1.564), (.036, 1.558), (.043, 1.560), (.050, 1.562), (.014, 1.606), (.021, 1.604))]; P5 = estrella(0, 1.6330, .0145); cara.poly(dr, estrella(0, 1.6330, .0175), INK); cara.poly(dr, P5, (120, 30, 44, 255)); cara.poly(dr, [(0, 1.6330), P5[0], P5[9]], (206, 78, 84, 255)); [cara.poly(dr, [(0, 1.6330), P5[i], P5[i - 1]], (206, 78, 84, 255)) for i in (2, 4, 6, 8)]
    im.resize((W // 2, HH // 2), Image.LANCZOS).save(out)


def sdf_cabeza(p0):
    p = mir(p0); d = ell(p, (0, .020, 1.640), (.088, .106, .100)); d = smin(d, ell(p, (0, -.020, 1.572), (.072, .081, .090)), .040); d = smin(d, ell(p, (.019, -.045, 1.512), (.033, .040, .036)), .032); d = smin(d, ell(p, (0, -.067, 1.474), (.017, .026, .020)), .034)
    d = smin(d, cap(p, (0, -.090, 1.592), (0, -.1085, 1.548), .0045, .0068), .013); return smin(d, cap(p, (0, .018, 1.53), (0, .016, 1.45), .044, .042), .03)


BC = L.BC; BAJA = .018                                  # la cabeza baja un poco: cuello mas corto
def pelo(quien):
    g = np.random.default_rng(7); O = np.array([0, .018, 1.630]); M = []; un = lambda *a: g.uniform(*a)
    def raiz(a, h, k=1.0): r = math.sqrt(max(0, 1 - h * h)); return O + np.array([math.sin(a) * r * .094, -math.cos(a) * r * .112, h * .106]) * k
    if quien != 'seiya':                                 # melena de plata: puas hacia arriba y atras, y mechones largos hasta la espalda
        n = 54
        for i in range(n):
            a = i * 2.39996; h = min(.02 + .97 * ((i + .5) / n)**.75, .985); q = raiz(a, h, .97); d = (q - O) / np.linalg.norm(q - O)
            if math.cos(a) > .25 and h < .50: continue
            l = un(.15, .23) * (1.05 - .25 * max(0, math.cos(a))); up = np.array([0, .35, .62]); f = d * .8 + up * .55; f /= np.linalg.norm(f); c = 1 if d[0] >= 0 else -1; lado = np.array([c, .15, 0])
            M.append(dict(p=[q - d * .02, q + d * .030 + [0, 0, .010], q + f * l * .55 + d * .012, q + f * l * .82 + lado * l * .22, q + f * l * .92 + lado * l * .52 - [0, 0, l * un(.02, .22)]], w=.031, g=.015, r=.8, pk=.32))
        for i in range(24):
            a = math.radians(np.interp(i, [0, 23], [98, 262]) + un(-4, 4)); q = raiz(a, un(-.15, .30)); d = np.array([math.sin(a), -math.cos(a), 0]); b = abs(math.sin(a)); L_ = un(.38, .62) - .16 * b; c = np.sign(d[0]) or 1; e = np.array([c * un(.02, .11), un(.0, .05), 0])
            M.append(dict(p=[q - d * .01, q + d * .045 + [0, .01, -.01], q + d * .080 + [0, .035, -L_ * .33], q + d * .085 + e * .5 + [0, .075, -L_ * .70], q + d * .09 + e * 1.15 + [0, .085, -L_]], w=.028, g=.012, r=.7, pk=.35))
        if quien == 'caido': F_ = [(-.090, .270, -.030), (-.078, .205, -.016), (-.058, .150, .010), (-.040, .105, -.014), (-.022, .160, .012), (.004, .082, -.010), (.020, .128, .016), (.042, .170, -.008), (.060, .120, .010), (.078, .215, .014), (.092, .280, .030)]
        else: F_ = []; M += [dict(p=[(s * .092, -.020, 1.62), (s * .112, -.040, 1.575), (s * (.112 + k), -.046, 1.52), (s * (.100 + 2 * k), -.040, 1.455 - k)], w=.013, g=.008, r=.6, pk=.35) for s in (-1, 1) for k in (0, .02)]
        ancho = .0165
    else:                                                # Seiya: castano, grande y con el viento a su derecha
        for i in range(58):
            a = i * 2.39996; h = min(-.10 + 1.08 * ((i + .5) / 58)**.75, .985); q = raiz(a, h, .97); d = (q - O) / np.linalg.norm(q - O)
            if math.cos(a) > .25 and h < .50: continue
            l = un(.115, .165) * (1 + .22 * max(0, -d[0])); f = d * .75 + [-.34, .22, .50]; f /= np.linalg.norm(f); e = np.array([-.75, .12, un(-.25, .15)]) if d[0] < .45 else np.array([.55, .12, un(-.1, .35)])
            M.append(dict(p=[q - d * .02, q + d * .026 + [0, 0, .008], q + f * l * .45 + d * .018, q + f * l * .75 + e * l * .18, q + f * l * .90 + e * l * .50], w=.042, g=.020, r=.8, pk=.36))
        for i in range(20):                              # patillas y nuca, con la punta hacia afuera
            a = math.radians(np.interp(i, [0, 19], [84, 276]) + un(-4, 4)); q = raiz(a, un(-.10, .30)); d = np.array([math.sin(a), -math.cos(a), 0]); l = un(.13, .19); c = np.sign(d[0]) or 1
            M.append(dict(p=[q - d * .01, q + d * .030, q + d * .036 + [0, .008, -l * .45], q + d * .040 + [c * .008, .018, -l * .78], q + d * .055 + [c * un(.02, .055), .030, -l * .98]], w=.030, g=.014, r=.75, pk=.36))
        F_ = [(-.088, .165, -.022), (-.066, .124, -.018), (-.044, .108, -.022), (-.020, .128, -.018), (.002, .104, -.014), (.024, .132, -.016), (.048, .110, -.010), (.068, .134, .006), (.090, .175, .014)]; ancho = .0185
    for x, l, t in F_: M.append(dict(p=[(x * .35, .000, 1.748), (x * .70, -.070 + abs(x) * .30, 1.752), (x * .98 - t * .3, -.122 + abs(x) * .62, 1.718 - l * .22), (x - t * .4, -.128 + abs(x) * .68, 1.722 - l * .58), (x + t, -.116 + abs(x) * .66, 1.722 - l)], w=ancho, g=.011, r=.75, pk=.38))
    return M


def sdf_brazo(p, k=1.):
    """Brazo desnudo: hombro, biceps, triceps y antebrazo."""
    U_ = (EL - SH) / np.linalg.norm(EL - SH); arr = np.cross(U_, [0, 1., 0]); arr *= np.sign(arr[2]); d = smin(ell(p, SH + [.010, 0, -.006], np.array([.057, .056, .062]) * k), cap(p, SH + U_ * .04, EL, .044 * k, .034 * k), .025)
    d = smin(d, cap(p, SH + U_ * .115 + arr * .004 + [0, -.012, 0], SH + U_ * .195 + [0, -.010, 0], .040 * k, .036 * k), .014); d = smin(d, cap(p, SH + U_ * .09 - arr * .014 + [0, .010, 0], SH + U_ * .19 - arr * .010, .038 * k, .030 * k), .014)
    W_ = WR - EL; return smin(d, smin(cap(p, EL, WR, .036 * k, .027 * k), ell(p, EL + W_ * .28 + [0, 0, .004], (.046 * k, .040 * k, .046 * k)), .03), .02)


def casco_pelo(p): return np.maximum(ell(p, (0, .020, 1.636), (.0945, .113, .108)), np.maximum(np.where(p[..., 1] < -.02, 1.668 - .062 * np.clip((np.abs(p[..., 0]) - .045) / .03, 0, 1) - p[..., 2], 1.50 - p[..., 2]), -9))


def bota(p): d = cap(p, AN + [0, 0, .10], AN + [0, .004, -.040], .044, .044); d = smin(d, cap(p, AN + [.002, -.02, -.055], P.FT + [0, -.02, -.012], .040, .030), .04); return smax(d, .004 - p[..., 2], .01)


def armar(quien, tex, expr):
    q = QUIEN[quien]; os.makedirs(tex, exist_ok=True); arm = bpy.data.armatures.new(quien); rig = bpy.data.objects.new(quien, arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, par, a, b in P.bones():
        e = arm.edit_bones.new(n); e.head, e.tail = a, b
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); rig.hide_render = True; pre = quien[:2]; dios = quien != 'seiya'
    def add(ob, mat, th=.0030): ob.data.materials.append(mat); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig; th and P.outline(ob, th)
    def fijo(ob, b): ob.vertex_groups.new(name=b).add(range(len(ob.data.vertices)), 1, 'REPLACE')
    def cabezon(ob, v): ob.data.vertices.foreach_set('co', ((v - BC) * q['cab'] + BC - [0, 0, BAJA]).astype(np.float32).ravel()); ob.data.update()
    todo = ['cadera', 'torso', 'pecho'] + [f'{b}.{s}' for b in ('hombro', 'brazo', 'antebrazo', 'muslo', 'pierna') for s in 'LR']; piel = P.toon(pre + '_piel', lin(*q['piel']))
    ob, v = A.malla(pre + '_traje', L.sdf_traje, (-.50, -.20, .10), (.50, .20, 1.49), .0060, 3); P.set_weights(ob, v, todo); add(ob, P.toon(pre + '_tela', lin(*q['traje'])))
    for s, k in ((1, 'L'), (-1, 'R')): l, u = (.09, -.12, .92), (.60, .12, 1.45); l, u = (l, u) if s > 0 else ((-u[0], l[1], l[2]), (-l[0], u[1], u[2])); ob, v = A.malla(f'{pre}_brazo.{k}', lambda p: sdf_brazo(p * [s, 1, 1], q['musculo']), l, u, .0042, 1); P.set_weights(ob, v, [f'{b}.{k}' for b in ('hombro', 'brazo', 'antebrazo')]); add(ob, piel, .0026); _rayas(ob, v, k, s, rig, quien)
    if dios: ob, v = P.mesh_from(pre + '_cuello', L.sdf_cuello, (-.10, -.10, 1.34), (.10, .12, 1.49), .0034); fijo(ob, 'cuello'); add(ob, bpy.data.materials[pre + '_tela'], .0024)
    ob, v = P.mesh_from(pre + '_nuca', L.sdf_cuello_piel, (-.07, -.06, 1.35), (.07, .09, 1.53), .0050); P.set_weights(ob, v, ['cuello', 'cabeza']); add(ob, piel, .002)
    ob, v = P.mesh_from(pre + '_cabeza', sdf_cabeza, (-.13, -.15, 1.40), (.13, .16, 1.76), .0032); L.textura(ob, v, cara.X0, cara.X1, cara.Z0, cara.Z1); f = f'{tex}/{pre}_{expr}.png'; rostro(q, expr, f); cabezon(ob, v); fijo(ob, 'cabeza'); add(ob, P.toon(pre + '_cara', lin(*q['piel']), img=bpy.data.images.load(f), edge=-.30, cast=False), .0020)
    mp = P.toon(pre + '_pelo', lin(*q['pelo']), hair=True, gloss=lin(232, 238, 246) if dios else lin(150, 92, 62), brillo=.90, edge=-.05)
    ob, v = P.mesh_from(pre + '_casco', casco_pelo, (-.13, -.13, 1.46), (.13, .17, 1.78), .0040); cabezon(ob, v); fijo(ob, 'cabeza'); add(ob, mp, .0016)
    ob, v = A.mechones(pre + '_mechas', pelo(quien), (0, .018, 1.60), 32); v = (v - BC) * q['cab'] + BC - [0, 0, BAJA]; ob.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); ob.data.update(); w = np.clip((v[:, 2] - 1.34) / .16, 0, 1)
    for b, x in (('cabeza', w), ('pecho', 1 - w)): h = ob.vertex_groups.new(name=b); [h.add([int(i)], float(x[i]), 'REPLACE') for i in np.nonzero(x > 0)[0]]
    add(ob, mp, .0016); dedos = ['antebrazo', 'mano', 'pul_a', 'pul_b'] + [f'd{i}{k}' for i in range(4) for k in 'ab']
    for s, k in ((1, 'L'), (-1, 'R')):
        l, u = ((.50, -.12, .79), (.73, .07, 1.05)); l, u = (l, u) if s > 0 else ((-u[0], l[1], l[2]), (-l[0], u[1], u[2])); ob, v = P.mesh_from(f'{pre}_mano.{k}', lambda p: P.sdf_hand(p * [s, 1, 1]), l, u, .0026); P.set_weights(ob, v, [f'{b}.{k}' for b in dedos], 6.); add(ob, metal('th_guante', OBSID) if quien == 'thanatos' else metal('se_guante', CROMO, cromo=BANDAS) if quien == 'seiya' else piel, .0020)
    dict(thanatos=sapuri, seiya=pegaso, caido=vencido)[quien](rig, q); rig.scale = (q['esc'],) * 3; return rig


def _rayas(brazo, v, k, s, rig, quien):
    """Tinta sobre los brazos: el corte del hombro y, si lo vencieron, las heridas a rayas del anime."""
    from mathutils.bvhtree import BVHTree
    bv = BVHTree.FromPolygons([q.co[:] for q in brazo.data.vertices], [q.vertices[:] for q in brazo.data.polygons]); U_ = (EL - SH) / np.linalg.norm(EL - SH); ar = np.array([-U_[2], 0, U_[0]]); en = lambda a, h: tuple((SH + U_ * a + ar * h) * [s, 1, 1] + [0, -.4, 0]); f = (0, 1, 0)
    T = [([en(.085, .040), en(.098, .010), en(.080, -.026)], f, .0040), ([en(.120, -.012), en(.165, -.020), en(.215, -.012)], f, .0030)]
    if quien == 'caido':
        for a0, h0 in ((.045, .010), (.150, .012), (.330, .006), (.400, -.004)): T += [([en(a0 + .011 * i - .012, h0 + .022), en(a0 + .011 * i + .012, h0 - .022)], f, .0030) for i in range(5)]
    ob = A.cintas(f'{quien[:2]}_rayas.{k}', T, bv); w = np.array([q.co for q in ob.data.vertices]); P.set_weights(ob, w, [f'{b}.{k}' for b in ('hombro', 'brazo', 'antebrazo')]); ob.data.materials.append(P.solid('tinta_piel', lin(58, 26, 28))); ob.parent = rig; ob.modifiers.new('rig', 'ARMATURE').object = rig


def _piernas(t, m, fl, c):
    fr = lambda p: np.clip(-(p[..., 1] - .01) / .05, -1, 1); pp = lambda p: smin(cap(p, KN, AN, c.rp[0], c.rp[1] + .001), ell(p, KN + (AN - KN) * .30 + A3(.002, .014, 0), (.052, .050, .105)), .03); reg = lambda p: np.maximum(.03 - tr(p, KN, AN) - .16 * fr(p), tr(p, KN, AN) - .94) * .37
    t.placa('greba', pp, reg, ((.03, -.10, .10), (.23, .11, .56)), {'pierna.*': 1}, h=.0036, g=.010, lados=True)
    t.suelta('rodilla', lambda p: smin(ell(p, KN + A3(0, -.044, .0), (.036, .026, .044)), cap(p, KN + A3(0, -.058, .02), KN + A3(0, -.070, .092), .015, .002), .015), ((.07, -.11, .42), (.18, -.01, .61)), {'pierna.*': .6, 'muslo.*': .4}, fl, .0028, lados=True)
    t.suelta('bota', lambda p: bota(p) - .003, ((.05, -.26, -.01), (.23, .09, .24)), {'pie.*': 1}, m, .0036, lados=True, marcas=dict(filo=lambda v: np.maximum(.016 - v[:, 2], .010 - np.abs(v[:, 1] + .080 - .35 * (v[:, 2] - .05)))))


def _cinto(t, c):
    r_cin = lambda p: np.maximum(np.interp(ang(p), [0, .35, .9, 3.15], [.905, .920, .930, .935]) - p[..., 2], p[..., 2] - np.interp(ang(p), [0, .5, 3.15], [.990, .985, .980])); t.placa('cinto', c.torso, r_cin, ((-.17, -.14, .88), (.17, .15, 1.02)), {'cadera': 1}, h=.0036, g=.013)


def _hombrera(C, hd, cae, punta, ab=1.25):
    """Domo que cubre el hombro: v del cuello hacia afuera, u de adelante hacia atras."""
    from scipy.interpolate import PchipInterpolator
    h = PchipInterpolator(np.linspace(0, 1, len(hd)), hd); k = PchipInterpolator(np.linspace(0, 1, len(cae)), cae)
    def S(u, v):
        a = (u * 2 - 1) * ab; c = _cat(C, v); q = 1 - np.abs(2 * u - 1); y = h(v) * np.sin(a) / math.sin(ab); z = -k(v) * (1 - np.cos(a)) / (1 - math.cos(ab)); return c + np.stack([punta[0] * q * v**3, y, z + punta[1] * q * v**3], -1)
    return S


def _fuera(d): return -F_PALM if d else None


def _brazal(t, m, r, sube, lomo=None):
    out = -F_PALM; f = lambda p: np.clip((p - EL) @ out / .05, -1, 1); t.placa('brazal', lambda p: cap(p, EL, WR, *r), lambda p: np.maximum(.10 - tr(p, EL, WR) - sube * (f(p) * .5 + .5), tr(p, EL, WR) - 1.0) * .27, ((.27, -.12, .90), (.65, .12, 1.30)), {'antebrazo.*': 1}, h=.0034, g=.010, lados=True, marcas=lomo)


from armadura import _cat
def sapuri(rig, q):
    """Sapuri de Thanatos: acero casi negro con volutas claras; hombreras enormes, casco alado, gran faldon con punta y alas en arco."""
    c = Atleta(); m = metal('th_metal', OBSID, [('raya', (8, 8, 16)), ('surco', (8, 8, 16)), ('filo', PLATA), ('adorno', JADE)], brillo=(.968, .75)); fl = metal('th_plata', PLATA, [('surco', (20, 22, 36))]); t = Taller(rig, c, 'th', m, .0024); _piernas(t, m, fl, c); _cinto(t, c); K = q['cab']
    # torso: peto en punta y abdomen por segmentos
    def r_peto(p): a = ang(p); x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; bajo = np.interp(a, [0, .35, .9, 1.5, 3.15], [1.105, 1.135, 1.165, 1.170, 1.150]); return np.maximum(np.maximum((bajo - z) * .9, .070 - np.hypot(x, y - .012) - np.clip(1.385 - z, 0, 9) * 1.2), (x - np.interp(z, [1.10, 1.22, 1.30, 1.40], [.170, .150, .142, .136])) * .9)
    t.placa('peto', c.torso, r_peto, ((-.20, -.15, 1.08), (.20, .15, 1.44)), ['pecho', 'torso'], h=.0032, g=.013)
    ab = lambda v: np.max([.0026 - np.abs(v[:, 2] - z0 - .22 * np.abs(v[:, 0])) for z0 in (1.022, 1.060, 1.098)] + [.0024 - np.abs(v[:, 0]) - 9 * (v[:, 1] > 0)], 0); t.placa('abdomen', c.torso, lambda p: np.maximum(.975 - p[..., 2], p[..., 2] - 1.170), ((-.17, -.13, .96), (.17, .15, 1.19)), ['torso', 'cadera'], h=.0032, g=.006, borde=0, marcas=dict(surco=ab))
    aleta(t, 'solapa', [((.008, -.112, 1.394), None), ((.052, -.156, 1.196), (.090, -.148, 1.300)), ((.188, -.104, 1.336), (.155, -.088, 1.376)), ((.120, -.074, 1.405), (.066, -.090, 1.408))], .012, {'pecho': 1}, m, True, .17, k=12)
    def S_c(u, v): a = (u * 2 - 1) * 2.7; R = .076 + .030 * v; e = (1 - np.cos(a)) / 2; return np.stack([R * np.sin(a), .010 - R * np.cos(a) * 1.02, 1.380 + v * (.050 + .050 * e)], -1)
    manto(t, 'gorguera', S_c, {'pecho': 1}, m, .008, .008, adornos=[([(.5 + s * .06, .25), (.5 + s * .13, .60), (.5 + s * .23, .55)], .007) for s in (-1, 1)], nu=90, nv=26); t.suelta('gema', lambda p: ell(p, (0, -.106, 1.402), (.012, .011, .018)), ((-.02, -.13, 1.37), (.02, -.08, 1.43)), {'pecho': 1}, metal('th_gema', ZAFIRO, cast=False, brillo=(.8, .3)), .0016, th=.0020)
    # hombreras
    S1 = _hombrera([(.088, .012, 1.420), (.190, .012, 1.482), (.305, .012, 1.455), (.385, .012, 1.360), (.430, .012, 1.250)], [.060, .118, .150, .155, .135], [.045, .110, .150, .150, .110], (.030, -.050))
    vol = lambda u, sg: [(voluta(u, .52, .125, 1.2 if sg > 0 else math.pi - 1.2, sg * 1.15, .62, cola=(u + sg * .02, .90)), .0085), ([(u - sg * .15, .30), (u - sg * .06, .22), (u + sg * .06, .20), (u + sg * .15, .27)], .0065), ([(u + sg * .17, .86), (u + sg * .19, .66), (u + sg * .13, .48)], .0065)]
    manto(t, 'hombro', S1, {'pecho': .35, 'hombro.*': .35, 'brazo.*': .30}, m, .010, .012, .004, vol(.25, 1) + vol(.75, -1), True, 90, 90)
    S2 = _hombrera([(.150, .012, 1.405), (.250, .012, 1.400), (.318, .012, 1.310), (.345, .012, 1.215)], [.080, .095, .100, .085], [.070, .090, .090, .070], (.020, -.040)); manto(t, 'hombro2', S2, {'hombro.*': .45, 'brazo.*': .55}, m, .008, .010, .003, (), True, 50, 50)
    # brazales con tres garras
    _brazal(t, m, (.056, .040), .16); out = -F_PALM; AR_ = (WR - EL)
    for i, (a, l) in enumerate(((.02, .165), (.30, .155), (.58, .130))): o = EL + AR_ * a + out * .036; manto(t, f'garra{i}', tira([o, o + out * l * .55 + AR_ * .10, o + out * l * .92 + AR_ * .42, o + out * l + AR_ * .80], [.070, .062, .040, .001], lat=None, frente=(0, -1, 0), comba=.10), {'antebrazo.*': 1}, m, .010, .006, .002, lados=True, nu=24, nv=60)
    # faldon: escudo central y colas de abrigo
    asp = .20 / .62; W0 = {0: .085, .10: .110, .36: .215, .55: .190, .78: .085, 1: .001}; ad = [(voluta(.5 + s * .24, .36, .17, math.pi / 2 - s * 1.0, s * 1.2, asp, cola=(.5 + s * .10, .62)), .0075) for s in (-1, 1)] + [([(.5 + s * .10, .10), (.5 + s * .30, .16), (.5 + s * .22, .24), (.5 + s * .06, .26)], .0070) for s in (-1, 1)] + [([(.5 + s * .34, .50), (.5 + s * .20, .62), (.5 + s * .06, .74)], .0065) for s in (-1, 1)]
    manto(t, 'escudo', tira([(0, -.122, 1.005), (0, -.165, .860), (0, -.195, .640), (0, -.205, .385)], W0, (1, 0, 0), .20), {'cadera': 1}, m, .012, .010, .004, ad, nu=70, nv=130)
    CO = {'cadera': .8, 'muslo.*': .2}; co = lambda s, a: [(voluta(.5, .72, .24, 1.0 if s > 0 else math.pi - 1.0, s * 1.15, a, cola=(.5 - s * .30, .97)), .0095), ([(.5 - s * .28, .18), (.5 + s * .12, .34), (.5 + s * .26, .52), (.5, .58)], .0085)]
    manto(t, 'cola_f', tira([(.108, -.098, 1.000), (.165, -.150, .720), (.225, -.172, .420), (.290, -.165, .085)], [.100, .150, .200, .240], [(1, .25, 0), (.85, .55, 0)], .10), CO, m, .009, .010, .003, co(1, .26), True, 56, 120)
    manto(t, 'cola_l', tira([(.150, .030, .995), (.245, .060, .700), (.330, .090, .400), (.400, .110, .070)], [.150, .230, .290, .330], [(.25, 1, 0), (.45, 1, 0)], .10, (1, 0, 0)), CO, m, .009, .010, .003, co(-1, .36), True, 56, 120)
    manto(t, 'cola_t', tira([(.070, .120, .995), (.105, .195, .640), (.150, .275, .060)], [.150, .230, .300], [(1, -.35, 0), (1, -.40, 0)], .10, (0, 1, 0)), {'cadera': 1}, m, .009, .010, .003, co(1, .32), True, 56, 120)
    # casco: frente con guarda para la nariz, carrilleras y alas
    N_ = lambda p: (p + [0, 0, BAJA] - BC) / K + BC; Hc = lambda p: (lambda w: smin(ell(w, (0, .020, 1.640), (.099, .122, .113)), ell(w, (0, -.010, 1.560), (.0865, .098, .100)), .03) * K)(N_(p))
    def reg(p):
        w = N_(p); x, y, z = np.abs(w[..., 0]), w[..., 1], w[..., 2]; ceja = np.interp(x, [0, .007, .016, .030, .055, .075, .1], [1.553, 1.568, 1.600, 1.6115, 1.6125, 1.604, 1.595]); car = np.interp(z, [1.490, 1.515, 1.550, 1.590, 1.612], [.066, .054, .058, .068, .074]); ab_ = np.minimum((ceja - z) * .8, (car - x) * .9); top = np.interp(x, [0, .02, .05, .09, .12], [1.728, 1.712, 1.706, 1.690, 1.670])
        return np.maximum(np.maximum(ab_, z - top), np.maximum(y - .050 - .4 * (z - 1.60), 1.496 + .9 * np.clip(y + .055, 0, 1) - z))
    su = lambda v: (lambda w: np.maximum(np.max([.0021 - np.abs(np.hypot(np.abs(w[:, 0]) - .040, (w[:, 2] - 1.662) * 1.25) - r_) for r_ in (.024, .012)], 0) - 9 * (w[:, 1] > 0), .0022 - np.abs(w[:, 2] - 1.6300 - .25 * np.abs(w[:, 0])) - 9 * (w[:, 1] > .02)))(N_(v))
    t.placa('casco', Hc, reg, ((-.14, -.15, 1.44), (.14, .13, 1.80)), {'cabeza': 1}, h=.0026, g=.008, borde=.0050, alto=.003, marcas=dict(adorno=su)); CB = {'cabeza': 1}
    manto(t, 'pico', tira([(0, -.122, 1.632), (0, -.128, 1.680), (0, -.112, 1.735), (0, -.084, 1.795)], [.018, .044, .036, .001], (1, 0, 0), .22), CB, fl, .008, .005, .002, nu=20, nv=40); t.suelta('gema_c', lambda p: ell(p, (0, -.139, 1.676), (.008, .006, .016)), ((-.02, -.16, 1.65), (.02, -.12, 1.70)), CB, metal('th_gema', ZAFIRO, cast=False, brillo=(.8, .3)), .0014, th=.0016)
    for i, (z0, tx, w) in enumerate(((1.672, (.215, .070, 1.905), .044), (1.650, (.262, .085, 1.850), .044), (1.626, (.278, .092, 1.780), .042), (1.602, (.255, .090, 1.708), .036))): a = A3(.094, -.030 + .010 * i, z0); b = A3(*tx); manto(t, f'ala_c{i}', tira([a, a * .62 + b * .38 + [.030, -.004, -.022], a * .25 + b * .75 + [.022, 0, -.018], b], [.026, w, w * .8, .001], None, .10), CB, m, .009, .0055, .002, lados=True, nu=22, nv=56)
    # alas: un gran arco que se cierra arriba y guadanas que cuelgan de el
    AL = {'pecho': 1}; C0 = [(.045, .115, 1.215), (.260, .200, 1.330), (.560, .300, 1.620), (.720, .345, 2.000), (.640, .325, 2.350), (.420, .280, 2.560)]; vc = [(voluta(.52, .30, .30, 2.6, -1.2, .13, cola=(.25, .10)), .011), (voluta(.50, .56, .30, -.6, 1.2, .13, cola=(.75, .40)), .011), ([(.3, .70), (.6, .76), (.45, .86)], .009)]
    manto(t, 'arco', tira(C0, [.060, .150, .175, .150, .105, .001], None, .12), AL, m, .016, .013, .005, vc, True, 50, 190)
    manto(t, 'arco2', tira([(.040, .125, 1.300), (.160, .190, 1.520), (.330, .250, 1.820), (.400, .270, 2.110), (.330, .255, 2.330)], [.040, .085, .090, .060, .001], None, .12), AL, m, .012, .009, .003, (), True, 30, 110)
    for i, (v0, tip, w) in enumerate(((.74, (1.020, .440, 2.330), .110), (.62, (1.190, .480, 2.010), .135), (.50, (1.250, .500, 1.650), .150), (.37, (1.160, .480, 1.290), .150), (.24, (.960, .430, .985), .140), (.10, (.680, .360, .800), .120))):
        a = _cat(C0, np.array([v0]))[0] + [0, .016 + .012 * (i % 2), 0]; b = A3(*tip); d = b - a; n = np.array([-d[2], 0, d[0]]); n /= np.linalg.norm(n); L_ = np.linalg.norm(d); manto(t, f'guadana{i}', tira([a, a + d * .36 + n * L_ * .20, a + d * .74 + n * L_ * .19, b], [.090, w, w * .72, .001], None, .10), AL, m, .012, .010, .003, [([(.42, .16), (.62, .34), (.46, .52), (.56, .70)], .0075)], True, 34, 100)
    t.suelta('mochila', lambda p: ell(mir(p), (.045, .108, 1.225), (.042, .030, .120)), ((-.10, .06, 1.08), (.10, .15, 1.36)), AL, fl, .0036)


def vencido(rig, q):
    """Sin sapuri: camiseta negra y munequeras, como cuando cae en el campo de flores."""
    c = Atleta(); m = metal('va_negro', ((120, 128, 150), (50, 54, 72), (32, 35, 50), (16, 16, 26)), [('raya', (6, 6, 12)), ('filo', ((150, 160, 180), (78, 84, 106), (50, 54, 74), (24, 24, 36)))], brillo=(.96, .5)); t = Taller(rig, c, 'va', m, .0024); out = -F_PALM
    t.placa('brazal', lambda p: cap(p, EL, WR, .046, .035), lambda p: np.maximum(.52 - tr(p, EL, WR) - .14 * np.clip((p - EL) @ out / .05, -1, 1), tr(p, EL, WR) - .97) * .27, ((.31, -.09, .92), (.62, .10, 1.24)), {'antebrazo.*': 1}, h=.0034, g=.007, lados=True); t.placa('pantalon', lambda p: smin(cap(p, KN, AN, c.rp[0], c.rp[1] + .004), ell(p, KN + (AN - KN) * .30 + A3(.002, .014, 0), (.052, .050, .105)), .03), lambda p: np.maximum(.03 - tr(p, KN, AN), tr(p, KN, AN) - .97) * .37, ((.03, -.10, .10), (.23, .11, .56)), {'pierna.*': 1}, h=.0040, g=.007, borde=0, lados=True, mat=P.toon('va_tela', lin(34, 38, 52))); t.suelta('bota', lambda p: bota(p) - .001, ((.05, -.26, -.01), (.23, .09, .24)), {'pie.*': 1}, m, .0036, lados=True)


def _poli(x, z, pts):
    """Distancia con signo (positiva dentro) a un poligono."""
    q = np.array(pts); d = np.full(x.shape, 9.); s = np.zeros(x.shape, bool)
    for i in range(len(q)):
        a, b = q[i], q[i - 1]; e = b - a; k = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - k * e[0], z - a[1] - k * e[1])); c = (a[1] > z) != (b[1] > z); s ^= c & (x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return np.where(s, d, -d)


def pegaso(rig, q):
    """Primera armadura de Pegaso: plata cromada con ribetes rojos sobre malla roja, brazos al aire, punos de metal, hebilla de oro y el casco en la mano."""
    c = Atleta(); m = metal('se_metal', CROMO, [('raya', (30, 18, 34)), ('surco', (46, 40, 62)), ('filo', ROJA)], cromo=BANDAS); fl = metal('se_plata', CROMO, cromo=BANDAS); ro = metal('se_rojo', ROJA); t = Taller(rig, c, 'se', m, .0024); _piernas(t, m, fl, c); _cinto(t, c)
    def r_peto(p): a = ang(p); x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; bajo = np.interp(a, [0, .30, .9, 1.5, 3.15], [1.100, 1.108, 1.135, 1.150, 1.150]); v_ = np.where(y < .02, (z - 1.262) * .60 - x, .064 - np.hypot(x, y - .012) - np.clip(1.385 - z, 0, 9) * 1.2); return np.maximum(np.maximum((bajo - z) * .9, v_ * .85), (x - np.interp(z, [1.10, 1.22, 1.30, 1.40], [.170, .146, .134, .126])) * .9)
    su = lambda v: np.max([.0032 - np.abs(v[:, 2] - z0 - .16 * np.abs(v[:, 0])) for z0 in (1.142, 1.180)] + [.0032 - np.abs(v[:, 2] - 1.222 + .30 * np.abs(np.abs(v[:, 0]) - .070) - .02), .0030 - np.abs(v[:, 0]) - 9 * (v[:, 2] > 1.25)], 0) - 9 * (v[:, 1] > -.02)
    t.placa('peto', c.torso, r_peto, ((-.20, -.15, 1.08), (.20, .15, 1.43)), ['pecho', 'torso'], h=.0030, g=.014, borde=.013, alto=.005, marcas=dict(surco=su)); t.suelta('gema', lambda p: ell(p, (0, -.116, 1.236), (.013, .010, .022)), ((-.02, -.14, 1.20), (.02, -.09, 1.27)), {'pecho': 1}, metal('se_gema', ROJA, cast=False, brillo=(.8, .3)), .0018, th=.0020)
    S1 = _hombrera([(.098, .012, 1.412), (.175, .012, 1.462), (.262, .012, 1.440), (.318, .012, 1.355)], [.066, .104, .118, .108], [.050, .095, .110, .090], (.012, -.012), 1.35); manto(t, 'hombro', S1, {'pecho': .25, 'hombro.*': .35, 'brazo.*': .40}, m, .010, .021, .0085, (), True, 80, 70)
    _brazal(t, m, (.054, .037), .40, dict(surco=lambda v: np.max([.0026 - np.abs(tr(v, EL, WR) - x - .10 * np.abs((v - EL) @ F_ACROSS) / .05) * .27 for x in (.38, .72)], 0)))
    DO = metal('se_oro', DORADO, [('surco', (40, 22, 20))]); em = lambda v: np.max([.0032 - np.abs(np.hypot(np.abs(v[:, 0]) - .013, (v[:, 2] - .958)) - .010), .0030 - np.abs(v[:, 0]) - 9 * (np.abs(v[:, 2] - .950) > .018), .0024 - np.abs(np.hypot(v[:, 0] / 1.22, v[:, 2] - .953) - .030)], 0); t.suelta('hebilla', lambda p: ell(p, (0, -.116, .953), (.048, .014, .040)), ((-.06, -.14, .90), (.06, -.09, 1.01)), {'cadera': 1}, DO, .0022, th=.0024, marcas=dict(surco=em))
    CO = {'cadera': .65, 'muslo.*': .35}
    for n, C_, W_, l, f in (('cad_f', [(.062, -.100, .945), (.082, -.128, .860), (.092, -.134, .765)], [.088, .108, .001], [(1, .30, 0), (1, .35, 0)], (0, -1, 0)), ('cad_l', [(.128, -.004, .950), (.168, -.006, .840), (.186, -.008, .700)], [.150, .190, .001], [(.12, 1, 0), (.12, 1, 0)], (1, 0, 0)), ('cad_t', [(.066, .104, .945), (.086, .134, .860), (.096, .142, .770)], [.110, .125, .001], [(1, -.3, 0), (1, -.35, 0)], (0, 1, 0))): manto(t, n, tira(C_, W_, l, .12, f), CO, m, .010, .011, .004, (), True, 44, 60)
    casco_pegaso(rig, t)


def casco_pegaso(rig, t):
    """El casco-cabeza de caballo, bajo su brazo derecho."""
    m = metal('se_casco', CROMO, [('surco', (40, 34, 56)), ('filo', ROJA)], cromo=BANDAS); O = A3(-.365, -.275, 1.205); G = np.array(Matrix.Rotation(math.radians(-46), 3, 'Z')) @ np.array(Matrix.Rotation(math.radians(8), 3, 'X')); W = {'cadera': .3, 'torso': .7}; lo = lambda p: (p - O) @ G; al = lambda *q: tuple(O + G @ A3(*q)); an = len(t.obs)
    def f(p): q = lo(p); d = smin(ell(q, (0, .025, .010), (.088, .105, .095)), cap(q, (0, -.050, .020), (0, -.170, -.045), .058, .034), .04); d = smax(d, -ell(q, (0, .030, -.085), (.066, .085, .090)), .008); return smax(d, -.095 - q[..., 2], .006)
    def su(v): q = lo(v); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; return np.max([.0030 - np.abs(y + .075 + .5 * z), .009 - np.hypot(y + .075, (z - .022) * 1.9) - 9 * (x < .02), .006 - np.hypot(y + .185, z + .035) - 9 * (x < .010)], 0)
    t.suelta('yelmo', f, tuple(np.array([O - .26, O + .26])), W, m, .0040, marcas=dict(surco=su, filo=lambda v: .009 - np.abs(lo(v)[:, 2] + .078)))
    aleta(t, 'crin', [(al(0, -.030, .085), None), (al(0, .110, .050), al(0, .150, .110)), (al(0, .190, .165), al(0, .040, .180))], .009, W, metal('se_oro', DORADO, [('surco', (40, 22, 20))])); [aleta(t, f'oreja{i}', [(al(s * .050, .010, .080), None), (al(s * .072, .055, .055), al(s * .100, .060, .110)), (al(s * .075, .055, .165), al(s * .050, .020, .130))], .007, W, m) for i, s in enumerate((-1, 1))]
    for o in t.obs[an:]: o['yelmo'] = 1


ALTIVO = dict(dirs=D(brazo_L=(.46, .06, -1), brazo_R=(-.46, .06, -1), antebrazo_L=(.24, -.26, -1), antebrazo_R=(-.24, -.26, -1), mano_L=(.06, -.2, -1), mano_R=(-.06, -.2, -1), muslo_L=(.12, -.03, -1), muslo_R=(-.12, .02, -1), pierna_L=(.06, .04, -1), pierna_R=(-.06, .05, -1)), curl=(.35, .35))
SEIYA = dict(ALTIVO, curl=(1, 1))
PUNO = dict(dirs=D(brazo_L=(.95, -.20, -.12), brazo_R=(-.55, .10, -.88), antebrazo_L=(.10, -.30, 1), antebrazo_R=(-.22, -.95, -.02), mano_L=(-.05, -.12, 1), mano_R=(.10, -.98, .05), muslo_L=(.20, -.05, -1), muslo_R=(-.18, .04, -1), pierna_L=(.10, .06, -1), pierna_R=(-.10, .08, -1)), curl=(1, .45))
RODILLAS = dict(dirs=D(muslo_L=(.42, -.86, -.28), muslo_R=(-.42, -.86, -.28), pierna_L=(.02, 1, -.10), pierna_R=(-.02, 1, -.10), pie_L=(0, 1, -.25), pie_R=(0, 1, -.25), brazo_L=(.34, -.10, -1), brazo_R=(-.34, -.10, -1), antebrazo_L=(.04, -.16, -1), antebrazo_R=(-.04, -.16, -1), mano_L=(.2, -.9, -.35), mano_R=(-.2, -.9, -.35)), rot={'torso': ((1, 0, 0), 24), 'pecho': ((1, 0, 0), 16), 'cabeza': ((1, 0, 0), -30)}, root=(0, 0, -.665), curl=(.15, .15))
PROVIDENCIA = dict(dirs=D(brazo_L=(1, -.18, .12), brazo_R=(-1, -.18, .12), antebrazo_L=(.75, -.45, .62), antebrazo_R=(-.75, -.45, .62), mano_L=(.4, -.5, .8), mano_R=(-.4, -.5, .8), muslo_L=(.20, -.03, -1), muslo_R=(-.20, .02, -1), pierna_L=(.10, .04, -1), pierna_R=(-.10, .05, -1)), curl=(.12, .12))
METEORO = dict(dirs=D(brazo_L=(.45, .55, -.55), brazo_R=(-.10, -1, .06), antebrazo_L=(.10, -.75, .35), antebrazo_R=(.05, -1, .05), mano_L=(0, -.8, .4), mano_R=(0, -1, .02), muslo_L=(.18, .42, -1), muslo_R=(-.14, -.62, -1), pierna_L=(.10, .55, -1), pierna_R=(-.06, .18, -1)), curl=(1, 1))
POSES = dict(puno=(PUNO, 'sonrisa', -18, -4), rodillas=(RODILLAS, 'dolor', 10, 2), providencia=(PROVIDENCIA, 'furia', -14, -6), meteoro=(METEORO, 'grito', 40, 2))
C = {'caido': (.60, 1.62, 1.0), 'thanatos': (1.36, 3.10, 1.0), 'seiya': (.90, 1.98, .66)}
TOMAS = {'frente': (0, 0), 'tres': (36, 3), 'lado': (90, 0), 'atras': (180, 0), 'atras3': (214, 4)}

if __name__ == '__main__':
    out, quien = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None); os.makedirs(out, exist_ok=True); tex = f'{out}/tex_{quien}_{a[0] if a else "x"}'
    bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); rig = armar(quien, tex, 'calma' if quien != 'seiya' else 'decidido'); print(quien, 'modelo', round(time.time() - t, 1), 's', flush=True); sc, cam = H.setup((R, R), 8); sc.cycles.use_light_tree = False; pose = ALTIVO if quien != 'seiya' else SEIYA
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
    for n in a:
        for o in rig.children: o.hide_render = bool(o.get('yelmo')) and n not in ('puno',)
        P.pose(rig, **(POSES[n][0] if n in POSES else pose)); e = POSES[n][1] if n in POSES else n[2:] if n.startswith('c_') else 'desden' if quien != 'seiya' else 'decidido'; f = f'{tex}/{quien[:2]}_{e}.png'; rostro(QUIEN[quien], e, f); bpy.data.materials[quien[:2] + '_cara'].node_tree.nodes['CARA'].image = bpy.data.images.load(f, check_existing=True); z, s, an = C[quien]; k = QUIEN[quien]['esc']
        az, el = POSES[n][2:] if n in POSES else TOMAS.get(n, ({'calma': -16, 'desden': 14, 'furia': -12, 'susto': 8, 'decidido': -18, 'sonrisa': 16, 'grito': -8, 'busto': -24}.get(n[2:], -20), -3)); luz_sigue(az)
        if n in TOMAS or n in POSES: H.shoot(sc, cam, az, el, z, s); sc.render.resolution_x = int(R * (an if n in TOMAS else 1))
        else: H.shoot(sc, cam, az, el, (1.44 if n == 'busto' else 1.60) * k, (.95 if n == 'busto' else .46) * k); sc.render.resolution_x = R
        sc.render.filepath = f'{os.path.abspath(out)}/{quien}_{n}.png'; bpy.ops.render.render(write_still=True)
    print(quien, 'listo', round(time.time() - t, 1), 's', flush=True)
    if blend: P.pose(rig, **pose); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
