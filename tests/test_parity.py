"""JS (docs/nodes.js) and Python (nodes.py) must assign identical nodes. Run: .venv/bin/python tests/test_parity.py"""

import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import nodes as nd  # noqa: E402
import adapt  # noqa: E402

cards = [(c["id"], c["category"], c["cefr"]) for c in json.loads((ROOT / "docs" / "cards.json").read_text())]
db = ROOT / "spanisch_fsrs.db"
if db.exists():  # private deck + notes live only in the local DB / gist
    conn = sqlite3.connect(db)
    seen = {c[0] for c in cards}
    cards += [r for r in conn.execute("SELECT slug, category, cefr FROM concepts") if r[0] not in seen]
print("cards:", len(cards), "(with local DB)" if db.exists() else "(public only)")

with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump([{"id": s, "category": c, "cefr": e} for s, c, e in cards], f)
out = json.loads(subprocess.check_output(["node", str(ROOT / "tests" / "parity_dump.mjs"), f.name], text=True))

py_map = nd.assign_nodes(cards)
assert py_map == out["nodes"], [k for k in py_map if py_map[k] != out["nodes"].get(k)][:10]
py_meta, _ = nd.build_nodes_meta(py_map)
assert [list(m[:3]) for m in py_meta] == out["meta"], "node meta differs"

# adapt.py behaves like adapt.js on the same example as tests/adapt.test.mjs
log = []
for i in range(8):
    log.append((f"w{i}", False))
for i in range(8):
    log.append((f"w{i}", i < 3))
for i in range(12):
    log.append((f"s{i}", True))
for i in range(12):
    log.append((f"s{i}", True))
h = adapt.node_health(list(reversed(log)), lambda s: "N_weak" if s.startswith("w") else "N_strong")
assert h["N_weak"]["status"] == "weak" and h["N_weak"]["n"] == 8
assert h["N_strong"]["status"] == "strong"
print(f"parity OK: {len(py_map)} cards, {len(py_meta)} nodes")
