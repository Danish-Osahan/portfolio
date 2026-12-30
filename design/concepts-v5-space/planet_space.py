"""Pocket Planet v4: polished stylised low-poly diorama, two palettes.
Usage: blender -b --python planet.py -- <p1|p2> <desktop|mobile|detail>
Saves renders/<palette>-<view>.png, <palette>-<view>-anchors.json and pocket-planet-<palette>.blend
"""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

OUT = '/workspace/portfolio-src/concepts-v5-space/'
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

# ---------------- shared props ----------------
def glass_mat():
    return M('glass', P['glass'], 0.15, emit=P['glass_emit'])

def win_frame(parent, loc, w, h, frame_m, depth=0.035, axis='y', mullion=True, glass=None, name='win'):
    """Window facing -Y (axis y) : frame + glass + mullions."""
    x, y, z = loc
    g = glass if glass is not None else glass_mat()
    t = 0.035
    if axis == 'y':
        box(name + '_f', (w + 2 * t, depth, h + 2 * t), (x, y, z), frame_m, 0.008, parent)
        box(name + '_g', (w, depth * 0.6, h), (x, y - depth * 0.35, z), g, 0.004, parent)
        if mullion:
            box(name + '_m', (0.018, depth * 0.8, h), (x, y - depth * 0.45, z), frame_m, 0.003, parent)
            box(name + '_m', (w, depth * 0.8, 0.018), (x, y - depth * 0.45, z), frame_m, 0.003, parent)
        box(name + '_sill', (w + 3 * t, depth * 1.8, 0.03), (x, y - depth * 0.3, z - h / 2 - t), frame_m, 0.006, parent)
    else:
        s = 1 if axis == 'x+' else -1
        box(name + '_f', (depth, w + 2 * t, h + 2 * t), (x, y, z), frame_m, 0.008, parent)
        box(name + '_g', (depth * 0.6, w, h), (x + s * depth * 0.35, y, z), g, 0.004, parent)
        if mullion:
            box(name + '_m', (depth * 0.8, 0.018, h), (x + s * depth * 0.45, y, z), frame_m, 0.003, parent)
            box(name + '_m', (depth * 0.8, w, 0.018), (x + s * depth * 0.45, y, z), frame_m, 0.003, parent)

def striped_awning(parent, x0, width, y_wall, z, depth, m_a, m_b, stripes=8, tilt=18, axis='y', name='awn'):
    """Striped awning projecting toward -Y from a wall at y_wall. Sloped down outward."""
    sw = width / stripes
    t = math.radians(tilt)
    for i in range(stripes):
        cx = x0 - width / 2 + sw * (i + 0.5)
        m = m_a if i % 2 == 0 else m_b
        cy = y_wall - depth / 2 * math.cos(t)
        cz = z - depth / 2 * math.sin(t)
        box(name, (sw, depth, 0.025), (cx, cy, cz), m, 0.006, parent, rot=(t, 0, 0))
        # scalloped front flap
        fy = y_wall - depth * math.cos(t)
        fz = z - depth * math.sin(t) - 0.045
        box(name + '_flap', (sw, 0.02, 0.09), (cx, fy, fz), m, 0.008, parent)
    # side arms
    for sx in (x0 - width / 2, x0 + width / 2):
        pass

def coin(parent, loc):
    gold = M('gold', P['gold'], 0.28, 0.85, emit=0.9 if NIGHT else 0.12)
    rim = M('gold2', P['gold2'], 0.22, 0.9, emit=0.6 if NIGHT else 0.05)
    x, y, z = loc
    c = cyl('coin', 0.17, 0.045, (x, y, z), gold, rot=(math.radians(90), 0, 0), verts=32, parent=parent, bev=0.012)
    torus('coin_rim', 0.125, 0.018, (x, y - 0.026, z), rim, rot=(math.radians(90), 0, 0), parent=parent)
    torus('coin_rim', 0.125, 0.018, (x, y + 0.026, z), rim, rot=(math.radians(90), 0, 0), parent=parent)
    # embossed star-ish dot
    cyl('coin_dot', 0.05, 0.012, (x, y - 0.028, z), rim, rot=(math.radians(90), 0, 0), verts=5, parent=parent)

def planter(parent, loc, s=1.0):
    pot = M('terra', P['terra'], 0.7)
    x, y, z = loc
    cyl('pot', 0.09 * s, 0.13 * s, (x, y, z + 0.065 * s), pot, verts=14, parent=parent, r2=0.11 * s, bev=0.01)
    bush_at(parent, (x, y, z + 0.13 * s), 0.12 * s)

def bush_at(parent, loc, r, seed=0):
    cols = [M('bush', P['bush'], 0.85), M('leaf1', P['leaf'][1], 0.85)]
    random.seed(int(loc[0] * 97 + loc[1] * 31 + r * 13) + seed)
    for i in range(3):
        o = sph('bush', r * random.uniform(0.7, 1.0), (loc[0] + random.uniform(-r, r) * 0.6, loc[1] + random.uniform(-r, r) * 0.6, loc[2] + r * 0.55 + random.uniform(0, r * 0.3)), cols[i % 2], parent, scale=(1, 1, 0.85), sub=2, flat=True)
        o.rotation_euler = (random.random() * 3, random.random() * 3, random.random() * 3)

def crate(parent, loc, s=1.0, rot=0.0, col=None):
    wood = M('wood', P['wood'], 0.75); wood2 = M('wood2', P['wood2'], 0.75)
    x, y, z = loc
    c = empty('crate', (x, y, z), parent); c.rotation_euler = (0, 0, rot)
    box('crate_body', (0.26 * s, 0.26 * s, 0.24 * s), (0, 0, 0.12 * s), wood, 0.012, c)
    for zz in (0.05, 0.19):
        box('crate_slat', (0.27 * s, 0.27 * s, 0.035 * s), (0, 0, zz * s), wood2, 0.006, c)
    if col:
        for i in range(3):
            sph('fruit', 0.045 * s, (-0.06 * s + i * 0.06 * s, 0.0, 0.27 * s), col, c, sub=1, flat=True)

# ---------------- landmarks ----------------
def medsaver(e):  # pharmacy: cream walls, teal trim, glass front, green cross sign
    cream = M('cream'); teal = M('teal', P['teal'], 0.5); teal2 = M('teal2', P['teal2'], 0.5)
    white = M('white'); terra = M('terra', P['terra'], 0.6)
    cross_g = M('cross', '#2FA36B' if not NIGHT else '#3FD68A', 0.35, emit=1.4 if NIGHT else 0.35)
    sign_bg = M('signbg', '#F7FBF6' if not NIGHT else '#E8F6EC', 0.4, emit=1.2 if NIGHT else 0.05)
    # plinth + steps
    box('plinth', (1.5, 1.2, 0.08), (0, 0, 0.04), M('cream2'), 0.02, e)
    box('step', (0.5, 0.16, 0.04), (0.22, -0.66, 0.02), M('cream2'), 0.01, e)
    # body
    box('shop', (1.3, 1.0, 0.92), (0, 0, 0.54), cream, 0.035, e)
    # corner pilasters
    for sx in (-0.63, 0.63):
        box('pilaster', (0.08, 0.06, 0.92), (sx, -0.49, 0.54), teal, 0.012, e)
    # cornice band and parapet roof
    box('cornice', (1.4, 1.1, 0.07), (0, 0, 1.02), teal, 0.015, e)
    box('roof', (1.34, 1.04, 0.06), (0, 0, 1.08), M('cream2'), 0.015, e)
    box('parapet_f', (1.4, 0.06, 0.12), (0, -0.52, 1.16), cream, 0.012, e)
    box('parapet_b', (1.4, 0.06, 0.12), (0, 0.52, 1.16), cream, 0.012, e)
    for sx in (-0.67, 0.67):
        box('parapet_s', (0.06, 1.1, 0.12), (sx, 0, 1.16), cream, 0.012, e)
    # glass storefront: big window left, door right
    win_frame(e, (-0.27, -0.505, 0.52), 0.56, 0.52, teal, depth=0.04, name='shopwin')
    # shelves with bottles visible behind glass (small coloured boxes just behind)
    for i, cc in enumerate(['#E9B949', '#C8704F', '#3F8A84', '#D98C7A']):
        box('bottle', (0.06, 0.02, 0.1), (-0.48 + i * 0.14, -0.49, 0.42), M('bottle%d' % i, cc, 0.4), 0.01, e)
    box('shelf', (0.56, 0.02, 0.015), (-0.27, -0.49, 0.36), M('wood'), 0.003, e)
    # door with glass
    box('door_f', (0.32, 0.04, 0.7), (0.3, -0.505, 0.43), teal, 0.01, e)
    box('door_g', (0.24, 0.025, 0.42), (0.3, -0.52, 0.52), glass_mat(), 0.004, e)
    box('door_panel', (0.24, 0.025, 0.16), (0.3, -0.52, 0.18), teal2, 0.004, e)
    sph('knob', 0.018, (0.4, -0.535, 0.42), M('gold'), e, sub=1)
    # side windows
    win_frame(e, (0.655, -0.1, 0.58), 0.3, 0.34, teal, depth=0.03, axis='x+', name='sidewin')
    win_frame(e, (-0.655, -0.1, 0.58), 0.3, 0.34, teal, depth=0.03, axis='x-', name='sidewin')
    # striped awning over storefront
    striped_awning(e, -0.05, 1.2, -0.52, 0.9, 0.36, teal, white, stripes=8, tilt=20)
    # hanging cross sign on a bracket at the left corner
    cyl('bracket_v', 0.018, 0.36, (-0.72, -0.5, 1.2), M('metal', P['metal'], 0.4, 0.6), verts=10, parent=e)
    box('bracket_h', (0.04, 0.34, 0.03), (-0.72, -0.64, 1.36), M('metal'), 0.005, e)
    box('hangsign', (0.05, 0.42, 0.42), (-0.72, -0.76, 1.12), sign_bg, 0.02, e)
    box('hang_v', (0.012, 0.1, 0.3), (-0.75, -0.76, 1.12), cross_g, 0.003, e)
    box('hang_h', (0.012, 0.3, 0.1), (-0.75, -0.76, 1.12), cross_g, 0.003, e)
    # rooftop cross lightbox facing camera
    # flat white cross inlay on the roof, readable from above
    box('roof_cross_v', (0.16, 0.56, 0.03), (0, 0.12, 1.125), white, 0.006, e)
    box('roof_cross_h', (0.56, 0.16, 0.03), (0, 0.12, 1.125), white, 0.006, e)
    # lightbox standing at the back edge, tilted back so its face looks up toward the camera
    lb = empty('lightbox', (0, 0.36, 1.1), e); lb.rotation_euler = (math.radians(-38), 0, 0)
    box('roofsign', (0.66, 0.1, 0.66), (0, 0, 0.36), sign_bg, 0.03, lb)
    box('roofsign_edge', (0.7, 0.06, 0.7), (0, 0.03, 0.36), teal, 0.02, lb)
    box('cross_v', (0.15, 0.04, 0.48), (0, -0.065, 0.36), cross_g, 0.01, lb)
    box('cross_h', (0.48, 0.04, 0.15), (0, -0.065, 0.36), cross_g, 0.01, lb)
    # props
    planter(e, (-0.78, -0.62, 0.0), 1.0)
    planter(e, (0.76, -0.55, 0.0), 0.9)
    box('bench_seat', (0.42, 0.14, 0.03), (0.95, 0.25, 0.2), M('wood'), 0.008, e, rot=(0, 0, math.radians(80)))
    coin(e, (0.62, -0.95, 1.05))

def profinwealth(e):  # bank tower: columns, pediment, steps, rising chart sign
    cream = M('cream'); cream2 = M('cream2'); white = M('white')
    teal = M('teal', P['teal'], 0.5); terra = M('terra', P['terra'], 0.6)
    gold = M('gold', P['gold'], 0.3, 0.7, emit=0.5 if NIGHT else 0.05)
    frame = M('teal2', P['teal2'], 0.5)
    # steps
    for i in range(3):
        box('step', (1.5 - i * 0.0, 0.16, 0.05), (0, -0.78 + i * 0.12, 0.025 + i * 0.05), cream2, 0.01, e)
    box('base', (1.5, 1.25, 0.1), (0, 0.05, 0.15), cream2, 0.02, e)
    # tower body
    box('tower', (1.0, 0.85, 1.75), (0, 0.08, 1.07), cream, 0.03, e)
    # corner pilasters
    for sx in (-0.48, 0.48):
        box('pil', (0.09, 0.05, 1.75), (sx, -0.35, 1.07), cream2, 0.01, e)
    # windows: 3 columns x 3 rows on front, framed
    for x in (-0.28, 0.0, 0.28):
        for z in (1.05, 1.42, 1.78):
            win_frame(e, (x, -0.35, z), 0.15, 0.24, frame, depth=0.03, mullion=False, name='bwin')
    # side windows
    for yy in (-0.1, 0.2):
        for z in (1.05, 1.42, 1.78):
            win_frame(e, (0.505, yy, z), 0.15, 0.24, frame, depth=0.03, axis='x+', mullion=False, name='bwin')
            win_frame(e, (-0.505, yy, z), 0.15, 0.24, frame, depth=0.03, axis='x-', mullion=False, name='bwin')
    # portico: 4 columns, entablature, pediment
    for x in (-0.42, -0.14, 0.14, 0.42):
        cyl('col_base', 0.075, 0.05, (x, -0.56, 0.225), white, verts=16, parent=e, bev=0.008)
        cyl('column', 0.055, 0.78, (x, -0.56, 0.63), white, verts=16, parent=e)
        for k in range(6):  # fluting hint via thin grooves skipped; add capital
            pass
        cyl('capital', 0.075, 0.05, (x, -0.56, 1.04), white, verts=16, parent=e, bev=0.008)
    box('architrave', (1.2, 0.42, 0.1), (0, -0.5, 1.11), cream, 0.012, e)
    box('frieze', (1.14, 0.36, 0.06), (0, -0.5, 1.19), teal, 0.008, e)
    # pediment (triangle prism facing -Y)
    W, D = 0.64, 0.2
    v = [(-W, -D, 0), (W, -D, 0), (0, -D, 0.34), (-W, D, 0), (W, D, 0), (0, D, 0.34)]
    v = [(x, y - 0.5, z + 1.22) for x, y, z in v]
    f = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    mesh_obj('pediment', v, f, cream, e, 0.012)
    cyl('ped_round', 0.07, 0.03, (0, -0.71, 1.33), gold, rot=(math.radians(90), 0, 0), verts=20, parent=e)
    # door behind columns
    box('door_f', (0.3, 0.03, 0.56), (0, -0.355, 0.48), frame, 0.008, e)
    box('door', (0.24, 0.03, 0.5), (0, -0.37, 0.45), M('wood2'), 0.006, e)
    # roof cap
    box('roofcap', (1.08, 0.93, 0.08), (0, 0.08, 1.98), cream2, 0.015, e)
    box('roofcap2', (0.8, 0.66, 0.08), (0, 0.08, 2.06), teal, 0.015, e)
    # rising chart sign on the roof, facing camera
    for sx in (-0.22, 0.22):
        cyl('chartpost', 0.018, 0.2, (sx, 0.05, 2.18), M('metal'), verts=8, parent=e)
    ch = empty('chart_tilt', (0, 0.05, 2.1), e); ch.rotation_euler = (math.radians(-40), 0, 0)
    box('chart', (0.78, 0.06, 0.5), (0, 0, 0.4), M('signbg2', '#FBF6EC' if not NIGHT else '#1F2A3A', 0.4, emit=0.8 if NIGHT else 0.0), 0.02, ch)
    box('chart_edge', (0.82, 0.04, 0.54), (0, 0.02, 0.4), teal, 0.015, ch)
    for i, h in enumerate((0.1, 0.17, 0.25, 0.34)):
        box('bar', (0.1, 0.03, h), (-0.27 + i * 0.16, -0.045, 0.18 + h / 2), gold if i == 3 else terra, 0.008, ch)
    # arrow line rising
    box('arrow', (0.62, 0.02, 0.025), (0.0, -0.055, 0.46), teal, 0.004, ch, rot=(0, math.radians(-24), 0))
    coin(e, (0.0, -0.3, 3.1))

def wysely(e):  # deals bazaar: striped canopies, crates, price tags
    wood = M('wood'); wood2 = M('wood2'); cream = M('cream')
    terra = M('terra', P['terra'], 0.6); teal = M('teal', P['teal'], 0.55)
    white = M('white')
    tag = M('tag', '#FBF3E2' if not NIGHT else '#FFE0A0', 0.5, emit=1.0 if NIGHT else 0.0)
    box('deck', (1.9, 1.2, 0.06), (0, 0, 0.03), M('cream2'), 0.015, e)
    stalls = [(-0.6, terra, 0.0), (0.0, teal, 0.06), (0.6, terra, 0.0)]
    for i, (x, col, dz) in enumerate(stalls):
        # counter
        box('counter', (0.52, 0.46, 0.4), (x, -0.12, 0.26), wood, 0.02, e)
        box('counter_top', (0.58, 0.52, 0.04), (x, -0.12, 0.48), wood2, 0.01, e)
        box('counter_front', (0.44, 0.02, 0.26), (x, -0.36, 0.25), cream, 0.006, e)
        # back wall + shelf
        box('back', (0.52, 0.05, 0.95), (x, 0.36, 0.53), cream, 0.012, e)
        box('shelf', (0.46, 0.14, 0.025), (x, 0.27, 0.72), wood2, 0.005, e)
        # posts
        for sx in (-0.27, 0.27):
            for sy in (-0.36, 0.36):
                cyl('post', 0.022, 1.0 + dz, (x + sx, sy, 0.06 + (1.0 + dz) / 2), wood2, verts=10, parent=e, bev=0.004)
        # canopy: pitched striped roof
        cw, cd = 0.66, 0.92
        stripes = 6; sw = cw / stripes
        for k in range(stripes):
            cx = x - cw / 2 + sw * (k + 0.5)
            m = col if k % 2 == 0 else white
            for side in (-1, 1):
                t = math.radians(24)
                box('canopy', (sw, (cd / 2) / math.cos(t), 0.025), (cx, side * cd / 4, 1.12 + dz - (cd / 4) * math.tan(t) + 0.1), m, 0.005, e, rot=(-side * t, 0, 0))
            # scalloped valance front
            box('valance', (sw * 0.96, 0.02, 0.08), (cx, -cd / 2, 1.08 + dz), m, 0.01, e)
        # ridge cap
        box('ridge', (cw + 0.02, 0.05, 0.04), (x, 0, 1.235 + dz), col, 0.01, e)
        # goods on counter
        goods = [M('g_gold', '#E2B04A', 0.5), M('g_teal', P['teal'], 0.5), M('g_terra', P['terra'], 0.5)]
        for k in range(3):
            if (i + k) % 2 == 0:
                sph('goods', 0.055, (x - 0.15 + k * 0.15, -0.16, 0.555), goods[(i + k) % 3], e, sub=2)
            else:
                box('goods', (0.1, 0.1, 0.1), (x - 0.15 + k * 0.15, -0.16, 0.55), goods[(i + k) % 3], 0.012, e, rot=(0, 0, 0.3 * k))
        for k in range(3):
            cyl('jar', 0.04, 0.1, (x - 0.14 + k * 0.14, 0.27, 0.785), goods[(i + k + 1) % 3], verts=12, parent=e, bev=0.006)
        # hanging price tags from front edge
        for k, tx in enumerate((-0.16, 0.14)):
            cyl('string', 0.004, 0.1, (x + tx, -0.45, 1.0 + dz), wood2, verts=4, parent=e)
            tg = box('pricetag', (0.11, 0.012, 0.08), (x + tx, -0.45, 0.91 + dz), tag, 0.006, e, rot=(0, math.radians(8 - 16 * k), 0))
            box('tag_line', (0.06, 0.004, 0.012), (x + tx, -0.458, 0.91 + dz), terra, 0.001, e)
    # bunting between stalls tops
    # crates and baskets in front
    crate(e, (-0.85, -0.62, 0.06), 1.0, 0.3, M('g_terra', P['terra'], 0.5))
    crate(e, (-0.62, -0.78, 0.06), 0.85, -0.2)
    crate(e, (0.82, -0.66, 0.06), 1.0, -0.4, M('g_gold', '#E2B04A', 0.5))
    cyl('basket', 0.12, 0.12, (0.55, -0.8, 0.12), wood, verts=14, parent=e, r2=0.15, bev=0.01)
    for k in range(4):
        sph('basket_fruit', 0.04, (0.55 + math.cos(k * 1.6) * 0.06, -0.8 + math.sin(k * 1.6) * 0.06, 0.2), M('g_teal', P['teal'], 0.5), e, sub=1, flat=True)
    coin(e, (0.0, -0.75, 1.75))

def snackjam(e):  # parked food truck, Snack Jam toy style: chunky blue truck, striped awning
    blue = M('truck', P['truck'], 0.38); lblue = M('truck_roof', P['truck_roof'], 0.38)
    stripe = M('truck_stripe', P['truck_stripe'], 0.45)
    dark = M('tyre', P['tyre'], 0.7); hub = M('hub', '#C9CCD1', 0.35, 0.4)
    glass = M('truckglass', '#1E2633' if not NIGHT else '#FFD08A', 0.12, emit=1.4 if NIGHT else 0.0)
    white = M('white')
    t = empty('truck', (0, 0, 0.02), e); t.rotation_euler = (0, 0, math.radians(-30))
    # chassis and bumpers
    box('chassis', (0.82, 1.78, 0.14), (0, 0, 0.27), dark, 0.04, t)
    box('bumper_f', (0.86, 0.1, 0.1), (0, 0.92, 0.27), hub, 0.03, t)
    box('bumper_b', (0.86, 0.08, 0.1), (0, -0.92, 0.27), hub, 0.03, t)
    # cargo box, chunky rounded
    box('cargo', (0.9, 1.12, 0.82), (0, -0.3, 0.75), blue, 0.09, t, seg=5)
    box('roof', (0.94, 1.16, 0.1), (0, -0.3, 1.18), lblue, 0.045, t, seg=4)
    # cab with rounded nose
    box('cab', (0.84, 0.56, 0.58), (0, 0.56, 0.63), blue, 0.09, t, seg=5)
    box('hood', (0.8, 0.22, 0.26), (0, 0.86, 0.47), blue, 0.07, t, seg=4)
    box('windshield', (0.66, 0.04, 0.3), (0, 0.835, 0.72), glass, 0.02, t, rot=(math.radians(-8), 0, 0))
    box('grille', (0.5, 0.03, 0.1), (0, 0.975, 0.45), dark, 0.01, t)
    for sx in (-0.28, 0.28):
        cyl('headlight', 0.055, 0.03, (sx, 0.975, 0.56), M('lamp_glow', P['lamp_glow'], 0.2, emit=3.0 if NIGHT else 0.2), rot=(math.radians(90), 0, 0), verts=16, parent=t)
    for sx in (-1, 1):
        box('sidewin', (0.03, 0.3, 0.26), (sx * 0.425, 0.56, 0.72), glass, 0.012, t)
        box('mirror', (0.08, 0.03, 0.06), (sx * 0.47, 0.8, 0.8), dark, 0.01, t)
    # serving window on the left side (-X) with counter flap
    box('serve_frame', (0.03, 0.78, 0.44), (-0.455, -0.3, 0.82), lblue, 0.01, t)
    box('serve', (0.03, 0.7, 0.36), (-0.47, -0.3, 0.82), glass, 0.008, t)
    box('counter_flap', (0.26, 0.76, 0.03), (-0.58, -0.3, 0.64), stripe, 0.01, t)
    # menu board beside window
    box('menu', (0.02, 0.22, 0.3), (-0.46, -0.78, 0.8), M('dark'), 0.005, t)
    # striped awning over serving window (projects -X)
    n = 7; sw = 0.86 / n
    for i in range(n):
        m = blue if i % 2 == 0 else stripe
        yy = -0.3 - 0.43 + sw * (i + 0.5)
        tilt = math.radians(18)
        box('awn', (0.36, sw, 0.025), (-0.63, yy, 1.06), m, 0.006, t, rot=(0, -tilt, 0))
        box('awn_flap', (0.02, sw * 0.96, 0.08), (-0.8, yy, 0.97), m, 0.008, t)
    # roof bucket with scoop (Snack Jam toy)
    cyl('bucket', 0.14, 0.14, (0.08, -0.32, 1.3), white, verts=20, parent=t, r2=0.17, bev=0.015)
    box('bucket_band', (0.35, 0.35, 0.001), (0, 0, -5), white, 0, t)
    sph('scoop', 0.14, (0.08, -0.32, 1.45), M('scoop', '#3E78C2' if not NIGHT else '#5A92D6', 0.35), t, sub=2)
    torus('bucket_handle', 0.17, 0.012, (0.08, -0.32, 1.36), hub, rot=(math.radians(90), 0, 0), parent=t)
    # wheels
    for x in (-0.45, 0.45):
        for y in (0.56, -0.52):
            cyl('wheel', 0.21, 0.13, (x, y, 0.21), dark, rot=(0, math.radians(90), 0), verts=24, parent=t, bev=0.03)
            cyl('hub', 0.1, 0.14, (x, y, 0.21), hub, rot=(0, math.radians(90), 0), verts=18, parent=t, bev=0.01)
            cyl('hubcap', 0.04, 0.15, (x, y, 0.21), blue, rot=(0, math.radians(90), 0), verts=12, parent=t)
    # props: picnic table and cone sign
    pt = empty('picnic', (0.95, -0.55, 0), e); pt.rotation_euler = (0, 0, math.radians(15))
    box('table_top', (0.6, 0.34, 0.035), (0, 0, 0.36), M('wood'), 0.008, pt)
    for sx in (-0.22, 0.22):
        box('table_leg', (0.04, 0.3, 0.36), (sx, 0, 0.18), M('wood2'), 0.006, pt, rot=(0, math.radians(0), 0))
    for sy in (-0.3, 0.3):
        box('bench', (0.6, 0.12, 0.03), (0, sy, 0.2), M('wood'), 0.008, pt)
    coin(e, (-0.55, -0.95, 1.55))

def promptinjection(e):  # glitch tower under scaffolding, in development
    core = M('pi_core', P['pi_core'], 0.45)
    ga = M('pi_a', P['pi_a'], 0.3, emit=3.0 if NIGHT else 1.4)
    gb = M('pi_b', P['pi_b'], 0.3, emit=3.0 if NIGHT else 1.2)
    steel = M('scaffold', P['scaffold'], 0.45, 0.3)
    plank = M('plank', P['plank'], 0.8)
    dark = M('dark')
    box('pad', (1.4, 1.4, 0.06), (0, 0, 0.03), M('cream2'), 0.015, e)
    # core with stacked offset floors
    box('core', (0.62, 0.62, 1.9), (0, 0, 1.0), core, 0.02, e)
    floors = [(0.42, 0.0, 0.0), (0.78, 0.03, -0.02), (1.14, -0.04, 0.03), (1.5, 0.02, 0.0), (1.86, 0, 0)]
    for i, (z, ox, oy) in enumerate(floors):
        box('floor_band', (0.68, 0.68, 0.05), (ox, oy, z), M('metal', P['metal'], 0.4, 0.5), 0.008, e)
    # glitch slices offset sideways, emissive
    box('gl1', (0.7, 0.66, 0.12), (0.14, 0.0, 1.32), ga, 0.006, e)
    box('gl2', (0.68, 0.66, 0.09), (-0.12, -0.02, 0.6), gb, 0.006, e)
    box('gl3', (0.26, 0.12, 0.08), (0.5, 0.22, 1.62), ga, 0.004, e)
    box('gl4', (0.18, 0.1, 0.06), (-0.46, -0.26, 1.05), gb, 0.004, e)
    box('gl5', (0.4, 0.05, 0.05), (0.1, -0.34, 1.7), ga, 0.004, e)
    # windows on core (dark / lit)
    for z in (0.95, 1.5):
        box('pi_win', (0.3, 0.02, 0.16), (0, -0.315, z), ga if z > 1 else gb, 0.004, e)
    # antenna
    cyl('antenna', 0.015, 0.5, (0, 0, 2.2), M('metal'), verts=8, parent=e)
    sph('antenna_tip', 0.04, (0, 0, 2.46), gb, e, sub=1)
    # scaffolding: 4 sides, poles + ledgers + diagonal braces
    S = 0.56
    H = 2.25
    for sx in (-S, S):
        for sy in (-S, S):
            cyl('scaffold_pole', 0.022, H, (sx, sy, H / 2 + 0.05), steel, verts=10, parent=e)
    for z in (0.6, 1.15, 1.7, 2.22):
        for sy in (-S, S):
            cyl('ledger', 0.016, 2 * S, (0, sy, z), steel, rot=(0, math.radians(90), 0), verts=8, parent=e)
        for sx in (-S, S):
            cyl('ledger', 0.016, 2 * S, (sx, 0, z), steel, rot=(math.radians(90), 0, 0), verts=8, parent=e)
    # diagonal braces on front and right
    L = math.hypot(2 * S, 0.55)
    ang = math.atan2(0.55, 2 * S)
    for z in (0.6, 1.15, 1.7):
        cyl('brace', 0.012, L, (0, -S - 0.01, z + 0.275), steel, rot=(0, math.radians(90) - ang, 0), verts=6, parent=e)
        cyl('brace', 0.012, L, (S + 0.01, 0, z + 0.275), steel, rot=(math.radians(90) - ang, 0, 0), verts=6, parent=e)
    # plank decks
    for z, yy in ((1.15, -0.4), (1.7, 0.4)):
        for k in range(3):
            box('plank', (2 * S - 0.06, 0.09, 0.025), (0, yy - 0.1 + k * 0.1, z + 0.03), plank, 0.004, e)
    # ladder on left side
    for sx in (-0.06, 0.06):
        cyl('ladder_rail', 0.01, 1.2, (-S - 0.08, sx, 0.62), steel, verts=6, parent=e)
    for k in range(6):
        cyl('rung', 0.008, 0.12, (-S - 0.08, 0, 0.12 + k * 0.19), steel, rot=(math.radians(90), 0, 0), verts=6, parent=e)
    # site props: barrier, cones, materials
    for x in (-0.5, 0.5):
        box('barrier_leg', (0.04, 0.04, 0.36), (x, -0.95, 0.18), steel, 0.005, e)
    box('barrier', (1.2, 0.04, 0.12), (0, -0.95, 0.32), M('white'), 0.006, e)
    for k in range(5):
        box('barrier_stripe', (0.1, 0.045, 0.12), (-0.48 + k * 0.24, -0.95, 0.32), M('terra'), 0.002, e, rot=(0, math.radians(25), 0))
    for x, y in ((0.78, -0.7), (0.9, -0.45)):
        cyl('cone', 0.07, 0.2, (x, y, 0.12), M('terra'), verts=14, parent=e, r2=0.012)
        box('cone_base', (0.16, 0.16, 0.02), (x, y, 0.02), M('terra'), 0.004, e)
    crate(e, (-0.85, 0.55, 0.05), 0.9, 0.2)
    coin(e, (0.0, -0.8, 2.75))

def threads(e):  # post office / comms: small building, mailbox, antenna mast with dish
    cream = M('cream'); cream2 = M('cream2'); white = M('white')
    terra = M('terra', P['terra'], 0.6); teal = M('teal', P['teal'], 0.5)
    red = M('postred', '#B8453C' if not NIGHT else '#C9554A', 0.5)
    frame = teal
    box('plinth', (1.35, 1.1, 0.07), (0, 0, 0.035), cream2, 0.015, e)
    box('step', (0.36, 0.14, 0.035), (0, -0.6, 0.018), cream2, 0.008, e)
    box('house', (1.15, 0.9, 0.78), (0, 0, 0.46), cream, 0.03, e)
    # band
    box('band', (1.19, 0.94, 0.06), (0, 0, 0.84), terra, 0.012, e)
    hip_roof('roof', 1.15, 0.9, 0.42, (0, 0, 0.87), terra, e, over=0.1, ridge=0.4, bev=0.02)
    # door + windows
    box('door_f', (0.28, 0.035, 0.56), (0, -0.455, 0.35), frame, 0.008, e)
    box('door', (0.22, 0.03, 0.5), (0, -0.47, 0.32), M('wood2'), 0.006, e)
    sph('knob', 0.016, (0.07, -0.49, 0.33), M('gold'), e, sub=1)
    for x in (-0.36, 0.36):
        win_frame(e, (x, -0.455, 0.5), 0.22, 0.26, frame, depth=0.03, name='pwin')
    win_frame(e, (0.58, 0.0, 0.5), 0.26, 0.26, frame, depth=0.03, axis='x+', name='pwin')
    # small dormer
    box('dormer', (0.26, 0.22, 0.2), (0, -0.3, 1.02), cream, 0.012, e)
    gable_roof('dormer_roof', 0.26, 0.22, 0.12, (0, -0.3, 1.12), terra, e, over=0.04)
    box('dormer_win', (0.14, 0.02, 0.12), (0, -0.415, 1.02), glass_mat(), 0.004, e)
    # sign board above door
    box('sign', (0.5, 0.03, 0.12), (0, -0.47, 0.76), teal, 0.008, e)
    text3d('sign_txt', 'POST', 0.075, (0, -0.49, 0.76), M('signtext', '#FBF6EC' if not NIGHT else '#FFD79A', 0.4, emit=1.5 if NIGHT else 0.0), e, font=FONT)
    # mailbox
    cyl('postbox', 0.12, 0.44, (0.82, -0.3, 0.22), red, verts=20, parent=e, bev=0.01)
    sph('posttop', 0.12, (0.82, -0.3, 0.44), red, e, scale=(1, 1, 0.7), sub=2)
    box('slot', (0.12, 0.02, 0.025), (0.82, -0.415, 0.36), M('dark'), 0.003, e)
    # comms mast with dish on the roof
    cyl('mast', 0.02, 0.9, (0.3, 0.2, 1.45), M('metal', P['metal'], 0.4, 0.6), verts=10, parent=e)
    for z in (1.3, 1.55):
        box('mast_cross', (0.22, 0.02, 0.02), (0.3, 0.2, z), M('metal'), 0.003, e)
    dish = sph('dish', 0.17, (0.3, 0.12, 1.72), white, e, scale=(1, 0.35, 1), sub=3, rot=(math.radians(60), 0, 0))
    cyl('dish_feed', 0.012, 0.16, (0.3, 0.02, 1.78), M('metal'), rot=(math.radians(30), 0, 0), verts=6, parent=e)
    sph('mast_tip', 0.035, (0.3, 0.2, 1.92), M('pi_b', P['pi_b'], 0.3, emit=3.0 if NIGHT else 0.6), e, sub=1)
    # envelopes / parcels by door
    box('parcel', (0.16, 0.12, 0.1), (-0.3, -0.62, 0.05), M('plank', P['plank'], 0.8), 0.008, e, rot=(0, 0, 0.3))
    coin(e, (-0.55, -0.85, 1.35))

def ycdir(e):  # little startup garage
    cream = M('cream'); cream2 = M('cream2')
    orange = M('yc', '#E8743B' if not NIGHT else '#F08A4B', 0.5, emit=1.2 if NIGHT else 0.05)
    teal = M('teal', P['teal'], 0.5)
    roof_m = M('teal2', P['teal2'], 0.55)
    box('drive', (1.5, 1.5, 0.04), (0, -0.2, 0.02), M('path', P['path'], 0.9), 0.01, e)
    box('garage', (1.3, 1.0, 0.82), (0, 0.05, 0.45), cream, 0.03, e)
    gable_roof('roof', 1.3, 1.0, 0.42, (0, 0.05, 0.86), roof_m, e, over=0.1, bev=0.02)
    # gable end trim (front faces -Y): triangular board
    # garage door, partially open with panel lines
    box('gdoor_f', (0.82, 0.03, 0.64), (-0.14, -0.455, 0.36), cream2, 0.008, e)
    box('gdoor', (0.74, 0.03, 0.56), (-0.14, -0.47, 0.34), M('white'), 0.006, e)
    for z in (0.16, 0.28, 0.4, 0.52):
        box('groove', (0.74, 0.012, 0.012), (-0.14, -0.49, z), cream2, 0.002, e)
    for x in (-0.32, 0.04):
        box('gwin', (0.26, 0.012, 0.08), (x, -0.49, 0.57), glass_mat(), 0.003, e)
    # side door orange
    box('sdoor', (0.24, 0.03, 0.58), (0.44, -0.455, 0.33), orange, 0.008, e)
    sph('knob', 0.016, (0.36, -0.475, 0.33), M('gold'), e, sub=1)
    # orange square sign with Y in gable
    box('ysign', (0.3, 0.04, 0.3), (-0.14, -0.46, 1.0), orange, 0.02, e)
    text3d('y', 'Y', 0.24, (-0.14, -0.485, 1.0), M('white'), e, font=FONT)
    # side window
    win_frame(e, (0.655, 0.1, 0.5), 0.26, 0.26, teal, depth=0.03, axis='x+', name='gwin')
    # props: boxes, whiteboard, plant, bike-ish
    crate(e, (-0.85, -0.55, 0.04), 0.9, 0.2)
    box('cardbox', (0.22, 0.2, 0.18), (-0.8, -0.25, 0.13), M('plank', P['plank'], 0.8), 0.01, e, rot=(0, 0, -0.3))
    box('cardbox2', (0.18, 0.16, 0.14), (-0.78, -0.27, 0.29), M('plank'), 0.01, e, rot=(0, 0, 0.2))
    wb = empty('whiteboard', (0.85, -0.6, 0.04), e); wb.rotation_euler = (0, 0, math.radians(-20))
    box('wb', (0.44, 0.025, 0.32), (0, 0, 0.5), M('white'), 0.006, wb)
    for sx in (-0.18, 0.18):
        cyl('wb_leg', 0.012, 0.36, (sx, 0.02, 0.18), M('metal'), verts=6, parent=wb)
    box('wb_line', (0.26, 0.005, 0.015), (-0.04, -0.015, 0.56), teal, 0.001, wb)
    box('wb_line', (0.18, 0.005, 0.015), (-0.08, -0.015, 0.5), M('terra'), 0.001, wb)
    box('wb_line', (0.3, 0.005, 0.015), (-0.02, -0.015, 0.44), orange, 0.001, wb)
    planter(e, (0.78, -0.1, 0.04), 0.9)
    coin(e, (0.35, -0.95, 1.55))

# ---------------- placement ----------------
BUILD = dict(profinwealth=profinwealth, wysely=wysely, medsaver=medsaver, snackjam=snackjam,
             promptinjection=promptinjection, threads=threads, ycdir=ycdir)
LM_SCALE = 1.18
anchors = {}
for name, (lat, lon, yaw) in LM.items():
    e = place(name, lat, lon, yaw)
    s = empty(name + '_s', parent=e); s.scale = (LM_SCALE,) * 3
    BUILD[name](s)
    anchors[name] = e

# ---------------- paths ----------------
def slerp(a, b, t):
    d = max(-1.0, min(1.0, a.dot(b)))
    o = math.acos(d)
    if o < 1e-6: return a.copy()
    return (a * math.sin((1 - t) * o) + b * math.sin(t * o)) / math.sin(o)

path_m = M('path', P['path'], 0.9)
edge_m = M('path_edge', P['path_edge'], 0.9)
LINKS = [('ycdir', 'profinwealth'), ('ycdir', 'medsaver'), ('ycdir', 'wysely'),
         ('profinwealth', 'snackjam'), ('snackjam', 'medsaver'), ('medsaver', 'wysely'),
         ('medsaver', 'threads'), ('snackjam', 'threads'), ('threads', 'promptinjection'),
         ('promptinjection', 'wysely'), ('promptinjection', 'medsaver')]

def ribbon(name, pts, width, lift, m):
    verts, faces = [], []
    for i, p in enumerate(pts):
        n = p.normalized()
        if i == 0: d = pts[1] - pts[0]
        elif i == len(pts) - 1: d = pts[-1] - pts[-2]
        else: d = pts[i + 1] - pts[i - 1]
        side = n.cross(d).normalized()
        c = n * (R + lift)
        verts.append(tuple(c + side * width / 2)); verts.append(tuple(c - side * width / 2))
    for i in range(len(pts) - 1):
        a = 2 * i
        faces.append((a, a + 1, a + 3, a + 2))
    return mesh_obj(name, verts, faces, m)

for a, b in LINKS:
    pa = ll(LM[a][0], LM[a][1]); pb = ll(LM[b][0], LM[b][1])
    n = 28
    pts = [slerp(pa, pb, i / n) for i in range(n + 1)]
    pts = pts[2:-2]
    ribbon('path_edge', pts, 0.30, 0.012, edge_m)
    ribbon('path', pts, 0.22, 0.02, path_m)

# ---------------- scatter props ----------------
lm_dirs = [ll(v[0], v[1]) for v in LM.values()]
path_pts = []
for a, b in LINKS:
    pa = ll(LM[a][0], LM[a][1]); pb = ll(LM[b][0], LM[b][1])
    path_pts += [slerp(pa, pb, i / 20) for i in range(21)]

def ang(a, b):
    return math.degrees(math.acos(max(-1, min(1, a.dot(b)))))

def free_spots(count, min_lm, min_path, seed, lat_range=(-60, 80)):
    random.seed(seed)
    out = []
    tries = 0
    while len(out) < count and tries < 4000:
        tries += 1
        lat = random.uniform(*lat_range); lon = random.uniform(-180, 180)
        if not (-175 < lon < -5): continue
        d = ll(lat, lon)
        if any(ang(d, l) < min_lm for l in lm_dirs): continue
        if any(ang(d, p) < min_path for p in path_pts): continue
        if any(ang(d, ll(o[0], o[1])) < 9 for o in out): continue
        out.append((lat, lon))
    return out

def tree(e, kind, s=1.0, seed=0):
    bark = M('bark', P['bark'], 0.85)
    random.seed(seed)
    cols = [M('leaf%d' % i, c, 0.85) for i, c in enumerate(P['leaf'])]
    if kind == 'pine':
        cyl('trunk', 0.035 * s, 0.22 * s, (0, 0, 0.11 * s), bark, verts=8, parent=e)
        for k, (r, h, z) in enumerate(((0.26, 0.34, 0.34), (0.21, 0.32, 0.56), (0.15, 0.3, 0.76))):
            c = cyl('pine', r * s, h * s, (0, 0, z * s), cols[(k + seed) % 4], verts=7, parent=e, r2=0.0, sm=False)
            c.rotation_euler = (0, 0, random.random() * 3)
    elif kind == 'round':
        cyl('trunk', 0.04 * s, 0.3 * s, (0, 0, 0.15 * s), bark, verts=8, parent=e, r2=0.03 * s)
        sph('canopy', 0.22 * s, (0, 0, 0.44 * s), cols[seed % 4], e, scale=(1, 1, 0.9), sub=2, flat=True, rot=(random.random(), random.random(), random.random()))
        sph('canopy', 0.15 * s, (0.12 * s, 0.05 * s, 0.36 * s), cols[(seed + 1) % 4], e, sub=1, flat=True)
        sph('canopy', 0.13 * s, (-0.1 * s, -0.06 * s, 0.38 * s), cols[(seed + 2) % 4], e, sub=1, flat=True)
    else:
        cyl('trunk', 0.03 * s, 0.12 * s, (0, 0, 0.06 * s), bark, verts=8, parent=e)
        sph('cypress', 0.12 * s, (0, 0, 0.42 * s), M('leaf3', P['leaf'][3], 0.85), e, scale=(1, 1, 2.6), sub=2, flat=True)

spots = free_spots(26, 17, 5.5, 5)
for i, (lat, lon) in enumerate(spots):
    e = place('tree', lat, lon, random.uniform(0, 360))
    kind = ['pine', 'round', 'round', 'cypress', 'pine'][i % 5]
    tree(e, kind, random.uniform(0.8, 1.2), i)

for i, (lat, lon) in enumerate(free_spots(16, 14, 4.5, 9)):
    e = place('bush', lat, lon)
    bush_at(e, (0, 0, 0), random.uniform(0.08, 0.13), i)

rock_m = [M('rock', P['rock'], 0.9), M('rock2', P['rock2'], 0.9)]
for i, (lat, lon) in enumerate(free_spots(12, 14, 4.5, 13)):
    e = place('rock', lat, lon, random.uniform(0, 360))
    s = random.uniform(0.08, 0.16)
    sph('rock', s, (0, 0, s * 0.45), rock_m[i % 2], e, scale=(1.2, 0.9, 0.75), sub=1, flat=True, rot=(random.random(), random.random(), random.random()))
    if i % 2 == 0:
        sph('rock', s * 0.6, (s * 1.1, s * 0.3, s * 0.3), rock_m[(i + 1) % 2], e, scale=(1, 0.9, 0.7), sub=1, flat=True)

water = M('water', P['water'], 0.15)
wedge = M('water_edge', P['water_edge'], 0.8)
for i, (lat, lon) in enumerate([(-34, -150), (8, -168), (-40, -40), (46, -20)]):
    e = place('lake', lat, lon, i * 40)
    o = cyl('shore', 0.62, 0.03, (0, 0, 0.0), wedge, verts=11, parent=e, sm=False)
    o.scale = (1.25, 0.9, 1)
    o = cyl('lake', 0.55, 0.035, (0, 0, 0.012), water, verts=11, parent=e, sm=False)
    o.scale = (1.25, 0.9, 1)
    for k in range(3):
        sph('shore_rock', 0.06, (math.cos(k * 2.1) * 0.75, math.sin(k * 2.1) * 0.55, 0.03), rock_m[k % 2], e, scale=(1.2, 1, 0.7), sub=1, flat=True)

def lamp(e):
    lm = M('lamp', P['lamp'], 0.5, 0.3)
    glow = M('lamp_glow', P['lamp_glow'], 0.3, emit=P['lamp_emit'])
    cyl('lamp_base', 0.05, 0.06, (0, 0, 0.03), lm, verts=12, parent=e, bev=0.008)
    cyl('lamp_pole', 0.016, 0.7, (0, 0, 0.38), lm, verts=10, parent=e)
    cyl('lamp_collar', 0.03, 0.03, (0, 0, 0.72), lm, verts=10, parent=e)
    box('lamp_head', (0.1, 0.1, 0.13), (0, 0, 0.8), glow, 0.015, e)
    cyl('lamp_cap', 0.085, 0.05, (0, 0, 0.89), lm, verts=4, parent=e, r2=0.0, sm=False)
    if NIGHT:
        bpy.ops.object.light_add(type='POINT', location=(0, 0, 0.8))
        L = bpy.context.object; L.parent = e; L.location = (0, 0, 0.8)
        L.data.energy = 6; L.data.color = hx('#FFC98A'); L.data.shadow_soft_size = 0.1

def bench(e):
    wood = M('wood', P['wood'], 0.75); metal = M('lamp', P['lamp'], 0.5, 0.3)
    for y in (-0.07, 0.0, 0.07):
        box('seat_slat', (0.46, 0.055, 0.025), (0, y, 0.2), wood, 0.006, e)
    for z in (0.3, 0.38):
        box('back_slat', (0.46, 0.022, 0.055), (0, 0.1, z), wood, 0.006, e, rot=(math.radians(-8), 0, 0))
    for sx in (-0.19, 0.19):
        box('bench_leg', (0.025, 0.2, 0.2), (sx, 0, 0.1), metal, 0.005, e)
        box('bench_backpost', (0.025, 0.025, 0.22), (sx, 0.1, 0.3), metal, 0.005, e)

lamp_spots = []
bench_spots = []
cand = []
for a, b in LINKS:
    pa = ll(LM[a][0], LM[a][1]); pb = ll(LM[b][0], LM[b][1])
    for t in (0.35, 0.5, 0.65):
        p = slerp(pa, pb, t)
        d = (slerp(pa, pb, t + 0.02) - slerp(pa, pb, t - 0.02)).normalized()
        side = p.cross(d).normalized()
        cand.append((p, side))
random.seed(21); random.shuffle(cand)
used = []
for p, side in cand:
    if len(lamp_spots) >= 7: break
    q = (p + side * 0.075).normalized()
    if any(ang(q, u) < 16 for u in used): continue
    if any(ang(q, l) < 15 for l in lm_dirs): continue
    lamp_spots.append(q); used.append(q)
for p, side in cand:
    if len(bench_spots) >= 4: break
    q = (p - side * 0.08).normalized()
    if any(ang(q, u) < 14 for u in used): continue
    if any(ang(q, l) < 15 for l in lm_dirs): continue
    bench_spots.append((q, p)); used.append(q)

def place_dir(name, n):
    e = empty(name); e.location = n * R
    e.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    return e

for q in lamp_spots:
    lamp(place_dir('lamp', q))
for q, p in bench_spots:
    e = place_dir('bench', q)
    up = q
    to_path = (p - q); to_path = (to_path - up * to_path.dot(up)).normalized()
    x_axis = e.rotation_euler.to_matrix() @ Vector((1, 0, 0))
    y_axis = e.rotation_euler.to_matrix() @ Vector((0, 1, 0))
    want = -to_path
    ang_z = math.atan2(want.dot(x_axis), want.dot(y_axis))
    e.rotation_euler = (e.rotation_euler.to_matrix() @ Matrix.Rotation(-ang_z, 3, 'Z')).to_euler()
    bench(e)

def person(e, col, pose=0):
    skin = M('skin', '#E8B894' if not NIGHT else '#C99A78', 0.6)
    body = M('person_' + col, col, 0.7)
    pants = M('pants', '#4A4E66' if not NIGHT else '#2E3248', 0.8)
    for sx in (-0.025, 0.025):
        cyl('leg', 0.018, 0.09, (sx, 0.0, 0.045), pants, verts=8, parent=e)
    cyl('body', 0.045, 0.11, (0, 0, 0.145), body, verts=12, parent=e, r2=0.038, bev=0.01)
    for sx in (-0.052, 0.052):
        cyl('arm', 0.013, 0.09, (sx, 0, 0.15), body, verts=6, parent=e, rot=(math.radians(pose), 0, 0))
    sph('head', 0.04, (0, 0, 0.235), skin, e, sub=2)

ppl_cols = P['people']
random.seed(33)
placed = 0
for p, side in cand:
    if placed >= 6: break
    q = (p + side * random.choice((-0.015, 0.015))).normalized()
    if any(ang(q, u) < 10 for u in used): continue
    if any(ang(q, l) < 13 for l in lm_dirs): continue
    e = place_dir('person', q)
    e.scale = (1.15, 1.15, 1.15)
    person(e, ppl_cols[placed % len(ppl_cols)], random.choice((-15, 0, 15)))
    used.append(q); placed += 1

cloud_m = M('cloud', P['cloud'], 0.95, emit=0.15 if NIGHT else 0.0)
random.seed(44)
cloud_specs = [(-20, -190, 1.0), (55, -200, 0.8), (-45, 10, 0.9), (30, 15, 1.1), (70, -60, 0.7), (-10, -20, 0.6), (5, 170, 0.9)]
for i, (lat, lon, s) in enumerate(cloud_specs):
    n = ll(lat, lon)
    e = empty('cloud'); e.location = n * (R + 1.6 + random.uniform(0, 0.6))
    e.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    for k in range(5):
        r = random.uniform(0.22, 0.38) * s
        sph('puff', r, ((k - 2) * 0.28 * s, random.uniform(-0.1, 0.1), random.uniform(-0.05, 0.12) * s), cloud_m, e, scale=(1.2, 1.0, 0.7), sub=2, flat=True, rot=(random.random(), random.random(), random.random()))

# ---------------- lighting & world ----------------
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (*P['world'], 1); bg.inputs['Strength'].default_value = P['world_e']

def sun(name, rot, energy, color, angle):
    bpy.ops.object.light_add(type='SUN', rotation=rot)
    L = bpy.context.object; L.name = name; L.data.energy = energy; L.data.color = color
    L.data.angle = math.radians(angle)
if not NIGHT:
    sun('key', (math.radians(55), math.radians(-20), math.radians(-40)), P['sun_e'], P['sun'], 12)
    sun('fill', (math.radians(70), math.radians(10), math.radians(150)), P['fill_e'], P['fill'], 30)
else:
    sun('key', (math.radians(50), math.radians(-20), math.radians(-35)), P['sun_e'], P['sun'], 8)
    sun('fill', (math.radians(60), math.radians(10), math.radians(160)), P['fill_e'], P['fill'], 30)

if NIGHT:
    sm = M('star', '#FFF4DC', 0.5, emit=8)
    sm2 = M('star2', '#BFD8FF', 0.5, emit=5)
    random.seed(3)
    for i in range(220):
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if v.length < 0.1: continue
        v = v.normalized() * random.uniform(22, 34)
        if v.y < -6: continue
        sph('star', random.uniform(0.025, 0.07), v, sm if random.random() < 0.7 else sm2, sub=1)


# ================= DEEP SPACE relight (v5) =================
SPACE = True
OUT = '/workspace/portfolio-src/concepts-v5-space/'

def _set_emit(name, strength, col=None):
    m = bpy.data.materials.get(name)
    if not m: return
    b = m.node_tree.nodes.get('Principled BSDF')
    if not b: return
    b.inputs['Emission Strength'].default_value = strength
    c = col if col else b.inputs['Base Color'].default_value[:3]
    b.inputs['Emission Color'].default_value = (*c, 1)

# windows and signs glow warm, as if the city lights are on at the night side of space
_set_emit('glass', 4.5, hx('#FFD08A'))
_set_emit('lamp_glow', 7.0, hx('#FFD79A'))
_set_emit('gold', 1.2)
_set_emit('gold2', 0.9)
_set_emit('cross', 2.6)
_set_emit('signbg', 1.4)
_set_emit('signbg2', 0.8)
_set_emit('tag', 1.2)
_set_emit('truckglass', 1.6, hx('#FFD08A'))
_set_emit('cloud', 0.0)
cm = bpy.data.materials.get('cloud')
if cm:
    cm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*hx('#E9E4F2'), 1)

# lights: remove old suns, add warm key, cool rim, soft cool fill
for o in list(bpy.data.objects):
    if o.type == 'LIGHT' and o.name in ('key', 'fill'):
        bpy.data.objects.remove(o, do_unlink=True)
def sun2(name, direction_from, energy, color, angle):
    bpy.ops.object.light_add(type='SUN')
    L = bpy.context.object; L.name = name
    d = Vector(direction_from).normalized()
    L.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    L.data.energy = energy; L.data.color = color; L.data.angle = math.radians(angle)
    return L
# direction_from = where the light comes FROM
sun2('sun_key', (-0.75, -0.55, 0.55), 4.2, (1.0, 0.80, 0.58), 3.0)
sun2('rim_cool', (0.95, 0.35, 0.15), 7.0, (0.42, 0.62, 1.0), 2.0)
sun2('fill_cool', (0.2, -1.0, -0.3), 0.35, (0.55, 0.62, 1.0), 40)
bg.inputs['Color'].default_value = (*hx('#1A1F4A'), 1); bg.inputs['Strength'].default_value = 0.35

# atmosphere shell: fresnel rim, additive-ish
atm = bpy.data.materials.new('atmosphere'); atm.use_nodes = True
nt_ = atm.node_tree
for n in list(nt_.nodes): nt_.nodes.remove(n)
out_ = nt_.nodes.new('ShaderNodeOutputMaterial')
lw = nt_.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.32
ramp = nt_.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
em = nt_.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*hx('#6FA8FF'), 1); em.inputs['Strength'].default_value = 3.2
tr = nt_.nodes.new('ShaderNodeBsdfTransparent')
mx = nt_.nodes.new('ShaderNodeMixShader')
nt_.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
nt_.links.new(ramp.outputs['Color'], mx.inputs['Fac'])
nt_.links.new(tr.outputs['BSDF'], mx.inputs[1])
nt_.links.new(em.outputs['Emission'], mx.inputs[2])
nt_.links.new(mx.outputs['Shader'], out_.inputs['Surface'])
atm.surface_render_method = 'BLENDED'
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=R * 1.045)
a_ = bpy.context.object; a_.name = 'atmosphere'; a_.data.materials.append(atm)
for p in a_.data.polygons: p.use_smooth = True
a_.visible_shadow = False

# outer halo shell, very soft
halo = atm.copy(); halo.name = 'halo'
halo.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.9
halo.node_tree.nodes['Layer Weight'].inputs['Blend'].default_value = 0.15
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=R * 1.16)
h_ = bpy.context.object; h_.name = 'halo'; h_.data.materials.append(halo)
for p in h_.data.polygons: p.use_smooth = True
h_.visible_shadow = False

# ---------------- camera ----------------
bpy.ops.object.camera_add()
cam = bpy.context.object; sc.camera = cam
if VIEW == 'desktop':
    cam.data.lens = 50
    cam.location = (0.0, -31.0, 1.2); tgt = Vector((-3.5, 0, -0.1))
    RX, RY = 1440, 900
elif VIEW == 'mobile':
    cam.data.lens = 40
    cam.location = (0.0, -27.0, 0.9); tgt = Vector((0.0, 0, 0.1))
    RX, RY = 780, 1688
else:
    cam.data.lens = 70
    m = anchors['medsaver']
    bpy.context.view_layer.update()
    c = m.matrix_world.translation
    mw = m.matrix_world.to_3x3()
    n = (mw @ Vector((0, 0, 1))).normalized(); f = (mw @ Vector((0, -1, 0))).normalized(); rt = (mw @ Vector((1, 0, 0))).normalized()
    cam.location = tuple(c + f * 8.6 + n * 5.6 - rt * 2.8)
    tgt = c + n * 0.75 - f * 0.1 - rt * 0.1
    DETAIL_UP = n
    RX, RY = 1600, 1000
d = (tgt - Vector(cam.location)).normalized()
if VIEW == 'detail':
    z_ax = -d
    x_ax = DETAIL_UP.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    cam.rotation_euler = Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()
else:
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.render.resolution_percentage = 100

# ---------------- render settings ----------------
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 96 if VIEW != 'detail' else 128
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.render.film_transparent = True

sc.use_nodes = True
nt = sc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
rl = nt.nodes.new('CompositorNodeRLayers')
gl = nt.nodes.new('CompositorNodeGlare')
items = [i.identifier for i in gl.bl_rna.properties['glare_type'].enum_items]
gl.glare_type = 'BLOOM' if 'BLOOM' in items else 'FOG_GLOW'
gl.quality = 'HIGH'
try:
    gl.threshold = 1.0 if not NIGHT else 0.8
except Exception:
    pass
mix = nt.nodes.new('CompositorNodeMixRGB'); mix.blend_type = 'ADD'
mix.inputs['Fac'].default_value = 0.18 if not NIGHT else 0.45
comp = nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl.outputs['Image'], gl.inputs['Image'])
nt.links.new(rl.outputs['Image'], mix.inputs[1])
nt.links.new(gl.outputs['Image'], mix.inputs[2])
nt.links.new(mix.outputs['Image'], comp.inputs['Image'])

os.makedirs(OUT + 'renders', exist_ok=True)
sc.render.filepath = OUT + 'renders/space-%s.png' % (VIEW)
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'space-%s-%s.blend' % (PAL, VIEW))
bpy.ops.render.render(write_still=True)

bpy.context.view_layer.update()
out = {}
for name, e in anchors.items():
    top = e.matrix_world @ Vector((0, 0, 1.6))
    base = e.matrix_world.translation
    for key, p in (('top', top), ('base', base)):
        co = world_to_camera_view(sc, cam, p)
        out[name + '_' + key] = [round(co.x * RX, 1), round((1 - co.y) * RY, 1), round(co.z, 2)]
pc = world_to_camera_view(sc, cam, Vector((0, 0, 0)))
out['center'] = [round(pc.x * RX, 1), round((1 - pc.y) * RY, 1)]
json.dump(out, open(OUT + 'renders/%s-%s-anchors.json' % (PAL, VIEW), 'w'), indent=1)
print('rendered', sc.render.filepath)
