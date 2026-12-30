
# Experience: little rocket orbiting moons. blender -b --python orbit.py
import bpy, math, random
from mathutils import Vector, noise
OUT = '/workspace/portfolio-src/concepts-v5-space/renders/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def hx(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)
def mat(name, col, rough=0.5, metal=0.0, emit=0.0, ec=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*hx(col), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*hx(ec or col), 1); b.inputs['Emission Strength'].default_value = emit
    return m

def moon(name, loc, r, col, col2, seed, craters=9, ring=False):
    random.seed(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=r, location=loc)
    o = bpy.context.object; o.name = name
    me = o.data
    # craters: depress vertices near random crater centres
    cs = []
    for i in range(craters):
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 0.2), random.uniform(-1, 1))).normalized()
        cs.append((v, random.uniform(0.16, 0.34), random.uniform(0.05, 0.1)))
    for vt in me.vertices:
        n = vt.co.normalized()
        disp = noise.noise(n * 3.0 + Vector((seed, 0, 0))) * 0.025 * r
        for (c, cr, depth) in cs:
            d = (n - c).length
            if d < cr:
                t = d / cr
                disp += (-depth * (1 - t * t) + (0.035 if t > 0.8 else 0)) * r
        vt.co = n * (r + disp)
    m1 = mat(name + '_a', col, 0.85); m2 = mat(name + '_b', col2, 0.9)
    me.materials.append(m1); me.materials.append(m2)
    for p in me.polygons:
        p.use_smooth = True
        c = p.center.normalized()
        inside = any((c - cc).length < cr * 0.85 for cc, cr, _ in cs)
        p.material_index = 1 if inside else 0
    if ring:
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.55, minor_radius=r * 0.07, location=loc, major_segments=96, minor_segments=12, rotation=(math.radians(72), math.radians(12), math.radians(-18)))
        t = bpy.context.object; t.data.materials.append(mat(name + '_ring', '#E8C27A', 0.4, 0.6, emit=0.25))
        for p in t.data.polygons: p.use_smooth = True
    return o

# moons along an arc, left (earliest) to right (latest)
moons = [
    ('scriptbox', (-6.4, 1.2, -1.55), 0.62, '#8E86B8', '#6E6698', 1),
    ('ikior', (-3.9, 0.6, -0.55), 0.78, '#7E9CC8', '#5E7CA8', 2),
    ('trainee', (-1.0, 0.2, 0.15), 0.95, '#C9A27A', '#A8825E', 3),
    ('engineer', (2.3, -0.2, 0.55), 1.35, '#D8C3A0', '#B39C7A', 4),
    ('award', (6.0, 0.4, 1.35), 1.05, '#E6C36A', '#C9A24A', 5),
]
for (n, loc, r, c1, c2, s) in moons:
    moon(n, loc, r, c1, c2, s, craters=10, ring=(n == 'award'))

# orbit path: thin glowing curve through moon positions, extended
curve = bpy.data.curves.new('orbit', 'CURVE'); curve.dimensions = '3D'
sp = curve.splines.new('NURBS')
pts = [(-8.6, 1.8, -2.4)] + [m[1] for m in moons] + [(8.4, 0.9, 2.1)]
sp.points.add(len(pts) - 1)
for i, p in enumerate(pts):
    sp.points[i].co = (p[0], p[1] + 0.9, p[2] - 0.25, 1)
sp.use_endpoint_u = True; sp.order_u = 4
curve.bevel_depth = 0.012
ob = bpy.data.objects.new('orbit', curve); sc.collection.objects.link(ob)
om = mat('orbit', '#F2C879', 0.4, emit=2.2); ob.data.materials.append(om)

# rocket
def rocket(loc, direction, s=1.0):
    root = bpy.data.objects.new('rocket', None); sc.collection.objects.link(root)
    root.location = loc
    d = Vector(direction).normalized()
    root.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    root.scale = (s, s, s)
    body = mat('rk_body', '#F3EBDD', 0.35, 0.1)
    red = mat('rk_red', '#D9603F', 0.4)
    gold = mat('rk_gold', '#E9B949', 0.25, 0.9)
    dark = mat('rk_dark', '#1B2340', 0.15, 0.2)
    glow = mat('rk_glow', '#9FE3FF', 0.1, emit=3.0, ec='#8FD8FF')
    flame = mat('rk_flame', '#FFB24A', 0.3, emit=6.0, ec='#FF9A3C')
    flame2 = mat('rk_flame2', '#FFF1C0', 0.3, emit=9.0, ec='#FFE7A8')
    def cyl(name, r1, r2, depth, z, m, verts=48):
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=(0, 0, z))
        o = bpy.context.object; o.name = name; o.parent = root; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
        return o
    cyl('body', 0.26, 0.26, 0.9, 0.0, body)
    # nose
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.26, radius2=0.0, depth=0.55, location=(0, 0, 0.72))
    n = bpy.context.object; n.parent = root; n.data.materials.append(red)
    for p in n.data.polygons: p.use_smooth = True
    cyl('band', 0.265, 0.265, 0.08, -0.2, gold)
    cyl('noz', 0.16, 0.2, 0.14, -0.52, mat('rk_noz', '#5A5670', 0.3, 0.9))
    # window
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0, -0.2, 0.2))
    w = bpy.context.object; w.parent = root; w.scale = (1, 0.6, 1); w.data.materials.append(glow)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.125, minor_radius=0.022, location=(0, -0.225, 0.2), rotation=(math.radians(90), 0, 0))
    wr = bpy.context.object; wr.parent = root; wr.data.materials.append(gold)
    # fins: swept delta fins, three around the body
    for k in range(3):
        a = k * math.tau / 3 + math.radians(90)
        prof = [(0.22, 0.02), (0.58, -0.5), (0.5, -0.62), (0.22, -0.5)]
        verts = []; faces = []
        th = 0.022
        for side in (-1, 1):
            for (rr, zz) in prof:
                verts.append((rr, side * th, zz))
        n = len(prof)
        faces.append(tuple(range(n))); faces.append(tuple(range(2 * n - 1, n - 1, -1)))
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        me = bpy.data.meshes.new('fin'); me.from_pydata(verts, [], faces); me.update()
        f = bpy.data.objects.new('fin', me); sc.collection.objects.link(f); f.parent = root
        f.rotation_euler = (0, a, 0)
        me.materials.append(red)
        md = f.modifiers.new('b', 'BEVEL'); md.width = 0.008; md.segments = 2
    # flame: tapered, fading tail
    fm = bpy.data.materials.new('flame_soft'); fm.use_nodes = True
    nt2 = fm.node_tree
    for nd in list(nt2.nodes): nt2.nodes.remove(nd)
    o2 = nt2.nodes.new('ShaderNodeOutputMaterial')
    tc = nt2.nodes.new('ShaderNodeTexCoord')
    sep = nt2.nodes.new('ShaderNodeSeparateXYZ')
    nt2.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    ramp2 = nt2.nodes.new('ShaderNodeValToRGB')
    ramp2.color_ramp.elements[0].position = 0.0; ramp2.color_ramp.elements[0].color = (*hx('#FF7A2A'), 1)
    ramp2.color_ramp.elements[1].position = 1.0; ramp2.color_ramp.elements[1].color = (*hx('#FFF3C8'), 1)
    nt2.links.new(sep.outputs['Z'], ramp2.inputs['Fac'])
    em2 = nt2.nodes.new('ShaderNodeEmission'); em2.inputs['Strength'].default_value = 7.0
    nt2.links.new(ramp2.outputs['Color'], em2.inputs['Color'])
    tr2 = nt2.nodes.new('ShaderNodeBsdfTransparent')
    mr = nt2.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 1.0
    nt2.links.new(sep.outputs['Z'], mr.inputs['Value'])
    mx2 = nt2.nodes.new('ShaderNodeMixShader')
    nt2.links.new(mr.outputs['Result'], mx2.inputs['Fac'])
    nt2.links.new(tr2.outputs['BSDF'], mx2.inputs[1]); nt2.links.new(em2.outputs['Emission'], mx2.inputs[2])
    nt2.links.new(mx2.outputs['Shader'], o2.inputs['Surface'])
    fm.surface_render_method = 'BLENDED'
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.0, radius2=0.13, depth=0.95, location=(0, 0, -1.05))
    f1 = bpy.context.object; f1.parent = root; f1.data.materials.append(fm)
    for p in f1.data.polygons: p.use_smooth = True
    # exhaust light
    bpy.ops.object.light_add(type='POINT', location=(0, 0, -0.9))
    L = bpy.context.object; L.parent = root; L.location = (0, 0, -0.95); L.data.energy = 60; L.data.color = hx('#FFB060')
    return root

rocket((0.55, -2.6, -1.35), (0.95, 0.0, 0.28), 1.25)

# small asteroids
random.seed(9)
rock = mat('aster', '#6C6888', 0.9)
for i in range(7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(0.06, 0.16), location=(random.uniform(-8, 8), random.uniform(1.5, 4), random.uniform(-3, 3)))
    o = bpy.context.object; o.scale = (1, random.uniform(0.7, 1), random.uniform(0.7, 1.1)); o.data.materials.append(rock)

# lights
def sun(name, frm, energy, color, angle):
    bpy.ops.object.light_add(type='SUN'); L = bpy.context.object; L.name = name
    dd = Vector(frm).normalized(); L.rotation_euler = (-dd).to_track_quat('-Z', 'Y').to_euler()
    L.data.energy = energy; L.data.color = color; L.data.angle = math.radians(angle)
sun('key', (-0.7, -0.6, 0.6), 4.5, (1.0, 0.82, 0.6), 3)
sun('rim', (0.9, 0.5, 0.3), 4.0, (0.45, 0.62, 1.0), 3)
sun('fill', (0.3, -1, -0.2), 0.4, (0.55, 0.62, 1.0), 40)
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (*hx('#1A1F4A'), 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3

bpy.ops.object.camera_add(location=(0, -20, 1.0))
cam = bpy.context.object; sc.camera = cam; cam.data.lens = 42
dd = Vector((0, 0, 0.1)) - Vector(cam.location); cam.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = 2400; sc.render.resolution_y = 1350
sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.film_transparent = True
sc.use_nodes = True
nt = sc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
rl = nt.nodes.new('CompositorNodeRLayers'); gl = nt.nodes.new('CompositorNodeGlare')
items = [i.identifier for i in gl.bl_rna.properties['glare_type'].enum_items]
gl.glare_type = 'BLOOM' if 'BLOOM' in items else 'FOG_GLOW'; gl.quality = 'HIGH'
try: gl.threshold = 1.0
except Exception: pass
mix = nt.nodes.new('CompositorNodeMixRGB'); mix.blend_type = 'ADD'; mix.inputs['Fac'].default_value = 0.35
comp = nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl.outputs['Image'], gl.inputs['Image']); nt.links.new(rl.outputs['Image'], mix.inputs[1])
nt.links.new(gl.outputs['Image'], mix.inputs[2]); nt.links.new(mix.outputs['Image'], comp.inputs['Image'])
sc.render.filepath = OUT + 'orbit.png'
bpy.ops.wm.save_as_mainfile(filepath='/workspace/portfolio-src/concepts-v5-space/orbit.blend')
bpy.ops.render.render(write_still=True)
# project moon centres
from bpy_extras.object_utils import world_to_camera_view
import json
bpy.context.view_layer.update()
out = {}
for (n, loc, r, *_ ) in moons:
    co = world_to_camera_view(sc, cam, Vector(loc))
    out[n] = [round(co.x * 2400, 1), round((1 - co.y) * 1350, 1), r]
json.dump(out, open(OUT + 'orbit-anchors.json', 'w'), indent=1)
print('rendered orbit')
