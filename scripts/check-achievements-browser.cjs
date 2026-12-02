'use strict';
// Executes the browser branch in Node's VM with small DOM/storage doubles.
// This does NOT test real layout, native dialog focus trapping, or browser events.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { backupJSON } = require('../assets/achievements.js');
const source = fs.readFileSync(path.join(__dirname, '../assets/achievements.js'), 'utf8');
const chapters = JSON.parse(fs.readFileSync(path.join(__dirname, '../content/chapters.json'), 'utf8'))
  .map(c => ({ id: c.slug, title: c.short }));
const KEY = 'sectools.opencti.learning.v1';
const first = chapters[0].id, second = chapters[1].id;
const record = (read = [], practice = []) => JSON.stringify({ version: 1, read, practice });

function fixture(raw = null, fail = '') {
  const storage = new Map([['unrelated-key', 'preserve me']]);
  if (raw !== null) storage.set(KEY, raw);
  const events = {}, writes = [], removes = [], downloads = [], blobs = [], revoked = [], timers = [];
  let focused = null;
  function element() {
    return {
      dataset: {}, attributes: {}, listeners: {}, textContent: '', disabled: true,
      checked: false, value: 0, classes: new Set(),
      addEventListener(type, handler) { this.listeners[type] = handler; },
      setAttribute(key, value) { this.attributes[key] = value; },
      getAttribute(key) { return this.attributes[key] ?? null; },
      focus() { focused = this; },
      click() { this.listeners.click?.(); },
      remove() { this.removed = true; },
      get classList() { return { toggle: (name, enabled) => enabled ? this.classes.add(name) : this.classes.delete(name) }; },
    };
  }
  const nodes = Object.fromEntries([
    'reset-learning', 'reset-learning-dialog', 'cancel-reset-learning', 'confirm-reset-learning',
    'learning-count', 'learning-progress', 'learning-earned', 'learning-next', 'learning-next-label',
    'progress-filter-status', 'progress-empty', 'export-learning', 'import-learning-file',
    'backup-feedback', 'import-learning-dialog', 'import-learning-summary',
    'cancel-import-learning', 'confirm-import-learning',
  ].map(id => [id, element()]));
  for (const id of ['reset-learning-dialog', 'import-learning-dialog']) {
    const dialog = nodes[id];
    dialog.open = false;
    dialog.showModal = function () { this.open = true; };
    dialog.close = function () { this.open = false; this.listeners.close(); };
  }
  const button = element(); button.dataset.completeChapter = first;
  const checkbox = element(); checkbox.dataset.practice = 'docker';
  const notice = element(), feedback = element(), count = element();
  const badges = ['first', 'five', 'ten', 'docker', 'sources', 'report'].map(key => {
    const card = element(), status = element(); card.dataset.badge = key;
    card.querySelector = selector => { assert.equal(selector, '[data-badge-status]'); return status; };
    return card;
  });
  function withChild(selector) {
    const parent = element(); parent.child = element();
    parent.querySelector = value => { assert.equal(value, selector); return parent.child; };
    return parent;
  }
  const rows = chapters.map(c => { const row = withChild('[data-progress-state]'); row.dataset.progressRow = c.id; return row; });
  const readLinks = chapters.map(c => { const link = withChild('[data-read-marker]'); link.dataset.readSlug = c.id; return link; });
  const filters = ['all', 'read', 'unread'].map(value => {
    const button = withChild('[data-filter-count]'); button.dataset.progressFilter = value; return button;
  });
  const lists = {
    '[data-complete-chapter]': [button], '[data-practice]': [checkbox], '[data-badge]': badges,
    '[data-storage-notice]': [notice], '[data-learning-feedback]': [feedback], '[data-learning-count]': [count],
    '[data-read-slug]': readLinks, '[data-progress-row]': rows, '[data-progress-filter]': filters,
  };
  vm.runInNewContext(source, {
    document: {
      body: { dataset: { prefix: '' }, append() {} },
      createElement(tag) {
        assert.equal(tag, 'a'); const link = element();
        link.click = () => { downloads.push({ href: link.href, download: link.download }); };
        return link;
      },
      getElementById: id => id === 'learning-data' ? { textContent: JSON.stringify(chapters) } : nodes[id] || null,
      querySelectorAll: selector => { assert.ok(selector in lists, selector); return lists[selector]; },
    },
    window: { addEventListener: (type, handler) => { events[type] = handler; } },
    Blob, TextEncoder,
    URL: {
      createObjectURL(blob) { if (fail === 'download') throw new Error('unsupported'); blobs.push(blob); return 'blob:mock-backup'; },
      revokeObjectURL(url) { revoked.push(url); },
    },
    setTimeout(fn) { timers.push(fn); },
    localStorage: {
      getItem(key) { if (fail === 'get') throw new Error('blocked'); return storage.get(key) ?? null; },
      setItem(key, value) { if (fail === 'set') throw new Error('quota'); writes.push(key); storage.set(key, value); },
      removeItem(key) { if (fail === 'remove') throw new Error('blocked'); removes.push(key); storage.delete(key); },
    },
  });
  return { storage, nodes, button, checkbox, notice, feedback, count, badges, writes, removes,
    rows, filters, readLinks, downloads, blobs, revoked,
    focused: () => focused,
    check(selected) { checkbox.checked = selected; checkbox.listeners.change(); },
    clickChapter() { button.listeners.click(); },
    sync(key = KEY) { events.storage({ key }); },
    filter(value) { filters.find(b => b.dataset.progressFilter === value).click(); },
    importFile(text, options = {}) {
      nodes['import-learning-file'].files = [{
        size: options.size ?? Buffer.byteLength(text),
        async text() { if (options.readFailure) throw new Error('read failed'); return text; },
      }];
      return nodes['import-learning-file'].listeners.change();
    },
    runTimers() { timers.splice(0).forEach(fn => fn()); },
    saved: () => JSON.parse(storage.get(KEY)),
  };
}

async function main() {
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

// Filters, counts and markers are derived from state, including external changes.
t = fixture(record([first]));
assert.equal(t.readLinks[0].child.hidden, false);
assert.equal(t.readLinks[1].child.hidden, true);
t.filter('read');
assert.deepEqual(t.rows.filter(row => !row.hidden).map(row => row.dataset.progressRow), [first]);
assert.equal(t.filters[1].getAttribute('aria-pressed'), 'true');
assert.equal(t.filters[1].child.textContent, 1);
t.filter('unread');
assert.equal(t.rows[0].hidden, true);
assert.equal(t.rows.filter(row => !row.hidden).length, chapters.length - 1);
t.storage.set(KEY, record(chapters.map(c => c.id))); t.sync();
assert.equal(t.rows.filter(row => !row.hidden).length, 0);
assert.equal(t.nodes['progress-empty'].hidden, false);
t.filter('all');
assert.equal(t.rows.filter(row => !row.hidden).length, chapters.length);
assert.equal(t.nodes['progress-empty'].hidden, true);
t.storage.delete(KEY); t.sync(); t.filter('read');
assert.match(t.nodes['progress-empty'].textContent, /沒有已讀/);

// Exports reflect the latest saved record and revoke the temporary download URL.
t = fixture();
t.storage.set(KEY, record([second], ['sources']));
t.nodes['export-learning'].click();
assert.equal(t.downloads.length, 1);
assert.equal(t.downloads[0].download, 'opencti-learning-progress.json');
assert.deepEqual(JSON.parse(await t.blobs[0].text()).progress, { read: [second], practice: ['sources'] });
assert.equal(t.writes.length, 0);
t.runTimers(); assert.deepEqual(t.revoked, ['blob:mock-backup']);
t = fixture(record([first]), 'download');
t.nodes['export-learning'].click();
assert.match(t.nodes['backup-feedback'].textContent, /無法建立/);
assert.deepEqual(t.saved().read, [first]);

const incoming = backupJSON({ version: 1, read: [second], practice: ['docker'] }, chapters.map(c => c.id));
// Preview and cancellation do not write. Confirmation merges the latest tab state.
t = fixture(record([first]));
await t.importFile(incoming);
assert.equal(t.nodes['import-learning-dialog'].open, true);
assert.equal(t.focused(), t.nodes['cancel-import-learning']);
assert.match(t.nodes['import-learning-summary'].textContent, /新增 1 章已讀、1 項/);
assert.deepEqual(t.saved().read, [first]); assert.equal(t.writes.length, 0);
t.nodes['cancel-import-learning'].click();
assert.equal(t.nodes['import-learning-dialog'].open, false);
assert.equal(t.focused(), t.nodes['import-learning-file']);
t.nodes['confirm-import-learning'].click(); // Closed dialog must not retain pending data.
assert.equal(t.writes.length, 0);
await t.importFile(incoming);
t.storage.set(KEY, record([first, chapters[2].id], ['sources']));
t.sync();
t.nodes['confirm-import-learning'].click();
assert.deepEqual(t.saved(), { version: 1, read: [first, second, chapters[2].id], practice: ['docker', 'sources'] });
assert.equal(t.storage.get('unrelated-key'), 'preserve me');
assert.equal(t.writes.length, 1);
const merged = t.storage.get(KEY);
await t.importFile(incoming);
assert.match(t.nodes['backup-feedback'].textContent, /沒有可新增/);
assert.equal(t.nodes['import-learning-dialog'].open, false);
assert.equal(t.storage.get(KEY), merged); assert.equal(t.writes.length, 1);

// Confirmation also sees writes whose storage event has NOT arrived yet.
t = fixture(); await t.importFile(incoming);
t.storage.set(KEY, record([first], ['report']));
t.nodes['confirm-import-learning'].click();
assert.deepEqual(t.saved(), { version: 1, read: [first, second], practice: ['docker', 'report'] });
// Clearing in another tab must not resurrect pre-preview progress absent in the backup.
t = fixture(record([first])); await t.importFile(incoming);
t.storage.delete(KEY);
t.nodes['confirm-import-learning'].click();
assert.deepEqual(t.saved(), { version: 1, read: [second], practice: ['docker'] });

// Escape's event handler and subsequent native close are modeled separately.
t = fixture(record([first])); await t.importFile(incoming);
t.nodes['import-learning-dialog'].listeners.cancel();
t.nodes['import-learning-dialog'].close();
assert.match(t.nodes['backup-feedback'].textContent, /已取消/);
t.nodes['confirm-import-learning'].click(); assert.equal(t.writes.length, 0);

// Invalid, unreadable and oversized files never change saved or displayed state.
for (const [text, options] of [
  ['{broken', {}], ['{"format":"other","version":1}', {}],
  [incoming, { size: 65537 }], [incoming, { readFailure: true }],
]) {
  t = fixture(record([first], ['report']));
  const initial = t.storage.get(KEY);
  await t.importFile(text, options);
  assert.equal(t.nodes['import-learning-dialog'].open, false);
  assert.equal(t.storage.get(KEY), initial); assert.equal(t.writes.length, 0);
  assert.equal(t.nodes['learning-progress'].value, 1);
  assert.equal(t.nodes['import-learning-file'].disabled, false);
  assert.equal(t.nodes['import-learning-file'].value, '');
  assert.match(t.nodes['backup-feedback'].textContent, /沒有變更/);
}
// Browser file.size is byte-based; reject >64 KiB even when JS string.length is small.
t = fixture(record([first]));
let readOversized = false;
t.nodes['import-learning-file'].files = [{ size: 65537, text: async () => { readOversized = true; return incoming; } }];
await t.nodes['import-learning-file'].listeners.change();
assert.equal(readOversized, false);
const multibyte = JSON.stringify({ ...JSON.parse(incoming), note: '漢'.repeat(22000) });
assert.ok(multibyte.length < 65536 && Buffer.byteLength(multibyte) > 65536);
await t.importFile(multibyte);
assert.match(t.nodes['backup-feedback'].textContent, /太大/);
assert.equal(t.writes.length, 0);
assert.deepEqual(t.saved().read, [first]);

// Write failure must leave incoming data out of both persistent and displayed state.
t = fixture(record([first]), 'set'); await t.importFile(incoming);
t.nodes['confirm-import-learning'].click();
assert.deepEqual(t.saved(), { version: 1, read: [first], practice: [] });
assert.equal(t.nodes['learning-progress'].value, 1);
assert.equal(t.checkbox.checked, false);
assert.match(t.nodes['backup-feedback'].textContent, /未合併/);
assert.equal(t.nodes['import-learning-dialog'].open, false);

console.log('PASS browser-branch VM: explicit intent across stale tabs, persistence/revoke, malformed records, storage faults, isolated reset, focus calls and storage events');
console.log('PASS backup/filter VM: export, preview/cancel, latest-state merge, idempotence, invalid/oversized files, failed-write isolation, counts and read markers');
console.log('LIMIT: mocked DOM/storage only; not an actual browser, layout, keyboard navigation or native dialog accessibility test');
}
main().catch(error => { console.error(error); process.exitCode = 1; });
