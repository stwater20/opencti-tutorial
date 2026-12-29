'use strict';
// Render both language variants without requiring a site build, browser or network.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const js = readFileSync(path.join(root, 'assets/source-picker.js'), 'utf8');
const script = new vm.Script(js, { filename: 'source-picker.js' });
const keys = ['kev', 'epss', 'enterprise', 'mobile', 'ics', 'capec', 'dns'];

function select(markup, attribute) {
  const body = markup.match(new RegExp('<select ' + attribute + '[^>]*>(.*?)</select>'))[1];
  const options = [...body.matchAll(/<option value="([^"]*)">/g)].map(([, value]) => ({ value }));
  return {
    options,
    addEventListener(event, callback) { assert.equal(event, 'change'); this.update = callback; },
    choose(value) {
      assert.ok(!this.disabled && this.options.some(opt => opt.value === value && !opt.disabled));
      this.value = value;
      this.update();
    },
  };
}

for (const lang of ['zh-Hant', 'en']) {
  const html = execFileSync('python3', ['-B', '-c',
    'import sys; from scripts.source_picker import source_picker; print(source_picker(sys.argv[1]))', lang,
  ], { cwd: root, encoding: 'utf8' });
  // The full reading experience must remain available if the script is blocked.
  assert.match(html, /^<section id="source-picker">/);
  assert.match(html, /class="source-choices" hidden/);
  assert.equal((html.match(/<dt>/g) || []).length, 3 * keys.length);
  assert.equal((html.match(/href="https:\/\//g) || []).length, keys.length);
  assert.match(html, /26-mobile-attack\.html#mobile-connect/);
  assert.match(html, /M1011 User Guidance .*mitigates .*T1660 Phishing/);
  if (lang === 'en') assert.doesNotMatch(html, /\p{Script=Han}/u);
  const readChapter = file => readFileSync(path.join(root, 'content', lang === 'en' ? 'en' : '', file), 'utf8');
  const guides = [...html.matchAll(/href="([^"#]*)#([^"]+)"/g)];
  assert.equal(guides.length, keys.length);
  for (const [, file, id] of guides) {
    const target = readChapter(file || '21-open-source-intelligence.html')
      .replace(/\{\{include:([\w.-]+)\}\}/g, (_, fragment) => readChapter(fragment));
    assert.ok(target.includes(`id="${id}"`), `Missing ${lang} guide: ${file}#${id}`);
  }

  const cards = [...html.matchAll(/data-source="(\w+)"[^>]*>[\s\S]*?<h3 id="source-(\w+)">([^<]+)<\/h3>/g)]
    .map(([, key, id, textContent]) => {
      assert.equal(id, key);
      return { dataset: { source: key }, querySelector(tag) { assert.equal(tag, 'h3'); return { textContent }; } };
    });
  assert.deepEqual(cards.map(card => card.dataset.source), keys);
  const question = select(html, 'data-question');
  const compare = select(html, 'data-compare');
  const choices = { hidden: true };
  const status = {};
  const results = {
    children: cards,
    replaceChildren(...nodes) { this.children = nodes; },
    classList: { toggle(name, single) { assert.equal(name, 'single'); this.single = single; } },
  };
  const controls = {
    '.source-choices': choices, '[data-question]': question, '[data-compare]': compare,
    '.source-results': results, '.source-status': status,
  };
  script.runInNewContext({ document: {
    getElementById(id) {
      assert.equal(id, 'source-picker');
      return { querySelector(selector) { return controls[selector]; } };
    },
  } });
  function expect(...order) {
    assert.deepEqual(results.children.map(card => card.dataset.source), order);
    assert.equal(results.classList.single, order.length === 1);
    assert.equal(status.textContent, results.children.map(card => card.querySelector('h3').textContent).join(' · '));
  }
  assert.equal(choices.hidden, false);
  expect('kev', 'epss');
  question.choose('epss');
  expect('epss', 'kev');
  for (const key of keys) {
    question.choose('all');
    expect(...keys);
    assert.equal(compare.disabled, true);
    question.choose(key);
    expect(key);
    assert.deepEqual(compare.options.filter(opt => opt.disabled).map(opt => opt.value), [key]);
    for (const other of keys) {
      if (other === key) continue;
      compare.choose(other);
      expect(key, other);
    }
    compare.choose('');
    expect(key);
  }
}
console.log('Source picker passed in zh-Hant and en: static guides, single source, ordered pairs, swaps and full list.');
