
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
    for sx in (-0.2, 0.2):
        cyl('signpost', 0.02, 0.22, (sx, -0.1, 1.2), M('metal'), verts=10, parent=e)
    box('roofsign', (0.66, 0.1, 0.66), (0, -0.1, 1.58), sign_bg, 0.03, e)
    box('roofsign_edge', (0.7, 0.06, 0.7), (0, -0.07, 1.58), teal, 0.02, e)
    box('cross_v', (0.15, 0.04, 0.48), (0, -0.165, 1.58), cross_g, 0.01, e)
    box('cross_h', (0.48, 0.04, 0.15), (0, -0.165, 1.58), cross_g, 0.01, e)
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
    box('chart', (0.78, 0.06, 0.5), (0, 0.05, 2.5), M('signbg2', '#FBF6EC' if not NIGHT else '#1F2A3A', 0.4, emit=0.8 if NIGHT else 0.0), 0.02, e)
    box('chart_edge', (0.82, 0.04, 0.54), (0, 0.07, 2.5), teal, 0.015, e)
    for i, h in enumerate((0.1, 0.17, 0.25, 0.34)):
        box('bar', (0.1, 0.03, h), (-0.27 + i * 0.16, 0.005, 2.28 + h / 2), gold if i == 3 else terra, 0.008, e)
    # arrow line rising
    box('arrow', (0.62, 0.02, 0.025), (0.0, -0.005, 2.56), teal, 0.004, e, rot=(0, math.radians(-24), 0))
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
