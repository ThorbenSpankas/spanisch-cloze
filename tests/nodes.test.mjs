import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { assignNodes, buildNodesMeta, BAND_SIZE, ARCHIVE_BAND_SIZE } from '../docs/nodes.js';

const cards = JSON.parse(readFileSync(new URL('../docs/cards.json', import.meta.url)));
// synthetic private cards (same shape as the gist deck / laptop DB)
const priv = [];
for (let l = 7333; l < 7340; l++) for (let i = 1; i <= 4; i++) priv.push({ id: `notizen_${l}_${String(i).padStart(2, '0')}`, category: 'Notizen', cefr: 'B1' });
for (let i = 0; i < 95; i++) priv.push({ id: `mt_local-src-${String(i).padStart(4, '0')}`, category: 'Michel Thomas (Vokabeln)', cefr: 'A2' });
for (let i = 0; i < 10; i++) priv.push({ id: `fill_X_${i}`, category: 'Michel Thomas (Texte)', cefr: 'B1' });
for (let i = 0; i < 5; i++) priv.push({ id: `apkg_${i}`, category: 'Alle Quellen (Mix)', cefr: 'B1' });
const all = [...cards, ...priv];

const nodeMap = assignNodes(all);
assert.equal(nodeMap.size, all.length, 'every card has a node');
const { meta } = buildNodesMeta(nodeMap);
const byId = new Map(meta.map(m => [m[0], m]));
const counts = new Map();
for (const nid of nodeMap.values()) counts.set(nid, (counts.get(nid) || 0) + 1);
for (const nid of counts.keys()) assert.ok(byId.has(nid), `node ${nid} has meta`);

// no prerequisites anywhere
for (const [id, , , pre] of meta) assert.deepEqual(pre, [], `${id} must be independent`);
// vocabulary + chunk bands are small and grouped by content
for (const [k, n] of counts) if (/^(w|c)_[a-z]+_\d+$/.test(k)) assert.ok(n <= BAND_SIZE, `${k} has ${n}`);
const vocabGroups = new Set([...counts.keys()].filter(k => k.startsWith('w_')).map(k => k.replace(/_\d+$/, '')));
assert.equal(vocabGroups.size, 8, 'eight vocabulary groups');
const chunkGroups = new Set([...counts.keys()].filter(k => /^c_[a-z]+_\d+$/.test(k)).map(k => k.replace(/_\d+$/, '')));
assert.equal(chunkGroups.size, 5, 'five chunk groups');
for (const t of ['t_alltag', 't_madrid', 't_business', 't_quant', 't_tech']) assert.ok(counts.get(t) > 0, t);
// notes: 7 lessons -> 3 bands (3+3+1 lessons)
assert.deepEqual([...counts].filter(([k]) => k.startsWith('n_l_')).map(([, n]) => n).sort((a, b) => a - b), [4, 12, 12]);
// archive: independent source groups, bands of ARCHIVE_BAND_SIZE
assert.equal(counts.get('a_v_01') + counts.get('a_v_02') + (counts.get('a_v_03') || 0), 95);
assert.ok(counts.get('a_v_01') <= ARCHIVE_BAND_SIZE + 1);
assert.equal(byId.get('a_t_01')[1], 'A_t');
assert.equal(byId.get('a_m_01')[1], 'A_m');

console.log([...counts].sort().map(([k, n]) => `${k}:${n}`).join(' '));
console.log('nodes tests OK; nodes with cards:', counts.size);
