from space import *
from PIL import Image, ImageFilter
import numpy as np
ph = load_premul('../renders/phones-desktop.png')
a = np.asarray(ph)[..., 3]
ys, xs = np.where(a > 8)
ph = ph.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
print('phones crop', ph.size)
ph.save('../renders/phones-crop.png')
d = load_premul('../renders/space-detail.png')

def fade_edges(img, left=0, right=0, top=0, bottom=0):
    arr = np.asarray(img).astype(np.float32).copy()
    h, w = arr.shape[:2]
    m = np.ones((h, w), np.float32)
    if left: m *= np.clip(np.arange(w) / left, 0, 1)[None, :]
    if right: m *= np.clip((w - 1 - np.arange(w)) / right, 0, 1)[None, :]
    if top: m *= np.clip(np.arange(h) / top, 0, 1)[:, None]
    if bottom: m *= np.clip((h - 1 - np.arange(h)) / bottom, 0, 1)[:, None]
    arr[..., 3] *= m
    arr[..., :3] *= m[..., None]
    return Image.fromarray(arr.astype(np.uint8))

# desktop medsaver
bg = starfield(1440, 900, seed=21, neb=[(0.25, 0.55, 0.5, (58, 42, 140), 0.5), (0.85, 0.2, 0.45, (30, 60, 140), 0.35), (0.7, 0.9, 0.4, (110, 50, 140), 0.3)])
ds = 0.62
dd = fade_edges(d, right=260, top=120, bottom=160)
bg = over(bg, dd, pos=(-330, 170), scale=0.66)
bg = over(bg, ph, pos=(905, 455), scale=0.50)
bg.convert('RGB').save('../renders/bg-medsaver-desktop.png')

# mobile medsaver (render at 2x: 780x1688)
bg = starfield(780, 1688, seed=31, neb=[(0.5, 0.3, 0.55, (58, 42, 140), 0.5), (0.2, 0.85, 0.45, (30, 60, 140), 0.35), (0.9, 0.6, 0.4, (110, 50, 140), 0.3)])
dm = fade_edges(d, top=80, bottom=200)
bg = over(bg, dm, pos=(-250, 120), scale=0.46)
bg = over(bg, ph, pos=(400, 1236), scale=0.50)
bg.resize((390, 844), Image.LANCZOS).convert('RGB').save('../renders/bg-medsaver-mobile.png')

# experience desktop
o = load_premul('../renders/orbit.png')
bg = starfield(1440, 900, seed=41, neb=[(0.3, 0.7, 0.5, (58, 42, 140), 0.5), (0.8, 0.25, 0.5, (30, 60, 140), 0.35), (0.6, 0.55, 0.4, (110, 50, 140), 0.25)])
bg = over(bg, o, pos=(-30, 150), scale=0.625)
bg.convert('RGB').save('../renders/bg-experience-desktop.png')
