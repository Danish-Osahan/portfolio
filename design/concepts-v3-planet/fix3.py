
p='/workspace/portfolio-src/concepts-v3-planet/src/'
old='<div class="lit">01 ProfinWealth · 02 Wysely · 03 MedSaver · 04 Snack Jam · 05 Prompt Injection · 06 Threads Clone · 07 YC Directory</div>'
new='''<div class="lit creds">
  <div><b>01 ProfinWealth</b> · 5,000+ downloads · built at Laurasia and Gondwana Consultancy</div>
  <div><b>02 Wysely</b> · 1,000+ downloads · built at Laurasia and Gondwana Consultancy</div>
  <div><b>03 MedSaver</b> · own product · live at medsaver.netlify.app</div>
  <div><b>04 Snack Jam</b> · finished game, not yet published · Designed and directed; built with AI-assisted development</div>
  <div><b>05 Prompt Injection</b> · in development · Designed and directed; built with AI-assisted development</div>
  <div><b>06 Threads Clone</b> · SwiftUI · Firebase</div>
  <div><b>07 YC Directory</b> · Next.js · TypeScript</div>
  </div>'''
for f in ['night-desktop.html','night-mobile.html']:
    s=open(p+f).read()
    assert old in s
    s=s.replace(old,new)
    s=s.replace('</style>', '.creds{display:flex;flex-direction:column;gap:3px;border-top:1px solid rgba(255,255,255,.15);padding-top:12px}.creds b{font-family:"PlexM";font-weight:500;color:#fff}\n</style>')
    open(p+f,'w').write(s)
