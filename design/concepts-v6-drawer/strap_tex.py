"""Printed lanyard textures (run with system python, needs Pillow): one tile per badge, text along the strap."""
from PIL import Image, ImageDraw, ImageFont
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
F = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
def srgb(c): return tuple(round(255 * (v ** (1 / 2.2))) for v in c)
STRAPS = [  # strap colour (linear, as in desk.py BADGES), print colour, text
    ((0.80, 0.40, 0.10), (255, 255, 255), 'SCRIPTBOX'),
    ((0.12, 0.22, 0.45), (235, 240, 250), 'IKIOR'),
    ((0.10, 0.10, 0.11), (120, 200, 160), 'LAURASIA & GONDWANA'),
    ((0.10, 0.10, 0.11), (120, 200, 160), 'LAURASIA & GONDWANA'),
]
H = 128
font = ImageFont.truetype(F, 62)
for i, (bg, fg, word) in enumerate(STRAPS):
    tw = font.getbbox(word)[2]
    gap = 90
    im = Image.new('RGB', (tw + gap, H), srgb(bg)); d = ImageDraw.Draw(im)
    d.text((gap // 2, H // 2), word, font=font, fill=fg, anchor='lm')
    im.save(os.path.join(OUT, 'strap_%d.png' % i))
    print('strap', i, im.size)
