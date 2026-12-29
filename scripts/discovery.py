"""Curated chapter previews and cross-links. All image data comes from the lab manifest."""
from pathlib import Path
import json
from html import escape

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {i['file']: i for i in json.loads((ROOT / 'assets/screenshots/manifest.json').read_text())['images']}
# Each tuple selects a closely related lab screen and two sections to visit next.
CHAPTERS = {
    '00': ('opencti-graph.jpg', '04:model-objects', '02:docker-quickstart'),
    '01': ('opencti-integrations.jpg', '02:inspect-config', '11:troubleshooting-dependencies'),
    '02': ('opencti-home.jpg', '03:check-http', '11:troubleshooting-map'),
    '03': ('opencti-home.jpg', '05:first-report', '09:security-rbac'),
    '04': ('opencti-graph.jpg', '23:stix-bundle', '05:first-relationship'),
    '05': ('opencti-report.jpg', '14:exploration-search', '23:stix-relationships'),
    '06': ('opencti-integrations.jpg', '21:osint-cisa-connect', '22:enrichment-epss'),
    '07': ('opencti-investigation.jpg', '24:attack-walkthrough', '12:capstone-delivery'),
    '08': ('opencti-import-works.jpg', '06:connector-check', '25:triage-workbench'),
    '09': ('admin-report.jpg', '18:administration-segregation', '22:enrichment-access'),
    '10': ('opencti-integrations.jpg', '13:snapshot-proof', '19:advanced-health'),
    '11': ('json-feed-recovery.jpg', '02:docker-reproduce', '22:enrichment-troubleshooting'),
    '12': ('opencti-ics-relationship.jpg', '24:attack-stix', '25:triage-handoff'),
    '13': ('opencti-import-works.jpg', '02:docker-reproduce', '21:source-operations'),
    '14': ('opencti-search.jpg', '05:first-review', '07:analysis-pivot'),
    '15': ('opencti-dashboard.jpg', '21:osint-dashboard', '25:triage-handoff'),
    '16': ('opencti-csv-mapper.jpg', '23:stix-import', '11:troubleshooting-ingestion'),
    '17': ('inference-explanation.jpg', '04:model-observable-indicator', '09:security-markings'),
    '18': ('admin-report.jpg', '09:security-rbac', '15:workspace-notifications'),
    '19': ('opencti-integrations.jpg', '01:service-map', '10:operations-upgrade'),
    '20': ('opencti-home.jpg', '13:verification-status', '19:advanced-reference'),
    '21': ('cisa-kev-vulnerability.jpg', '26:mobile-connect', '25:triage-evidence'),
    '22': ('opencti-epss-enrichment.png', '21:osint-cisa-verify', '25:triage-workbench'),
    '23': ('opencti-export.jpg', '05:first-relationship', '16:ingestion-taxii'),
    '24': ('opencti-ics-evidence.jpg', '21:mitre-expanded', '26:mobile-readback'),
    '25': ('opencti-epss-enrichment.png', '21:osint-cisa-connect', '22:enrichment-epss'),
    '26': ('mobile-relation.jpg', '21:source-picker', '24:attack-matrix'),
}
ALT = {
    'mobile-relation.jpg': 'M1011 User Guidance mitigates Phishing in ATT&CK Mobile',
    'opencti-graph.jpg': 'Report knowledge graph',
    'opencti-integrations.jpg': 'Connector status and integrations',
    'opencti-home.jpg': 'Home view after sign-in',
    'opencti-report.jpg': 'Report overview',
    'opencti-investigation.jpg': 'Saved investigation',
    'opencti-import-works.jpg': 'Import job history',
    'admin-report.jpg': 'Administration test report',
    'json-feed-recovery.jpg': 'JSON feed recovery',
    'opencti-ics-relationship.jpg': 'Stuxnet and its ICS technique',
    'opencti-search.jpg': 'Global search results',
    'opencti-dashboard.jpg': 'Reports dashboard',
    'opencti-csv-mapper.jpg': 'CSV Mapper field mapping',
    'inference-explanation.jpg': 'Explanation of an inferred relationship',
    'cisa-kev-vulnerability.jpg': 'Vulnerability with the CISA KEV flag',
    'opencti-epss-enrichment.png': 'CVE-2021-44228 with FIRST EPSS and CISA KEV',
    'opencti-export.jpg': 'Report export files',
    'opencti-ics-evidence.jpg': 'Evidence for the ICS technique mapping',
}


def preview(path, lang):
    slug = Path(path).stem
    name = CHAPTERS[slug[:2]][0] if '/chapters/' in path else 'opencti-graph.jpg'
    meta = IMAGES[name]
    alt = 'OpenCTI lab · ' + ALT[name] if lang == 'en' else 'OpenCTI 實測畫面 · ' + meta['title']
    return name, meta['width'], meta['height'], escape(alt, quote=True)


def related(chapter, chapters, en=False):
    _, *links = CHAPTERS[chapter['slug'][:2]]
    by_number = {c['slug'][:2]: c for c in chapters}
    label = 'Related exercises' if en else '延伸練習'
    content = []
    for link in links:
        code, anchor = link.split(':')
        target = by_number[code]
        content.append(f'<a href="{target["slug"]}.html#{anchor}">{escape(target["short"])}<span aria-hidden="true">↗</span></a>')
    return f'<nav class="related-exercises" aria-label="{label}"><strong>{label}</strong>{"".join(content)}</nav>'


def sitemap(urls, base, date):
    """Index only screenshots actually embedded on a page, once per page."""
    import re
    from xml.etree import ElementTree as xml
    root = xml.Element('urlset', {'xmlns': 'http://www.sitemaps.org/schemas/sitemap/0.9',
                                 'xmlns:image': 'http://www.google.com/schemas/sitemap-image/1.1'})
    for url in urls:
        entry = xml.SubElement(root, 'url')
        xml.SubElement(entry, 'loc').text = url
        xml.SubElement(entry, 'lastmod').text = date
        path = ROOT / url.removeprefix(base + '/')
        if path.is_dir():
            path = path / 'index.html'
        screenshots = re.findall(r'<img\b[^>]*\bsrc="(?:\.\./)*assets/screenshots/([^"/]+)"', path.read_text())
        for image in dict.fromkeys(screenshots):
            if image not in IMAGES:
                raise ValueError(f'Unverified image: {image}')
            picture = xml.SubElement(entry, 'image:image')
            xml.SubElement(picture, 'image:loc').text = base + '/assets/screenshots/' + image
    xml.indent(root)
    return xml.tostring(root, encoding='unicode', xml_declaration=True) + '\n'
