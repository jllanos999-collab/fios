"""Herramientas comunes de los escenarios de Luo Finanzas (Blender 5.3, low-poly)."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, Euler
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from personaje import build_character
FUENTE = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
R = math.radians
def hexc(h): h = h.lstrip('#'); return tuple((int(h[i:i+2], 16)/255)**2.2 for i in (0, 2, 4))

def mat(hx, rough=.75, emit=0.0, alpha=1.0, metal=0.0):
    """Material por color; se reutiliza si ya existe uno igual."""
    n = f"{hx}_{rough}_{emit}_{alpha}_{metal}"
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; c = (*hexc(hx), 1)
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = emit
    if alpha < 1: b.inputs["Alpha"].default_value = alpha; m.surface_render_method = 'BLENDED'
    return m

class Kit:
    """Junta toda la geometría fija en una malla por material: construye y renderiza rápido."""
    def __init__(s): s.bms = {}; s.g = "fijo"; s.grupos = {}
    def _b(s, m): return s.bms.setdefault((s.g, m.name), (bmesh.new(), m))[0]
    def grupo(s, nombre): s.g = nombre; return s
    def caja(s, loc, tam, m, rot=(0, 0, 0)):
        bmesh.ops.create_cube(s._b(m), size=1, matrix=Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*tam, 1)))
    def cil(s, loc, r, h, m, v=12, rot=(0, 0, 0), r2=None):
        bmesh.ops.create_cone(s._b(m), cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=h,
                              matrix=Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4())
    def tubo(s, a, b, r, m, r2=None, v=6):
        a, b = Vector(a), Vector(b); d = b - a
        if d.length < 1e-5: return
        q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        bmesh.ops.create_cone(s._b(m), cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=d.length,
                              matrix=Matrix.Translation((a+b)/2) @ q)
    def ico(s, loc, r, m, esc=(1, 1, 1), sub=1):
        bmesh.ops.create_icosphere(s._b(m), subdivisions=sub, radius=r, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*esc, 1)))
    def cara(s, pts, m):
        b = s._b(m); b.faces.new([b.verts.new(p) for p in pts])
    def malla(s, nx, ny, x0, x1, y0, y1, fz, m):
        b = s._b(m); g = [[b.verts.new((x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny, fz(i, j))) for j in range(ny+1)] for i in range(nx+1)]
        for i in range(nx):
            for j in range(ny):
                p = (g[i][j], g[i+1][j], g[i+1][j+1], g[i][j+1])
                (b.faces.new((p[0], p[1], p[2])), b.faces.new((p[0], p[2], p[3]))) if (i+j) % 2 else (b.faces.new((p[0], p[1], p[3])), b.faces.new((p[1], p[2], p[3])))
    def cerrar(s):
        for (g, _), (b, m) in s.bms.items():
            me = bpy.data.meshes.new(g); b.to_mesh(me); b.free(); me.materials.append(m)
            o = bpy.data.objects.new(f"{g}_{m.name}", me); bpy.context.scene.collection.objects.link(o)
            if g != "fijo": o.parent = s.padre(g)
        s.bms = {}
    def padre(s, g):
        if g not in s.grupos:
            e = bpy.data.objects.new("G_" + g, None); bpy.context.scene.collection.objects.link(e); s.grupos[g] = e
        return s.grupos[g]
    def texto(s, t, tam, loc, m, rot=(math.pi/2, 0, 0), al='CENTER'):
        cu = bpy.data.curves.new("t", 'FONT'); cu.body = t; cu.size = tam; cu.align_x = al; cu.align_y = 'CENTER'; cu.extrude = tam*.04
        if os.path.exists(FUENTE): cu.font = bpy.data.fonts.load(FUENTE, check_existing=True)
        # se convierte en malla: el .blend no depende de tener la fuente instalada
        tmp = bpy.data.objects.new("tmp", cu); bpy.context.scene.collection.objects.link(tmp); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
        me.materials.clear(); me.materials.append(m)
        o = bpy.data.objects.new("txt_"+t[:10], me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
        if s.g != "fijo": o.parent = s.padre(s.g)
        return o
    # ---- piezas reutilizables ----
    def palma(s, base, h, lean=(.5, 0), hojas=9, rnd=random):
        tr = mat("#9C6B42", .9); p = Vector(base); n = 7
        for i in range(n):
            t = (i+1)/n; q = Vector(base) + Vector((lean[0]*t*t, lean[1]*t*t, h*t)); s.tubo(p, q, .13-.06*i/n, tr, .10-.06*i/n, 7); p = q
        for i in range(hojas):
            a = 2*math.pi*i/hojas + rnd.uniform(-.15, .15); L = h*.36*rnd.uniform(.85, 1.1); d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-d.y, d.x, 0))
            m = mat("#2FA35A" if i % 2 else "#4CBB5E", .8)
            sec = [(0, .05, .02), (.33, .17, .22), (.68, .15, .06), (1, .015, -.45)]
            pts = [(p + d*L*u + Vector((0, 0, L*z)), an*L*.9) for u, an, z in sec]
            for (c0, w0), (c1, w1) in zip(pts, pts[1:]):
                for sg in (1, -1):
                    s.cara([c0, c0 + w*w0*sg - Vector((0, 0, w0*.45)), c1 + w*w1*sg - Vector((0, 0, w1*.45)), c1][::sg], m)
        for i in range(3): s.ico(p + Vector((math.cos(i*2.1)*.12, math.sin(i*2.1)*.12, -.12)), .1, mat("#7A4B2A", .8))
        return p
    def nube(s, c, r, m, rnd=random):
        for i in range(5): s.ico(Vector(c) + Vector(((i-2)*r*.75, rnd.uniform(-.2, .2)*r, rnd.uniform(0, .35)*r)), r*(1-.17*abs(i-2)), m, (1.15, .8, .75))
    def maceta(s, loc, e=1.0, hoja="#3E9E54", pote="#D9644A", rnd=random):
        x, y, z = loc; s.cil((x, y, z+.17*e), .12*e, .34*e, mat(pote, .7), 10, r2=.17*e)
        for i in range(6): s.ico((x+rnd.uniform(-.12, .12)*e, y+rnd.uniform(-.1, .1)*e, z+(.42+i*.09)*e), .17*e, mat(hoja, .8))
    def edificio(s, x, y, z0, w, d, h, m, vent, prob=.5, paso=(.42, .55), v=(.2, .28), rnd=random):
        s.caja((x, y, z0+h/2), (w, d, h), m); nx = max(1, int(w/paso[0])); nz = max(1, int(h/paso[1]))
        for i in range(nx):
            for j in range(nz):
                if rnd.random() < prob: s.caja((x+(i-(nx-1)/2)*w/nx, y-d/2-.01, z0+(j+.6)*h/nz), (v[0], .03, v[1]), rnd.choice(vent))

def cielo(paradas, fuerza=1.0):
    """Cielo degradado: [(posición 0-1 desde el horizonte, color)]."""
    S = bpy.context.scene; w = bpy.data.worlds.new("cielo"); S.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes["Background"]
    tc = t.nodes.new("ShaderNodeTexCoord"); sx = t.nodes.new("ShaderNodeSeparateXYZ"); cr = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(tc.outputs["Generated"], sx.inputs[0]); t.links.new(sx.outputs["Z"], cr.inputs[0]); t.links.new(cr.outputs[0], bg.inputs[0])
    e = cr.color_ramp.elements
    while len(e) > 1: e.remove(e[0])
    e[0].position = paradas[0][0]; e[0].color = (*hexc(paradas[0][1]), 1)
    for p, c in paradas[1:]: e.new(p).color = (*hexc(c), 1)
    bg.inputs[1].default_value = fuerza
def sol(rot, col, e, suave=3):
    l = bpy.data.lights.new("sol", 'SUN'); l.energy = e; l.color = hexc(col); l.angle = R(suave)
    o = bpy.data.objects.new("sol", l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = [R(a) for a in rot]; return o
def area(loc, tgt, tam, e, col):
    l = bpy.data.lights.new("area", 'AREA'); l.energy = e; l.size = tam; l.color = hexc(col)
    o = bpy.data.objects.new("area", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def punto(loc, e, col, r=.1):
    l = bpy.data.lights.new("punto", 'POINT'); l.energy = e; l.color = hexc(col); l.shadow_soft_size = r
    o = bpy.data.objects.new("punto", l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

class Luo:
    """El personaje con poses por posición de mano. Frente = -Y; su mano derecha queda a la izquierda de la imagen."""
    def __init__(s):
        s.arm, s.body = build_character(); s.pb = s.arm.pose.bones
        for b in s.pb: b.rotation_mode = 'XYZ'
    def mano(s, lado, objetivo, codo=None):
        """Lleva la mano a un punto (en coordenadas del personaje) buscando los ángulos del brazo."""
        u, f = s.pb["upperarm."+lado], s.pb["forearm."+lado]; h = s.pb["hand."+lado]; T = Vector(objetivo); sg = 1 if lado == "L" else -1
        def costo(a):
            u.rotation_euler = (R(a[0]), R(a[1]), R(a[2])); f.rotation_euler = (R(a[3]), 0, 0); bpy.context.view_layer.update()
            c = (h.tail - T).length
            if codo: c += .25*(f.head - Vector(codo)).length
            return c + 2e-5*abs(a[1])
        mejor = None
        for a0 in (0, -40, -80, -130, -170):
            for a2 in (-30, 0, 30):
                for a3 in (-20, -70, -115):
                    a = [a0, 0, a2, a3]; c = costo(a)
                    if mejor is None or c < mejor[0]: mejor = (c, a)
        c, a = mejor; paso = 20
        while paso > .6:
            mejora = False
            for i in range(4):
                for d in (paso, -paso):
                    b = a[:]; b[i] += d
                    if i == 3: b[3] = min(-3, max(-150, b[3]))
                    cc = costo(b)
                    if cc < c - 1e-6: c, a, mejora = cc, b, True
            if not mejora: paso /= 2
        costo(a); return a
    def relajar(s, lado):
        sg = 1 if lado == "L" else -1; s.pb["upperarm."+lado].rotation_euler = (R(4), 0, R(10*sg)); s.pb["forearm."+lado].rotation_euler = (R(-14), 0, 0)
    def cabeza(s, giro=0, inclina=0): s.pb["head"].rotation_euler = (R(inclina), R(giro), 0)
    def poner(s, loc, rotz=0): s.arm.location = loc; s.arm.rotation_euler = (0, 0, R(rotz)); bpy.context.view_layer.update()
    def en_mano(s, lado, objs, delta=(0, -.03, .02)):
        """Pega un objeto (construido alrededor del origen) a la mano."""
        bpy.context.view_layer.update(); p = s.arm.matrix_world @ s.pb["hand."+lado].tail
        m = Matrix.Translation(p + s.arm.matrix_world.to_3x3() @ Vector(delta)) @ s.arm.matrix_world.to_3x3().to_4x4()
        o = objs; o.parent = s.arm; o.parent_type = 'BONE'; o.parent_bone = "hand."+lado; bpy.context.view_layer.update(); o.matrix_world = m

def camara(nombre, loc, tgt, lens=32):
    cd = bpy.data.cameras.new(nombre); cd.lens = lens; c = bpy.data.objects.new(nombre, cd); bpy.context.scene.collection.objects.link(c)
    c.location = loc; c.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return c
def camaras(mesa, luo=((.3, -1.85, 1.55), (.04, 0, 1.36)), general=((.85, -4.6, 1.7), (.6, 0, 1.35))):
    """Tres cámaras en cada lugar: CAM_luo (medio cuerpo), CAM_mesa (objetos) y CAM_general (el lugar completo)."""
    m = Vector(mesa); camara("CAM_luo", *luo); camara("CAM_mesa", m + Vector((0, -1.05, .5)), m + Vector((0, .05, .2))); camara("CAM_general", *general, lens=30)
    e = bpy.data.objects.new("MESA", None); e.location = m; e.empty_display_size = .1; bpy.context.scene.collection.objects.link(e)
    bpy.context.scene.camera = bpy.data.objects["CAM_luo"]
def inicio():
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
    S.render.resolution_x, S.render.resolution_y = 1080, 1920; S.render.fps = 12; S.frame_start = 1; S.frame_end = 72
    S.render.image_settings.file_format = 'PNG'; return S
