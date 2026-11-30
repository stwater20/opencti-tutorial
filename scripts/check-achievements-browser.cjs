'use strict';
// Executes the browser branch in Node's VM with small DOM/storage doubles.
// This does NOT test real layout, native dialog focus trapping, or browser events.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../assets/achievements.js'), 'utf8');
const chapters = JSON.parse(fs.readFileSync(path.join(__dirname, '../content/chapters.json'), 'utf8'))
  .map(c => ({ id: c.slug, title: c.short }));
const KEY = 'sectools.opencti.learning.v1';
const first = chapters[0].id, second = chapters[1].id;
const record = (read = [], practice = []) => JSON.stringify({ version: 1, read, practice });

function fixture(raw = null, fail = '') {
  const storage = new Map([['unrelated-key', 'preserve me']]);
  if (raw !== null) storage.set(KEY, raw);
  const events = {}, writes = [], removes = [];
  let focused = null;
  function element() {
    return {
      dataset: {}, attributes: {}, listeners: {}, textContent: '', disabled: true,
      checked: false, value: 0, classes: new Set(),
      addEventListener(type, handler) { this.listeners[type] = handler; },
      setAttribute(key, value) { this.attributes[key] = value; },
      getAttribute(key) { return this.attributes[key] ?? null; },
      focus() { focused = this; },
      get classList() { return { toggle: (name, enabled) => enabled ? this.classes.add(name) : this.classes.delete(name) }; },
    };
  }
  const nodes = Object.fromEntries([
    'reset-learning', 'reset-learning-dialog', 'cancel-reset-learning', 'confirm-reset-learning',
    'learning-count', 'learning-progress', 'learning-earned', 'learning-next', 'learning-next-label',
  ].map(id => [id, element()]));
  const dialog = nodes['reset-learning-dialog'];
  dialog.showModal = function () { this.open = true; };
  dialog.close = function () { this.open = false; this.listeners.close(); };
  const button = element(); button.dataset.completeChapter = first;
  const checkbox = element(); checkbox.dataset.practice = 'docker';
  const notice = element(), feedback = element(), count = element();
  const badges = ['first', 'five', 'ten', 'docker', 'sources', 'report'].map(key => {
    const card = element(), status = element(); card.dataset.badge = key;
    card.querySelector = selector => { assert.equal(selector, '[data-badge-status]'); return status; };
    return card;
  });
  const lists = {
    '[data-complete-chapter]': [button], '[data-practice]': [checkbox], '[data-badge]': badges,
    '[data-storage-notice]': [notice], '[data-learning-feedback]': [feedback], '[data-learning-count]': [count],
  };
  vm.runInNewContext(source, {
    document: {
      body: { dataset: { prefix: '' } },
      getElementById: id => id === 'learning-data' ? { textContent: JSON.stringify(chapters) } : nodes[id] || null,
      querySelectorAll: selector => { assert.ok(selector in lists, selector); return lists[selector]; },
    },
    window: { addEventListener: (type, handler) => { events[type] = handler; } },
    localStorage: {
      getItem(key) { if (fail === 'get') throw new Error('blocked'); return storage.get(key) ?? null; },
      setItem(key, value) { if (fail === 'set') throw new Error('quota'); writes.push(key); storage.set(key, value); },
      removeItem(key) { if (fail === 'remove') throw new Error('blocked'); removes.push(key); storage.delete(key); },
    },
  });
  return { storage, nodes, button, checkbox, notice, feedback, count, badges, writes, removes,
    focused: () => focused,
    check(selected) { checkbox.checked = selected; checkbox.listeners.change(); },
    clickChapter() { button.listeners.click(); },
    sync(key = KEY) { events.storage({ key }); },
    saved: () => JSON.parse(storage.get(KEY)),
  };
}

// Reading is deliberate, persists, survives reload, and can be revoked.
let t = fixture();
assert.equal(t.writes.length, 0);
assert.equal(t.button.getAttribute('aria-pressed'), 'false');
t.clickChapter();
assert.deepEqual(t.saved().read, [first]);
assert.equal(t.button.getAttribute('aria-pressed'), 'true');
assert.equal(t.nodes['learning-progress'].value, 1);
assert.equal(t.nodes['learning-next'].href, 'chapters/' + second + '.html');
assert.ok(t.badges[0].classes.has('is-earned'));
t = fixture(t.storage.get(KEY));
assert.equal(t.button.getAttribute('aria-pressed'), 'true');
t.clickChapter();
assert.deepEqual(t.saved().read, []);
assert.match(t.feedback.textContent, /已取消徽章/);

// Regressions: another tab writes before its storage event reaches this page.
// Both select and revoke must honor the displayed control's intended value.
for (const selected of [true, false]) {
  t = fixture(record(selected ? [] : [first], selected ? [] : ['docker']));
  t.storage.set(KEY, record([second], selected ? ['docker', 'sources'] : ['sources']));
  t.check(selected);
  assert.equal(t.checkbox.checked, selected);
  assert.equal(t.saved().practice.includes('docker'), selected);
  assert.ok(t.saved().practice.includes('sources'));
  assert.deepEqual(t.saved().read, [second]);

  t = fixture(record(selected ? [] : [first]));
  t.storage.set(KEY, record(selected ? [first, second] : [second], ['report']));
  t.clickChapter();
  assert.equal(t.button.getAttribute('aria-pressed'), String(selected));
  assert.equal(t.saved().read.includes(first), selected);
  assert.ok(t.saved().read.includes(second));
  assert.deepEqual(t.saved().practice, ['report']);
}

// Bad records are preserved until a deliberate edit, not silently overwritten.
for (const raw of ['{broken', '{"version":2,"read":[],"practice":[]}']) {
  t = fixture(raw);
  assert.match(t.notice.textContent, /無法讀取/);
  assert.equal(t.storage.get(KEY), raw);
  assert.equal(t.writes.length, 0);
  t.check(true);
  assert.deepEqual(t.saved().practice, ['docker']);
}

// Blocked reads/writes keep in-page progress and never announce a false sync.
for (const failure of ['get', 'set']) {
  t = fixture(null, failure);
  t.check(true);
  assert.equal(t.checkbox.checked, true);
  assert.match(t.notice.textContent, /暫時保留/);
  assert.match(t.feedback.textContent, /暫時更新/);
  const message = t.feedback.textContent;
  t.storage.set(KEY, record()); t.sync();
  assert.equal(t.checkbox.checked, true);
  assert.equal(t.feedback.textContent, message);
  t.clickChapter();
  assert.equal(t.checkbox.checked, true);
  assert.equal(t.button.getAttribute('aria-pressed'), 'true');
}

// A reset cancellation leaves data alone. Confirmation deletes only our key.
t = fixture(record([first], ['docker']));
t.nodes['reset-learning'].listeners.click();
assert.equal(t.nodes['reset-learning-dialog'].open, true);
assert.equal(t.focused(), t.nodes['cancel-reset-learning']);
t.nodes['cancel-reset-learning'].listeners.click();
assert.deepEqual(t.saved().practice, ['docker']);
assert.equal(t.focused(), t.nodes['reset-learning']);
t.nodes['reset-learning'].listeners.click();
t.nodes['confirm-reset-learning'].listeners.click();
assert.equal(t.storage.has(KEY), false);
assert.equal(t.storage.get('unrelated-key'), 'preserve me');
assert.deepEqual(t.removes, [KEY]);
assert.equal(t.checkbox.checked, false);
assert.equal(t.nodes['learning-progress'].value, 0);
assert.match(t.feedback.textContent, /已重設/);
t = fixture(record([first]), 'remove');
t.nodes['reset-learning'].listeners.click();
t.nodes['confirm-reset-learning'].listeners.click();
assert.equal(t.storage.has(KEY), true);
assert.match(t.feedback.textContent, /無法確認/);

// Other keys do not change UI. Matching-key events and clear events do.
t = fixture();
t.storage.set(KEY, record(chapters.map(c => c.id), ['docker']));
t.sync('unrelated-key');
assert.equal(t.checkbox.checked, false);
t.sync();
assert.equal(t.checkbox.checked, true);
assert.equal(t.nodes['learning-next'].href, '#roadmap');
assert.equal(t.nodes['learning-progress'].value, chapters.length);
t.storage.delete(KEY); t.sync(null);
assert.equal(t.checkbox.checked, false);
assert.equal(t.nodes['learning-progress'].value, 0);

console.log('PASS browser-branch VM: explicit intent across stale tabs, persistence/revoke, malformed records, storage faults, isolated reset, focus calls and storage events');
console.log('LIMIT: mocked DOM/storage only; not an actual browser, layout, keyboard navigation or native dialog accessibility test');
