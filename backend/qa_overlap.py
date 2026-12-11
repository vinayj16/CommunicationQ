import asyncio, sys
sys.path.insert(0, ".")
from app.db import control_db


async def main():
    db = control_db()
    empty = await db.task_items.find(
        {"$or": [{"prompt_text": ""}, {"prompt_text": None}], "task_type": "open_response"}
    ).to_list(200)
    ids = [str(r["_id"]) for r in empty]
    print("empty ids:", len(ids))

    n = await db.question_sets.count_documents({"question_ids": {"$in": ids}})
    print("active+draft sets referencing them:", n)
    for s in await db.question_sets.find({"question_ids": {"$in": ids}}).to_list(30):
        print("  ", s.get("set_number"), s.get("module"), s.get("company"), s.get("status"),
              "n=", len(s.get("question_ids") or []))

    # also check response rows point at them (historical attempts)
    nr = await db.responses.count_documents({"item_id": {"$in": ids}})
    print("historical responses referencing them:", nr)

asyncio.run(main())
