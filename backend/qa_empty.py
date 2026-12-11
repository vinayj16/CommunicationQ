import asyncio, sys
from collections import Counter
sys.path.insert(0, ".")
from app.db import control_db


async def main():
    db = control_db()
    rows = await db.task_items.find({"$or": [{"prompt_text": ""}, {"prompt_text": None}]}).to_list(200)
    print("empty prompt_text:", len(rows))
    print("task_type:", Counter(r.get("task_type") for r in rows))
    print("source:", Counter(str(r.get("source")) for r in rows))
    print("company:", Counter(str(r.get("company")) for r in rows))
    ref_ok = [r for r in rows if (r.get("reference_text") or "").strip()]
    print("have reference_text:", len(ref_ok))
    for r in rows[:8]:
        print("  ", {k: str(r.get(k))[:60] for k in ("_id", "task_type", "prompt_text", "reference_text", "topic", "source", "status")})

    print("\n-- task_type distribution overall --")
    print(Counter(r.get("task_type") for r in await db.task_items.find().to_list(2000)))

    print("\n-- items whose prompt looks like a listening sentence but typed open_response --")
    rows2 = await db.task_items.find({"task_type": "open_response"}).to_list(1000)
    sus = [r for r in rows2 if (r.get("prompt_text") or "").lower().startswith(("the nurse", "the doctor", "patient"))]
    print("suspicious:", len(sus))
    for r in sus[:5]:
        print("  ", str(r.get("prompt_text"))[:90])

asyncio.run(main())
