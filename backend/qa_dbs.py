import asyncio, sys
sys.path.insert(0, ".")
from app.db import tenant_db, control_db

async def main():
    c = control_db()
    print("control db:", c.name)
    for coll in ["question_sets", "quiz_items", "task_items", "reading_passages",
                 "writing_prompts", "tenants", "platform_users"]:
        print(f"  {coll:22s} {await c[coll].count_documents({})}")

    ts = await c["tenants"].find().to_list(20)
    print("\ntenants:", [(x.get("slug"), x.get("name")) for x in ts])
    for t in ts:
        tdb = tenant_db(t["slug"])
        n = await tdb["question_sets"].count_documents({})
        a = await tdb["question_sets"].count_documents({"status": "active"})
        print(f"  tenant {t['slug']:12s} db={tdb.name:32s} sets={n} active={a}")

asyncio.run(main())
