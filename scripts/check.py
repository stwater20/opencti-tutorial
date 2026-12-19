#!/usr/bin/env python3
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.links=[];self.canonical=[];self.h1=0;self.title=False;self.description=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'):self.ids.append(a['id'])
        if tag=='h1':self.h1+=1
        if tag=='title':self.title=True
        if tag=='meta' and a.get('name')=='description':self.description=bool(a.get('content'))
        if tag=='link' and a.get('rel')=='canonical':self.canonical.append(a.get('href'))
        for key in ('href','src'):
            if a.get(key):self.links.append(a[key])
files=[ROOT/'play/index.html',ROOT/'en/play/index.html',ROOT/'index.html',ROOT/'privacy.html',ROOT/'terms.html',*(ROOT/'chapters').glob('*.html'),*(ROOT/'en').glob('*.html'),*(ROOT/'en/chapters').glob('*.html')]
parsed={}
for p in files:
    x=Page();x.feed(p.read_text());parsed[p.resolve()]=x
    assert x.h1==1,(p,'h1',x.h1)
    assert x.title and x.description,(p,'metadata')
    assert len(x.ids)==len(set(x.ids)),(p,'duplicate IDs')
    assert len(x.canonical)==1 and x.canonical[0].startswith('https://octi-zh.sectools.tw/'),(p,'canonical')
    s=p.read_text();assert ('由 <a' in s or 'Maintained by <a' in s) and 'https://filigran.io/products/opencti' in s,(p,'footer')
    assert (ROOT/'VERSION').read_text().strip() in s,(p,'version')
    header=s.split('<header ',1)[1].split('</header>',1)[0]
    footer=s.split('<footer ',1)[1].split('</footer>',1)[0]
    assert 'github.com' not in header and 'sectools.tw/support' not in header and 'sectools.tw/en/support' not in header,(p,'support belongs in footer')
    assert footer.count('class="st-support"')==1 and '給星' not in footer,(p,'support copy')
    support=footer.split('class="st-support"',1)[1].split('</div>',1)[0]
    for url in ['https://github.com/stwater20/opencti-tutorial','https://sectools.tw/en/support' if 'en' in p.parts else 'https://sectools.tw/support']:
        assert support.count(f'href="{url}"')==1,(p,'support link',url)
for p,x in parsed.items():
    for link in x.links:
        u=urlsplit(link)
        if u.scheme or u.netloc:continue
        dest=(p.parent/unquote(u.path)).resolve() if u.path else p
        if dest.is_dir():dest=dest/'index.html'
        assert dest.exists(),(p,link,'missing file')
        if u.fragment and dest in parsed:assert unquote(u.fragment) in parsed[dest].ids,(p,link,'missing anchor')
index=json.loads((ROOT/'assets/search-index.json').read_text());assert len(index)==len(json.loads((ROOT/'content/chapters.json').read_text()))
manifest=json.loads((ROOT/'assets/screenshots/manifest.json').read_text())
for item in manifest['images']:
    image=ROOT/'assets/screenshots'/item['file']
    assert hashlib.sha256(image.read_bytes()).hexdigest()==item['sha256'],(image,'screenshot changed')
coverage=json.loads((ROOT/'assets/coverage.json').read_text())
inventory=json.loads((ROOT/'content/official-nav.json').read_text())['pages']
assert coverage['total']==len(inventory)==len(coverage['pages'])
assert len({p['path'] for p in coverage['pages']})==len(inventory)
for item in coverage['pages']:
    assert item['chapters'],(item['path'],'missing reading destination')
    for c in item['chapters']:
        page=(ROOT/'chapters'/f'{c["slug"]}.html').resolve()
        assert page in parsed and c['anchor'] in parsed[page].ids,(c,'invalid coverage anchor')
# Secret values must never appear in published sources or content.
env=ROOT/'lab/.env'
if env.exists():
    secrets=[line.split('=',1)[1] for line in env.read_text().splitlines() if '=' in line and any(k in line.split('=',1)[0] for k in ('PASSWORD','TOKEN','KEY'))]
    for p in [*files,*(ROOT/'content').rglob('*.html'),*(ROOT/'verification').glob('*'),*(ROOT/'lab').rglob('*.py'),ROOT/'assets/search-index.json',ROOT/'en/assets/search-index.json']:
        for secret in secrets:assert secret not in p.read_text(),(p,'secret detected')
print(f'PASS: {len(files)} pages; local links, anchors, unique IDs, metadata, versions, footer and secret checks')
