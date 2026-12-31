# Concept v6: the whole site is one desk. Headless:
#   SHOTS=abcdef blender -b -P design/concepts-v6-drawer/desk.py -- <out_dir> [samples]
# a/b/c: top drawer (work)  d: second drawer (experience)  e: desk top (about)  f: contact phone
# Each area is built at its own x offset so its lamp lights only it.
import bpy, math, random, sys, os, re
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else os.path.dirname(__file__))
SAMPLES = int(argv[1]) if len(argv) > 1 else 96
SHOTS = os.environ.get('SHOTS', 'abcdef')
EXPORT = 'x' in SHOTS  # one desk with the drawers under it, exported as a GLB for the live site
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
IMG = os.path.join(ROOT, 'app', 'public', 'img')
SUP = '/System/Library/Fonts/Supplemental/'
HAND, SANS, SANSB, SERIF = SUP + 'Bradley Hand Bold.ttf', SUP + 'Arial.ttf', SUP + 'Arial Bold.ttf', SUP + 'Georgia.ttf'
random.seed(7)
HOT = {}  # shot letter -> [(id, object)]: clickable areas exported for the site with HOTSPOTS=1

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception:
    pass
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.010, 0.011, 0.014, 1)

# ======================================================================
# materials
# ======================================================================
def bsdf(m): return m.node_tree.nodes['Principled BSDF']

def mat(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_s=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = bsdf(m)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_s
    return m

def worn(name, color, rough=0.42, coat=0.25):
    """Plastic or painted metal that has lived in a drawer: edges rubbed lighter, fine scratches."""
    m = mat(name, color, rough, coat=coat); nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    geo = n.new('ShaderNodeNewGeometry')
    edge = n.new('ShaderNodeValToRGB'); edge.color_ramp.elements[0].position = 0.5; edge.color_ramp.elements[1].position = 0.56
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180; nz.inputs['Detail'].default_value = 10
    mask = n.new('ShaderNodeMath'); mask.operation = 'MULTIPLY'
    nt.links.new(geo.outputs['Pointiness'], edge.inputs['Fac'])
    nt.links.new(edge.outputs['Color'], mask.inputs[0]); nt.links.new(nz.outputs['Fac'], mask.inputs[1])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*color, 1)
    mix.inputs['B'].default_value = (*[min(1, c * 1.7 + 0.12) for c in color], 1)
    nt.links.new(mask.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    # scratches: stretched noise driving roughness
    sc_ = n.new('ShaderNodeTexWave'); sc_.inputs['Scale'].default_value = 90; sc_.inputs['Distortion'].default_value = 14; sc_.inputs['Detail'].default_value = 2
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough - 0.12; rr.inputs['To Max'].default_value = rough + 0.2
    nt.links.new(sc_.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m

def smudge(m, amount=0.35):
    """Fingerprints and wipes on glass: only show where the lamp reflects."""
    nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    tc = n.new('ShaderNodeTexCoord')
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 70; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.7
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 9
    mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], mul.inputs[0]); nt.links.new(vo.outputs['Distance'], mul.inputs[1])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.05; rr.inputs['From Max'].default_value = 0.4
    rr.inputs['To Min'].default_value = 0.02; rr.inputs['To Max'].default_value = amount
    nt.links.new(mul.outputs[0], rr.inputs['Value'])
    nt.links.new(rr.outputs['Result'], b.inputs['Coat Roughness']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m

def glass(name):
    return smudge(mat(name, (0.004, 0.004, 0.006), 0.05, coat=1.0), 0.16)

def image_mat(name, path, strength=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color']); nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength; b.inputs['Coat Weight'].default_value = 1.0
    return smudge(m, 0.25)

def chipboard(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    vor = n.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 260
    noi = n.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 90; noi.inputs['Detail'].default_value = 6
    mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.16, 0.12, 0.08, 1); ramp.color_ramp.elements[1].color = (0.42, 0.34, 0.24, 1)
    ramp.color_ramp.elements.new(0.55).color = (0.30, 0.23, 0.16, 1)
    nt.links.new(vor.outputs['Distance'], mul.inputs[0]); nt.links.new(noi.outputs['Fac'], mul.inputs[1])
    nt.links.new(mul.outputs[0], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
    nt.links.new(mul.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.85
    return m

def laminate(name, color):
    """Office desk laminate: faint grain, a ring where a mug stood every day."""
    m = mat(name, color, 0.55); nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400; nz.inputs['Detail'].default_value = 4
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.32; rr.inputs['To Max'].default_value = 0.55
    nt.links.new(nz.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m

M_CHIP = chipboard('chip')
M_FRONT = worn('front', (0.20, 0.25, 0.22), 0.5, coat=0)
M_DESK = laminate('desk', (0.10, 0.12, 0.11))
M_TAPE = mat('tape', (0.80, 0.70, 0.48), 0.85)
M_INK = mat('ink', (0.03, 0.03, 0.05), 0.6)
M_LENS = smudge(mat('lens', (0.01, 0.01, 0.01), 0.1, metal=0.6, coat=1), 0.2)
M_CABLE_W = worn('cable_w', (0.80, 0.79, 0.74), 0.4, coat=0)
M_CABLE_B = mat('cable_b', (0.02, 0.02, 0.02), 0.45)
M_BAND = mat('band', (0.75, 0.25, 0.12), 0.6)
M_METAL = worn('metal', (0.55, 0.55, 0.57), 0.3, coat=0)
M_WHITE = worn('white_plastic', (0.86, 0.85, 0.82), 0.35)
M_PAPER = mat('paper', (0.86, 0.85, 0.80), 0.9)

# ======================================================================
# geometry helpers
# ======================================================================
def cube(name, size, loc, m, bevel=0.0, seg=4, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = seg; bv.limit_method = 'NONE'
        bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o

def rplane(name, sw, sh, r, loc, m, rot=(0, 0, 0), parent=None, mirror=False):
    """A plane with rounded corners, UVs straight from position so an image or video fills it the right way up."""
    import bmesh
    # built flat at the origin and placed afterwards: transform_apply's location and rotation default to True,
    # and UVs taken from already-turned coordinates come out squashed or mirrored
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.object; o.name = name; o.scale = (sw, sh, 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    if r > 0: bmesh.ops.bevel(bm, geom=list(bm.verts), offset=min(r, sw / 2 - 1e-4, sh / 2 - 1e-4), segments=6, affect='VERTICES')
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = ((-1 if mirror else 1) * l.vert.co.x / sw + 0.5, l.vert.co.y / sh + 0.5)
    bm.to_mesh(o.data); bm.free()
    o.location = loc; o.rotation_euler = rot
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o

def cyl(r, depth, loc, m, rot=(0, 0, 0), parent=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o

def text(body, size, loc, rot, m, parent=None, align='CENTER', font=HAND, valign='CENTER'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size
    cu.font = bpy.data.fonts.load(font, check_existing=True); cu.align_x = align; cu.align_y = valign
    cu.space_line = 0.9
    o = bpy.data.objects.new('txt', cu); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.data.materials.append(m)
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o

def torn_tape(parent, w, h, loc, rotz, label, size, m=M_TAPE):
    """Masking tape torn off by hand: ragged short ends, a slight lift at one corner."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=5, size=1)
    t = bpy.context.object; t.data.materials.append(m)
    for v in t.data.vertices:
        x, y = v.co.x, v.co.y
        v.co.x = x * w; v.co.y = y * h
        if abs(abs(x) - 0.5) < 1e-4: v.co.x += math.copysign(random.uniform(-0.0025, 0.002), x)
        v.co.z = max(0, (x * w - w * 0.3)) * 0.08 * (1 if y > 0 else 0.4)  # one end lifting
    t.location = loc; t.rotation_euler = (0, 0, rotz); t.parent = parent
    if label:
        text(label, size, (loc[0], loc[1], loc[2] + 0.0004), (0, 0, rotz + random.uniform(-0.04, 0.04)), M_INK, parent)
    return t

def cable(points, m, r=0.0019):
    cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('cable', cu); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    return o

def ribbon(points, width, m):
    """A lanyard: a flat strap lying on whatever is under it."""
    cu = bpy.data.curves.new('strap', 'CURVE'); cu.dimensions = '3D'; cu.extrude = width / 2; cu.bevel_depth = 0.0007; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.tilt = math.pi / 2; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('strap', cu); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    return o

TEX = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'tex')

def strap_mat(key, img_path):
    """Polyester lanyard: printed tile along U, fine grosgrain ribs, sheen, darker stitched edges."""
    m = bpy.data.materials.new('strap%s' % key); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    uv = n.new('ShaderNodeUVMap')
    tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(img_path); tex.extension = 'REPEAT'
    nt.links.new(uv.outputs['UV'], tex.inputs['Vector'])
    sep = n.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs['UV'], sep.inputs['Vector'])
    e = n.new('ShaderNodeMath'); e.operation = 'SUBTRACT'; e.inputs[1].default_value = 0.5; nt.links.new(sep.outputs['Y'], e.inputs[0])
    ea = n.new('ShaderNodeMath'); ea.operation = 'ABSOLUTE'; nt.links.new(e.outputs[0], ea.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.40; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.47; ramp.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1)
    nt.links.new(ea.outputs[0], ramp.inputs['Fac'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    nt.links.new(tex.outputs['Color'], mix.inputs[6]); nt.links.new(ramp.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.58; b.inputs['Sheen Weight'].default_value = 0.8; b.inputs['Sheen Roughness'].default_value = 0.3
    wave = n.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'X'; wave.inputs['Scale'].default_value = 420
    nt.links.new(uv.outputs['UV'], wave.inputs['Vector'])
    noi = n.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 900
    add = n.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(wave.outputs['Fac'], add.inputs[0]); nt.links.new(noi.outputs['Fac'], add.inputs[1])
    bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.18; bm.inputs['Distance'].default_value = 0.0003
    nt.links.new(add.outputs[0], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    w, h = tex.image.size
    return m, w / h

def strap(points, width, m, aspect, twist=None):
    """A lanyard as a real strip: Catmull-Rom through the points, lying flat (side vector horizontal),
    UVs along its length so the print repeats every width*aspect metres, optional twist per point."""
    P = [Vector(p) for p in points]; n_ = len(P); tw = twist or [0.0] * n_
    pts, tws = [], []
    for i in range(n_ - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n_ - 1)]
        for k in range(24):
            t = k / 24
            pts.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            tws.append(tw[i] * (1 - t) + tw[i + 1] * t)
    pts.append(P[-1]); tws.append(tw[-1])
    verts, us, s_ = [], [], 0.0
    for j, pt in enumerate(pts):
        if j: s_ += (pt - pts[j - 1]).length
        tan = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
        side = tan.cross(Vector((0, 0, 1))).normalized()
        if tws[j]: side = Quaternion(tan, tws[j]) @ side
        verts += [pt - side * width / 2, pt + side * width / 2]; us.append(s_)
    faces = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(pts) - 1)]
    me = bpy.data.meshes.new('strap'); me.from_pydata([tuple(v) for v in verts], [], faces)
    uvl = me.uv_layers.new(name='UVMap'); rep_len = width * aspect
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uvl.data[li].uv = (us[vi // 2] / rep_len, 1 - vi % 2)
    o = bpy.data.objects.new('strap', me); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.0008; so.offset = 0
    return o

def rod(a, b, r, m, parent=None, verts=16):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(r, d.length, (a + b) / 2, m, parent=None, verts=verts)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    if parent: o.parent = parent
    return o

def spring(a, b, r, turns, m, wire=0.0009, parent=None):
    a, b = Vector(a), Vector(b); d = (b - a); ax = d.normalized()
    u = ax.cross(Vector((0, 1, 0))); u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0)); v = ax.cross(u)
    N = turns * 12
    pts = [tuple(a + d * (k / N) + (u * math.cos(k / 12 * 2 * math.pi) + v * math.sin(k / 12 * 2 * math.pi)) * r) for k in range(N + 1)]
    o = cable(pts, m, wire)
    if parent: o.parent = parent
    return o

def lamp_light(loc, target, energy=55, size=0.025, spot=62):
    bpy.ops.object.light_add(type='SPOT', location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.color = (1.0, 0.80, 0.58)
    l.data.spot_size = math.radians(spot); l.data.spot_blend = 0.55; l.data.shadow_soft_size = size
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return l

def fill_light(loc, target, energy=3):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = 1.2; l.data.color = (0.75, 0.82, 1.0)
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def camera(name, loc, look, lens, fstop=None, focus=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    o = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p_ in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p_) <= 0: lo.pop()
        lo.append(p_)
    for p_ in reversed(pts):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p_) <= 0: hi.pop()
        hi.append(p_)
    return lo[:-1] + hi[:-1]

def export_hot(cam, fname, w, h):
    import json
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    out = []
    for hid, ob in HOT.get(fname[0], []):
        obs = [ob] + list(ob.children_recursive)
        body = [o for o in obs if o.name.endswith('_body')]
        obs = body or obs  # phones: the body only, not cracks or cables
        pts = []
        for o in obs:
            if o.type not in ('MESH', 'CURVE', 'FONT'): continue
            for c in o.bound_box:
                v = world_to_camera_view(sc, cam, o.matrix_world @ Vector(c))
                pts.append((round(min(max(v.x, 0), 1) * 100, 2), round(min(max(1 - v.y, 0), 1) * 100, 2)))
        if pts: out.append({'id': hid, 'poly': hull(pts)})
    path = os.path.join(ROOT, 'app', 'src', 'desk', 'hotspots.json')
    data = json.load(open(path)) if os.path.exists(path) else {}
    data[fname[0]] = {'w': w, 'h': h, 'spots': out}
    os.makedirs(os.path.dirname(path), exist_ok=True); json.dump(data, open(path, 'w'), indent=1)
    print('hotspots', fname[0], len(out))

def shoot(cam, fname, w, h):
    sc.camera = cam; sc.render.resolution_x = w; sc.render.resolution_y = h
    if os.environ.get('HOTSPOTS'): return export_hot(cam, fname, w, h)
    sc.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    print('rendered', fname)

def V(o, x, y, z): return (o[0] + x, o[1] + y, o[2] + z)

# ======================================================================
# a drawer box (shared by drawer 1 and 2)
# ======================================================================
W, D, H, T = 0.64, 0.44, 0.10, 0.016

def drawer_box(o, front_h=0.15):
    cube('bottom', (W, D, T), V(o, 0, 0, -T / 2), M_CHIP)
    cube('wall_l', (T, D, H), V(o, -W / 2 + T / 2, 0, H / 2), M_CHIP)
    cube('wall_r', (T, D, H), V(o, W / 2 - T / 2, 0, H / 2), M_CHIP)
    cube('wall_b', (W, T, H), V(o, 0, D / 2 - T / 2, H / 2), M_CHIP)
    cube('wall_f', (W, T, H), V(o, 0, -D / 2 + T / 2, H / 2), M_CHIP)
    cube('front', (W + 0.06, 0.02, front_h), V(o, 0, -D / 2 - 0.01, H / 2 - 0.01), M_FRONT, bevel=0.002)
    cube('handle', (0.12, 0.012, 0.012), V(o, 0.2, -D / 2 - 0.032, H / 2 + 0.035), M_METAL, bevel=0.004)
    if EXPORT: return  # the real desk top and floor come from area 3
    cube('desk', (1.6, 0.9, 0.035), V(o, 0, D / 2 + 0.40, H + 0.045), M_DESK, bevel=0.003)
    cube('carcass', (1.6, 0.9, 0.7), V(o, 0, D / 2 + 0.47, H - 0.33), M_DESK)
    cube('floor', (2.5, 3, 0.01), V(o, 0, 0, -0.75), mat('floor', (0.05, 0.05, 0.05), 0.8))

# ======================================================================
# phones, each a different cheap model
# ======================================================================
def phone(name, o, dims, col, loc, rotz, face_up, label=None, screen=None, crack=False, cam='square3', radius=0.13):
    w, h, d = dims
    root = empty(name, V(o, *loc), (0, 0, rotz))
    # a phone is three layers: a coloured glass back, a metal rail round the sides, a black glass front with the screen set into it
    bev = min(w, h) * radius
    zb, zf = (d * 0.25, d * 0.85) if face_up else (d * 0.75, d * 0.15)  # face up: black glass on top, the coloured back underneath
    cube(name + '_body', (w - 0.0006, h - 0.0006, d * 0.5), (0, 0, zb), worn(name + '_m', col, 0.28, coat=0.9), bevel=bev, seg=6, parent=root)
    rail = mat(name + '_rail', [0.35 + c * 0.45 for c in col], 0.22, metal=1.0)
    cube(name + '_frame', (w, h, d * 0.62), (0, 0, d * 0.5), rail, bevel=bev, seg=6, parent=root)
    cube(name + '_front', (w - 0.0006, h - 0.0006, d * 0.3), (0, 0, zf), mat(name + '_blk', (0.006, 0.006, 0.008), 0.08, coat=1.0), bevel=bev, seg=6, parent=root)
    cube(name + '_btn', (0.0016, 0.022, 0.0026), (w / 2 + 0.0004, h * 0.18, d / 2), rail, bevel=0.0007, parent=root)
    cube(name + '_vol', (0.0016, 0.03, 0.0026), (-w / 2 - 0.0004, h * 0.22, d / 2), rail, bevel=0.0007, parent=root)
    sw, sh = w - 0.0055, h - 0.0075
    if face_up:
        rplane(name + '_scr', sw, sh, max(0.001, bev - 0.0028), (0, 0, d + 0.0002), image_mat(name + '_scr', os.path.join(IMG, screen)) if screen else glass(name + '_scr' if EXPORT else name + '_g'), parent=root)
        cyl(0.0016, 0.0002, (0, sh / 2 - 0.006, d + 0.0003), mat('punch', (0, 0, 0), 0.1, coat=1), parent=root)
        if crack:
            cm = mat('crk', (0.6, 0.62, 0.66), 0.05)
            for i in range(9):
                a = random.uniform(0.3, 1.5) + i * 0.3
                cube('crack', (random.uniform(0.015, 0.06), 0.00035, 0.0001), (sw / 2 - 0.012, -sh / 2 + 0.016, d + 0.0004), cm, rot=(0, 0, a), parent=root)
    else:
        top = h / 2 - 0.012
        cm_ = worn(name + '_bm', [c * 0.75 for c in col], 0.3, coat=0.5)
        def lens(r, x, y, z):  # a ring of the rail's metal, dark coated glass, and the small element inside catching light
            cyl(r + 0.0011, 0.0014, (x, y, z), rail, parent=root, verts=24)
            cyl(r, 0.0016, (x, y, z + 0.0002), M_LENS, parent=root, verts=24)
            cyl(r * 0.42, 0.0004, (x, y, z + 0.001), mat('lens_in', (0.03, 0.04, 0.08), 0.05, metal=0.3, coat=1), parent=root, verts=16)
        if cam == 'square3':
            cube(name + '_bump', (w * 0.36, w * 0.36, 0.0025), (-w / 2 + w * 0.24, top - w * 0.12, d + 0.001), cm_, bevel=0.004, parent=root)
            for dx, dy in [(-0.006, 0.006), (0.006, -0.006), (-0.006, -0.006)]:
                lens(0.0042, -w / 2 + w * 0.24 + dx, top - w * 0.12 + dy, d + 0.0028)
        elif cam == 'pill':
            cube(name + '_bump', (0.013, 0.034, 0.002), (-w / 2 + 0.014, top - 0.014, d + 0.001), cm_, bevel=0.0064, parent=root)
            for dy in (0.008, -0.008):
                lens(0.0045, -w / 2 + 0.014, top - 0.014 + dy, d + 0.0024)
        else:  # single lens and flash, the cheapest
            lens(0.0052, 0, top - 0.008, d + 0.0008)
            cyl(0.0022, 0.0006, (0.012, top - 0.008, d + 0.0003), mat('flash', (0.9, 0.85, 0.6), 0.2), parent=root)
        if label:
            torn_tape(root, w * 0.82, 0.03, (0.0, -h * 0.12, d + 0.0004), random.uniform(-0.09, 0.09), label, 0.0105)
        if EXPORT:  # the screen is on the underside: the site flips the phone over to show it
            rplane(name + '_scr', sw, sh, max(0.001, bev - 0.0028), (0, 0, -0.0002), mat(name + '_scr', (0.01, 0.01, 0.012), 0.1, emit=(0, 0, 0), emit_s=1), rot=(0, math.pi, 0), parent=root)
    return root


MONO = '/System/Library/Fonts/SFNSMono.ttf'
def glow(name, col, st=1.6): return mat(name, col, 0.5, emit=col, emit_s=st)
C_TXT, C_KEY, C_STR, C_COM, C_FN, C_NUM = (glow('c_txt', (0.78, 0.80, 0.84)), glow('c_key', (0.78, 0.55, 0.95)),
    glow('c_str', (0.60, 0.85, 0.50)), glow('c_com', (0.38, 0.42, 0.48)), glow('c_fn', (0.45, 0.70, 1.0)), glow('c_num', (0.95, 0.70, 0.40)))
KEYS = {'import', 'from', 'export', 'function', 'const', 'try', 'catch', 'yield', 'default', 'return'}

def code_lines(parent, lines, x0, y0, size, lh, numbers=True, z=0.0004):
    """Monospace text, coloured token by token, lying on the parent's local XY plane facing +Z."""
    cw = size * 0.6
    for i, line in enumerate(lines):
        y = y0 - i * lh
        if numbers:
            text(str(i + 1).rjust(2), size, (x0 - cw * 4, y, z), (0, 0, 0), C_COM, parent, align='LEFT', font=MONO)
        if line.lstrip().startswith('//'):
            text(line, size, (x0, y, z), (0, 0, 0), C_COM, parent, align='LEFT', font=MONO); continue
        for m in re.finditer(r"'[^']*'|\"[^\"]*\"|[A-Za-z_]+|\d+|\s+|.", line):
            tok = m.group(0)
            if tok.isspace(): continue
            c = C_STR if tok[0] in "'\"" else C_KEY if tok in KEYS else C_NUM if tok.isdigit() else C_FN if line[m.end():m.end() + 1] == '(' else C_TXT
            if isinstance(c, tuple): c = c[0]
            text(tok, size, (x0 + m.start() * cw, y, z), (0, 0, 0), c, parent, align='LEFT', font=MONO)

def note(parent, loc, rot, col, body, size=0.0075, w=0.06):
    """A sticky note: square of paper with a curl at the bottom, handwritten."""
    n_ = empty('note', loc, rot, parent)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, size=1)
    g = bpy.context.object; g.scale = (w, w, 1); g.parent = n_; g.data.materials.append(mat('note' + body[:4], col, 0.8))
    for v in g.data.vertices:
        if v.co.y < -0.2: v.co.z = (abs(v.co.y) - 0.2) ** 2 * 0.25
    text(body, size, (0, 0.004, 0.0006), (0, 0, random.uniform(-0.06, 0.06)), M_INK, n_)
    return n_

def coin(loc, r, col):
    c = cyl(r, 0.0018, loc, worn('coin%.4f' % r, col, 0.3, coat=0), verts=40)
    c.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1.0
    return c

# ======================================================================
# area 1: the top drawer (work)
# ======================================================================
O1 = (5.55, -0.11, -0.153) if EXPORT else (0, 0, 0)
if set(SHOTS) & set('abcex'):  # e shows this drawer on the monitor
    drawer_box(O1)
    cube('ftape', (0.40, 0.0006, 0.05), V(O1, -0.1, -D / 2 - 0.0205, H / 2 + 0.012), M_TAPE, rot=(0, math.radians(-1.6), 0))
    text('DANISHPREET SINGH', 0.034, V(O1, -0.1, -D / 2 - 0.0212, H / 2 + 0.01), (math.radians(90), math.radians(-1.6), 0), M_INK)
    text('react native / react', 0.016, V(O1, 0.13, -D / 2 - 0.0212, H / 2 - 0.035), (math.radians(90), math.radians(1.2), 0), mat('chalk', (0.78, 0.78, 0.74), 0.9), align='LEFT')
    P = {}
    P['profin'] = phone('profin', O1, (0.072, 0.152, 0.009), (0.06, 0.07, 0.10), (-0.17, 0.06, 0.0), 0.32, False, 'PROFIN\n2 GB', cam='square3')
    P['wysely'] = phone('wysely', O1, (0.074, 0.158, 0.009), (0.32, 0.36, 0.34), (-0.04, -0.07, 0.0), -0.18, False, 'WYSELY\nprod build', cam='pill', radius=0.18)
    P['med'] = phone('medsaver', O1, (0.071, 0.150, 0.008), (0.05, 0.05, 0.05), (0.09, 0.09, 0.0085), 0.06, True, screen='medsaver-telma-390.webp')
    P['snack'] = phone('snackjam', O1, (0.076, 0.162, 0.009), (0.55, 0.12, 0.10), (0.22, -0.06, 0.0), 1.42, False, 'SNACK JAM\nlvl test', cam='single', radius=0.09)
    P['threads'] = phone('threads', O1, (0.071, 0.146, 0.008), (0.85, 0.83, 0.80), (-0.25, -0.12, 0.0), -0.5, True, radius=0.17)
    P['yc'] = phone('ycdir', O1, (0.070, 0.148, 0.009), (0.16, 0.22, 0.30), (0.22, 0.13, 0.0085), -0.9, False, 'YC DIR', cam='pill')
    P['lit'] = phone('lit', O1, (0.072, 0.152, 0.009), (0.06, 0.07, 0.10), (-0.05, 0.12, 0.0085), 0.12, True, screen='profin-30-phone.webp')
    phone('tablet', O1, (0.24, 0.16, 0.008), (0.30, 0.30, 0.32), (0.05, 0.135, 0.0), 0.04, False, 'PROMPT INJ.\nbrowser build', cam='single', radius=0.06)
    P['profin'].rotation_euler.x = math.radians(2.0)
    HOT['a'] = [('profinwealth', P['lit']), ('profinwealth', P['profin']), ('wysely', P['wysely']), ('medsaver', P['med']), ('snackjam', P['snack']),
                ('threads', P['threads']), ('ycdir', P['yc']), ('promptinjection', bpy.data.objects['tablet'])]
    # (the rubber band round the Wysely phone is gone: flattened, it read as a stray orange line)
    # a tangle: the cable everyone keeps meaning to sort out
    cable([(-0.30, 0.20, 0.004), (-0.20, 0.17, 0.006), (-0.10, -0.02, 0.019), (0.0, -0.17, 0.006), (0.12, -0.12, 0.004), (0.18, -0.18, 0.004), (0.29, -0.15, 0.004)], M_CABLE_W)
    cable([(0.30, 0.19, 0.003), (0.15, 0.03, 0.022), (0.05, 0.0, 0.004), (-0.08, 0.02, 0.004), (-0.12, -0.19, 0.004), (-0.29, -0.20, 0.003)], M_CABLE_B, 0.0016)
    loop = [(0.20 + 0.035 * math.cos(t * 0.9) + t * 0.004, -0.17 + 0.03 * math.sin(t * 0.9), 0.003 + 0.0035 * (t % 2)) for t in range(14)]
    cable(loop + [(0.29, -0.04, 0.003)], M_CABLE_W, 0.0015)
    cube('brick', (0.045, 0.045, 0.028), V(O1, -0.26, 0.17, 0.014), M_WHITE, bevel=0.006)
    for dx in (-0.006, 0.006): cube('prong', (0.002, 0.004, 0.012), V(O1, -0.26 + dx, 0.17, 0.034), M_METAL)
    for i in range(3):  # loose SIM ejector pins and a paperclip
        cube('pin', (0.022, 0.0012, 0.0012), V(O1, -0.12 + i * 0.02, -0.18 + i * 0.006, 0.0006), M_METAL, rot=(0, 0, random.uniform(0, 3)))
    lamp_light(V(O1, -0.42, 0.30, 0.75), V(O1, 0.02, -0.03, 0))
    fill_light(V(O1, 0.6, -0.9, 0.6), O1)

# ======================================================================
# area 2: second drawer (experience): ID badges on lanyards, the award
# ======================================================================
O2 = (5.55, -0.11, -0.308) if EXPORT else (3, 0, 0)
BADGES = [
    # company line, role, dates, header colour, strap colour, loc, rot
    ('SCRIPTBOX', 'Web Developer Intern', 'Jul – Nov 2023', (0.85, 0.42, 0.12), (0.80, 0.40, 0.10), (-0.21, -0.06), 0.35),
    ('IKIOR', 'React Native\nDeveloper Intern', 'Dec 2023 – Jan 2024', (0.14, 0.30, 0.55), (0.12, 0.22, 0.45), (-0.09, -0.10), -0.22),
    ('LAURASIA & GONDWANA\nCONSULTANCY', 'Software Trainee', 'Jan – Jul 2024', (0.18, 0.40, 0.32), (0.10, 0.10, 0.11), (0.06, -0.11), 0.12),
    ('LAURASIA & GONDWANA\nCONSULTANCY', 'Software Engineer', 'Aug 2024 – now', (0.18, 0.40, 0.32), (0.10, 0.10, 0.11), (0.20, -0.08), -0.08),
]

def print_mat(name, path):
    """Laminated print: the image is the colour, a thin glossy coat over it."""
    m = mat(name, (1, 1, 1), 0.32, coat=0.6); nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    nt.links.new(tex.outputs['Color'], bsdf(m).inputs['Base Color'])
    return m

CARD_KEYS = ['scriptbox', 'ikior', 'trainee', 'engineer']
def badge(o, company, role, dates, hcol, scol, xy, rotz, z, key=None):
    root = empty('badge', V(o, xy[0], xy[1], z), (0, 0, rotz))
    w, h = 0.056, 0.088
    cube('card', (w, h, 0.0009), (0, 0, 0.00045), M_WHITE, bevel=0.003, parent=root)
    # printed faces (badge_tex.py): front up, back underneath for when it is turned over
    for face, zz, flip in (('card_', 0.00092, False), ('cardb_', -0.00002, True)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, zz), rotation=(0, math.pi if flip else 0, 0))
        pl = bpy.context.object; pl.scale = (w - 0.0012, h - 0.0012, 1); bpy.ops.object.transform_apply(scale=True)
        pl.data.materials.append(print_mat(face + key, os.path.join(TEX, face + key + '.png'))); pl.parent = root
    cube('slot', (0.012, 0.003, 0.0016), (0, h / 2 + 0.002, 0.0016), mat('slot', (0.02, 0.02, 0.02), 0.5), parent=root)
    pvc = mat('pvc', (0.95, 0.96, 0.97), 0.03, coat=1.0); bsdf(pvc).inputs['Transmission Weight'].default_value = 1.0
    cube('holder', (w + 0.007, h + 0.01, 0.0012), (0, 0.002, 0.0018), pvc, bevel=0.003, parent=root)
    cube('clip', (0.007, 0.014, 0.0022), (0, h / 2 + 0.011, 0.003), M_METAL, bevel=0.001, parent=root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.004, minor_radius=0.0009, location=(0, h / 2 + 0.02, 0.003))
    t_ = bpy.context.object; t_.data.materials.append(M_METAL); t_.parent = root
    return root

if 'd' in SHOTS or EXPORT:
    drawer_box(O2)
    cube('ftape2', (0.26, 0.0006, 0.045), V(O2, -0.14, -D / 2 - 0.0205, H / 2 + 0.012), M_TAPE)
    text('OLD BADGES', 0.03, V(O2, -0.14, -D / 2 - 0.0212, H / 2 + 0.01), (math.radians(90), 0, 0), M_INK)
    # the award under everything, a little curled at a corner
    cert = empty('cert', V(O2, 0.03, 0.09, 0.0), (0, 0, -0.05))
    cube('paper', (0.297, 0.21, 0.0006), (0, 0, 0.0003), M_PAPER, parent=cert)
    gold = mat('goldline', (0.62, 0.48, 0.22), 0.35, metal=0.8)
    for sx, sy, sw, sh in [(0, 0.093, 0.27, 0.002), (0, -0.093, 0.27, 0.002), (0.134, 0, 0.002, 0.188), (-0.134, 0, 0.002, 0.188)]:
        cube('frame', (sw, sh, 0.0002), (sx, sy, 0.0007), gold, parent=cert)
    text('LASTING IMPRESSION AWARD', 0.014, (0, 0.05, 0.0008), (0, 0, 0), M_INK, cert, font=SERIF)
    text('presented to', 0.0065, (0, 0.022, 0.0008), (0, 0, 0), mat('gr2', (0.3, 0.3, 0.3), 0.6), cert, font=SERIF)
    text('Danishpreet Singh', 0.016, (0, 0.0, 0.0008), (0, 0, 0), M_INK, cert, font=SERIF)
    text('Laurasia and Gondwana Consultancy LLP\nDecember 2026', 0.0062, (0, -0.04, 0.0008), (0, 0, 0), mat('gr3', (0.3, 0.3, 0.3), 0.6), cert, font=SERIF)
    bs = []
    for i, (co, ro, da, hc, stc, xy, rz) in enumerate(BADGES):
        bs.append(badge(O2, co, ro, da, hc, stc, xy, rz, 0.0012 + i * 0.0028, CARD_KEYS[i]))
    HOT['d'] = [('award', cert)] + list(zip(['scriptbox', 'ikior', 'trainee', 'engineer'], bs))
    # straps: each runs from its card's slot in a loose loop
    straps = [
        [(-0.18, 0.07, 0.004), (-0.12, 0.17, 0.012), (-0.27, 0.18, 0.004), (-0.29, 0.05, 0.003), (-0.24, -0.12, 0.003)],
        [(-0.04, 0.01, 0.007), (0.02, 0.15, 0.014), (-0.10, 0.19, 0.008), (-0.22, -0.02, 0.006), (-0.12, -0.18, 0.003)],
        [(0.06, 0.10, 0.010), (0.14, 0.19, 0.012), (0.27, 0.12, 0.005), (0.28, -0.12, 0.004), (0.10, -0.19, 0.003)],
        [(0.20, -0.01, 0.013), (0.26, 0.06, 0.015), (0.18, 0.17, 0.010), (0.0, 0.18, 0.006), (-0.02, -0.16, 0.004)],
    ]
    for i, (b_, pts) in enumerate(zip(bs, straps)):
        a = b_.rotation_euler.z; up = Vector((-math.sin(a), math.cos(a), 0)); side = Vector((math.cos(a), math.sin(a), 0))
        ring = b_.location + up * 0.064; zc = b_.location.z
        fz = 0.0018 + i * 0.0013
        Z = lambda h: Vector((0, 0, h))
        path = [ring + side * 0.003 + Z(0.004), ring + up * 0.035 + side * 0.009 + Z(0.0035)]
        path += [Vector(V(O2, p[0], p[1], fz)) for p in pts[1:-1]]
        path += [ring + up * 0.035 - side * 0.009 + Z(0.0035), ring - side * 0.003 + Z(0.004)]
        if EXPORT:
            # the site hangs a live rope from the badge: hand it the path in the badge's own frame, and let the clip ride on the badge
            bpy.context.view_layer.update(); inv = b_.matrix_world.inverted()
            b_['strap'] = [round(c, 5) for p_ in path for c in (inv @ p_)]; b_['strap_i'] = i
            cube('crimp', (0.019, 0.009, 0.004), (0, 0.078, 0.004), M_METAL, bevel=0.0012, parent=b_)
            cube('hook', (0.004, 0.012, 0.002), (0, 0.068, 0.003), M_METAL, bevel=0.0008, parent=b_)
            continue
        sm, asp = strap_mat(i, os.path.join(TEX, 'strap_%d.png' % i))
        tw = [0.0] * len(path)
        if i == 1: tw[3:] = [math.pi] * (len(path) - 3)  # one strap folded over on itself
        if i == 1: tw[-1] = tw[-2] = 2 * math.pi
        strap(path, 0.016, sm, asp, tw)
        cube('crimp', (0.019, 0.009, 0.004), tuple(ring + up * 0.014 + Z(0.004)), M_METAL, bevel=0.0012, rot=(0, 0, a))
        cube('hook', (0.004, 0.012, 0.002), tuple(ring + up * 0.004 + Z(0.003)), M_METAL, bevel=0.0008, rot=(0, 0, a))
    # business cards from the current job, the top one a little askew
    for i in range(9):
        cube('bcard', (0.085, 0.055, 0.0004), V(O2, 0.235 + random.uniform(-0.002, 0.002), 0.155 + random.uniform(-0.002, 0.002), 0.0002 + i * 0.0004), M_WHITE, rot=(0, 0, 0.2 + random.uniform(-0.04, 0.04)))
    bc = empty('bc', V(O2, 0.24, 0.15, 0.0042), (0, 0, 0.27))
    cube('bcard', (0.085, 0.055, 0.0004), (0, 0, 0), M_WHITE, parent=bc)
    cube('bstripe', (0.085, 0.006, 0.0002), (0, 0.0245, 0.0003), mat('bstr', (0.18, 0.40, 0.32), 0.5), parent=bc)
    text('Danishpreet Singh', 0.0055, (-0.036, 0.008, 0.0004), (0, 0, 0), M_INK, bc, align='LEFT', font=SANSB)
    text('Software Engineer', 0.0036, (-0.036, 0.0, 0.0004), (0, 0, 0), mat('gr4', (0.3, 0.3, 0.32), 0.6), bc, align='LEFT', font=SANS)
    text('Laurasia and Gondwana Consultancy LLP\nAmritsar\ndanishcse091@gmail.com', 0.0029, (-0.036, -0.014, 0.0004), (0, 0, 0), mat('gr5', (0.3, 0.3, 0.32), 0.6), bc, align='LEFT', font=SANS)
    # tangled wired earphones
    ew = worn('earw', (0.85, 0.85, 0.83), 0.35, coat=0)
    pts = [V(O2, -0.24 + 0.03 * math.cos(t * 1.3) + t * 0.002, 0.14 + 0.025 * math.sin(t * 1.7), 0.003 + 0.002 * (t % 3)) for t in range(18)]
    cable(pts, ew, 0.0011)
    for k in (0, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.008, location=pts[k]); b_ = bpy.context.object; b_.scale = (1, 1, 0.7); b_.data.materials.append(ew)
    # kraft envelope that once held a joining letter
    env = empty('env', V(O2, -0.17, 0.16, 0.0003), (0, 0, 0.08))
    cube('envelope', (0.23, 0.11, 0.0012), (0, 0, 0.0006), mat('kraft', (0.55, 0.40, 0.24), 0.85), parent=env)
    text('joining letter\nLnG  Jan 2024', 0.009, (0.03, 0.0, 0.0014), (0, 0, -0.05), M_INK, env)
    # a pen drive, change from the canteen, keys
    cube('pendrive', (0.042, 0.016, 0.007), V(O2, 0.11, -0.175, 0.0035), mat('pd', (0.04, 0.04, 0.05), 0.4), bevel=0.002, rot=(0, 0, 0.5))
    cube('pdusb', (0.012, 0.012, 0.0045), V(O2, 0.131, -0.163, 0.0035), M_METAL, rot=(0, 0, 0.5))
    for (x, y, r, col) in [(-0.27, -0.17, 0.0115, (0.75, 0.58, 0.25)), (-0.25, -0.185, 0.0125, (0.7, 0.7, 0.72)), (-0.285, -0.19, 0.0115, (0.75, 0.58, 0.25)), (-0.24, -0.16, 0.011, (0.7, 0.7, 0.72))]:
        coin(V(O2, x, y, 0.0009), r, col)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.014, minor_radius=0.0014, location=V(O2, 0.27, 0.03, 0.0014))
    kr = bpy.context.object; kr.data.materials.append(M_METAL)
    for a in (0.3, 1.1):
        cube('key', (0.05, 0.012, 0.0018), V(O2, 0.27 + math.cos(a) * 0.04, 0.03 + math.sin(a) * 0.04, 0.0012), mat('brass', (0.7, 0.55, 0.28), 0.3, metal=1), bevel=0.001, rot=(0, 0, a))
    # binder clip on the certificate
    cube('binder', (0.032, 0.012, 0.01), V(O2, -0.1, 0.19, 0.005), mat('bclip', (0.02, 0.02, 0.02), 0.3), bevel=0.002, rot=(0, 0, -0.05))
    if not EXPORT:
        lamp_light(V(O2, -0.42, 0.30, 0.75), V(O2, 0.02, -0.03, 0))
        fill_light(V(O2, 0.6, -0.9, 0.6), O2)

# ======================================================================
# area 3: desk top (about): monitor showing this desk in Blender, lamp, keyboard, mug
# ======================================================================
O3 = (6, 0, 0)

def viewport_image():
    """Render the drawer the way Blender's solid viewport shows it, for the monitor."""
    path = os.path.join(OUT, '_viewport.png')
    if os.path.exists(path): return path
    eng = sc.render.engine
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.8)
    sh.show_cavity = True; sh.background_type = 'VIEWPORT'
    try: sh.background_color = (0.22, 0.22, 0.22)
    except Exception: pass
    shoot(camera('vp', (0.35, -0.55, 0.55), (0, 0, 0), 30), '_viewport.png', 1200, 800)
    sc.render.engine = eng
    return path


# ======================================================================
# the room around the desk: wood floor, a rug, a chair pulled out, a bookshelf, a plant.
# Materials named dc_* bake into their own atlas so they don't eat the desk's texels.
# ======================================================================
def wood_floor(name):
    m = mat(name, (0.22, 0.14, 0.08), 0.55); nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(90))
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    br = n.new('ShaderNodeTexBrick'); br.offset = 0.37; br.offset_frequency = 1
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 1.25; br.inputs['Row Height'].default_value = 0.13
    br.inputs['Mortar Size'].default_value = 0.0025; br.inputs['Mortar Smooth'].default_value = 0.3; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (0.17, 0.10, 0.055, 1); br.inputs['Color2'].default_value = (0.27, 0.165, 0.09, 1); br.inputs['Mortar'].default_value = (0.04, 0.025, 0.015, 1)
    nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    wv = n.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 7; wv.inputs['Detail'].default_value = 4; wv.inputs['Detail Scale'].default_value = 2
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    gr = n.new('ShaderNodeMapRange'); gr.inputs['To Min'].default_value = 0.72; gr.inputs['To Max'].default_value = 1.08
    nt.links.new(wv.outputs['Fac'], gr.inputs['Value'])
    mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(br.outputs['Color'], mul.inputs[6]); nt.links.new(gr.outputs['Result'], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    return m

def rug_mat(name, hw, hh):
    """A worn kilim: rust field, diamond rings, cream and navy border, wool noise over all of it."""
    m = mat(name, (0.3, 0.1, 0.07), 0.95); nt = m.node_tree; n = nt.nodes; b = bsdf(m)
    tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs['Vector'])
    def op(o, a, bb=None, v=None):
        nd = n.new('ShaderNodeMath'); nd.operation = o
        for i, x in enumerate((a, bb)):
            if x is None: continue
            if isinstance(x, (int, float)): nd.inputs[i].default_value = x
            else: nt.links.new(x, nd.inputs[i])
        return nd.outputs[0]
    ax = op('DIVIDE', op('ABSOLUTE', sp.outputs['X']), hw); ay = op('DIVIDE', op('ABSOLUTE', sp.outputs['Y']), hh)
    edge = op('MAXIMUM', ax, ay)
    wob = n.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 6; nt.links.new(tc.outputs['Object'], wob.inputs['Vector'])
    diam = op('SINE', op('MULTIPLY', op('ADD', op('ADD', ax, ay), op('MULTIPLY', wob.outputs['Fac'], 0.06)), 22.0))
    field = n.new('ShaderNodeValToRGB'); nt.links.new(diam, field.inputs['Fac'])
    field.color_ramp.elements[0].position = 0.25; field.color_ramp.elements[0].color = (0.30, 0.085, 0.05, 1)
    field.color_ramp.elements[1].position = 0.75; field.color_ramp.elements[1].color = (0.42, 0.16, 0.08, 1)
    brd = n.new('ShaderNodeValToRGB'); nt.links.new(edge, brd.inputs['Fac']); cr = brd.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0, 0, 0, 0)
    for pos, col in ((0.80, (0.70, 0.62, 0.48, 1)), (0.835, (0.13, 0.17, 0.30, 1)), (0.90, (0.70, 0.62, 0.48, 1)), (0.935, (0.30, 0.085, 0.05, 1))):
        e = cr.elements.new(pos); e.color = col
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.30, 0.085, 0.05, 1)
    inb = op('GREATER_THAN', edge, 0.8)
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(inb, mx.inputs['Factor'])
    nt.links.new(field.outputs['Color'], mx.inputs[6]); nt.links.new(brd.outputs['Color'], mx.inputs[7])  # by index: the colour sockets, not the float ones of the same name
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300; nz.inputs['Detail'].default_value = 8
    wr = n.new('ShaderNodeMapRange'); wr.inputs['To Min'].default_value = 0.7; wr.inputs['To Max'].default_value = 1.1; nt.links.new(nz.outputs['Fac'], wr.inputs['Value'])
    wool = n.new('ShaderNodeMix'); wool.data_type = 'RGBA'; wool.blend_type = 'MULTIPLY'; wool.inputs['Factor'].default_value = 1.0
    nt.links.new(field.outputs['Color'], wool.inputs[6]);  # the border is geometry now (see room_decor)
    nt.links.new(wr.outputs['Result'], wool.inputs[7])
    nt.links.new(wool.outputs[2], b.inputs['Base Color'])
    return m

def soften(o, lvl=2):
    sm = o.modifiers.new('ss', 'SUBSURF'); sm.levels = lvl; sm.render_levels = lvl
    return o

def wrinkle(o, strength=0.012, size=0.05):
    tx = bpy.data.textures.new('wr', 'CLOUDS'); tx.noise_scale = size; tx.noise_depth = 2
    dm = o.modifiers.new('wr', 'DISPLACE'); dm.texture = tx; dm.strength = strength; dm.mid_level = 0.5
    return o

def leafy(name): return mat(name, (0.10, 0.24, 0.11), 0.5, coat=0.25)

def plant_leaf(loc, yaw, tilt, size, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=14, ring_count=8, location=loc)
    lf = bpy.context.object; lf.scale = (size * 0.75, size, size * 0.06)
    lf.rotation_euler = (tilt, 0, yaw); lf.data.materials.append(m); bpy.ops.object.shade_smooth()
    return lf

def room_decor(o):
    # the rug, under the desk and out in front of it
    RW, RH = 1.7, 1.15
    # border bands as stacked layers: cream, navy, cream, then the patterned field on top
    rz = -0.744
    for k, (inset, col) in enumerate(((0.0, (0.66, 0.58, 0.45)), (0.035, (0.12, 0.16, 0.28)), (0.075, (0.66, 0.58, 0.45)))):
        cube('rugb', (RW - 2 * inset, RH - 2 * inset, 0.012), V(o, 0.05, -0.2, rz + k * 0.0015), mat('dc_rugb%d' % k, col, 0.95), bevel=0.004 if k == 0 else 0, seg=2)
    cube('rug', (RW - 0.19, RH - 0.19, 0.012), V(o, 0.05, -0.2, rz + 0.0045), rug_mat('dc_rug', (RW - 0.19) / 2, (RH - 0.19) / 2))
    fr = mat('dc_fringe', (0.74, 0.67, 0.53), 0.95); rf = random.Random(3)
    for sx in (-1, 1):
        for k in range(46):
            yy = -0.2 - RH / 2 + 0.02 + k * (RH - 0.04) / 45
            ln = rf.uniform(0.035, 0.05)
            cube('fringe', (ln, 0.004, 0.002), V(o, 0.05 + sx * (RW / 2 + ln / 2 - 0.002), yy + rf.uniform(-0.003, 0.003), -0.7485), fr, rot=(0, 0, rf.uniform(-0.2, 0.2)))
    # a task chair pulled back and turned, as if someone just stood up. Base stays; the seat turns on the site.
    cx, cy, yaw = 0.62, -0.78, math.radians(-48)
    base = empty('chairbase', V(o, cx, cy, -0.75), (0, 0, yaw))
    blk = worn('dc_chairblk', (0.03, 0.03, 0.035), 0.4, coat=0.3)
    for k in range(5):
        a = k / 5 * math.pi * 2
        cube('cleg', (0.30, 0.04, 0.025), (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.07), blk, bevel=0.008, rot=(0, math.radians(-6), a), parent=base)
        cyl(0.025, 0.04, (math.cos(a) * 0.29, math.sin(a) * 0.29, 0.028), mat('dc_caster', (0.05, 0.05, 0.05), 0.5), rot=(math.radians(90), 0, a), parent=base, verts=16)
    cyl(0.04, 0.06, (0, 0, 0.1), blk, parent=base)
    cyl(0.022, 0.25, (0, 0, 0.23), worn('dc_chrome', (0.6, 0.6, 0.62), 0.25, coat=0), parent=base)
    seat = empty('chair', V(o, cx, cy, -0.75 + 0.33), (0, 0, yaw))  # pivot on the gas lift
    fab = mat('dc_fabric', (0.11, 0.12, 0.13), 0.9)
    cube('cmech', (0.18, 0.18, 0.04), (0, 0, 0.0), blk, bevel=0.01, parent=seat)
    cube('cseat', (0.48, 0.46, 0.08), (0, 0.02, 0.06), fab, bevel=0.03, seg=5, parent=seat)
    cube('cspine', (0.06, 0.03, 0.24), (0, -0.25, 0.13), blk, bevel=0.01, parent=seat)
    cube('cback', (0.44, 0.06, 0.32), (0, -0.27, 0.36), fab, bevel=0.03, seg=5, rot=(math.radians(-8), 0, 0), parent=seat)
    for sx in (-1, 1):
        cube('carmp', (0.03, 0.03, 0.18), (sx * 0.25, -0.02, 0.15), blk, bevel=0.008, parent=seat)
        cube('carm', (0.06, 0.24, 0.03), (sx * 0.25, 0.0, 0.25), blk, bevel=0.012, parent=seat)
    for ob in [c for c in seat.children if c.name.startswith(('cseat', 'cback'))]: soften(ob, 2)
    cube('cseam', (0.40, 0.004, 0.004), (0, -0.12, 0.101), blk, parent=seat)  # piping where the cushion meets
    cube('cbackrim', (0.46, 0.03, 0.34), (0, -0.285, 0.36), blk, bevel=0.03, seg=4, rot=(math.radians(-8), 0, 0), parent=seat)
    # a hoodie over the backrest: front and back panels hanging off the top, sleeves dropping down one side
    hood = mat('dc_hoodie', (0.24, 0.26, 0.22), 0.95)
    for y_, h_ in ((-0.218, 0.17), (-0.322, 0.24)):  # front of the backrest, then the longer back
        pnl = cube('hoodp', (0.40, 0.022, h_), (0.01, y_ - (0.52 - h_ / 2 - 0.36) * math.tan(math.radians(8)), 0.525 - h_ / 2), hood, bevel=0.01, seg=3, rot=(math.radians(-8), 0, 0), parent=seat)
        soften(pnl, 2); wrinkle(pnl, 0.014, 0.04)
    top_ = cube('hoodt', (0.42, 0.125, 0.03), (0.01, -0.295, 0.532), hood, bevel=0.015, seg=3, rot=(math.radians(-8), 0, 0), parent=seat); soften(top_, 2); wrinkle(top_, 0.01, 0.05)
    for sx, sl in ((0.21, 0.34), (-0.2, 0.22)):
        sv = cube('hoods', (0.07, 0.07, sl), (sx, -0.345, 0.50 - sl / 2), hood, bevel=0.03, seg=3, rot=(math.radians(-14), math.radians(6 if sx > 0 else -4), 0), parent=seat)
        soften(sv, 2); wrinkle(sv, 0.01, 0.03)
    cube('hoodcuff', (0.075, 0.075, 0.03), (0.215, -0.38, 0.50 - 0.34), mat('dc_hoodcuff', (0.18, 0.2, 0.17), 0.95), bevel=0.02, seg=3, parent=seat)
    # a bookshelf against the wall to the right of the desk
    bx, by, H, W, D = 1.17, 0.44, 1.55, 0.46, 0.30
    sh = worn('dc_shelf', (0.42, 0.29, 0.17), 0.55, coat=0.1)
    z0 = -0.75
    for sx in (-1, 1): cube('bss', (0.022, D, H), V(o, bx + sx * (W / 2 - 0.011), by, z0 + H / 2), sh, bevel=0.002)
    cube('bsback', (W, 0.008, H), V(o, bx, by + D / 2 - 0.004, z0 + H / 2), sh)
    levels = [z0 + 0.06, z0 + 0.42, z0 + 0.78, z0 + 1.14, z0 + H - 0.011]
    for z in levels: cube('bsshelf', (W - 0.04, D - 0.01, 0.022), V(o, bx, by, z), sh, bevel=0.002)
    cube('bskick', (W - 0.04, 0.02, 0.05), V(o, bx, by - D / 2 + 0.01, z0 + 0.025), sh)
    rnd = random.Random(11)
    palette = [(0.55, 0.12, 0.10), (0.10, 0.20, 0.38), (0.80, 0.68, 0.45), (0.12, 0.30, 0.22), (0.85, 0.82, 0.76), (0.20, 0.20, 0.22), (0.75, 0.42, 0.15), (0.35, 0.18, 0.35)]
    bmats = [worn('dc_book%d' % i, c, 0.6, coat=0.05) for i, c in enumerate(palette)]
    bandm = mat('dc_bookband', (0.75, 0.62, 0.32), 0.4, metal=0.6); labelm = mat('dc_booklabel', (0.86, 0.83, 0.74), 0.8)
    for li, z in enumerate(levels[:-1]):
        x = bx - W / 2 + 0.035; xend = bx + W / 2 - 0.035 - (0.12 if li == 2 else 0)
        while x < xend:
            w_ = rnd.uniform(0.016, 0.04); h_ = rnd.uniform(0.19, 0.29); d_ = rnd.uniform(0.15, 0.22)
            if x + w_ > xend: break
            lean = rnd.random() < 0.12 and x > bx - W / 2 + 0.1
            cube('book', (w_, d_, h_), V(o, x + w_ / 2 + (0.02 if lean else 0), by - D / 2 + d_ / 2 + 0.03, z + 0.011 + h_ / 2 - (0.01 if lean else 0)),
                 rnd.choice(bmats), bevel=0.0015, seg=2, rot=(0, math.radians(-14) if lean else 0, 0))
            fy = by - D / 2 + 0.03 - 0.0006
            if not lean and rnd.random() < 0.55:  # spine bands and a title label
                for zz in (z + 0.011 + h_ - 0.025, z + 0.011 + 0.03):
                    cube('band', (w_ * 0.98, 0.0012, 0.005), V(o, x + w_ / 2, fy, zz), bandm)
                if w_ > 0.022: cube('label', (w_ * 0.7, 0.0012, h_ * 0.32), V(o, x + w_ / 2, fy, z + 0.011 + h_ * 0.58), labelm)
            x += w_ + (0.03 if lean else rnd.uniform(0.0, 0.003))
            if rnd.random() < 0.07: x += rnd.uniform(0.03, 0.07)  # a gap where a book is out
        if li == 2:  # a small stack lying flat at the end of one shelf
            for k in range(4):
                cube('bookf', (0.12 - k * 0.006, 0.17, 0.028), V(o, xend + 0.065, by - 0.02, z + 0.011 + 0.014 + k * 0.029), bmats[(k * 3) % 8], bevel=0.0015, seg=2, rot=(0, 0, rnd.uniform(-0.15, 0.15)))
    # things that end up on a shelf: a puzzle cube, a framed photo, a mug of pens
    zc = levels[2] + 0.011
    rc = empty('rubik', V(o, bx + W / 2 - 0.10, by - 0.06, zc), (0, 0, 0.5))
    cube('rcore', (0.056, 0.056, 0.056), (0, 0, 0.028), mat('dc_rcore', (0.02, 0.02, 0.02), 0.4), bevel=0.004, parent=rc)
    cols_ = [(0.85, 0.1, 0.08), (0.95, 0.95, 0.95), (0.1, 0.35, 0.8), (0.95, 0.75, 0.05), (0.1, 0.6, 0.25), (0.95, 0.45, 0.05)]
    sm_ = [mat('dc_rc%d' % i, c, 0.3, coat=0.5) for i, c in enumerate(cols_)]
    for i in range(3):
        for j in range(3):
            cube('rs', (0.016, 0.001, 0.016), (-0.0185 + i * 0.0185, -0.0285, 0.0095 + j * 0.0185), sm_[(i + j * 2) % 6], bevel=0.002, parent=rc)
            cube('rs', (0.016, 0.016, 0.001), (-0.0185 + i * 0.0185, -0.0185 + j * 0.0185, 0.0565), sm_[(i * 2 + j + 3) % 6], bevel=0.002, parent=rc)
            cube('rs', (0.001, 0.016, 0.016), (0.0285, -0.0185 + i * 0.0185, 0.0095 + j * 0.0185), sm_[(i + j + 1) % 6], bevel=0.002, parent=rc)
    zf = levels[3] + 0.011
    fr_ = empty('frame', V(o, bx + W / 2 - 0.09, by + 0.06, zf), (math.radians(-12), 0, -0.2))
    cube('frm', (0.13, 0.012, 0.17), (0, 0, 0.085), mat('dc_frame', (0.05, 0.04, 0.035), 0.5), bevel=0.003, parent=fr_)
    ph_ = mat('dc_photo', (0.5, 0.45, 0.4), 0.6); nt = ph_.node_tree; n = nt.nodes  # a sunset photo, by gradient
    gtc = n.new('ShaderNodeTexCoord'); gsep = n.new('ShaderNodeSeparateXYZ'); nt.links.new(gtc.outputs['Object'], gsep.inputs['Vector'])
    gm = n.new('ShaderNodeMapRange'); gm.inputs['From Min'].default_value = -0.07; gm.inputs['From Max'].default_value = 0.07; nt.links.new(gsep.outputs['Z'], gm.inputs['Value'])
    grr = n.new('ShaderNodeValToRGB'); grr.color_ramp.elements[0].color = (0.10, 0.08, 0.12, 1); grr.color_ramp.elements[1].color = (0.45, 0.55, 0.75, 1)
    grr.color_ramp.elements.new(0.45).color = (0.95, 0.55, 0.25, 1); nt.links.new(gm.outputs['Result'], grr.inputs['Fac']); nt.links.new(grr.outputs['Color'], bsdf(ph_).inputs['Base Color'])
    cube('photo', (0.105, 0.002, 0.14), (0, -0.0062, 0.085), ph_, parent=fr_)
    zm = levels[1] + 0.011
    cyl(0.04, 0.095, V(o, bx + W / 2 - 0.08, by - 0.04, zm + 0.0475), worn('dc_mug', (0.80, 0.78, 0.72), 0.4), verts=24)
    for k in range(5):
        a = k * 1.3
        cyl(0.004, 0.15, V(o, bx + W / 2 - 0.08 + math.cos(a) * 0.015, by - 0.04 + math.sin(a) * 0.015, zm + 0.1), mat('dc_pen%d' % (k % 3), [(0.1, 0.2, 0.6), (0.05, 0.05, 0.05), (0.8, 0.2, 0.1)][k % 3], 0.4),
            rot=(math.sin(a) * 0.18, math.cos(a) * 0.18, 0), verts=10)
    # skirting along the wall, a socket and the power strip under the desk, a light switch by the window
    sk = worn('dc_skirt', (0.70, 0.68, 0.63), 0.5, coat=0.1)
    cube('skirt', (3.0, 0.016, 0.085), V(o, 0, 0.582, -0.75 + 0.0425), sk, bevel=0.003)
    whitep = worn('dc_plate', (0.82, 0.81, 0.77), 0.35)
    cube('socket', (0.085, 0.008, 0.085), V(o, 0.22, 0.586, -0.53), whitep, bevel=0.004)
    for dx in (-0.012, 0.012): cyl(0.0035, 0.004, V(o, 0.22 + dx, 0.582, -0.53), mat('dc_hole', (0.01, 0.01, 0.01), 0.8), rot=(math.radians(90), 0, 0), verts=10)
    cube('switch', (0.08, 0.008, 0.12), V(o, -1.12, 0.586, 0.28), whitep, bevel=0.004)
    cube('rocker', (0.03, 0.01, 0.05), V(o, -1.12, 0.581, 0.28), whitep, bevel=0.003, rot=(math.radians(8), 0, 0))
    pst = empty('pstrip', V(o, 0.05, 0.40, -0.75), (0, 0, 0.12))
    cube('pbody', (0.34, 0.06, 0.04), (0, 0, 0.02), worn('dc_pstrip', (0.85, 0.84, 0.80), 0.4), bevel=0.008, parent=pst)
    cube('pswitch', (0.025, 0.02, 0.01), (0.14, 0, 0.042), mat('dc_pled', (1.0, 0.35, 0.1), 0.4, emit=(1.0, 0.35, 0.1), emit_s=4), bevel=0.003, parent=pst)
    for k in range(4):
        cube('plug', (0.03, 0.035, 0.035), (-0.12 + k * 0.065, 0, 0.055), mat('dc_plug', (0.05, 0.05, 0.05), 0.5), bevel=0.006, parent=pst)
    cm = mat('dc_cable', (0.03, 0.03, 0.03), 0.45)
    cable([Vector(V(o, 0.22, 0.575, -0.53)), Vector(V(o, 0.22, 0.52, -0.70)), Vector(V(o, 0.2, 0.44, -0.745))], cm, 0.003)
    for k, (tx, ty) in enumerate(((-0.25, 0.52), (0.05, 0.53), (0.35, 0.50), (0.6, 0.45))):
        x0 = 0.05 - 0.12 + k * 0.065
        cable([Vector(V(o, x0, 0.42, -0.70)), Vector(V(o, x0 + (tx - x0) * 0.3, 0.50, -0.55)), Vector(V(o, tx, ty, -0.25)), Vector(V(o, tx, ty, -0.03))], cm, 0.0025)

    # on top: a trailing pothos
    tz = levels[-1] + 0.011
    cyl(0.07, 0.11, V(o, bx + 0.08, by - 0.02, tz + 0.055), worn('dc_pot', (0.82, 0.80, 0.74), 0.5), verts=24)
    pm = leafy('dc_leaf')
    for k in range(14):
        a = k * 2.3; r_ = 0.04 + 0.03 * (k % 3)
        hang = k % 3 == 0
        z = tz + (0.12 if not hang else 0.05 - 0.05 * (k / 3))
        plant_leaf(V(o, bx + 0.08 + math.cos(a) * r_, by - 0.02 + math.sin(a) * r_ * 0.6 - (0.07 if hang else 0), z), a, rnd.uniform(0.6, 1.2), 0.035, pm)
    # a snake plant in the corner by the window: upright blades, banded, a little splayed
    px_, py_ = -1.22, 0.40
    cyl(0.13, 0.32, V(o, px_, py_, -0.75 + 0.16), worn('dc_planter', (0.16, 0.15, 0.14), 0.7), verts=28)
    cyl(0.12, 0.01, V(o, px_, py_, -0.75 + 0.315), mat('dc_soil', (0.06, 0.045, 0.03), 0.95), verts=28)
    snake = mat('dc_snake', (0.12, 0.26, 0.12), 0.5, coat=0.2); nt = snake.node_tree; n = nt.nodes
    wvb = n.new('ShaderNodeTexWave'); wvb.wave_type = 'BANDS'; wvb.bands_direction = 'Z'; wvb.inputs['Scale'].default_value = 9; wvb.inputs['Distortion'].default_value = 9
    rmp = n.new('ShaderNodeValToRGB'); rmp.color_ramp.elements[0].color = (0.04, 0.10, 0.045, 1); rmp.color_ramp.elements[1].color = (0.11, 0.22, 0.09, 1)
    nt.links.new(wvb.outputs['Fac'], rmp.inputs['Fac']); nt.links.new(rmp.outputs['Color'], bsdf(snake).inputs['Base Color'])
    rnd2 = random.Random(5)
    for k in range(11):
        a = k * 2.4 + rnd2.uniform(-0.3, 0.3); r_ = 0.015 + 0.06 * rnd2.random(); ht = rnd2.uniform(0.45, 0.82); lean = 0.06 + 0.22 * (r_ / 0.075)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=12, ring_count=10, location=V(o, px_ + math.cos(a) * r_, py_ + math.sin(a) * r_, -0.43 + ht / 2))
        bl = bpy.context.object; bl.scale = (0.03, 0.007, ht / 2)
        bl.rotation_euler = (math.sin(a) * -lean, math.cos(a) * lean, a + 1.2); bl.data.materials.append(snake); bpy.ops.object.shade_smooth()

if 'e' in SHOTS or 'f' in SHOTS or 'z' in SHOTS or EXPORT:
    vp = viewport_image() if ('e' in SHOTS or 'z' in SHOTS or EXPORT) else None
    cube('deskE', (1.8, 0.9, 0.035), V(O3, 0, 0.1, -0.0175), M_DESK, bevel=0.003)
    cube('wall', (3, 0.02, 2), V(O3, 0, 0.6, 0.9), mat('wallp', (0.30, 0.31, 0.28), 0.9))
    cube('floorE', (4, 4, 0.01), V(O3, 0, 0, -0.75), wood_floor('floor2'))
    if 'e' in SHOTS or 'z' in SHOTS or EXPORT:
        # monitor
        mon = empty('monitor', V(O3, 0.05, 0.32, 0.0))
        cube('stand', (0.18, 0.14, 0.008), (0, 0, 0.004), M_METAL, bevel=0.003, parent=mon)
        cube('neck', (0.04, 0.02, 0.16), (0, 0.03, 0.085), M_METAL, bevel=0.004, parent=mon)
        cube('bezel', (0.62, 0.022, 0.36), (0, 0.01, 0.29), worn('bezel', (0.03, 0.03, 0.035), 0.4), bevel=0.006, parent=mon)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.0012, 0.295), rotation=(math.radians(90), 0, 0))
        scr = bpy.context.object; scr.scale = (0.6, 0.335, 1); scr.parent = mon
        um = bpy.data.materials.new('ui'); um.use_nodes = True
        b = bsdf(um); b.inputs['Base Color'].default_value = (0.09, 0.09, 0.09, 1); b.inputs['Emission Color'].default_value = (0.09, 0.09, 0.09, 1); b.inputs['Emission Strength'].default_value = 1.0
        b.inputs['Coat Weight'].default_value = 0.6
        if EXPORT:  # the site runs its own screen here
            scr.name = 'monitor_screen'; scr.data.materials.append(mat('monitor_scr', (0.02, 0.02, 0.025), 0.2, emit=(1, 1, 1), emit_s=1))
        else:
            scr.data.materials.append(smudge(um, 0.15))
        cube('webcam', (0.07, 0.025, 0.02), (0, 0.004, 0.482), worn('wc', (0.04, 0.04, 0.045), 0.4), bevel=0.006, parent=mon)
        cyl(0.005, 0.002, (0, -0.0087, 0.482), mat('lens', (0.0, 0.0, 0.01), 0.05, coat=1), rot=(math.radians(90), 0, 0), parent=mon)
        cube('pled', (0.003, 0.0004, 0.0015), (0.29, -0.0006, 0.116), glow('pled', (1.0, 1.0, 1.0), 5), parent=mon)
        if not EXPORT:
            # the Blender window, laid out like the real one around the viewport render
            _uim = {}
            def uimat(col, st=1.0):
                k = (col, st)
                if k not in _uim: _uim[k] = glow('ui%d' % len(_uim), col, st)
                return _uim[k]
            def urect(x0, z0, x1, z1, col, st=1.0, y=-0.0015):
                cube('ui', (x1 - x0, 0.0001, z1 - z0), ((x0 + x1) / 2, y, (z0 + z1) / 2), uimat(col, st), parent=mon)
            def utxt(t, x, z, size=0.0042, col=(0.62, 0.62, 0.62), align='LEFT'):
                text(t, size, (x, -0.0018, z), (math.radians(90), 0, 0), uimat(col), mon, align=align, font=SANS)
            BG, HDR, PNL, FLD, TXT, DIM = (0.035,) * 3, (0.06,) * 3, (0.075,) * 3, (0.13,) * 3, (0.62, 0.62, 0.62), (0.36, 0.36, 0.36)
            BLUE, ORANGE = (0.12, 0.28, 0.62), (0.95, 0.5, 0.12)
            X0, X1, Z0, Z1 = -0.3, 0.3, 0.1275, 0.4625
            urect(X0, Z0, X1, Z1, BG, y=-0.0013)
            # top bar: menus and workspace tabs
            urect(X0, 0.4515, X1, Z1, HDR)
            cyl(0.0035, 0.0001, (-0.293, -0.0017, 0.457), uimat(ORANGE), rot=(math.radians(90), 0, 0), parent=mon)
            x = -0.285
            for w_ in ['File', 'Edit', 'Render', 'Window', 'Help']:
                utxt(w_, x, 0.457); x += len(w_) * 0.0027 + 0.009
            x += 0.01
            for k, w_ in enumerate(['Layout', 'Modeling', 'Sculpting', 'UV Editing', 'Texture Paint', 'Shading', 'Animation', 'Rendering', 'Compositing', 'Scripting']):
                wd = len(w_) * 0.0027 + 0.008
                if k == 0: urect(x - 0.003, 0.4525, x + wd - 0.004, Z1, (0.12,) * 3)
                utxt(w_, x, 0.457, col=(0.85,) * 3 if k == 0 else TXT); x += wd
            utxt('Scene', 0.205, 0.457); utxt('ViewLayer', 0.25, 0.457)
            # 3D viewport: header, toolbar, the render, overlays
            VX0, VX1, VZ0, VZ1 = -0.288, 0.139, 0.171, 0.4435
            urect(X0, 0.4435, 0.14, 0.4515, PNL)
            x = -0.296
            for w_ in ['Object Mode', 'View', 'Select', 'Add', 'Object']:
                if w_ == 'Object Mode': urect(x - 0.002, 0.4445, x + 0.034, 0.4505, FLD)
                utxt(w_, x, 0.4475, 0.0038); x += len(w_) * 0.0025 + 0.01
            for k in range(4): cyl(0.0024, 0.0001, (0.098 + k * 0.009, -0.0017, 0.4475), uimat(BLUE if k == 1 else FLD), rot=(math.radians(90), 0, 0), parent=mon)
            urect(X0, VZ0, VX0, VZ1, PNL)
            for k in range(9):
                urect(-0.2985, 0.433 - k * 0.0115, -0.2895, 0.4405 - k * 0.0115, BLUE if k == 0 else FLD)
            bpy.ops.mesh.primitive_plane_add(size=1, location=((VX0 + VX1) / 2, -0.0016, (VZ0 + VZ1) / 2), rotation=(math.radians(90), 0, 0))
            v = bpy.context.object; v.scale = (VX1 - VX0, VZ1 - VZ0, 1); v.parent = mon; v.data.materials.append(image_mat('vp', vp, 0.75))
            utxt('User Perspective', VX0 + 0.005, VZ1 - 0.007, 0.0038, (0.8,) * 3)
            utxt('(42) Collection | phone_profin', VX0 + 0.005, VZ1 - 0.013, 0.0038, (0.8,) * 3)
            for k, (col, dx, dz) in enumerate([((0.85, 0.2, 0.25), 0.012, -0.004), ((0.45, 0.75, 0.2), -0.002, 0.012), ((0.2, 0.45, 0.9), -0.008, -0.008)]):
                cyl(0.0032, 0.0001, (VX1 - 0.025 + dx, -0.0018, VZ1 - 0.028 + dz), uimat(col), rot=(math.radians(90), 0, 0), parent=mon)
            # outliner
            RX0 = 0.141
            urect(RX0, 0.331, X1, 0.4515, PNL)
            urect(RX0, 0.4435, X1, 0.4515, HDR); utxt('Scene Collection', RX0 + 0.005, 0.4475, 0.0038)
            rows = ['Collection', 'Camera_A', 'Camera_E', 'drawer_top', 'drawer_badges', 'desk', 'phone_medsaver', 'phone_profin', 'phone_snackjam', 'phone_threads', 'phone_wysely', 'lamp', 'monitor']
            for k, r_ in enumerate(rows):
                z = 0.438 - k * 0.0083
                if z < 0.335: break
                if r_ == 'phone_profin': urect(RX0, z - 0.0040, X1, z + 0.0040, BLUE)
                if k % 2: urect(RX0, z - 0.0040, X1, z + 0.0040, (0.082,) * 3, y=-0.00155)
                ind = 0 if k == 0 else 0.008
                urect(RX0 + 0.006 + ind, z - 0.002, RX0 + 0.010 + ind, z + 0.002, ORANGE if r_.startswith('Camera') else (0.4, 0.75, 0.9) if r_ == 'lamp' else (0.85, 0.55, 0.25))
                utxt(r_, RX0 + 0.014 + ind, z, 0.0037, ORANGE if r_ == 'phone_profin' else TXT)
                urect(X1 - 0.008, z - 0.0018, X1 - 0.004, z + 0.0018, DIM)
            # properties: render settings
            urect(RX0, VZ0, X1, 0.329, PNL)
            urect(RX0, VZ0, RX0 + 0.011, 0.329, HDR)
            for k, col in enumerate([(0.75, 0.6, 0.3), (0.85, 0.85, 0.85), (0.7, 0.3, 0.2), (0.35, 0.6, 0.9), (0.85, 0.55, 0.25), (0.4, 0.75, 0.4), (0.8, 0.3, 0.3), (0.6, 0.45, 0.85)]):
                urect(RX0 + 0.0025, 0.318 - k * 0.0115, RX0 + 0.0085, 0.324 - k * 0.0115, BLUE if k == 1 else HDR, y=-0.00155)
                urect(RX0 + 0.0035, 0.319 - k * 0.0115, RX0 + 0.0075, 0.323 - k * 0.0115, col)
            props = [('Render Engine', 'Cycles'), ('Device', 'GPU Compute'), ('', ''), ('v Sampling', None), ('Noise Threshold', '0.0100'), ('Max Samples', '96'), ('Denoise', 'OpenImageDenoise'),
                     ('', ''), ('v Color Management', None), ('View Transform', 'AgX'), ('Look', 'None'), ('Exposure', '0.000'), ('Gamma', '1.000')]
            for k, (lb, val) in enumerate(props):
                z = 0.321 - k * 0.0112
                if not lb: continue
                if val is None: utxt(lb, RX0 + 0.015, z, 0.0039, (0.8,) * 3); continue
                utxt(lb, 0.218, z, 0.0036, TXT, align='RIGHT')
                urect(0.222, z - 0.0038, 0.296, z + 0.0038, FLD); utxt(val, 0.225, z, 0.0036, (0.82,) * 3)
            # timeline and status bar
            urect(X0, 0.1355, X1, VZ0 - 0.001, PNL)
            urect(X0, 0.1625, X1, VZ0 - 0.001, HDR)
            x = -0.295
            for w_ in ['Playback', 'Keying', 'View', 'Marker']:
                utxt(w_, x, 0.1665, 0.0036); x += len(w_) * 0.0025 + 0.009
            utxt('Start  1    End  250', 0.18, 0.1665, 0.0036)
            for k in range(14):
                fx = -0.29 + k * 0.042; utxt(str(k * 20), fx, 0.157, 0.0034, DIM, align='CENTER')
                urect(fx - 0.0003, 0.1365, fx + 0.0003, 0.153, (0.06,) * 3, y=-0.00155)
            for f_ in (1, 42, 96, 160):
                cube('key', (0.0028, 0.0001, 0.0028), (-0.29 + f_ * 0.0021, -0.0017, 0.146), uimat((0.95, 0.75, 0.25)), rot=(0, math.radians(45), 0), parent=mon)
            px = -0.29 + 42 * 0.0021
            urect(px - 0.0006, 0.1365, px + 0.0006, 0.161, (0.25, 0.45, 0.95), 1.4, y=-0.0017)
            urect(px - 0.006, 0.154, px + 0.006, 0.1605, (0.25, 0.45, 0.95), 1.4, y=-0.0017); utxt('42', px, 0.1572, 0.0034, (1, 1, 1), align='CENTER')
            urect(X0, Z0, X1, 0.1352, HDR)
            utxt('Select      Rotate View      Object', -0.295, 0.1314, 0.0034, DIM)
            utxt('Collection | phone_profin | Verts 48,212 | Faces 46,830 | Tris 92,610 | Objects 1/38 | 5.3.1', 0.296, 0.1314, 0.0034, DIM, align='RIGHT')
        # architect lamp on the right, arm reaching over the keyboard
        LB = Vector(V(O3, 0.88, 0.30, 0.0))
        lampo = empty('lampbody', tuple(LB), (0, 0, math.pi))
        paint = worn('lamppaint', (0.10, 0.17, 0.14), 0.35, coat=0.5)
        steel = worn('lampsteel', (0.6, 0.6, 0.62), 0.25, coat=0); bsdf(steel).inputs['Metallic'].default_value = 1.0
        base = cyl(0.075, 0.016, (0, 0, 0.008), paint, parent=lampo, verts=64)
        bv = base.modifiers.new('bv', 'BEVEL'); bv.width = 0.004; bv.segments = 4; bv.limit_method = 'ANGLE'
        cyl(0.028, 0.012, (0.0, 0, 0.022), paint, parent=lampo, verts=40)
        cyl(0.007, 0.004, (-0.045, 0.02, 0.017), mat('lsw', (0.02, 0.02, 0.02), 0.4), parent=lampo)
        P0, P1, P2 = Vector((0.0, 0, 0.03)), Vector((0.10, 0, 0.30)), Vector((0.30, 0, 0.40))
        for a_, b_ in ((P0, P1), (P1, P2)):
            for dy in (-0.009, 0.009): rod(a_ + Vector((0, dy, 0)), b_ + Vector((0, dy, 0)), 0.0035, steel, lampo)
            d = (b_ - a_); nrm = d.cross(Vector((0, 1, 0))).normalized() * 0.014
            spring(a_ + d * 0.15 + nrm, a_ + d * 0.55 + nrm, 0.0028, 14, steel, 0.0007, lampo)
            rod(a_ + d * 0.15 + nrm, a_ + d * 0.15, 0.0008, steel, lampo); rod(a_ + d * 0.55 + nrm, a_ + d * 0.55, 0.0008, steel, lampo)
        for P in (P0, P1, P2):
            cyl(0.011, 0.03, tuple(P), paint, rot=(math.radians(90), 0, 0), parent=lampo, verts=32)
            cyl(0.006, 0.006, tuple(P + Vector((0, 0.018, 0))), steel, rot=(math.radians(90), 0, 0), parent=lampo, verts=6)
        tgt = Vector(V(O3, 0.0, -0.06, 0.0)) - LB; tgt = Vector((-tgt.x, -tgt.y, tgt.z))  # into the lamp's rotated frame
        dl = (tgt - P2).normalized()
        q = (-dl).to_track_quat('Z', 'Y').to_euler()
        neck = P2 + dl * 0.02
        cyl(0.022, 0.03, tuple(neck), paint, rot=q, parent=lampo, verts=40)
        bpy.ops.mesh.primitive_cone_add(radius1=0.075, radius2=0.024, depth=0.10, vertices=64, end_fill_type='NOTHING', location=tuple(P2 + dl * 0.08), rotation=q)
        sh = bpy.context.object; sh.data.materials.append(paint); sh.parent = lampo; bpy.ops.object.shade_smooth()
        so = sh.modifiers.new('t', 'SOLIDIFY'); so.thickness = 0.0016
        bpy.ops.mesh.primitive_cone_add(radius1=0.072, radius2=0.022, depth=0.097, vertices=64, end_fill_type='NOTHING', location=tuple(P2 + dl * 0.081), rotation=q)
        ins = bpy.context.object; ins.data.materials.append(mat('enamel', (0.45, 0.43, 0.40), 0.4)); ins.parent = lampo; bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0752, minor_radius=0.0022, major_segments=64, location=tuple(P2 + dl * 0.13), rotation=q)
        rim = bpy.context.object; rim.data.materials.append(paint); rim.parent = lampo; bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=tuple(P2 + dl * 0.075)); bulb = bpy.context.object
        bulb.data.materials.append(glow('bulb', (1.0, 0.82, 0.6), 2.5)); bulb.parent = lampo; bpy.ops.object.shade_smooth()
        bw = Vector((LB.x - (P2 + dl * 0.1).x, LB.y - (P2 + dl * 0.1).y, (P2 + dl * 0.1).z))
        lamp_light(tuple(bw), V(O3, 0.0, -0.06, 0.0), energy=75, spot=100, size=0.035)
        # keyboard
        kb = empty('kb', V(O3, 0.04, -0.06, 0.0), (0, 0, 0.02))
        cube('kbbody', (0.36, 0.12, 0.014), (0, 0, 0.007), worn('kbm', (0.07, 0.07, 0.08), 0.5), bevel=0.004, parent=kb)
        keym = worn('key', (0.13, 0.13, 0.14), 0.55, coat=0); keyacc = worn('keyacc', (0.85, 0.40, 0.12), 0.5, coat=0)
        legm = mat('leg', (0.55, 0.56, 0.58), 0.6)
        LEG = [['esc','1','2','3','4','5','6','7','8','9','0','-','=','\\','del'],
               ['tab','Q','W','E','R','T','Y','U','I','O','P','[',']'],
               ['caps','A','S','D','F','G','H','J','K','L',';',"'",'ret'],
               ['shift','Z','X','C','V','B','N','M',',','.','/','shift']]
        kfr = worn('kframe', (0.42, 0.43, 0.45), 0.35, coat=0); bsdf(kfr).inputs['Metallic'].default_value = 1.0
        cube('kframe', (0.372, 0.132, 0.01), (0, 0, 0.005), kfr, bevel=0.003, parent=kb)
        coil = [V(O3, -0.14 + 0.006 * math.sin(t * 2.2), 0.01 + t * 0.006, 0.006 + 0.004 * math.cos(t * 2.2)) for t in range(10)]
        cable(coil + [V(O3, -0.16, 0.06, 0.004)], M_CABLE_B, 0.0016)
        for r in range(5):
            for c in range(15 if r < 4 else 9):
                kw = 0.018 if r < 4 else (0.11 if c == 4 else 0.018)
                x = -0.165 + c * 0.0234 + (0.012 if r == 4 else 0)
                if r == 4 and c > 4: x += 0.09
                acc = (r == 0 and c == 0) or (r == 2 and c == 12)
                cube('k', (kw, 0.017, 0.007), (x, 0.045 - r * 0.0225, 0.0175 + (3 - r) * 0.0004), keyacc if acc else keym, bevel=0.003, seg=3, parent=kb)
                lg = LEG[r][c] if r < 4 and c < len(LEG[r]) else ''
                if lg: text(lg, 0.0042 if len(lg) == 1 else 0.0028, (x - 0.0035, 0.049 - r * 0.0225, 0.0212 + (3 - r) * 0.0004), (0, 0, 0), legm, kb, align='LEFT', font=SANS)
        # mouse on a worn pad
        cube('pad', (0.24, 0.2, 0.003), V(O3, 0.37, -0.09, 0.0015), mat('padm', (0.05, 0.05, 0.055), 0.95), bevel=0.004, rot=(0, 0, -0.05))
        mo_ = empty('mouse', V(O3, 0.37, -0.1, 0.0), (0, 0, -0.15))
        MA, MB, MH, MBASE = 0.031, 0.06, 0.021, 0.006
        mwid = lambda v: 0.84 + 0.16 * (1 - (v + 1) / 2)
        mhum = lambda v: 0.5 + 0.5 * (1 - (v + 1) / 2) ** 0.7
        def msurf(x, y):
            v = y / MB; u = x / (MA * mwid(v)); w = max(0.0, 1 - u * u - v * v)
            return MBASE + math.sqrt(w) * MH * mhum(v)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=72, ring_count=36)
        ms = bpy.context.object; ms.parent = mo_
        for vt in ms.data.vertices:
            u, v, w = vt.co
            vt.co = (u * MA * mwid(v), v * MB, MBASE + w * MH * mhum(v) if w > 0 else MBASE * (1 + w))
        ms.data.materials.append(mat('mouse', (0.012, 0.012, 0.014), 0.22)); bpy.ops.object.shade_smooth()
        seam = mat('mseam', (0.005, 0.005, 0.005), 0.8)
        c1 = cable([(0, y, msurf(0, y) + 0.0002) for y in [0.012 + k * 0.0042 for k in range(12)]], seam, 0.00045); c1.parent = mo_
        c2 = cable([(x, 0.012, msurf(x, 0.012) + 0.0002) for x in [-0.024 + k * 0.004 for k in range(13)]], seam, 0.00045); c2.parent = mo_
        wz = msurf(0, 0.036)
        cube('wslot', (0.0075, 0.017, 0.002), (0, 0.036, wz - 0.0004), mat('wslotm', (0.0, 0.0, 0.0), 0.9), parent=mo_)
        wh = cyl(0.0058, 0.0045, (0, 0.036, wz - 0.0016), worn('wheel', (0.09, 0.09, 0.1), 0.7, coat=0), rot=(0, math.radians(90), 0), parent=mo_, verts=28)
        cyl(0.0012, 0.0004, (0.0, -0.004, msurf(0, -0.004) + 0.0002), glow('mled', (0.9, 0.35, 0.1), 3), parent=mo_)

        # laptop beside the monitor: saga code on the left, Metro on the right
        lap = empty('laptop', V(O3, -0.44, 0.13, 0.0), (0, 0, 0.32))
        alu = worn('alu', (0.55, 0.56, 0.58), 0.3, coat=0); bsdf(alu).inputs['Metallic'].default_value = 1.0
        cube('lbase', (0.30, 0.21, 0.012), (0, 0, 0.006), alu, bevel=0.004, parent=lap)
        cube('lwell', (0.274, 0.108, 0.0006), (0, 0.035, 0.0121), mat('lwm', (0.02, 0.02, 0.022), 0.6), parent=lap)
        # keys from kb_tex.py's layout, joined into one mesh; the keycap image is projected straight down onto them
        import json
        kb = json.load(open(os.path.join(TEX, 'kb_layout.json'))); X0, X1, Y0, Y1 = kb['box']
        lkm = mat('kbkeys_scr', (1, 1, 1), 0.38, coat=0.15); kt = lkm.node_tree.nodes.new('ShaderNodeTexImage')
        kt.image = bpy.data.images.load(os.path.join(TEX, 'kb_keys.png')); lkm.node_tree.links.new(kt.outputs['Color'], bsdf(lkm).inputs['Base Color'])
        ks = [cube('lk', (k['w'], k['h'], 0.0014), (k['x'], k['y'], 0.0128), lkm, bevel=0.0011, seg=2, parent=lap) for k in kb['keys']]
        bpy.ops.object.select_all(action='DESELECT')
        for k_ in ks: k_.select_set(True)
        bpy.context.view_layer.objects.active = ks[0]; bpy.ops.object.join(); kj = bpy.context.object
        uvl = kj.data.uv_layers.active
        for poly in kj.data.polygons:
            for li in poly.loop_indices:
                co = kj.data.vertices[kj.data.loops[li].vertex_index].co
                lc = co + kj.location  # joined mesh is relative to the first key; its location is in the laptop's frame
                uvl.data[li].uv = ((lc.x - X0) / (X1 - X0), (lc.y - Y0) / (Y1 - Y0))
        cube('lpad', (0.11, 0.07, 0.0003), (0, -0.06, 0.0122), mat('lpm', (0.45, 0.46, 0.48), 0.25, metal=1), parent=lap)
        lid = empty('lid', (0, 0.104, 0.012), (math.radians(78), 0, 0), lap)
        cube('lidb', (0.30, 0.20, 0.006), (0, 0.10, -0.003), alu, bevel=0.004, parent=lid)
        cube('lbez', (0.296, 0.196, 0.0004), (0, 0.10, 0.0001), mat('lbz', (0.01, 0.01, 0.012), 0.2, coat=1), parent=lid)
        cyl(0.0012, 0.0004, (0, 0.193, 0.0004), mat('cam', (0.0, 0.0, 0.0), 0.1, coat=1), rot=(0, 0, 0), parent=lid)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.10, 0.0004)); ls_ = bpy.context.object
        ls_.scale = (0.28, 0.18, 1); ls_.parent = lid
        if EXPORT:  # the site paints the about page onto this screen itself
            ls_.name = 'laptop_screen'; ls_.data.materials.append(mat('laptop_scr', (0.06, 0.065, 0.08), 0.15, emit=(1, 1, 1), emit_s=1))
        else:
            ls_.data.materials.append(smudge(mat('edbg', (0.06, 0.065, 0.08), 0.1, coat=1, emit=(0.06, 0.065, 0.08), emit_s=1), 0.12))
        if not EXPORT:
            cube('termbg', (0.095, 0.17, 0.0002), (0.088, 0.098, 0.0003), mat('tbg', (0.03, 0.03, 0.035), 0.3, emit=(0.03, 0.03, 0.035), emit_s=1), parent=lid)
            cube('tabbar', (0.28, 0.008, 0.0002), (0, 0.183, 0.0003), mat('tab', (0.1, 0.11, 0.13), 0.3, emit=(0.1, 0.11, 0.13), emit_s=1), parent=lid)
            text('accountsSaga.ts', 0.004, (-0.13, 0.183, 0.0005), (0, 0, 0), C_TXT, lid, align='LEFT', font=MONO)
            code_lines(lid, [
                "import { call, put, takeLatest } from 'redux-saga/effects';",
                "",
                "// low-RAM phones: one account at a time",
                "export function* loadAccounts({ payload }) {",
                "  try {",
                "    const res = yield call(api.accounts, payload.id);",
                "    yield put(accountsLoaded(res.data));",
                "  } catch (e) {",
                "    yield put(accountsFailed(e.message));",
                "  }",
                "}",
                "",
                "export default function* accountsSaga() {",
                "  yield takeLatest(LOAD_ACCOUNTS, loadAccounts);",
                "}",
            ], -0.118, 0.168, 0.0031, 0.0085)
            T_G, T_B, T_Y = glow('t_g', (0.45, 0.85, 0.45)), glow('t_b', (0.45, 0.65, 1.0)), glow('t_y', (0.95, 0.80, 0.35))
            for i, (tag, col, rest) in enumerate([('BUNDLE', T_G, ' index.js 81%'), ('BUNDLE', T_G, ' index.js 100%'), ('LOG', T_B, ' Running "ProfinWealth"'),
                                                  ('WARN', T_Y, ' VirtualizedList is'), ('', C_COM, '  slow to update'), ('info', T_B, ' Reloading app...'),
                                                  ('BUNDLE', T_G, ' index.js 100%'), ('LOG', T_B, ' accounts: 4 loaded'), ('', C_TXT, 'r - reload  d - dev menu')]):
                y = 0.168 - i * 0.0095
                if tag: text(tag, 0.0031, (0.045, y, 0.0005), (0, 0, 0), col, lid, align='LEFT', font=MONO)
                text(rest, 0.0031, (0.045 + len(tag) * 0.00186, y, 0.0005), (0, 0, 0), C_TXT if tag else col, lid, align='LEFT', font=MONO)

        # an Android test phone on a stand, plugged in and running the build
        stand = empty('stand', V(O3, 0.47, 0.19, 0.0), (0, 0, -0.25))
        cube('standb', (0.08, 0.07, 0.006), (0, 0, 0.003), worn('stm', (0.12, 0.12, 0.13), 0.4), bevel=0.002, parent=stand)
        cube('standp', (0.07, 0.006, 0.09), (0, 0.02, 0.045), bpy.data.materials['stm'], bevel=0.002, rot=(math.radians(-20), 0, 0), parent=stand)
        cube('standlip', (0.07, 0.012, 0.01), (0, -0.018, 0.011), bpy.data.materials['stm'], bevel=0.002, parent=stand)
        tp = phone('testphone', O3, (0.071, 0.150, 0.008), (0.30, 0.36, 0.34), (0, 0, 0), 0, True, screen='wysely-30-phone.webp')
        tp.parent = stand; tp.location = (0, 0.0, 0.082); tp.rotation_euler = (math.radians(70), 0, 0)  # origin is the phone's centre: bottom edge rests on the lip
        # USB hub by the laptop, cables to the phone and the laptop
        cube('hub', (0.09, 0.03, 0.012), V(O3, -0.18, 0.06, 0.006), worn('hubm', (0.2, 0.2, 0.22), 0.4), bevel=0.003, rot=(0, 0, 0.15))
        for k in range(3): cube('hubled', (0.0015, 0.0006, 0.0015), V(O3, -0.21 + k * 0.012, 0.0445 + k * 0.002, 0.008), glow('led', (0.3, 0.6, 1.0), 6))
        cable([V(O3, -0.15, 0.065, 0.006), V(O3, -0.02, 0.12, 0.004), V(O3, 0.2, 0.15, 0.004), V(O3, 0.36, 0.13, 0.004), V(O3, 0.45, 0.17, 0.012)], M_CABLE_B, 0.0018)
        cable([V(O3, -0.22, 0.055, 0.006), V(O3, -0.27, 0.08, 0.004), V(O3, -0.30, 0.05, 0.006)], M_CABLE_B, 0.0018)
        # sticky notes on the bezel: the real to-do list
        note(mon, (0.335, -0.0007, 0.29), (math.radians(90), 0, math.radians(-2)), (0.96, 0.84, 0.28), 'low-RAM\ncrash on\nlogin?')
        note(mon, (0.33, -0.0005, 0.43), (math.radians(90), 0, math.radians(-4)), (0.98, 0.55, 0.62), 'Play Store\nbuild v1.4')
        note(mon, (0.33, -0.0006, 0.36), (math.radians(90), 0, math.radians(3)), (0.96, 0.84, 0.28), 'Wysely\nQR redeem\nflow')
        # spike guard at the back, everything plugged into it
        cube('extboard', (0.30, 0.06, 0.03), V(O3, -0.12, 0.47, 0.015), M_WHITE, bevel=0.005, rot=(0, 0, 0.02))
        for k in range(4):
            x = -0.24 + k * 0.075
            cube('sock', (0.03, 0.03, 0.001), V(O3, x, 0.47, 0.0305), mat('sockm', (0.75, 0.74, 0.70), 0.4))
            cube('swled', (0.008, 0.006, 0.003), V(O3, x + 0.028, 0.47, 0.031), glow('swl', (1.0, 0.15, 0.08), 4))
        for k, x in enumerate((-0.24, -0.09)):
            cube('plug', (0.03, 0.035, 0.03), V(O3, x, 0.47, 0.045), M_CABLE_B, bevel=0.004)
            cable([V(O3, x, 0.47, 0.06), V(O3, x + 0.02, 0.38, 0.01), V(O3, x - 0.08 + k * 0.2, 0.26, 0.004)], M_CABLE_B, 0.0025)
        # steel glass of chai
        bpy.ops.mesh.primitive_cone_add(radius1=0.027, radius2=0.033, depth=0.09, location=V(O3, 0.58, 0.02, 0.045), vertices=48)
        tum = bpy.context.object; steel = worn('steel', (0.75, 0.75, 0.77), 0.18, coat=0); bsdf(steel).inputs['Metallic'].default_value = 1.0
        tum.data.materials.append(steel); bpy.ops.object.shade_smooth()
        for z_, r_ in ((0.089, 0.0333), (0.03, 0.0292), (0.06, 0.0312)):
            bpy.ops.mesh.primitive_torus_add(major_radius=r_, minor_radius=0.0013, location=V(O3, 0.58, 0.02, z_), major_segments=48)
            bpy.context.object.data.materials.append(steel); bpy.ops.object.shade_smooth()
        cyl(0.031, 0.002, V(O3, 0.58, 0.02, 0.078), mat('chai', (0.45, 0.28, 0.14), 0.15, coat=1))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.0016, location=V(O3, 0.5, 0.1, 0.0002))
        ring = bpy.context.object; ring.scale = (1, 1, 0.05); ring.data.materials.append(mat('ring', (0.10, 0.07, 0.04), 0.7))
        # headphones lying flat, left of the keyboard
        hp = worn('hpm', (0.05, 0.05, 0.06), 0.45)
        arc = [V(O3, -0.64 + 0.085 * math.cos(a), -0.13 + 0.085 * math.sin(a), 0.016) for a in [i * math.pi / 8 for i in range(9)]]
        cable(arc, hp, 0.0075)
        cable([(p[0], p[1], p[2] + 0.007) for p in arc[1:-1]], worn('hppad', (0.03, 0.03, 0.035), 0.7, coat=0), 0.006)
        leather = mat('leather', (0.02, 0.02, 0.022), 0.55, coat=0.3)
        for k in (0, -1):
            cx, cy = arc[k][0], arc[k][1] - 0.01
            cyl(0.036, 0.024, (cx, cy, 0.012), hp, verts=48)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.009, location=(cx, cy, 0.026), major_segments=48)
            t_ = bpy.context.object; t_.scale = (1, 1, 0.8); t_.data.materials.append(leather); bpy.ops.object.shade_smooth()
            cyl(0.02, 0.002, (cx, cy, 0.025), mat('mesh', (0.06, 0.06, 0.065), 0.9), verts=32)
            cyl(0.006, 0.03, (cx, cy + 0.04, 0.02), M_METAL, rot=(math.radians(90), 0, 0), verts=12)
        # game controller: Snack Jam gets tested on more than phones
        ctl = empty('ctl', V(O3, 0.68, -0.20, 0.0), (0, 0, 0.5))
        cm_ = worn('ctlm', (0.12, 0.13, 0.15), 0.45)
        for dx in (-0.045, 0.045):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(dx, -0.01, 0.018)); g_ = bpy.context.object
            g_.scale = (0.04, 0.05, 0.022); g_.data.materials.append(cm_); g_.parent = ctl; bpy.ops.object.shade_smooth()
        cube('ctlc', (0.09, 0.05, 0.028), (0, 0.005, 0.016), cm_, bevel=0.012, parent=ctl)
        for dx in (-0.03, 0.02): cyl(0.009, 0.01, (dx, -0.01, 0.034), mat('stick', (0.03, 0.03, 0.03), 0.6), parent=ctl)
        for k, col in enumerate([(0.9, 0.3, 0.3), (0.3, 0.8, 0.4), (0.3, 0.5, 0.95), (0.95, 0.8, 0.3)]):
            a = k * math.pi / 2; cyl(0.004, 0.004, (0.045 + 0.009 * math.cos(a), 0.012 + 0.009 * math.sin(a), 0.031), mat('btn%d' % k, col, 0.4), parent=ctl)
        # open notebook: level-generation notes and screen sketches
        nb = empty('nb', V(O3, -0.04 - 0.24, -0.20, 0.0), (0, 0, 0.12))
        cube('nbcover', (0.30, 0.21, 0.004), (0, 0, 0.002), worn('nbc', (0.10, 0.14, 0.22), 0.6, coat=0), bevel=0.002, parent=nb)
        for dx in (-0.073, 0.073): cube('page', (0.142, 0.2, 0.004), (dx, 0, 0.006), M_PAPER, parent=nb)
        rule = mat('rule', (0.55, 0.65, 0.85), 0.8)
        for k in range(16):
            for dx in (-0.073, 0.073): cube('rl', (0.13, 0.0006, 0.0001), (dx, 0.085 - k * 0.011, 0.0081), rule, parent=nb)
        cube('margin', (0.0007, 0.19, 0.0001), (-0.125, 0, 0.0081), mat('marg', (0.85, 0.35, 0.35), 0.8), parent=nb)
        cube('gutter', (0.004, 0.2, 0.001), (0, 0, 0.0085), mat('gut', (0.6, 0.58, 0.55), 0.8), parent=nb)
        text('snack jam\n- seeds per world\n- daily = date hash\n- 2,000 levels ok\n- undo stack?', 0.0105, (-0.135, 0.06, 0.0082), (0, 0, 0.0), M_INK, nb, align='LEFT')
        inkm = M_INK
        for k in range(3):
            x = 0.025 + k * 0.042
            for (sx, sy, w_, h_) in [(0, 0.03, 0.03, 0.0012), (0, -0.03, 0.03, 0.0012), (-0.015, 0, 0.0012, 0.06), (0.015, 0, 0.0012, 0.06), (0, 0.015, 0.022, 0.0008), (0, 0.005, 0.022, 0.0008)]:
                cube('sk', (w_, h_, 0.0002), (x + sx, sy + 0.01, 0.0082), inkm, parent=nb)
        cyl(0.0045, 0.14, V(O3, -0.20, -0.25, 0.012), mat('pen', (0.05, 0.05, 0.06), 0.3), rot=(0, math.radians(90), 0.4))
        # coins and a charger brick by the monitor stand
        coin(V(O3, 0.21, 0.06, 0.0009), 0.0115, (0.75, 0.58, 0.25)); coin(V(O3, 0.226, 0.068, 0.0027), 0.0125, (0.7, 0.7, 0.72))
        cube('brickE', (0.045, 0.045, 0.028), V(O3, -0.31, 0.38, 0.014), M_WHITE, bevel=0.006)
        # wall calendar, December 2026, the 30th circled
        cal = empty('cal', V(O3, 0.68, 0.578, 0.60), (math.radians(90), 0, math.radians(1.5)))  # the window took its old spot
        cube('calp', (0.24, 0.34, 0.001), (0, 0, 0), M_PAPER, parent=cal)
        cube('calimg', (0.24, 0.15, 0.0004), (0, 0.095, 0.0007), mat('calim', (0.25, 0.42, 0.45), 0.7), parent=cal)
        text('DECEMBER 2026', 0.014, (0, 0.003, 0.0008), (0, 0, 0), M_INK, cal, font=SANSB)
        for i, d_ in enumerate('MTWTFSS'):
            text(d_, 0.007, (-0.1 + i * 0.033, -0.022, 0.0008), (0, 0, 0), mat('cald', (0.6, 0.15, 0.1), 0.6), cal, font=SANSB)
        for day in range(1, 32):
            k = day + 0  # 1 Dec 2026 is a Tuesday
            col_, row = k % 7, k // 7
            text(str(day), 0.0075, (-0.1 + col_ * 0.033, -0.042 - row * 0.024, 0.0008), (0, 0, 0), M_INK, cal, font=SANS)
            if day == 30:
                bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0009, location=(-0.1 + col_ * 0.033, -0.042 - row * 0.024 + 0.0005, 0.0009))
                ci = bpy.context.object; ci.scale = (1.2, 0.85, 0.2); ci.data.materials.append(mat('redpen', (0.75, 0.08, 0.06), 0.5)); ci.parent = cal
        cyl(0.002, 0.01, V(O3, 0.68, 0.575, 0.775), M_METAL, rot=(math.radians(90), 0, 0))
        # a window over the left of the desk: the city at night, raining. The glass glows and a cool light just inside it
        # puts moonlight on the wall and the desk, against the warm lamp
        WX, WZ, WW, WH_ = -0.72, 0.62, 0.60, 0.70
        wf = worn('winframe', (0.72, 0.71, 0.66), 0.5, coat=0.1)
        for sx in (-1, 1): cube('wstile', (0.04, 0.045, WH_), V(O3, WX + sx * (WW / 2 - 0.02), 0.568, WZ), wf, bevel=0.003)
        for sz in (-1, 1): cube('wrail', (WW, 0.045, 0.04), V(O3, WX, 0.568, WZ + sz * (WH_ / 2 - 0.02)), wf, bevel=0.003)
        cube('wmull', (0.022, 0.03, WH_ - 0.06), V(O3, WX, 0.572, WZ), wf, bevel=0.002)
        cube('wtran', (WW - 0.06, 0.03, 0.022), V(O3, WX, 0.572, WZ + 0.09), wf, bevel=0.002)
        cube('wsill', (WW + 0.08, 0.10, 0.024), V(O3, WX, 0.545, WZ - WH_ / 2 - 0.01), wf, bevel=0.004)
        rplane('window_glass', WW - 0.07, WH_ - 0.07, 0.0, V(O3, WX, 0.586, WZ), image_mat('window_scr', os.path.join(TEX, 'window_city.png'), 1.2), rot=(math.radians(90), 0, 0))
        bpy.ops.object.light_add(type='AREA', location=V(O3, WX, 0.55, WZ), rotation=(math.radians(90), 0, 0))
        ml = bpy.context.object; ml.data.shape = 'RECTANGLE'; ml.data.size = WW - 0.08; ml.data.size_y = WH_ - 0.08
        ml.data.energy = 9; ml.data.color = (0.55, 0.68, 1.0)
        # a small succulent on the sill
        sy = 0.53; sz_ = WZ - WH_ / 2 + 0.002
        cyl(0.032, 0.055, V(O3, WX - 0.18, sy, sz_ + 0.0275), worn('terracotta', (0.55, 0.26, 0.16), 0.75, coat=0), verts=20)
        cyl(0.028, 0.004, V(O3, WX - 0.18, sy, sz_ + 0.052), mat('soil', (0.07, 0.05, 0.035), 0.95), verts=20)
        leaf = mat('leaf', (0.16, 0.30, 0.17), 0.45, coat=0.3)
        for k in range(9):
            a = k * 2.4; r_ = 0.006 + 0.0025 * k
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.01, segments=10, ring_count=6, location=V(O3, WX - 0.18 + math.cos(a) * r_ * 0.6, sy + math.sin(a) * r_ * 0.6, sz_ + 0.066 + 0.002 * (9 - k)))
            lf = bpy.context.object; lf.scale = (0.7, 0.7, 1.9 - 0.08 * k); lf.rotation_euler = (math.sin(a) * 0.5, -math.cos(a) * 0.5, 0)
            lf.data.materials.append(leaf); bpy.ops.object.shade_smooth()
        # anime figures behind the phone stand: original characters, PVC sheen, clear bases
        def pvc(name, col): return mat(name, col, 0.32, coat=0.7)
        def figure(loc, rotz, hair, outfit, skin=(0.93, 0.76, 0.62), scale=1.0, pose='sword', chibi=False):
            f = empty('fig', loc, (0, 0, rotz)); f.scale = (scale, scale, scale)
            clear = mat('fbase', (0.9, 0.95, 1.0), 0.05, coat=1); bsdf(clear).inputs['Transmission Weight'].default_value = 1.0
            cyl(0.035, 0.006, (0, 0, 0.003), clear, parent=f, verts=48)
            mo, ms, mh = pvc('out' + str(outfit), outfit), pvc('skin', skin), pvc('hair' + str(hair), hair)
            hs = 1.7 if chibi else 1.0
            leg_h = 0.03 if chibi else 0.06
            for dx in (-0.009, 0.009):
                cyl(0.0055, leg_h, (dx, 0, 0.006 + leg_h / 2), pvc('pants', (0.08, 0.08, 0.1)), rot=(0, dx * 3, 0), parent=f, verts=16)
            tz = 0.006 + leg_h
            bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.012, depth=leg_h * 0.9, location=(0, 0, tz - leg_h * 0.25), vertices=24)
            coat_ = bpy.context.object; coat_.data.materials.append(mo); coat_.parent = f
            cube('torso', (0.024, 0.014, 0.034 if not chibi else 0.022), (0, 0, tz + (0.017 if not chibi else 0.011)), mo, bevel=0.005, parent=f)
            top = tz + (0.034 if not chibi else 0.022)
            if pose == 'sword':
                cyl(0.004, 0.03, (0.017, 0, top - 0.004), mo, rot=(0, math.radians(-130), 0), parent=f, verts=12)
                cyl(0.004, 0.028, (-0.017, 0, top - 0.014), mo, rot=(0, math.radians(25), 0), parent=f, verts=12)
                cube('blade', (0.0025, 0.0012, 0.09), (0.04, 0, top + 0.035), mat('blade', (0.8, 0.82, 0.86), 0.15, metal=1), rot=(0, math.radians(-25), 0), parent=f)
                cube('hilt', (0.012, 0.004, 0.003), (0.027, 0, top + 0.006), pvc('hilt', (0.6, 0.45, 0.15)), rot=(0, math.radians(-25), 0), parent=f)
            else:  # arms crossed
                cube('arms', (0.03, 0.01, 0.008), (0, -0.009, top - 0.012), mo, bevel=0.003, parent=f)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012 * hs, location=(0, 0, top + 0.013 * hs)); hd = bpy.context.object
            hd.data.materials.append(ms); hd.parent = f; bpy.ops.object.shade_smooth()
            for ex in (-0.0045 * hs, 0.0045 * hs):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0022 * hs, location=(ex, -0.0105 * hs, top + 0.012 * hs)); e_ = bpy.context.object
                e_.scale = (0.8, 0.4, 1.3); e_.data.materials.append(pvc('eye' + str(hair), [c * 0.6 for c in hair])); e_.parent = f
            # hair: a cap plus spikes, the part every figure is recognised by
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0128 * hs, location=(0, 0.0015, top + 0.015 * hs)); cap = bpy.context.object
            cap.scale = (1, 1, 0.85); cap.data.materials.append(mh); cap.parent = f; bpy.ops.object.shade_smooth()
            for k in range(9):
                a = k / 9 * math.pi * 2
                bpy.ops.mesh.primitive_cone_add(radius1=0.0055 * hs, radius2=0, depth=0.02 * hs, vertices=8,
                    location=(math.cos(a) * 0.009 * hs, math.sin(a) * 0.009 * hs + 0.003, top + 0.02 * hs + (0.004 if math.sin(a) > 0 else 0)))
                sp = bpy.context.object; sp.data.materials.append(mh); sp.parent = f
                sp.rotation_euler = (-math.sin(a) * 1.1 - 0.3, math.cos(a) * 1.1, 0)
            return f
        # one still boxed, window front, never opened
        bx = empty('figbox', V(O3, 0.64, 0.48, 0.0), (0, 0, -0.35))
        cube('box', (0.11, 0.08, 0.17), (0, 0, 0.085), mat('boxm', (0.08, 0.10, 0.18), 0.6), bevel=0.002, parent=bx)
        cube('boxband', (0.112, 0.082, 0.03), (0, 0, 0.155), mat('boxb', (0.95, 0.55, 0.12), 0.6), parent=bx)
        win = mat('win', (0.9, 0.95, 1.0), 0.04, coat=1); bsdf(win).inputs['Transmission Weight'].default_value = 1.0
        cube('boxwin', (0.08, 0.002, 0.1), (0, -0.04, 0.075), win, parent=bx)
        text('STARFALL\nBLADE', 0.011, (0, -0.0415, 0.155), (math.radians(90), 0, 0), mat('boxt', (0.08, 0.06, 0.05), 0.5), bx, font=SANSB)

        bpy.ops.object.light_add(type='POINT', location=V(O3, 0.42, 0.25, 0.28)); fl = bpy.context.object
        fl.data.energy = 3; fl.data.color = (1.0, 0.85, 0.7); fl.data.shadow_soft_size = 0.05
        # Goku and Luffy: GLBs downloaded by Danish into figures/, scaled to ~20 cm and stood on clear bases
        FIG = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'figures')
        def import_figure(path, loc, rotz, height, arms, down):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=path)
            new = [o for o in bpy.data.objects if o not in before]
            def box(o): return [o.matrix_world @ Vector(c) for c in o.bound_box]
            # drop helper meshes (no material) and anything floating above the head (Goku's halo)
            for o in [o for o in new if o.type == 'MESH' and not o.data.materials]: new.remove(o); bpy.data.objects.remove(o)
            ms = [o for o in new if o.type == 'MESH']
            for o in list(ms):
                if min(p.z for p in box(o)) > max(max(p.z for p in box(q)) for q in ms if q is not o):
                    ms.remove(o); new.remove(o); bpy.data.objects.remove(o)
            # T-pose to arms down: rotate each upper arm about its head, in world space
            arm = next(o for o in new if o.type == 'ARMATURE'); bpy.context.view_layer.update()
            D = Vector(down)
            for name, side in arms:
                pb = arm.pose.bones[name]; mw = arm.matrix_world
                h, t = mw @ pb.head, mw @ pb.tail
                out = (t - h); out = out - D * out.dot(D); out.normalize()
                want = (D * 0.94 + out * 0.34).normalized()
                R = (t - h).normalized().rotation_difference(want).to_matrix().to_4x4()
                pb.matrix = mw.inverted() @ Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ mw @ pb.matrix
                bpy.context.view_layer.update()
            # PVC sheen on the painted textures
            for o in ms:
                for m in o.data.materials:
                    if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                        pb_ = m.node_tree.nodes['Principled BSDF']; pb_.inputs['Coat Weight'].default_value = 0.5; pb_.inputs['Roughness'].default_value = 0.45
            pts = [p for o in ms for p in box(o)]
            mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            outer = empty('fig', V(O3, loc[0], loc[1], 0.006), (0, 0, rotz)); k = height / (mx.z - mn.z); outer.scale = (k, k, k)
            inner = empty('figin', (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z), parent=outer)
            for o in new:
                if o.parent is None: o.parent = inner
            clear = mat('fbase', (0.9, 0.95, 1.0), 0.05, coat=1); bsdf(clear).inputs['Transmission Weight'].default_value = 1.0
            cyl(height * 0.26, 0.006, V(O3, loc[0], loc[1], 0.003), clear, verts=48)
        FIGS = (('goku', (0.50, 0.41), -0.3, 0.23, [('bone_019_29', -1), ('bone_033_43', 1)], (0, 0, -1)),
                ('luffy', (0.62, 0.36), -0.1, 0.19, [('arm left shoulder 2_073', 1), ('arm right shoulder 2_095', -1)], (0, 0, -1)))
        for name, loc, rz, ht, arms, down in FIGS:
            f_ = os.path.join(FIG, name + '.glb')
            if os.path.exists(f_): import_figure(f_, loc, rz, ht, arms, down)
            else: print('no figure file:', f_)
        # heater glow from the floor on the left: it's December
        bpy.ops.object.light_add(type='AREA', location=V(O3, -1.0, -0.4, -0.25))
        ht = bpy.context.object; ht.data.energy = 16; ht.data.size = 0.35; ht.data.color = (1.0, 0.42, 0.14)
        ht.rotation_euler = (Vector(V(O3, -0.4, 0.3, 0.2)) - ht.location).to_track_quat('-Z', 'Y').to_euler()
        fill_light(V(O3, 0.7, -0.9, 0.7), O3, 4)
        room_decor(O3)

    # the contact phone, face up near the front edge, buzzing
    cp = empty('contact', V(O3, 0.24 if ('e' in SHOTS or EXPORT) else 0.0, -0.25, 0.0), (0, 0, -0.22))
    w, h, d = 0.072, 0.152, 0.009
    cube('cbody', (w, h, d), (0, 0, d / 2), worn('cbm', (0.06, 0.07, 0.10)), bevel=w * 0.13, seg=6, parent=cp)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, d + 0.0002))
    s = bpy.context.object; s.scale = (w - 0.006, h - 0.012, 1); s.parent = cp
    ls = bpy.data.materials.new('lock'); ls.use_nodes = True
    nt = ls.node_tree; n = nt.nodes; b = bsdf(ls)
    grad = n.new('ShaderNodeTexGradient'); tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(90))
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.01, 0.02, 0.03, 1); ramp.color_ramp.elements[1].color = (0.08, 0.04, 0.02, 1)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color']); nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.2; b.inputs['Coat Weight'].default_value = 1
    s.data.materials.append(smudge(ls, 0.1))
    wt = mat('lockw', (1, 1, 1), 0.4, emit=(1, 1, 1), emit_s=3.0)
    dim = mat('lockd', (0.7, 0.7, 0.7), 0.4, emit=(0.75, 0.75, 0.75), emit_s=2.0)
    text('10:42', 0.016, (0, 0.045, d + 0.0004), (0, 0, 0), wt, cp, font=SANS)
    text('Wednesday, 30 December', 0.0036, (0, 0.03, d + 0.0004), (0, 0, 0), dim, cp, font=SANS)
    HOT['f'] = [('mail', cube('notif', (0.062, 0.03, 0.0003), (0, -0.002, d + 0.0005), mat('ncard', (0.02, 0.02, 0.025), 0.9, emit=(0.13, 0.14, 0.16), emit_s=1.4), bevel=0.004, seg=3, parent=cp))]
    cube('appicon', (0.0065, 0.0065, 0.0002), (-0.024, 0.0085, d + 0.0008), mat('icon', (1.0, 0.55, 0.25), 0.4, emit=(1.0, 0.55, 0.25), emit_s=3), bevel=0.0015, parent=cp)
    text('MAIL  ·  now', 0.0029, (-0.0185, 0.0085, d + 0.0008), (0, 0, 0), dim, cp, font=SANS, align='LEFT')
    text('danishcse091@gmail.com', 0.0045, (-0.027, 0.0005, d + 0.0008), (0, 0, 0), wt, cp, font=SANSB, align='LEFT')
    text('Hiring for React Native? Tap to write to me.', 0.0031, (-0.027, -0.0085, d + 0.0008), (0, 0, 0), dim, cp, font=SANS, align='LEFT')
    cube('homebar', (0.022, 0.0012, 0.0002), (0, -h / 2 + 0.012, d + 0.0005), wt, bevel=0.0005, parent=cp)
    if 'f' in SHOTS and 'e' not in SHOTS:
        lamp_light(V(O3, -0.3, 0.2, 0.6), V(O3, 0, -0.25, 0), energy=30)
        fill_light(V(O3, 0.5, -0.9, 0.6), O3, 2)

# ======================================================================
# shots
# ======================================================================
if 'a' in SHOTS:
    shoot(camera('A', V(O1, 0.0, -0.66, 0.80), V(O1, 0.0, -0.03, 0.0), 40, 5.6, V(O1, 0, -0.05, 0)), 'a-desktop-topdown.png', 1600, 1000)
if 'b' in SHOTS:
    shoot(camera('B', V(O1, 0.05, -0.78, 0.30), V(O1, -0.02, -0.12, 0.03), 42, 2.4, V(O1, -0.1, -D / 2 - 0.02, H / 2 + 0.01)), 'b-desktop-front.png', 1600, 1000)
if 'c' in SHOTS:
    lit = P['lit']; lit.location = V(O1, -0.01, -0.09, 0.20); lit.rotation_euler = (math.radians(44), math.radians(-5), math.radians(3))
    shoot(camera('C', V(O1, 0.0, -0.36, 0.47), V(O1, -0.01, -0.06, 0.18), 50, 2.8, V(O1, -0.01, -0.09, 0.21)), 'c-mobile-lifted.png', 900, 1600)
if 'd' in SHOTS:
    shoot(camera('Dd', V(O2, 0.0, -0.50, 0.60), V(O2, 0.0, -0.03, 0.0), 40, 8.0, V(O2, 0, -0.05, 0)), 'd-drawer2-experience.png', 1600, 1000)
if 'e' in SHOTS:
    shoot(camera('E', V(O3, 0.0, -1.12, 0.56), V(O3, -0.04, 0.10, 0.16), 32, 5.6, V(O3, 0.0, 0.15, 0.1)), 'e-desktop-about.png', 1600, 1000)
if 'z' in SHOTS:  # figure close-up for checking
    shoot(camera('Z', V(O3, 0.5, -0.05, 0.2), V(O3, 0.5, 0.34, 0.1), 50, 11.0, V(O3, 0.5, 0.34, 0.1)), '_figs.png', 900, 600)
if 'f' in SHOTS:
    cx = 0.24 if 'e' in SHOTS else 0.0
    shoot(camera('F', V(O3, cx + 0.03, -0.33, 0.30), V(O3, cx, -0.255, 0.0), 48, 8.0, V(O3, cx, -0.25, 0.005)), 'f-mobile-contact.png', 900, 1600)


# ======================================================================
# export: the live desk for the site
# ======================================================================
BAKE_OUT = os.path.join(ROOT, 'app', 'public', 'models', 'bake')

def bake_static(static, lamp, movers):
    """Join each group into one mesh with its own UV atlas, bake COMBINED (no glossy: it would freeze one view's highlights),
    save webp at full and half size, and give the mesh a single material the site swaps for the baked image."""
    import bmesh
    os.makedirs(BAKE_OUT, exist_ok=True)
    sc.cycles.samples = int(os.environ.get('BAKE_SAMPLES', '128'))
    sc.render.bake.margin = 6
    for o in movers: o.hide_render = True  # nothing that moves may leave a shadow on the desk
    env = {'wallp', 'floor2', 'dc_rug', 'dc_rugb0', 'dc_rugb1', 'dc_rugb2'}
    kids = [o for o in static.children if o.type == 'MESH']
    mn = lambda o: o.active_material.name if o.active_material else ''
    groups = [('desk', [o for o in kids if mn(o) and mn(o) not in env and not mn(o).startswith('dc_') and not mn(o).endswith('_scr')], 4096),
              ('room', [o for o in kids if mn(o) in env], 2048),
              ('decor', [o for o in kids if mn(o).startswith('dc_') and mn(o) not in env], 2048),
              ('lamp', [o for o in lamp.children if o.type == 'MESH' and o.active_material and o.active_material.name != 'bulb'], 1024)]
    for name, obs, res in groups:
        if not obs: continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active; ob.name = 'bake_' + name
        me = ob.data
        uv = me.uv_layers.new(name='bake'); me.uv_layers.active = uv
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0015, area_weight=0.0, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        img = bpy.data.images.new('bake_' + name, res, res, alpha=False, float_buffer=False)
        for slot in ob.material_slots:
            m_ = slot.material
            if not m_ or not m_.use_nodes: continue
            nd = m_.node_tree.nodes.new('ShaderNodeTexImage'); nd.image = img; nd.name = 'BAKE_TARGET'
            m_.node_tree.nodes.active = nd
        t0 = __import__('time').time()
        if True:
          bpy.ops.object.bake(type='COMBINED', pass_filter={'DIRECT', 'INDIRECT', 'DIFFUSE', 'EMIT', 'TRANSMISSION'}, use_clear=True)
          print('baked', name, len(me.polygons), 'faces in', round(__import__('time').time() - t0), 's')
          sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.quality = 88
          img.save_render(os.path.join(BAKE_OUT, name + '.webp'), scene=sc)
          if res > 1024:
              img.scale(res // 2, res // 2); img.save_render(os.path.join(BAKE_OUT, name + '-half.webp'), scene=sc)
        for slot in ob.material_slots:  # tidy the nodes off the shared materials again
            m_ = slot.material
            if m_ and m_.use_nodes and 'BAKE_TARGET' in m_.node_tree.nodes: m_.node_tree.nodes.remove(m_.node_tree.nodes['BAKE_TARGET'])
        # only the baked UVs travel to the site, and one material: one draw call
        for l in [l for l in me.uv_layers if l.name != 'bake']: me.uv_layers.remove(l)
        me.materials.clear(); me.materials.append(mat('bake_' + name, (1, 1, 1), 1.0))
        for pl in me.polygons: pl.material_index = 0
    for o in movers: o.hide_render = False

def export_desk(path):
    import bmesh
    O = Vector(O3)
    objs = bpy.data.objects
    for o in list(objs):
        if o.type == 'CAMERA': objs.remove(o)  # lights stay until the bake is done

    # real-time budget: glyphs and tubes tessellated for screens, not for close-up Cycles frames
    for o in objs:
        if o.type == 'FONT': o.data.resolution_u = 2
        elif o.type == 'CURVE':
            spring = o.parent is not None and o.parent.name.startswith('lampbody')
            o.data.resolution_u = 1 if spring else min(o.data.resolution_u, 4)
            o.data.bevel_resolution = 0 if spring else min(o.data.bevel_resolution, 1)
    # pedestal carcass around the two drawers
    px = O1[0]
    for sx in (-1, 1):
        cube('pedestal_side', (0.018, 0.8, 0.715), (px + sx * 0.369, 0.05, -0.3925), M_DESK)
    cube('pedestal_back', (0.756, 0.018, 0.715), (px, 0.44, -0.3925), M_DESK)
    cube('pedestal_shelf', (0.72, 0.8, 0.018), (px, 0.05, O2[2] - 0.05), M_DESK)
    cube('pedestal_kick', (0.72, 0.018, 0.36), (px, -0.33, -0.57), M_FRONT)

    # figures: pose the mesh for good and drop the rigs
    for o in list(objs):
        if o.type == 'MESH':
            for md in list(o.modifiers):
                if md.type == 'ARMATURE':
                    bpy.context.view_layer.objects.active = o
                    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.context.view_layer.update()
    for o in list(objs):
        if o.type == 'ARMATURE':
            for c in o.children: c.matrix_parent_inverse = Matrix(); w = c.matrix_world.copy(); c.parent = o.parent; c.matrix_world = w
            objs.remove(o)
    bpy.context.view_layer.update()

    def top(o):
        while o.parent: o = o.parent
        return o
    def center(o):
        pts = [x.matrix_world @ Vector(c) for x in [o] + list(o.children_recursive) if x.type in ('MESH', 'CURVE', 'FONT') for c in x.bound_box]
        return sum(pts, Vector()) / len(pts) if pts else o.matrix_world.translation
    def reparent(c, p):
        w = c.matrix_world.copy(); c.parent = p; c.matrix_world = w
    def tag(o, **kw):
        for k, v in kw.items(): o[k] = v
        return o

    # movable things: one root each, tagged for the physics
    PIDS = {'profin': 'profinwealth', 'lit': 'profinwealth', 'wysely': 'wysely', 'medsaver': 'medsaver', 'snackjam': 'snackjam',
            'threads': 'threads', 'ycdir': 'ycdir', 'tablet': 'promptinjection'}
    dyn = []
    for n, pid in PIDS.items():
        dyn.append(tag(objs[n], kind='dyn', pid=pid, mass=0.45 if n == 'tablet' else 0.18, snd='phone'))
    dyn.append(tag(objs['contact'], kind='dyn', pid='mail', mass=0.19, snd='phone'))
    dyn.append(tag(objs['mouse'], kind='dyn', mass=0.09, snd='plastic'))
    dyn.append(tag(objs['ctl'], kind='dyn', mass=0.22, snd='plastic'))
    stand = next(o for o in objs if o.type == 'EMPTY' and o.name.startswith('stand') and any(c.name.startswith('testphone') for c in o.children))
    dyn.append(tag(stand, kind='dyn', pid='testphone', mass=0.35, snd='plastic'))
    def group(name, near, r, zmax, **kw):
        g = empty(name, near)
        bpy.context.view_layer.update()  # a new empty has no matrix_world until the depsgraph runs
        for o in [o for o in objs if o.parent is None and o is not g and o.type != 'EMPTY']:
            c = center(o)
            if (Vector((c.x, c.y)) - Vector(near[:2])).length < r and -0.01 < c.z < zmax: reparent(o, g)
        return tag(g, **kw)
    dyn.append(group('chai', V(O3, 0.58, 0.02, 0.0), 0.05, 0.12, kind='dyn', mass=0.25, snd='metal'))
    hp = empty('headphones', V(O3, -0.64, -0.10, 0.0))
    bpy.context.view_layer.update()
    for o in [o for o in objs if o.parent is None and o.type != 'EMPTY']:
        c = center(o) - O
        if -0.77 < c.x < -0.51 and -0.19 < c.y < -0.03 and -0.01 < c.z < 0.06: reparent(o, hp)
    dyn.append(tag(hp, kind='dyn', mass=0.25, snd='plastic'))
    nb = objs['nb']
    for o in [o for o in objs if o.parent is None and o.type == 'MESH']:
        c = center(o) - O
        if abs(c.x + 0.20) < 0.08 and abs(c.y + 0.25) < 0.03 and c.z < 0.03: reparent(o, nb)  # the pen goes where the notebook goes
    dyn.append(tag(nb, kind='dyn', mass=0.3, snd='paper'))
    for i, f in enumerate([o for o in objs if o.type == 'EMPTY' and o.name.split('.')[0] == 'fig']):
        g = group('figure%d' % i, tuple(f.matrix_world.translation), 0.04, 0.012, kind='dyn', mass=0.25, snd='plastic', pid=('goku', 'luffy')[i])
        reparent(f, g); dyn.append(g)
    badges = [tag(o, kind='badge', pid=pid) for o, pid in zip(sorted([o for o in objs if o.type == 'EMPTY' and o.name.startswith('badge')], key=lambda o: o.name),
                                                              ['scriptbox', 'ikior', 'trainee', 'engineer'])]
    tag(objs['lampbody'], kind='lamp')
    chair = tag(objs['chair'], kind='chair')

    # colliders: boxes taken from the real surfaces
    cols = []
    def col(src, parent=None, dims=None, loc=None):
        e = empty('col', tuple(loc) if loc else (0, 0, 0))
        if src is not None: e.matrix_world = Matrix.LocRotScale(src.matrix_world.translation + (src.matrix_world.to_quaternion() @ Vector([(a + b) / 2 for a, b in zip(src.bound_box[0], src.bound_box[6])])), src.matrix_world.to_quaternion(), None)
        d = dims or src.dimensions
        e['col'] = 1; e['hx'], e['hy'], e['hz'] = d[0] / 2, d[1] / 2, d[2] / 2
        if parent: reparent(e, parent)
        cols.append(e); return e
    for n in ('deskE', 'wall', 'floorE', 'pad', 'extboard'): col(objs[n])
    for o in objs:
        if o.name.startswith('pedestal'): col(o)
        if o.parent and o.parent.name == 'monitor' and o.name.startswith('stand'): col(o)
        if o.parent and o.parent.name == 'kb' and o.name.startswith('kframe'): col(o)
        if o.parent and o.parent.name == 'laptop' and o.name.startswith('lbase'): col(o)
    col(None, dims=(0.15, 0.15, 0.03), loc=V(O3, 0.88, 0.30, 0.015))

    # drawers: everything inside moves with its drawer, except what can be picked up
    drawers = []
    for i, (Od, pid) in enumerate(((O1, 'top'), (O2, 'badges'))):
        g = tag(empty('drawer_' + pid, Od), kind='drawer', pid=pid)
        bpy.context.view_layer.update()
        for o in [o for o in objs if o.parent is None and o is not g and o not in dyn and o not in cols]:
            c = center(o)
            if abs(c.x - Od[0]) < 0.4 and -0.42 < c.y < 0.2 and Od[2] - 0.06 < c.z < Od[2] + 0.13: reparent(o, g)
        for o in [o for o in g.children if o.name.split('.')[0] in ('bottom', 'wall_l', 'wall_r', 'wall_b', 'wall_f', 'front')]: col(o, g)
        drawers.append(g)

    # flatten: one mesh per material under each root, so the desk draws in a few calls
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    def flatten(root, members, name):
        groups = {}
        inv = root.matrix_world.inverted() if root else Matrix()
        for o in members:
            if o.type not in ('MESH', 'CURVE', 'FONT'): continue
            try: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            except Exception: continue
            if not me.polygons: continue
            me.transform(inv @ o.matrix_world)
            if (inv @ o.matrix_world).determinant() < 0: me.flip_normals()
            m_ = o.active_material
            groups.setdefault(m_.name if m_ else '-', [m_, []])[1].append(me)
        out = []
        for key, (m_, mes) in groups.items():
            bm = bmesh.new()
            for me in mes: bm.from_mesh(me); bpy.data.meshes.remove(me)
            nm = bpy.data.meshes.new(name); bm.to_mesh(nm); bm.free()
            nm.validate(clean_customdata=False)
            nm.materials.clear()
            if m_: nm.materials.append(m_)
            for pl in nm.polygons: pl.material_index = 0
            ob = bpy.data.objects.new(name, nm); bpy.context.collection.objects.link(ob)
            if root: ob.parent = root
            out.append(ob)
        return out
    keep = set(dyn) | set(badges) | set(drawers) | set(cols) | {objs['lampbody'], chair}
    def members(root, stop):
        res = []
        for c in root.children:
            if c in stop: continue
            res.append(c); res += members(c, stop)
        return res
    trash = []
    for r in list(dyn) + badges + [objs['lampbody'], chair]:
        ms = members(r, keep); flatten(r, ms, r.name + '_m'); trash += ms
    for g in drawers:
        ms = members(g, keep); flatten(g, ms, g.name + '_m'); trash += ms
    rest = [o for o in objs if o.parent is None and o not in keep and o.type != 'LIGHT']
    static = tag(empty('static'), kind='static')
    bpy.context.view_layer.update()
    allrest = []
    for o in rest:
        if o is static: continue
        allrest.append(o); allrest += members(o, keep)
    flatten(static, allrest, 'static_m'); trash += allrest
    for o in trash:
        if o.name in objs and o.type != 'LIGHT': objs.remove(o)

    # bake the fixed parts: Cycles light, bounce and procedural texture into images the site shows unlit
    if os.environ.get('BAKE', '1') == '1':
        bake_static(static, objs['lampbody'], [o for o in objs if o.type == 'MESH' and top(o) not in (static, objs['lampbody'])])
    for o in list(objs):
        if o.type == 'LIGHT': objs.remove(o)

    # glTF carries Principled values and image textures, not procedural node trees
    for m_ in bpy.data.materials:
        if not m_.use_nodes: continue
        nt = m_.node_tree; b = nt.nodes.get('Principled BSDF')
        if not b: continue
        for nm_ in ('Base Color', 'Emission Color'):
            sk = b.inputs[nm_]
            if sk.is_linked:
                fn = sk.links[0].from_node
                tex = fn if fn.type == 'TEX_IMAGE' else next((l.from_node for i in (6, 7) if fn.type == 'MIX' for l in fn.inputs[i].links if l.from_node.type == 'TEX_IMAGE'), None)
                nt.links.remove(sk.links[0])
                if tex: nt.links.new(tex.outputs['Color'], sk)
        for nm_ in ('Roughness', 'Metallic', 'Normal', 'Coat Weight', 'Coat Roughness', 'Alpha', 'Specular IOR Level', 'Sheen Weight'):
            sk = b.inputs.get(nm_)
            while sk is not None and sk.is_linked: nt.links.remove(sk.links[0])
    ch = bpy.data.materials.get('chip')
    if ch: bsdf(ch).inputs['Base Color'].default_value = (0.36, 0.26, 0.16, 1); bsdf(ch).inputs['Roughness'].default_value = 0.85

    # the desk sits at the origin
    for o in objs:
        if o.parent is None: o.location -= O
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_extras=True, export_lights=False, export_cameras=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_yup=True, export_image_format='WEBP')
    tris = sum(len(o.data.polygons) for o in objs if o.type == 'MESH')
    print('exported', path, 'objects', len(objs), 'meshes', sum(o.type == 'MESH' for o in objs), 'faces', tris, 'size', os.path.getsize(path))

if EXPORT:
    export_desk(os.path.join(ROOT, 'app', 'public', 'models', 'desk.glb'))
