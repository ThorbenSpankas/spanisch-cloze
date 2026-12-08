"""translate.py must behave exactly like docs/translate.js. Run: .venv/bin/python tests/test_parity_translate.py"""

import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import translate as tr  # noqa: E402

cards = [
    {"sentence": c["sentence"], "target": c["target"], "translation": c.get("translation", ""), "hint": c.get("hint", "")}
    for c in json.loads((ROOT / "docs" / "cards.json").read_text())
]
db = ROOT / "spanisch_fsrs.db"
if db.exists():
    conn = sqlite3.connect(db)
    cards += [
        {"sentence": r[0] or "", "target": r[1], "translation": r[2] or "", "hint": r[3] or ""}
        for r in conn.execute("SELECT default_sentence, target, default_translation, hint FROM concepts")
    ]
exp = "Tengo que informarme antes de decidir."
pairs = [
    [exp.lower(), exp], ["¿Tengo que informarme antes de decidir?", exp], ["Tengo que informarme antes de decidír.", exp],
    ["Tengo que informarme antes de decidr.", exp], ["Debo investigar antes de elegir.", exp], ["", exp], ["ñandú", "nandu"],
]
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump({"cards": cards, "pairs": pairs}, f)
js = json.loads(subprocess.check_output(["node", str(ROOT / "tests" / "translate_dump.mjs"), f.name], text=True))

py_tasks = [tr.translation_task(c["sentence"], c["target"], c["translation"], c["hint"]) for c in cards]
bad = [i for i, (a, b) in enumerate(zip(py_tasks, js["tasks"])) if a != b]
assert not bad, [(cards[i], py_tasks[i], js["tasks"][i]) for i in bad[:3]]
py_grades = []
for a, e in pairs:
    g = tr.grade_translation(a, e)
    py_grades.append([g["kind"], g["ok"], round(g["ratio"], 6)])
assert py_grades == js["grades"], (py_grades, js["grades"])
n = sum(1 for t in py_tasks if t)
print(f"translate parity OK: {n} of {len(cards)} cards translatable")
