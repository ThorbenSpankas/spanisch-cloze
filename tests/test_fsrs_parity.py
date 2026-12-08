"""Strict mathematical parity test: docs/fsrs.js vs official py-fsrs (FSRS-6).

Run: .venv/bin/python tests/test_fsrs_parity.py
"""

from __future__ import annotations

import json
import random
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from fsrs import Card, Rating, Scheduler, State

ROOT = Path(__file__).resolve().parent.parent
sched = Scheduler(enable_fuzzing=False)

rng = random.Random(42)
BASE_MS = int(datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)

# Build 60 diverse review sequences:
# - explicit edge cases (same-day relearn, 5x Again then 3x Good like mt_local-src-0808, Hard/Easy paths)
# - 55 randomized sequences mixing short (30s..6h) and long (1d..25d) gaps across all 4 ratings
sequences: list[list[list[int]]] = [
    # 1. mt_local-src-0808 regression: 5 errors, then 3x Good
    [
        [1, BASE_MS],
        [1, BASE_MS + 15 * 3600_000],
        [1, BASE_MS + 23 * 3600_000],
        [1, BASE_MS + 23 * 3600_000 + 6 * 60_000],
        [1, BASE_MS + 36 * 3600_000],
        [3, BASE_MS + 36 * 3600_000 + 84_000],
        [3, BASE_MS + 36 * 3600_000 + 12 * 60_000],
        [3, BASE_MS + 60 * 3600_000],
    ],
    # 2. Pure Good graduation + Review + Again + Relearn graduation
    [
        [3, BASE_MS],
        [3, BASE_MS + 10 * 60_000],
        [3, BASE_MS + 4 * 86400_000],
        [1, BASE_MS + 12 * 86400_000],
        [3, BASE_MS + 12 * 86400_000 + 10 * 60_000],
        [3, BASE_MS + 14 * 86400_000],
    ],
    # 3. Easy right away, then Hard, then Again, then Hard in Relearning
    [
        [4, BASE_MS],
        [2, BASE_MS + 8 * 86400_000],
        [1, BASE_MS + 15 * 86400_000],
        [2, BASE_MS + 15 * 86400_000 + 10 * 60_000],
        [3, BASE_MS + 15 * 86400_000 + 25 * 60_000],
    ],
    # 4. Hard at step 0, Good at step 0, Good at step 1, same-day review in Review state
    [
        [2, BASE_MS],
        [3, BASE_MS + 5 * 60_000],
        [3, BASE_MS + 15 * 60_000],
        [3, BASE_MS + 2 * 3600_000],
        [2, BASE_MS + 5 * 86400_000],
    ],
    # 5. Same-day multiple Again -> Good -> Good
    [
        [1, BASE_MS],
        [1, BASE_MS + 60_000],
        [3, BASE_MS + 120_000],
        [3, BASE_MS + 720_000],
    ],
]

for _ in range(55):
    t = BASE_MS
    seq = []
    for _step in range(rng.randint(5, 12)):
        r = rng.choice([1, 2, 3, 4])
        seq.append([r, t])
        if rng.random() < 0.45:
            t += rng.randint(30, 18000) * 1000  # 30s..5h (same-day)
        else:
            t += rng.randint(1, 25) * 86400_000 + rng.randint(0, 43200) * 1000
    sequences.append(seq)

with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(sequences, f)
    tmp_path = f.name

js_results = json.loads(
    subprocess.check_output(["node", str(ROOT / "tests" / "fsrs_parity_dump.mjs"), tmp_path], text=True)
)

total_steps = 0
for s_idx, (seq, js_seq) in enumerate(zip(sequences, js_results)):
    py_card = Card()
    for step_idx, ((rating_int, ts_ms), js_step) in enumerate(zip(seq, js_seq)):
        dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
        py_r_before = sched.get_card_retrievability(py_card, dt) if py_card.last_review else None
        py_card, _ = sched.review_card(py_card, Rating(rating_int), review_datetime=dt)

        assert js_step["state"] == py_card.state.value, (s_idx, step_idx, js_step, py_card)
        assert js_step["step"] == py_card.step, (s_idx, step_idx, js_step, py_card)
        assert abs(js_step["stability"] - py_card.stability) < 1e-9, (s_idx, step_idx, js_step["stability"], py_card.stability)
        assert abs(js_step["difficulty"] - py_card.difficulty) < 1e-9, (s_idx, step_idx, js_step["difficulty"], py_card.difficulty)
        py_due_ms = int(round(py_card.due.timestamp() * 1000))
        assert js_step["due"] == py_due_ms, (s_idx, step_idx, js_step["due"], py_due_ms)
        if py_r_before is not None:
            assert abs(js_step["rBefore"] - py_r_before) < 1e-9, (s_idx, step_idx, js_step["rBefore"], py_r_before)
        total_steps += 1

# Verify regression sequence #0: after 2x Good in Learning, card graduates to Review with >= 1 full day interval
grad = js_results[0][6]
assert grad["state"] == State.Review.value and grad["step"] is None
assert (grad["due"] - sequences[0][6][1]) >= 86400_000, f"expected >=1d after graduating, got {grad}"

print(f"FSRS-6 parity OK: {len(sequences)} sequences, {total_steps} review steps (S/D/R < 1e-9, due exact ms)")
