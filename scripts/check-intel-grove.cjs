/* Deterministic behavior checks for the original Intel Grove game. */
'use strict';
const assert = require('node:assert/strict');
const M = require('../assets/game-model.js');
let checks = 0;
function check(name, fn) {
  fn(); checks++; process.stdout.write(`PASS ${name}\n`);
}
const tick = (s, input = {}, dt = 1 / 60) => M.update(s, input, dt);
const idleEnemies = s => { s.enemies.forEach(e => { e.dead = true; }); return s; };
const completeSave = { version: 1, collected: ['domain', 'ip', 'source'], step: 3, xp: 210 };

check('fresh session and independent save ownership', () => {
  const a = M.create(), b = M.create();
  assert.equal(a.player.y, M.FLOOR); assert.equal(a.hp, 100); assert.equal(a.step, 0);
  assert.equal(M.SAVE_KEY, 'sectools.opencti.intel-grove.v1');
  a.collected.push('domain'); a.enemies[0].hp = 1;
  assert.deepEqual(b.collected, []); assert.equal(b.enemies[0].hp, 58);
  const saved = M.save(a); saved.collected.push('ip'); assert.deepEqual(a.collected, ['domain']);
});
check('movement, world edges, and camera bounds', () => {
  const s = idleEnemies(M.create()); s.player.x = 24;
  tick(s, {left: true}, .04); assert.equal(s.player.x, 24); assert.equal(s.player.facing, -1);
  tick(s, {right: true}, .04); assert.ok(s.player.x > 24); assert.equal(s.player.facing, 1);
  const x = s.player.x; tick(s, {right: true, left: true}); assert.equal(s.player.x, x);
  s.player.x = M.WIDTH; tick(s, {right: true}, .04); assert.equal(s.player.x, M.WIDTH - 30);
  assert.equal(M.camera(s, M.WIDTH + 100), 0);
  assert.ok(M.camera(s, 960) <= M.WIDTH - 960);
  s.player.x = 24; assert.equal(M.camera(s, 960), 0);
});
check('large or invalid frame times cannot teleport a player', () => {
  const a = idleEnemies(M.create()), b = idleEnemies(M.create());
  tick(a, {right: true}, 60); tick(b, {right: true}, .04);
  assert.equal(a.player.x, b.player.x); assert.equal(a.time, .04);
  for (const dt of [NaN, Infinity, -1, 0]) {
    const x = a.player.x; tick(a, {right: true}, dt); assert.equal(a.player.x, x);
  }
});
check('jump is edge-triggered and lands on a reachable platform', () => {
  const s = idleEnemies(M.create()); s.player.x = 350;
  const events = tick(s, {jump: true}); assert.ok(events.some(e => e.type === 'jump'));
  assert.ok(s.player.y < M.FLOOR); assert.ok(s.player.vy < 0);
  for (let i = 0; i < 80; i++) tick(s, {jump: true});
  assert.equal(s.player.y, M.platforms[0].y); assert.equal(s.player.grounded, true);
  assert.equal(s.player.vy, 0); // Holding jump does not auto-bounce on landing.
  tick(s, {}); assert.ok(tick(s, {jump: true}).some(e => e.type === 'jump'));
  assert.ok(s.player.y < M.platforms[0].y);
});
check('walking off a platform falls to the floor', () => {
  const s = idleEnemies(M.create()); s.player.x = 540; s.player.y = 450;
  for (let i = 0; i < 90; i++) tick(s);
  assert.equal(s.player.y, M.FLOOR); assert.equal(s.player.grounded, true);
});
check('clues collect once and observables are required before the first decision', () => {
  const s = idleEnemies(M.create());
  assert.deepEqual(M.answer(s, 0, 1), {ok: false, reason: 'locked'});
  for (const id of ['domain', 'ip']) {
    const item = M.items.find(i => i.id === id); s.player.x = item.x;
    const events = tick(s); assert.ok(events.some(e => e.type === 'collect' && e.item.id === id));
    const xp = s.xp; tick(s); assert.equal(s.xp, xp);
  }
  assert.deepEqual(s.collected, ['domain', 'ip']); assert.equal(s.xp, 70);
  assert.equal(M.canAnswer(s, 0), true);
});
check('decisions enforce evidence and order; wrong or repeated answers do not reward', () => {
  const s = M.create(); s.collected = ['domain', 'ip'];
  const before = M.save(s);
  assert.deepEqual(M.answer(s, 0, 0), {ok: false, reason: 'incorrect'});
  assert.deepEqual(M.save(s), before);
  assert.equal(M.answer(s, 1, 0).ok, false);
  assert.equal(M.answer(s, 0, 1).ok, true); assert.equal(s.step, 1);
  const xp = s.xp; assert.equal(M.answer(s, 0, 1).ok, false); assert.equal(s.xp, xp);
  assert.equal(M.answer(s, 1, 0).ok, false); // Relationship evidence is still missing.
  s.collected.push('source'); assert.equal(M.answer(s, 1, 0).ok, true);
  assert.equal(M.answer(s, 2, 0).ok, false); assert.equal(s.step, 2);
  assert.equal(M.answer(s, 2, 2).ok, true); assert.equal(s.step, 3);
  assert.equal(s.checkpoint, M.beacons[2].x + 50);
  for (const invalid of [-1, 3, NaN, null, '0']) {
    assert.equal(M.canAnswer(s, invalid), false);
    assert.equal(M.answer(s, invalid, 0).ok, false);
  }
});
check('beacons are spatial and interaction is edge-triggered', () => {
  const s = idleEnemies(M.create()); assert.equal(M.nearBeacon(s), null);
  s.player.x = M.beacons[0].x; assert.equal(M.nearBeacon(s).step, 0);
  assert.ok(tick(s, {interact: true}).some(e => e.type === 'beacon'));
  assert.ok(!tick(s, {interact: true}).some(e => e.type === 'beacon'));
  tick(s); assert.ok(tick(s, {interact: true}).some(e => e.type === 'beacon'));
  s.player.y = 400; assert.equal(M.nearBeacon(s), null);
});
check('melee uses facing, range, height and cooldown', () => {
  const s = M.create(), e = s.enemies[0]; s.explorer = true;
  s.player.x = e.x - 80; s.player.facing = -1;
  tick(s, {attack: true}); assert.equal(e.hp, e.maxHp);
  s.cooldown = 0; s.player.facing = 1; tick(s, {attack: true}); assert.equal(e.hp, 30);
  tick(s, {attack: true}); assert.equal(e.hp, 30);
  s.cooldown = 0; s.player.y = e.y - 120; tick(s, {attack: true}); assert.equal(e.hp, 30);
  s.cooldown = 0; s.player.y = e.y; s.player.x = e.x - 200;
  tick(s, {attack: true}); assert.equal(e.hp, 30);
});
check('boss stays shielded until all three analysis decisions are complete', () => {
  const s = M.create(); s.explorer = true; const boss = s.enemies.find(e => e.boss);
  s.player.x = boss.x - 80;
  assert.ok(tick(s, {attack: true}).some(e => e.type === 'shield')); assert.equal(boss.hp, boss.maxHp);
  s.cooldown = 0; assert.ok(!tick(s, {attack: true}).some(e => e.type === 'shield'));
  s.step = 2; s.cooldown = 0; tick(s, {attack: true}); assert.equal(boss.hp, boss.maxHp);
  s.step = 3; s.cooldown = 0; tick(s, {attack: true}); assert.ok(boss.hp < boss.maxHp);
});
check('damage immunity, explorer mode, and respawn preserve learning progress', () => {
  const s = M.create({version: 1, collected: ['domain', 'ip'], step: 1, xp: 70});
  const e = s.enemies[0]; s.player.x = e.x; s.hp = 1;
  const events = tick(s); assert.ok(events.some(e => e.type === 'respawn'));
  assert.equal(s.player.x, s.checkpoint); assert.equal(s.hp, s.maxHp);
  assert.equal(s.step, 1); assert.deepEqual(s.collected, ['domain', 'ip']);
  s.player.x = e.x; tick(s); assert.equal(s.hp, s.maxHp);
  s.player.invulnerable = 0; s.explorer = true; tick(s); assert.equal(s.hp, s.maxHp);
  s.explorer = false; tick(s); assert.equal(s.hp, s.maxHp - 11);
  tick(s); assert.equal(s.hp, s.maxHp - 11);
});
check('sanitized saves reject invalid version and impossible completion', () => {
  for (const raw of [undefined, null, 4, 'text', {}, {version: 2}]) assert.equal(M.sanitize(raw), null);
  const bad = M.sanitize({version: 1, collected: ['domain','domain','unknown',{},null], step: 99, xp: Infinity, bossDefeated: true, won: true});
  assert.deepEqual(bad.collected, ['domain']); assert.equal(bad.step, 0); assert.equal(bad.xp, 0);
  assert.equal(bad.bossDefeated, false); assert.equal(bad.won, false);
  const partial = M.sanitize({version: 1, collected: ['domain','ip'], step: 3, xp: -500});
  assert.equal(partial.step, 1); assert.equal(partial.xp, 0);
  const valid = M.sanitize({...completeSave, xp: 1e9, explorer: 'yes'});
  assert.equal(valid.xp, 9999); assert.equal(valid.explorer, false);
  const restored = M.create({...completeSave, bossDefeated: true});
  assert.equal(restored.player.x, M.beacons[2].x + 50);
  assert.equal(restored.enemies.find(e => e.boss).dead, true);
  assert.equal(restored.won, false); assert.equal(restored.hp, restored.maxHp);
});
check('final gate requires defeated boss and winning freezes gameplay', () => {
  const s = idleEnemies(M.create(completeSave)); s.player.x = 3800;
  tick(s); assert.equal(s.won, false);
  s.bossDefeated = true; const events = tick(s);
  assert.ok(events.some(e => e.type === 'win')); assert.equal(s.won, true);
  const before = JSON.stringify(M.save(s)), x = s.player.x;
  tick(s, {left: true, jump: true, attack: true});
  assert.equal(s.player.x, x); assert.equal(JSON.stringify(M.save(s)), before);
  const restored = M.create(M.save(s)); assert.equal(restored.won, true);
});
check('a full ground route can collect all evidence, finish decisions and defeat the boss', () => {
  const s = M.create(); s.explorer = true;
  const walkTo = target => {
    for (let i = 0; i < 1600 && Math.abs(s.player.x - target) > 6; i++) {
      tick(s, {right: s.player.x < target, left: s.player.x > target, attack: true});
    }
    assert.ok(Math.abs(s.player.x - target) <= 6, `unreachable target ${target}`);
  };
  for (let step = 0; step < M.beacons.length; step++) {
    walkTo(M.beacons[step].x);
    assert.equal(M.nearBeacon(s).step, step);
    assert.equal(M.canAnswer(s, step), true);
    assert.equal(M.answer(s, step, [1, 0, 2][step]).ok, true);
  }
  walkTo(3400);
  const boss = s.enemies.find(e => e.boss);
  for (let i = 0; i < 1200 && !boss.dead; i++) {
    const dx = boss.x - s.player.x;
    tick(s, {right: dx > 80, left: dx < -80, attack: true});
  }
  assert.equal(boss.dead, true); assert.equal(s.bossDefeated, true);
  assert.ok(s.level > 1); assert.equal(s.hp, s.maxHp);
  for (let i = 0; i < 240 && !s.won; i++) tick(s, {right: true});
  assert.equal(s.won, true);
});
process.stdout.write(`PASS Intel Grove: ${checks} deterministic model checks\n`);
