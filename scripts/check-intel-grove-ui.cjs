/* Controller checks with a lightweight DOM/canvas mock. Not browser or visual QA. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const model = require('../assets/game-model.js');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'assets/intel-grove.js'), 'utf8');
let checks = 0;
function check(name, test) { test(); checks++; console.log(`PASS ${name}`); }

function harness({en = false, stored = null, blocked = false} = {}) {
  const html = fs.readFileSync(path.join(root, en ? 'en/play/index.html' : 'play/index.html'), 'utf8');
  const ids = new Map(), touches = [], listeners = new Map(), documentListeners = new Map();
  let now = 0, frames = [], timers = [], state;
  const storage = new Map([['sectools.opencti.learning.v1', 'keep-this-learning-record']]);
  if (stored !== null) storage.set(model.SAVE_KEY, stored);
  const document = {documentElement: {lang: en ? 'en' : 'zh-Hant'}, hidden: false};
  class Element {
    constructor(tag, attrs = '') {
      this.tagName = tag.toUpperCase(); this.attrs = new Map(); this.handlers = new Map();
      this.children = []; this.parentElement = null; this.style = {}; this.dataset = {};
      this.textContent = ''; this.checked = false; this.open = false;
      for (const m of attrs.matchAll(/([\w-]+)="([^"]*)"/g)) this.attrs.set(m[1], m[2]);
      this.id = this.attrs.get('id') || ''; this.className = this.attrs.get('class') || '';
      const classes = new Set(this.className.split(/\s+/).filter(Boolean));
      this.classList = {add: v => classes.add(v), remove: v => classes.delete(v), contains: v => classes.has(v)};
      this.hidden = /\bhidden(?:\s|>|$)/.test(attrs);
      this.dataset.action = this.attrs.get('data-action');
      this.href = this.attrs.get('href'); this.isConnected = true;
    }
    addEventListener(type, fn) { if (!this.handlers.has(type)) this.handlers.set(type, []); this.handlers.get(type).push(fn); }
    dispatch(type, values = {}) {
      const e = {target: this, detail: 0, preventDefault() { this.defaultPrevented = true; }, ...values};
      for (const fn of this.handlers.get(type) || []) fn(e);
      return e;
    }
    click() { return this.dispatch('click'); }
    setAttribute(name, value) { this.attrs.set(name, String(value)); }
    setPointerCapture() {}
    closest(selector) {
      for (let e = this; e; e = e.parentElement) {
        if (selector.split(',').some(s => s === '[hidden]' ? e.hidden : s.startsWith('.') ? e.classList.contains(s.slice(1)) : e.tagName.toLowerCase() === s)) return e;
      }
      return null;
    }
    focus() {
      if (this.closest('[hidden]')) return;
      if (['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA'].includes(this.tagName) || this.href || this.attrs.has('tabindex')) document.activeElement = this;
    }
    replaceChildren(...children) {
      for (const child of this.children) { child.parentElement = null; child.isConnected = false; }
      this.children = children;
      for (const child of children) { child.parentElement = this; child.isConnected = true; }
    }
    querySelector(selector) {
      for (const child of this.children) {
        if (selector.split(',').includes(child.tagName.toLowerCase())) return child;
        const nested = child.querySelector(selector); if (nested) return nested;
      }
      return null;
    }
    showModal() { this.open = true; }
    close() { this.open = false; }
  }
  for (const m of html.matchAll(/<([a-z][\w-]*)\b([^>]*)>/g)) {
    if (!/\bid=|\bdata-action=/.test(m[2])) continue;
    const e = new Element(m[1], m[2]); if (e.id) ids.set(e.id, e);
    if (e.dataset.action) touches.push(e);
  }
  document.activeElement = new Element('body');
  document.getElementById = id => { assert.ok(ids.has(id), `missing DOM element ${id}`); return ids.get(id); };
  document.createElement = tag => new Element(tag);
  document.querySelectorAll = selector => {
    if (selector === '.touch-button') return touches;
    if (selector === '.touch-button.is-held' || selector === '.is-held') return touches.filter(e => e.classList.contains('is-held'));
    return [];
  };
  document.addEventListener = (type, fn) => { documentListeners.set(type, [...(documentListeners.get(type) || []), fn]); };
  const canvas = ids.get('game-canvas');
  const context = new Proxy({}, {get: (_, key) => key === 'createLinearGradient' ? () => ({addColorStop() {}}) : () => {}});
  canvas.getContext = () => context;
  canvas.getBoundingClientRect = () => ({width: 1200, height: 640});
  const localStorage = {
    getItem(key) { if (blocked) throw Error('storage blocked'); return storage.get(key) ?? null; },
    setItem(key, value) { if (blocked) throw Error('storage blocked'); storage.set(key, value); },
    removeItem(key) { if (blocked) throw Error('storage blocked'); storage.delete(key); }
  };
  const window = {
    IntelGroveModel: {...model, create(raw) { state = model.create(raw); return state; }},
    matchMedia: () => ({matches: false}), devicePixelRatio: 1,
    addEventListener(type, fn) { listeners.set(type, [...(listeners.get(type) || []), fn]); }
  };
  vm.runInNewContext(source, {
    window, document, localStorage, console, performance: {now: () => now},
    requestAnimationFrame: callback => frames.push(callback),
    setTimeout: (callback, delay) => timers.push({callback, at: now + delay}),
    ResizeObserver: class { observe() {} }
  }, {filename: 'assets/intel-grove.js'});
  function frame(count = 1) {
    for (let i = 0; i < count; i++) {
      now += 1000 / 60; const callbacks = frames; frames = [];
      for (const fn of callbacks) fn(now);
      const ready = timers.filter(t => t.at <= now); timers = timers.filter(t => t.at > now);
      for (const timer of ready) timer.callback();
    }
  }
  function emit(type, extra = {}) {
    const event = {target: document.activeElement, ctrlKey: false, metaKey: false, altKey: false, preventDefault() {}, ...extra};
    for (const fn of listeners.get(type) || []) fn(event);
  }
  function key(code, down = true, target) { emit(down ? 'keydown' : 'keyup', {code, ...(target ? {target} : {})}); }
  function start() { ids.get('start-game').click(); frame(); }
  function visibility(hidden) { document.hidden = hidden; for (const fn of documentListeners.get('visibilitychange') || []) fn(); }
  return {ids, touches, document, storage, frame, emit, key, start, visibility, get state() { return state; }};
}

check('start focuses the playable canvas; held keys move and keyup stops', () => {
  const h = harness(); h.ids.get('start-game').focus(); h.start();
  assert.equal(h.document.activeElement, h.ids.get('game-canvas'));
  assert.equal(h.ids.get('start-screen').hidden, true);
  const x = h.state.player.x; h.key('KeyD'); h.frame(15); assert.ok(h.state.player.x > x);
  h.key('KeyD', false); const end = h.state.player.x; h.frame(5); assert.equal(h.state.player.x, end);
});
check('toolbar pause clears held input and closing restores canvas keyboard play', () => {
  const h = harness(); h.start(); h.key('KeyD'); h.frame(4);
  h.ids.get('pause-game').focus(); h.ids.get('pause-game').click(); h.frame();
  assert.equal(h.ids.get('game-dialog').open, true);
  const x = h.state.player.x; h.frame(10); assert.equal(h.state.player.x, x);
  h.ids.get('dialog-close').click(); assert.equal(h.document.activeElement, h.ids.get('game-canvas'));
  h.frame(5); assert.equal(h.state.player.x, x);
  h.key('KeyD'); h.frame(5); assert.ok(h.state.player.x > x);
});
check('keyboard controls ignore buttons, modifier shortcuts and intro screen', () => {
  const h = harness(); const initial = h.state.player.x; h.key('KeyD'); h.frame(5); assert.equal(h.state.player.x, initial);
  h.start(); h.ids.get('pause-game').focus(); h.key('KeyD'); h.frame(5); assert.equal(h.state.player.x, initial);
  h.ids.get('game-canvas').focus(); h.emit('keydown', {code: 'KeyD', ctrlKey: true}); h.frame(5); assert.equal(h.state.player.x, initial);
});
check('questions reject wrong answers, accept the supported answer and persist progress', () => {
  const h = harness(); h.start(); h.state.collected = ['domain', 'ip']; h.state.player.x = model.beacons[0].x;
  h.key('KeyE'); h.frame(2); assert.equal(h.ids.get('game-dialog').open, true);
  assert.match(h.ids.get('dialog-title').textContent, /觀測站一/);
  let choices = h.ids.get('dialog-choices').children; assert.equal(choices.length, 3);
  choices[0].click(); assert.equal(h.state.step, 0); assert.match(h.ids.get('dialog-copy').textContent, /再想一下/);
  choices[1].click(); h.frame(); assert.equal(h.state.step, 1);
  assert.equal(JSON.parse(h.storage.get(model.SAVE_KEY)).step, 1);
  h.ids.get('dialog-close').click(); assert.equal(h.document.activeElement, h.ids.get('game-canvas'));
  assert.match(h.ids.get('quest-title').textContent, /關係都有證據/);
});
check('reset requires confirmation and deletes only the independent game save', () => {
  const stored = JSON.stringify({version: 1, collected: ['domain', 'ip'], step: 1, xp: 140});
  const h = harness({stored}); assert.equal(h.ids.get('reset-game').hidden, false);
  h.ids.get('reset-game').click(); h.frame(); h.ids.get('dialog-choices').children[0].click();
  assert.equal(h.storage.get(model.SAVE_KEY), stored); assert.equal(h.state.step, 1);
  h.ids.get('reset-game').click(); h.frame(); h.ids.get('dialog-choices').children[1].click();
  assert.equal(h.storage.has(model.SAVE_KEY), false); assert.equal(h.state.step, 0);
  assert.equal(h.storage.get('sectools.opencti.learning.v1'), 'keep-this-learning-record');
  assert.equal(h.ids.get('start-screen').hidden, false);
  assert.equal(h.document.activeElement, h.ids.get('start-game'));
});
check('corrupt and unavailable storage do not prevent session play', () => {
  const corrupt = harness({stored: '{not-json'}); assert.equal(corrupt.state.step, 0); corrupt.start();
  assert.equal(JSON.parse(corrupt.storage.get(model.SAVE_KEY)).version, 1);
  const blocked = harness({blocked: true}); blocked.start();
  assert.match(blocked.ids.get('save-hint').textContent, /無法儲存/);
  const x = blocked.state.player.x; blocked.key('KeyD'); blocked.frame(5); assert.ok(blocked.state.player.x > x);
});
check('blur and hidden tabs pause safely without retaining movement', () => {
  for (const cause of ['blur', 'hidden']) {
    const h = harness(); h.start(); h.key('KeyD'); h.frame(3);
    if (cause === 'blur') h.emit('blur'); else h.visibility(true);
    assert.equal(h.ids.get('game-dialog').open, true); const x = h.state.player.x;
    h.frame(10); assert.equal(h.state.player.x, x);
    h.visibility(false); h.ids.get('dialog-close').click(); h.frame(4); assert.equal(h.state.player.x, x);
  }
});
check('touch pointer cancel and pause release movement and pressed visuals', () => {
  const h = harness(); h.start(); const right = h.touches.find(b => b.dataset.action === 'right');
  right.dispatch('pointerdown', {pointerId: 7}); assert.equal(right.classList.contains('is-held'), true);
  const x = h.state.player.x; h.frame(4); assert.ok(h.state.player.x > x);
  right.dispatch('pointercancel', {pointerId: 7}); assert.equal(right.classList.contains('is-held'), false);
  const stop = h.state.player.x; h.frame(4); assert.equal(h.state.player.x, stop);
  right.dispatch('pointerdown', {pointerId: 8}); h.ids.get('pause-game').click();
  assert.equal(right.classList.contains('is-held'), false);
  h.ids.get('dialog-close').click(); h.frame(4); assert.equal(h.state.player.x, stop);
});
check('English UI uses the same saved progress and localized TLP decision', () => {
  const h = harness({en: true, stored: JSON.stringify({version: 1, collected: ['domain','ip','source'], step: 2, xp: 140})});
  assert.equal(h.state.step, 2); assert.match(h.ids.get('start-game').textContent, /Continue your adventure/);
  h.start(); h.state.player.x = model.beacons[2].x; h.key('KeyE'); h.frame(2);
  assert.match(h.ids.get('dialog-title').textContent, /Beacon 3/);
  assert.match(h.ids.get('dialog-copy').textContent, /TLP:AMBER\+STRICT/);
  const choices = h.ids.get('dialog-choices').children;
  assert.match(choices[2].textContent, /need-to-know/); choices[2].click(); h.frame();
  assert.equal(h.state.step, 3); assert.match(h.ids.get('dialog-copy').textContent, /not severity, confidence or encryption/);
});
console.log(`PASS Intel Grove controller: ${checks} mocked DOM checks (not a real browser test)`);
