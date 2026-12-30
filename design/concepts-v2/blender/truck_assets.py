
import sys, math
sys.path.append('/workspace/portfolio-src/concepts-v2/blender')
from bl import *
M = '/workspace/portfolio-src/concepts-v2/models/'
A = '/workspace/portfolio-src/concepts/assets/'

# ---------- truck ----------
reset()
red = mat('body_red', (0.80, 0.10, 0.12), 0.35)
cream = mat('cream', (0.93, 0.88, 0.76), 0.5)
dark = mat('dark', (0.05, 0.05, 0.06), 0.4)
glass = mat('glass', (0.25, 0.40, 0.55), 0.1, 0.2)
chrome = mat('chrome', (0.7, 0.72, 0.75), 0.25, 0.9)
yellow = mat('yellow', (0.95, 0.75, 0.15), 0.4)
white = mat('white', (0.95, 0.95, 0.93), 0.5)
root = empty('truck')
# Blender: +Y forward. glTF export yup: blender (x,y,z) -> (x, z, -y)
box('chassis', (1.5, 3.4, 0.25), (0, 0, 0.55), dark, 0.05, parent=root)
box('cargo', (1.6, 2.2, 1.45), (0, -0.55, 1.4), red, 0.12, 4, parent=root)
box('cab', (1.5, 1.05, 1.05), (0, 1.1, 1.2), red, 0.12, 4, parent=root)
box('hood', (1.45, 0.45, 0.5), (0, 1.75, 0.95), red, 0.1, 3, parent=root)
box('windshield', (1.25, 0.06, 0.62), (0, 1.62, 1.38), glass, 0.02, parent=root)
for sx in (-1, 1):
    box('sidewin', (0.05, 0.7, 0.5), (sx*0.755, 1.1, 1.38), glass, 0.01, parent=root)
    box('mirror', (0.18, 0.06, 0.12), (sx*0.86, 1.55, 1.35), dark, 0.02, parent=root)
# serving window on the left side (-X) with awning
box('serve_frame', (0.06, 1.5, 0.8), (-0.81, -0.5, 1.55), cream, 0.02, parent=root)
box('serve_dark', (0.03, 1.36, 0.66), (-0.84, -0.5, 1.55), dark, 0.01, parent=root)
box('counter', (0.3, 1.5, 0.06), (-0.95, -0.5, 1.2), cream, 0.02, parent=root)
# striped awning
for i in range(6):
    c = red if i % 2 == 0 else cream
    box('awn%d' % i, (0.55, 0.27, 0.05), (-1.05, -1.2 + i*0.28, 2.02), c, 0.01, rot=(0, math.radians(-18), 0), parent=root)
box('bumper_f', (1.6, 0.18, 0.22), (0, 2.02, 0.62), chrome, 0.05, parent=root)
box('bumper_b', (1.6, 0.16, 0.22), (0, -1.76, 0.62), chrome, 0.05, parent=root)
for sx in (-0.52, 0.52):
    cyl('headlight', 0.13, 0.06, (sx, 1.98, 1.0), mat('hl', (1, 0.95, 0.7), 0.2, emit=1.5), rot=(math.radians(90), 0, 0), parent=root)
# roof sign board
box('roofsign', (1.2, 0.9, 0.12), (0, -0.5, 2.2), cream, 0.04, parent=root)
for i, c in enumerate([ (0.85,0.25,0.3), (0.3,0.62,0.4), (0.95,0.78,0.25) ]):
    cyl('snack', 0.16, 0.14, (-0.35 + i*0.35, -0.5, 2.33), mat('sn%d' % i, c, 0.4), parent=root)
# wheels: separate named nodes, origin at wheel centre
wheel_m = mat('tyre', (0.04, 0.04, 0.045), 0.8)
hub_m = cream
for nm, (x, y) in {'wheel_fl': (-0.82, 1.15), 'wheel_fr': (0.82, 1.15), 'wheel_bl': (-0.82, -1.05), 'wheel_br': (0.82, -1.05)}.items():
    w = empty(nm, (x, y, 0.42), root)
    cyl(nm + '_tyre', 0.42, 0.3, (0, 0, 0), wheel_m, rot=(0, math.radians(90), 0), verts=28, parent=w)
    cyl(nm + '_hub', 0.2, 0.32, (0, 0, 0), hub_m, rot=(0, math.radians(90), 0), verts=20, parent=w)
export(M + 'truck_raw.glb')

# ---------- skewer stall ----------
reset()
wood = mat('wood', (0.62, 0.42, 0.24), 0.7)
wood2 = mat('wood2', (0.45, 0.29, 0.16), 0.7)
red = mat('red', (0.80, 0.10, 0.12), 0.35)
cream = mat('cream', (0.93, 0.88, 0.76), 0.5)
root = empty('stall')
box('counter', (3.2, 1.3, 1.0), (0, 0, 0.5), wood, 0.05, parent=root)
box('counter_top', (3.4, 1.45, 0.1), (0, 0, 1.03), wood2, 0.03, parent=root)
for sx in (-1.45, 1.45):
    box('post', (0.12, 0.12, 2.2), (sx, -0.5, 2.1), wood2, 0.02, parent=root)
# canopy: sloped striped
for i in range(10):
    c = red if i % 2 == 0 else cream
    box('can%d' % i, (0.36, 1.9, 0.06), (-1.62 + i*0.36, 0.0, 3.15), c, 0.01, rot=(math.radians(14), 0, 0), parent=root)
box('sign', (2.2, 0.08, 0.5), (0, 0.85, 2.75), cream, 0.03, parent=root)
# sign board faces +Y (front toward road depends placement); we'll rotate in three
export(M + 'stall_raw.glb')

# ---------- skewer with snack discs (prop) ----------
reset()
root = empty('skewerprop')
cyl('stick', 0.035, 1.6, (0, 0, 0.8), mat('stick', (0.82, 0.68, 0.46), 0.6), verts=10, parent=root)
cols = [(0.85,0.25,0.3),(0.3,0.62,0.4),(0.95,0.78,0.25),(0.25,0.45,0.8),(0.55,0.35,0.7)]
for k in range(5):
    cyl('disc%d' % k, 0.24, 0.16, (0, 0, 0.2 + k*0.2), mat('d%d' % k, cols[k], 0.35), verts=24, bevel=0.03, parent=root)
export(M + 'skewer_raw.glb')

# ---------- tree ----------
reset()
root = empty('tree')
cyl('trunk', 0.16, 1.6, (0, 0, 0.8), mat('bark', (0.38, 0.25, 0.15), 0.9), verts=10, r2=0.11, parent=root)
g1 = mat('leaf', (0.22, 0.48, 0.24), 0.8)
g2 = mat('leaf2', (0.32, 0.58, 0.28), 0.8)
sphere('c1', 0.95, (0, 0, 2.2), g1, root, seg=14)
sphere('c2', 0.7, (0.55, 0.2, 2.6), g2, root, seg=12)
sphere('c3', 0.65, (-0.5, -0.25, 2.5), g2, root, seg=12)
export(M + 'tree_raw.glb')

# ---------- street lamp ----------
reset()
root = empty('lamp')
iron = mat('iron', (0.12, 0.14, 0.13), 0.5, 0.6)
cyl('pole', 0.06, 4.2, (0, 0, 2.1), iron, verts=10, parent=root)
cyl('base', 0.16, 0.3, (0, 0, 0.15), iron, verts=12, parent=root)
sphere('bulb', 0.22, (0, 0, 4.25), mat('lampglow', (1.0, 0.85, 0.55), 0.3, emit=3.0), root, seg=14)
export(M + 'lamp_raw.glb')
