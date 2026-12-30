
import os
css = open('base.css').read()
arrow = '<svg width="15" height="15" viewBox="0 0 16 16" fill="none"><path d="M4 12L12 4M6 4h6v6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
play = '<svg width="12" height="14" viewBox="0 0 13 15"><path d="M1.5 1.6c0-.8.9-1.3 1.6-.9l8.6 5.4c.7.4.7 1.4 0 1.8L3.1 13.3c-.7.4-1.6-.1-1.6-.9V1.6z" fill="currentColor"/></svg>'
spark = lambda x, y, s, o=1: f'<svg class="spk" style="left:{x}px;top:{y}px;width:{s}px;height:{s}px;opacity:{o}" viewBox="0 0 24 24"><path d="M12 0c.6 6.6 4.8 10.8 12 12-7.2 1.2-11.4 5.4-12 12-.6-6.6-4.8-10.8-12-12C7.2 10.8 11.4 6.6 12 0z" fill="#FFE6A8"/></svg>'

def labels(lst):
    return '\n'.join('<div class="lbl%s" style="left:%spx;top:%spx"><b>%s</b>%s</div>' % (' hot' if hot else '', x, y, n, name) for x, y, n, name, hot in lst)

desk = [(712,236,'01','ProfinWealth',0),(1212,270,'02','Wysely',0),(946,330,'03','MedSaver',1),(724,482,'04','Snack Jam',0),(1192,448,'05','Prompt Injection',0),(956,570,'06','Threads Clone',0),(934,148,'07','YC Directory',0)]
# mobile render is 780x1688 shown at 390x844 -> half
mob = [(109,357,'01','ProfinWealth',0),(332,375,'02','Wysely',0),(195,398,'03','MedSaver',1),(120,477,'04','Snack Jam',0),(321,459,'05','Prompt Injection',0),(201,519,'06','Threads Clone',0),(189,312,'07','YC Directory',0)]

desktop = '''<!doctype html><html><head><meta charset="utf-8"><style>''' + css + '''
html,body{width:1440px;height:900px}
nav{left:72px;right:64px;top:38px}
.brand{font-size:12px}.brand s{width:36px}
.coinpill{font-size:14.5px;padding:8px 16px 8px 10px}.coin{width:20px;height:20px}
.left{position:absolute;left:72px;top:236px;width:540px}
.kicker{display:flex;align-items:center;gap:12px;font-size:12px;margin-bottom:26px}
.kicker i{width:7px;height:7px;border-radius:50%;background:#7CF0B0;box-shadow:0 0 12px #7CF0B0;display:block}
h1{font-size:124px}
.role{font-size:22px;margin-top:26px;color:#D9D5EE;font-weight:500}
.sub{font-size:16.5px;margin-top:12px;max-width:410px;line-height:1.55;color:#A7A3C8}
.cta{display:flex;gap:14px;margin-top:40px}
.btn{font-size:16.5px;padding:16px 28px}
.hint{position:absolute;left:72px;bottom:46px;font-size:13px;color:#8E8AB0;display:flex;gap:22px}
.hint b{color:#D8D4EE;font-weight:500}
.lbl{font-size:13px;padding:6px 12px 6px 10px}
.scroll{position:absolute;right:64px;bottom:44px;font-size:12px;color:#8E8AB0;display:flex;align-items:center;gap:10px;font-family:'GeistMono',monospace;letter-spacing:.18em;text-transform:uppercase}
.scroll i{display:block;width:1px;height:42px;background:linear-gradient(#F2C879,rgba(242,200,121,0))}
.spk{position:absolute;z-index:2;filter:drop-shadow(0 0 6px rgba(255,220,140,.9))}
.orbitline{position:absolute;z-index:1}
</style></head><body>
<img class="bg" src="../renders/bg-hero-desktop.png">
<svg class="orbitline" width="1440" height="900" style="left:0;top:0"><ellipse cx="946" cy="450" rx="470" ry="150" transform="rotate(-14 946 450)" fill="none" stroke="rgba(242,200,121,.22)" stroke-width="1" stroke-dasharray="2 7"/></svg>
''' + labels(desk) + spark(905, 300, 16) + spark(985, 318, 10, .8) + spark(640, 262, 12, .9) + spark(1130, 560, 14, .85) + '''
<nav>
  <div class="brand"><s></s>Pocket Planet · Portfolio</div>
  <div class="navlinks"><span class="on">Work</span><span>Experience</span><span>Skills</span><span>About</span><span>Contact</span></div>
  <div class="coinpill"><i class="coin"></i>2 / 7 coins <span style="color:#A7A3C8;font-size:12.5px">· lights on</span></div>
</nav>
<div class="left">
  <div class="kicker eyebrow"><i></i>Open to React Native &amp; React roles</div>
  <h1>Danishpreet<br><em>Singh</em></h1>
  <div class="role">React Native &amp; React developer</div>
  <p class="sub">Seven projects on one small planet, lit by the coins you collect. Spin it, visit a landmark and see what I built.</p>
  <div class="cta"><a class="btn play">''' + play + ''' Spin the planet</a><a class="btn ghost">Skip to the work ''' + arrow + '''</a></div>
</div>
<div class="hint"><span><b>Drag</b> to spin</span><span><b>Hover</b> a landmark to lift it</span><span><b>Tap</b> to open it</span></div>
<div class="scroll">Scroll<i></i></div>
</body></html>'''

mobile = '''<!doctype html><html><head><meta charset="utf-8"><style>''' + css + '''
html,body{width:390px;height:844px}
nav{left:22px;right:20px;top:20px}
.brand{font-size:10px;letter-spacing:.2em}.brand s{width:20px}
.coinpill{font-size:12px;padding:6px 11px 6px 7px;gap:7px}.coin{width:16px;height:16px}
.top{position:absolute;left:22px;right:22px;top:78px}
.kicker{display:flex;align-items:center;gap:9px;font-size:10px;margin-bottom:14px;letter-spacing:.18em}
.kicker i{width:6px;height:6px;border-radius:50%;background:#7CF0B0;box-shadow:0 0 10px #7CF0B0;display:block}
h1{font-size:62px}
.role{font-size:16px;margin-top:14px;color:#D9D5EE;font-weight:500}
.bottom{position:absolute;left:22px;right:22px;bottom:26px}
.sub{font-size:14px;line-height:1.5;color:#A7A3C8;margin-bottom:16px}
.cta{display:flex;gap:10px}
.btn{font-size:14.5px;padding:14px 18px;flex:1}
.lbl{font-size:10.5px;padding:4px 9px 4px 7px;gap:5px}
.spk{position:absolute;z-index:2;filter:drop-shadow(0 0 5px rgba(255,220,140,.9))}
.hint{margin-top:14px;font-size:11.5px;color:#8E8AB0;text-align:center}
</style></head><body>
<img class="bg" src="../renders/bg-hero-mobile.png">
''' + labels(mob) + spark(176, 380, 11) + spark(222, 390, 7, .8) + spark(60, 560, 9, .8) + '''
<nav>
  <div class="brand"><s></s>Pocket Planet</div>
  <div class="coinpill"><i class="coin"></i>2 / 7</div>
</nav>
<div class="top">
  <div class="kicker eyebrow"><i></i>Open to React Native &amp; React roles</div>
  <h1>Danishpreet<br><em>Singh</em></h1>
  <div class="role">React Native &amp; React developer</div>
</div>
<div class="bottom">
  <p class="sub">Seven projects on one small planet, lit by the coins you collect.</p>
  <div class="cta"><a class="btn play">''' + play + ''' Spin the planet</a><a class="btn ghost">Skip to the work ''' + arrow + '''</a></div>
  <div class="hint">Swipe to spin · tap a landmark to open it</div>
</div>
</body></html>'''
open('hero-desktop.html', 'w').write(desktop)
open('hero-mobile.html', 'w').write(mobile)
