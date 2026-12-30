import bpy, sys, time
src, out = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
# apply modifiers
dg = bpy.context.evaluated_depsgraph_get()
for o in list(sc.objects):
    if o.type == 'MESH' and o.modifiers:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        old = o.data; o.modifiers.clear(); o.data = me
    if o.type in ('FONT','CURVE'):
        pass
meshes = [o for o in sc.objects if o.type == 'MESH']
print('meshes', len(meshes), 'verts', sum(len(o.data.vertices) for o in meshes))
for o in meshes:
    me = o.data
    if not me.color_attributes:
        me.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER')
    me.color_attributes.active_color = me.color_attributes[0]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64
sc.render.bake.target = 'VERTEX_COLORS'
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
t=time.time()
bpy.ops.object.bake(type='AO')
print('baked', time.time()-t)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True, export_yup=True, export_vertex_color='ACTIVE', export_lights=False, export_cameras=False)
print('exported', out)
