"""El protagonista, de civil a caballero de oro: python tiburon.py SALIDA tipo toma... [--res N] [--blend ARCHIVO]
tipos: civil, aprendiz, bronce, oro, eliseos (sin armadura), totem, caja"""
import sys, os, math, time
from armadura import *
import hoja as H
from mathutils import Matrix, Vector

D = L.D; con = dict
FIRME = dict(dirs=D(brazo_L=(.62, .02, -1), brazo_R=(-.62, .02, -1), antebrazo_L=(.30, -.25, -1), antebrazo_R=(-.30, -.25, -1), mano_L=(.10, -.2, -1), mano_R=(-.10, -.2, -1), muslo_L=(.16, -.02, -1), muslo_R=(-.16, -.02, -1), pierna_L=(.08, .03, -1), pierna_R=(-.08, .03, -1)), curl=(.9, .9))
FIRME['dirs'].update(cola1=(0, 1, -.25), cola2=(0, 1, .02))
C = (0, 0, .96, 2.15); Ca = (0, 0, 1.06, 2.42)
TOMAS = {'frente': (C, FIRME, 'decidido'), 'tres': ((36, 3, *C[2:]), FIRME, 'decidido'), 'lado': ((90, 0, *C[2:]), FIRME, 'decidido'), 'atras': ((180, 0, *C[2:]), FIRME, 'decidido'), 'atras3': ((214, 4, *C[2:]), FIRME, 'decidido'), 'busto': ((-22, -4, 1.45, .95), FIRME, 'decidido')}
BUFF = dict(civil=0., aprendiz=.25, bronce=.45, oro=.9, eliseos=.9)
GUARDIA = dict(dirs=D(brazo_L=(.50, -.55, -.75), brazo_R=(-.75, .25, -.55), antebrazo_L=(-.10, -.85, .60), antebrazo_R=(.10, -.80, .35), mano_L=(-.1, -.7, .7), mano_R=(.1, -.8, .3), muslo_L=(.24, -.45, -1), muslo_R=(-.26, .30, -1), pierna_L=(.08, .22, -1), pierna_R=(-.12, .42, -1), cola1=(0, 1, .10), cola2=(0, 1, .25)), curl=(1, 1))
TOMAS.update(guardia=((28, 2, *C[2:]), GUARDIA, 'decidido'), susto=((-18, -2, 1.55, .72), FIRME, 'susto'), dolor=((16, -2, 1.55, .72), FIRME, 'dolor'), feliz=((-16, -2, 1.55, .72), FIRME, 'feliz'), cansado=((18, -2, 1.55, .72), FIRME, 'cansado'))


def crea(tipo, tex, expr='decidido'):
    if tipo in ('totem', 'caja'): return (totem if tipo == 'totem' else caja)(True), None
    rig = P.build(expr, BUFF[tipo], tex); t = None
    if tipo in ('bronce', 'oro'): t = tiburon(rig, tipo == 'oro', BUFF[tipo])
    if tipo == 'aprendiz': t = aprendiz(rig, BUFF[tipo])
    if tipo == 'eliseos': t = batalla(rig, BUFF[tipo])
    return rig, t


def luz_sigue(az):
    """En las vistas de espalda la luz sigue a la camara."""
    g = Matrix.Rotation(math.radians(az if 120 < az < 240 else 0), 3, 'Z'); e = Vector((.62, -.55, .10)).normalized()
    for m in bpy.data.materials:
        for q in m.node_tree.nodes if m.node_tree else ():
            for i in q.inputs:
                if i.type == 'VECTOR' and not i.is_linked and (i.name == 'Direction' or (q.type == 'VECT_MATH' and q.operation == 'DOT_PRODUCT')):
                    v = Vector(q.get('base') or i.default_value); q['base'] = list(v); i.default_value = g @ v
            if q.type == 'VECT_MATH' and q.operation == 'ADD' and not q.inputs[1].is_linked: v = Vector(q.get('base') or q.inputs[1].default_value); q['base'] = list(v); q.inputs[1].default_value = g @ v


if __name__ == '__main__':
    out, tipo = sys.argv[1:3]; a = sys.argv[3:]; op = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; R = int(op('--res', 900)); blend = op('--blend', None); os.makedirs(out, exist_ok=True); tex = f'{out}/tex_{tipo}_{a[0] if a else "x"}'
    bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); rig, _ = crea(tipo, tex); print(tipo, 'modelo', round(time.time() - t, 1), 's', flush=True); sc, cam = H.setup((R, R), 8); sc.cycles.use_light_tree = False
    for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
    if tipo in ('totem', 'caja'):
        H.shoot(sc, cam, *((-58, 6, .74, 1.95) if tipo == 'totem' else (-38, 16, .34, 1.12))); sc.render.filepath = f'{os.path.abspath(out)}/{tipo}.png'; bpy.ops.render.render(write_still=True); a = []
    for n in a:
        c, p, e = TOMAS[n]; P.pose(rig, **p); P.set_face(e, tex); luz_sigue(c[0]); H.shoot(sc, cam, *(Ca if tipo == 'oro' and c[2:] == C[2:] else c)[:0] or c); sc.render.resolution_x = int(R * (.95 if tipo == 'oro' else .68)) if c[2:] == C[2:] else R
        if tipo == 'oro' and c[2:] == C[2:]: H.shoot(sc, cam, *c[:2], *Ca[2:])
        sc.render.filepath = f'{os.path.abspath(out)}/{tipo}_{n}.png'; bpy.ops.render.render(write_still=True)
    print(tipo, 'listo', round(time.time() - t, 1), 's', flush=True)
    if blend: P.pose(rig, **FIRME); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True)
