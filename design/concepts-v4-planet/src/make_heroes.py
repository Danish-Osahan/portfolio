
import os
os.makedirs('/workspace/portfolio-src/concepts-v4-planet/src', exist_ok=True)
css = open('/workspace/portfolio-src/concepts-v4-planet/src/hero.css').read()
arrow = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M4 12L12 4M6 4h6v6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
play = '<svg width="13" height="15" viewBox="0 0 13 15"><path d="M1.5 1.6c0-.8.9-1.3 1.6-.9l8.6 5.4c.7.4.7 1.4 0 1.8L3.1 13.3c-.7.4-1.6-.1-1.6-.9V1.6z" fill="currentColor"/></svg>'
def labels(lst):
    return '\n'.join('<div class="lbl" style="left:%spx;top:%spx"><b>%s</b>%s</div>' % (x, y, n, name) for x, y, n, name in lst)
desk = [(690,222,'01','ProfinWealth'),(1240,262,'02','Wysely'),(946,318,'03','MedSaver'),(712,486,'04','Snack Jam'),(1212,452,'05','Prompt Injection'),(956,612,'06','Threads Clone'),(934,138,'07','YC Directory')]
mob = [(66,306,'01','ProfinWealth'),(330,326,'02','Wysely'),(195,352,'03','MedSaver'),(76,446,'04','Snack Jam'),(318,424,'05','Prompt Injection'),(201,520,'06','Threads Clone'),(188,256,'07','YC Directory')]
def desktop(p):
    return '''<!doctype html><html><head><meta charset="utf-8"><style>''' + css + '''
html,body{width:1440px;height:900px}
.halo{left:946px;top:440px;width:860px;height:860px}
.brand{left:84px;top:52px;font-size:12.5px;letter-spacing:.22em}
.brand s{width:34px}
.coins{right:56px;top:42px;font-size:15px;padding:8px 16px 8px 10px}
.coins i{width:20px;height:20px}
.left{position:absolute;left:84px;top:262px;width:520px;z-index:4}
h1{font-size:118px}
.role{font-size:24px;margin-top:22px}
.sub{font-size:17px;margin-top:12px;max-width:400px;line-height:1.5}
.cta{display:flex;gap:12px;margin-top:38px}
.btn{font-size:17px;padding:16px 28px;min-width:150px}
.hint{position:absolute;left:84px;bottom:50px;font-size:13.5px;z-index:4}
.lbl{font-size:13px;padding:6px 12px 6px 10px}
</style></head><body class="''' + p + '''">
<div class="sky"></div><div class="halo"></div><img class="render" src="../renders/''' + p + '''-desktop.png">
''' + labels(desk) + '''
<div class="brand"><s></s>Pocket Planet · Portfolio</div>
<div class="coins"><i></i>0 / 7 coins</div>
<div class="left">
  <h1>Danishpreet<br><em>Singh</em></h1>
  <div class="role">React Native &amp; React developer</div>
  <p class="sub">Seven projects on one small planet. Spin it, visit each landmark and collect its coin.</p>
  <div class="cta"><a class="btn play">''' + play + ''' Play</a><a class="btn skip">Skip to the portfolio ''' + arrow + '''</a></div>
</div>
<div class="hint">Drag to spin · tap a landmark to open it</div>
</body></html>'''
def mobile(p):
    return '''<!doctype html><html><head><meta charset="utf-8"><style>''' + css + '''
html,body{width:390px;height:844px}
.halo{left:195px;top:425px;width:470px;height:470px}
.brand{left:22px;top:24px;font-size:10.5px;letter-spacing:.2em}
.brand s{width:22px}
.coins{right:18px;top:16px;font-size:12.5px;padding:6px 12px 6px 8px}
.coins i{width:16px;height:16px}
.top{position:absolute;left:22px;right:22px;top:62px;z-index:4}
h1{font-size:64px}
.role{font-size:16.5px;margin-top:12px}
.bottom{position:absolute;left:22px;right:22px;bottom:26px;z-index:4;display:flex;flex-direction:column;gap:10px}
.btn{font-size:16.5px;padding:16px 20px;width:100%}
.hint{font-size:12px;text-align:center;margin-bottom:4px}
.lbl{font-size:10.5px;padding:4px 9px 4px 7px;gap:5px}
</style></head><body class="''' + p + '''">
<div class="sky"></div><div class="halo"></div><img class="render" src="../renders/''' + p + '''-mobile.png">
''' + labels(mob) + '''
<div class="brand"><s></s>Pocket Planet</div>
<div class="coins"><i></i>0 / 7</div>
<div class="top"><h1>Danishpreet<br><em>Singh</em></h1><div class="role">React Native &amp; React developer</div></div>
<div class="bottom"><div class="hint">Swipe to spin · tap a landmark to open it</div><a class="btn play">''' + play + ''' Play</a><a class="btn skip">Skip to the portfolio ''' + arrow + '''</a></div>
</body></html>'''
for p in ('p1', 'p2'):
    open('/workspace/portfolio-src/concepts-v4-planet/src/%s-hero-desktop.html' % p, 'w').write(desktop(p))
    open('/workspace/portfolio-src/concepts-v4-planet/src/%s-hero-mobile.html' % p, 'w').write(mobile(p))
print('made')
