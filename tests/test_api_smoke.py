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
print("laptop API smoke test OK")
