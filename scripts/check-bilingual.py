"""Check complete language pairs, translated structure, SEO and shared progress IDs."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json,re,xml.etree.ElementTree as ET
from fragments import expand_fragments
ROOT=Path(__file__).resolve().parents[1]
BASE='https://octi-zh.sectools.tw'

class Inspect(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags=[]; self.ids=[]; self.alternates={}; self.lang=None; self.canonical=None; self.credit=False; self.links=[]; self.schema=[]; self.read=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs); self.tags.append(tag)
        if a.get('id'):self.ids.append(a['id'])
        if tag=='html':self.lang=a.get('lang')
        if tag=='link' and a.get('rel')=='alternate':self.alternates[a['hreflang']]=a['href']
        if tag=='link' and a.get('rel')=='canonical':self.canonical=a['href']
        if a.get('class')=='planning-credit':self.credit=True
        if a.get('href'):self.links.append(a['href'])
        if a.get('data-complete-chapter'):self.read.append(a['data-complete-chapter'])
    def handle_endtag(self,tag):self.tags.append('/'+tag)

zh=json.loads((ROOT/'content/chapters.json').read_text())
en=json.loads((ROOT/'content/en/chapters.json').read_text())
assert [c['slug'] for c in zh]==[c['slug'] for c in en]
routes=['index.html','privacy.html','terms.html','play/index.html']+['chapters/'+c['slug']+'.html' for c in zh]
for route in routes:
    canonical_path='/' if route=='index.html' else '/play/' if route=='play/index.html' else '/'+route
    expected={'zh-Hant':BASE+canonical_path,'en':BASE+'/en'+canonical_path,'x-default':BASE+canonical_path}
    for prefix,lang in [('', 'zh-Hant'),('en/', 'en')]:
        path=ROOT/(prefix+route); s=path.read_text(); p=Inspect(); p.feed(s)
        assert p.lang==lang,(path,'html lang')
        assert p.alternates==expected,(path,'alternate language URLs',p.alternates)
        assert p.canonical==expected[lang],(path,'canonical')
        assert p.credit and p.links.count('https://sectools.tw/about/sean')>=1,(path,'planning credit')
        assert 'privacy.html' in s and 'terms.html' in s,(path,'policy links')
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>',s):
            obj=json.loads(raw)
            if obj['@type']!='BreadcrumbList':
                assert obj['inLanguage']==lang,(path,'schema language')
                assert 'author' not in obj,(path,'planner must not be presented as product author')
        if route.startswith('chapters/'):
            assert p.read==[Path(route).stem],(path,'shared progress chapter ID')
    if route.startswith('chapters/'):
        a=Inspect();a.feed(expand_fragments((ROOT/'content'/Path(route).name).read_text(),ROOT/'content'))
        b=Inspect();b.feed(expand_fragments((ROOT/'content/en'/Path(route).name).read_text(),ROOT/'content/en'))
        assert a.ids==b.ids,(route,'translated section IDs differ')
        # The English translation must keep every section, figure, code block and table row.
        for tag in ['section','figure','pre','code','table','tr','li','details']:
            assert a.tags.count(tag)==b.tags.count(tag),(route,'missing translated structure',tag)
assert len(json.loads((ROOT/'en/assets/search-index.json').read_text()))==len(zh)
coverage=json.loads((ROOT/'en/assets/coverage.json').read_text())
assert coverage['language']=='en' and len(coverage['pages'])==coverage['total']==159
assert not re.search(r'[\u4e00-\u9fff]',json.dumps(coverage,ensure_ascii=False)), 'Untranslated coverage download'
source_coverage=json.loads((ROOT/'assets/coverage.json').read_text())
assert [p['path'] for p in coverage['pages']]==[p['path'] for p in source_coverage['pages']]
for entry in coverage['pages']:
    for chapter in entry['chapters']:
        page=(ROOT/'en/chapters'/f'{chapter["slug"]}.html').read_text()
        assert f'id="{chapter["anchor"]}"' in page,(entry['path'],'coverage destination')
sitemap=ET.parse(ROOT/'sitemap.xml')
locs={x.text for x in sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
assert len(locs)==2*len(routes),(len(locs),'sitemap page count')
for route in routes:
    url=BASE+('/' if route=='index.html' else '/play/' if route=='play/index.html' else '/'+route)
    assert url in locs and url.replace(BASE+'/',BASE+'/en/',1) in locs
for name in ['app.js','achievements.js']:
    text=(ROOT/'en/assets'/name).read_text()
    assert not re.search(r'[\u4e00-\u9fff]',text),(name,'untranslated control strings')
assert "sectools.opencti.learning.v1" in (ROOT/'en/assets/achievements.js').read_text()
print(f'PASS bilingual: {len(routes)} language pairs, complete section structure, SEO, {len(locs)} sitemap URLs, shared progress IDs, localized controls and policies')
