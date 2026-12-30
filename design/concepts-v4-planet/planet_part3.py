
# ---------------- placement ----------------
BUILD = dict(profinwealth=profinwealth, wysely=wysely, medsaver=medsaver, snackjam=snackjam,
             promptinjection=promptinjection, threads=threads, ycdir=ycdir)
LM_SCALE = 1.0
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

# ---------------- camera ----------------
bpy.ops.object.camera_add()
cam = bpy.context.object; sc.camera = cam
if VIEW == 'desktop':
    cam.data.lens = 50
    cam.location = (0.0, -30.0, 6.5); tgt = Vector((-3.3, 0, 0.1))
    RX, RY = 1440, 900
elif VIEW == 'mobile':
    cam.data.lens = 40
    cam.location = (0.0, -27.0, 5.5); tgt = Vector((0.0, 0, -0.9))
    RX, RY = 780, 1688
else:
    cam.data.lens = 70
    m = anchors['medsaver']
    bpy.context.view_layer.update()
    c = m.matrix_world.translation
    cam.location = tuple(c + Vector((-2.6, -6.2, 3.4)))
    tgt = c + Vector((0.1, 0, 0.55))
    RX, RY = 1600, 1000
d = tgt - Vector(cam.location)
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
sc.render.filepath = OUT + 'renders/%s-%s.png' % (PAL, VIEW)
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'pocket-planet-%s-%s.blend' % (PAL, VIEW))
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
