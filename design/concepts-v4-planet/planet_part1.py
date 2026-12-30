"""Pocket Planet v4: polished stylised low-poly diorama, two palettes.
Usage: blender -b --python planet.py -- <p1|p2> <desktop|mobile|detail>
Saves renders/<palette>-<view>.png, <palette>-<view>-anchors.json and pocket-planet-<palette>.blend
"""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

OUT = '/workspace/portfolio-src/concepts-v4-planet/'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['p1', 'desktop']
PAL = args[0]; VIEW = args[1]
NIGHT = PAL == 'p2'
R = 3.0

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- palettes ----------------
def hx(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)

P1 = dict(
    ground=['#9DB08A', '#93A780', '#A7B894', '#8CA079'], path='#E6D2AE', path_edge='#D8C199',
    water='#8FC3BE', water_edge='#E9DCC2',
    cream='#F3E9D8', cream2='#EADCC6', white='#FBF6EC',
    terra='#C8704F', terra2='#B25E40', teal='#3F8A84', teal2='#2F6E6A',
    wood='#A9774F', wood2='#8C5E3C', bark='#8A6244',
    leaf=['#6F9466', '#7FA272', '#5E8459', '#8CAF7C'], bush='#7C9E6E',
    rock='#B9AE9E', rock2='#A89C8B', cloud='#FFF6EC',
    glass='#9CC9C6', glass_emit=0.0, win='#FFE2B0', win_emit=0.25,
    metal='#6E6A66', dark='#3B3633',
    truck='#4F86C6', truck_roof='#8DB6E0', truck_stripe='#F4F1EA', tyre='#2E2E33',
    pi_core='#3A3A4A', pi_a='#5FD3D0', pi_b='#E27BB0', scaffold='#D9A441', plank='#C69A68',
    gold='#E9B949', gold2='#F6D98A',
    lamp='#4A4440', lamp_glow='#FFE3B0', lamp_emit=0.3,
    people=['#C8704F', '#3F8A84', '#E0B15A', '#7A6A9A', '#D98C7A'],
    sun=(1.0, 0.86, 0.72), sun_e=3.6, fill=(1.0, 0.80, 0.70), fill_e=0.9,
    world=(0.95, 0.78, 0.66), world_e=0.55,
)
P2 = dict(
    ground=['#2C6A68', '#275F5E', '#327472', '#235756'], path='#4E8A82', path_edge='#3E756F',
    water='#1E4E63', water_edge='#3C7A78',
    cream='#C9C2B4', cream2='#B4AC9E', white='#DCD6C8',
    terra='#A85A44', terra2='#8E4A38', teal='#2F7A78', teal2='#245F5E',
    wood='#8A6248', wood2='#6E4C36', bark='#6A4C38',
    leaf=['#2F6B5C', '#376F5E', '#285E52', '#3E7A66'], bush='#31685A',
    rock='#5E6E70', rock2='#526264', cloud='#3A4C66',
    glass='#F2B45A', glass_emit=1.6, win='#FFC978', win_emit=3.2,
    metal='#4A4E56', dark='#1E2228',
    truck='#3E6EA8', truck_roof='#6E9AC8', truck_stripe='#D8DCE0', tyre='#15171B',
    pi_core='#1C1E2A', pi_a='#4FE3DE', pi_b='#F06CC0', scaffold='#C8963A', plank='#9A7450',
    gold='#F0BE4A', gold2='#FFE29A',
    lamp='#2A2E36', lamp_glow='#FFD08A', lamp_emit=6.0,
    people=['#C8704F', '#D9A85A', '#7FB0A8', '#B08AA8', '#E0C8A0'],
    sun=(0.62, 0.74, 1.0), sun_e=1.5, fill=(1.0, 0.72, 0.45), fill_e=0.35,
    world=(0.10, 0.16, 0.30), world_e=0.9,
)
P = P1 if PAL == 'p1' else P2

_mats = {}
def M(key, col=None, rough=0.6, metal=0.0, emit=0.0, emit_col=None, alpha=1.0):
    if key in _mats: return _mats[key]
    if col is None: col = P[key]
    if isinstance(col, str): col = hx(col)
    m = bpy.data.materials.new(key); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        ec = emit_col if emit_col is not None else col
        if isinstance(ec, str): ec = hx(ec)
        b.inputs['Emission Color'].default_value = (*ec, 1)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    _mats[key] = m
    return m

def link(o, name, m, parent):
    o.name = name
    if m is not None:
        if isinstance(m, list):
            for mm in m: o.data.materials.append(mm)
        else:
            o.data.materials.append(m)
    if parent is not None: o.parent = parent
    return o

def bevel(o, w, seg=3):
    if w <= 0: return
    md = o.modifiers.new('bev', 'BEVEL'); md.width = w; md.segments = seg
    md.limit_method = 'ANGLE'; md.angle_limit = math.radians(40)
    md.harden_normals = False

def smooth(o, angle=40):
    for p in o.data.polygons: p.use_smooth = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass

def box(name, dims, loc=(0, 0, 0), m=None, bev=0.02, parent=None, rot=(0, 0, 0), seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = dims
    bpy.ops.object.transform_apply(scale=True)
    bevel(o, bev, seg); smooth(o)
    return link(o, name, m, parent)

def cyl(name, r, d, loc=(0, 0, 0), m=None, rot=(0, 0, 0), verts=24, parent=None, r2=None, bev=0.0, sm=True):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=d, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    bevel(o, bev, 2)
    if sm: smooth(o, 50)
    return link(o, name, m, parent)

def sph(name, r, loc=(0, 0, 0), m=None, parent=None, scale=(1, 1, 1), sub=2, flat=False, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = scale
    if not flat:
        for p in o.data.polygons: p.use_smooth = True
    return link(o, name, m, parent)

def torus(name, Rm, r, loc=(0, 0, 0), m=None, rot=(0, 0, 0), parent=None, seg=32):
    bpy.ops.mesh.primitive_torus_add(major_radius=Rm, minor_radius=r, location=loc, rotation=rot, major_segments=seg, minor_segments=10)
    o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    return link(o, name, m, parent)

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o)
    o.location = loc
    if parent: o.parent = parent
    return o

def mesh_obj(name, verts, faces, m=None, parent=None, bev=0.0, sm=False, mats_idx=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if isinstance(m, list):
        for mm in m: me.materials.append(mm)
        if mats_idx:
            for p, i in zip(me.polygons, mats_idx): p.material_index = i
    elif m is not None:
        me.materials.append(m)
    bevel(o, bev, 2)
    if sm: smooth(o)
    if parent: o.parent = parent
    return o

def gable_roof(name, w, d, h, loc, m, parent=None, over=0.08, bev=0.02):
    """Prism roof, ridge along X. w along X, d along Y."""
    W, D = w / 2 + over, d / 2 + over
    x0, y0, z0 = loc
    v = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W, 0, h), (W, 0, h)]
    v = [(x + x0, y + y0, z + z0) for x, y, z in v]
    f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    return mesh_obj(name, v, f, m, parent, bev)

def hip_roof(name, w, d, h, loc, m, parent=None, over=0.08, ridge=0.45, bev=0.02):
    W, D = w / 2 + over, d / 2 + over
    x0, y0, z0 = loc
    rw = W * ridge
    v = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-rw, 0, h), (rw, 0, h)]
    v = [(x + x0, y + y0, z + z0) for x, y, z in v]
    f = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)]
    return mesh_obj(name, v, f, m, parent, bev)

def text3d(name, body, size, loc, m, parent=None, rot=(math.radians(90), 0, 0), extrude=0.012, font=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object; o.data.body = body; o.data.size = size
    o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'; o.data.extrude = extrude
    if font: o.data.font = font
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.object
    return link(o, name, m, parent)

FONT = None
for fp in ['/usr/share/fonts/truetype/sand-box/google/Outfit/Outfit-VariableFont_wght.ttf']:
    if os.path.exists(fp): FONT = bpy.data.fonts.load(fp)

# ---------------- planet ----------------
def ll(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))

def place(name, lat, lon, yaw=0.0):
    n = ll(lat, lon)
    e = empty(name); e.location = n * R
    q = n.to_track_quat('Z', 'Y')
    e.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(yaw), 3, 'Z')).to_euler()
    return e

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=R)
planet = bpy.context.object; planet.name = 'planet'
gm = [M('ground%d' % i, c, 0.9) for i, c in enumerate(P['ground'])]
for m in gm: planet.data.materials.append(m)
random.seed(11)
# smooth-ish colour patches: use noise on face centres
from mathutils import noise
for p in planet.data.polygons:
    c = p.center.normalized()
    v = noise.noise(c * 2.2)  # -1..1
    idx = 0 if v < -0.15 else (1 if v < 0.1 else (2 if v < 0.35 else 3))
    if random.random() < 0.12: idx = random.randrange(4)
    p.material_index = idx

# ---------------- landmarks list ----------------
LM = {
    'profinwealth': (38, -150, 0),
    'wysely': (30, -30, 0),
    'medsaver': (18, -90, 0),
    'snackjam': (-8, -125, 0),
    'promptinjection': (-2, -50, 0),
    'threads': (-22, -88, 0),
    'ycdir': (62, -95, 0),
}
