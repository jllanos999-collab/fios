"""Dibuja planos: cada modulo define funciones plano(cam, d, q) que devuelven f(t); q(linea, palabra) da el segundo del plano en que se dice."""
import time
from figuras import *
import tiempos as TI


def corre(mod, planos=None):
    """python cuerpo_N.py SALIDA plano... [--res ALTO] [--de N] [--a N] [--paso N] [--en 'N,N'] [--muestras N] [--hilos N] [--sigue]"""
    PL = planos or TI.PLANOS; out = sys.argv[1]; a = sys.argv[2:]; v = {}; en = None
    if '--en' in a: i = a.index('--en'); en = [float(x) for x in a[i + 1].split(',')]; del a[i:i + 2]
    for k, q in dict(res=1600, de=0, a=9999, paso=1, muestras=6, hilos=1).items():
        if '--' + k in a: i = a.index('--' + k); q = int(a[i + 1]); del a[i:i + 2]
        v[k] = q
    sg = '--sigue' in a; a = [x for x in a if x != '--sigue']
    for n in a:
        t0 = time.time(); caras = os.path.abspath(f'{out}/caras_{n}'); os.makedirs(caras, exist_ok=True); TEX_[0] = caras; TODOS.clear(); u0, u1 = PL[n]; total = round((u1 - u0) * FPS); C_ = []
        def arma(act): C_.append(getattr(mod, n)(bpy.context.scene.camera, u1 - u0, lambda k, p=None, **q: TI.cu(k, p, **q) - u0)); return (0, -5, 1), (0, 0, 1), 34
        sc, cam = E.monta(arma, caras); sc.render.resolution_x, sc.render.resolution_y = v['res'] * 9 // 16, v['res']; sc.cycles.samples = v['muestras']; sc.render.threads_mode = 'FIXED'; sc.render.threads = v['hilos']; sc.cycles.use_light_tree = False; sc.render.use_persistent_data = False
        for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
        for o in bpy.data.objects: [setattr(m, 'show_viewport', False) for m in o.modifiers if not o.get('mide') or m.type != 'ARMATURE']
        t1 = time.time(); c = 0; pide = {min(total - 1, round(x * (total - 1))) for x in en} if en else None
        for i in range(min(v['a'], total)):
            ruta = os.path.abspath(f'{out}/{n}_{i:03d}.png')
            if pide is not None and i > max(pide): break
            C_[0](i / FPS)
            if (pide is not None and i not in pide) or i < v['de'] or (i - v['de']) % v['paso'] or (os.path.exists(ruta) and sg): continue
            sc.render.filepath = ruta + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(ruta + '.tmp.png', ruta); c += 1
        print(n, c, 'de', total, 'arma', round(t1 - t0, 1), 's; total', round(time.time() - t0, 1), 's', flush=True)
