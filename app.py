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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fsrs import Card, Rating, Scheduler
from pydantic import BaseModel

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


ARCHIVE_PREFIXES = ("mt_", "apkg_", "master_", "fill_", "mta_")


def is_archive_slug(slug: str) -> bool:
    return any(slug.startswith(prefix) for prefix in ARCHIVE_PREFIXES)


def _filter_pool(rows: list[sqlite3.Row], plan: str, exclude_id: int | None) -> list[sqlite3.Row]:
    return [
        r
        for r in rows
        if r["id"] != exclude_id and (plan == "all" or not is_archive_slug(r["slug"]))
    ]


def pick_next_concept(
    conn: sqlite3.Connection,
    exclude_id: int | None = None,
    plan: str = "core",
) -> sqlite3.Row:
    now_ts = datetime.now(timezone.utc).timestamp()
    # 1. Overdue reviewed cards first
    rows = conn.execute(
        "SELECT * FROM concepts WHERE reps > 0 AND due_ts <= ? ORDER BY due_ts ASC",
        (now_ts,),
    ).fetchall()
    candidates = _filter_pool(rows, plan, exclude_id)
    if candidates:
        return candidates[0]

    # 2. Mix of new cards within the active pool (random across levels)
    new_rows = conn.execute("SELECT * FROM concepts WHERE reps = 0").fetchall()
    new_cands = _filter_pool(new_rows, plan, exclude_id)
    if new_cands:
        return random.choice(new_cands)

    # 3. Soonest due card overall within the active pool
    all_rows = conn.execute("SELECT * FROM concepts ORDER BY due_ts ASC").fetchall()
    cands = _filter_pool(all_rows, plan, exclude_id)
    if cands:
        return cands[0]
    pool_fallback = _filter_pool(all_rows, plan, None)
    return pool_fallback[0] if pool_fallback else all_rows[0]


@app.get("/api/next")
async def get_next_card(
    exclude_id: int | None = None,
    use_llm: bool = False,
    plan: str = "core",
) -> dict[str, Any]:
    with get_db() as conn:
        row = pick_next_concept(conn, exclude_id, plan=plan)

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

    return {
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
    if ans_low == exp_low:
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
