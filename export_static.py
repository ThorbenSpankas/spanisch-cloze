#!/usr/bin/env python3
"""
Split spanisch_fsrs.db + custom_cards.json into:
1) Public docs/cards.json (strictly self-authored + custom_cards.json)
2) Optional private Gist deck (spanisch_private_deck.json) via --push-private-gist
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any

import httpx
from sync_gist import load_sync_config

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "spanisch_fsrs.db"
CUSTOM_PATH = ROOT / "custom_cards.json"
OUT_PATH = ROOT / "docs" / "cards.json"
PRIVATE_DECK_FILENAME = "spanisch_private_deck.json"
PRIVATE_PREFIXES = ("mt_", "apkg_", "master_", "fill_", "mta_", "notizen_")


def is_public_slug(slug: str) -> bool:
    return not slug.startswith(PRIVATE_PREFIXES)


def collect_cards() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    public_cards: list[dict[str, str]] = []
    private_cards: list[dict[str, str]] = []
    seen_slugs: set[str] = set()

    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT slug, category, cefr, target, hint, default_sentence, default_translation FROM concepts ORDER BY id"
        ).fetchall()
        conn.close()
        for r in rows:
            sent = (r["default_sentence"] or "").strip()
            if "____" not in sent:
                continue
            slug = r["slug"]
            seen_slugs.add(slug)
            card_obj = {
                "id": slug,
                "category": r["category"],
                "cefr": r["cefr"],
                "target": r["target"],
                "hint": r["hint"],
                "sentence": sent,
                "translation": (r["default_translation"] or r["hint"]).strip(),
            }
            if is_public_slug(slug):
                public_cards.append(card_obj)
            else:
                private_cards.append(card_obj)

    if CUSTOM_PATH.exists():
        custom = json.loads(CUSTOM_PATH.read_text(encoding="utf-8"))
        for idx, item in enumerate(custom):
            slug = item.get("id") or f"custom_{idx}_{item['target'].lower()}"
            if slug in seen_slugs or "____" not in item.get("sentence", ""):
                continue
            seen_slugs.add(slug)
            public_cards.append(
                {
                    "id": slug,
                    "category": item.get("category", "Unterricht"),
                    "cefr": item.get("cefr", "B1"),
                    "target": item["target"].strip(),
                    "hint": item.get("hint", "").strip(),
                    "sentence": item["sentence"].strip(),
                    "translation": item.get("translation", item.get("hint", "")).strip(),
                }
            )

    return public_cards, private_cards


def push_private_deck_to_gist(private_cards: list[dict[str, Any]]) -> None:
    gist_id, token = load_sync_config()
    if not gist_id or not token:
        raise RuntimeError("Missing gist_id or token in ~/.config/spanisch-trainer/sync.json or gh auth")
    payload_str = json.dumps(private_cards, ensure_ascii=False, separators=(",", ":"))
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    res = httpx.patch(
        f"https://api.github.com/gists/{gist_id}",
        headers=headers,
        json={"files": {PRIVATE_DECK_FILENAME: {"content": payload_str}}},
        timeout=30.0,
    )
    res.raise_for_status()
    info = res.json()["files"].get(PRIVATE_DECK_FILENAME, {})
    print(
        f"Uploaded {len(private_cards)} private cards ({len(payload_str) / 1024:.1f} KB) -> Gist {gist_id} (truncated={info.get('truncated')})"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push-private-gist", action="store_true", help="Upload private course cards to secret GitHub Gist")
    args = parser.parse_args()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    public_cards, private_cards = collect_cards()
    OUT_PATH.write_text(json.dumps(public_cards, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Exported {len(public_cards)} public cards -> {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")
    print(f"Private course cards ready: {len(private_cards)}")

    if args.push_private_gist:
        push_private_deck_to_gist(private_cards)


if __name__ == "__main__":
    main()
