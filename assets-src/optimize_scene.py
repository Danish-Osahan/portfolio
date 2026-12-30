import bpy, sys, math
from mathutils import Vector, Matrix
src, out = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
for o in list(sc.objects):
    if o.type != 'MESH':
        if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o, do_unlink=True)
        continue
    if o.modifiers:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear(); o.data = me
    # bake world transform into mesh, keep object at identity
    mw = o.matrix_world.copy()
    o.data = o.data.copy()
    o.data.transform(mw)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
for o in list(sc.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in sc.objects if o.type == 'MESH']
for o in meshes:
    me = o.data
    if not me.color_attributes:
        me.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER')
    me.color_attributes.active_color = me.color_attributes[0]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48
sc.render.bake.target = 'VERTEX_COLORS'
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.bake(type='AO')

# lift AO so it only shades creases gently
for o in meshes:
    for ca in o.data.color_attributes:
        for c in ca.data:
            r, g, b, a = c.color
            c.color = (0.5 + 0.5 * r, 0.5 + 0.5 * g, 0.5 + 0.5 * b, a)
# drop TEXCOORD if no textures
for o in meshes:
    while o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])

LM = ['profinwealth','wysely','medsaver','snackjam','promptinjection','threads','ycdir']
def lldir(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    # blender coords -> gltf yup: (x, z, -y); here work in blender coords
    return Vector((math.cos(la)*math.cos(lo), math.cos(la)*math.sin(lo), math.sin(la)))
LMPOS = {'profinwealth':(38,-150),'wysely':(30,-30),'medsaver':(18,-90),'snackjam':(-8,-125),'promptinjection':(-2,-50),'threads':(-22,-88),'ycdir':(62,-95)}
centers = {k: lldir(*v)*3.0 for k,v in LMPOS.items()}

def centroid(o):
    vs = o.data.vertices
    c = Vector((0,0,0))
    for v in vs: c += v.co
    return c / max(1, len(vs))

groups = {}
for o in meshes:
    n = o.name
    base = n.split('.')[0]
    c = centroid(o)
    if base.startswith('coin'):
        k = min(centers, key=lambda k: (centers[k]-c).length)
        g = 'coin_' + k
    elif base == 'cloud' or n.startswith('puff'):
        g = 'clouds'
    elif base == 'star' or base.startswith('star'):
        g = 'skip'
    else:
        near = min(centers, key=lambda k: (centers[k]-c).length)
        d = (centers[near]-c).length
        # landmark local extent ~ 1.6 * scale; assign if close to surface point
        if d < 1.75 and base != 'planet':
            g = 'lm_' + near
        else:
            g = 'env'
    groups.setdefault(g, []).append(o)
for g, objs in groups.items():
    print(g, len(objs))
if 'skip' in groups:
    for o in groups['skip']: bpy.data.objects.remove(o, do_unlink=True)
for g, objs in groups.items():
    if g == 'skip': continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = g
# clouds: split into individual clouds? keep joined; animate whole group slowly is fine
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True, export_yup=True, export_vertex_color='ACTIVE', export_lights=False, export_cameras=False, export_texcoords=False)
print('exported', out)
