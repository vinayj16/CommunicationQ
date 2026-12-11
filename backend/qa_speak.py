import asyncio, sys
sys.path.insert(0, ".")
from app.db import control_db

ATT = "a169e5f8-7b0e-4a21-b4e9-74832dba4145"


async def main():
    db = control_db()
    resp = await db.responses.find({"attempt_id": ATT}).to_list(100)
    print("responses:", len(resp))
    tids = [r.get("item_id") for r in resp if r.get("item_id")]
    qids = [r.get("quiz_item_id") for r in resp if r.get("quiz_item_id")]
    print("item_ids:", len(tids), "quiz_ids:", len(qids))

    items = await db.task_items.find({"_id": {"$in": tids}}).to_list(100)
    print(f"\ntask_items resolved: {len(items)}")
    empty = [i for i in items if not (i.get("prompt_text") or "").strip()]
    print(f"with empty prompt_text: {len(empty)}")
    from collections import Counter
    print("task_type counts:", Counter(i.get("task_type") for i in items))
    for i in items[:6]:
        print(f"  {i.get('_id')} tt={i.get('task_type')} company={i.get('company')!r} "
              f"audio={bool(i.get('prompt_audio_key'))} prompt={str(i.get('prompt_text'))[:55]!r}")

    print("\n--- speaking section pool ---")
    # which TaskItems belong to the section
    sec = await db.profile_sections.find_one({"title": "Speaking"})
    print("section sample:", {k: str(v)[:60] for k, v in (sec or {}).items()})

    # any task_items with empty prompt_text at all?
    n_empty_all = await db.task_items.count_documents({"$or": [{"prompt_text": ""}, {"prompt_text": None}]})
    print("\nALL task_items with empty prompt_text:", n_empty_all, "of", await db.task_items.count_documents({}))
    nonempty = await db.task_items.count_documents({"prompt_text": {"$nin": ["", None]}})
    print("non-empty:", nonempty)
    print("with prompt_audio_key:", await db.task_items.count_documents({"prompt_audio_key": {"$nin": ["", None]}}))

asyncio.run(main())
