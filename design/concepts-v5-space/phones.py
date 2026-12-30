
# 3D phone models with real MedSaver screens. Usage: blender -b --python phones.py -- <desktop|mobile>
import bpy, math, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['desktop']
VIEW = args[0]
OUT = '/workspace/portfolio-src/concepts-v5-space/renders/'
SCR = '/workspace/portfolio-src/concepts-v5-space/screens/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def hx(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)

def mat(name, col, rough=0.4, metal=0.0, emit=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*hx(col), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*hx(col), 1); b.inputs['Emission Strength'].default_value = emit
    if coat:
        try: b.inputs['Coat Weight'].default_value = coat
        except Exception: pass
    return m

def screen_mat(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(path)
    img.interpolation = 'Cubic'
    nt.links.new(img.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(img.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.7
    b.inputs['Roughness'].default_value = 0.18
    try: b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.05
    except Exception: pass
    return m

def rbox(name, dims, loc, m, bev, seg=8, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = dims
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = seg; md.profile = 0.7
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    md2 = o.modifiers.new('n', 'WEIGHTED_NORMAL') if hasattr(bpy.types, 'WeightedNormalModifier') else None
    if parent: o.parent = parent
    return o

W, H, D = 0.72, 1.52, 0.078
def phone(name, screen_path, loc, rot):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    root.location = loc; root.rotation_euler = rot
    frame = mat(name + '_frame', '#8E8AA8', 0.28, 1.0)
    body = rbox(name + '_body', (W, D, H), (0, 0, 0), frame, 0.085, 10, root)
    # dark glass front plate
    glass = mat(name + '_glass', '#05060A', 0.08, 0.0, coat=1.0)
    rbox(name + '_front', (W - 0.012, 0.004, H - 0.012), (0, -D / 2 - 0.001, 0), glass, 0.078, 10, root)
    # screen plane with rounded look: use a thin box, slightly inset
    sw, sh = W - 0.05, H - 0.05
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -D / 2 - 0.0045, 0), rotation=(math.radians(90), 0, 0))
    s = bpy.context.object; s.name = name + '_screen'; s.scale = (sw, sh, 1); s.parent = root
    s.data.materials.append(screen_mat(name + '_scr', screen_path))
    # back panel slightly inset, darker
    back = mat(name + '_back', '#1A1B2E', 0.35, 0.6, coat=0.5)
    rbox(name + '_backp', (W - 0.03, 0.004, H - 0.03), (0, D / 2 + 0.001, 0), back, 0.07, 8, root)
    # camera bump
    bump = mat(name + '_bump', '#141524', 0.3, 0.5)
    rbox(name + '_cam', (0.2, 0.02, 0.2), (-W / 2 + 0.15, D / 2 + 0.01, H / 2 - 0.15), bump, 0.05, 6, root)
    lens = mat(name + '_lens', '#0A0C18', 0.05, 0.2, coat=1)
    for (dx, dz) in ((-0.04, 0.04), (0.04, -0.04)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.032, depth=0.012, location=(-W / 2 + 0.15 + dx, D / 2 + 0.022, H / 2 - 0.15 + dz), rotation=(math.radians(90), 0, 0))
        l = bpy.context.object; l.parent = root; l.data.materials.append(lens)
    # side buttons
    btn = mat(name + '_btn', '#7A7696', 0.3, 1.0)
    for z, ln in ((0.28, 0.12), (0.1, 0.12), (-0.12, 0.2)):
        rbox(name + '_b', (0.012, 0.03, ln), (-W / 2 - 0.004, 0, z), btn, 0.004, 3, root)
    rbox(name + '_p', (0.012, 0.03, 0.18), (W / 2 + 0.004, 0, 0.12), btn, 0.004, 3, root)
    return root

if VIEW == 'desktop':
    phone('front', SCR + 'medsaver-telma-390.png', (0.25, -0.3, 0), (math.radians(-6), math.radians(-26), math.radians(-9)))
    phone('back', SCR + 'medsaver-home-390.png', (-0.62, 0.5, 0.1), (math.radians(3), math.radians(-14), math.radians(11)))
    RX, RY = 1400, 1700
    cam_loc = (0.2, -6.0, 0.9); lens_mm = 70
else:
    phone('front', SCR + 'medsaver-telma-390.png', (0.2, -0.3, 0), (math.radians(-4), math.radians(-10), math.radians(-8)))
    phone('back', SCR + 'medsaver-home-390.png', (-0.5, 0.45, 0.12), (math.radians(2), math.radians(14), math.radians(10)))
    RX, RY = 1200, 1400
    cam_loc = (0.8, -6.4, 0.5); lens_mm = 70

# lights
def area(name, loc, energy, color, size, target=(0, 0, 0)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L = bpy.context.object; L.name = name; L.data.energy = energy; L.data.color = color; L.data.size = size
    d = Vector(target) - Vector(loc); L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
area('key', (-3.0, -3.5, 3.0), 900, (1.0, 0.82, 0.62), 3.0)
area('rim', (3.2, 2.0, 1.5), 1400, (0.45, 0.62, 1.0), 2.5)
area('fill', (2.5, -4.0, -1.0), 120, (0.6, 0.65, 1.0), 4.0)
area('top', (0, -1.0, 4.0), 300, (1.0, 0.9, 0.8), 2.0)
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (*hx('#1A1F4A'), 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.4

bpy.ops.object.camera_add(location=cam_loc)
cam = bpy.context.object; sc.camera = cam; cam.data.lens = lens_mm
d = Vector((0, 0, 0.02)) - Vector(cam_loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.render.engine = 'CYCLES'; sc.cycles.samples = 160; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.film_transparent = True
sc.render.filepath = OUT + 'phones-%s.png' % VIEW
bpy.ops.render.render(write_still=True)
print('rendered', sc.render.filepath)
