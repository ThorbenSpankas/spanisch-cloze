// Helper for tests/test_parity_translate.py: argv[2] = {cards:[{sentence,target,translation,hint}], pairs:[[answer,expected]]}
import { readFileSync } from 'node:fs';
import { translationTask, gradeTranslation } from '../docs/translate.js';

const { cards, pairs } = JSON.parse(readFileSync(process.argv[2], 'utf8'));
console.log(JSON.stringify({
  tasks: cards.map(c => translationTask(c)),
  grades: pairs.map(([a, e]) => { const g = gradeTranslation(a, e); return [g.kind, g.ok, Math.round(g.ratio * 1e6) / 1e6]; }),
}));
