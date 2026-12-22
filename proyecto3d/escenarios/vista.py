"""Vista previa:  python vista.py lugar carpeta [porcentaje] [cámaras...]   (la toma de mesa lleva objetos de ejemplo)"""
import bpy, sys, os
from mathutils import Vector
import utileria as u
n, d, p = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 38
EJ = dict(colmado="GASTO HORMIGA", azotea="METAS 2027", banco="AHORRO", supermercado="¿LO NECESITO?", guagua="AÚN EN CAMINO", playa="LIBERTAD", barberia="MI NEGOCIO", oficina="DÍA DE PAGO")
COL = dict(colmado="#E53935", azotea="#8E6CEF", banco="#1FA64A", supermercado="#F07C2A", guagua="#3E8EE8", playa="#26A69A", barberia="#1C7F86", oficina="#1FA64A")
bpy.ops.wm.open_mainfile(filepath=os.path.join(d, n + ".blend")); S = bpy.context.scene; S.render.resolution_percentage = p
m = bpy.data.objects["MESA"].location.copy()
u.mini_luo(m + Vector((-.07, 0, 0)), 1.2); [u.monedas(m + Vector((.05+i*.075, .02, 0)), k) for i, k in enumerate((3, 6, 10))]; u.etiqueta(EJ[n], .036, m + Vector((0, .04, .3)), COL[n])
for c in (sys.argv[4:] or ["luo", "mesa", "general"]):
    S.camera = bpy.data.objects["CAM_" + c]; S.render.filepath = os.path.join(d, f"{n}_{c}.png"); bpy.ops.render.render(write_still=True)
