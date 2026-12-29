"""Gancho animado: python apertura.py SALIDA plano... [--res ALTO] [--de N] [--a N] [--paso N] [--muestras N] [--hilos N] [--sigue]
a1 el gigante, a2 apaga una estrella, a3 sin armadura, a4 en chanclas, a5 baja la mano, a6 el dedo, a7 la sala. 15 dibujos por segundo; union.py lo une a 30."""
from mundo import *
import time

PLANOS = dict(a1=(0, 1.6), a2=(1.6, 2.8667), a3=(2.8667, 4.1333), a4=(4.1333, 5.3333), a5=(5.3333, 6.9333), a6=(6.9333, 8.9333), a7=(8.9333, 14.2))
CD = dict(cola1=(0, 1, -.25), cola2=(0, 1, .02)); con_ = lambda b, **k: {**b, **k, 'dirs': {**b['dirs'], **k.get('dirs', {})}}
PARADO = dict(dirs={**D(brazo_L=(.50, .06, -1), brazo_R=(-.50, .06, -1), antebrazo_L=(.22, -.22, -1), antebrazo_R=(-.22, -.22, -1), mano_L=(.05, -.2, -1), mano_R=(-.05, -.2, -1), muslo_L=(.18, -.02, -1), muslo_R=(-.18, -.02, -1), pierna_L=(.06, .04, -1), pierna_R=(-.06, .04, -1)), **CD}, rot={'cabeza': ((1, 0, 0), -14)}, curl=(1, 1))
PELEA = con_(PARADO, dirs=D(brazo_L=(.42, -.55, -.75), brazo_R=(-.60, .10, -.70), antebrazo_L=(-.10, -.75, .75), antebrazo_R=(.12, -.80, .62), mano_L=(-.1, -.6, .8), mano_R=(.1, -.6, .8), muslo_L=(.24, -.42, -1), muslo_R=(-.26, .26, -1), pierna_L=(.06, .22, -1), pierna_R=(-.10, .38, -1)))
CUBRE = con_(PARADO, dirs=D(brazo_L=(.75, -.42, -.10), brazo_R=(-.75, -.42, -.10), antebrazo_L=(-.05, -.55, .85), antebrazo_R=(.05, -.55, .85), mano_L=(-.1, -.2, 1), mano_R=(.1, -.2, 1), muslo_L=(.30, -.55, -.85), muslo_R=(-.30, -.50, -.85), pierna_L=(.02, .55, -.85), pierna_R=(-.02, .50, -.85)), rot={'cabeza': ((1, 0, 0), -20), 'torso': ((1, 0, 0), -10)}, curl=(.1, .1))
ABIERTO = ((.42, -.25, -.90), (-.02, -.70, .30), (.10, -.65, .75), (.25, .30, .35, .2), (0, 0, 1))          # brazo abierto con la palma arriba
esp = lambda b: tuple((-v[0], v[1], v[2]) if len(v) == 3 else v for v in b); mzb = lambda a, b, k: tuple(mz(p, q, k) for p, q in zip(a, b))


class H_:
    """El protagonista: poses que se mezclan con los pies en el suelo."""
    def __init__(s, tipo, xy, g): s.r = trae(tipo); s.xy, s.g, s.c = xy, g, {}; [setattr(o, 'hide_render', True) for o in s.r.children if 'brazal' in o.name]
    def pon(s, a, b, k, cara_, sube=0.):
        for p in (a, b):
            if id(p) not in s.c: s.c[id(p)] = capta(s.r, p)
        mezcla(s.r, s.c[id(a)], s.c[id(b)], k); s.r.location = (*s.xy, 0); s.r.rotation_euler = (0, 0, rad(s.g)); bpy.context.view_layer.update(); W = s.r.matrix_world; z = min((W @ s.r.pose.bones[n].tail).z for n in ('pie.L', 'pie.R')); s.r.location.z = -z + .045 + sube; bpy.context.view_layer.update(); P.set_face(cara_, TEX_[0])
    def en(s, b, k=1.): b = s.r.pose.bones[b]; return s.r.matrix_world @ b.head.lerp(b.tail, k)
    def cola(s, t, a=8): gira(s.r, 'cola1', (0, 0, 1), a * sen(t * 5))


TEX_ = ['']; polvo = lambda n, col, r, sem: nube(n, col, r, sem, .7)
def al_aire(n=26):
    m = luz('mota', (238, 236, 255)); return [bola(f'mota{i}', (0, 0, 0), .009 + .006 * (i % 3), m, n=8) for i in range(n)]
def vuela(B, t, c, r=(3, 4, 3), v=(.5, 0, .35)):
    g = np.random.default_rng(8)
    for o in B: q = g.uniform(size=3); o.location = tuple(c[j] + r[j] * (((q[j] + t * v[j] / r[j] * (.6 + q[2])) % 1) - .5) for j in range(3))


# ---------- a1: un humano y un gigante ----------
def a1(cam, d):
    desierto(1, lambda x, y: abs(x) < .8 and y < 1.5); h = H_('combate', (-.10, 0), 180); o = Ocaso((0, 13.5, .2)); V = vivas([((-3.4, 14, 13.4), .55), ((3.7, 15, 14.6), .62), ((-4.3, 16, 9.4), .45), ((4.6, 15, 9.0), .40), ((1.6, 16, 17.2), .50)]); B = al_aire()
    def f(t):
        k = sua(t, 0, d); q = esp(ABIERTO); h.pon(PARADO, PELEA, sua(t, .5, 1.1), 'decidido'); h.cola(t); o.pose(t + 1, ABIERTO, mzb(q, ((-.42, -.25, -.55), (.10, -.40, .90), (.1, -.3, 1), (.2, .2, .3, .2), (.2, -1, .1)), k), mira=(0, 0, 1)); vuela(B, t, (0, 1, 1.4))
        for i, v in enumerate(V): pon_viva(v, v[0].location if t else v[0].location.copy(), 1, t, i)
        z = sale(t, 0, d, 2); camara(cam, mz((.75, -3.3, .62), (.45, -4.7, .50), z), mz((.05, 5, 3.35), (.05, 6, 3.7), z), 25, -3 + 3 * z)
    return f


# ---------- a2: apaga una estrella ----------
def a2(cam, d):
    desierto(2); o = Ocaso((0, 13.5, .2)); L = [((-1.4, 17, 13.2), .50), ((3.2, 18, 12.6), .55), ((2.6, 17, 8.4), .40), ((-5.6, 18, 10.6), .45), ((.6, 19, 15.6), .42)]; V = vivas(L + [((0, 0, 0), .62)]); N = nube(9, (120, 112, 176), .5, 4, .8); CIERRA = 2.05 - 1.6
    A = ((-.30, -.80, -.15), (.05, -.45, .95), (.12, -.30, 1), (.25, .30, .35, .25), (.35, -1, .1))
    def f(t):
        k = entra(t, CIERRA - .12, CIERRA, 2); b = (*A[:3], mz((.22, .26, .32, .15), (1, 1, 1, .95), k), A[4]); o.pose(t + 2.6, ABIERTO, b, mira=(-3, -6, 9), ojo=(.0 if t < CIERRA + .18 else 1.2 * max(0, sen(pi * c01((t - CIERRA - .18) / .45))), 0)); w = Vector(o.P['palmaR'].matrix_world.translation); c = w + Vector((.35, -.75, 1.45)); pon_viva(V[-1], tuple(c), 1.25 * (1 - .15 * abs(sen(t * 20))) if t < CIERRA else 0, t, 0)
        for i, v in enumerate(V[:-1]): a = CIERRA + .10 + .085 * i; pon_viva(v, v[0].location.copy(), 1.6 if a - .06 < t < a else 0 if t >= a else 1, t, i)
        s = t - CIERRA; sopla(N, s, tuple(c), 1.7, .55, 4); z = sua(t, 0, d); r = .10 * exp_(s) ; m_ = c.lerp(o.cab, .30); camara(cam, mz((-3.6, 1.0, 7.4), (-3.8, 2.4, 7.8), z), tuple(m_ + Vector((0, 0, r * cos(t * 90) - .2))), 32, 5 - 4 * z)
    return f


exp_ = lambda s, v=8: math.exp(-max(0, s) * v) * (s >= 0)


# ---------- a3: sin armadura ----------
def a3(cam, d):
    desierto(3, lambda x, y: abs(x) < 1 and y < 1); h = H_('combate', (0, 0), 8); B = al_aire(30); som = lona('sombra_o', Image.new('RGBA', (8, 8), (30, 22, 84, 255)), (0, 0, 0), 1, 1, a=.0)
    def f(t):
        k = sua(t, .42, .62); h.pon(PELEA, PARADO, k, 'decidido' if t < .50 else 'susto'); h.cola(t, 10); tr = .006 * sen(t * 60) * k; h.r.location.x += tr; bpy.context.view_layer.update(); vuela(B, t, (0, .4, 1.2), (3, 2.4, 2.6), (1.6, 0, .4)); c = h.en('pecho', .4); z = sua(t, 0, d); camara(cam, mz((-.95, -2.7, .95), (-.55, -2.35, 1.10), z), tuple(Vector((.0, 0, 1.12)) + Vector((0, 0, .05 * z))), 34, -5 + 4 * z)
    return f


# ---------- a4: y en chanclas ----------
def a4(cam, d):
    desierto(4, lambda x, y: abs(x) < .7 and y < .8); h = H_('combate', (0, 0), -16); N = nube(9, (214, 214, 246), .045, 6, .7); st = [o for o in h.r.children if o.name.startswith(('suela.L', 'tira.L'))]; POP = .52; cc = []
    LEV = con_(PARADO, dirs=D(muslo_L=(.20, -.55, -.95), pierna_L=(.06, .10, -1), pie_L=(.12, -1, .28)))
    def f(t):
        k = rebote(t, .05, .30, .8) * (1 - .15 * sua(t, POP, POP + .3)); h.pon(PARADO, LEV, k, 'susto'); s = t - POP
        if s >= 0:
            if not cc:
                dg = bpy.context.evaluated_depsgraph_get(); cc.append(h.en('pie.L', .6).copy())
                for o in st: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); w = o.matrix_world.copy(); me.transform(w); q = bpy.data.objects.new('suelta_' + o.name, me); bpy.context.collection.objects.link(q); o.hide_render = True; cc.append(q)
            p0 = cc[0]; T1 = .36; y = min(s, T1); z = max(.03, p0.z + 1.5 * y - 4.9 * y * y * 1.25); ce = Vector((p0.x - .24 * y / T1, p0.y + .10 * y / T1, z)); g = rad(180 * c01(s / T1))
            for q in cc[1:]: q.matrix_world = Matrix.Translation(ce) @ Matrix.Rotation(g, 4, (.2, 1, 0)) @ Matrix.Translation(-p0)
            sopla(N, s - T1, (ce.x, ce.y + .08, .0), .16, .40, 6)
        else: sopla(N, -1, (0, 0, 0))
        z = sua(t, 0, d); camara(cam, mz((-.38, -1.42, .28), (-.26, -1.28, .24), z), mz((.10, 0, .16), (.10, -.05, .15), z), 32, 6 - 6 * z)
    return f


# ---------- a5: Ocaso baja la mano ----------
DEDO = ((-.10, -.92, -.30), (.42, -.86, -.32), (.22, -.86, -.42), (.0, 1, 1, .9), (0, -.6, -1))
def a5(cam, d):
    desierto(5, lambda x, y: abs(x) < .8 and y < 1.5); h = H_('combate', (.35, 0), 180); o = Ocaso((0, 11.0, .2)); B = al_aire(); A0 = ((-.35, -.35, .10), (-.05, -.35, .95), (-.1, -.3, 1), (.8, 1, 1, .8), (.2, -1, .1))
    def f(t):
        h.pon(PELEA, CUBRE, sua(t, .75, 1.2), 'susto'); h.cola(t); k = sua(t, .05, 1.35)**.9; o.pose(t + 4, ABIERTO, mzb(A0, DEDO, k), cabeza=(0, -.35 * k, -.25 * k), mira=(.35, 0, 1)); vuela(B, t, (0, 1, 1.4)); z = sua(t, 0, d); camara(cam, mz((1.5, -3.6, .60), (1.35, -3.0, .52), z), mz((-.2, 5, 4.3), (-.15, 5, 3.3), z), 26, 6 - 5 * z)
    return f


# ---------- a6: el dedo ----------
def a6(cam, d):
    desierto(6, lambda x, y: abs(x) < 1.2 and y < 1.5); h = H_('combate', (.22, 0), -42); m = piedra(2.6, 'oca_dedo'); N = nube(12, (196, 194, 240), .22, 7, .8); B = al_aire(); PARA = .62
    F_ = [roca('dg0', (0, 0, 1.0), (.30, .28, 1.05), m, 71, 26, .02, .04, base=False), roca('dg1', (0, 0, 2.9), (.40, .37, 1.05), m, 72, 26, .02, .04, base=False), roca('dg2', (0, 0, 5.0), (.50, .45, 1.2), m, 73, 26, .02, .04, base=False)]; punta = halo('punta', (0, 0, 0), .55, (255, 206, 110), .8); di = Vector((-.62, .10, .78)).normalized(); Q = Vector((0, 0, 1)).rotation_difference(di).to_matrix().to_4x4(); hal = halo('fondo_h', (-5.2, 17, 8.2), 7.5, (255, 190, 110), .45)
    def f(t):
        k = sale(t, 0, PARA, 2.4); s = t - PARA; h.pon(PELEA, CUBRE, sua(t, .18, .5), 'susto'); h.r.location.x += .008 * sen(t * 66) * (t > .5); bpy.context.view_layer.update(); c = h.en('cabeza', .9); q = Vector(mz(c + Vector((-1.9, .1, 2.6)), c + Vector((-.30, -.10, .24)), k)) + Vector((0, 0, .018 * sen(t * 3)))
        for i, o in enumerate(F_): o.matrix_world = Matrix.Translation(q + di * .06 * i * (1 + .4 * sen(t * 4 + i))) @ Q
        punta.location = q + Vector((-.02, .55, .05)); punta.scale = (.5 + .5 * k + .08 * sen(t * 11),) * 3; sopla(N, s, (.1, .1, .02), 1.7, .7, 7); vuela(B, t, (0, .4, 1.2), v=(1.2, 0, .3)); z = sua(t, 0, d); r = .05 * exp_(s); camara(cam, mz((-.10, -4.1, .75), (-.05, -3.1, .92), z), mz((-.10, 0, 1.55), (.02, 0, 1.38 + r * cos(t * 90)), z), 34, -5 + 5 * z)
    return f


# ---------- a7: tres anos antes ----------
SENT = {**E.SENTADO, 'dirs': {**CD, **E.SENTADO['dirs'], **D(brazo_R=(-.42, -.45, -.85), antebrazo_R=(-.05, -1, -.25), mano_R=(0, -1, -.1), brazo_L=(.55, -.35, -.80), antebrazo_L=(-.15, -.95, -.25), mano_L=(-.3, -.9, -.2))}, 'curl': (.6, .9)}
SENT['dirs'].update(cola1=(.9, .3, .15), cola2=(1, .1, .3)); ALZA = {**SENT, 'dirs': {**SENT['dirs'], **D(brazo_R=(-.55, -.50, -.45), antebrazo_R=(.05, -.45, .95), mano_R=(.1, -.2, 1))}, 'rot': {'cabeza': [((0, 0, 1), -12), ((1, 0, 0), 4)], 'torso': ((1, 0, 0), -4)}}; CAIDO_ = {**SENT, 'rot': {'cabeza': ((1, 0, 0), -24), 'torso': ((1, 0, 0), -8)}, 'curl': (.2, .1)}
def a7(cam, d):
    sala(); r = trae('civil'); [setattr(o, 'hide_render', False) for o in r.children]; r.location = (-.42, .40, .06); r.rotation_euler = (0, 0, rad(8)); K = {i: capta(r, p) for i, p in enumerate((SENT, ALZA, CAIDO_))}; m = M('ctl', (52, 54, 70)); mb = M('ctl_b', (236, 240, 250), tono=False); mr = M('ctl_r', (236, 74, 72), tono=False)
    pz_ = [caja('control', (0, 0, 0), (.075, .042, .26), m, .014)] + [caja(f'ctb{i}{j}', (-.02 + .02 * j, -.024, .02 - .03 * i), (.012, .008, .016), mb, .003, th=0) for i in range(4) for j in range(3)] + [caja('ctr', (.018, -.024, .095), (.018, .008, .018), mr, .003, th=0)]; ctl = bpy.data.objects.new('ctl', None); bpy.context.collection.objects.link(ctl); [setattr(o, 'parent', ctl) for o in pz_]; S.gotas(); Gt = sorted(obs('gota'), key=lambda o: o.name); g = np.random.default_rng(4); I = [(g.uniform(), g.uniform(-1, 1), g.uniform(.5, 1.3)) for _ in Gt]; TIRA = 12.42 + .55 - 8.9333; BOL = Vector((.50, -.95, .53)); pa = sorted(obs('pa'), key=lambda o: o.name); pa = [o for o in pa if o.name[2:].isdigit()]; v0 = [(g.uniform(-1, 1), g.uniform(-.8, .4), g.uniform(1.3, 2.6)) for _ in pa]; te = bpy.data.objects.get('tele'); ult = []
    def f(t):
        s = t - TIRA; k = .55 * sua(t, 1.35, 2.1) - .22 * sua(t, 2.15, 2.4) + .67 * sua(t, 2.45, 3.55) + .02 * sen(t * 55) * sua(t, 1.4, 2) * (s < 0)
        if s < 0: mezcla(r, K[0], K[1], max(0, k))
        else: mezcla(r, K[1], K[2], rebote(t, TIRA, TIRA + .28, 1))
        P.set_face('chill' if t < 1.30 else 'dolor' if s < 0 else 'cansado', TEX_[0]); bpy.context.view_layer.update(); B = r.pose.bones['mano.R']; W = r.matrix_world; ma_ = W @ B.tail; e = (W.to_3x3() @ (B.tail - B.head)).normalized()
        if s < 0: arr = Vector((.15, -.35, 1)).normalized().lerp(Vector((-.35, -.75, .60)).normalized(), 1 - c01(k * 1.6)).normalized(); ctl.matrix_world = Matrix.Translation(ma_ + arr * .07 + Vector((0, -.055, 0))) @ Vector((0, 0, 1)).rotation_difference(arr).to_matrix().to_4x4(); ult[:] = [ctl.matrix_world.translation.copy()]
        else: u = c01(s / .36); q = ult[0].lerp(BOL + Vector((0, 0, .10)), u); q.z += .22 * sen(pi * u); q.y -= .35 * sen(pi * u); ctl.matrix_world = Matrix.Translation(q) @ Matrix.Rotation(rad(560 * u + 14), 4, (.5, 1, .2))
        for o, (vx, vy, vz) in zip(pa, v0):
            y = s - .36; c = np.mean([v.co for v in o.data.vertices], 0) if 'c0' not in o else np.array(o['c0']); o['c0'] = [float(x) for x in c]
            if y > 0: z = c[2] + vz * y - 4.9 * y * y; o.location = (vx * y, vy * y, max(.03 - c[2] if abs(vx * y + c[0] - .62) > .4 else .40 - c[2], z - c[2]))
        for o, (f0, vx, vz) in zip(Gt, I): u = (f0 + t * 2.1) % 1; o.hide_render = not 1.6 < t < TIRA; h_ = W @ r.pose.bones['cabeza'].tail; o.location = h_ + Vector((vx * (.14 + .40 * u), -.25, .05 + vz * u * .4 - .9 * u * u)); o.scale = (.6,) * 3
        z1, z2 = sua(t, 1.15, 2.6), sua(t, TIRA - .02, TIRA + .32); camara(cam, mz(mz((.15, -5.3, 1.35), (-.55, -2.75, 1.10), z1), (.10, -4.9, 1.45), z2), mz(mz((-.02, .3, 1.42), (-.52, .1, 1.05), z1), (.10, .0, .84), z2), 34, 3 * sen(z1 * pi) + 0)
    return f


ARMA = {n: globals()[n] for n in PLANOS}

if __name__ == '__main__':
    out = sys.argv[1]; a = sys.argv[2:]; v = {}
    for k, q in dict(res=1920, de=0, a=9999, paso=1, muestras=8, hilos=1).items():
        if '--' + k in a: i = a.index('--' + k); q = int(a[i + 1]); del a[i:i + 2]
        v[k] = q
    sg = '--sigue' in a; a = [x for x in a if x != '--sigue']
    for n in a:
        t0 = time.time(); caras = os.path.abspath(f'{out}/caras_{n}'); os.makedirs(caras, exist_ok=True); TEX_[0] = caras; u0, u1 = PLANOS[n]; total = round((u1 - u0) * FPS); caja_ = []
        def arma(act): caja_.append(ARMA[n](bpy.data.objects['cam'] if 'cam' in bpy.data.objects else bpy.context.scene.camera, u1 - u0)); return (0, -5, 1), (0, 0, 1), 34
        sc, cam = E.monta(arma, caras); sc.render.resolution_x, sc.render.resolution_y = v['res'] * 9 // 16, v['res']; sc.cycles.samples = v['muestras']; sc.render.threads_mode = 'FIXED'; sc.render.threads = v['hilos']; sc.cycles.use_light_tree = False; sc.render.use_persistent_data = False
        for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
        for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers if n != 'a4' or m.type != 'ARMATURE']
        t1 = time.time(); c = 0
        for i in range(min(v['a'], total)):
            ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png'); caja_[0](i / FPS)
            if i < v['de'] or (i - v['de']) % v['paso'] or (os.path.exists(ruta) and sg): continue
            sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta); c += 1
        print(n, c, 'de', total, 'arma', round(t1 - t0, 1), 's; total', round(time.time() - t0, 1), 's', flush=True)
