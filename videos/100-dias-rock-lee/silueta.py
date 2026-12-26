"""Lee de frente y recortado, para los planos dibujados: python silueta.py CARPETA_CARAS entrega/silueta.png"""
import sys
from base import *
TMP, SAL = sys.argv[1:3]
def lee_(act): S.ambiente((255, 255, 255), 90, 200); S.lee((0, 0), 0, con(L.QUIETO, D(brazo_L=(.55, -.05, -.85), antebrazo_L=(.40, -.20, -.90), brazo_R=(-.55, -.05, -.85), antebrazo_R=(-.40, -.20, -.90), muslo_L=(.22, -.03, -1), muslo_R=(-.22, -.03, -1))), 'firme'); return (0, -6.2, .86), (0, 0, .86), 34
sc, cam = S.monta(lee_, TMP); sin_luces(sc); sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.cycles.samples = 8; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = os.path.abspath(SAL); sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
from bpy_extras.object_utils import world_to_camera_view as w2c
r = S.EXTRA[0]; bpy.context.view_layer.update()
for b in ('cabeza', 'cuello', 'pecho', 'torso', 'brazo.L', 'antebrazo.L', 'mano.L', 'muslo.L', 'pierna.L', 'pie.L'):
    if b in r.pose.bones: p = w2c(sc, cam, r.matrix_world @ r.pose.bones[b].head); print(b, round(p.x * 1080), round((1 - p.y) * 1920))
bpy.ops.render.render(write_still=True)
