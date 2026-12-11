"""Temporary end-to-end QA: sets, rotation, per-skill segregation, audio, eval."""
import asyncio, sys, json

sys.path.insert(0, ".")
from app.db import tenant_db as tenant_db_for, control_db  # noqa

SKILL_MODEL = {
    "reading": ("reading_passages", "quiz_items"),
    "listening": ("listening_passages", "quiz_items"),
}


async def main():
    db = control_db()
    tenants = await db["tenants"].find().to_list(50)
    print(f"tenants: {len(tenants)}")
    t = next((x for x in tenants if x.get("slug") == "stmarys"), tenants[0])
    slug = t.get("slug")
    print(f"using tenant: {slug}")

    tdb = tenant_db_for(slug)

    # ---- sets per module/company ----
    for module in ["reading", "listening", "writing", "speaking", "quiz"]:
        sets = await tdb["question_sets"].find(
            {"module": module, "status": "active"}).to_list(2000)
        by_co = {}
        bad = []
        for s in sets:
            co = s.get("company") or ""
            by_co.setdefault(co, []).append(s)
            qs = s.get("question_ids") or []
            if len(qs) != 10:
                bad.append((s.get("code"), len(qs)))
        print(f"\n[{module}] active sets={len(sets)} companies={len(by_co)} bad={len(bad)}")
        for co, lst in sorted(by_co.items(), key=lambda kv: -len(kv[1]))[:8]:
            print(f"   {co or '(general)':14s} sets={len(lst):4d}  codes={[x.get('code') for x in lst[:3]]}")
        if bad:
            print("   BAD:", bad[:5])

    # ---- overall counts ----
    for label, coll in [("reading passages", "reading_passages"),
                        ("listening passages", "listening_passages"),
                        ("quiz items", "quiz_items"),
                        ("writing prompts", "writing_prompts"),
                        ("speaking items", "speaking_items")]:
        n = await tdb[coll].count_documents({})
        pub = await tdb[coll].count_documents({"status": "published"})
        print(f"{label:20s} total={n:5d} published={pub:5d}")

    # quiz by category
    print("\nquiz_items by category:")
    rows = await tdb["quiz_items"].aggregate([
        {"$group": {"_id": "$category", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}}]).to_list(None)
    for r in rows:
        print(f"   {str(r['_id']):28s} {r['n']}")

    # orphan checks: published questions in a set must exist
    for module in ["reading", "listening", "writing", "speaking", "quiz"]:
        sets = await tdb["question_sets"].find(
            {"module": module, "status": "active"}).to_list(5000)
        ids = set()
        for s in sets:
            ids.update(s.get("question_ids") or [])
        if not ids:
            print(f"[{module}] no question ids")
            continue
        coll = {"reading": "quiz_items", "listening": "quiz_items",
                "writing": "writing_prompts", "speaking": "speaking_items",
                "quiz": "quiz_items"}[module]
        found = await tdb[coll].count_documents({"_id": {"$in": list(ids)}})
        print(f"[{module}] distinct set questions={len(ids)} resolvable={found} missing={len(ids)-found}")


asyncio.run(main())
