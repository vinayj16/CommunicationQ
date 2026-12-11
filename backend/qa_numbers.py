import asyncio, sys
from collections import Counter
sys.path.insert(0, ".")
from app.db import control_db


async def main():
    db = control_db()
    for mod in ["reading", "listening", "writing", "speaking", "quiz"]:
        sets = await db.question_sets.find({"module": mod, "status": "active"}).to_list(5000)
        nums = Counter(s.get("set_number") for s in sets)
        dupes = {k: v for k, v in nums.items() if v > 1}
        per_scope = {}
        for s in sets:
            per_scope.setdefault(s.get("company") or "", []).append(s.get("set_number"))
        scope_dupes = {c: [n for n, v in Counter(v).items() if v > 1] for c, v in per_scope.items()}
        scope_dupes = {c: v for c, v in scope_dupes.items() if v}
        print(f"[{mod}] active={len(sets)} distinct_numbers={len(nums)} "
              f"module_dupes={len(dupes)} scope_dupes={scope_dupes or '-'}")
        print(f"    general numbers: {sorted(per_scope.get('', []))}")
        if dupes:
            print("    dupes:", dict(list(dupes.items())[:5]))


asyncio.run(main())
