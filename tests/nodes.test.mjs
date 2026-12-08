import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { assignNodes, buildNodesMeta, CORE_NODES, WORD_BAND_SIZE } from '../docs/nodes.js';

const cards = JSON.parse(readFileSync(new URL('../docs/cards.json', import.meta.url)));
const nodeMap = assignNodes(cards);
assert.equal(nodeMap.size, cards.length, 'every card has a node');

const { meta } = buildNodesMeta(nodeMap);
const byId = new Map(meta.map(m => [m[0], m]));
const counts = new Map();
for (const nid of nodeMap.values()) counts.set(nid, (counts.get(nid) || 0) + 1);
for (const nid of counts.keys()) assert.ok(byId.has(nid), `node ${nid} has meta`);

// grammar, vocabulary bands, chunks and topics are independent (no prerequisites)
for (const [id, track, , pre] of meta) {
  if (['G', 'W', 'C', 'T'].includes(track)) assert.deepEqual(pre, [], `${id} must be independent`);
}
// vocabulary is split into bands of roughly WORD_BAND_SIZE
const bands = [...counts].filter(([k]) => k.startsWith('w_'));
assert.ok(bands.length >= 8, `expected >=8 vocab bands, got ${bands.length}`);
for (const [k, n] of bands) assert.ok(n <= WORD_BAND_SIZE, `${k} has ${n} > ${WORD_BAND_SIZE}`);
// topic areas exist
for (const t of ['t_alltag', 't_madrid', 't_business', 't_quant', 't_tech']) assert.ok(counts.get(t) > 0, t);
// notes chain is kept
assert.deepEqual(byId.get('n_b1')[3], ['n_a2']);

console.log([...counts].sort().map(([k, n]) => `${k}:${n}`).join(' '));
console.log('nodes tests OK; static nodes', CORE_NODES.length, 'total nodes with cards', counts.size);
