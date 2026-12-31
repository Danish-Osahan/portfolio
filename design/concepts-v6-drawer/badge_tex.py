"""Printed ID cards for the badge drawer (run with system python3, needs Pillow). Front and back per badge, CR80 portrait."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, random, math

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
SUP = '/System/Library/Fonts/Supplemental/'
B, R = SUP + 'Arial Bold.ttf', SUP + 'Arial.ttf'
W, H = 700, 1100  # 56 × 88 mm at 12.5 px/mm
F = lambda p, s: ImageFont.truetype(p, s)

CARDS = [  # key, company lines, short code, kind, role, dates, header colour (sRGB), id
    ('scriptbox', ['SCRIPTBOX'], 'SBX', 'INTERN', 'Web Developer Intern', 'JUL – NOV 2023', (214, 120, 44), 'SBX-2307-114'),
    ('ikior', ['IKIOR'], 'IKR', 'INTERN', 'React Native Developer Intern', 'DEC 2023 – JAN 2024', (48, 92, 152), 'IKR-2312-031'),
    ('trainee', ['LAURASIA &', 'GONDWANA'], 'LGC', 'TRAINEE', 'Software Trainee', 'JAN – JUL 2024', (52, 112, 92), 'LGC-2401-207'),
    ('engineer', ['LAURASIA &', 'GONDWANA'], 'LGC', 'STAFF', 'Software Engineer', 'AUG 2024 – PRESENT', (52, 112, 92), 'LGC-2408-207'),
]

def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)

def guilloche(d, col, y0, y1, seed):
    """Fine security waves across the card, the kind every ID printer adds."""
    rnd = random.Random(seed)
    for k in range(26):
        a, f, ph = rnd.uniform(6, 18), rnd.uniform(0.008, 0.02), rnd.uniform(0, 6)
        y = y0 + (y1 - y0) * k / 26
        pts = [(x, y + a * math.sin(x * f + ph)) for x in range(0, W + 10, 10)]
        d.line(pts, fill=col, width=1)

def silhouette(im, box, tint):
    x0, y0, x1, y1 = box
    ph = Image.new('RGB', (x1 - x0, y1 - y0), (226, 229, 232)); d = ImageDraw.Draw(ph)
    for y in range(ph.height):  # studio backdrop gradient
        c = int(236 - 26 * y / ph.height); d.line([(0, y), (ph.width, y)], fill=(c, c + 2, c + 5))
    cx, w = ph.width // 2, ph.width
    d.ellipse([cx - w * 0.2, ph.height * 0.18, cx + w * 0.2, ph.height * 0.6], fill=(150, 156, 164))
    d.ellipse([cx - w * 0.44, ph.height * 0.66, cx + w * 0.44, ph.height * 1.35], fill=(118, 124, 134))
    d.rectangle([0, ph.height - 8, ph.width, ph.height], fill=tint)
    im.paste(ph.filter(ImageFilter.GaussianBlur(0.6)), (x0, y0))

def barcode(d, x, y, w, h, seed):
    rnd = random.Random(seed); cx = x
    while cx < x + w:
        bw = rnd.choice((2, 2, 3, 4, 6))
        if rnd.random() > 0.45: d.rectangle([cx, y, cx + bw - 1, y + h], fill=(22, 22, 24))
        cx += bw

def hologram(im, cx, cy, r):
    h = Image.new('RGB', (2 * r, 2 * r)); px = h.load()
    for yy in range(2 * r):
        for xx in range(2 * r):
            t = (xx + yy) / (4 * r)
            px[xx, yy] = tuple(int(170 + 70 * math.sin(6.28 * (t * 2.2 + o))) for o in (0, 0.33, 0.66))
    m = Image.new('L', (2 * r, 2 * r), 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=210)
    im.paste(h, (cx - r, cy - r), m)

def front(key, lines, code, kind, role, dates, col, sid):
    im = Image.new('RGB', (W, H), (247, 246, 242)); d = ImageDraw.Draw(im)
    guilloche(d, tuple(int(c * 0.25 + 247 * 0.75) for c in col), 300, H - 120, key)
    d.rectangle([0, 0, W, 250], fill=col)
    guilloche(d, tuple(min(255, int(c * 1.12)) for c in col), 0, 250, key + 'h')
    d.rounded_rectangle([W // 2 - 60, 26, W // 2 + 60, 50], 12, fill=(255, 255, 255))  # the punched slot sits here
    d.rounded_rectangle([W // 2 - 50, 31, W // 2 + 50, 45], 7, fill=tuple(int(c * 0.55) for c in col))
    y = 92 if len(lines) == 1 else 76
    for ln in lines:
        f = F(B, 74 if len(lines) == 1 else 58)
        d.text((W // 2, y), ln, font=f, fill=(255, 255, 255), anchor='mt'); y += 66
    rr(d, [W - 190, 196, W - 36, 236], 8, fill=(255, 255, 255))
    d.text((W - 113, 216), kind, font=F(B, 26), fill=col, anchor='mm')
    silhouette(im, (70, 290, 330, 620), col)
    rr(d, [70, 290, 330, 620], 10, outline=(200, 202, 206), width=3)
    d.text((370, 300), 'NAME', font=F(B, 22), fill=(130, 132, 136))
    d.text((370, 330), 'DANISHPREET', font=F(B, 40), fill=(24, 24, 28))
    d.text((370, 376), 'SINGH', font=F(B, 40), fill=(24, 24, 28))
    d.text((370, 450), 'ID NO.', font=F(B, 22), fill=(130, 132, 136))
    d.text((370, 478), sid, font=F(R, 30), fill=(24, 24, 28))
    d.text((370, 540), 'ISSUED', font=F(B, 22), fill=(130, 132, 136))
    d.text((370, 568), (lambda a: a if a[-1].isdigit() else a + ' ' + dates.split()[-1])(dates.split('–')[0].strip()), font=F(R, 30), fill=(24, 24, 28))
    d.line([(70, 660), (W - 70, 660)], fill=(215, 215, 212), width=2)
    d.text((70, 690), 'DESIGNATION', font=F(B, 22), fill=(130, 132, 136))
    f = F(B, 40 if len(role) < 22 else 33)
    d.text((70, 720), role, font=f, fill=col)
    d.text((70, 800), 'VALID', font=F(B, 22), fill=(130, 132, 136))
    d.text((70, 828), dates, font=F(R, 30), fill=(24, 24, 28))
    barcode(d, 70, 900, 400, 80, sid)
    d.text((70, 990), sid.replace('-', ' '), font=F(R, 22), fill=(80, 80, 84))
    hologram(im, W - 120, 940, 56)
    d.rectangle([0, H - 40, W, H], fill=col)
    return im.filter(ImageFilter.UnsharpMask(1.2, 60))

def back(key, lines, col, sid):
    im = Image.new('RGB', (W, H), (247, 246, 242)); d = ImageDraw.Draw(im)
    d.rectangle([0, 120, W, 210], fill=(28, 28, 30))  # access-control stripe
    name = ' '.join(lines).replace('& ', '& ').title().replace('&', '&')
    body = ['This card remains the property of', name + '.', '', 'It must be carried at all times', 'on the premises and returned', 'when you leave.', '', 'If found, please return to', 'the reception desk.']
    y = 290
    for ln in body:
        d.text((W // 2, y), ln, font=F(R, 30), fill=(60, 60, 64), anchor='mt'); y += 44
    d.line([(150, 860), (W - 150, 860)], fill=(120, 120, 124), width=2)
    sig = [(170 + i * 6, 830 - 22 * math.sin(i * 0.35) * math.exp(-i / 60)) for i in range(60)]
    d.line(sig, fill=(30, 50, 120), width=4)
    d.text((W // 2, 880), 'AUTHORISED SIGNATORY', font=F(B, 22), fill=(130, 132, 136), anchor='mt')
    d.text((W // 2, H - 90), sid, font=F(R, 24), fill=(130, 132, 136), anchor='mt')
    d.rectangle([0, H - 40, W, H], fill=col)
    return im

for key, lines, code, kind, role, dates, col, sid in CARDS:
    front(key, lines, code, kind, role, dates, col, sid).save(os.path.join(OUT, 'card_%s.png' % key))
    back(key, lines, col, sid).save(os.path.join(OUT, 'cardb_%s.png' % key))
    print('card', key)
