// Lightweight FSRS-5 Spaced Repetition Engine for browser/PWA (localStorage)
export const Rating = { Again: 1, Hard: 2, Good: 3, Easy: 4 };

const W = [0.40255, 1.18385, 3.173, 15.69105, 7.1949, 0.5345, 1.4604, 0.0046, 1.54575, 0.1192, 1.01925, 1.9395, 0.11, 0.29605, 2.2698, 0.2315, 2.9898, 0.51655, 0.6621];
const FACTOR = 19 / 81;
const DECAY = -0.5;

function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

export function retrievability(card, nowMs = Date.now()) {
  if (!card || !card.reps || !card.stability || !card.lastReview) return null;
  const elapsedDays = Math.max(0, (nowMs - card.lastReview) / 86400000);
  return Math.pow(1 + FACTOR * (elapsedDays / card.stability), DECAY);
}

function initStability(rating) {
  return Math.max(0.1, W[rating - 1]);
}

function initDifficulty(rating) {
  return clamp(W[4] - Math.exp(W[5] * (rating - 1)) + 1, 1, 10);
}

function nextDifficulty(d, rating) {
  const delta = -W[6] * (rating - 3);
  const dNext = d + delta * (10 - d) / 9;
  const d0 = initDifficulty(Rating.Easy);
  return clamp(W[7] * d0 + (1 - W[7]) * dNext, 1, 10);
}

function nextRecallStability(d, s, r, rating) {
  const hardPenalty = rating === Rating.Hard ? W[15] : 1;
  const easyBonus = rating === Rating.Easy ? W[16] : 1;
  return s * (1 + Math.exp(W[8]) * (11 - d) * Math.pow(s, -W[9]) * (Math.exp((1 - r) * W[10]) - 1) * hardPenalty * easyBonus);
}

function nextForgetStability(d, s, r) {
  return Math.min(s, W[11] * Math.pow(d, -W[12]) * (Math.pow(s + 1, W[13]) - 1) * Math.exp((1 - r) * W[14]));
}

export function reviewCard(prev, rating, nowMs = Date.now(), intervalMult = 1) {
  const card = prev ? { ...prev } : { reps: 0, lapses: 0, correct: 0, stability: 0, difficulty: 5, due: nowMs, lastReview: 0 };
  if (card.reps === 0) {
    card.first = nowMs;
    card.stability = initStability(rating);
    card.difficulty = initDifficulty(rating);
  } else {
    const r = retrievability(card, nowMs) ?? 0.9;
    card.difficulty = nextDifficulty(card.difficulty, rating);
    card.stability = rating === Rating.Again
      ? Math.max(0.1, nextForgetStability(card.difficulty, card.stability, r))
      : Math.max(0.1, nextRecallStability(card.difficulty, card.stability, r, rating));
  }
  card.reps += 1;
  if (rating === Rating.Again) {
    card.lapses += 1;
    card.due = nowMs + 60 * 1000; // 1 minute relearn
  } else {
    card.correct += 1;
    const intervalDays = Math.max(1 / 24, card.stability * 0.9 * intervalMult); // ~90% retention target
    card.due = nowMs + intervalDays * 86400000;
  }
  card.lastReview = nowMs;
  return card;
}
