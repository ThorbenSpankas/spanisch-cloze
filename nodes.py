"""Skill-node model for the laptop app - 1:1 port of docs/nodes.js (parity enforced by tests/test_parity.py).

Every node is assessed independently - there are NO prerequisites between nodes.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Iterable

GROUPS = json.loads((Path(__file__).resolve().parent / "docs" / "groups.json").read_text(encoding="utf-8"))
GROUP_OF: dict[str, str] = GROUPS["groups"]
GROUP_LABELS: dict[str, str] = GROUPS["labels"]

ARCHIVE_PREFIXES = ("mt_", "apkg_", "master_", "fill_", "mta_")
ARCHIVE_BAND_SIZE = 40
BAND_SIZE = 20
NOTES_LESSONS_PER_BAND = 3

# (id, track, label, prereqs)
CORE_NODES: list[tuple[str, str, str, tuple[str, ...]]] = [
    ("g_ser", "G", "Sein & Fragen", ()),
    ("g_pres", "G", "Top-Verben Präsens", ()),
    ("g_periph", "G", "Periphrasen", ()),
    ("g_pron", "G", "Pronomen & Gustar", ()),
    ("g_perf", "G", "Perfekt", ()),
    ("g_por", "G", "Por/Para & Raum", ()),
    ("g_past", "G", "Indefinido vs. Imperfecto", ()),
    ("g_fut", "G", "Futuro & Condicional", ()),
    ("g_imp", "G", "Imperativ", ()),
    ("g_plusc", "G", "Pluscuamperfecto & Indirekt", ()),
    ("g_subj", "G", "Subjuntivo & Si-Sätze", ()),
    ("g_c1", "G", "C1 Grammatik", ()),
    ("t_alltag", "T", "Haushalt & Alltag", ()),
    ("t_madrid", "T", "Madrid & Smalltalk", ()),
    ("t_business", "T", "Business & E-Mail", ()),
    ("t_quant", "T", "Quant & Finanzen", ()),
    ("t_tech", "T", "Tech & Research", ()),
    ("c_misc", "C", "Weitere Chunks", ()),
    ("n_unterricht", "U", "Unterricht (eigene Karten)", ()),
]

# Max. simultaneously "open" nodes per track (new cards flow only into these). Unlisted tracks: 1.
TRACK_CAPS = {"G": 4, "W": 3, "C": 2, "T": 2, "N": 1}

TOPIC_BY_CATEGORY = {
    "Haushalt & Alltag": "t_alltag",
    "Vokabular": "t_alltag",
    "Smalltalk & Madrid": "t_madrid",
    "Madrid & Autónomo": "t_madrid",
    "Business & E-Mail": "t_business",
    "Quant & Finanzen": "t_quant",
    "Tech & Research": "t_tech",
}

ARCHIVE_GROUP_BY_CATEGORY = [("Vokabeln", "v"), ("Texte", "t"), ("Read2Speak", "r"), ("Sätze", "s")]
ARCHIVE_LABELS = {
    "v": "Michel Thomas Vokabeln",
    "t": "Michel Thomas Texte",
    "r": "Read2Speak & Bücher",
    "s": "Michel Thomas Sätze",
    "m": "Alle Quellen (Mix)",
}
CEFR_RANK = {"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5}


def is_archive_id(slug: str) -> bool:
    return any((slug or "").startswith(p) for p in ARCHIVE_PREFIXES)


def _archive_group(category: str) -> str:
    for needle, g in ARCHIVE_GROUP_BY_CATEGORY:
        if needle in (category or ""):
            return g
    return "m"


def core_node(slug: str, category: str) -> str:
    if re.match(r"^(ck_01_|ser_)", slug):
        return "g_ser"
    if slug.startswith("ck_02_"):
        return "g_pres"
    if slug.startswith("ck_03_"):
        return "g_periph"
    if re.match(r"^(ck_05_|pronomen_|reflexiv_)", slug):
        return "g_pron"
    if slug.startswith("ck_06_"):
        return "g_perf"
    if re.match(r"^(ck_11_|por_|para_|konnektor_)", slug):
        return "g_por"
    if re.match(r"^(ck_07_|imperfecto_|indefinido_)", slug):
        return "g_past"
    if re.match(r"^(ck_09_|condicional_)", slug):
        return "g_fut"
    if slug.startswith("ck_10_"):
        return "g_imp"
    if slug.startswith("ck_08_"):
        return "g_plusc"
    if re.match(r"^(ck_12_|subjuntivo_)", slug):
        return "g_subj"
    if slug.startswith("exp_") and category == "C1 Grammatik":
        return "g_c1"
    g = GROUP_OF.get(slug)
    if g:
        return g
    if re.match(r"^(exp_|cv_|vokabel_)", slug) and category in TOPIC_BY_CATEGORY:
        return TOPIC_BY_CATEGORY[category]
    m = re.match(r"^notizen_(\d+)_", slug)
    if m:
        return f"notes:{m.group(1)}"
    if slug.startswith("unterricht_"):
        return "n_unterricht"
    return "c_misc"


def _banded(slugs: list[str], max_size: int, name_of, node_map: dict[str, str]) -> None:
    n = len(slugs)
    bands = max(1, -(-n // max_size))
    for i, s in enumerate(slugs):
        node_map[s] = name_of((i * bands) // n + 1)


def assign_nodes(cards: Iterable[tuple[str, str, str]]) -> dict[str, str]:
    """cards: (slug, category, cefr) -> {slug: node_id}."""
    node_map: dict[str, str] = {}
    grouped: dict[str, list[str]] = defaultdict(list)
    lessons: dict[str, list[str]] = defaultdict(list)
    archive: dict[str, list[tuple[str, str]]] = defaultdict(list)  # group -> [(slug, cefr)]
    for slug, category, cefr in cards:
        if is_archive_id(slug):
            archive[_archive_group(category)].append((slug, cefr))
            continue
        nid = core_node(slug, category)
        if nid.startswith("notes:"):
            lessons[nid[6:]].append(slug)
        elif re.match(r"^(w|c)_", nid) and nid in GROUP_LABELS:
            grouped[nid].append(slug)
        else:
            node_map[slug] = nid
    for base, slugs in grouped.items():
        slugs.sort()
        _banded(slugs, BAND_SIZE, lambda b, base=base: f"{base}_{b}", node_map)
    for i, lesson in enumerate(sorted(lessons)):
        band = i // NOTES_LESSONS_PER_BAND + 1
        for s in lessons[lesson]:
            node_map[s] = f"n_l_{band:02d}"
    for g, items in archive.items():
        items.sort(key=lambda it: (CEFR_RANK.get(it[1], 6), it[0]))
        for i, (s, _) in enumerate(items):
            node_map[s] = f"a_{g}_{i // ARCHIVE_BAND_SIZE + 1:02d}"
    return node_map


def build_nodes_meta(node_map: dict[str, str]) -> tuple[list[tuple[str, str, str, tuple[str, ...]]], list[str]]:
    ids = set(node_map.values())
    meta: list[tuple[str, str, str, tuple[str, ...]]] = list(CORE_NODES)

    per_base: dict[str, int] = {}
    for nid in ids:
        m = re.match(r"^((?:w|c)_[a-z]+)_(\d+)$", nid)
        if m and m.group(1) in GROUP_LABELS:
            per_base[m.group(1)] = max(per_base.get(m.group(1), 0), int(m.group(2)))
    for base in sorted(per_base):
        n = per_base[base]
        for b in range(1, n + 1):
            label = f"{GROUP_LABELS[base]} · {b}" if n > 1 else GROUP_LABELS[base]
            meta.append((f"{base}_{b}", base[0].upper(), label, ()))

    lessons_of_band: dict[str, set[str]] = defaultdict(set)
    for slug, nid in node_map.items():
        m = re.match(r"^notizen_(\d+)_", slug)
        if m and nid.startswith("n_l_"):
            lessons_of_band[nid].add(m.group(1))
    for nid in sorted(lessons_of_band):
        ls = sorted(lessons_of_band[nid])
        meta.append((nid, "N", f"Notizen {ls[0]}" + (f"–{ls[-1]}" if len(ls) > 1 else ""), ()))

    archive_ids = sorted(k for k in ids if k.startswith("a_"))
    for aid in archive_ids:
        _, g, n = aid.split("_")
        meta.append((aid, f"A_{g}", f"{ARCHIVE_LABELS.get(g, g)} · {int(n)}", ()))
    return meta, archive_ids
