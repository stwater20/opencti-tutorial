"""English edition: shared chrome, complete translated chapter bodies, same evidence."""
from pathlib import Path
from html import escape
import json,re
from english_ui import en_ui
from achievements import chapter_completion,achievements_home
from fragments import expand_fragments
from learning_paths import learning_paths
from mobile import interactive_content

def build_english(ctx):
    root,base,date,version=(ctx[k] for k in ['ROOT','BASE','DATE','VERSION'])
    chapters=json.loads((root/'content/en/chapters.json').read_text())
    output=root/'en'; (output/'chapters').mkdir(parents=True,exist_ok=True)
    (output/'assets').mkdir(exist_ok=True)
    coverage=json.loads((root/'assets/coverage.json').read_text())
    coverage_labels=json.loads((root/'scripts/english-coverage.json').read_text())
    chapter_titles={c['slug']:c['short'] for c in chapters}
    for entry in coverage['pages']:
        entry['label']=coverage_labels[entry.pop('zh')]
        entry['verification']=coverage_labels[entry['verification']]
        for chapter in entry['chapters']:chapter['label']=chapter_titles[chapter['slug']]
    coverage['language']='en'
    (output/'assets/coverage.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+'\n')
    def head(title,description,path,article=False,policy=False,published='2026-12-02'):
        return ctx['head'](title,description,'/en'+path,article,published=published,lang='en',policy=policy)
    def header(prefix,path):
        counterpart=('../' if not prefix else '../../')+('index.html' if path=='/' else path.lstrip('/'))
        return en_ui(ctx['header'](prefix,counterpart)).replace('lang="en" hreflang="en" aria-label="Read this page in English">EN', 'lang="zh-Hant" hreflang="zh-Hant" aria-label="以繁體中文閱讀本頁">繁中')
    def sidebar(prefix,slug=''):
        return en_ui(ctx['sidebar'](prefix,slug,chapters))
    def footer(prefix): return en_ui(ctx['footer'](prefix, "en"))
    def search_dialog():return en_ui(ctx['search_dialog']())
    def shared_assets(body):
        # English chapters have one extra path segment; keep chapter links local.
        return re.sub(r'((?:href|src)=["\'])\.\./(assets|lab|verification)/', r'\1../../\2/', body)
    search=[]
    for i,c in enumerate(chapters):
        source=root/'content/en'/f'{c["slug"]}.html'
        if not source.exists(): raise SystemExit(f'Missing English chapter: {source}')
        body=expand_fragments(source.read_text(),source.parent)
        if c['slug']==ctx['TRIAGE_SLUG']:
            body=body.replace('{{triage-workbench}}',ctx['workbench']('en'))
        body=interactive_content(body,c['slug'],'en')
        body=re.sub(r'\{\{evidence:([a-z-]+\.txt)\}\}',lambda m:escape((root/'verification'/m.group(1)).read_text()),body)
        body=shared_assets(re.sub(r'<section(?![^>]*class=)', '<section class="article-section"',body))
        body=body.replace('href="../../assets/coverage.json"','href="../assets/coverage.json"')
        headings=re.findall(r'<section[^>]*id="([^"]+)"[^>]*>[\s\S]*?<h2[^>]*>([\s\S]*?)</h2>',body)
        toc=''.join(f'<a href="#{id}">{escape(ctx["plain"](title))}</a>' for id,title in headings)
        minutes=max(5,round(len(ctx['plain'](body).split())/220))
        prev=chapters[i-1] if i else None; nxt=chapters[i+1] if i+1<len(chapters) else None
        pagination='<nav class="chapter-pagination" aria-label="Chapter navigation">'
        pagination+=(f'<a href="{prev["slug"]}.html"><small>Previous chapter</small><strong>{escape(prev["short"])}</strong></a>' if prev else '<a href="../index.html"><small>Back to</small><strong>Handbook home</strong></a>')
        pagination+=(f'<a href="{nxt["slug"]}.html"><small>Next chapter</small><strong>{escape(nxt["short"])}</strong></a>' if nxt else '<a href="../index.html#roadmap"><small>Keep exploring</small><strong>All chapters</strong></a>')
        pagination+='</nav>'
        path='/chapters/'+c['slug']+'.html'
        crumb={'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'OpenCTI Hands-on Handbook','item':base+'/en/'},{'@type':'ListItem','position':2,'name':c['title'],'item':base+'/en'+path}]}
        html=head(c['title'],c['description'],path,True,published=c.get('published','2026-12-02'))+f'''<body data-prefix="../" data-page="{c['slug']}">{header('../',path)}<div class="layout">{sidebar('../',c['slug'])}<main id="main"><div class="chapter-hero"><nav class="breadcrumbs" aria-label="Breadcrumbs"><a href="../index.html">Handbook home</a><span>/</span><span>{escape(c['group'])}</span></nav><h1>{escape(c['title'])}</h1><p>{escape(c['description'])}</p><div class="chapter-meta"><span class="version-badge">Handbook {version}</span><span>OpenCTI 7.261124.0</span><span>About {minutes} minutes</span><time datetime="{date}">{date}</time></div></div><div class="reading-layout"><article>{body}{ctx['related'](c,chapters,True)}{en_ui(chapter_completion(c['slug']))}{pagination}</article><aside class="on-this-page chapter-toc" aria-label="On this page"><span class="nav-label">On this page</span>{toc}<div class="reading-progress"><span>Reading progress</span><strong id="progress-text">0%</strong><div><span id="progress-bar"></span></div></div></aside></div>{footer('../')}</main></div>{search_dialog()}<script type="application/ld+json">{json.dumps(crumb,ensure_ascii=False)}</script></body></html>'''
        (output/'chapters'/f'{c["slug"]}.html').write_text(html)
        search.append(ctx['search_entry'](c,body))
    catalogue=''.join(f'<a class="chapter-card" data-read-slug="{c["slug"]}" href="chapters/{c["slug"]}.html"><span class="section-kicker">{escape(c["group"])}</span><h3>{escape(c["short"])}</h3><p>{escape(c["description"])}</p><span class="card-read">Read chapter</span><small class="chapter-read-marker" data-read-marker hidden>✓ Read</small></a>' for c in chapters)
    hero=ctx['home_hero']('en')
    home=ctx['feature']('en')+ctx['topic_example']('en')+(root/'content/en/home-intro.html').read_text()+learning_paths(chapters,'en')+en_ui(achievements_home(chapters))+(root/'content/en/home-showcase.html').read_text().replace('{{screenshot-count}}',str(len(json.loads((root/'assets/screenshots/manifest.json').read_text())['images'])))
    home+=f'<section class="home-catalogue" id="roadmap"><div class="section-kicker">A handbook to read in order or keep within reach</div><h2>From understanding the platform to completing an investigation.</h2><p>{len(chapters)} chapters of tutorials and evidence. Practice exercises use fictional scenarios; the public-intelligence chapter connects real CISA and MITRE sources. Each identifies its sources and testing boundaries.</p><div class="chapter-grid">{catalogue}</div></section>'
    (output/'index.html').write_text(head('OpenCTI Tutorial | Docker, STIX 2.1 and MITRE ATT&CK®',f'Learn OpenCTI with {len(chapters)} hands-on chapters. Deploy with Docker, map STIX 2.1 to MITRE ATT&CK®, and practice vulnerability triage with CISA KEV and FIRST EPSS.','/')+f'<body data-prefix="" data-page="home">{header("","/")}<div class="layout">{sidebar("")}<main id="main">{hero}<div class="intro-strip"><span class="strip-mark">{len(chapters)} chapters · From concepts to practice</span><span>Handbook {version} / OpenCTI 7.261124.0</span><a href="chapters/13-verification.html">Version and evidence</a></div>{home}{footer("")}</main></div>{search_dialog()}</body></html>')
    for slug,title,description in [('privacy','Privacy policy','How this handbook handles browser-local learning progress, backup files, search and hosting data.'),('terms','Terms and licensing','Independent educational status, testing boundaries, MIT code and CC BY 4.0 original content.')]:
        body=(root/'content/en'/f'{slug}.html').read_text()
        path='/'+slug+'.html'
        html=head(title,description,path,policy=True)+f'<body data-prefix="" data-page="{slug}">{header("",path)}<div class="layout">{sidebar("")}<main id="main"><div class="chapter-hero"><h1>{title}</h1><p>{description}</p><time datetime="{date}">Updated {date}</time></div><div class="reading-layout policy-layout"><article>{body}</article></div>{footer("")}</main></div>{search_dialog()}</body></html>'
        (output/f'{slug}.html').write_text(html)
    (output/'assets/search-index.json').write_text(json.dumps(search,ensure_ascii=False,separators=(',',':')))
    translations=json.loads((root/'scripts/i18n-js.json').read_text())
    for name in ['app.js','achievements.js']:
        source=(root/'assets'/name).read_text()
        for zh,en in sorted(translations.items(),key=lambda pair:len(pair[0]),reverse=True):source=source.replace(zh,en)
        # Never ship a partially localized interactive control silently.
        if re.search(r'[\u4e00-\u9fff]',source):raise SystemExit(f'Untranslated JavaScript in {name}')
        (output/'assets'/name).write_text('// Generated English edition. Edit assets/'+name+' and scripts/i18n-js.json.\n'+source)
