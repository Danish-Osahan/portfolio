import numpy as np
from space import *
from PIL import Image
rk = load_premul('../renders/rocket.png').crop((170, 200, 670, 450))
rk = rk.transpose(Image.FLIP_LEFT_RIGHT)
def pm_resize(im, scale):
    arr = np.asarray(im).astype(np.float32)
    arr[..., :3] *= arr[..., 3:4] / 255
    return Image.fromarray(arr.astype(np.uint8), 'RGBA').resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
# desktop hero
bg = starfield(1440, 900, seed=7)
r = load_premul('../renders/space-desktop.png')
bg = atmo_glow(bg, r, radius=46, strength=0.5)
bg = over(bg, r)
bg = over(bg, pm_resize(rk, 0.27), pos=(1190, 104))
bg.convert('RGB').save('../renders/bg-hero-desktop.png')
# mobile hero
bg = starfield(780, 1688, seed=11, neb=[(0.5, 0.5, 0.5, (58, 42, 140), 0.55), (0.1, 0.15, 0.5, (30, 60, 140), 0.35), (0.9, 0.85, 0.45, (110, 50, 140), 0.3)])
m = load_premul('../renders/space-mobile.png')
ms = m.resize((int(780*0.9), int(1688*0.9)), Image.LANCZOS)
bg = atmo_glow(bg*0 if False else bg, ms, pos=(39, 150), radius=40, strength=0.5)
bg = over(bg, ms, pos=(39, 150))
bg = over(bg, pm_resize(rk, 0.26), pos=(36, 1280))
bg.resize((390, 844), Image.LANCZOS).convert('RGB').save('../renders/bg-hero-mobile.png')
