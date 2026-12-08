"""Adaptive-learning helpers for the laptop app - port of docs/adapt.js (same constants)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

DAILY_NEW_LIMIT = 30
BONUS_NEW_STEP = 10
HEALTH_WINDOW = 20
WEAK_MIN_N = 6
STRONG_MIN_N = 10
WEAK_ACC = 0.75
STRONG_ACC = 0.92
WEAK_INTERVAL_MULT = 0.7
STRONG_INTERVAL_MULT = 1.15
BOOSTER_R = 0.85


def day_start_ts(now: datetime | None = None) -> float:
    """Local midnight as a UTC timestamp (seconds)."""
    now = (now or datetime.now()).astimezone()
    return now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def iso_to_ts(val: str) -> float:
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return 0.0


def new_today(first_review_ts: dict[str, float], now: datetime | None = None) -> int:
    """first_review_ts: slug -> timestamp of its first answer (only cards with reps > 0)."""
    start = day_start_ts(now)
    return sum(1 for t in first_review_ts.values() if t >= start)


def node_health(reviews_newest_first: list[tuple[str, bool]], node_of: Callable[[str], str | None]) -> dict[str, dict]:
    """reviews: (slug, ok), newest first. First exposure of a card is not a recall test and is skipped."""
    seen: set[str] = set()
    repeats_oldest_first: list[tuple[str, bool]] = []
    for slug, ok in reversed(reviews_newest_first):
        if slug not in seen:
            seen.add(slug)
            continue
        repeats_oldest_first.append((slug, ok))
    per_node: dict[str, list[int]] = {}
    for slug, ok in reversed(repeats_oldest_first):  # newest first
        nid = node_of(slug)
        if not nid:
            continue
        h = per_node.setdefault(nid, [0, 0])
        if h[0] >= HEALTH_WINDOW:
            continue
        h[0] += 1
        h[1] += 1 if ok else 0
    out: dict[str, dict] = {}
    for nid, (n, ok) in per_node.items():
        acc = ok / n if n else 1.0
        status = "ok"
        if n >= WEAK_MIN_N and acc < WEAK_ACC:
            status = "weak"
        elif n >= STRONG_MIN_N and acc >= STRONG_ACC:
            status = "strong"
        out[nid] = {"n": n, "acc": acc, "status": status}
    return out


def interval_multiplier(status: str | None) -> float:
    if status == "weak":
        return WEAK_INTERVAL_MULT
    if status == "strong":
        return STRONG_INTERVAL_MULT
    return 1.0
