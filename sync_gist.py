#!/usr/bin/env python3
"""Bidirectional FSRS sync against a private GitHub Gist (stored outside Git)."""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fsrs import Card

CONFIG_PATH = Path.home() / ".config" / "spanisch-trainer" / "sync.json"
GIST_FILENAME = "spanisch_fsrs_sync.json"
CUSTOM_CARDS_API_URL = "https://api.github.com/repos/ThorbenSpankas/spanisch-cloze/contents/custom_cards.json"

_cached_gh_token: str | None = None
_sync_locks: dict[int, asyncio.Lock] = {}
_last_status: dict[str, Any] = {
    "ok": None,
    "configured": False,
    "cards_total": 0,
    "reviews_total": 0,
    "last_sync": None,
    "error": None,
}


def _get_sync_lock() -> asyncio.Lock:
    loop_id = id(asyncio.get_running_loop())
    lock = _sync_locks.get(loop_id)
    if lock is None:
        lock = asyncio.Lock()
        _sync_locks[loop_id] = lock
    return lock


def _iso_to_ms(val: str | None) -> int:
    if not val:
        return 0
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(round(dt.timestamp() * 1000))
    except Exception:
        return 0


def _ms_to_iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).isoformat()


def load_sync_config() -> tuple[str | None, str | None]:
    """Read gist_id and token from ~/.config/spanisch-trainer/sync.json or gh CLI."""
    global _cached_gh_token
    if not CONFIG_PATH.exists():
        return None, None
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None, None

    gist_id = str(cfg.get("gist_id") or "").strip() or None
    if not gist_id:
        return None, None

    token = str(cfg.get("token") or "").strip() or os.environ.get("SPANISCH_GIST_TOKEN", "").strip()
    if not token:
        if _cached_gh_token:
            token = _cached_gh_token
        else:
            try:
                token = subprocess.check_output(["gh", "auth", "token"], text=True, timeout=5).strip()
                if token:
                    _cached_gh_token = token
            except Exception:
                token = ""
    return gist_id, (token or None)


def export_local_state(conn: sqlite3.Connection) -> dict[str, Any]:
    """Export reviewed concepts and recent reviews into the shared Gist JSON format."""
    rows = conn.execute(
        "SELECT slug, fsrs_json, due_ts, reps, lapses, correct_count FROM concepts WHERE reps > 0"
    ).fetchall()

    first_by_slug = {
        r["slug"]: _iso_to_ms(r["first_ts"])
        for r in conn.execute(
            "SELECT c.slug AS slug, MIN(r.ts) AS first_ts FROM reviews r JOIN concepts c ON c.id = r.concept_id GROUP BY c.slug"
        ).fetchall()
    }
    cards: dict[str, dict[str, Any]] = {}
    for r in rows:
        fsrs_data = json.loads(r["fsrs_json"])
        due_ms = int(round(float(r["due_ts"]) * 1000))
        last_ms = _iso_to_ms(fsrs_data.get("last_review")) or due_ms
        first_ms = first_by_slug.get(r["slug"]) or last_ms
        cards[r["slug"]] = {
            "reps": int(r["reps"]),
            "lapses": int(r["lapses"]),
            "correct": int(r["correct_count"]),
            "stability": float(fsrs_data.get("stability") or 0.0),
            "difficulty": float(fsrs_data.get("difficulty") or 5.0),
            "state": int(fsrs_data["state"]) if fsrs_data.get("state") in (1, 2, 3) else 2,
            "step": fsrs_data.get("step"),
            "due": due_ms,
            "lastReview": last_ms,
            "first": first_ms,
        }

    rev_rows = conn.execute(
        """
        SELECT c.slug, c.category, r.ts, r.is_correct, r.error_type
        FROM reviews r
        JOIN concepts c ON c.id = r.concept_id
        ORDER BY r.id DESC
        LIMIT 600
        """
    ).fetchall()
    reviews = [
        {
            "id": rv["slug"],
            "cat": rv["category"],
            "ok": bool(rv["is_correct"]),
            "errType": rv["error_type"],
            "ts": _iso_to_ms(rv["ts"]),
        }
        for rv in rev_rows
    ]

    return {
        "version": 1,
        "updated_at": int(time.time() * 1000),
        "cards": cards,
        "reviews": reviews,
    }


def merge_remote_into_db(conn: sqlite3.Connection, remote: dict[str, Any]) -> tuple[int, int]:
    """Merge newer remote card states and deduplicated reviews into local SQLite."""
    cards_updated = 0
    reviews_added = 0

    remote_cards = remote.get("cards") or {}
    if isinstance(remote_cards, dict):
        for slug, rc in remote_cards.items():
            if not isinstance(rc, dict):
                continue
            row = conn.execute(
                "SELECT id, fsrs_json, reps FROM concepts WHERE slug = ?",
                (slug,),
            ).fetchone()
            if not row:
                continue

            existing_fsrs = json.loads(row["fsrs_json"])
            local_reps = int(row["reps"])
            local_last_ms = _iso_to_ms(existing_fsrs.get("last_review")) if local_reps > 0 else 0
            remote_last_ms = int(rc.get("lastReview") or 0)
            remote_reps = int(rc.get("reps") or 0)
            if remote_reps <= 0 and remote_last_ms <= 0:
                continue

            if not (
                remote_last_ms > local_last_ms
                or (remote_last_ms == local_last_ms and remote_reps > local_reps)
            ):
                continue

            due_ms = int(rc.get("due") or remote_last_ms or int(time.time() * 1000))
            stability = max(0.001, float(rc.get("stability") or 0.1))
            difficulty = min(10.0, max(1.0, float(rc.get("difficulty") or 5.0)))
            raw_state = rc.get("state")
            if raw_state in (1, 2, 3):
                state_val = int(raw_state)
                step_val = None if state_val == 2 else (int(rc["step"]) if rc.get("step") is not None else 0)
            else:
                state_val = 2 if (stability >= 0.5 and (due_ms - remote_last_ms) >= 3600_000) else 1
                step_val = None if state_val == 2 else 1
            card_id = existing_fsrs.get("card_id") or int(remote_last_ms or time.time() * 1000)

            fsrs_dict = {
                "card_id": card_id,
                "state": state_val,
                "step": step_val,
                "stability": stability,
                "difficulty": difficulty,
                "due": _ms_to_iso(due_ms),
                "last_review": _ms_to_iso(remote_last_ms),
            }
            Card.from_dict(fsrs_dict)

            conn.execute(
                """
                UPDATE concepts
                SET fsrs_json = ?, due_ts = ?, reps = ?, lapses = ?, correct_count = ?
                WHERE id = ?
                """,
                (
                    json.dumps(fsrs_dict),
                    due_ms / 1000.0,
                    remote_reps,
                    int(rc.get("lapses") or 0),
                    int(rc.get("correct") or 0),
                    row["id"],
                ),
            )
            cards_updated += 1

    remote_reviews = remote.get("reviews") or []
    if isinstance(remote_reviews, list) and remote_reviews:
        existing_keys: set[tuple[str, int]] = set()
        for rv in conn.execute(
            "SELECT c.slug, r.ts FROM reviews r JOIN concepts c ON c.id = r.concept_id"
        ).fetchall():
            existing_keys.add((rv["slug"], _iso_to_ms(rv["ts"]) // 1000))

        slug_to_concept = {
            r["slug"]: (r["id"], r["target"])
            for r in conn.execute("SELECT id, slug, target FROM concepts").fetchall()
        }

        to_insert: list[dict[str, Any]] = []
        for rv in remote_reviews:
            if not isinstance(rv, dict):
                continue
            slug = str(rv.get("id") or "")
            ts_ms = int(rv.get("ts") or 0)
            if not slug or ts_ms <= 0 or slug not in slug_to_concept:
                continue
            key = (slug, ts_ms // 1000)
            if key in existing_keys:
                continue
            existing_keys.add(key)
            to_insert.append(rv)

        to_insert.sort(key=lambda item: int(item.get("ts") or 0))
        for rv in to_insert:
            slug = str(rv["id"])
            concept_id, target = slug_to_concept[slug]
            ts_ms = int(rv["ts"])
            ok = bool(rv.get("ok"))
            err_type = str(rv.get("errType") or ("none" if ok else "vocab"))
            rating = "Good" if ok else "Again"
            feedback = f"✓ {target}" if ok else f"✗ {target}"
            conn.execute(
                """
                INSERT INTO reviews (concept_id, ts, sentence, expected, user_answer, is_correct, rating, error_type, feedback)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    concept_id,
                    _ms_to_iso(ts_ms),
                    "",
                    target,
                    target if ok else "",
                    1 if ok else 0,
                    rating,
                    err_type,
                    feedback,
                ),
            )
            reviews_added += 1

    conn.commit()
    return cards_updated, reviews_added


def import_custom_cards_into_db(conn: sqlite3.Connection, items: list[dict[str, Any]]) -> int:
    """Import or update custom cards from GitHub custom_cards.json into SQLite without resetting FSRS."""
    if not isinstance(items, list):
        return 0

    added = 0
    now_ts = datetime.now(timezone.utc).timestamp()

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        target = str(item.get("target") or "").strip()
        sentence = str(item.get("sentence") or "").strip()
        if not target or "____" not in sentence:
            continue

        slug = str(item.get("id") or "").strip() or f"custom_{idx}_{target.lower()}"
        category = str(item.get("category") or "Unterricht").strip() or "Unterricht"
        cefr = str(item.get("cefr") or "B1").strip() or "B1"
        hint = str(item.get("hint") or "").strip()
        translation = str(item.get("translation") or hint).strip()
        prompt_goal = hint or translation

        existing = conn.execute(
            "SELECT id, category, cefr, target, hint, default_sentence, default_translation FROM concepts WHERE slug = ?",
            (slug,),
        ).fetchone()
        if not existing:
            conn.execute(
                """
                INSERT INTO concepts
                (slug, category, cefr, target, hint, prompt_goal, fsrs_json, due_ts, default_sentence, default_translation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slug,
                    category,
                    cefr,
                    target,
                    hint,
                    prompt_goal,
                    json.dumps(Card().to_dict()),
                    now_ts,
                    sentence,
                    translation,
                ),
            )
            added += 1
        elif (
            existing["category"] != category
            or existing["cefr"] != cefr
            or existing["target"] != target
            or existing["hint"] != hint
            or existing["default_sentence"] != sentence
            or existing["default_translation"] != translation
        ):
            conn.execute(
                """
                UPDATE concepts
                SET category = ?, cefr = ?, target = ?, hint = ?, prompt_goal = ?, default_sentence = ?, default_translation = ?
                WHERE id = ?
                """,
                (
                    category,
                    cefr,
                    target,
                    hint,
                    prompt_goal,
                    sentence,
                    translation,
                    existing["id"],
                ),
            )

    conn.commit()
    return added


async def sync_now(db_path: Path, force_push: bool = False) -> dict[str, Any]:
    """Pull remote custom cards + Gist FSRS state, merge into local SQLite, and push back if changed."""
    global _last_status
    gist_id, token = load_sync_config()
    if not gist_id or not token:
        res = {
            "ok": False,
            "configured": False,
            "error": "Sync nicht konfiguriert (~/.config/spanisch-trainer/sync.json oder gh auth fehlt)",
        }
        _last_status = res
        return res

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    url = f"https://api.github.com/gists/{gist_id}"

    async with _get_sync_lock():
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                custom_items: list[dict[str, Any]] | None = None
                try:
                    cr = await client.get(
                        CUSTOM_CARDS_API_URL,
                        headers={
                            "Authorization": f"Bearer {token}",
                            "Accept": "application/vnd.github.raw+json",
                        },
                    )
                    if cr.status_code == 200:
                        parsed_custom = cr.json()
                        if isinstance(parsed_custom, list):
                            custom_items = parsed_custom
                except Exception:
                    custom_items = None

                r = await client.get(url, headers=headers)
                r.raise_for_status()
                gist_data = r.json()
                raw_content = (
                    gist_data.get("files", {})
                    .get(GIST_FILENAME, {})
                    .get("content", "")
                )
                try:
                    remote = json.loads(raw_content) if raw_content else {}
                except Exception:
                    remote = {}
                if not isinstance(remote, dict):
                    remote = {}

                new_cards_imported = 0
                conn = sqlite3.connect(db_path)
                conn.row_factory = sqlite3.Row
                try:
                    if custom_items is not None:
                        new_cards_imported = import_custom_cards_into_db(conn, custom_items)
                    cards_updated, reviews_added = merge_remote_into_db(conn, remote)
                    merged = export_local_state(conn)
                    total_deck_cards = int(conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0])
                finally:
                    conn.close()

                needs_push = (
                    force_push
                    or (merged["cards"] != (remote.get("cards") or {}))
                    or (len(merged["reviews"]) != len(remote.get("reviews") or []))
                )
                if needs_push:
                    patch_payload = {
                        "files": {
                            GIST_FILENAME: {
                                "content": json.dumps(merged, ensure_ascii=False, separators=(",", ":"))
                            }
                        }
                    }
                    pr = await client.patch(url, headers=headers, json=patch_payload)
                    pr.raise_for_status()

            now_iso = datetime.now(timezone.utc).isoformat()
            res = {
                "ok": True,
                "configured": True,
                "gist_id": gist_id,
                "cards_total": len(merged["cards"]),
                "reviews_total": len(merged["reviews"]),
                "total_deck_cards": total_deck_cards,
                "new_cards_imported": new_cards_imported,
                "pulled_cards": cards_updated,
                "pulled_reviews": reviews_added,
                "pushed": needs_push,
                "last_sync": now_iso,
            }
            _last_status = res
            return res
        except Exception as exc:
            res = {
                "ok": False,
                "configured": True,
                "gist_id": gist_id,
                "error": str(exc),
                "last_sync": _last_status.get("last_sync"),
            }
            _last_status = res
            return res


def get_sync_status() -> dict[str, Any]:
    """Return last known sync status without exposing any token."""
    gist_id, token = load_sync_config()
    out = dict(_last_status)
    out["configured"] = bool(gist_id and token)
    if gist_id:
        out["gist_id"] = gist_id
    return out
