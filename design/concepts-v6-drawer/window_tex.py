"""Night city seen through the window (system python3 + Pillow): blue-hour sky, tower blocks with lit windows, out-of-focus street lights."""
from PIL import Image, ImageDraw, ImageFilter
import os, random
import numpy as np

random.seed(7)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
W, H = 1024, 1280
im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
for y in range(H):  # sky: deep blue above, a sodium glow where the city meets it
    t = y / H
    top, mid, low = (8, 12, 28), (22, 30, 58), (92, 58, 52)
    c = [int(top[i] + (mid[i] - top[i]) * min(1, t / 0.55)) for i in range(3)] if t < 0.55 else [int(mid[i] + (low[i] - mid[i]) * (t - 0.55) / 0.45) for i in range(3)]
    d.line([(0, y), (W, y)], fill=tuple(c))

def towers(n, ymin, ymax, shade, lit, win):
    for _ in range(n):
        w = random.randint(70, 190); x = random.randint(-40, W); top = random.randint(ymin, ymax)
        d.rectangle([x, top, x + w, H], fill=shade)
        for wy in range(top + 14, H, win[1]):
            for wx in range(x + 8, x + w - 8, win[0]):
                if random.random() < lit:
                    col = random.choice([(255, 196, 120), (255, 214, 160), (210, 230, 255), (255, 180, 90)])
                    d.rectangle([wx, wy, wx + win[0] // 2, wy + win[1] // 2], fill=col)
towers(14, 380, 700, (14, 17, 30), 0.18, (16, 22))   # far blocks
im = im.filter(ImageFilter.GaussianBlur(2.2)); d = ImageDraw.Draw(im)
towers(9, 560, 900, (9, 10, 18), 0.26, (22, 30))     # near blocks
im = im.filter(ImageFilter.GaussianBlur(1.4))

# bokeh: street lights and cars far below, far out of focus
bok = Image.new('RGB', (W, H)); bd = ImageDraw.Draw(bok)
for _ in range(70):
    r = random.randint(14, 46); x = random.randint(0, W); y = random.randint(int(H * 0.62), H + 20)
    col = random.choice([(255, 170, 80), (255, 120, 60), (255, 220, 170), (120, 170, 255), (255, 90, 70)])
    k = random.uniform(0.25, 0.7)
    bd.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(c * k) for c in col))
bok = bok.filter(ImageFilter.GaussianBlur(3))
im = Image.fromarray(np.clip(np.asarray(im, dtype='int16') + np.asarray(bok, dtype='int16'), 0, 255).astype('uint8'))  # lights add, they don't cover
im.save(os.path.join(OUT, 'window_city.png'))
print('window', im.size)
