import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { translationTask, gradeTranslation } from '../docs/translate.js';

const cards = JSON.parse(readFileSync(new URL('../docs/cards.json', import.meta.url)));
const ok = cards.map(translationTask).filter(Boolean);
assert.ok(ok.length > 600, `most public cards are sentence-translatable, got ${ok.length}`);
for (const t of ok.slice(0, 50)) assert.ok(!t.es.includes('____'));

assert.deepEqual(
  translationTask({ sentence: 'Vamos a ____ el buen tiempo para dar un paseo.', target: 'aprovechar', translation: 'Wir nutzen das schöne Wetter für einen Spaziergang.' }),
  { es: 'Vamos a aprovechar el buen tiempo para dar un paseo.', de: 'Wir nutzen das schöne Wetter für einen Spaziergang.' },
);
// gloss cards, truncated cards and multi-slash targets are not sentence translations
assert.equal(translationTask({ sentence: 'Spanisch für „fliehen“: ____', target: 'huir', translation: 'fliehen' }), null);
assert.equal(translationTask({ sentence: 'desde; ____ hace', target: 'desde', translation: 'seit; seit (Zeitdauer)' }), null);
assert.equal(translationTask({ sentence: '... ____ ...', target: 'dárselo', translation: '... es ihm geben ...' }), null);
assert.equal(translationTask({ sentence: 'Los ____ van bien hoy', target: 'los/todas', translation: 'Alle gehen heute gut' }), null);

const exp = 'Tengo que informarme antes de decidir.';
assert.equal(gradeTranslation('tengo que informarme antes de decidir', exp).kind, 'exact');       // case / punctuation
assert.equal(gradeTranslation('¿Tengo que informarme antes de decidir?', exp).kind, 'exact');
assert.equal(gradeTranslation('Tengo que informarme antes de decidír.', exp).kind, 'accent');
assert.equal(gradeTranslation('Tengo que informarme antes de decidr.', exp).kind, 'close');       // typo
assert.equal(gradeTranslation('Debo investigar antes de elegir.', exp).kind, 'wrong');
console.log('translate tests OK;', ok.length, 'of', cards.length, 'public cards are translatable');
