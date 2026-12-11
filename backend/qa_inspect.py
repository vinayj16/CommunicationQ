import asyncio, sys, json
sys.path.insert(0, ".")
from app.db import tenant_db, control_db

async def main():
    db = control_db()
    ts = await db["tenants"].find().to_list(50)
    t = next((x for x in ts if x.get("slug") == "stmarys"), ts[0])
    tdb = tenant_db(t["slug"])

    s = await tdb["question_sets"].find_one({"module": "speaking", "status": "active"})
    print("SPEAKING SET KEYS:", list(s.keys()))
    print(json.dumps({k: str(v)[:100] for k, v in s.items() if k != "question_ids"}, indent=1))
    ids = s.get("question_ids") or []
    print("n ids:", len(ids), ids[:3])

    for c in ["task_items", "quiz_items", "writing_prompts", "reading_passages"]:
        docs = await tdb[c].find().limit(2).to_list(2)
        print(f"\n--- {c} sample keys: {list(docs[0].keys()) if docs else None}")
        if docs:
            print(json.dumps({k: str(v)[:90] for k, v in docs[0].items()}, indent=1)[:700])

    d = await tdb["task_items"].find_one({"_id": {"$in": ids}})
    print("\ntask_items by set id:", "FOUND" if d else "none")
    if not d:
        d = await tdb["task_items"].find_one()
        print("first task_items id:", d and d.get("_id"))
    print("\ntask_items task_type dist:")
    rows = await tdb["task_items"].aggregate([
        {"$group": {"_id": "$task_type", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}}]).to_list(None)
    for r in rows[:20]:
        print("  ", r["_id"], r["n"])

asyncio.run(main())
