// Generated English edition. Edit assets/app.js and scripts/i18n-js.json.
'use strict';
const illustration = document.querySelector('.hero-art');
const motion = illustration?.querySelector('.map-motion');
if (motion) {
  motion.addEventListener('click', () => illustration.classList.toggle('is-paused'));
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      illustration.classList.toggle('is-away', !entry.isIntersecting);
    }).observe(illustration);
  }
  motion.hidden = false;
  illustration.classList.add('is-ready');
}
const menuButton = document.querySelector('.menu-toggle');
const sidebar = document.querySelector('.sidebar');
// Keep the drawer below the actual header when labels wrap or text is enlarged.
const header = document.querySelector('.header');
function syncHeaderOffset() {
  document.documentElement.style.setProperty('--header-offset', `${Math.ceil(header.getBoundingClientRect().height)}px`);
}
syncHeaderOffset();
if ('ResizeObserver' in window) new ResizeObserver(syncHeaderOffset).observe(header);
else window.addEventListener('resize', syncHeaderOffset);
function closeMenu() { sidebar.classList.remove('open'); menuButton.setAttribute('aria-expanded', 'false'); }
menuButton.addEventListener('click', () => { const open = sidebar.classList.toggle('open'); menuButton.setAttribute('aria-expanded', String(open)); });
sidebar.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
document.addEventListener('click', event => { if (!sidebar.contains(event.target) && !menuButton.contains(event.target)) closeMenu(); });
document.addEventListener('keydown', event => { if (event.key === 'Escape' && sidebar.classList.contains('open')) { closeMenu(); menuButton.focus(); } });
const nodeDetails = {
  report: ['Reports: preserve the source of the evidence first.', 'Record the report source, publication date and original link. A report can contain several objects, but appearing together does not prove a relationship between every pair.'],
  actor: ['Intrusion sets: do not rush to name an attacker.', 'This fictional collection helps you practice grouping activity with shared characteristics. Attributing it to a real organization requires more evidence. Similar names or shared tools alone do not establish identity.'],
  malware: ['Malware: different actors can use the same tool.', 'The uses relationship is an assumption in this practice scenario. Before creating a real relationship, find support in the original report and retain its applicable time and confidence rationale. A tool name alone does not identify an attacker.'],
  domain: ['Domains: seeing an observation does not justify blocking it.', 'login.example is a reserved example domain, not a real threat indicator. Check the observation time, source and context before deciding to create an indicator, query internal records or ask an analyst to review it.']
};
document.querySelectorAll('[data-node]').forEach(button => button.addEventListener('click', () => {
  document.querySelectorAll('[data-node]').forEach(node => { node.classList.toggle('selected', node === button); node.setAttribute('aria-pressed', String(node === button)); });
  const [title, description] = nodeDetails[button.dataset.node];
  document.getElementById('node-title').textContent = title;
  document.getElementById('node-description').textContent = description;
}));
const sections = [...document.querySelectorAll('.article-section')];
const tocLinks = [...document.querySelectorAll('.chapter-toc > a')];
let scrollPending = false;
function updateReading() {
  scrollPending = false;
  const article = document.querySelector('article');
  if (!article) return;
  const readingLine = header.getBoundingClientRect().bottom + 80;
  const active = [...sections].reverse().find(section => !section.hidden && section.getBoundingClientRect().top < readingLine) || sections[0];
  tocLinks.forEach(link => { const current = active && link.hash === '#' + active.id; link.classList.toggle('active', current); if (current) link.setAttribute('aria-current', 'location'); else link.removeAttribute('aria-current'); });
  const start = article.getBoundingClientRect().top + window.scrollY;
  const end = start + article.offsetHeight - window.innerHeight;
  const progress = Math.round(Math.max(0, Math.min(1, (window.scrollY - start) / Math.max(1, end - start))) * 100);
  const progressText = document.getElementById('progress-text');
  if (progressText) { progressText.textContent = progress + '%'; document.getElementById('progress-bar').style.width = progress + '%'; }
}
window.addEventListener('scroll', () => { if (!scrollPending) { scrollPending = true; requestAnimationFrame(updateReading); } }, { passive: true });
window.addEventListener('resize', updateReading);
updateReading();
const dialog = document.getElementById('search-dialog');
const input = document.getElementById('search-input');
const results = document.getElementById('search-results');
const status = document.getElementById('search-status');
const prefix = document.body.dataset.prefix || '';
const indexVersion = document.currentScript?.src.split('?')[1] || '';
let searchIndex = null;
let loading = false;
async function loadSearch() {
  if (searchIndex || loading) return;
  loading = true; status.textContent = 'Loading the chapter index…';
  try {
    const response = await fetch(prefix + 'assets/search-index.json' + (indexVersion ? '?' + indexVersion : ''));
    if (!response.ok) throw new Error('Index unavailable');
    searchIndex = prepareSearch(await response.json());
    search();
  } catch {
    status.textContent = 'Search could not load. Use the chapter list, or close search and try again.';
  } finally { loading = false; }
}
const searchTopics = ['docker-quickstart', 'source-picker', 'mobile-practice', 'triage-workbench', 'osint-cisa-connect', 'stix-bundle', 'attack-walkthrough', 'troubleshooting-map'];
function prepareSearch(chapters) {
  return chapters.flatMap(chapter => {
    if (!/^chapters\/[a-z0-9-]+\.html$/.test(chapter.url)) return [];
    const lines = chapter.text.split('\n');
    // A cached pre-section index can still open the chapter.
    const entries = chapter.sections?.length ? chapter.sections : [{ id: '', title: '' }];
    return entries.map(({id, title}, i) => {
      const text = lines[i] || '';
      const body = text.startsWith(title) ? text.slice(title.length).trim() : text;
      return {
        url: chapter.url + (id ? '#' + encodeURIComponent(id) : ''), id,
        chapter: chapter.title, title, body, first: i === 0,
        parent: chapter.title.toLowerCase(), heading: title.toLowerCase(), content: body.toLowerCase()
      };
    });
  });
}
function searchTerms(value) {
  const query = value.trim().normalize('NFKC').toLowerCase()
    .replace(/\bmitre[\s-]*att(?:a|&)ck\b/g, 'mitre att&ck')
    .replace(/\bstix(?=2\.1\b)/g, 'stix ')
    .replace(/(\p{Script=Han})(?=[a-z0-9])|([a-z0-9])(?=\p{Script=Han})/gu, '$1$2 ');
  return [...new Set(query.split(/\s+/).filter(Boolean))];
}
function searchMatches(index, terms) {
  if (!terms.length) {
    const suggestions = searchTopics.map(id => index.find(row => row.id === id)).filter(Boolean);
    return suggestions.length ? suggestions : index.filter(row => row.first);
  }
  const phrase = terms.join(' ');
  const matches = [];
  for (const row of index) {
    let score = 0;
    let local = false;
    for (const term of terms) {
      const inHeading = row.heading.includes(term);
      const inChapter = row.parent.includes(term);
      const inBody = row.content.includes(term);
      if (!inHeading && !inChapter && !inBody) { score = 0; break; }
      local ||= inHeading || inBody;
      score += (inHeading ? 8 : 0) + (inChapter ? 3 : 0) + (inBody ? 1 : 0);
    }
    if (!score || (!local && !row.first)) continue;
    // Prefer a literal error message or CLI command over scattered short tokens.
    if (row.heading.includes(phrase)) score += terms.length > 2 ? 25 : 10;
    if (row.content.includes(phrase)) score += terms.length > 2 ? 23 : 8;
    if (row.first && terms.every(term => row.parent.includes(term))) {
      score += 16;
      if (row.parent.startsWith(phrase)) score += 12;
    }
    if (searchTopics.includes(row.id)) score += 2;
    matches.push({ row, score });
  }
  return matches.sort((a, b) => b.score - a.score).map(hit => hit.row);
}
function searchExcerpt(row, terms) {
  const excerpt = document.createElement('small');
  const phrase = terms.join(' ');
  const match = row.content.includes(phrase) ? phrase : terms.find(term => row.content.includes(term));
  if (!match) {
    excerpt.textContent = row.body.slice(0, 105) + (row.body.length > 105 ? '…' : '');
    return excerpt;
  }
  const at = row.content.indexOf(match);
  const start = Math.max(0, at - 30);
  const end = Math.min(row.body.length, at + match.length + 78);
  // Mark a full error message as one span, or one occurrence of each nearby keyword.
  const visible = row.content.slice(start, end);
  const hits = (match === phrase ? [phrase] : terms)
    .map(term => ({pos: visible.indexOf(term), length: term.length}))
    .filter(hit => hit.pos !== -1)
    .sort((a, b) => a.pos - b.pos || b.length - a.length);
  let cursor = start;
  for (const {pos, length} of hits) {
    if (start + pos < cursor) continue;
    const highlight = document.createElement('mark');
    highlight.textContent = row.body.slice(start + pos, start + pos + length);
    excerpt.append((cursor === start && start ? '…' : '') + row.body.slice(cursor, start + pos), highlight);
    cursor = start + pos + length;
  }
  excerpt.append(row.body.slice(cursor, end) + (end < row.body.length ? '…' : ''));
  return excerpt;
}
function search() {
  if (!searchIndex) return;
  const terms = searchTerms(input.value);
  const matches = searchMatches(searchIndex, terms);
  results.replaceChildren();
  results.scrollTop = 0;
  status.textContent = !terms.length ? 'Select a suggested topic to go straight to that section.'
    : matches.length ? `Matching sections (${matches.length})` : 'No matching sections. Try a shorter error message or separate keywords with spaces.';
  for (const row of matches) {
    const li = document.createElement('li');
    const link = document.createElement('a');
    const title = document.createElement('strong');
    link.href = prefix + row.url;
    if (row.title) {
      const chapter = document.createElement('span');
      chapter.textContent = row.chapter;
      link.append(chapter);
    }
    title.textContent = row.title || row.chapter;
    link.append(title);
    if (terms.length && row.body) link.append(searchExcerpt(row, terms));
    li.append(link);
    results.append(li);
  }
}
function openSearch() { closeMenu(); dialog.showModal(); if (searchIndex) search(); else loadSearch(); input.focus(); }
document.querySelector('.search-trigger').addEventListener('click', openSearch);
document.getElementById('close-search').addEventListener('click', () => dialog.close());
input.addEventListener('input', search);
dialog.addEventListener('keydown', event => {
  if (event.isComposing || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
  if (event.target === input && event.key === 'Enter') {
    results.querySelector('a')?.click();
    return;
  }
  if (!['ArrowUp', 'ArrowDown'].includes(event.key)) return;
  if (event.target !== input && !results.contains(event.target)) return;
  const links = [input, ...results.querySelectorAll('a')];
  if (links.length < 2) return;
  event.preventDefault();
  const offset = event.key === 'ArrowDown' ? 1 : -1;
  links[(links.indexOf(event.target) + offset + links.length) % links.length].focus();
});
results.addEventListener('click', event => {
  const link = event.target.closest('a');
  if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  if (link.pathname === location.pathname && link.hash) {
    const target = document.getElementById(decodeURIComponent(link.hash.slice(1)));
    if (target?.classList.contains('coverage-group') && coverageInput?.value) {
      coverageInput.value = '';
      coverageInput.dispatchEvent(new Event('input'));
    }
  }
  dialog.close();
});
dialog.addEventListener('click', event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } });
document.addEventListener('keydown', event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !document.querySelector('dialog[open]') && !event.target.closest('input,textarea,[contenteditable="true"]')) { event.preventDefault(); openSearch(); } });
document.querySelectorAll('.terminal:not([data-output])').forEach(terminal => {
  const code = terminal.querySelector('pre code');
  if (!code) return;
  const button = document.createElement('button'); button.type = 'button'; button.className = 'copy-code'; button.textContent = 'Copy'; button.setAttribute('aria-label', 'Copy this code block');
  const label = terminal.querySelector('.terminal-title,.terminal-label');
  if (label) label.append(button); else terminal.prepend(button);
  button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(code.textContent); button.textContent = 'Copied'; }
    catch { button.textContent = 'Select and copy manually'; }
    setTimeout(() => { button.textContent = 'Copy'; }, 2200);
  });
});

// Progressive enhancement: without JavaScript each screenshot still opens its original image.
const screenshotLinks = document.querySelectorAll('.screenshot-link');
if (screenshotLinks.length) {
  const viewer = document.createElement('dialog');
  viewer.className = 'image-viewer';
  viewer.setAttribute('aria-labelledby', 'image-viewer-title');
  viewer.setAttribute('aria-describedby', 'image-viewer-help');
  const heading = document.createElement('div'); heading.className = 'image-viewer-header';
  const title = document.createElement('h2'); title.id = 'image-viewer-title';
  const close = document.createElement('button'); close.type = 'button'; close.textContent = 'Close screenshot';
  const controls = document.createElement('div'); controls.className = 'image-viewer-controls';
  const zoom = document.createElement('button'); zoom.type = 'button'; zoom.textContent = 'Original size';
  zoom.setAttribute('aria-pressed', 'false');
  const original = document.createElement('a'); original.textContent = 'Open original';
  original.target = '_blank'; original.rel = 'noopener';
  original.setAttribute('aria-label', 'Open the original screenshot in a new tab');
  const help = document.createElement('p'); help.id = 'image-viewer-help';
  help.className = 'image-viewer-help'; help.setAttribute('aria-live', 'polite');
  const viewport = document.createElement('div'); viewport.className = 'image-viewer-viewport';
  viewport.tabIndex = 0; viewport.setAttribute('role', 'region');
  viewport.setAttribute('aria-label', 'Screenshot viewer; scroll to inspect enlarged details');
  const img = document.createElement('img'); img.decoding = 'async';
  let opener = null;
  function focusGraph() {
    // At native resolution, start on the uses edge instead of the navigation pane.
    if (!opener?.classList.contains('map-view') || !viewer.classList.contains('is-detail')) return;
    viewport.scrollLeft = img.clientWidth * (803 / 1280) - viewport.clientWidth / 2;
    viewport.scrollTop = img.clientHeight * (407 / 720) - viewport.clientHeight / 2;
  }
  function setImageDetail(detail) {
    viewer.classList.toggle('is-detail', detail);
    zoom.setAttribute('aria-pressed', String(detail));
    help.textContent = detail
      ? 'Showing the original size. Scroll in either direction for details, or open the original to use browser zoom.'
      : 'Showing the full screenshot. Select Original size to read interface text, or open the original in a new tab.';
  }
  img.addEventListener('load', () => {
    viewer.style.setProperty('--image-width', img.naturalWidth + 'px');
    focusGraph();
  });
  img.addEventListener('error', () => {
    help.textContent = 'The screenshot could not load. Use Open original, or close the viewer and try again.';
  });
  heading.append(title, close); controls.append(zoom, original);
  viewport.append(img); viewer.append(heading, controls, help, viewport); document.body.append(viewer);
  close.addEventListener('click', () => viewer.close());
  zoom.addEventListener('click', () => {
    setImageDetail(!viewer.classList.contains('is-detail'));
    focusGraph();
  });
  viewer.addEventListener('close', () => {
    if (opener && opener.isConnected) opener.focus({ preventScroll: true });
  });
  viewer.addEventListener('click', event => {
    if (event.target !== viewer) return;
    const rect = viewer.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) viewer.close();
  });
  screenshotLinks.forEach(link => {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      if (typeof viewer.showModal !== 'function') return;
      event.preventDefault();
      opener = link;
      const source = link.querySelector('img');
      img.alt = source ? source.alt : 'Actual OpenCTI interface screenshot';
      img.src = link.href; original.href = link.href;
      viewer.style.setProperty('--image-width', (source?.naturalWidth || source?.width || 1280) + 'px');
      title.textContent = link.closest('figure')?.querySelector('figcaption strong')?.textContent || img.alt;
      setImageDetail(window.matchMedia('(max-width: 720px)').matches);
      viewer.showModal(); viewport.scrollTop = 0; viewport.scrollLeft = 0; focusGraph(); close.focus();
    });
  });
}

// The official-document map remains complete and readable without JavaScript.
const coverageInput = document.getElementById('coverage-filter');
if (coverageInput) {
  const coverageStatus = document.getElementById('coverage-status');
  const coverageGroups = [...document.querySelectorAll('section.coverage-group')];
  const coverageRows = [...document.querySelectorAll('tr[data-coverage-row]')].map(row => ({
    row, text: row.textContent.toLocaleLowerCase()
  }));
  if (coverageStatus) {
    coverageStatus.setAttribute('role', 'status');
    coverageStatus.setAttribute('aria-live', 'polite');
  }
  function filterCoverage() {
    const terms = coverageInput.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visible = 0;
    coverageRows.forEach(({ row, text }) => {
      const match = terms.every(term => text.includes(term));
      row.hidden = !match;
      if (match) visible += 1;
    });
    coverageGroups.forEach(group => {
      group.hidden = ![...group.querySelectorAll('tr[data-coverage-row]')].some(row => !row.hidden);
    });
    tocLinks.forEach(link => {
      const target = document.getElementById(link.hash.slice(1));
      if (target?.classList.contains('coverage-group')) link.hidden = target.hidden;
    });
    if (coverageStatus) {
      coverageStatus.textContent = visible
        ? `Showing ${visible} of ${coverageRows.length} official entries. ${terms.length ? 'Clear the search to show all entries.' : 'Filter by topic, chapter or keyword.'}`
        : 'No official entries match. Try a shorter keyword or clear the search to show all entries.';
    }
    updateReading();
  }
  coverageInput.addEventListener('input', filterCoverage);
  filterCoverage();
}
