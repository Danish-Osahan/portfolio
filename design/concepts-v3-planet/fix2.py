
import re
p='/workspace/portfolio-src/concepts-v3-planet/'
s=open(p+'planet.py').read()
s=s.replace("cam.location = (0.0, -19.5, 4.0); tgt = Vector((0.0, 0, -0.2))","cam.location = (0.0, -21.5, 4.4); tgt = Vector((0.0, 0, -1.0))")
open(p+'planet.py','w').write(s)
h=open(p+'src/hero-mobile.html').read()
h=re.sub(r'\n<div class="lbl[^\n]*', '', h)
labels = [(62,300,'01 ProfinWealth'),(318,356,'02 Wysely'),(196,318,'03 MedSaver'),(70,560,'04 Snack Jam'),(312,470,'05 Prompt Injection'),(262,566,'06 Threads Clone'),(196,232,'07 YC Directory')]
block=''.join('\n<div class="lbl" style="left:%dpx;top:%dpx">%s</div>' % l for l in labels)
h=h.replace('<div class="brand">POCKET PLANET</div>', block+'\n<div class="brand">POCKET PLANET</div>')
open(p+'src/hero-mobile.html','w').write(h)
d=open(p+'src/open-desktop.html').read().replace('then collect its coin','collect its coin').replace('collect the coin to keep it','collect its coin')
open(p+'src/open-desktop.html','w').write(d)
