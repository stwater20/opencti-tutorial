/* Intel Grove — original, offline game model. MIT licensed. */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.IntelGroveModel = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const WIDTH = 3920, FLOOR = 560, SAVE_KEY = 'sectools.opencti.intel-grove.v1';
  const platforms = [
    { x: 340, y: 450, w: 180 }, { x: 660, y: 390, w: 170 },
    { x: 1200, y: 465, w: 150 }, { x: 1460, y: 400, w: 200 },
    { x: 1880, y: 450, w: 190 }, { x: 2370, y: 455, w: 180 },
    { x: 2620, y: 380, w: 150 }, { x: 3070, y: 450, w: 160 }
  ];
  const beacons = [{ x: 1060, step: 0 }, { x: 2180, step: 1 }, { x: 2930, step: 2 }];
  const items = [
    { id: 'domain', x: 550, y: 524, kind: 'clue' },
    { id: 'ip', x: 900, y: 524, kind: 'clue' },
    { id: 'source', x: 1770, y: 524, kind: 'clue' },
    ...platforms.flatMap((p, i) => [0, 1, 2].map(n => ({ id: `leaf-${i}-${n}`, x: p.x + 35 + n * 45, y: p.y - 32, kind: 'leaf' })))
  ];
  const required = [['domain', 'ip'], ['source'], []];
  const correctAnswers = [1, 0, 2];
  const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
  function enemies() {
    return [620, 1260, 1950, 2480, 3250, 3510].map((x, i) => ({
      id: i, x, home: x, y: FLOOR, dir: i % 2 ? -1 : 1,
      hp: i === 5 ? 260 : 58, maxHp: i === 5 ? 260 : 58,
      boss: i === 5, hit: 0, dead: false
    }));
  }
  function sanitize(raw) {
    if (!raw || raw.version !== 1 || typeof raw !== 'object') return null;
    const collected = Array.isArray(raw.collected) ? [...new Set(raw.collected.filter(id => items.some(i => i.id === id)))] : [];
    let step = Number.isInteger(raw.step) ? clamp(raw.step, 0, 3) : 0;
    if (!required[0].every(id => collected.includes(id))) step = 0;
    else if (step >= 2 && !collected.includes('source')) step = 1;
    return {
      collected, step, xp: Number.isFinite(raw.xp) ? clamp(Math.floor(raw.xp), 0, 9999) : 0,
      bossDefeated: step === 3 && raw.bossDefeated === true,
      won: step === 3 && raw.bossDefeated === true && raw.won === true,
      explorer: raw.explorer === true
    };
  }
  function create(raw) {
    const saved = sanitize(raw);
    const s = {
      player: { x: 160, y: FLOOR, vx: 0, vy: 0, facing: 1, grounded: true, invulnerable: 0 },
      hp: 100, maxHp: 100, xp: 0, level: 1, collected: [], step: 0,
      enemies: enemies(), cooldown: 0, attackFlash: 0, time: 0,
      checkpoint: 160, bossDefeated: false, won: false, explorer: false,
      jumpHeld: false, interactHeld: false, shieldNotice: 0, events: []
    };
    if (saved) Object.assign(s, saved);
    s.level = Math.min(9, 1 + Math.floor(s.xp / 120));
    s.maxHp = 100 + (s.level - 1) * 12; s.hp = s.maxHp;
    s.checkpoint = s.step ? beacons[s.step - 1].x + 50 : 160;
    s.player.x = s.won ? 3730 : s.checkpoint;
    if (s.bossDefeated) { s.enemies[5].dead = true; s.enemies[5].hp = 0; }
    return s;
  }
  function save(s) {
    return { version: 1, collected: [...s.collected], step: s.step, xp: s.xp, bossDefeated: s.bossDefeated, won: s.won, explorer: s.explorer };
  }
  function emit(s, type, data = {}) { s.events.push({ type, ...data }); }
  function gain(s, amount) {
    const before = s.level; s.xp += amount; s.level = Math.min(9, 1 + Math.floor(s.xp / 120));
    if (s.level > before) { s.maxHp = 100 + (s.level - 1) * 12; s.hp = s.maxHp; emit(s, 'level', { level: s.level }); }
  }
  function nearBeacon(s) { return beacons.find(b => Math.abs(s.player.x - b.x) < 105 && s.player.y > 450) || null; }
  function canAnswer(s, step) { return Number.isInteger(step) && step >= 0 && step < required.length && s.step === step && required[step].every(id => s.collected.includes(id)); }
  function answer(s, step, choice) {
    if (step < 0 || step > 2 || !canAnswer(s, step)) return { ok: false, reason: 'locked' };
    if (choice !== correctAnswers[step]) return { ok: false, reason: 'incorrect' };
    s.step++; s.checkpoint = beacons[step].x + 50; s.hp = s.maxHp;
    gain(s, 70); emit(s, 'quest', { step });
    return { ok: true };
  }
  function update(s, input, elapsed) {
    s.events = [];
    if (s.won) return s.events;
    const dt = Number.isFinite(elapsed) ? clamp(elapsed, 0, 0.04) : 0;
    if (!dt) return s.events;
    s.time += dt; s.cooldown = Math.max(0, s.cooldown - dt);
    s.attackFlash = Math.max(0, s.attackFlash - dt); s.shieldNotice = Math.max(0, s.shieldNotice - dt);
    const p = s.player;
    p.invulnerable = Math.max(0, p.invulnerable - dt);
    const direction = Number(Boolean(input.right)) - Number(Boolean(input.left));
    p.vx = direction * 310;
    if (direction) p.facing = direction;
    if (input.jump && !s.jumpHeld && p.grounded) { p.vy = -755; p.grounded = false; emit(s, 'jump'); }
    s.jumpHeld = Boolean(input.jump);
    const oldY = p.y; p.x = clamp(p.x + p.vx * dt, 24, WIDTH - 30);
    p.vy += 1850 * dt; p.y += p.vy * dt; p.grounded = false;
    if (p.vy >= 0) {
      for (const platform of platforms) {
        if (oldY <= platform.y + 1 && p.y >= platform.y && p.x + 14 > platform.x && p.x - 14 < platform.x + platform.w) {
          p.y = platform.y; p.vy = 0; p.grounded = true; break;
        }
      }
      if (p.y >= FLOOR) { p.y = FLOOR; p.vy = 0; p.grounded = true; }
    }
    for (const item of items) {
      if (!s.collected.includes(item.id) && Math.abs(p.x - item.x) < 38 && Math.abs(p.y - 27 - item.y) < 45) {
        s.collected.push(item.id); gain(s, item.kind === 'clue' ? 35 : 10); emit(s, 'collect', { item });
      }
    }
    if (input.attack && s.cooldown <= 0) {
      s.cooldown = 0.36; s.attackFlash = 0.22; emit(s, 'attack');
      for (const e of s.enemies) {
        const dx = e.x - p.x;
        if (e.dead || Math.abs(dx) > (e.boss ? 135 : 110) || dx * p.facing < -18 || Math.abs(e.y - p.y) > 85) continue;
        if (e.boss && s.step < 3) { if (!s.shieldNotice) { emit(s, 'shield'); s.shieldNotice = 3; } continue; }
        const damage = 28 + (s.level - 1) * 5; e.hp -= damage; e.hit = 0.18;
        emit(s, 'hit', { x: e.x, y: e.y - (e.boss ? 90 : 45), damage });
        if (e.hp <= 0) {
          e.hp = 0; e.dead = true; gain(s, e.boss ? 150 : 25); emit(s, 'defeat', { boss: e.boss, x: e.x, y: e.y - 30 });
          if (e.boss) { s.bossDefeated = true; emit(s, 'boss'); }
        }
      }
    }
    for (const e of s.enemies) {
      if (e.dead) continue;
      e.hit = Math.max(0, e.hit - dt);
      if (e.x > e.home + 76) e.dir = -1;
      if (e.x < e.home - 76) e.dir = 1;
      e.x += e.dir * (e.boss ? 37 : 50) * dt;
      if (Math.abs(p.x - e.x) < (e.boss ? 63 : 37) && p.y > FLOOR - (e.boss ? 90 : 35) && !p.invulnerable && !s.explorer) {
        s.hp = Math.max(0, s.hp - (e.boss ? 18 : 11)); p.invulnerable = 1.3;
        emit(s, 'hurt');
        if (!s.hp) {
          p.x = s.checkpoint; p.y = FLOOR; p.vy = 0; p.grounded = true; s.hp = s.maxHp;
          p.invulnerable = 2; emit(s, 'respawn');
        }
      }
    }
    if (input.interact && !s.interactHeld) { const b = nearBeacon(s); if (b) emit(s, 'beacon', { step: b.step }); }
    s.interactHeld = Boolean(input.interact);
    if (s.bossDefeated && p.x > 3730) { s.won = true; emit(s, 'win'); }
    return s.events;
  }
  function camera(s, viewWidth) { return clamp(s.player.x - viewWidth * 0.36, 0, Math.max(0, WIDTH - viewWidth)); }
  return { WIDTH, FLOOR, SAVE_KEY, platforms, beacons, items, create, sanitize, save, update, answer, canAnswer, nearBeacon, camera };
});
