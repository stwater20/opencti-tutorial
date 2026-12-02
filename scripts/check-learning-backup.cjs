'use strict';
// Pure backup format/merge checks. The browser VM suite checks file.size in bytes.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { empty, parseBackup, mergeProgress, backupJSON, MAX_BACKUP_BYTES } = require('../assets/achievements.js');
const ids = JSON.parse(fs.readFileSync(path.join(__dirname, '../content/chapters.json'), 'utf8')).map(c => c.slug);
const date = new Date('2026-12-02T00:00:00.000Z');
const envelope = progress => ({ format: 'sectools-opencti-learning', version: 1, progress });
const parse = value => parseBackup(JSON.stringify(value), ids);
const original = { version: 1, read: [ids[0], ids[2]], practice: ['docker'], secret: 'not exported' };
const serialized = backupJSON(original, ids, date);
const exported = JSON.parse(serialized);
assert.deepEqual(Object.keys(exported).sort(), ['exportedAt', 'format', 'progress', 'version']);
assert.equal(exported.exportedAt, date.toISOString());
assert.deepEqual(Object.keys(exported.progress).sort(), ['practice', 'read']);
assert.equal(serialized.includes('secret'), false);
assert.deepEqual(parseBackup(serialized, ids), {
  state: { version: 1, read: [ids[0], ids[2]], practice: ['docker'] }, ignored: 0,
});
assert.deepEqual(parseBackup('\uFEFF' + serialized, ids), parseBackup(serialized, ids));
assert.deepEqual(parse(envelope({ read: [], practice: [] })).state, empty());

const dirty = envelope({
  read: [ids[0], ids[0], 'future-chapter', 'future-chapter', '<img src=x onerror=alert(1)>'],
  practice: ['docker', 'docker', 'future-practice'],
});
assert.deepEqual(parse(dirty), {
  state: { version: 1, read: [ids[0]], practice: ['docker'] }, ignored: 3,
});
// Unrecognized metadata cannot override the internal state schema or its whitelist.
assert.deepEqual(parse(envelope({ version: 2, read: [ids[1]], practice: ['sources'], extra: 'unused' })).state,
  { version: 1, read: [ids[1]], practice: ['sources'] });
assert.deepEqual(parse(JSON.parse('{"format":"sectools-opencti-learning","version":1,"progress":{"read":[],"practice":[],"__proto__":{"polluted":true}}}')).state, empty());
assert.equal({}.polluted, undefined);

for (const value of [
  null, [], {}, { format: 'other', version: 1, progress: { read: [], practice: [] } },
  { ...envelope({ read: [], practice: [] }), version: 2 },
  { ...envelope({ read: [], practice: [] }), version: '1' },
  envelope(null), envelope({ read: [], practice: null }), envelope({ read: 'all', practice: [] }),
  envelope({ read: [null], practice: [] }), envelope({ read: [], practice: [{}] }),
  envelope({ read: [123], practice: [] }), envelope({ read: ['x'.repeat(151)], practice: [] }),
  envelope({ read: Array(1001).fill(ids[0]), practice: [] }),
  envelope({ read: [], practice: Array(1001).fill('docker') }),
]) assert.throws(() => parse(value));
assert.throws(() => parseBackup('{broken', ids), /JSON/);
assert.throws(() => parseBackup(' '.repeat(MAX_BACKUP_BYTES + 1), ids), /太大/);
assert.throws(() => parseBackup(null, ids));
const atLimit = JSON.stringify(envelope({ read: [], practice: [] })).padEnd(MAX_BACKUP_BYTES, ' ');
assert.deepEqual(parseBackup(atLimit, ids).state, empty());

// Merge is an ordered union, not replacement; importing twice changes nothing.
const a = { version: 1, read: [ids[2], ids[0]], practice: ['sources'] };
const b = { version: 1, read: [ids[1], ids[0]], practice: ['docker', 'report'] };
const before = JSON.stringify([a, b]);
const expected = { version: 1, read: ids.slice(0, 3), practice: ['docker', 'sources', 'report'] };
assert.deepEqual(mergeProgress(a, b, ids), expected);
assert.deepEqual(mergeProgress(b, a, ids), expected);
assert.deepEqual(mergeProgress(mergeProgress(a, b, ids), b, ids), expected);
assert.equal(JSON.stringify([a, b]), before);
assert.deepEqual(mergeProgress(a, empty(), ids), { version: 1, read: [ids[0], ids[2]], practice: ['sources'] });
assert.deepEqual(mergeProgress(a, { version: 1, read: ['unknown'], practice: ['unknown'] }, ids),
  mergeProgress(a, empty(), ids));
console.log('PASS backup format: round trip, BOM, schema/version rejection, limits, deduplication, ignored IDs, metadata isolation and stable merge');
