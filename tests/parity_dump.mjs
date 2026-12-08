// Helper for tests/test_parity.py: reads [{id,category,cefr}] from argv[2], prints {id: node}.
import { readFileSync } from 'node:fs';
import { assignNodes, buildNodesMeta } from '../docs/nodes.js';

const cards = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const nodeMap = assignNodes(cards);
const { meta } = buildNodesMeta(nodeMap);
console.log(JSON.stringify({ nodes: Object.fromEntries(nodeMap), meta: meta.map(m => [m[0], m[1], m[2]]) }));
