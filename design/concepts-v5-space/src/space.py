
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

def starfield(W, H, seed=7, neb=[(0.75, 0.35, 0.55, (58, 42, 140), 0.55), (0.2, 0.8, 0.45, (30, 60, 140), 0.35), (0.55, 0.1, 0.4, (110, 50, 140), 0.28)], stars=1.0, base=((5, 6, 18), (11, 13, 38))):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (y / H) * 0.7 + (x / W) * 0.3
    img = np.zeros((H, W, 3), np.float32)
    for c in range(3):
        img[..., c] = base[0][c] * (1 - t) + base[1][c] * t
    # nebula: layered noise clouds
    def fnoise(scale, s):
        r = np.random.default_rng(s)
        gw, gh = int(W / scale) + 2, int(H / scale) + 2
        g = r.random((gh, gw)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        return np.asarray(im).astype(np.float32) / 255
    n = 0.55 * fnoise(260, seed + 1) + 0.3 * fnoise(110, seed + 2) + 0.15 * fnoise(45, seed + 3)
    n = (n - n.min()) / (n.max() - n.min())
    for (cx, cy, rad, col, strength) in neb:
        d = np.sqrt(((x / W - cx) * (W / H)) ** 2 + (y / H - cy) ** 2) / rad
        fall = np.clip(1 - d, 0, 1) ** 2
        m = fall * np.clip((n - 0.35) / 0.65, 0, 1) ** 1.4 * strength
        for c in range(3):
            img[..., c] += col[c] * m
    # milky band
    band = np.exp(-(((x / W) * 0.6 + (y / H) * 0.8 - 0.95) ** 2) / 0.02)
    img += band[..., None] * np.array([18, 16, 40]) * np.clip(n, 0, 1)[..., None]
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    # stars
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    count = int(W * H / 2600 * stars)
    cols = [(255, 250, 240), (210, 225, 255), (255, 226, 180), (230, 215, 255)]
    for i in range(count):
        sx, sy = rng.uniform(0, W), rng.uniform(0, H)
        b = rng.random() ** 3
        r = 0.5 + b * 1.3
        col = cols[rng.integers(0, 4)]
        a = int(90 + 165 * b)
        dr.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(*col, a))
    glow = layer.filter(ImageFilter.GaussianBlur(2.2))
    out = Image.alpha_composite(out, glow)
    out = Image.alpha_composite(out, layer)
    # a few bright stars with cross spikes
    sp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sp)
    for i in range(int(7 * stars * W / 1440)):
        sx, sy = rng.uniform(0, W), rng.uniform(0, H)
        L = rng.uniform(7, 16)
        ds.line((sx - L, sy, sx + L, sy), fill=(255, 244, 220, 150), width=1)
        ds.line((sx, sy - L, sx, sy + L), fill=(255, 244, 220, 150), width=1)
        ds.ellipse((sx - 1.8, sy - 1.8, sx + 1.8, sy + 1.8), fill=(255, 250, 235, 255))
    sp = Image.alpha_composite(sp.filter(ImageFilter.GaussianBlur(1.2)), sp)
    out = Image.alpha_composite(out, sp)
    # grain
    g = rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)
    arr = np.asarray(out).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + g, 0, 255)
    return Image.fromarray(arr.astype(np.uint8)).convert('RGBA')

def load_premul(path):
    return Image.open(path).convert('RGBA')

def over(bg, fg, pos=(0, 0), scale=None, opacity=1.0):
    """fg is a Blender transparent render (premultiplied alpha)."""
    if scale is not None:
        fg = fg.resize((int(fg.width * scale), int(fg.height * scale)), Image.LANCZOS)
    a = np.asarray(fg).astype(np.float32)
    canvas = np.asarray(bg).astype(np.float32).copy()
    x0, y0 = int(pos[0]), int(pos[1])
    h, w = a.shape[:2]
    # clip
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    ww = min(w - sx0, canvas.shape[1] - dx0); hh = min(h - sy0, canvas.shape[0] - dy0)
    if ww <= 0 or hh <= 0: return bg
    src = a[sy0:sy0 + hh, sx0:sx0 + ww]
    dst = canvas[dy0:dy0 + hh, dx0:dx0 + ww]
    al = src[..., 3:4] / 255 * opacity
    dst[..., :3] = src[..., :3] * opacity + dst[..., :3] * (1 - al)
    dst[..., 3] = 255
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert('RGBA')

def atmo_glow(bg, render, pos=(0, 0), scale=None, color=(90, 140, 255), radius=40, strength=0.55, color2=(150, 110, 255)):
    fg = render if scale is None else render.resize((int(render.width * scale), int(render.height * scale)), Image.LANCZOS)
    alpha = fg.split()[3]
    big = alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(radius))
    small = alpha.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(radius / 3))
    W, H = bg.size
    for mask, col, st in ((big, color2, strength * 0.6), (small, color, strength)):
        lay = Image.new('RGBA', fg.size, (*col, 0))
        m = np.asarray(mask).astype(np.float32) / 255
        src_a = np.asarray(alpha).astype(np.float32) / 255
        m = np.clip(m - src_a * 0.85, 0, 1) * st
        lay.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
        full = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        full.paste(lay, (int(pos[0]), int(pos[1])))
        # additive
        b = np.asarray(bg).astype(np.float32); f = np.asarray(full).astype(np.float32)
        b[..., :3] = np.clip(b[..., :3] + f[..., :3] * f[..., 3:4] / 255, 0, 255)
        bg = Image.fromarray(b.astype(np.uint8)).convert('RGBA')
    return bg
