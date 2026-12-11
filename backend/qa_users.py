import asyncio, sys
sys.path.insert(0, ".")
from app.db import control_db

async def main():
    db = control_db()
    u = await db.users.find_one({"role": "student"})
    print("user keys:", sorted(u.keys()))
    print("_id:", repr(u["_id"]), "id:", repr(u.get("id")), "email:", u.get("email"))
    print("tenant_id:", repr(u.get("tenant_id")))
    print()
    a = await db.attempts.find_one()
    print("attempt user_id:", repr(a.get("user_id")), "tenant_id:", repr(a.get("tenant_id")))
    s = await db.score_records.find_one({"dimension": "overall"})
    print("score user_id:", repr((s or {}).get("user_id")))
    print()
    n_obj = await db.users.count_documents({"_id": {"$type": "objectId"}})
    n_str = await db.users.count_documents({"_id": {"$type": "string"}})
    print(f"users _id objectId={n_obj} string={n_str}")
    print("users with id field:", await db.users.count_documents({"id": {"$exists": True}}))
    # do the ids agree with attempts?
    ids = [str(x) for x in await db.users.distinct("_id")]
    aids = await db.attempts.distinct("user_id")
    print("attempt user_ids sample:", [str(x) for x in aids[:5]])
    print("users _id sample:", ids[:5])
    print("overlap with attempts:", len(set(ids) & {str(x) for x in aids}))

asyncio.run(main())
