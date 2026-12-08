#!/usr/bin/env python3
"""
Spanisch Cloze Trainer — FSRS Spaced Repetition + Local Qwen3 (4b-rocket)
Tracks vocabulary & grammar mastery automatically via Anki's FSRS algorithm.
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import re
import sqlite3
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fsrs import Card, Rating, Scheduler, State
from pydantic import BaseModel

import nodes as nd
from adapt import (
    BONUS_NEW_STEP, BOOSTER_R, DAILY_NEW_LIMIT, WEAK_MIN_N, interval_multiplier, iso_to_ts, new_today, node_health,
)
from translate import TRANSLATE_MIN_REPS, TRANSLATE_P, grade_translation, translation_task
from sync_gist import get_sync_status, sync_now

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "spanisch_fsrs.db"
LLM_URL = os.environ.get("TINY_LLM_URL", "http://127.0.0.1:8089/v1/chat/completions")
LLM_MODEL = os.environ.get("TINY_LLM_MODEL", "qwen3-8b-spec")

scheduler = Scheduler()

# ---------------------------------------------------------------------------
# Seed curriculum: high-signal Spanish grammar & Madrid everyday vocabulary
# ---------------------------------------------------------------------------
SEED_CONCEPTS: list[dict[str, str]] = [
    # Ser vs. Estar
    {"slug": "ser_vs_estar_location", "category": "Ser vs. Estar", "cefr": "A2", "target": "está", "hint": "Ort / Lage (estar)", "prompt_goal": "Ortsangabe mit 'está' (z.B. El Retiro está en el centro)"},
    {"slug": "ser_vs_estar_identity", "category": "Ser vs. Estar", "cefr": "A2", "target": "es", "hint": "Eigenschaft / Beruf (ser)", "prompt_goal": "Dauerhafte Eigenschaft oder Beruf mit 'es'"},
    {"slug": "ser_vs_estar_state", "category": "Ser vs. Estar", "cefr": "A2", "target": "estoy", "hint": "Zustand / Befinden (estar)", "prompt_goal": "Vorübergehender Zustand mit 'estoy' (z.B. cansado, contento)"},
    # Por vs. Para
    {"slug": "por_reason", "category": "Por vs. Para", "cefr": "B1", "target": "por", "hint": "Grund / Ursache", "prompt_goal": "Ursache/Grund mit 'por' (z.B. gracias por, por el tráfico)"},
    {"slug": "para_purpose", "category": "Por vs. Para", "cefr": "B1", "target": "para", "hint": "Ziel / Zweck / Frist", "prompt_goal": "Zweck oder Frist mit 'para' (z.B. para mañana, para aprender)"},
    {"slug": "por_duration", "category": "Por vs. Para", "cefr": "B1", "target": "por", "hint": "Tageszeit / Austausch / Weg", "prompt_goal": "'por la mañana' oder Bewegung durch einen Ort mit 'por'"},
    # Indefinido vs. Imperfecto
    {"slug": "indefinido_fui", "category": "Vergangenheit", "cefr": "B1", "target": "fui", "hint": "ir/ser – gestern (Indefinido)", "prompt_goal": "Abgeschlossene Handlung in der Vergangenheit mit 'fui'"},
    {"slug": "indefinido_tuve", "category": "Vergangenheit", "cefr": "B1", "target": "tuve", "hint": "tener – einmalig (Indefinido)", "prompt_goal": "Einmaliges Ereignis in der Vergangenheit mit 'tuve'"},
    {"slug": "imperfecto_era", "category": "Vergangenheit", "cefr": "B1", "target": "era", "hint": "ser – früher / Hintergrund (Imperfecto)", "prompt_goal": "Gewohnheit oder Beschreibung in der Vergangenheit mit 'era'"},
    {"slug": "imperfecto_tenia", "category": "Vergangenheit", "cefr": "B1", "target": "tenía", "hint": "tener – damals (Imperfecto)", "prompt_goal": "Hintergrundzustand in der Vergangenheit mit 'tenía'"},
    {"slug": "indefinido_hice", "category": "Vergangenheit", "cefr": "B1", "target": "hice", "hint": "hacer – gestern (Indefinido)", "prompt_goal": "Konkrete abgeschlossene Aktion mit 'hice'"},
    # Subjuntivo
    {"slug": "subjuntivo_espero_tengas", "category": "Subjuntivo", "cefr": "B2", "target": "tengas", "hint": "tener nach 'espero que'", "prompt_goal": "Wunsch mit 'Espero que tengas...'"},
    {"slug": "subjuntivo_quiero_vengas", "category": "Subjuntivo", "cefr": "B2", "target": "vengas", "hint": "venir nach 'quiero que'", "prompt_goal": "Wunsch mit 'Quiero que vengas...'"},
    {"slug": "subjuntivo_cuando_llegues", "category": "Subjuntivo", "cefr": "B2", "target": "llegues", "hint": "llegar nach 'cuando' (Zukunft)", "prompt_goal": "Zukünftiger Zeitpunkt mit 'Cuando llegues...'"},
    {"slug": "subjuntivo_para_que_puedas", "category": "Subjuntivo", "cefr": "B2", "target": "puedas", "hint": "poder nach 'para que'", "prompt_goal": "Finalsatz mit 'para que puedas...'"},
    {"slug": "subjuntivo_no_creo_sea", "category": "Subjuntivo", "cefr": "B2", "target": "sea", "hint": "ser nach 'no creo que'", "prompt_goal": "Zweifel mit 'No creo que sea...'"},
    # Pronomen & Reflexiv
    {"slug": "pronomen_le_gusta", "category": "Pronomen", "cefr": "A2", "target": "le", "hint": "indirektes Objekt (ihm/ihr)", "prompt_goal": "Satz mit 'A mi amigo le gusta / le dije'"},
    {"slug": "pronomen_se_lo", "category": "Pronomen", "cefr": "B2", "target": "se", "hint": "le → se vor lo/la", "prompt_goal": "Doppeltes Objektpronomen 'se lo di / se lo dije'"},
    {"slug": "reflexiv_quedarme", "category": "Pronomen", "cefr": "B1", "target": "quedarme", "hint": "bleiben (reflexiv, 1. Pers.)", "prompt_goal": "Alltagssatz mit 'Prefiero quedarme en casa...'"},
    # Konditional & Zukunft
    {"slug": "condicional_gustaria", "category": "Condicional", "cefr": "B1", "target": "gustaría", "hint": "höflicher Wunsch (gustar)", "prompt_goal": "Höflicher Wunsch mit 'Me gustaría...'"},
    {"slug": "condicional_podrias", "category": "Condicional", "cefr": "B1", "target": "podrías", "hint": "höfliche Bitte (poder)", "prompt_goal": "Höfliche Bitte mit '¿Podrías ayudarme...?'"},
    # Konnektoren & Präpositionen
    {"slug": "konnektor_aunque", "category": "Konnektoren", "cefr": "B1", "target": "aunque", "hint": "obwohl / auch wenn", "prompt_goal": "Konzessivsatz mit 'aunque'"},
    {"slug": "konnektor_sin_embargo", "category": "Konnektoren", "cefr": "B2", "target": "embargo", "hint": "jedoch (sin ___)", "prompt_goal": "Gegensatz mit 'sin embargo'"},
    {"slug": "konnektor_mientras", "category": "Konnektoren", "cefr": "B1", "target": "mientras", "hint": "während", "prompt_goal": "Gleichzeitigkeit mit 'mientras'"},
    # Alltagsvokabular (Madrid / Beruf / Finanzen)
    {"slug": "vokabel_aprovechar", "category": "Vokabular", "cefr": "B2", "target": "aprovechar", "hint": "ausnutzen / nutzen (Infinitiv)", "prompt_goal": "Satz mit 'aprovechar' (z.B. aprovechar el buen tiempo / la oportunidad)"},
    {"slug": "vokabel_alquiler", "category": "Vokabular", "cefr": "B1", "target": "alquiler", "hint": "Miete (Substantiv)", "prompt_goal": "Alltag in Madrid mit 'el alquiler'"},
    {"slug": "vokabel_madrugar", "category": "Vokabular", "cefr": "B2", "target": "madrugar", "hint": "früh aufstehen (Infinitiv)", "prompt_goal": "Alltagssatz mit 'madrugar'"},
    {"slug": "vokabel_conseguir", "category": "Vokabular", "cefr": "B1", "target": "conseguir", "hint": "erreichen / bekommen (Infinitiv)", "prompt_goal": "Satz mit 'conseguir'"},
    {"slug": "vokabel_darse_cuenta", "category": "Vokabular", "cefr": "B2", "target": "cuenta", "hint": "bemerken (darse ___)", "prompt_goal": "Satz mit 'me di cuenta de que...'"},
    {"slug": "vokabel_tardar", "category": "Vokabular", "cefr": "B1", "target": "tarda", "hint": "dauern (tardar, 3. Pers.)", "prompt_goal": "Dauer einer Fahrt/Sache mit 'El metro tarda diez minutos'"},
]

FALLBACK_SENTENCES: dict[str, tuple[str, str]] = {
    "ser_vs_estar_location": ("El Parque del Retiro ____ muy cerca del centro de Madrid.", "Der Retiro-Park liegt sehr nah am Zentrum von Madrid."),
    "ser_vs_estar_identity": ("Mi hermano ____ ingeniero y trabaja en una empresa de tecnología.", "Mein Bruder ist Ingenieur und arbeitet in einer Tech-Firma."),
    "ser_vs_estar_state": ("Hoy ____ un poco cansado porque dormí mal anoche.", "Heute bin ich etwas müde, weil ich letzte Nacht schlecht geschlafen habe."),
    "por_reason": ("Muchas gracias ____ tu ayuda con el proyecto.", "Vielen Dank für deine Hilfe beim Projekt."),
    "para_purpose": ("Necesito terminar este informe ____ mañana por la mañana.", "Ich muss diesen Bericht bis morgen früh fertigstellen."),
    "por_duration": ("Siempre tomo un café ____ la mañana antes de empezar a trabajar.", "Ich trinke morgens immer einen Kaffee, bevor ich anfange zu arbeiten."),
    "indefinido_fui": ("Ayer ____ al mercado de San Miguel con unos amigos.", "Gestern ging ich mit ein paar Freunden zum Mercado de San Miguel."),
    "indefinido_tuve": ("La semana pasada ____ una reunión muy importante con el cliente.", "Letzte Woche hatte ich ein sehr wichtiges Meeting mit dem Kunden."),
    "imperfecto_era": ("Cuando ____ niño, pasaba todos los veranos en la playa.", "Als ich ein Kind war, verbrachte ich jeden Sommer am Strand."),
    "imperfecto_tenia": ("Antes ____ menos tiempo libre, pero ahora me organizo mejor.", "Früher hatte ich weniger Freizeit, aber jetzt organisiere ich mich besser."),
    "indefinido_hice": ("El domingo pasado ____ una ruta larga por la sierra.", "Letzten Sonntag habe ich eine lange Wanderung in den Bergen gemacht."),
    "subjuntivo_espero_tengas": ("Espero que ____ un buen viaje de vuelta a casa.", "Ich hoffe, dass du eine gute Heimreise hast."),
    "subjuntivo_quiero_vengas": ("Quiero que ____ a la cena del viernes con nosotros.", "Ich möchte, dass du am Freitag mit uns zum Abendessen kommst."),
    "subjuntivo_cuando_llegues": ("Avísame por mensaje cuando ____ a la estación de Atocha.", "Schreib mir eine Nachricht, wenn du am Bahnhof Atocha ankommst."),
    "subjuntivo_para_que_puedas": ("Te envío los apuntes ahora para que ____ repasarlos tranquilo.", "Ich schicke dir die Notizen jetzt, damit du sie in Ruhe durchgehen kannst."),
    "subjuntivo_no_creo_sea": ("No creo que ____ buena idea salir sin paraguas hoy.", "Ich glaube nicht, dass es heute eine gute Idee ist, ohne Schirm rauszugehen."),
    "pronomen_le_gusta": ("A mi compañera ____ encanta el café solo sin azúcar.", "Meine Kollegin liebt schwarzen Kaffee ohne Zucker."),
    "pronomen_se_lo": ("Cuando vi a Carlos, ____ lo expliqué todo con calma.", "Als ich Carlos sah, habe ich es ihm alles in Ruhe erklärt."),
    "reflexiv_quedarme": ("Esta noche prefiero ____ en casa y leer un poco.", "Heute Abend bleibe ich lieber zu Hause und lese ein bisschen."),
    "condicional_gustaria": ("Me ____ reservar una mesa para dos personas a las nueve.", "Ich möchte gerne einen Tisch für zwei Personen um neun Uhr reservieren."),
    "condicional_podrias": ("¿____ pasarme el enlace del documento, por favor?", "Könntest du mir bitte den Link zum Dokument schicken?"),
    "konnektor_aunque": ("Salimos a correr ____ hacía bastante frío por la mañana.", "Wir gingen laufen, obwohl es morgens ziemlich kalt war."),
    "konnektor_sin_embargo": ("El plan parecía sencillo; sin ____, llevó más tiempo de lo esperado.", "Der Plan schien einfach; jedoch dauerte es länger als erwartet."),
    "konnektor_mientras": ("Escucho música tranquila ____ escribo código.", "Ich höre ruhige Musik, während ich Code schreibe."),
    "vokabel_aprovechar": ("Tenemos que ____ el sol de Madrid antes de que llegue el frío.", "Wir müssen die Sonne in Madrid nutzen, bevor die Kälte kommt."),
    "vokabel_alquiler": ("El ____ en el centro de la ciudad ha subido mucho este año.", "Die Miete im Stadtzentrum ist dieses Jahr stark gestiegen."),
    "vokabel_madrugar": ("Mañana tengo que ____ porque mi vuelo sale a las siete.", "Morgen muss ich früh aufstehen, weil mein Flug um sieben geht."),
    "vokabel_conseguir": ("Al final logramos ____ entradas para el concierto.", "Am Ende konnten wir Karten für das Konzert bekommen."),
    "vokabel_darse_cuenta": ("Al llegar a la puerta me di ____ de que había olvidado las llaves.", "Als ich an der Tür ankam, bemerkte ich, dass ich die Schlüssel vergessen hatte."),
    "vokabel_tardar": ("El metro ____ unos quince minutos desde aquí hasta Sol.", "Die Metro braucht von hier etwa fünfzehn Minuten bis Sol."),
}


# ---------------------------------------------------------------------------
# SQLite helpers
# ---------------------------------------------------------------------------
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS concepts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                category TEXT NOT NULL,
                cefr TEXT NOT NULL,
                target TEXT NOT NULL,
                hint TEXT NOT NULL,
                prompt_goal TEXT NOT NULL,
                fsrs_json TEXT NOT NULL,
                due_ts REAL NOT NULL,
                reps INTEGER NOT NULL DEFAULT 0,
                lapses INTEGER NOT NULL DEFAULT 0,
                correct_count INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                concept_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                sentence TEXT NOT NULL,
                expected TEXT NOT NULL,
                user_answer TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                rating TEXT NOT NULL,
                error_type TEXT NOT NULL,
                feedback TEXT NOT NULL,
                FOREIGN KEY(concept_id) REFERENCES concepts(id)
            )
            """
        )
        now_ts = datetime.now(timezone.utc).timestamp()
        for item in SEED_CONCEPTS:
            card = Card()
            conn.execute(
                """
                INSERT OR IGNORE INTO concepts
                (slug, category, cefr, target, hint, prompt_goal, fsrs_json, due_ts)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["slug"],
                    item["category"],
                    item["cefr"],
                    item["target"],
                    item["hint"],
                    item["prompt_goal"],
                    json.dumps(card.to_dict()),
                    now_ts,
                ),
            )


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


async def call_llm_json(system: str, user: str, max_tokens: int = 240) -> dict[str, Any] | None:
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.65,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(LLM_URL, json=payload)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"].strip()
            # Extract JSON block robustly
            m = re.search(r"\{.*\}", content, re.S)
            if not m:
                return None
            return json.loads(m.group(0))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="Spanisch Cloze FSRS Trainer")


@app.on_event("startup")
async def on_startup() -> None:
    init_db()
    asyncio.create_task(sync_now(DB_PATH))


class AnswerIn(BaseModel):
    concept_id: int
    sentence: str
    expected: str
    user_answer: str
    used_hint: bool = False
    use_llm: bool = False
    mode: str = "cloze"          # "cloze" | "translate" (German sentence -> full Spanish sentence)
    defer_wrong: bool = False    # translate: do not record a wrong answer yet (may be overturned)
    force_correct: bool = False  # translate: learner confirmed own variant as correct


SOLID_STABILITY = 1.5
UNLOCK_RATIO = 0.75
NODE_UNSTABLE_CAP = 4
BONUS_PATH = Path.home() / ".config" / "spanisch-trainer" / "bonus.json"


def _bonus_new_today() -> int:
    try:
        b = json.loads(BONUS_PATH.read_text(encoding="utf-8"))
        return int(b["extra"]) if b.get("day") == datetime.now().date().isoformat() else 0
    except Exception:
        return 0


def _grant_bonus_new() -> None:
    BONUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    BONUS_PATH.write_text(
        json.dumps({"day": datetime.now().date().isoformat(), "extra": _bonus_new_today() + BONUS_NEW_STEP}),
        encoding="utf-8",
    )


def _card_stability(row: sqlite3.Row) -> float:
    try:
        data = json.loads(row["fsrs_json"] or "{}")
        return float(data.get("stability") or 0.0)
    except Exception:
        return 0.0


def _is_solid(row: sqlite3.Row) -> bool:
    return int(row["reps"] or 0) > 0 and _card_stability(row) >= SOLID_STABILITY


def _is_unstable(row: sqlite3.Row) -> bool:
    return int(row["reps"] or 0) > 0 and _card_stability(row) < SOLID_STABILITY


def _node_context(conn: sqlite3.Connection) -> tuple[list[sqlite3.Row], dict[str, str], dict[str, dict], dict[str, float]]:
    """rows, slug->node, node health, slug->first-review ts (only started cards)."""
    rows = conn.execute("SELECT * FROM concepts").fetchall()
    node_map = nd.assign_nodes((r["slug"], r["category"], r["cefr"]) for r in rows)
    revs = conn.execute(
        "SELECT c.slug AS slug, r.is_correct AS ok FROM reviews r JOIN concepts c ON c.id = r.concept_id "
        "ORDER BY r.ts DESC LIMIT 600"
    ).fetchall()
    health = node_health([(r["slug"], bool(r["ok"])) for r in revs], node_map.get)
    firsts = {
        r["slug"]: iso_to_ts(r["first_ts"])
        for r in conn.execute(
            "SELECT c.slug AS slug, MIN(r.ts) AS first_ts FROM reviews r JOIN concepts c ON c.id = r.concept_id "
            "WHERE c.reps > 0 GROUP BY c.slug"
        ).fetchall()
    }
    return rows, node_map, health, firsts


def compute_dag_state(
    rows: list[sqlite3.Row], node_map: dict[str, str], health: dict[str, dict]
) -> dict[str, Any]:
    grouped: dict[str, list[sqlite3.Row]] = {}
    for row in rows:
        grouped.setdefault(node_map[row["slug"]], []).append(row)

    nodes_meta, archive_ids = nd.build_nodes_meta(node_map)

    stats: dict[str, dict[str, Any]] = {}
    for order, (nid, track, label, prereqs) in enumerate(nodes_meta):
        n_rows = grouped.get(nid, [])
        total = len(n_rows)
        seen = sum(1 for r in n_rows if int(r["reps"] or 0) > 0)
        solid = sum(1 for r in n_rows if _is_solid(r))
        unstable = sum(1 for r in n_rows if _is_unstable(r))
        unseen = total - seen
        mastered = (
            total == 0
            or (solid / total >= UNLOCK_RATIO)
            or (unseen == 0 and solid / total >= 0.70)
        )
        h = health.get(nid) or {"n": 0, "acc": 1.0, "status": "ok"}
        throttled = unstable >= NODE_UNSTABLE_CAP or h["status"] == "weak"
        stats[nid] = {
            "id": nid, "track": track, "label": label, "prereqs": prereqs, "order": order,
            "total": total, "seen": seen, "solid": solid, "unstable": unstable, "unseen": unseen,
            "mastered": mastered, "throttled": throttled, "health": h, "unlocked": False,
        }
    for st in stats.values():
        st["unlocked"] = all(stats[p]["mastered"] for p in st["prereqs"])

    def prio(s: dict[str, Any]) -> tuple:
        return (s["throttled"], s["mastered"], not (s["seen"] > 0), s["order"])

    frontier: list[dict[str, Any]] = []
    tracks = list(dict.fromkeys(st["track"] for st in stats.values()))
    for tr in tracks:
        cap = nd.TRACK_CAPS.get(tr, 1)
        cands = sorted(
            (st for st in stats.values() if st["track"] == tr and st["unlocked"] and st["unseen"] > 0),
            key=prio,
        )
        healthy = [s for s in cands if not s["throttled"]]
        frontier.extend(healthy[:cap] if healthy else cands[:1])

    healthy_frontier = [s for s in frontier if not s["throttled"]]
    pick_nodes = healthy_frontier if healthy_frontier else sorted(
        (s for s in stats.values() if s["unlocked"] and s["unseen"] > 0),
        key=lambda s: (s["unstable"], s["order"]),
    )

    archive_set = set(archive_ids)
    non_empty_core = [
        stats[nid] for nid, _, _, _ in nodes_meta if nid not in archive_set and stats[nid]["total"] > 0
    ]
    areas = [s for s in stats.values() if s["health"]["n"] >= WEAK_MIN_N]
    fmt = lambda s: f"{s['label']} {round(s['health']['acc'] * 100)}%"
    progress = {
        "mastered_core": sum(1 for st in non_empty_core if st["mastered"]),
        "total_core": len(non_empty_core),
        "archive_waves_mastered": sum(1 for aid in archive_ids if stats[aid]["mastered"]),
        "unlocked_cards": sum(st["total"] for st in stats.values() if st["unlocked"] and st["total"] > 0),
        "total_cards": len(rows),
        "active_nodes": [
            {
                "id": st["id"], "track": st["track"], "label": st["label"], "solid": st["solid"],
                "total": st["total"], "unstable": st["unstable"], "throttled": st["throttled"],
            }
            for st in frontier
        ],
        "throttled_nodes": [
            st["label"] for st in stats.values() if st["unlocked"] and st["unseen"] > 0 and st["throttled"]
        ],
        "weak_areas": [fmt(s) for s in areas if s["health"]["status"] == "weak"],
        "strong_areas": [fmt(s) for s in areas if s["health"]["status"] == "strong"],
    }
    return {"stats": stats, "frontier": frontier, "pick_nodes": pick_nodes, "progress": progress}


def pick_next_concept(
    conn: sqlite3.Connection,
    exclude_id: int | None = None,
    plan: str = "auto",
) -> tuple[sqlite3.Row | None, dict[str, Any]]:
    """Returns (row, progress); row is None when today's new-card quota is used up and nothing is due."""
    mode = "all" if plan == "all" else "auto"
    now_ts = datetime.now(timezone.utc).timestamp()
    all_rows, node_map, health, firsts = _node_context(conn)
    dag = compute_dag_state(all_rows, node_map, health)
    prog = dag["progress"]
    quota = DAILY_NEW_LIMIT + _bonus_new_today()
    done_today = new_today(firsts)
    prog["new_today"] = done_today
    prog["daily_limit"] = quota
    quota_left = quota - done_today

    exclude_row = next((r for r in all_rows if r["id"] == exclude_id), None)
    exclude_cat = exclude_row["category"] if exclude_row else None
    exclude_node = node_map[exclude_row["slug"]] if exclude_row else None

    # 1. Overdue started cards first (strict FSRS across all started cards)
    overdue = sorted(
        (
            r
            for r in all_rows
            if int(r["reps"] or 0) > 0 and float(r["due_ts"]) <= now_ts and r["id"] != exclude_id
        ),
        key=lambda r: float(r["due_ts"]),
    )
    if overdue:
        return overdue[0], prog

    # 1b. Booster: in weak areas re-drill seen cards whose recall probability already fell
    boost, boost_r = None, BOOSTER_R
    for r in all_rows:
        if r["id"] == exclude_id or int(r["reps"] or 0) <= 0:
            continue
        if dag["stats"][node_map[r["slug"]]]["health"]["status"] != "weak":
            continue
        ret = scheduler.get_card_retrievability(Card.from_dict(json.loads(r["fsrs_json"])))
        if ret < boost_r:
            boost, boost_r = r, ret
    if boost is not None:
        return boost, prog

    # 2. New cards (within the daily quota)
    stats = dag["stats"]
    if quota_left <= 0:
        has_unseen = any(
            int(r["reps"] or 0) == 0 and (mode == "all" or stats[node_map[r["slug"]]]["unlocked"])
            for r in all_rows
        )
        if has_unseen:
            return None, prog
    if mode == "all":
        unseen = [r for r in all_rows if int(r["reps"] or 0) == 0 and r["id"] != exclude_id]
        if unseen:
            diff_cat = [r for r in unseen if r["category"] != exclude_cat]
            return random.choice(diff_cat or unseen), prog
    else:
        pick_nodes = dag["pick_nodes"]
        if pick_nodes:
            cands = (
                [s for s in pick_nodes if s["id"] != exclude_node] if len(pick_nodes) > 1 else pick_nodes
            ) or pick_nodes
            weights = [
                (2.0 if s["seen"] > 0 else 1.0) * (1.5 if s["health"]["status"] == "strong" else 1.0)
                for s in cands
            ]
            chosen = random.choices(cands, weights=weights, k=1)[0]
            node_unseen = [
                r
                for r in all_rows
                if node_map[r["slug"]] == chosen["id"]
                and int(r["reps"] or 0) == 0
                and r["id"] != exclude_id
            ]
            if node_unseen:
                diff_cat = [r for r in node_unseen if r["category"] != exclude_cat]
                return random.choice(diff_cat or node_unseen), prog

    # 3. Soonest due fallback within eligible pool
    eligible = (
        all_rows
        if mode == "all"
        else [r for r in all_rows if stats[node_map[r["slug"]]]["unlocked"] or int(r["reps"] or 0) > 0]
    ) or all_rows
    eligible_sorted = sorted(eligible, key=lambda r: float(r["due_ts"]))
    for r in eligible_sorted:
        if r["id"] != exclude_id:
            return r, prog
    return eligible_sorted[0], prog


@app.get("/api/next")
async def get_next_card(
    exclude_id: int | None = None,
    use_llm: bool = False,
    plan: str = "auto",
    bonus: bool = False,
) -> dict[str, Any]:
    if bonus:
        _grant_bonus_new()
    with get_db() as conn:
        row, progress = pick_next_concept(conn, exclude_id, plan=plan)

    if row is None:  # daily new-card quota used up and nothing is due
        return {"done": True, "progress": progress, "bonus_step": BONUS_NEW_STEP}

    target = row["target"]
    llm_ok = False
    default_sent = row["default_sentence"] if "default_sentence" in row.keys() else ""
    default_trans = row["default_translation"] if "default_translation" in row.keys() else ""
    if default_sent and "____" in default_sent:
        sentence, translation = default_sent, default_trans or row["hint"]
    else:
        sentence, translation = FALLBACK_SENTENCES.get(
            row["slug"], (f"Completa la frase: ____.", row["hint"])
        )

    if use_llm:
        sys_p = (
            "Du bist ein Spanisch-Lehrer in Madrid. Erzeuge genau EINEN kurzen, natürlichen spanischen Alltagssatz "
            "(10-16 Wörter), in dem das vorgegebene Zielwort exakt einmal vorkommt und durch '____' ersetzt ist. "
            "Antworte NUR mit validem JSON: {\"sentence\": \"... ____ ...\", \"translation\": \"Deutsche Übersetzung\"}."
        )
        user_p = (
            f"Kategorie: {row['category']} (Niveau {row['cefr']})\n"
            f"Zielwort (muss exakt in die Lücke passen): {target}\n"
            f"Kontext-Idee: {row['prompt_goal']}\n"
            f"Erzeuge einen frischen, natürlichen Satz mit genau einem '____'."
        )
        data = await call_llm_json(sys_p, user_p, max_tokens=160)
        if data and isinstance(data.get("sentence"), str) and data["sentence"].count("____") == 1:
            sentence = data["sentence"].strip()
            translation = str(data.get("translation", "")).strip()
            llm_ok = True

    task = None
    if (
        int(row["reps"] or 0) >= TRANSLATE_MIN_REPS
        and not llm_ok
        and random.random() < TRANSLATE_P
    ):
        task = translation_task(sentence, target, translation, row["hint"])
    if task:
        return {
            "concept_id": row["id"], "slug": row["slug"], "category": row["category"], "cefr": row["cefr"],
            "mode": "translate", "prompt_de": task["de"], "sentence": task["es"], "translation": task["de"],
            "hint": row["hint"], "expected": task["es"], "target": target, "reps": row["reps"],
            "llm_generated": False, "progress": progress,
        }

    return {
        "mode": "cloze",
        "concept_id": row["id"],
        "slug": row["slug"],
        "category": row["category"],
        "cefr": row["cefr"],
        "sentence": sentence,
        "translation": translation,
        "hint": row["hint"],
        "expected": target,
        "reps": row["reps"],
        "llm_generated": llm_ok,
        "progress": progress,
    }


@app.post("/api/answer")
async def submit_answer(body: AnswerIn) -> dict[str, Any]:
    ans = body.user_answer.strip()
    exp = body.expected.strip()
    ans_low = ans.lower()
    exp_low = exp.lower()

    with get_db() as conn:
        row = conn.execute("SELECT * FROM concepts WHERE id = ?", (body.concept_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Concept not found")

    # Fast-path exact match or accent-only diff, otherwise ask Qwen3 to evaluate & classify error
    if body.mode == "translate":
        g = grade_translation(ans, exp)
        if body.force_correct:
            is_correct, rating_name, error_type = True, ("Hard" if body.used_hint else "Good"), "variant"
            feedback = f"✓ {exp} (eigene Variante)"
        elif g["ok"]:
            exact = g["kind"] == "exact"
            is_correct = True
            rating_name = "Good" if exact and not body.used_hint else "Hard"
            error_type = "none" if exact else ("accent" if g["kind"] == "accent" else "typo")
            feedback = f"✓ {exp}" if exact else f"~ {exp} ({'Akzent' if g['kind'] == 'accent' else 'Tippfehler'})"
        else:
            is_correct, rating_name, error_type = False, "Again", row["category"].lower().replace(" ", "_")
            feedback = f"✗ {exp}"
            if body.defer_wrong:  # not recorded yet: client may confirm "war auch richtig"
                return {
                    "is_correct": False, "committed": False, "expected": exp, "rating": rating_name,
                    "error_type": error_type, "feedback": feedback, "ratio": round(g["ratio"], 3),
                }
    elif ans_low == exp_low:
        is_correct = True
        rating_name = "Hard" if body.used_hint else "Good"
        error_type = "none"
        feedback = f"✓ {exp}"
    elif strip_accents(ans_low) == strip_accents(exp_low):
        is_correct = True
        rating_name = "Hard"
        error_type = "accent"
        feedback = f"~ {exp} (Akzent)"
    else:
        if body.use_llm:
            sys_p = (
                "Prüfe kurz ob die Spanisch-Antwort eine gültige Alternative ist. "
                "Antworte NUR mit JSON: "
                "{\"is_correct\": true/false, \"error_type\": \"none|accent|conjugation|tense|ser_estar|por_para|subjuntivo|pronoun|vocab|gender\"}."
            )
            user_p = f"Satz: {body.sentence}\nErwartet: {exp}\nAntwort: {ans}"
            ev = await call_llm_json(sys_p, user_p, max_tokens=60)
        else:
            ev = None
        if ev and isinstance(ev.get("is_correct"), bool):
            is_correct = ev["is_correct"]
            error_type = str(ev.get("error_type", "vocab" if not is_correct else "none"))
            feedback = f"✓ {ans}" if is_correct else f"✗ {exp}"
            rating_name = ("Hard" if body.used_hint else "Good") if is_correct else "Again"
        else:
            is_correct = False
            error_type = row["category"].lower().replace(" ", "_")
            rating_name = "Again"
            feedback = f"✗ {exp}"

    # Update FSRS card
    card = Card.from_dict(json.loads(row["fsrs_json"]))
    rating_enum = getattr(Rating, rating_name)
    new_card, _ = scheduler.review_card(card, rating_enum)

    # Area health -> interval multiplier (only the schedule moves, never the FSRS memory state)
    with get_db() as conn:
        _, node_map, health, _ = _node_context(conn)
    mult = interval_multiplier((health.get(node_map.get(row["slug"])) or {}).get("status"))
    if rating_name != "Again" and mult != 1.0 and new_card.state == State.Review and new_card.last_review:
        new_card.due = new_card.last_review + max(timedelta(days=1), (new_card.due - new_card.last_review) * mult)
    new_due_ts = new_card.due.timestamp()
    retrievability = scheduler.get_card_retrievability(new_card)

    with get_db() as conn:
        conn.execute(
            """
            UPDATE concepts
            SET fsrs_json = ?, due_ts = ?, reps = reps + 1,
                lapses = lapses + ?, correct_count = correct_count + ?
            WHERE id = ?
            """,
            (
                json.dumps(new_card.to_dict()),
                new_due_ts,
                0 if is_correct else 1,
                1 if is_correct else 0,
                body.concept_id,
            ),
        )
        conn.execute(
            """
            INSERT INTO reviews (concept_id, ts, sentence, expected, user_answer, is_correct, rating, error_type, feedback)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                body.concept_id,
                datetime.now(timezone.utc).isoformat(),
                body.sentence,
                exp,
                ans,
                1 if is_correct else 0,
                rating_name,
                error_type,
                feedback,
            ),
        )

    asyncio.create_task(sync_now(DB_PATH, force_push=True))

    return {
        "committed": True,
        "is_correct": is_correct,
        "expected": exp,
        "rating": rating_name,
        "error_type": error_type,
        "feedback": feedback,
        "next_due": new_card.due.isoformat(),
        "stability_days": round(new_card.stability or 0.0, 2),
        "difficulty": round(new_card.difficulty or 0.0, 2),
        "retrievability": round(retrievability * 100, 1),
    }


@app.get("/api/dashboard")
def get_dashboard() -> dict[str, Any]:
    now_ts = datetime.now(timezone.utc).timestamp()
    with get_db() as conn:
        concepts = conn.execute("SELECT * FROM concepts ORDER BY category, cefr, id").fetchall()
        reviews = conn.execute("SELECT * FROM reviews ORDER BY id DESC LIMIT 100").fetchall()

    cards_out = []
    cat_stats: dict[str, dict[str, Any]] = {}
    due_count = 0
    mastered = 0

    for r in concepts:
        card = Card.from_dict(json.loads(r["fsrs_json"]))
        ret = round(scheduler.get_card_retrievability(card) * 100, 1) if r["reps"] > 0 else None
        is_due = r["reps"] > 0 and r["due_ts"] <= now_ts
        if is_due:
            due_count += 1
        if ret is not None and ret >= 90 and (card.stability or 0) >= 2.0:
            mastered += 1

        if r["reps"] > 0 or len(cards_out) < 36:
            cards_out.append(
                {
                    "id": r["id"],
                    "category": r["category"],
                    "cefr": r["cefr"],
                    "target": r["target"],
                    "hint": r["hint"],
                    "reps": r["reps"],
                    "lapses": r["lapses"],
                    "correct_count": r["correct_count"],
                    "retrievability": ret,
                    "stability": round(card.stability or 0.0, 1),
                    "is_due": is_due,
                }
            )
        cs = cat_stats.setdefault(r["category"], {"category": r["category"], "reps": 0, "correct": 0, "lapses": 0})
        cs["reps"] += r["reps"]
        cs["correct"] += r["correct_count"]
        cs["lapses"] += r["lapses"]

    error_counts: dict[str, int] = {}
    for rv in reviews:
        if not rv["is_correct"] or rv["error_type"] == "accent":
            et = rv["error_type"]
            error_counts[et] = error_counts.get(et, 0) + 1

    total_rev = len(reviews)
    acc = round(100.0 * sum(rv["is_correct"] for rv in reviews) / total_rev, 1) if total_rev else 0.0

    # Estimate CEFR level from accuracy & mastered concepts
    if total_rev < 5:
        est_level = "Kalibrierung..."
    elif acc >= 85 and mastered >= 12:
        est_level = "B2 → C1"
    elif acc >= 75 and mastered >= 6:
        est_level = "B1 → B2"
    elif acc >= 60:
        est_level = "A2 → B1"
    else:
        est_level = "A2"

    return {
        "total_concepts": len(concepts),
        "due_count": due_count,
        "mastered": mastered,
        "total_reviews": total_rev,
        "accuracy": acc,
        "estimated_level": est_level,
        "categories": list(cat_stats.values()),
        "errors": sorted(error_counts.items(), key=lambda x: -x[1]),
        "cards": cards_out,
    }


@app.post("/api/sync")
async def api_sync() -> dict[str, Any]:
    return await sync_now(DB_PATH)


@app.get("/api/sync/status")
def api_sync_status() -> dict[str, Any]:
    return get_sync_status()


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (BASE_DIR / "index.html").read_text(encoding="utf-8")
