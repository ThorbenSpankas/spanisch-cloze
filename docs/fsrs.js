// Exact FSRS-6 Spaced Repetition Engine for browser/PWA — 1:1 port of official py-fsrs (scheduler.py).
// Parity against py-fsrs is verified by tests/test_fsrs_parity.py (< 1e-9 on S/D/R, exact ms on due).

export const Rating = { Again: 1, Hard: 2, Good: 3, Easy: 4 };
export const State = { Learning: 1, Review: 2, Relearning: 3 };

// Official FSRS-6 default 21 parameters (identical to py-fsrs DEFAULT_PARAMETERS)
export const W = [
  0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001,
  1.8722, 0.1666, 0.796, 1.4835, 0.0614, 0.2629, 1.6483, 0.6014,
  1.8729, 0.5425, 0.0912, 0.0658, 0.1542,
];

const STABILITY_MIN = 0.001;
const MIN_DIFFICULTY = 1.0;
const MAX_DIFFICULTY = 10.0;
const DESIRED_RETENTION = 0.9;
const MAXIMUM_INTERVAL = 36500;
const DAY_MS = 86400000;
const LEARNING_STEPS_MS = [60 * 1000, 10 * 60 * 1000]; // 1 min, 10 min
const RELEARNING_STEPS_MS = [10 * 60 * 1000];          // 10 min

const DECAY = -W[20];
const FACTOR = Math.pow(0.9, 1 / DECAY) - 1;

function clampDifficulty(d) {
  return Math.min(Math.max(d, MIN_DIFFICULTY), MAX_DIFFICULTY);
}

function clampStability(s) {
  return Math.max(s, STABILITY_MIN);
}

// Python round() uses round-half-to-even (banker's rounding); match it for exact parity.
function roundHalfToEven(x) {
  const f = Math.floor(x);
  const diff = x - f;
  if (diff > 0.5) return f + 1;
  if (diff < 0.5) return f;
  return f % 2 === 0 ? f : f + 1;
}

export function retrievability(card, nowMs = Date.now()) {
  if (!card || !card.reps || !card.stability || !card.lastReview) return null;
  const elapsedDays = Math.max(0, Math.floor((nowMs - card.lastReview) / DAY_MS));
  return Math.pow(1 + (FACTOR * elapsedDays) / card.stability, DECAY);
}

function initialStability(rating) {
  return clampStability(W[rating - 1]);
}

function initialDifficulty(rating, clamp = true) {
  const d = W[4] - Math.exp(W[5] * (rating - 1)) + 1;
  return clamp ? clampDifficulty(d) : d;
}

function shortTermStability(s, rating) {
  let inc = Math.exp(W[17] * (rating - 3 + W[18])) * Math.pow(s, -W[19]);
  if (rating === Rating.Hard || rating === Rating.Good || rating === Rating.Easy) {
    inc = Math.max(inc, 1.0);
  }
  return clampStability(s * inc);
}

function nextDifficulty(d, rating) {
  const arg1 = initialDifficulty(Rating.Easy, false);
  const delta = -(W[6] * (rating - 3));
  const arg2 = d + ((10.0 - d) * delta) / 9.0;
  return clampDifficulty(W[7] * arg1 + (1 - W[7]) * arg2);
}

function nextForgetStability(d, s, r) {
  const longTerm =
    W[11] *
    Math.pow(d, -W[12]) *
    (Math.pow(s + 1, W[13]) - 1) *
    Math.exp((1 - r) * W[14]);
  const shortTerm = s / Math.exp(W[17] * W[18]);
  return Math.min(longTerm, shortTerm);
}

function nextRecallStability(d, s, r, rating) {
  const hardPenalty = rating === Rating.Hard ? W[15] : 1;
  const easyBonus = rating === Rating.Easy ? W[16] : 1;
  return (
    s *
    (1 +
      Math.exp(W[8]) *
        (11 - d) *
        Math.pow(s, -W[9]) *
        (Math.exp((1 - r) * W[10]) - 1) *
        hardPenalty *
        easyBonus)
  );
}

function nextStability(d, s, r, rating) {
  const nextS =
    rating === Rating.Again
      ? nextForgetStability(d, s, r)
      : nextRecallStability(d, s, r, rating);
  return clampStability(nextS);
}

function nextIntervalDays(s, desiredRetention = DESIRED_RETENTION) {
  const raw = (s / FACTOR) * (Math.pow(desiredRetention, 1 / DECAY) - 1);
  return Math.min(Math.max(roundHalfToEven(raw), 1), MAXIMUM_INTERVAL);
}

function inferLegacyState(prev) {
  if (!prev || !prev.reps) return { state: State.Learning, step: 0 };
  if (prev.state === State.Learning || prev.state === State.Review || prev.state === State.Relearning) {
    return {
      state: prev.state,
      step: prev.state === State.Review ? null : (prev.step ?? 0),
    };
  }
  // Legacy cards synced before FSRS-6 state/step fields existed
  const isReview = (prev.stability || 0) >= 0.5 && (prev.due - prev.lastReview) >= 3600000;
  return isReview ? { state: State.Review, step: null } : { state: State.Learning, step: 1 };
}

export function reviewCard(prev, rating, nowMs = Date.now(), intervalMult = 1) {
  const legacy = inferLegacyState(prev);
  const card = prev
    ? { ...prev, state: legacy.state, step: legacy.step }
    : {
        reps: 0,
        lapses: 0,
        correct: 0,
        stability: 0,
        difficulty: 0,
        state: State.Learning,
        step: 0,
        due: nowMs,
        lastReview: 0,
      };

  const isFirst = card.reps === 0 || !card.stability || !card.difficulty;
  if (card.reps === 0) card.first = nowMs;

  const daysSinceLast = card.lastReview ? Math.floor((nowMs - card.lastReview) / DAY_MS) : null;
  let nextIntervalMs = 0;

  if (card.state === State.Learning) {
    if (isFirst) {
      card.stability = initialStability(rating);
      card.difficulty = initialDifficulty(rating, true);
    } else if (daysSinceLast !== null && daysSinceLast < 1) {
      card.stability = shortTermStability(card.stability, rating);
      card.difficulty = nextDifficulty(card.difficulty, rating);
    } else {
      const r = retrievability(card, nowMs) ?? 0.9;
      card.stability = nextStability(card.difficulty, card.stability, r, rating);
      card.difficulty = nextDifficulty(card.difficulty, rating);
    }

    if (
      LEARNING_STEPS_MS.length === 0 ||
      (card.step >= LEARNING_STEPS_MS.length && rating !== Rating.Again)
    ) {
      card.state = State.Review;
      card.step = null;
      nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
    } else if (rating === Rating.Again) {
      card.step = 0;
      nextIntervalMs = LEARNING_STEPS_MS[0];
    } else if (rating === Rating.Hard) {
      if (card.step === 0 && LEARNING_STEPS_MS.length === 1) {
        nextIntervalMs = LEARNING_STEPS_MS[0] * 1.5;
      } else if (card.step === 0 && LEARNING_STEPS_MS.length >= 2) {
        nextIntervalMs = (LEARNING_STEPS_MS[0] + LEARNING_STEPS_MS[1]) / 2;
      } else {
        nextIntervalMs = LEARNING_STEPS_MS[card.step];
      }
    } else if (rating === Rating.Good) {
      if (card.step + 1 === LEARNING_STEPS_MS.length) {
        card.state = State.Review;
        card.step = null;
        nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
      } else {
        card.step += 1;
        nextIntervalMs = LEARNING_STEPS_MS[card.step];
      }
    } else if (rating === Rating.Easy) {
      card.state = State.Review;
      card.step = null;
      nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
    }
  } else if (card.state === State.Review) {
    if (daysSinceLast !== null && daysSinceLast < 1) {
      card.stability = shortTermStability(card.stability, rating);
    } else {
      const r = retrievability(card, nowMs) ?? 0.9;
      card.stability = nextStability(card.difficulty, card.stability, r, rating);
    }
    card.difficulty = nextDifficulty(card.difficulty, rating);

    if (rating === Rating.Again) {
      if (RELEARNING_STEPS_MS.length === 0) {
        nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
      } else {
        card.state = State.Relearning;
        card.step = 0;
        nextIntervalMs = RELEARNING_STEPS_MS[0];
      }
    } else {
      nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
    }
  } else if (card.state === State.Relearning) {
    if (daysSinceLast !== null && daysSinceLast < 1) {
      card.stability = shortTermStability(card.stability, rating);
      card.difficulty = nextDifficulty(card.difficulty, rating);
    } else {
      const r = retrievability(card, nowMs) ?? 0.9;
      card.stability = nextStability(card.difficulty, card.stability, r, rating);
      card.difficulty = nextDifficulty(card.difficulty, rating);
    }

    if (
      RELEARNING_STEPS_MS.length === 0 ||
      (card.step >= RELEARNING_STEPS_MS.length && rating !== Rating.Again)
    ) {
      card.state = State.Review;
      card.step = null;
      nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
    } else if (rating === Rating.Again) {
      card.step = 0;
      nextIntervalMs = RELEARNING_STEPS_MS[0];
    } else if (rating === Rating.Hard) {
      if (card.step === 0 && RELEARNING_STEPS_MS.length === 1) {
        nextIntervalMs = RELEARNING_STEPS_MS[0] * 1.5;
      } else if (card.step === 0 && RELEARNING_STEPS_MS.length >= 2) {
        nextIntervalMs = (RELEARNING_STEPS_MS[0] + RELEARNING_STEPS_MS[1]) / 2;
      } else {
        nextIntervalMs = RELEARNING_STEPS_MS[card.step];
      }
    } else if (rating === Rating.Good) {
      if (card.step + 1 === RELEARNING_STEPS_MS.length) {
        card.state = State.Review;
        card.step = null;
        nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
      } else {
        card.step += 1;
        nextIntervalMs = RELEARNING_STEPS_MS[card.step];
      }
    } else if (rating === Rating.Easy) {
      card.state = State.Review;
      card.step = null;
      nextIntervalMs = nextIntervalDays(card.stability) * DAY_MS;
    }
  }

  // Area health multiplier only adjusts Review-state schedule (min 1 day), matching app.py
  if (rating !== Rating.Again && intervalMult !== 1 && card.state === State.Review) {
    nextIntervalMs = Math.max(DAY_MS, Math.round(nextIntervalMs * intervalMult));
  }

  card.reps += 1;
  if (rating === Rating.Again) card.lapses += 1;
  else card.correct += 1;

  card.due = nowMs + nextIntervalMs;
  card.lastReview = nowMs;
  return card;
}
