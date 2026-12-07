#!/usr/bin/env python3
"""
Import Michel Thomas TSV cards + curated Quant/Tech/Madrid-Autonomo vocabulary
into spanisch_fsrs.db without touching already-reviewed FSRS progress.
"""

from __future__ import annotations

import csv
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fsrs import Card

DB_PATH = Path("/home/ts/Projects/spanisch_trainer/spanisch_fsrs.db")
MICHEL_TSV = Path(
    "/home/ts/Documents/Ubuntu_Desktop/spanisch/wissensdatenbank/anki/final-two-deck-data/strict-michel-no-long-texts.tsv"
)

# Tailored Quant / ML / PhD / Autónomo-in-Madrid deck
QUANT_MADRID_CARDS: list[tuple[str, str, str, str, str]] = [
    # (category, cefr, target, hint, sentence_with_blank)
    ("Quant & Finanzen", "B2", "volatilidad", "Volatilität", "La ____ del mercado aumentó bruscamente tras el anuncio del banco central."),
    ("Quant & Finanzen", "B2", "liquidez", "Liquidität", "En momentos de pánico, la ____ desaparece rápidamente del libro de órdenes."),
    ("Quant & Finanzen", "B2", "rendimiento", "Rendite / Performance", "El ____ ajustado por riesgo superó al índice de referencia este trimestre."),
    ("Quant & Finanzen", "B2", "cartera", "Portfolio", "Rebalanceamos la ____ cada mes para mantener controlado el riesgo."),
    ("Quant & Finanzen", "B2", "cobertura", "Hedging / Absicherung", "Compramos opciones put fuera del dinero como ____ frente a caídas extremas."),
    ("Quant & Finanzen", "C1", "sesgo", "Bias / Verzerrung", "Debemos eliminar el ____ de supervivencia antes de validar el backtest."),
    ("Quant & Finanzen", "B2", "muestra", "Stichprobe (Sample)", "Los resultados fuera de ____ son mucho más fiables que en entrenamiento."),
    ("Quant & Finanzen", "B2", "deslizamiento", "Slippage", "Con órdenes grandes hay que modelar bien el ____ en la ejecución."),
    ("Quant & Finanzen", "B2", "apalancamiento", "Hebel / Leverage", "Un ____ excesivo puede destruir incluso una estrategia con esperanza positiva."),
    ("Quant & Finanzen", "B2", "correlación", "Korrelation", "Durante una crisis, la ____ entre casi todos los activos tiende a uno."),
    ("Quant & Finanzen", "B2", "rentabilidad", "Profitabilität / Rendite", "Medimos la ____ sobre el capital invertido excluyendo el sector financiero."),
    ("Quant & Finanzen", "B2", "infravalorada", "unterbewertet (fem.)", "Una empresa productiva pero ____ ofrece un margen de seguridad atractivo."),
    ("Tech & Research", "B2", "latencia", "Latenz", "Necesitamos reducir la ____ de inferencia por debajo de diez milisegundos."),
    ("Tech & Research", "B2", "entrenamiento", "Training", "El ____ del modelo en la GPU tardó menos de lo previsto."),
    ("Tech & Research", "B2", "sobreajuste", "Overfitting", "La validación cruzada purgada ayuda a evitar el ____ en series temporales."),
    ("Tech & Research", "B2", "hipótesis", "Hypothese", "Antes de escribir código, formulamos una ____ clara y falsable."),
    ("Tech & Research", "B2", "hallazgo", "Erkenntnis / Befund", "Este ____ contradice lo que suponíamos en el primer experimento."),
    ("Tech & Research", "B2", "desplegar", "deployen / ausrollen", "Vamos a ____ la nueva versión en el servidor mañana por la mañana."),
    ("Madrid & Autónomo", "B1", "factura", "Rechnung", "Tengo que emitir la ____ trimestral antes del viernes."),
    ("Madrid & Autónomo", "B2", "Hacienda", "Finanzamt (Spanien)", "Cada trimestre presentamos el IVA y el IRPF ante ____."),
    ("Madrid & Autónomo", "B2", "gestoría", "Steuerberatung / Kanzlei", "Mi ____ se encarga de presentar los modelos fiscales en España."),
    ("Madrid & Autónomo", "B1", "plazo", "Frist / Zeitraum", "El ____ para entregar la documentación termina a finales de mes."),
    ("Madrid & Autónomo", "B1", "acuerdo", "Vereinbarung / Deal", "Llegamos a un ____ muy claro sobre el alcance del proyecto."),
    ("Madrid & Autónomo", "B2", "presupuesto", "Budget / Kostenvoranschlag", "Aprobamos el ____ antes de empezar con la segunda fase."),
]


def make_cloze_from_pair(german: str, spanish: str) -> tuple[str, str, str]:
    """Turn a (german, spanish) pair into (sentence_with_blank, target_word, hint)."""
    es = spanish.strip()
    de = german.strip()
    words = es.split()
    if len(words) == 1:
        # Single word vocab card
        return f"Spanisch für „{de}“: ____", es, de
    # Pick the most informative word (longest alphabetic word >= 4 chars, or last word)
    best_idx = len(words) - 1
    best_len = 0
    for i, w in enumerate(words):
        clean = re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", w)
        if len(clean) >= best_len and len(clean) >= 3:
            best_len = len(clean)
            best_idx = i
    raw_target = words[best_idx]
    target = re.sub(r"^[¿¡(\"'«]+|[?!.,;:)\"'»]+$", "", raw_target)
    if not target:
        return f"Spanisch für „{de}“: ____", es, de
    masked_word = raw_target.replace(target, "____", 1)
    masked_words = list(words)
    masked_words[best_idx] = masked_word
    return " ".join(masked_words), target, de


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    # Ensure sentence column exists for offline/direct cards
    cols = {r[1] for r in conn.execute("PRAGMA table_info(concepts)").fetchall()}
    if "default_sentence" not in cols:
        conn.execute("ALTER TABLE concepts ADD COLUMN default_sentence TEXT NOT NULL DEFAULT ''")
    if "default_translation" not in cols:
        conn.execute("ALTER TABLE concepts ADD COLUMN default_translation TEXT NOT NULL DEFAULT ''")

    now_ts = datetime.now(timezone.utc).timestamp()
    added_michel = 0
    added_quant = 0

    # 1. Import Michel Thomas TSV
    if MICHEL_TSV.exists():
        with MICHEL_TSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f, delimiter="\t")
            for idx, row in enumerate(reader):
                de = (row.get("german") or "").strip()
                es = (row.get("spanish") or "").strip()
                cid = (row.get("card_id") or f"mt-{idx}").strip()
                if not de or not es:
                    continue
                sent, target, hint = make_cloze_from_pair(de, es)
                if not target or len(target) > 40:
                    continue
                slug = f"mt_{cid}"
                cat = "Michel Thomas (Sätze)" if len(es.split()) > 1 else "Michel Thomas (Vokabeln)"
                cefr = "B1" if len(es.split()) > 1 else "A2"
                card = Card()
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO concepts
                    (slug, category, cefr, target, hint, prompt_goal, fsrs_json, due_ts, default_sentence, default_translation)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, cat, cefr, target, hint, f"Michel Thomas: {es}", json.dumps(card.to_dict()), now_ts, sent, de),
                )
                added_michel += cur.rowcount

    # 2. Import Quant / Tech / Madrid Autónomo cards
    for idx, (cat, cefr, target, hint, sent) in enumerate(QUANT_MADRID_CARDS):
        slug = f"cv_{idx:02d}_{target.lower()}"
        card = Card()
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO concepts
            (slug, category, cefr, target, hint, prompt_goal, fsrs_json, due_ts, default_sentence, default_translation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (slug, cat, cefr, target, hint, f"{cat}: {target}", json.dumps(card.to_dict()), now_ts, sent, hint),
        )
        added_quant += cur.rowcount

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
    cats = conn.execute("SELECT category, COUNT(*) FROM concepts GROUP BY category ORDER BY COUNT(*) DESC").fetchall()
    conn.close()
    print(f"Imported: +{added_michel} Michel Thomas, +{added_quant} Quant/Tech/Madrid | TOTAL concepts: {total}")
    for c, n in cats:
        print(f"  {c:28s}: {n}")


if __name__ == "__main__":
    main()
