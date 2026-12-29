'use strict';
// Run after scripts/build.py. The DOM and browser permissions below are simulated.
const assert = require('node:assert/strict');
const { Blob } = require('node:buffer');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { assess, en, zh } = require('../assets/triage.js');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const source = read('assets/triage.js');
const script = new vm.Script(source, { filename: require.resolve('../assets/triage.js') });
const reaches = ['external', 'internal', 'unknown'];
const matrix = {
  affected: { pending: ['urgent', 'plan', 'plan'], reported: 'verify', verified: 'review' },
  unknown: { pending: 'inventory', reported: 'inventory', verified: 'review' },
  clear: { pending: 'scope', reported: 'scope', verified: 'scope' },
};

function checkDecisions(text) {
  const seen = new Set();
  for (const [component, patches] of Object.entries(matrix)) {
    for (const [patch, expected] of Object.entries(patches)) {
      for (const [index, reach] of reaches.entries()) {
        const key = Array.isArray(expected) ? expected[index] : expected;
        const hints = [];
        if (key === 'inventory' && patch === 'reported') hints.push(text.evidence);
        if (key === 'review' && component === 'unknown') hints.push(text.history);
        if (['inventory', 'plan', 'verify'].includes(key) || (key === 'review' && reach === 'unknown')) {
          hints.push(text[reach]);
        }
        const state = { component, reach, patch };
        const result = assess(Object.freeze(state), text);
        assert.deepEqual(result, {
          key, title: text[key][0], reason: text[key][1], check: hints.join(' '),
        }, JSON.stringify(state));
        assert.ok(result.title && result.reason && hints.every(Boolean));
        seen.add(result.key);
      }
    }
  }
  assert.equal(seen.size, 6);
  const translations = Object.values(text).flat();
  for (const phrase of translations) assert.equal(/\p{Script=Han}/u.test(phrase), text === zh, phrase);
}

// Derive field names, labels and evidence from each edition's actual form.
function harness(lang) {
  const html = read((lang === 'en' ? 'en/' : '') + 'chapters/25-vulnerability-triage.html');
  assert.match(html, /data-triage hidden/);
  const nodes = {};
  function element(textContent = '') {
    return {
      textContent, dataset: {}, handlers: {},
      addEventListener(name, fn) { this.handlers[name] = fn; },
      click() { return this.handlers.click(); },
      setAttribute(name, value) { this[name] = value; },
      focus() { this.focused = true; },
      select() { this.selected = true; },
    };
  }
  const presets = [...html.matchAll(/<button[^>]+data-case="(\w+)"[^>]*>([^<]+)<\/button>/g)]
    .map(([, name, label]) => Object.assign(element(label), { dataset: { case: name } }));
  assert.deepEqual(presets.map(b => b.dataset.case), ['portal', 'report']);
  for (const [, name, legend] of html.matchAll(/<fieldset data-field="(\w+)"><legend>([^<]+)<\/legend>/g)) {
    nodes['[data-field="' + name + '"]'] = element();
    nodes['[data-field="' + name + '"] legend'] = element(legend);
  }
  const radio = (name, value) => 'input[name="' + name + '"][value="' + value + '"]';
  for (const [, name, value, label] of html.matchAll(/<input type="radio" name="(\w+)" value="(\w+)"[^>]*><span>([^<]+)<\/span>/g)) {
    nodes[radio(name, value)] = {
      value, nextElementSibling: element(label),
      set checked(on) { if (on) nodes['input[name="' + name + '"]:checked'] = this; },
    };
  }
  const stamp = html.match(/class="triage-source"><strong>CVE-2021-44228<\/strong><span>([^<]+)<\/span>/)[1];
  assert.match(stamp, /CISA KEV Yes \((目錄版本|catalog) 2026\.11\.27\) · FIRST EPSS 0\.99999 \(2026-12-03\)/);
  nodes['.triage-source span'] = element(stamp);
  for (const key of ['.triage-status', 'textarea', '[data-verdict]', '[data-reason]', '[data-check]',
    '[data-reset]', '[data-export="copy"]', '[data-export="file"]']) nodes[key] = element();
  const root = element(), out = {};
  root.hidden = true;
  root.querySelector = key => nodes[key];
  root.querySelectorAll = key => key === '[data-case]' ? presets : [];
  root.append = link => { out.link = link; };
  const document = {
    documentElement: { lang },
    querySelector: key => key === '[data-triage]' ? root : null,
    createElement(tag) {
      assert.equal(tag, 'a');
      return { click() { out.clicked = true; }, remove() { out.removed = true; } };
    },
  };
  const clipboard = { writeText(value) { out.copied = value; } };
  script.runInNewContext({
    document, navigator: { clipboard }, Blob,
    URL: {
      createObjectURL(blob) { out.blob = blob; return 'blob:exercise'; },
      revokeObjectURL(url) { out.revoked = url; },
    },
    setTimeout(fn) { out.release = fn; },
  });
  function choose(name, value) {
    nodes[radio(name, value)].checked = true;
    root.handlers.change();
  }
  return { root, nodes, presets, choose, out, stamp, clipboard };
}

async function checkUI(lang, text) {
  const { root, nodes, presets, choose, out, stamp, clipboard } = harness(lang);
  const [portal, report] = presets;
  const copy = () => nodes['[data-export="copy"]'].click();
  const status = nodes['.triage-status'], patch = nodes['[data-field="patch"]'];
  assert.equal(root.hidden, false);
  assert.equal(root.dataset.decision, 'urgent');
  assert.equal(nodes['[data-check]'].hidden, true);
  choose('reach', 'internal');
  assert.equal(root.dataset.decision, 'plan');
  assert.equal(nodes['[data-check]'].textContent, text.internal);
  report.click();
  assert.equal(portal['aria-pressed'], 'false');
  assert.equal(report['aria-pressed'], 'true');
  assert.equal(nodes['[data-verdict]'].textContent, text.inventory[0]);
  assert.equal(nodes['[data-reason]'].textContent, text.inventory[1]);
  assert.equal(nodes['[data-check]'].hidden, false);
  await copy();
  const original = out.copied;
  for (const line of [text.draft, report.textContent, 'CVE-2021-44228 · ' + stamp,
    text.inventory[0], text.inventory[1], text.evidence, text.unknown, text.finish]) assert.ok(original.includes(line), line);
  assert.equal(status.textContent, text.copied);
  choose('component', 'clear');
  assert.equal(status.textContent, '');
  assert.equal(patch.hidden, true);
  await copy();
  assert.ok(out.copied.includes(text.na));
  assert.ok(!out.copied.includes(nodes['input[name="patch"]:checked'].nextElementSibling.textContent));
  assert.ok(!out.copied.includes(text.evidence));
  nodes['[data-reset]'].click();
  assert.equal(patch.hidden, false);
  await copy();
  assert.equal(out.copied, original);
  nodes['[data-export="file"]'].click();
  assert.equal(out.link.download, 'CVE-2021-44228-report.txt');
  assert.equal(out.link.href, 'blob:exercise');
  assert.ok(out.clicked && out.removed);
  assert.equal(out.blob.type, 'text/plain;charset=utf-8');
  assert.equal(Buffer.from(await out.blob.arrayBuffer()).toString('utf8'), '\uFEFF' + original);
  out.release();
  assert.equal(out.revoked, out.link.href);
  assert.equal(status.textContent, text.download);
  clipboard.writeText = () => Promise.reject(new Error('Permission denied'));
  await copy();
  assert.equal(status.textContent, text.manual);
  assert.ok(nodes.textarea.focused && nodes.textarea.selected && !nodes.textarea.hidden);
  assert.equal(nodes.textarea.value, original);
  // Do not show stale success or error notifications if the reader moved on.
  for (const failed of [false, true]) {
    report.click();
    clipboard.writeText = () => failed ? Promise.reject(new Error('Denied')) : Promise.resolve();
    const pending = copy();
    portal.click();
    await pending;
    assert.equal(nodes.textarea.hidden, true);
    assert.equal(status.textContent, '');
    assert.equal(root.dataset.decision, 'urgent');
  }
  choose('patch', 'reported');
  assert.equal(root.dataset.decision, 'verify');
  choose('patch', 'verified');
  assert.equal(root.dataset.decision, 'review');
}

(async () => {
  script.runInNewContext({ document: { querySelector: () => null } });
  assert.deepEqual(Object.keys(en).sort(), Object.keys(zh).sort());
  for (const [lang, text] of [['zh-Hant', zh], ['en', en]]) {
    checkDecisions(text);
    await checkUI(lang, text);
    console.log('PASS', lang, '27 triage states, presets, reset, copy, fallback and text download (mock DOM)');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
