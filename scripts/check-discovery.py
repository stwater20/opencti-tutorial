#!/usr/bin/env python3
"""Check the public search signals against the compiled handbook and lab captures."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://octi-zh.sectools.tw/'
NS = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9',
      'i': 'http://www.google.com/schemas/sitemap-image/1.1'}
images = {BASE+'assets/screenshots/'+i['file']: i
          for i in json.loads((ROOT/'assets/screenshots/manifest.json').read_text())['images']}


class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.meta = {}
        self.images = set()
        self.canonical = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            self.meta[a.get('property', a.get('name'))] = a.get('content')
        elif tag == 'link' and a.get('rel') == 'canonical':
            self.canonical = a['href']
        elif tag == 'img' and 'assets/screenshots/' in a.get('src', ''):
            self.images.add(urljoin(self.url, a['src']))
            assert a.get('alt'), self.url


records = ET.parse(ROOT/'sitemap.xml').findall('s:url', NS)
seen, listed, previews, titles = set(), set(), set(), set()
for record in records:
    url = record.findtext('s:loc', namespaces=NS)
    assert url.startswith(BASE) and url not in seen, url
    seen.add(url)
    path = ROOT/url[len(BASE):]
    html = (path/'index.html' if path.is_dir() else path).read_text()
    page = Page(url)
    page.feed(html)
    assert page.canonical == page.meta['og:url'] == url, url
    assert page.meta['og:description'] == page.meta['description'], url
    title = page.meta['og:title']
    assert title and title not in titles, url
    titles.add(title)
    sitemap_images = [el.text for el in record.findall('i:image/i:loc', NS)]
    assert len(sitemap_images) == len(set(sitemap_images)) and set(sitemap_images) == page.images, url
    assert page.images <= images.keys(), url
    listed.update(page.images)
    if url.endswith('/play/'):
        continue
    share = page.meta['og:image']
    assert share == page.meta['twitter:image'] and share in images, url
    for key in ('width', 'height'):
        assert int(page.meta['og:image:'+key]) == images[share][key], url
    assert page.meta['og:image:alt'] == page.meta['twitter:image:alt'] != '', url
    schema = json.loads(re.search(r'<script type="application/ld\+json">(.+?)</script>', html).group(1))
    assert schema['image'] == share and schema['url'] == url, url
    assert schema['headline'] == title, url
    if url.endswith(('21-open-source-intelligence.html','26-mobile-attack.html')):
        section = 'source-picker' if '21-open-' in url else 'mobile-practice'
        part = schema['hasPart']
        assert part['url'] == url+'#'+section and f'id="{section}"' in html, url
        assert part['inLanguage'] == schema['inLanguage'] and part['isAccessibleForFree'] is True, url
        assert not any(tag in html for tag in ('{{mobile-', '{{evidence:')), url
    if '/chapters/' in url:
        previews.add(share)
        assert schema['mainEntityOfPage']['@id'] == url, url
        assert schema['dateModified'] == record.findtext('s:lastmod', namespaces=NS), url
        rail = html.split('<nav class="related-exercises"', 1)[1].split('</nav>', 1)[0]
        links = re.findall(r'href="([^"]+)"', rail)
        assert len(set(links)) == 2 and all('#' in link and not link.startswith(path.name) for link in links), url
assert len(previews) > 1 and listed
print(f'PASS discovery: {len(seen)} URLs, {len(listed)} distinct lab screenshots in sitemap, {len(previews)} chapter previews')
