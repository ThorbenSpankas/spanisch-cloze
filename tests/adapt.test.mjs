import assert from 'node:assert/strict';
import { newToday, nodeHealth, intervalMultiplier, firstTs, dayStart } from '../docs/adapt.js';
import { reviewCard, Rating } from '../docs/fsrs.js';

const now = new Date(2026, 11, 8, 14, 0).getTime();
const today = dayStart(now);
const H = 3600e3, D = 24 * H;

// newToday: card.first wins; legacy falls back to review log
const cards = {
  a: { reps: 2, first: today + H },
  b: { reps: 3, first: today - D },
  c: { reps: 1 },            // legacy, review today
  d: { reps: 5 },            // legacy, review yesterday only
  e: { reps: 0 },
};
const reviews = [
  { id: 'c', ok: true, ts: today + 2 * H },
  { id: 'd', ok: true, ts: today - H },
];
assert.equal(newToday(cards, reviews, now), 2); // a + c
assert.equal(firstTs('zz', undefined, reviews), 0);

// nodeHealth: exposures excluded, weak/strong classification, window
const mk = (id, ok, ts) => ({ id, ok, ts });
const nodeOf = id => (id.startsWith('w') ? 'N_weak' : id.startsWith('s') ? 'N_strong' : 'N_ok');
const log = []; // newest first -> build oldest first then reverse
let t = 0;
const push = (id, ok) => log.push(mk(id, ok, ++t));
for (let i = 0; i < 8; i++) { push('w' + i, false); }                 // 8 exposures, ignored
for (let i = 0; i < 8; i++) { push('w' + i, i < 3); }                 // 3/8 repeats ok => weak
for (let i = 0; i < 12; i++) { push('s' + i, true); }                 // exposures
for (let i = 0; i < 12; i++) { push('s' + i, true); }                 // 12/12 => strong
for (let i = 0; i < 4; i++) { push('o' + i, true); push('o' + i, false); } // 4 repeats only => ok (n<6)
const health = nodeHealth(log.reverse(), nodeOf);
assert.equal(health.get('N_weak').status, 'weak');
assert.equal(health.get('N_weak').n, 8);
assert.equal(health.get('N_strong').status, 'strong');
assert.equal(health.get('N_ok').status, 'ok');

// intervals: multiplier only changes due, never stability
const base = reviewCard(undefined, Rating.Good, now);
const weak = reviewCard(undefined, Rating.Good, now, intervalMultiplier('weak'));
const strong = reviewCard(undefined, Rating.Good, now, intervalMultiplier('strong'));
assert.equal(weak.stability, base.stability);
assert.ok(weak.due < base.due && base.due < strong.due);
const again = reviewCard(base, Rating.Again, now + D, intervalMultiplier('strong'));
assert.equal(again.due, now + D + 60e3);
assert.equal(base.first, now);
console.log('adapt tests OK');
