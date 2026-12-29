#!/usr/bin/env python3
"""Dependency-free static handbook builder. Never reads lab secrets."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import re, json
from coverage import render as render_coverage
from achievements import achievements_home, chapter_completion, learning_data
from learning_paths import learning_paths
from mobile import interactive_content
from fragments import expand_fragments
from support import support_links
from topics import topic_example
from section_search import search_entry
from discovery import preview, related, sitemap
from triage import feature, workbench, SLUG as TRIAGE_SLUG
ROOT=Path(__file__).resolve().parents[1]
BASE='https://octi-zh.sectools.tw'
VERSION=(ROOT/'VERSION').read_text().strip()
DATE='2026-12-29'
PUBLISHED='2026-11-27'
CHAPTERS=json.loads((ROOT/'content/chapters.json').read_text())
SITE='OpenCTI 繁體中文實戰手冊'
OFFICIAL='https://filigran.io/products/opencti'
def cta(where): return 'https://sectools.tw/?utm_source=opencti-tutorial&amp;utm_medium=referral&amp;utm_campaign=opencti-handbook&amp;utm_content='+where
class Plain(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,data):self.parts.append(data)
def plain(s):
    p=Plain();p.feed(s);return ' '.join(' '.join(p.parts).split())
def head(title,description,path,article=False,published=PUBLISHED,lang="zh-Hant",policy=False):
    url=BASE+path
    image_name, image_width, image_height, image_alt = preview(path, lang)
    share_image=BASE+'/assets/screenshots/'+image_name
    schema={'@context':'https://schema.org','@type':'WebPage' if policy else 'TechArticle' if article else 'WebSite','name':title,'headline':title,'description':description,'url':url,'inLanguage':lang,'image':share_image,'publisher':{'@type':'Organization','name':'SecTools.tw','url':'https://sectools.tw/'}}
    site_ref={'@type':'WebSite','@id':BASE+'/#website','url':BASE+'/', 'name':SITE}
    if article:
        schema.update(datePublished=published,dateModified=DATE,version=VERSION,
                      mainEntityOfPage={'@type':'WebPage','@id':url},isPartOf=site_ref,
                      about={'@type':'Thing','name':'OpenCTI','url':OFFICIAL})
    elif path == '/':
        schema.update(name=SITE,alternateName='OpenCTI Hands-on Handbook', **{'@id':site_ref['@id']})
    elif path == '/en/':
        schema.update(isPartOf=site_ref, **{'@type':'CollectionPage'})
    prefix=('../' if article else '')+('../' if lang=='en' else '')
    zh_path=path[3:] if path.startswith('/en/') else path
    alt=f'<link rel="alternate" hreflang="zh-Hant" href="{BASE}{zh_path}"><link rel="alternate" hreflang="en" href="{BASE}/en{zh_path}"><link rel="alternate" hreflang="x-default" href="{BASE}{zh_path}">'
    locale='en_US' if lang=='en' else 'zh_TW'
    site='OpenCTI Hands-on Handbook' if lang=='en' else SITE
    home_style=''.join(f'<link rel="stylesheet" href="{prefix}assets/{name}.css?v={VERSION}">' for name in ('topics','hero')) if zh_path == '/' else ''
    extra=f'<link rel="stylesheet" href="{prefix}assets/search.css?v={VERSION}">'
    if zh_path in ('/', f'/chapters/{TRIAGE_SLUG}.html'):
        extra+=f'<link rel="stylesheet" href="{prefix}assets/triage.css?v={VERSION}">'
        if article:
            extra+=f'<script src="{prefix}assets/triage.js?v={VERSION}" defer></script>'
    interactive_assets={'/chapters/21-open-source-intelligence.html':'source-picker',
                        '/chapters/26-mobile-attack.html':'mobile-lab'}
    if zh_path in interactive_assets:
        picker=interactive_assets[zh_path]=='source-picker'
        section='source-picker' if picker else 'mobile-practice'
        exercise=('Compare seven OpenCTI intelligence sources' if picker else 'Verify an ATT&CK Mobile import') if lang=='en' else ('比較七種開源情資來源' if picker else '驗收 ATT&CK Mobile 匯入結果')
        schema['hasPart']={'@type':'LearningResource','url':url+'#'+section,'name':exercise,
                           'inLanguage':lang,'isAccessibleForFree':True,
                           'learningResourceType':'Interactive comparison' if picker else 'Self-assessment'}
        stem=prefix+'assets/'+interactive_assets[zh_path]
        extra+=f'<link rel="stylesheet" href="{stem}.css?v={VERSION}"><script src="{stem}.js?v={VERSION}" defer></script>'
    jsbase=prefix+('en/assets/' if lang=='en' else 'assets/')
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}｜SecTools.tw</title><meta name="description" content="{escape(description,quote=True)}"><meta name="theme-color" content="#f5f9fd"><link rel="canonical" href="{url}">{alt}<meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:locale" content="{locale}"><meta property="og:site_name" content="{site}"><meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(description,quote=True)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{share_image}"><meta property="og:image:width" content="{image_width}"><meta property="og:image:height" content="{image_height}"><meta property="og:image:alt" content="{image_alt}"><meta property="og:locale:alternate" content="{'zh_TW' if lang=='en' else 'en_US'}"><meta name="robots" content="max-image-preview:large"><meta name="twitter:image:alt" content="{image_alt}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{share_image}"><link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{prefix}assets/style.css?v={VERSION}"><link rel="stylesheet" href="{prefix}assets/glass.css?v={VERSION}"><link rel="stylesheet" href="{prefix}assets/achievements.css?v={VERSION}"><link rel="stylesheet" href="{prefix}assets/learning-paths.css?v={VERSION}"><script src="{prefix}assets/learning-paths.js?v={VERSION}" defer></script><script src="{jsbase}app.js?v={VERSION}" defer></script><script src="{jsbase}achievements.js?v={VERSION}" defer></script>{learning_data(CHAPTERS if lang=="zh-Hant" else json.loads((ROOT/"content/en/chapters.json").read_text()))}<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script><link rel="stylesheet" href="{prefix}assets/support.css?v={VERSION}">{home_style}{extra}</head>'''
def header(prefix,alternate=None):
    alternate=alternate or prefix+"en/index.html"
    return f'''<a class="skip-link" href="#main">跳至主要內容</a><header class="header"><div class="header-identity"><a class="brand" href="{prefix}index.html" aria-label="OpenCTI 繁體中文實戰手冊首頁"><span class="brand-icon" aria-hidden="true">S</span><span>OpenCTI <span class="brand-sub">繁體中文實戰手冊</span></span></a><a class="language-switch" href="{alternate}" lang="en" hreflang="en" aria-label="Read this page in English">EN</a></div><nav class="header-nav" aria-label="主要導覽"><a href="{prefix}index.html#roadmap">完整目錄</a><button class="search-trigger" type="button" aria-label="搜尋全部章節"><svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg><span>搜尋手冊</span><kbd>/</kbd></button><a class="sectools-link" href="{cta('header')}"><span>探索&nbsp;</span>SecTools.tw</a><button class="menu-toggle" type="button" aria-controls="sidebar" aria-expanded="false">目錄</button></nav></header>'''
def sidebar(prefix,slug='',chapters=None):
    chapters=chapters or CHAPTERS
    links=''.join(f'<a data-read-slug="{c["slug"]}" href="{prefix}chapters/{c["slug"]}.html"'+(' class="active" aria-current="page"' if slug==c['slug'] else '')+f'>{escape(c["short"])}<small class="chapter-read-marker" data-read-marker hidden>✓ 已讀</small></a>' for c in chapters)
    return f'''<aside class="sidebar" id="sidebar"><div class="sidebar-top"><span class="overline">THE OPENCTI HANDBOOK</span><p>把知識連起來，<br>讓防禦更有方向。</p></div><a class="sidebar-learning" href="{prefix}index.html#achievements"><span>我的成就</span><small data-learning-count>本機學習紀錄</small></a><nav aria-label="全手冊章節"><p class="nav-label">循序學習，隨時查閱</p>{links}</nav><div class="sidebar-note"><span class="version-badge">手冊 {VERSION}</span><p>OpenCTI 7.261124.0<br><a href="{prefix}chapters/13-verification.html#release-history">版本與實測紀錄</a></p></div><a class="sidebar-promo" href="{cta('sidebar')}"><span>繼續你的資安探索</span><strong>SecTools.tw</strong><small>資安文章、觀點與實用工具</small></a></aside>'''
def footer(prefix, lang="zh-Hant"):
    return f'''<section class="closing"><div><div class="eyebrow">KEEP YOUR CURIOSITY ALIVE</div><h2>讀懂情資之後，<br>繼續探索真實世界的資安問題。</h2><p>在 SecTools.tw，從事件、觀點與工具，找到下一個值得追問的問題。</p></div><a class="button primary" href="{cta('footer')}">探索 SecTools.tw</a></section><footer class="site-footer"><div class="maintenance"><strong>由 <a href="{cta('maintenance')}">SecTools.tw</a> 維護</strong><p>持續整理與更新繁體中文教學，讓資安知識更容易理解、查證與實踐。</p><p>獨立教學資源，非 OpenCTI 或 Filigran 官方網站。相關名稱與商標屬其各自權利人。</p><p class="planning-credit">網站策劃 <a href="https://sectools.tw/about/sean">陳勝舢 博士 (Dr. Sheng-Shan Chen)</a></p><span class="version-badge">手冊 {VERSION}</span> <span>OpenCTI 7.261124.0 · 更新 {DATE}</span>{support_links(lang)}</div><nav class="footer-links" aria-label="維護與官方資源"><a href="{OFFICIAL}">OpenCTI 官方網站</a><a href="https://docs.opencti.io/">OpenCTI 官方文件</a><a href="https://github.com/OpenCTI-Platform/opencti">OpenCTI 官方 GitHub</a><a href="https://github.com/stwater20/opencti-tutorial">手冊原始碼</a><a href="https://github.com/stwater20/opencti-tutorial/issues">回報問題</a><a href="{prefix}chapters/13-verification.html#release-history">版本更新紀錄</a><a href="{prefix}privacy.html">隱私權政策</a><a href="{prefix}terms.html">使用與授權聲明</a></nav></footer>'''
def search_dialog():
    return '''<dialog id="search-dialog" aria-labelledby="search-title"><div class="search-heading"><h2 id="search-title">搜尋整份手冊</h2><button type="button" id="close-search" aria-label="關閉搜尋">✕</button></div><label for="search-input">輸入主題、指令或錯誤訊息</label><input id="search-input" type="search" placeholder="例如 Docker、TLP、Token、備份" autocomplete="off"><p id="search-status" role="status"></p><ul id="search-results"></ul></dialog>'''
search=[]
render_coverage()
(ROOT/'chapters').mkdir(exist_ok=True)
for i,c in enumerate(CHAPTERS):
    path=ROOT/'content'/f'{c["slug"]}.html'
    if not path.exists(): raise SystemExit(f'Missing {path}')
    body=expand_fragments(path.read_text(),path.parent)
    if c['slug']==TRIAGE_SLUG:
        body=body.replace('{{triage-workbench}}',workbench('zh-Hant'))
    body=interactive_content(body,c['slug'],'zh-Hant')
    body=re.sub(r'\{\{evidence:([a-z-]+\.txt)\}\}',lambda m:escape((ROOT/'verification'/m.group(1)).read_text()),body)
    body=re.sub(r'<section(?![^>]*class=)', '<section class="article-section"',body)
    headings=re.findall(r'<section[^>]*id="([^"]+)"[^>]*>[\s\S]*?<h2[^>]*>([\s\S]*?)</h2>',body)
    toc=''.join(f'<a href="#{id}">{escape(plain(title))}</a>' for id,title in headings)
    words=len(re.findall(r'[\u4e00-\u9fff]',plain(body)))
    minutes=max(5,round(words/300))
    prev=CHAPTERS[i-1] if i else None; nxt=CHAPTERS[i+1] if i+1<len(CHAPTERS) else None
    pagination='<nav class="chapter-pagination" aria-label="章節翻頁">'
    if prev: pagination+=f'<a href="{prev["slug"]}.html"><small>上一章</small><strong>{escape(prev["short"])}</strong></a>'
    else: pagination+='<a href="../index.html"><small>返回</small><strong>手冊首頁</strong></a>'
    if nxt:pagination+=f'<a href="{nxt["slug"]}.html"><small>下一章</small><strong>{escape(nxt["short"])}</strong></a>'
    else:pagination+='<a href="../index.html#roadmap"><small>繼續探索</small><strong>完整學習目錄</strong></a>'
    pagination+='</nav>'
    crumb={'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':SITE,'item':BASE+'/'},{'@type':'ListItem','position':2,'name':c['title'],'item':BASE+'/chapters/'+c['slug']+'.html'}]}
    html=head(c['title'],c['description'],'/chapters/'+c['slug']+'.html',True,c.get('published',PUBLISHED))+f'''<body data-prefix="../" data-page="{c['slug']}">{header('../','../en/chapters/'+c['slug']+'.html')}<div class="layout">{sidebar('../',c['slug'])}<main id="main"><div class="chapter-hero"><nav class="breadcrumbs" aria-label="麵包屑"><a href="../index.html">手冊首頁</a><span>／</span><span>{c['group']}</span></nav><h1>{c['title']}</h1><p>{c['description']}</p><div class="chapter-meta"><span class="version-badge">手冊 {VERSION}</span><span>OpenCTI 7.261124.0</span><span>約 {minutes} 分鐘</span><time datetime="{DATE}">{DATE}</time></div></div><div class="reading-layout"><article>{body}{related(c,CHAPTERS)}{chapter_completion(c["slug"])}{pagination}</article><aside class="on-this-page chapter-toc" aria-label="本章目錄"><span class="nav-label">本章閱讀路線</span>{toc}<div class="reading-progress"><span>本章閱讀進度</span><strong id="progress-text">0%</strong><div><span id="progress-bar"></span></div></div></aside></div>{footer('../')}</main></div>{search_dialog()}<script type="application/ld+json">{json.dumps(crumb,ensure_ascii=False)}</script></body></html>'''
    (ROOT/'chapters'/f'{c["slug"]}.html').write_text(html)
    search.append(search_entry(c,body))
def home_hero(lang='zh-Hant'):
    en = lang == 'en'
    source = ROOT / ('content/en' if en else 'content') / 'home-hero.html'
    illustration = (ROOT / 'content/hero-network.svg').read_text()
    graph = ('../' if en else '') + 'assets/screenshots/opencti-graph.jpg'
    description = ('OpenCTI lab graph. Demo Intrusion Set uses Demo Malware. The domain login.example has no recorded relationship.'
                   if en else 'OpenCTI 實測關係圖。Demo Intrusion Set 使用 Demo Malware，網域 login.example 沒有已知關係。')
    caption = '3 entities, 1 relationship' if en else '3 個實體，1 條關係'
    expand = 'View original' if en else '放大原圖'
    pause, play = ('Pause animation', 'Play animation') if en else ('暫停動畫', '播放動畫')
    network = f"""<figure class="hero-art">
      <a class="screenshot-link map-view" href="{graph}" target="_blank" rel="noopener">
        <span class="map-scene">
          <img src="{graph}" width="1280" height="720" fetchpriority="high" alt="{description}">
          {illustration}
        </span>
        <span class="map-expand" title="{expand}">
          <svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5"/></svg>
          <span>{expand}</span>
        </span>
      </a>
      <figcaption>
        <strong>{caption}</strong>
        <button type="button" class="map-motion" hidden>
          <span class="map-pause" title="{pause}"><span>{pause}</span></span>
          <span class="map-play" title="{play}"><span>{play}</span></span>
        </button>
      </figcaption>
    </figure>"""
    return source.read_text().replace('{{network}}', network)


hero=home_hero()
catalogue=''.join(f'<a class="chapter-card" data-read-slug="{c["slug"]}" href="chapters/{c["slug"]}.html"><span class="section-kicker">{c["group"]}</span><h3>{escape(c["short"])}</h3><p>{escape(c["description"])}</p><span class="card-read">閱讀本章</span><small class="chapter-read-marker" data-read-marker hidden>✓ 已讀</small></a>' for c in CHAPTERS)
home=f'''<section class="home-intro" id="intro"><div class="section-kicker">從第一個問題開始</div><h2>不只是把平台跑起來。<br>是讓每一條線索，都有可以追溯的來處。</h2><p>面對一份報告、一長串網域或一次突如其來的告警，我們常常缺的不是更多資料，而是能把它們說清楚的脈絡。這份手冊把觀念、操作、驗證與排錯連成一條路，陪你從第一次接觸 OpenCTI，走到能夠交付一份有依據的情資。</p><div class="learning-paths"><a href="play/"><strong>休息一下，走進情資森林</strong><span>在橫向冒險中收集線索、連結證據，練習 OpenCTI 的分析思考。</span></a><a href="chapters/20-official-map.html"><strong>我想查某個官方功能</strong><span>159 個文件入口，直達中文說明與官方原文。</span></a><a href="chapters/00-introduction.html"><strong>我剛開始接觸情資</strong><span>從資料、證據與關係，建立基本觀念。</span></a><a href="chapters/11-troubleshooting.html"><strong>我的環境遇到了問題</strong><span>從症狀出發，逐層找到可以驗證的原因。</span></a></div></section><section class="home-catalogue" id="roadmap"><div class="section-kicker">一份可以循序讀，也可以隨時查的手冊</div><h2>從理解，到能獨立完成一次分析。</h2><p>{len(CHAPTERS)} 篇教學與驗證紀錄，依問題選擇入口。操作練習使用虛構案例；公開情資章另以 CISA 與 MITRE 官方資料實際串接，分別標示來源與實測範圍。</p><div class="chapter-grid">{catalogue}</div></section>'''
home=feature()+topic_example()+home.replace('<section class="home-catalogue"', learning_paths(CHAPTERS)+achievements_home(CHAPTERS)+(ROOT/'content/home-showcase.html').read_text().replace('{{screenshot-count}}',str(len(json.loads((ROOT/'assets/screenshots/manifest.json').read_text())['images'])))+'<section class="home-catalogue"')
(ROOT/'index.html').write_text(head('OpenCTI 繁體中文教學｜Docker 部署、STIX 2.1 與 MITRE ATT&CK®',f'{len(CHAPTERS)} 篇 OpenCTI 繁體中文教學，從 Docker 一鍵部署到 STIX 2.1 與 MITRE ATT&CK® 分析。跟著社群版實測截圖串接 CISA KEV 與 FIRST EPSS，練習漏洞研判、修補排序與排錯。','/')+f'<body data-prefix="" data-page="home">{header("")}<div class="layout">{sidebar("")}<main id="main">{hero}<div class="intro-strip"><span class="strip-mark">{len(CHAPTERS)} 篇教學 · 從觀念到實戰</span><span>手冊 {VERSION} ／ OpenCTI 7.261124.0</span><a href="chapters/13-verification.html">查看版本與驗證</a></div>{home}{footer("")}</main></div>{search_dialog()}</body></html>')
(ROOT/'assets/search-index.json').write_text(json.dumps(search,ensure_ascii=False,separators=(',',':')))
# Policy pages share navigation and language pairs without becoming learning chapters.
for slug,title,description in [('privacy','隱私權政策','本站的瀏覽器學習紀錄、進度備份、搜尋及託管服務資料處理說明。'),('terms','使用與授權聲明','獨立教學定位、實測範圍、MIT 程式碼與 CC BY 4.0 原創文章授權。')]:
    body=(ROOT/'content'/f'{slug}.html').read_text()
    html=head(title,description,'/'+slug+'.html',policy=True)+f'<body data-prefix="" data-page="{slug}">{header("","en/"+slug+".html")}<div class="layout">{sidebar("")}<main id="main"><div class="chapter-hero"><h1>{title}</h1><p>{description}</p><time datetime="{DATE}">更新 {DATE}</time></div><div class="reading-layout policy-layout"><article>{body}</article></div>{footer("")}</main></div>{search_dialog()}</body></html>'
    (ROOT/f'{slug}.html').write_text(html)
from build_en import build_english
build_english(globals())
from build_game import build_game
build_game(ROOT,BASE,VERSION,DATE)
urls=[BASE+'/']+[BASE+'/chapters/'+c['slug']+'.html' for c in CHAPTERS]+[BASE+'/privacy.html',BASE+'/terms.html',BASE+'/play/']
urls += [u.replace(BASE+'/',BASE+'/en/',1) for u in list(urls)]
(ROOT/'sitemap.xml').write_text(sitemap(urls,BASE,DATE))
(ROOT/'robots.txt').write_text(f'User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /scripts/\nDisallow: /verification/\nSitemap: {BASE}/sitemap.xml\n')
print(f'Built {len(CHAPTERS)} chapters + home, sitemap and search index; version {VERSION}')
