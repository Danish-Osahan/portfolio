import bpy, sys, math
from mathutils import Vector
src, outdir = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
LM = ['profinwealth','wysely','medsaver','snackjam','promptinjection','threads','ycdir']
def descendants(o):
    out = []
    for c in o.children:
        out.append(c); out += descendants(c)
    return out
keep = {}
for lm in LM:
    root = bpy.data.objects[lm]
    keep[lm] = set([root] + descendants(root))
sc.render.engine = 'CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = 480; sc.render.resolution_y = 480
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
cam = sc.camera
for lm in LM:
    for o in sc.objects:
        if o.type == 'MESH':
            o.hide_render = o not in keep[lm]
    root = bpy.data.objects[lm]
    bpy.context.view_layer.update()
    mw = root.matrix_world
    c = mw.translation
    n = (mw.to_3x3() @ Vector((0,0,1))).normalized()
    f = (mw.to_3x3() @ Vector((0,-1,0))).normalized()
    rt = (mw.to_3x3() @ Vector((1,0,0))).normalized()
    tall = lm in ('profinwealth','promptinjection')
    dist = 5.2 if tall else 4.4
    cam.location = c + f * dist * 0.8 + n * dist * 0.62 - rt * dist * 0.42
    tgt = c + n * (1.25 if tall else 0.7)
    d = (tgt - cam.location).normalized()
    z_ax = -d
    x_ax = n.cross(z_ax).normalized(); y_ax = z_ax.cross(x_ax).normalized()
    from mathutils import Matrix
    cam.rotation_euler = Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()
    cam.data.lens = 60
    sc.render.filepath = f'{outdir}/emblem-{lm}.png'
    bpy.ops.render.render(write_still=True)
    print('emblem', lm)
