import asyncio, sys
from collections import Counter
sys.path.insert(0, ".")
import requests
from app.db import control_db

BASE = "http://localhost:8010/api/v1"
PW = "Password123!"


def login(e):
    return requests.post(f"{BASE}/auth/login", json={"email": e, "password": PW}, timeout=20).json()["token"]


async def main():
    db = control_db()
    for mod in ["reading", "listening", "writing", "speaking", "quiz"]:
        sets = await db.question_sets.find({"module": mod, "status": "active"}).to_list(5000)
        print(f"[{mod}] company values:", dict(Counter(repr(s.get("company")) for s in sets)))
    sets = await db.question_sets.find({"status": "active"}).to_list(50000)
    print("\nall active company values:", dict(Counter(repr(s.get("company")) for s in sets)))

    # practice_sittings per skill for aarav
    u = await db.users.find_one({"email": "aarav.reddy@stmarys.edu"})
    sit = await db.practice_sittings.find({"user_id": str(u["_id"])}).to_list(100)
    print("\naarav sittings:", Counter(s.get("skill") for s in sit), "open:",
          Counter(s.get("skill") for s in sit if s.get("status") == "open"))


asyncio.run(main())

print("\n=== fresh student practice (no sittings) ===")
tok = login("deepa.reddy@vignan.ac.in")
H = {"Authorization": f"Bearer {tok}"}
for skill, path in [("reading", "reading"), ("listening", "listening"),
                    ("writing", "writing"), ("speaking", "speaking")]:
    r = requests.get(f"{BASE}/student/{path}/set/next", headers=H, timeout=40)
    print(f"  {skill:10s} -> {r.status_code} {r.text[:140]}")
