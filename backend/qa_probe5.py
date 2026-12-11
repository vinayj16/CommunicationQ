import asyncio, sys
from collections import Counter
sys.path.insert(0, ".")
import requests
from app.db import control_db

BASE = "http://localhost:8010/api/v1"
PW = "Password123!"
ATT = "6efb830a-aa30-43fe-a646-d91ba56f8714"


def login(e):
    return requests.post(f"{BASE}/auth/login", json={"email": e, "password": PW}, timeout=20).json()["token"]


STU = login("rahul.verma@stmarys.edu")
HS = {"Authorization": f"Bearer {STU}"}
d = requests.get(f"{BASE}/student/attempts/{ATT}/runner", headers=HS, timeout=60).json()
print("=== speaking runner items: prompt_text / audio ===")
for it in d["items"]:
    if (it.get("section_title") or "") == "Speaking":
        print(f"  audio={it.get('has_prompt_audio')} prompt={str(it.get('prompt_text'))[:70]!r}")

print("\n=== reading runner items: stem + stimulus ===")
for it in d["items"]:
    if (it.get("section_title") or "") == "Reading":
        print(f"  q={str(it.get('question'))[:70]!r} stim={str(it.get('stimulus_text'))[:50]!r}")


async def audit():
    db = control_db()
    print("\n=== quiz_items placeholder-stem audit ===")
    q = await db.quiz_items.find({"category": "reading_comprehension"}).to_list(5000)
    ph = [x for x in q if str(x.get("stem", "")).startswith("Question ")]
    print(f"reading_comprehension total={len(q)} placeholder-stem={len(ph)}")
    print("  distinct stems:", len({x.get('stem') for x in ph}))
    for s in list({x.get("stem") for x in ph})[:6]:
        print("   ", s[:100])
    print("  distinct passage_id among them:", len({x.get('passage_id') for x in ph}))
    # passage titles used by the runner reading items
    pids = [i.get("passage_ref") for i in d["items"] if i.get("section_title") == "Reading"]
    print("  reading item passage_refs:", set(x for x in pids if x))

    allq = await db.quiz_items.find().to_list(10000)
    print("\n=== all quiz categories with placeholder stems ===")
    c = Counter(x.get("category") for x in allq if str(x.get("stem", "")).startswith("Question "))
    print(" ", dict(c))
    print("  total quiz_items:", len(allq))

    print("\n=== passages titled placeholder ===")
    p = await db.reading_passages.find().to_list(2000)
    ph_p = [x for x in p if "passage about" in str(x.get("body", "")).lower()[:60]]
    print(f"reading_passages total={len(p)} placeholder-body={len(ph_p)}")
    titles = Counter(x.get("title") for x in ph_p)
    print("  sample titles:", list(titles)[:5])
    lp = await db.listening_passages.find().to_list(2000)
    ph_l = [x for x in lp if "passage about" in str(x.get("transcript", "")).lower()[:60]]
    print(f"listening_passages total={len(lp)} placeholder-transcript={len(ph_l)}")


asyncio.run(audit())
