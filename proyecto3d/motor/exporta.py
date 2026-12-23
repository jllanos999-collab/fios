"""Exporta un escenario de Blender para el motor rápido, con la luz ya calculada (Cycles).
python exporta.py lugar carpeta [resolución] [muestras]"""
import sys, os, time
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(AQ, "..", "escenarios"), os.path.join(AQ, "..")]
import numpy as np
import kit as K
from kit import *
def datos_mat(m):
    b = m.node_tree.nodes.get("Principled BSDF"); i = b.inputs
    return (*i["Base Color"].default_value[:3], i["Emission Strength"].default_value, i["Metallic"].default_value, i["Alpha"].default_value, i["Roughness"].default_value)
def unir(objs, nombre):
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
        base = {}
        for i, s in enumerate(o.material_slots):
            if s.material not in mats: mats.append(s.material)
            base[i] = mats.index(s.material)
        for p in me.polygons: p.material_index = base.get(p.material_index, 0)
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6); bmesh.ops.triangulate(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth = False
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); return o
def arreglos(o, uv=True):
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); li = np.empty(n*3, 'i4'); me.loop_triangles.foreach_get("loops", li); vi = np.empty(n*3, 'i4'); me.loop_triangles.foreach_get("vertices", vi)
    co = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get("co", co); p = co.reshape(-1, 3)[vi]; mi = np.empty(n, 'i4'); me.loop_triangles.foreach_get("material_index", mi)
    t = p.reshape(-1, 3, 3); nn = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); L = np.linalg.norm(nn, axis=1, keepdims=True); nn = nn/np.maximum(L, 1e-12)
    M = np.array([datos_mat(m) for m in me.materials], 'f4')[mi]; r = dict(p=p, n=np.repeat(nn, 3, 0).astype('f4'), m=np.repeat(M, 3, 0))
    if uv: u = np.empty(len(me.loops)*2, 'f4'); me.uv_layers["luz"].data.foreach_get("uv", u); r["uv"] = u.reshape(-1, 2)[li]
    return r
def limpiar(L, A):
    """Quita el grano: mediana 3x3 y promedio de vecinos parecidos, sin mezclar piezas vacías."""
    ok = L.sum(-1) > 1e-7; g = np.where(ok, L.mean(-1), np.nan); P = np.stack([np.roll(np.roll(g, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    import warnings; warnings.simplefilter("ignore"); md = np.nanmedian(P, 0); f = np.where(ok & (g > 1.6*md+1e-4), md/np.maximum(g, 1e-9), 1); L = L*np.nan_to_num(f, nan=1)[..., None]
    for paso in (1, 2):
        g = L.mean(-1); ac = np.zeros_like(L); w = np.zeros_like(g)
        for i in (-2, -1, 0, 1, 2):
            for j in (-2, -1, 0, 1, 2):
                q = np.roll(np.roll(L, i*paso, 0), j*paso, 1); h = q.mean(-1); k = np.exp(-(i*i+j*j)/5-((h-g)/(.22*(g+h)+.004))**2)*(h > 1e-7); ac += q*k[..., None]; w += k
        L = np.where(w[..., None] > 0, ac/np.maximum(w, 1e-9)[..., None], L)
    return L.astype('f4')
def hornear(nombre, carpeta, sondas, moviles=(), res=2048, spp=128, cielo_lut=True, lejos=60):
    """sondas: puntos donde estarán personajes u objetos móviles; moviles: grupos del Kit que se animan."""
    S = bpy.context.scene; t0 = time.time(); fuera = {o for g in moviles for o in bpy.data.objects if o.parent and o.parent.name == "G_"+g}
    todos = [o for o in bpy.data.objects if o.type == "MESH"]; sal = {}
    transp = lambda o: any(s.material and datos_mat(s.material)[5] < .999 for s in o.material_slots)
    fijos = [o for o in todos if o not in fuera and not transp(o)]; vidrio = [o for o in todos if o not in fuera and transp(o)]
    for g in moviles:
        L = [o for o in fuera if o.parent.name == "G_"+g]; j = unir(L, "mov_"+g); sal.update({f"mov_{g}_{k}": v for k, v in arreglos(j, False).items()}); bpy.data.objects.remove(j)
    if vidrio: j = unir(vidrio, "vid"); sal.update({f"vid_{k}": v for k, v in arreglos(j, False).items()}); bpy.data.objects.remove(j)
    j = unir(fijos, "fijo")
    for o in todos: bpy.data.objects.remove(o)
    # lo lejano ocupa menos textura: se encoge cada pieza según su distancia, solo para repartir la luz
    me = j.data; co = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get("co", co); orig = co.copy(); co = co.reshape(-1, 3); ed = np.empty(len(me.edges)*2, 'i4'); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); lab = np.arange(len(co))
    while True:
        l2 = lab.copy(); mn = np.minimum(lab[ed[:, 0]], lab[ed[:, 1]]); np.minimum.at(l2, ed[:, 0], mn); np.minimum.at(l2, ed[:, 1], mn); l2 = l2[l2]
        if (l2 == lab).all(): break
        lab = l2
    _, lab = np.unique(lab, return_inverse=True); nn_ = np.bincount(lab); cen = np.stack([np.bincount(lab, co[:, i])/nn_ for i in range(3)], 1); dist = np.linalg.norm(cen-np.array([.5, 0, 1]), axis=1); f = np.minimum(1, 7/np.maximum(dist, 1e-3))**1.2; me.vertices.foreach_set("co", (cen[lab]+(co-cen[lab])*f[lab, None]).astype('f4').ravel()); me.update()
    ar = sum(p.area for p in j.data.polygons); bpy.context.view_layer.objects.active = j; j.select_set(True); [j.data.uv_layers.remove(u) for u in list(j.data.uv_layers)]; j.data.uv_layers.new(name="luz"); j.data.uv_layers.active_index = 0
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=R(40), island_margin=1.6/res, margin_method='ADD', scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); me.vertices.foreach_set("co", orig); me.update()
    im = bpy.data.images.new("luz", res, res, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    for m in j.data.materials:
        nt = m.node_tree; nt.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; nt.nodes.active = tx
    metal = None; S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = spp; c.max_bounces = 5; c.diffuse_bounces = 4; c.use_adaptive_sampling = False; c.sample_clamp_indirect = 2; c.sample_clamp_direct = 30; c.caustics_reflective = c.caustics_refractive = False
    uvt = time.time()-t0; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=3, use_clear=True)
    px = np.empty(res*res*4, 'f4'); im.pixels.foreach_get(px); luz = limpiar(px.reshape(res, res, 4)[..., :3], px.reshape(res, res, 4)[..., 3]); th = time.time()-t0
    # sondas: esfera pequeña en cada punto -> armónicos esféricos
    sh = []; c.samples = 400; wm = bpy.data.materials.new("sonda"); wm.use_nodes = True; wm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1)
    for q in sondas:
        me = bpy.data.meshes.new("s"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.06); bm.to_mesh(me); bm.free(); [setattr(f, "use_smooth", True) for f in me.polygons]; o = bpy.data.objects.new("s", me); S.collection.objects.link(o); o.location = q; me.materials.append(wm)
        at = me.color_attributes.new("c", 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = at; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS'); col = np.empty(len(me.vertices)*4, 'f4'); at.data.foreach_get("color", col); col = col.reshape(-1, 4)[:, :3]
        d = np.array([v.co.normalized()[:] for v in me.vertices]); x, y, z = d.T; Bs = np.stack([np.ones_like(x), x, y, z, x*y, y*z, 3*z*z-1, x*z, x*x-y*y], 1); sh.append(np.linalg.lstsq(Bs, col, rcond=None)[0]); bpy.data.objects.remove(o)
    lut = np.zeros((256, 3), 'f4'); w = S.world
    if w and w.use_nodes:
        cr = next((n for n in w.node_tree.nodes if n.type == 'VALTORGB'), None); f = w.node_tree.nodes["Background"].inputs[1].default_value
        if cr: lut = np.array([cr.color_ramp.evaluate(i/255)[:3] for i in range(256)], 'f4')*f
    sal.update({f"fijo_{k}": v for k, v in arreglos(j).items()}); np.savez(os.path.join(carpeta, nombre+".npz"), luz=luz.astype('f2'), sondas=np.array(sondas, 'f4'), sh=np.array(sh, 'f4'), cielo=lut, **sal)
    print("LISTO", nombre, "tris", len(sal["fijo_p"])//3, "área", round(ar), "uv", round(uvt, 1), "horno", round(th, 1), "total", round(time.time()-t0, 1), "luz media", luz[luz.sum(-1) > 0].mean().round(3))
def personaje_npz(carpeta):
    inicio(); arm, body = build_character(); bpy.context.view_layer.update(); me = body.data; me.calc_loop_triangles(); n = len(me.loop_triangles); vi = np.empty(n*3, 'i4'); me.loop_triangles.foreach_get("vertices", vi)
    p = np.array([(body.matrix_world@v.co)[:] for v in me.vertices], 'f4')[vi]; hu = np.array([v.groups[0].group for v in me.vertices])[vi]; mi = np.empty(n, 'i4'); me.loop_triangles.foreach_get("material_index", mi); t = p.reshape(-1, 3, 3); nn = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    np.savez(os.path.join(carpeta, "luo.npz"), p=p, n=np.repeat(nn, 3, 0).astype('f4'), hueso=hu, huesos=np.array([g.name for g in body.vertex_groups]), mat=np.repeat(mi, 3), mats=np.array([m.name for m in me.materials]), color=np.array([datos_mat(m) for m in me.materials], 'f4')); print("LISTO luo", n)
def letras_npz(carpeta):
    """Letras en 3D (malla por carácter y avance) para armar textos dentro del motor."""
    inicio(); d = {}; f = bpy.data.fonts.load(FUENTE)
    def me_(t):
        cu = bpy.data.curves.new("t", 'FONT'); cu.body = t; cu.size = 1; cu.font = f; cu.extrude = .06; cu.resolution_u = 3; o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return me
    an = lambda t: (lambda x: max(x)-min(x))([v.co.x for v in me_(t).vertices]); hh = an("HH")
    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÑabcdefghijklmnopqrstuvwxyzáéíóúñ0123456789$%.,:;¿?¡!+-/=×()&":
        me = me_(c); me.calc_loop_triangles(); co = np.array([v.co[:] for v in me.vertices]); p = np.array([co[list(t.vertices)] for t in me.loop_triangles], 'f4'); d[f"g{ord(c)}"] = p[:, :, [0, 2, 1]]*np.array([1, -1, 1], 'f4'); d[f"a{ord(c)}"] = np.float32(an("H"+c+"H")-hh)
    np.savez(os.path.join(carpeta, "letras.npz"), **d); print("LISTO letras", len(d)//2)
if __name__ == "__main__":
    n, d = sys.argv[1], sys.argv[2]; res = int(sys.argv[3]) if len(sys.argv) > 3 else 2048; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 128
    if n == "luo": personaje_npz(d); letras_npz(d); sys.exit()
    try: import lugares; L = lugares.LARGOS
    except ImportError: L = {}
    if n in L: inicio(); k = Kit(); cfg = L[n](k); k.cerrar()
    else:
        import escenarios as E; luo, k, mesa = E.cargar(n); [bpy.data.objects.remove(o) for o in (luo.body, luo.arm)]; cfg = dict(sondas=[(0, 0, 1.2), tuple(mesa+Vector((0, 0, .15)))], moviles=[g for g in ("ciudad", "taza", "coco_mano", "maquinilla") if g in k.grupos])
    hornear(n, d, res=res, spp=spp, **cfg)
