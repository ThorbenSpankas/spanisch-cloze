// Helper for tests/test_fsrs_parity.py: executes review sequences in docs/fsrs.js.
import { readFileSync } from 'node:fs';
import { reviewCard, retrievability } from '../docs/fsrs.js';

const sequences = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const out = sequences.map(seq => {
  let card = undefined;
  return seq.map(([rating, tsMs]) => {
    const rBefore = card ? retrievability(card, tsMs) : null;
    card = reviewCard(card, rating, tsMs);
    return {
      state: card.state,
      step: card.step,
      stability: card.stability,
      difficulty: card.difficulty,
      due: card.due,
      rBefore,
    };
  });
});
console.log(JSON.stringify(out));
