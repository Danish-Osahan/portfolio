
import re
p='/workspace/portfolio-src/concepts-v3-planet/'
s=open(p+'planet.py').read()
s=s.replace("cam.location = (0.0, -19.5, 4.0); tgt = Vector((0.0, 0, -1.2))","cam.location = (0.0, -19.5, 4.0); tgt = Vector((0.0, 0, -0.2))")
open(p+'planet.py','w').write(s)
h=open(p+'src/hero-mobile.html').read()
def shift(m):
    return m.group(1)+str(int(m.group(2))+62)+m.group(3)
h=re.sub(r'(<div class="lbl" style="left:\d+px;top:)(\d+)(px">\d\d )', shift, h)
open(p+'src/hero-mobile.html','w').write(h)
d=open(p+'src/open-desktop.html').read().replace(".open{display:inline-flex;",".open{display:inline-flex;white-space:nowrap;")
open(p+'src/open-desktop.html','w').write(d)
