"""Translation tasks for the laptop app - port of docs/translate.js (parity-tested)."""

from __future__ import annotations

import re
import unicodedata

TRANSLATE_P = 0.3
TRANSLATE_MIN_REPS = 2
CLOSE_RATIO = 0.92


def _words(s: str) -> int:
    return len(s.split())


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def translation_task(sentence: str, target: str, translation: str, hint: str = "") -> dict | None:
    sentence = (sentence or "").strip()
    target = (target or "").strip()
    de = ((translation or "") or (hint or "")).strip()
    if not sentence or not target or not de:
        return None
    if len(sentence.split("____")) != 2:
        return None
    if re.match(r"^Spanisch für", sentence, re.I):
        return None
    bad = re.compile(r"[…;]|\.\.\.")
    if bad.search(sentence) or bad.search(de) or "/" in target:
        return None
    es = sentence.replace("____", target)
    if _words(es) < 4 or _words(de) < 3:
        return None
    return {"es": es, "de": de}


def normalize(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[¿?¡!.,;:\"“”„«»'’()\-–—]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _levenshtein(a: str, b: str) -> int:
    m, n = len(a), len(b)
    if not m:
        return n
    if not n:
        return m
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        cur = [i]
        for j in range(1, n + 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (0 if a[i - 1] == b[j - 1] else 1)))
        prev = cur
    return prev[n]


def grade_translation(answer: str, expected: str) -> dict:
    a, e = normalize(answer), normalize(expected)
    if a == e:
        return {"kind": "exact", "ok": True, "ratio": 1.0}
    sa, se = strip_accents(a), strip_accents(e)
    if sa == se:
        return {"kind": "accent", "ok": True, "ratio": 1.0}
    ratio = 1 - _levenshtein(sa, se) / max(len(sa), len(se), 1)
    if ratio >= CLOSE_RATIO:
        return {"kind": "close", "ok": True, "ratio": ratio}
    return {"kind": "wrong", "ok": False, "ratio": ratio}
