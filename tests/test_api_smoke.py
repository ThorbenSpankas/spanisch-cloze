"""End-to-end smoke test of the laptop API on a COPY of the local DB (no network, no real bonus file)."""

import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

src = ROOT / "spanisch_fsrs.db"
if not src.exists():
    print("no local DB - skipped")
    sys.exit(0)

tmp = Path(tempfile.mkdtemp())
shutil.copy(src, tmp / "db.sqlite")
app.DB_PATH = tmp / "db.sqlite"
app.BONUS_PATH = tmp / "bonus.json"


async def _no_sync(*a, **k):
    return {"ok": True}


app.sync_now = _no_sync
client = TestClient(app.app)

# 1. normal card
r = client.get("/api/next").json()
assert "done" not in r and r["sentence"], r
p = r["progress"]
assert p["daily_limit"] == 30 and p["new_today"] >= 0
print("next ok:", r["slug"], "| new today", p["new_today"], "/", p["daily_limit"])

# 2. quota exhausted + nothing due -> done screen
conn = sqlite3.connect(app.DB_PATH)
conn.execute("UPDATE concepts SET due_ts = due_ts + 86400*365 WHERE reps > 0")
conn.commit()
app.DAILY_NEW_LIMIT = p["new_today"]  # quota exactly used up
d = client.get("/api/next").json()
assert d.get("done") is True and d["bonus_step"] == 10, d
print("done screen ok")

# 3. bonus grants +10 new cards today
b = client.get("/api/next", params={"bonus": "true"}).json()
assert "done" not in b and b["progress"]["daily_limit"] == p["new_today"] + 10, b["progress"]
print("bonus ok:", b["slug"])

# 4. answering works (also exercises health -> interval multiplier path)
started = conn.execute("SELECT id, target FROM concepts WHERE reps > 0 LIMIT 1").fetchone()
a = client.post("/api/answer", json={"concept_id": started[0], "sentence": "x ____", "expected": started[1], "user_answer": started[1]}).json()
assert a["is_correct"] and a["rating"] in ("Good", "Hard"), a
print("answer ok:", a["next_due"])

# 5. translation mode: German sentence -> Spanish sentence (forced by random=0 on a known sentence card)
import random as _r
row = conn.execute(
    "SELECT id, slug FROM concepts WHERE slug LIKE 'ck_02_%' LIMIT 1"
).fetchone()
conn.execute("UPDATE concepts SET reps = 3, due_ts = 0 WHERE id = ?", (row[0],))
conn.commit()
_orig = _r.random
_r.random = lambda: 0.0
t = client.get("/api/next").json()
_r.random = _orig
assert t.get("mode") == "translate" and t["prompt_de"] and "____" not in t["expected"], t
print("translate card ok:", t["prompt_de"], "->", t["expected"])
pay = {"concept_id": t["concept_id"], "sentence": t["sentence"], "expected": t["expected"], "mode": "translate"}
before = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
w = client.post("/api/answer", json={**pay, "user_answer": "Frase totalmente distinta aqui", "defer_wrong": True}).json()
assert w["committed"] is False and w["is_correct"] is False
assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == before, "deferred wrong answer must not be recorded"
o = client.post("/api/answer", json={**pay, "user_answer": "Frase totalmente distinta aqui", "force_correct": True}).json()
assert o["committed"] and o["is_correct"] and o["rating"] == "Good", o
assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == before + 1
ok = client.post("/api/answer", json={**pay, "user_answer": t["expected"].lower().rstrip(".")}).json()
assert ok["is_correct"] and ok["error_type"] == "none", ok
bad = client.post("/api/answer", json={**pay, "user_answer": "Frase totalmente distinta aqui"}).json()
assert bad["committed"] and not bad["is_correct"] and bad["rating"] == "Again"
print("translate answers ok (defer / override / exact / wrong)")
print("laptop API smoke test OK")
