
from PIL import Image, ImageDraw, ImageFont
import glob
D='/workspace/portfolio-src/concepts-v5-space/'
fonts = glob.glob('/workspace/**/Fraunces*.ttf', recursive=True) + glob.glob('/workspace/**/Geist*.ttf', recursive=True)
print(fonts[:6])
def font(size, italic=False):
    cands = [f for f in fonts if ('Italic' in f) == italic and 'Fraunces' in f]
    if not cands: cands = fonts
    try: return ImageFont.truetype(cands[0], size)
    except Exception: return ImageFont.load_default()
W, H = 2400, 1560
sheet = Image.new('RGB', (W, H), (6, 7, 19))
d = ImageDraw.Draw(sheet)
d.text((70, 48), 'Pocket Planet  ·  Deep Space', font=font(54), fill=(247, 243, 234))
d.text((70, 122), 'Mockups v5   ·   Fraunces + Geist   ·   warm sun, cool rim, lit windows, starfield', font=font(26), fill=(180, 176, 210))
items = [
 ('hero-desktop-1440x900.png', 'Hero · desktop 1440×900', 720),
 ('medsaver-desktop-1440x900.png', 'MedSaver · desktop 1440×900', 720),
 ('experience-desktop-1440x900.png', 'Experience · desktop 1440×900', 720),
]
x = 70
y = 200
for f, label, w in items:
    im = Image.open(D+f).convert('RGB')
    h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    sheet.paste(im, (x, y))
    d.rectangle((x-1, y-1, x+w, y+h), outline=(60, 58, 100))
    d.text((x, y+h+14), label, font=font(24), fill=(242, 200, 121))
    x += w + 50
y2 = y + 450 + 70
mh = 620
x = 70
for f, label in [('hero-mobile-390x844.png', 'Hero · mobile 390×844'), ('medsaver-mobile-390x844.png', 'MedSaver · mobile 390×844')]:
    im = Image.open(D+f).convert('RGB')
    w = int(im.width * mh / im.height)
    im = im.resize((w, mh), Image.LANCZOS)
    sheet.paste(im, (x, y2))
    d.rectangle((x-1, y2-1, x+w, y2+mh), outline=(60, 58, 100))
    d.text((x, y2+mh+14), label, font=font(24), fill=(242, 200, 121))
    x += w + 60
# notes
nx = x + 40
notes = [
 ('Palette', 'Deep navy #060713, indigo and violet nebula, warm gold #F2C06A accents.'),
 ('Light', 'Warm key sun, cool blue rim, soft atmosphere glow, emissive windows and signs.'),
 ('Type', 'Fraunces for display, Geist for body, Geist Mono for labels.'),
 ('Scroll story', 'One 3D canvas: planet, then a dive to each landmark, rocket past the moons, beacon at contact.'),
]
yy = y2 + 20
for t, b in notes:
    d.text((nx, yy), t.upper(), font=font(22), fill=(242, 200, 121))
    # wrap
    words = b.split(); line = ''
    yy += 36
    for wd in words:
        if d.textlength(line + ' ' + wd, font=font(26)) > W - nx - 70:
            d.text((nx, yy), line, font=font(26), fill=(200, 196, 224)); yy += 36; line = wd
        else:
            line = (line + ' ' + wd).strip()
    d.text((nx, yy), line, font=font(26), fill=(200, 196, 224))
    yy += 70
sheet.save(D+'contact-sheet.png')
print(sheet.size)
