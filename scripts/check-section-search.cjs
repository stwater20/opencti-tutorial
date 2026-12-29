'use strict';
// Run after scripts/build.py. Exercise the same search code and indexes the browser receives.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function el(tag) {
  return {
    tag, children: [], events: {},
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren() { this.children = []; },
    addEventListener(name, listener) { this.events[name] = listener; },
    set innerHTML(_) { throw new Error('Search content must be inserted as text'); },
  };
}
for (const language of ['', 'en']) {
  const root = path.join(__dirname, '..', language);
  const read = file => fs.readFileSync(path.join(root, file), 'utf8');
  const app = read('assets/app.js');
  const source = app.slice(app.indexOf("const dialog = document.getElementById('search-dialog')"),
    app.indexOf("document.querySelectorAll('.terminal:not([data-output])')"));
  const elements = {};
  const document = {
    body: {dataset: {prefix: '../'}},
    createElement: el, querySelector: el, addEventListener() {},
    getElementById(id) { return elements[id] ||= el(id); },
  };
  const chapters = JSON.parse(read('assets/search-index.json'));
  const context = {document, chapters};
  vm.runInNewContext(source + '\nsearchIndex = prepareSearch(chapters); this.rows = searchIndex;', context);

  for (const chapter of chapters) {
    assert.ok(chapter.sections.length > 0, chapter.url);
    assert.equal(chapter.sections.length, chapter.text.split('\n').length, chapter.url);
    const page = read(chapter.url);
    for (const {id, title} of chapter.sections) {
      assert.ok(title && id && page.includes('id="' + id + '"'), chapter.url + '#' + id);
    }
  }
  const match = query => context.searchMatches(context.rows, context.searchTerms(query));
  assert.equal(match('Docker')[0].id, 'docker-quickstart');
  assert.equal(match('MITRE-ATTACK')[0].id, 'attack-matrix');
  assert.equal(match('ＳＴＩＸ２.１')[0].id, 'stix-bundle');
  assert.equal(match('docker compose ps')[0].id, 'pull-and-start');
  assert.equal(match('Cannot connect to the Docker daemon')[0].id, 'troubleshooting-map');
  assert.ok(match('CISA KEV').some(row => row.id === 'osint-cisa-connect'));
  assert.ok(match('FIRST EPSS').some(row => row.id === 'enrichment-epss'));
  assert.ok(match('T0836').some(row => row.id === 'attack-walkthrough'));
  assert.ok(match('T1660 M1011').some(row => row.id === 'mobile-readback'));
  assert.ok(match('T1521.002').some(row => row.id === 'mobile-troubleshooting'));
  assert.ok(match('ATT&CK Mobile').some(row => row.id === 'source-picker'));
  if (!language) assert.equal(match('Docker安裝')[0].id, 'docker-quickstart');
  const topics = match('');
  assert.ok(topics.length >= 5 && topics.every(row => row.url.includes('#')));
  if (chapters.some(ch => ch.url.includes('25-vulnerability-triage'))) {
    assert.ok(topics.some(row => row.id === 'triage-workbench'));
  }
  assert.equal(match('unknown_phrase_8675309').length, 0);
  assert.equal(context.prepareSearch([{url: 'https://invalid.example/', text: ''}]).length, 0);
  const old = context.prepareSearch([{url: 'chapters/test.html', text: 'old index', title: 'Test'}]);
  assert.equal(context.searchMatches(old, ['old'])[0].url, 'chapters/test.html');
  const input = elements['search-input'];
  const results = elements['search-results'];
  input.value = 'Cannot connect to the Docker daemon';
  input.events.input();
  const first = results.children[0].children[0];
  assert.equal(first.href, '../chapters/11-troubleshooting.html#troubleshooting-map');
  assert.match(first.children[2].children[1].textContent, /^Cannot connect to the Docker daemon$/i);
  input.value = '<script>nonexistent</script>';
  input.events.input();
  assert.equal(results.children.length, 0);
  assert.match(elements['search-status'].textContent, language ? /No matching/ : /找不到/);
  console.log('PASS', language || 'zh-Hant', context.rows.length, 'sections, deep links, rankings, excerpts, cache fallback');
}
