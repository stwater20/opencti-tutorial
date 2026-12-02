'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { KEY, parseProgress, readStoredProgress, routeProgress } = require('../assets/learning-paths.js');
const { KEY: achievementKey, backupJSON, parseBackup } = require('../assets/achievements.js');
assert.equal(KEY, achievementKey);
const route = ['01-architecture', '02-docker', '03-first-login'].map(id => ({ id, href: `chapters/${id}.html` }));
const raw = JSON.stringify({ version: 1, read: ['01-architecture', '01-architecture', 'unknown', 1], practice: [] });
const progress = parseProgress(raw);
assert.deepEqual(progress.read, ['01-architecture', 'unknown']);
assert.deepEqual(routeProgress(route, progress.read), { done: 1, total: 3, next: route[1] });
assert.equal(routeProgress(route, ['01-architecture','03-first-login']).next.id, '02-docker');
assert.deepEqual(routeProgress(route, route.map(c => c.id)), { done: 3, total: 3, next: null });
assert.equal(routeProgress(route, ['unknown']).done, 0);
assert.equal(parseProgress(null).status, 'ok');
assert.equal(parseProgress('{bad').status, 'invalid');
assert.equal(parseProgress(JSON.stringify({version:2,read:[],practice:[]})).status, 'invalid');
assert.equal(readStoredProgress({ getItem() { throw new Error('SecurityError'); } }).status, 'unavailable');
assert.deepEqual(readStoredProgress({ getItem(key) { assert.equal(key, KEY); return raw; } }), progress);
let writes = 0;
readStoredProgress({ getItem: () => raw, setItem: () => { writes++; }, removeItem: () => { writes++; } });
assert.equal(writes, 0, 'Routes must never overwrite learning records');
const restored = parseBackup(backupJSON({version:1,read:['01-architecture'],practice:[]},route.map(c=>c.id)),route.map(c=>c.id)).state;
assert.equal(routeProgress(route,restored.read).done,1);

// Exercise the browser event contract without relying on a stored module state.
function browserHarness({ initial = null, denied = false, lang = 'zh-Hant' } = {}) {
  let stored = initial;
  const listeners = {};
  const classes = () => ({ values: new Set(), toggle(name, on) { on ? this.values.add(name) : this.values.delete(name); } });
  const count = {}, meter = {}, next = {}, status = {};
  const rows = route.map(chapter => ({
    dataset: { routeChapter: chapter.id }, classList: classes(), mark: {},
    querySelector() { return this.mark; },
  }));
  const card = {
    classList: classes(),
    querySelector(selector) { return { '[data-route-count]': count, '[data-route-progress]': meter, '[data-route-next]': next }[selector]; },
    querySelectorAll() { return rows; },
  };
  const window = {
    addEventListener(name, handler) { listeners[name] = handler; },
    get localStorage() {
      if (denied) throw new Error('SecurityError');
      return { getItem: () => stored, setItem: () => { throw new Error('Routes must not write'); } };
    },
  };
  const document = {
    getElementById(id) {
      if (id === 'learning-routes-data') return { textContent: JSON.stringify({ lang, routes: [{ id: 'test', chapters: route.map(c => ({ ...c, title: c.id })) }] }) };
      return status;
    },
    querySelector() { return card; },
  };
  vm.runInNewContext(fs.readFileSync(require.resolve('../assets/learning-paths.js'), 'utf8'), { window, document });
  return { count, meter, next, status, card, rows, listeners, setStored(value) { stored = value; } };
}
const browser = browserHarness({ initial: raw });
assert.equal(browser.meter.value, 1);
assert.equal(browser.next.href, route[1].href);
browser.listeners['sectools:learning-change']({ detail: { read: route.map(c => c.id), temporary: false } });
assert.equal(browser.meter.value, 3);
assert.equal(browser.card.classList.values.has('route-is-read'), true);
assert.match(browser.next.textContent, /回顧/);
assert.ok(browser.rows.every(row => !row.mark.hidden));
browser.listeners['sectools:learning-change']({ detail: { read: [], temporary: false } });
assert.equal(browser.meter.value, 0, 'A same-page reset must immediately clear the route');
assert.equal(browser.card.classList.values.has('route-is-read'), false);
browser.setStored(JSON.stringify({ version: 1, read: [route[0].id, route[1].id], practice: [] }));
browser.listeners.storage({ key: 'unrelated' });
assert.equal(browser.meter.value, 0);
browser.listeners.storage({ key: KEY });
assert.equal(browser.meter.value, 2, 'Storage changes must read the current value');
browser.setStored(raw);
browser.listeners.pageshow({ persisted: true });
assert.equal(browser.meter.value, 1, 'Restored pages must refresh saved progress');
browser.listeners['sectools:learning-change']({ detail: { read: [route[0].id], temporary: true } });
browser.setStored(JSON.stringify({ version: 1, read: route.map(c => c.id), practice: [] }));
browser.listeners.storage({ key: KEY });
assert.equal(browser.meter.value, 1, 'An unrelated tab must not erase unsaved progress on this page');
assert.match(browser.status.textContent, /暫存/);
browser.listeners.pageshow({ persisted: true });
assert.equal(browser.meter.value, 1, 'A restored page must preserve its unsaved progress');
const blocked = browserHarness({ denied: true, lang: 'en' });
assert.equal(blocked.meter.hidden, true);
assert.match(blocked.count.textContent, /unavailable/);
assert.equal(blocked.next.href, route[0].href);
blocked.listeners['sectools:learning-change']({ detail: { read: [route[0].id], temporary: true } });
assert.equal(blocked.meter.hidden, false);
assert.equal(blocked.meter.value, 1);
assert.match(blocked.status.textContent, /temporary progress/);
console.log('PASS learning routes: shared key, ordered next chapter, completion, malformed/unavailable storage, read-only behavior, same-page reset, cross-tab sync and temporary progress');
