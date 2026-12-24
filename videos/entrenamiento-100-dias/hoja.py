"""Renders de validacion del protagonista: python hoja.py SALIDA toma [toma...] [--res N]"""
import sys, os, math, time
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personaje as P

IDLE = dict(dirs={'brazo.L': (.40, .02, -1), 'brazo.R': (-.40, .02, -1), 'antebrazo.L': (.16, -.22, -1), 'antebrazo.R': (-.16, -.22, -1),
                  'mano.L': (.04, -.18, -1), 'mano.R': (-.04, -.18, -1)}, curl=(.35, .35))
TPOSE = dict(dirs={'brazo.L': (1, .05, .10), 'antebrazo.L': (1, -.10, .16), 'mano.L': (1, -.1, 0), 'brazo.R': (-1, .05, -.02), 'antebrazo.R': (-1, -.12, -.10), 'mano.R': (-1, -.1, -.1)},
             rot={'cabeza': ((0, 1, 0), 6), 'pecho': ((0, 1, 0), -4)}, curl=(.05, .05))
RUN = dict(dirs={'brazo.L': (.25, .75, -.75), 'antebrazo.L': (.05, -.75, -.45), 'mano.L': (0, -1, -.2), 'brazo.R': (-.25, -.65, -.75), 'antebrazo.R': (.15, -.70, .70), 'mano.R': (.1, -.5, .8),
                 'muslo.L': (.04, -.90, -.55), 'pierna.L': (0, .30, -1), 'pie.L': (0, -1, -.05), 'muslo.R': (-.04, .45, -1), 'pierna.R': (0, 1, -.35), 'pie.R': (0, -.2, -1)},
           rot={'pecho': ((1, 0, 0), 8)}, curl=(1, 1), root=(0, 0, -.02), root_rot=((1, 0, 0), 10))
FLEX = dict(dirs={'brazo.L': (1, -.10, .12), 'antebrazo.L': (-.12, -.10, 1), 'mano.L': (-.35, -.1, .8), 'brazo.R': (-.55, .30, -.85), 'antebrazo.R': (.75, -.55, -.10), 'mano.R': (.8, -.5, -.2),
                  'muslo.L': (.20, -.05, -1), 'pierna.L': (.10, .05, -1), 'muslo.R': (-.20, 0, -1), 'pierna.R': (-.10, .05, -1)}, curl=(1, 1), root=(0, 0, -.012))
# toma: camara (azimut, altura, objetivo z, escala), pose, cara
SHOTS = {
    'frente': ((0, 0, .92, 2.02), IDLE, 'chill'), 'tres': ((38, 4, .92, 2.02), IDLE, 'chill'), 'lado': ((90, 0, .92, 2.02), IDLE, 'chill'), 'atras': ((180, 0, .92, 2.02), IDLE, 'chill'),
    'brazos': ((-22, -3, .95, 2.10), TPOSE, 'feliz'), 'correr': ((58, 2, .95, 2.05), RUN, 'decidido'), 'flex': ((-14, -5, .95, 2.05), FLEX, 'decidido'),
    **{f'c_{e}': ((a, -4, 1.60, .56), IDLE, e) for e, a in dict(chill=-14, decidido=12, dolor=-10, susto=8, feliz=-12, cansado=14).items()},
    'c_mano1': ((0, 0, 1.68, .30, .42), FLEX, 'decidido'), 'c_mano2': ((180, 0, 1.68, .30, .42), FLEX, 'decidido'), 'c_mano3': ((0, 0, .80, .35, .34), IDLE, 'chill'), 'c_frente': ((0, -2, 1.60, .56), IDLE, 'chill'),
    'retrato': ((-24, -6, 1.50, .82), IDLE, 'chill'),
}


def setup(res, samples=12):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 24; sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
    sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); sc.camera = cam
    return sc, cam


def shoot(sc, cam, az, el, z, scale, x=0):
    lens = 70; cam.data.lens = lens; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
    d = scale / 2 / math.tan(math.atan(12 / lens)); a, e = math.radians(az), math.radians(el); t = Vector((x, 0, z))
    cam.location = t + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()


if __name__ == '__main__':
    out = sys.argv[1]; H = 900; a = sys.argv[2:]
    if '--res' in a: i = a.index('--res'); H = int(a[i + 1]); del a[i:i + 2]
    blend = None
    if '--blend' in a: i = a.index('--blend'); blend = a[i + 1]; del a[i:i + 2]
    os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
    t = time.time(); rig = P.build(tex=out); print('modelo', round(time.time() - t, 1), 's', flush=True); sc, cam = setup((H, H))
    for n in a:
        c, p, e = SHOTS[n]; t = time.time(); P.pose(rig, **p); P.set_face(e, out); shoot(sc, cam, *c)
        r = H if n.startswith('c_') or n in ('retrato', 'brazos', 'correr', 'flex') else int(H * .62)
        sc.render.resolution_x = r; sc.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True); print(n, round(time.time() - t, 1), 's', flush=True)
    if blend:
        P.pose(rig, **IDLE); P.set_face('chill', out); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
