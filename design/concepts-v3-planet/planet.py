"""Pocket Planet: low-poly planet with 7 project landmarks.
Usage: blender -b --python planet.py -- <day|night> <desktop|mobile> [open]
Saves renders/<state>-<view>[-open].png and pocket-planet.blend
"""
import bpy, math, sys, os
from mathutils import Vector, Euler
sys.path.append('/workspace/portfolio-src/concepts-v2/blender')
from bl import reset, mat, box, cyl, sphere, torus, empty, plane

OUT = '/workspace/portfolio-src/concepts-v3-planet/'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['day', 'desktop']
STATE = args[0]; VIEW = args[1]; OPEN = len(args) > 2 and args[2] == 'open'
NIGHT = STATE == 'night'

sc = reset()
R = 3.0

def flat(o):
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_flat()
    return o

# ---------- planet ----------
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=R)
planet = bpy.context.object; planet.name = 'planet'
flat(planet)
grass = mat('grass', (0.36, 0.66, 0.30), 0.85)
grass2 = mat('grass2', (0.30, 0.58, 0.26), 0.85)
sand = mat('sand', (0.86, 0.76, 0.52), 0.9)
planet.data.materials.append(grass); planet.data.materials.append(grass2); planet.data.materials.append(sand)
import random
random.seed(7)
for p in planet.data.polygons:
    c = p.center
    r = random.random()
    p.material_index = 2 if (c.z < -1.6 and r < 0.7) else (1 if r < 0.3 else 0)

# water patches: flattened discs slightly above surface
water = mat('water', (0.25, 0.55, 0.80), 0.25)
def surface_obj(name, lat, lon, build):
    e = empty(name)
    la, lo = math.radians(lat), math.radians(lon)
    n = Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))
    e.location = n * R
    e.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    if build.__name__ in ('tree', 'lake'):
        build(e)
    else:
        s = empty(name + '_scale', parent=e); s.scale = (1.3, 1.3, 1.3)
        build(s)
    return e

def lake(e):
    o = cyl('lake', 0.75, 0.06, (0, 0, 0.0), water, verts=9, parent=e)
    o.scale = (1.3, 0.9, 1)
    flat(o)

# ---------- helpers for landmarks ----------
def on(parent, o):
    o.parent = parent
    return o

CREAM = lambda: mat('cream', (0.95, 0.91, 0.80), 0.6)
WHITE = lambda: mat('white', (0.96, 0.96, 0.95), 0.5)

def windows(parent, xs, zs, y, w=0.14, h=0.18, col=(1.0, 0.85, 0.45), name='win'):
    m = mat(name + '_lit', col, 0.3, emit=2.5 if NIGHT else 0.15)
    for x in xs:
        for z in zs:
            box(name, (w, 0.03, h), (x, y, z), m, 0.0, parent=parent, smooth=False)

def coin(parent, z, collected=False, x=0.0, y=-0.55):
    if collected: return
    gold = mat('gold', (1.0, 0.72, 0.12), 0.25, 0.9, emit=0.5 if NIGHT else 0.15)
    cyl('coin', 0.2, 0.06, (x, y, z), gold, rot=(math.radians(90), 0, 0), verts=24, parent=parent)
    torus('coin_rim', 0.15, 0.025, (x, y - 0.035, z), mat('goldrim', (1.0, 0.86, 0.4), 0.25, 0.9), rot=(math.radians(90), 0, 0), parent=parent)

def beacon(parent, z, col):
    if not NIGHT: return
    m = mat('beam', col, 0.3, emit=4.0)
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else None
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Alpha'].default_value = 0.55
    cyl('beacon', 0.035, 3.2, (0, 0, z + 1.6), m, verts=10, r2=0.13, parent=parent)
    sphere('beacon_orb', 0.13, (0, 0, z + 0.1), mat('orb_' + str(col), col, 0.3, emit=6.0), parent, seg=12)

# ---------- landmarks ----------
def profinwealth(e):  # bank tower
    stone = mat('bank', (0.86, 0.84, 0.78), 0.6)
    navy = mat('navy', (0.10, 0.16, 0.30), 0.5)
    gold = mat('bankgold', (0.85, 0.66, 0.25), 0.35, 0.6)
    box('base', (1.3, 1.0, 0.12), (0, 0, 0.06), stone, 0.02, parent=e)
    box('tower', (0.95, 0.75, 1.9), (0, 0, 1.05), stone, 0.02, parent=e)
    for x in (-0.36, -0.12, 0.12, 0.36):
        cyl('col', 0.05, 0.7, (x, -0.42, 0.47), WHITE(), verts=10, parent=e)
    box('lintel', (1.05, 0.2, 0.1), (0, -0.4, 0.86), stone, 0.01, parent=e)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.78, depth=0.36, location=(0, -0.05, 2.16), rotation=(0, 0, math.radians(45)))
    ped = bpy.context.object; ped.scale = (1, 0.75, 1); ped.data.materials.append(navy); ped.parent = e; flat(ped)
    windows(e, (-0.28, 0, 0.28), (1.15, 1.5, 1.8), -0.38, name='bankwin')
    box('door', (0.22, 0.03, 0.42), (0, -0.385, 0.33), navy, 0, parent=e)
    coin(e, 2.75, NIGHT); beacon(e, 2.35, (1.0, 0.8, 0.4))

def wysely(e):  # deals bazaar
    wood = mat('bwood', (0.62, 0.40, 0.24), 0.7)
    pink = mat('pink', (0.90, 0.22, 0.52), 0.5)
    cols = [pink, CREAM()]
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        box('stall', (0.5, 0.5, 0.45), (x, 0, 0.22), wood, 0.02, parent=e)
        for k in range(4):
            box('awn', (0.14, 0.7, 0.04), (x - 0.21 + k * 0.14, -0.05, 0.78), cols[(k + i) % 2], 0.005, rot=(math.radians(12), 0, 0), parent=e)
        for sx in (-0.22, 0.22):
            cyl('pole', 0.02, 0.8, (x + sx, -0.3, 0.4), wood, verts=6, parent=e)
        sphere('goods', 0.08, (x, -0.05, 0.52), mat('goods%d' % i, [(0.95, 0.75, 0.2), (0.3, 0.6, 0.85), (0.4, 0.7, 0.4)][i], 0.5), e, seg=10)
    box('arch', (1.8, 0.08, 0.22), (0, -0.36, 1.02), pink, 0.02, parent=e)
    coin(e, 1.55, NIGHT); beacon(e, 1.2, (1.0, 0.45, 0.7))

def medsaver(e):  # glowing green pharmacy
    green = mat('pharm', (0.10, 0.55, 0.32), 0.45, emit=0.35 if NIGHT else 0.05)
    lite = mat('pharmlite', (0.55, 0.92, 0.62), 0.4, emit=1.2 if (NIGHT or OPEN) else 0.3)
    box('shop', (1.2, 0.9, 0.95), (0, 0, 0.47), green, 0.04, parent=e)
    box('roof', (1.32, 1.0, 0.12), (0, 0, 1.0), mat('pharmroof', (0.16, 0.66, 0.38), 0.45), 0.03, parent=e)
    # cross sign standing on the front edge of the roof, facing out/up toward the camera
    box('sign', (0.74, 0.1, 0.74), (0, -0.5, 1.42), WHITE(), 0.03, parent=e)
    cross = mat('cross', (0.08, 0.70, 0.36), 0.3, emit=3.0 if (NIGHT or OPEN) else 1.2)
    box('cross_v', (0.16, 0.04, 0.54), (0, -0.56, 1.42), cross, 0, parent=e)
    box('cross_h', (0.54, 0.04, 0.16), (0, -0.56, 1.42), cross, 0, parent=e)
    for sx in (-0.26, 0.26):
        cyl('signpost', 0.025, 0.35, (sx, -0.5, 1.15), WHITE(), verts=6, parent=e)
    win = mat('pharmwin', (0.75, 1.0, 0.8), 0.2, emit=2.0 if NIGHT else 0.4)
    box('window', (0.42, 0.03, 0.45), (-0.28, -0.46, 0.5), win, 0, parent=e)
    box('door', (0.26, 0.03, 0.6), (0.3, -0.46, 0.3), mat('pharmdoor', (0.05, 0.3, 0.18), 0.5), 0, parent=e)
    for i in range(5):
        c = lite if i % 2 == 0 else WHITE()
        box('awn', (0.24, 0.35, 0.04), (-0.48 + i * 0.24, -0.6, 0.8), c, 0.005, rot=(math.radians(20), 0, 0), parent=e)
    # big cross lying on the roof, the face the camera sees
    rc = mat('roofcross', (0.97, 0.99, 0.97), 0.4, emit=1.6 if (NIGHT or OPEN) else 0.25)
    box('roofcross_v', (0.2, 0.66, 0.03), (0, 0.02, 1.075), rc, 0.005, parent=e)
    box('roofcross_h', (0.66, 0.2, 0.03), (0, 0.02, 1.075), rc, 0.005, parent=e)
    coin(e, 1.45, NIGHT, x=0.72, y=-0.7); beacon(e, 1.8, (0.45, 1.0, 0.6))
    if OPEN:
        ring = torus('ring', 1.05, 0.035, (0, 0, 0.04), mat('ring', (1.0, 0.95, 0.6), 0.3, emit=3.0), parent=e)

def snackjam(e):  # parked food truck, Snack Jam toy style
    blue = mat('truckblue', (0.20, 0.45, 0.85), 0.35)
    lblue = mat('trucklblue', (0.45, 0.68, 0.95), 0.35)
    dark = mat('tyre', (0.08, 0.08, 0.09), 0.7)
    hub = mat('hub', (0.75, 0.76, 0.78), 0.4)
    glass = mat('tglass', (0.10, 0.12, 0.16), 0.2)
    t = empty('truck', (0, 0, 0), e); t.rotation_euler = (0, 0, math.radians(-25))
    box('chassis', (0.8, 1.7, 0.14), (0, 0, 0.26), dark, 0.03, parent=t)
    box('cargo', (0.86, 1.1, 0.78), (0, -0.28, 0.72), blue, 0.07, 4, parent=t)
    box('roof', (0.9, 1.14, 0.1), (0, -0.28, 1.13), lblue, 0.04, parent=t)
    box('cab', (0.8, 0.5, 0.55), (0, 0.52, 0.6), blue, 0.07, 4, parent=t)
    box('windshield', (0.66, 0.04, 0.3), (0, 0.775, 0.68), glass, 0.01, parent=t)
    for sx in (-1, 1):
        box('sidewin', (0.03, 0.3, 0.26), (sx * 0.405, 0.52, 0.68), glass, 0.005, parent=t)
    box('serve', (0.03, 0.7, 0.36), (-0.435, -0.28, 0.8), glass, 0.005, parent=t)
    for i in range(6):
        c = blue if i % 2 == 0 else WHITE()
        box('awn', (0.32, 0.14, 0.03), (-0.58, -0.66 + i * 0.15, 1.02), c, 0.004, rot=(0, math.radians(-15), 0), parent=t)
    cyl('bucket', 0.13, 0.12, (0.1, -0.3, 1.24), WHITE(), verts=16, parent=t)
    sphere('scoop', 0.12, (0.1, -0.3, 1.36), mat('scoop', (0.25, 0.55, 0.95), 0.3), t, seg=14)
    for x in (-0.44, 0.44):
        for y in (0.52, -0.5):
            cyl('wheel', 0.2, 0.12, (x, y, 0.2), dark, rot=(0, math.radians(90), 0), verts=18, parent=t)
            cyl('hub', 0.09, 0.13, (x, y, 0.2), hub, rot=(0, math.radians(90), 0), verts=14, parent=t)
    coin(e, 1.95, NIGHT); beacon(e, 1.6, (0.5, 0.7, 1.0))

def promptinjection(e):  # glitching tower under scaffolding, in development
    dark = mat('pidark', (0.12, 0.13, 0.18), 0.5)
    cyan = mat('cyan', (0.25, 0.95, 0.95), 0.3, emit=2.5)
    mag = mat('mag', (0.95, 0.25, 0.75), 0.3, emit=2.0)
    steel = mat('steel', (0.85, 0.62, 0.18), 0.5, 0.4)
    box('core', (0.6, 0.6, 1.7), (0, 0, 0.85), dark, 0.01, parent=e)
    # glitch slices offset sideways
    box('gl1', (0.66, 0.62, 0.16), (0.16, 0.02, 1.25), cyan, 0, parent=e, smooth=False)
    box('gl2', (0.64, 0.62, 0.12), (-0.14, -0.03, 0.7), mag, 0, parent=e, smooth=False)
    box('gl3', (0.3, 0.2, 0.1), (0.45, 0.2, 1.55), cyan, 0, parent=e, smooth=False)
    # scaffolding
    for sx in (-0.5, 0.5):
        for sy in (-0.5, 0.5):
            cyl('scaffold', 0.025, 2.2, (sx, sy, 1.1), steel, verts=6, parent=e)
    for z in (0.55, 1.1, 1.65, 2.15):
        for sy in (-0.5, 0.5):
            box('bar', (1.06, 0.035, 0.035), (0, sy, z), steel, 0, parent=e)
        for sx in (-0.5, 0.5):
            box('bar', (0.035, 1.06, 0.035), (sx, 0, z), steel, 0, parent=e)
    box('plank', (1.0, 0.3, 0.03), (0, -0.35, 1.12), mat('plank', (0.6, 0.45, 0.28), 0.8), 0, parent=e)
    coin(e, 2.65, NIGHT); beacon(e, 2.3, (0.4, 1.0, 1.0))

def threads(e):  # small post office
    red = mat('postred', (0.80, 0.16, 0.16), 0.5)
    wall = mat('postwall', (0.93, 0.88, 0.78), 0.6)
    box('house', (1.0, 0.8, 0.75), (0, 0, 0.37), wall, 0.02, parent=e)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.78, depth=0.42, location=(0, 0, 0.95), rotation=(0, 0, math.radians(45)))
    rf = bpy.context.object; rf.scale = (1, 0.8, 1); rf.data.materials.append(red); rf.parent = e; flat(rf)
    windows(e, (-0.28, 0.28), (0.45,), -0.41, w=0.2, h=0.22, name='postwin')
    box('door', (0.2, 0.03, 0.4), (0, -0.41, 0.2), red, 0, parent=e)
    # post box
    cyl('postbox', 0.12, 0.42, (0.72, -0.25, 0.21), red, verts=14, parent=e)
    sphere('posttop', 0.12, (0.72, -0.25, 0.42), red, e, seg=14, scale=(1, 1, 0.6))
    coin(e, 1.6, NIGHT); beacon(e, 1.25, (1.0, 0.5, 0.5))

def ycdir(e):  # little startup garage
    wall = mat('garwall', (0.80, 0.55, 0.35), 0.7)
    door = mat('gardoor', (0.92, 0.92, 0.90), 0.5)
    orange = mat('orange', (0.98, 0.40, 0.10), 0.5)
    box('garage', (1.2, 0.95, 0.8), (0, 0, 0.4), wall, 0.02, parent=e)
    box('roof', (1.32, 1.05, 0.1), (0, 0, 0.85), mat('garroof', (0.35, 0.36, 0.40), 0.6), 0.02, parent=e)
    box('gdoor', (0.7, 0.03, 0.58), (-0.12, -0.48, 0.29), door, 0, parent=e)
    for z in (0.12, 0.26, 0.4, 0.52):
        box('groove', (0.7, 0.01, 0.015), (-0.12, -0.5, z), mat('groove', (0.6, 0.6, 0.6), 0.6), 0, parent=e)
    box('oside', (0.22, 0.03, 0.58), (0.42, -0.48, 0.29), orange, 0, parent=e)
    box('osign', (0.3, 0.04, 0.3), (0.0, -0.49, 0.7), orange, 0.01, parent=e)
    coin(e, 1.4, NIGHT); beacon(e, 1.0, (1.0, 0.6, 0.3))

# lat, lon chosen so the hero view (camera from -Y) shows them
LM = [
    ('medsaver', 18, -90, medsaver),
    ('profinwealth', 38, -150, profinwealth),
    ('wysely', 30, -30, wysely),
    ('snackjam', -8, -125, snackjam),
    ('promptinjection', -2, -50, promptinjection),
    ('threads', -22, -88, threads),
    ('ycdir', 62, -95, ycdir),
]
for name, lat, lon, fn in LM:
    surface_obj(name, lat, lon, fn)
surface_obj('lake1', 5, -160, lake)
surface_obj('lake2', -30, -20, lake)

# trees
def tree(e):
    cyl('trunk', 0.05, 0.3, (0, 0, 0.15), mat('bark', (0.40, 0.26, 0.15), 0.9), verts=6, parent=e)
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.24, depth=0.6, location=(0, 0, 0.55))
    c = bpy.context.object; c.data.materials.append(mat('pine', (0.16, 0.42, 0.22), 0.8)); c.parent = e; flat(c)
for lat, lon in [(50, -125), (48, -60), (10, -20), (-15, -150), (-35, -60), (25, -175), (70, -150), (-5, -95), (12, -62), (-40, -110), (55, -30)]:
    surface_obj('tree', lat, lon, tree)

# ---------- lighting & world ----------
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
if NIGHT:
    bg.inputs['Color'].default_value = (0.02, 0.03, 0.09, 1); bg.inputs['Strength'].default_value = 1.0
else:
    bg.inputs['Color'].default_value = (0.36, 0.62, 0.90, 1); bg.inputs['Strength'].default_value = 1.0

def sun(name, rot, energy, color):
    bpy.ops.object.light_add(type='SUN', rotation=rot)
    L = bpy.context.object; L.name = name; L.data.energy = energy; L.data.color = color; L.data.angle = math.radians(8)
sun('key', (math.radians(50), math.radians(-15), math.radians(-35)), 1.2 if NIGHT else 3.2, (0.55, 0.65, 1.0) if NIGHT else (1.0, 0.95, 0.86))
sun('fill', (math.radians(65), 0, math.radians(140)), 0.4 if NIGHT else 1.0, (0.7, 0.8, 1.0))

# stars at night
if NIGHT:
    sm = mat('star', (1, 1, 1), 0.5, emit=6)
    random.seed(3)
    for i in range(140):
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if v.length < 0.1: continue
        v = v.normalized() * random.uniform(18, 26)
        if v.y < -4:  # keep behind planet from camera side
            sphere('star', random.uniform(0.04, 0.1), v, sm, seg=6)

# ---------- camera ----------
bpy.ops.object.camera_add()
cam = bpy.context.object; sc.camera = cam
if VIEW == 'desktop':
    cam.data.lens = 50
    if OPEN:
        cam.location = (0.0, -23.0, 5.0); tgt = Vector((-3.6, 0, 0.0))
    else:
        cam.location = (0.0, -23.0, 5.0); tgt = Vector((-3.8, 0, 0.0))
    sc.render.resolution_x = 1440; sc.render.resolution_y = 900
else:
    cam.data.lens = 40
    if OPEN:
        cam.location = (0.0, -17.5, 3.6); tgt = Vector((0.0, 0, -3.0))
    else:
        cam.location = (0.0, -21.5, 4.4); tgt = Vector((0.0, 0, -1.0))
    sc.render.resolution_x = 780; sc.render.resolution_y = 1688
d = tgt - Vector(cam.location)
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---------- render ----------
try:
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
except Exception:
    sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 32
try:
    sc.eevee.use_shadows = True
except Exception:
    pass
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.render.film_transparent = True
os.makedirs(OUT + 'renders', exist_ok=True)
sc.render.filepath = OUT + 'renders/%s-%s%s.png' % (STATE, VIEW, '-open' if OPEN else '')
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'pocket-planet-%s.blend' % STATE)
bpy.ops.render.render(write_still=True)
print('rendered', sc.render.filepath)
