import asyncio, sys
sys.path.insert(0, ".")
from app.db import control_db

async def main():
    db = control_db()
    obj = await db.users.find({"_id": {"$type": "objectId"}}).to_list(50)
    print(f"ObjectId users: {len(obj)}")
    for u in obj:
        same = await db.users.count_documents({"email": u.get("email")})
        print(f"  {u['_id']} {u.get('email'):34s} role={u.get('role'):14s} dup_by_email={same}")
    print()
    # tenants
    for t in await db.tenants.find().to_list(10):
        print("tenant:", repr(t["_id"]), t.get("slug"), "| users with this tenant_id:",
              await db.users.count_documents({"tenant_id": str(t["_id"])}))
    print()
    print("attempts tenant_id distinct:", [str(x) for x in (await db.attempts.distinct("tenant_id"))[:8]])

asyncio.run(main())
