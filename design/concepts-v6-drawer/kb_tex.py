"""Laptop keyboard (system python3 + Pillow): a real layout as JSON for desk.py, and the keycap texture it projects onto the keys."""
from PIL import Image, ImageDraw, ImageFont
import os, json

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
X0, X1, Y0, Y1 = -0.135, 0.135, -0.0175, 0.0875  # the key well, laptop-local metres
U = 0.268 / 14.5                                   # key pitch
GAP = 0.0024
TW = 2048; TH = round(TW * (Y1 - Y0) / (X1 - X0))

F = ['esc'] + ['F%d' % i for i in range(1, 13)] + ['']
rows = [
    (0.55, [(k, 14.5 / 14) for k in F]),
    (1, [(k, 1) for k in '`1234567890-='] + [('delete', 1.5)]),
    (1, [('tab', 1.5)] + [(k, 1) for k in 'QWERTYUIOP[]\\']),
    (1, [('caps lock', 1.75)] + [(k, 1) for k in "ASDFGHJKL;'"] + [('return', 1.75)]),
    (1, [('shift', 2.25)] + [(k, 1) for k in 'ZXCVBNM,./'] + [('shift', 2.25)]),
    (1, [('fn', 1), ('control', 1), ('option', 1), ('command', 1.25), ('', 5), ('command', 1.25), ('option', 1), ('◀', 1), ('▲▼', 1), ('▶', 1)]),
]

keys, y = [], Y1
for h, row in rows:
    x = X0 + (X1 - X0 - 14.5 * U) / 2
    for label, w in row:
        cx, cy, kw, kh = x + w * U / 2, y - h * U / 2, w * U - GAP, h * U - GAP
        if label == '▲▼':  # half-height arrows stacked
            keys += [{'x': cx, 'y': cy + kh / 4 + GAP / 4, 'w': kw, 'h': kh / 2 - GAP / 2, 'l': '▲'},
                     {'x': cx, 'y': cy - kh / 4 - GAP / 4, 'w': kw, 'h': kh / 2 - GAP / 2, 'l': '▼'}]
        elif label in ('◀', '▶'):
            keys.append({'x': cx, 'y': cy - kh / 4 - GAP / 4, 'w': kw, 'h': kh / 2 - GAP / 2, 'l': label})
        else:
            keys.append({'x': cx, 'y': cy, 'w': kw, 'h': kh, 'l': label})
        x += w * U
    y -= h * U

def px(x, y): return ((x - X0) / (X1 - X0) * TW, (Y1 - y) / (Y1 - Y0) * TH)
im = Image.new('RGB', (TW, TH), (14, 14, 16)); d = ImageDraw.Draw(im)
SUP = '/System/Library/Fonts/Supplemental/'
big, small = ImageFont.truetype(SUP + 'Arial.ttf', 46), ImageFont.truetype(SUP + 'Arial.ttf', 26)
sym = ImageFont.truetype('/System/Library/Fonts/Apple Symbols.ttf', 34)
for k in keys:
    (a, b), (c, e) = px(k['x'] - k['w'] / 2, k['y'] + k['h'] / 2), px(k['x'] + k['w'] / 2, k['y'] - k['h'] / 2)
    d.rounded_rectangle([a, b, c, e], 10, fill=(22, 22, 25))
    d.rounded_rectangle([a + 4, b + 3, c - 4, e - 6], 9, fill=(27, 27, 30))  # the dished top catches a little more light
    l = k['l']
    if not l: continue
    col = (205, 205, 208)
    if len(l) == 1 and l not in '◀▶▲▼':
        d.text(((a + c) / 2, (b + e) / 2), l, font=big, fill=col, anchor='mm')
    elif l in '◀▶▲▼':
        d.text(((a + c) / 2, (b + e) / 2), l, font=sym, fill=col, anchor='mm')
    elif l.startswith('F') or l == 'esc':
        d.text(((a + c) / 2, (b + e) / 2), l, font=small, fill=col, anchor='mm')
    else:  # modifiers sit in a corner, like the real thing
        left = l in ('tab', 'caps lock', 'fn', 'control') or (l == 'shift' and k['x'] < 0) or (l in ('option', 'command') and k['x'] < 0)
        d.text((a + 16, e - 14) if left else (c - 16, e - 14), l, font=small, fill=col, anchor='ls' if left else 'rs')
im.save(os.path.join(OUT, 'kb_keys.png'))
json.dump({'box': [X0, X1, Y0, Y1], 'keys': keys}, open(os.path.join(OUT, 'kb_layout.json'), 'w'))
print('keys', len(keys), im.size)
