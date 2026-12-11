import asyncio, sys
sys.path.insert(0, ".")
from app.db import control_db

async def main():
    db = control_db()

    print("=== practice_sittings (open) ===")
    rows = await db.practice_sittings.find({"status": "open"}).to_list(50)
    for s in rows:
        ids = [str(x) for x in (s.get("question_ids") or [])]
        print(f"  skill={s.get('skill'):9s} set={s.get('set_number'):16s} n_ids={len(ids)}")
        if not ids:
            continue
        for coll in ["writing_prompts", "quiz_items", "task_items"]:
            n = await db[coll].count_documents({"_id": {"$in": ids}})
            n2 = await db[coll].count_documents({"id": {"$in": ids}})
            if n or n2:
                print(f"     {coll}: by _id={n} by id={n2}")

    print("\n=== writing set WRITE-SET-061 ===")
    st = await db.question_sets.find_one({"set_number": "WRITE-SET-061", "module": "writing"})
    if st:
        ids = [str(x) for x in (st.get("question_ids") or [])]
        print("  status:", st.get("status"), "company:", repr(st.get("company")), "n:", len(ids))
        print("  by _id:", await db.writing_prompts.count_documents({"_id": {"$in": ids}}),
              " by id:", await db.writing_prompts.count_documents({"id": {"$in": ids}}))
        d = await db.writing_prompts.find_one({"_id": {"$in": ids}})
        print("  sample:", (d or {}).get("_id"), (d or {}).get("title"))

    print("\n=== exam runner items (last attempt) ===")
    att = await db.attempts.find_one(sort=[("_id", -1)])
    if att:
        print("  attempt:", att.get("_id"), "profile:", att.get("profile_id"))
        resp = await db.responses.find({"attempt_id": str(att.get("_id"))}).to_list(50)
        print("  responses:", len(resp))
        if resp:
            r0 = resp[0]
            print("  response keys:", sorted(r0.keys()))
            with_audio = [r for r in resp if r.get("audio_key") or r.get("prompt_audio_key")]
            print("  responses with audio_key:", len(with_audio), "of", len(resp))
        for coll in ["section_results", "score_records"]:
            n = await db[coll].count_documents({"attempt_id": str(att.get("_id"))})
            print(f"  {coll}: {n}")

    print("\n=== prompt audio dir ===")
    import os
    p = "app/prompt_audio"
    files = os.listdir(p)
    print("  files:", len(files))
    from app.config import settings as stg
    print("  settings prompt audio attr:", [a for a in dir(stg) if "audio" in a.lower() or "asset" in a.lower()])

asyncio.run(main())
